#!/usr/bin/env python3
"""fleetctl - a small, self-contained simulation of a gated agent-fleet config pipeline.

It mirrors the pattern used on a real 25-bot team (synthetic data only):
  gates -> independent review -> plan (dry-run) -> approval card (hard rules) ->
  backup -> apply (while holding the exclusive lock) -> verify ("No changes") -> rollback.

State lives in a directory given by --state (default ./state). Time can be pinned with
the env var DEMO_NOW (ISO format) so the demo is deterministic.
"""
import argparse, datetime as dt, fcntl, hashlib, json, os, re, shutil, sys

BLOCKED_WINDOW = ("01:20", "03:45")   # nightly backup window: no runs
COOLDOWN_MIN = 20                      # minimum gap after the last run
FORBIDDEN_MODEL = re.compile(r"claude|opus", re.I)   # house rule: no Claude/Opus for bots
SECRET_PATTERN = re.compile(r"(sk-[A-Za-z0-9]{16,}|api[_-]?key\s*[:=]|password\s*[:=]|BEGIN [A-Z ]*PRIVATE KEY)", re.I)


def now():
    v = os.environ.get("DEMO_NOW")
    return dt.datetime.fromisoformat(v) if v else dt.datetime.now()


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load(path):
    with open(path) as f:
        return json.load(f)


def save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


class State:
    def __init__(self, root):
        self.root = root
        self.live = os.path.join(root, "live", "fleet.json")
        self.runtime = os.path.join(root, "runtime", "bots.json")
        self.lock = os.path.join(root, "goal.lock")
        self.last_run = os.path.join(root, "runtime", "last_run.txt")
        self.backups = os.path.join(root, "backups")


# ---------------------------------------------------------------- gates
def check_gates(st, quiet=False):
    results = []
    # G1 exclusive lock free
    fd = os.open(st.lock, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        results.append(("G1 goal.lock free", True, "no other run holds the lock"))
    except BlockingIOError:
        results.append(("G1 goal.lock free", False, "another run holds goal.lock"))
    finally:
        os.close(fd)
    # G2 all bots idle
    bots = load(st.runtime)
    busy = [b for b, s in bots.items() if s != "idle"]
    results.append(("G2 all bots idle", not busy, f"{len(bots)-len(busy)}/{len(bots)} idle" + (f", busy: {', '.join(busy)}" if busy else "")))
    # G3 outside nightly backup window
    t = now().strftime("%H:%M")
    inside = BLOCKED_WINDOW[0] <= t <= BLOCKED_WINDOW[1]
    results.append(("G3 outside backup window", not inside, f"now {t}, blocked {BLOCKED_WINDOW[0]}-{BLOCKED_WINDOW[1]}"))
    # G4 cooldown since last run
    if os.path.exists(st.last_run):
        last = dt.datetime.fromisoformat(open(st.last_run).read().strip())
        gap = (now() - last).total_seconds() / 60
        results.append(("G4 cooldown >= 20 min", gap >= COOLDOWN_MIN, f"last run {gap:.0f} min ago"))
    else:
        results.append(("G4 cooldown >= 20 min", True, "no previous run"))
    ok = all(r[1] for r in results)
    if not quiet:
        for name, passed, detail in results:
            print(f"  [{'PASS' if passed else 'FAIL'}] {name}: {detail}")
        print(f"GATES: {'ALL PASS' if ok else 'BLOCKED'}")
    return ok


# ---------------------------------------------------------------- plan
def items(fleet):
    """Flatten a fleet config to addressable items: (bot, kind, key) -> value."""
    out = {}
    for bot, cfg in fleet["bots"].items():
        out[(bot, "model", "model")] = cfg["model"]
        for s in cfg.get("skills", []):
            out[(bot, "skill", s)] = "enabled"
        for t in cfg.get("toolDeny", []):
            out[(bot, "toolDeny", t)] = "deny"
    return out


def plan(live, cand):
    a, b = items(live), items(cand)
    create = sorted(k for k in b if k not in a)
    delete = sorted(k for k in a if k not in b)
    change = sorted(k for k in b if k in a and a[k] != b[k])
    unchanged = len([k for k in b if k in a and a[k] == b[k]])
    return {"create": create, "change": change, "delete": delete, "unchanged": unchanged}


def print_plan(p):
    for k in p["create"]:
        print(f"  + {k[0]}: {k[1]} {k[2]} add")
    for k in p["change"]:
        print(f"  ~ {k[0]}: {k[1]} {k[2]} change")
    for k in p["delete"]:
        print(f"  - {k[0]}: {k[1]} {k[2]} remove")
    if not (p["create"] or p["change"] or p["delete"]):
        print("No changes.")
    else:
        print(f"Plan: {len(p['create'])} to create, {len(p['change'])} to change, {p['unchanged']} unchanged, {len(p['delete'])} to delete.")


def hard_rule_hits(p, cand):
    """Changes that need a human approval card instead of a reviewer PASS alone."""
    hits = []
    if p["delete"]:
        hits.append(f"deletes {len(p['delete'])} item(s)")
    for k in p["change"]:
        if k[1] == "model":
            hits.append(f"model change on {k[0]}")
    return hits


# ---------------------------------------------------------------- review
def review(cand_path, out_path):
    cand = load(cand_path)
    text = open(cand_path).read()
    findings = []
    for bot, cfg in cand["bots"].items():
        if FORBIDDEN_MODEL.search(cfg["model"]):
            findings.append(f"{bot}: forbidden model '{cfg['model']}' (house rule: no Claude/Opus for bots)")
        if "message_person" not in cfg.get("toolDeny", []) and cfg.get("role") != "chief":
            findings.append(f"{bot}: toolDeny must keep 'message_person' (only the chief talks to humans)")
    if SECRET_PATTERN.search(text):
        findings.append("secret-like string found in candidate")
    verdict = "PASS" if not findings else "FAIL"
    save(out_path, {"verdict": verdict, "candidate_sha256": sha(cand_path), "findings": findings, "reviewer": "dev-reviewer (read-only)"})
    print(f"REVIEW {verdict} for {os.path.basename(cand_path)} sha256={sha(cand_path)[:12]}")
    for f in findings:
        print(f"  finding: {f}")
    return verdict == "PASS"


# ---------------------------------------------------------------- apply / rollback
def apply(st, cand_path, review_path, approval_path=None, inject_fault=False):
    print(f"== apply {os.path.basename(cand_path)} ==")
    fd = os.open(st.lock, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("REFUSED: goal.lock is held by another run")
        os.close(fd)
        return 2
    try:
        # gates are re-checked while we hold the lock (lock gate is ours now)
        bots = load(st.runtime)
        busy = [b for b, s in bots.items() if s != "idle"]
        t = now().strftime("%H:%M")
        gate_errors = []
        if busy:
            gate_errors.append(f"bots busy: {', '.join(busy)}")
        if BLOCKED_WINDOW[0] <= t <= BLOCKED_WINDOW[1]:
            gate_errors.append(f"inside backup window ({t})")
        if os.path.exists(st.last_run):
            last = dt.datetime.fromisoformat(open(st.last_run).read().strip())
            if (now() - last).total_seconds() / 60 < COOLDOWN_MIN:
                gate_errors.append("cooldown not over")
        if gate_errors:
            print("REFUSED by gates: " + "; ".join(gate_errors))
            return 3
        cand_sha = sha(cand_path)
        if not review_path or not os.path.exists(review_path):
            print("REFUSED: no reviewer verdict")
            return 4
        rv = load(review_path)
        if rv["verdict"] != "PASS" or rv["candidate_sha256"] != cand_sha:
            print(f"REFUSED: reviewer verdict is {rv['verdict']} or bound to another candidate")
            return 4
        live, cand = load(st.live), load(cand_path)
        p = plan(live, cand)
        print_plan(p)
        hits = hard_rule_hits(p, cand)
        if hits:
            ok = False
            if approval_path and os.path.exists(approval_path):
                card = load(approval_path)
                ok = card.get("decision") == "approved" and card.get("candidate_sha256") == cand_sha
            if not ok:
                print("REFUSED: hard rule needs an approval card bound to this exact candidate: " + "; ".join(hits))
                return 5
            print(f"Approval card OK ({card.get('card_id')}), bound to sha256={cand_sha[:12]}")
        # backup
        ts = now().strftime("%Y%m%dT%H%M%S")
        bdir = os.path.join(st.backups, ts)
        os.makedirs(bdir, exist_ok=True)
        shutil.copy2(st.live, os.path.join(bdir, "fleet.json"))
        print(f"Backup: backups/{ts}/fleet.json sha256={sha(st.live)[:12]}")
        # apply
        data = dict(cand)
        if inject_fault:
            # simulate a broken write: one skill silently dropped
            first = sorted(data["bots"])[0]
            data = json.loads(json.dumps(data))
            if data["bots"][first].get("skills"):
                data["bots"][first]["skills"] = data["bots"][first]["skills"][:-1]
            print("(fault injected: one skill dropped during write)")
        save(st.live, data)
        print(f"Applied: {len(p['create'])} created, {len(p['change'])} changed, {len(p['delete'])} deleted.")
        # verify
        p2 = plan(load(st.live), cand)
        print("Verify (second dry-run):")
        print_plan(p2)
        open(st.last_run, "w").write(now().isoformat())
        if p2["create"] or p2["change"] or p2["delete"]:
            print("VERIFY FAILED -> automatic rollback")
            shutil.copy2(os.path.join(bdir, "fleet.json"), st.live)
            print(f"Rolled back to backups/{ts}, live sha256={sha(st.live)[:12]}")
            return 6
        print("VERIFY OK")
        return 0
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def rollback(st, backup_ts):
    src = os.path.join(st.backups, backup_ts, "fleet.json")
    before = sha(st.live)
    shutil.copy2(src, st.live)
    print(f"Rollback: live {before[:12]} -> {sha(st.live)[:12]} (backup {backup_ts})")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state", default="state")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("gates")
    s = sub.add_parser("plan"); s.add_argument("candidate")
    s = sub.add_parser("review"); s.add_argument("candidate"); s.add_argument("--out", required=True)
    s = sub.add_parser("apply"); s.add_argument("candidate"); s.add_argument("--review"); s.add_argument("--approval"); s.add_argument("--inject-fault", action="store_true")
    s = sub.add_parser("rollback"); s.add_argument("backup")
    s = sub.add_parser("set-bot"); s.add_argument("bot"); s.add_argument("status")
    a = ap.parse_args()
    st = State(a.state)
    if a.cmd == "gates":
        return 0 if check_gates(st) else 1
    if a.cmd == "plan":
        print_plan(plan(load(st.live), load(a.candidate))); return 0
    if a.cmd == "review":
        return 0 if review(a.candidate, a.out) else 1
    if a.cmd == "apply":
        return apply(st, a.candidate, a.review, a.approval, a.inject_fault)
    if a.cmd == "rollback":
        return rollback(st, a.backup)
    if a.cmd == "set-bot":
        bots = load(st.runtime); bots[a.bot] = a.status; save(st.runtime, bots); return 0


if __name__ == "__main__":
    sys.exit(main())
