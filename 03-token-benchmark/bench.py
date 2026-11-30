#!/usr/bin/env python3
"""Paired A/B token benchmark harness (baseline vs treatment) with a hard budget.

What it shows: the METHOD used for the real TokenEconomizer comparison:
  * pairs (same task, baseline and treatment), interleaved order
  * a fixed per-request reservation checked BEFORE dispatch, hard stop at the budget
  * a pair only counts if both halves finished; otherwise it is invalid
  * fewer valid pairs than required -> NO-RESULT (no savings figure is printed)

The bundled runner is a LOCAL PROXY, not a model: it counts tokens of synthetic prompts with a
simple 4-characters-per-token rule, and the treatment is a toy prompt pruner. Its numbers say
nothing about real model token savings. Real figures come only from a real ledger (--ledger).
"""
import argparse, json, statistics, sys, os, glob

def proxy_tokens(text):
    return max(1, round(len(text) / 4))

def prune(text):
    """Toy treatment: drop duplicate lines and collapse blank runs."""
    seen, out = set(), []
    for line in text.splitlines():
        key = line.strip()
        if key and key in seen:
            continue
        if key: seen.add(key)
        if not key and out and not out[-1].strip():
            continue
        out.append(line)
    return "\n".join(out)

def proxy_run(task_text, variant):
    text = task_text if variant == "baseline" else prune(task_text)
    return {"input": proxy_tokens(text), "output": 0, "complete": True}

def sign_test_p(diffs):
    """Two-sided exact sign test p-value on non-zero differences."""
    from math import comb
    nz = [d for d in diffs if d != 0]
    n, k = len(nz), sum(1 for d in nz if d > 0)
    if n == 0: return 1.0
    tail = sum(comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * tail)

def summarize(pairs, required):
    valid = [p for p in pairs if p["baseline"]["complete"] and p["treatment"]["complete"]]
    print(f"valid pairs: {len(valid)} of {len(pairs)} attempted (required {required})")
    if len(valid) < required:
        print("RESULT: NO-RESULT (not enough valid pairs; no savings figure reported)")
        return {"result": "NO-RESULT", "valid_pairs": len(valid), "required": required}
    diffs = [p["baseline"]["input"] - p["treatment"]["input"] for p in valid]
    rel = [d / p["baseline"]["input"] for d, p in zip(diffs, valid)]
    res = {"result": "OK", "valid_pairs": len(valid), "required": required,
           "median_saved_tokens": statistics.median(diffs),
           "median_saved_pct": round(100 * statistics.median(rel), 1),
           "sign_test_p": round(sign_test_p(diffs), 4)}
    print(f"RESULT: median saved {res['median_saved_tokens']} tokens per pair ({res['median_saved_pct']} %), sign test p={res['sign_test_p']}")
    return res

def run_proxy(args):
    tasks = sorted(glob.glob(os.path.join(args.fixtures, "*.txt")))[: args.pairs]
    budget, used, pairs, stopped = args.budget, 0, [], False
    print(f"PROXY RUN (not a model measurement) - pairs={len(tasks)} budget={budget} reservation/request={args.reservation}")
    for i, path in enumerate(tasks):
        text = open(path).read()
        order = ("baseline", "treatment") if i % 2 == 0 else ("treatment", "baseline")
        pair = {"task": os.path.basename(path)}
        for v in order:
            if stopped or used + args.reservation > budget:
                stopped = True
                print(f"  pair {i+1:02d} {v:9s}: HARD STOP, not dispatched (used {used} + reservation {args.reservation} > budget {budget})")
                pair[v] = {"input": 0, "output": 0, "complete": False}
                continue
            r = proxy_run(text, v)
            used += r["input"] + r["output"]
            pair[v] = r
        for v in ("baseline", "treatment"):
            pair.setdefault(v, {"input": 0, "output": 0, "complete": False})
        b, t = pair["baseline"], pair["treatment"]
        print(f"  pair {i+1:02d} {pair['task']}: baseline={b['input'] if b['complete'] else '-'} treatment={t['input'] if t['complete'] else '-'}")
        pairs.append(pair)
    print(f"tokens used (proxy): {used} of {budget}")
    res = summarize(pairs, args.required)
    res["mode"] = "proxy"; res["tokens_used"] = used; res["budget"] = budget
    json.dump({"summary": res, "pairs": pairs}, open(args.out, "w"), indent=2)
    return 0

def run_ledger(args):
    """Analyze a real ledger: JSON list of {pair, variant, input, output, complete}."""
    rows = json.load(open(args.ledger))
    by = {}
    for r in rows:
        by.setdefault(r["pair"], {})[r["variant"]] = r
    pairs = [{"task": k, "baseline": v.get("baseline", {"complete": False, "input": 0}),
              "treatment": v.get("treatment", {"complete": False, "input": 0})} for k, v in sorted(by.items())]
    res = summarize(pairs, args.required); res["mode"] = "ledger"
    json.dump({"summary": res}, open(args.out, "w"), indent=2)
    return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures", default="fixtures"); ap.add_argument("--pairs", type=int, default=12)
    ap.add_argument("--required", type=int, default=12); ap.add_argument("--budget", type=int, required=False, default=0)
    ap.add_argument("--reservation", type=int, default=1000); ap.add_argument("--ledger"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.exit(run_ledger(a) if a.ledger else run_proxy(a))
