#!/usr/bin/env python3
"""Builds the synthetic fleet and candidate configs used by run_demo.sh (no real data)."""
import copy, json, os, sys
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
deny = ["message_person", "send_email", "computer_use"]
base = {"bots": {
    "chief":          {"role": "chief",    "model": "codex-medium", "skills": ["routing"],      "toolDeny": ["computer_use"]},
    "dev-engineer":   {"role": "builder",  "model": "codex-medium", "skills": ["tests-first"],  "toolDeny": deny},
    "dev-reviewer":   {"role": "reviewer", "model": "codex-high",   "skills": ["review-diff"],  "toolDeny": deny},
    "research-scout": {"role": "research", "model": "codex-low",    "skills": ["web-research"], "toolDeny": deny},
    "content-pilot":  {"role": "content",  "model": "codex-low",    "skills": ["style-guide"],  "toolDeny": deny},
}}
def dump(name, d):
    with open(os.path.join(out, name), "w") as f:
        json.dump(d, f, indent=2, sort_keys=True); f.write("\n")
dump("fleet.base.json", base)
a = copy.deepcopy(base)
for cfg in a["bots"].values():
    cfg["skills"] = cfg["skills"] + ["shared-rules", "handoff-format"]
dump("candidate-A-shared-skills.json", a)
bad = copy.deepcopy(a)
bad["bots"]["dev-engineer"]["model"] = "claude-opus"
bad["bots"]["content-pilot"]["toolDeny"] = ["send_email"]
dump("candidate-BAD.json", bad)
b = copy.deepcopy(a)
b["bots"]["research-scout"]["skills"].remove("web-research")
dump("candidate-B-delete-skill.json", b)
