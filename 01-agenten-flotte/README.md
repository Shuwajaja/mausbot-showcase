# 01 · Gated agent fleet ("Agenten-Flotte mit Sicherheitsgurt")

A self-contained simulation of the config pipeline used for a real 25-bot team, on a **synthetic 5-bot fleet**:
gates → independent review → dry-run plan → approval card (hard rules) → backup → apply under an exclusive lock → verify (“No changes”) → rollback.

No real bot names, hosts, IDs or secrets. Models are placeholders (`codex-*`). Python 3 standard library only.

## Run
```bash
./run_demo.sh                      # full story, writes evidence/terminal.txt
python3 tests/test_fleetctl.py     # 9 behaviour tests, writes nothing
```

## What it proves (see `evidence/terminal.txt`)
| Step | Rule | Outcome |
|---|---|---|
| 2–4 | Gates: all bots idle, outside 01:20–03:45 backup window, `goal.lock` free | each violation blocks; apply refused while another process holds the lock |
| 5 | Independent reviewer: no Claude/Opus models, `message_person` stays denied, no secret-like strings | bad candidate gets `REVIEW FAIL`, apply refused |
| 6–7 | Review PASS bound to the candidate's sha256 → apply | `Applied: 10 created, 0 changed, 0 deleted`, second dry-run `No changes.` |
| 8 | 20-minute cooldown after a run | gate blocks 5 min later |
| 9 | Deleting needs an approval card bound to this exact candidate hash | no card / wrong card → refused; matching card → applied |
| 10 | Manual rollback from the automatic backup | live hash back to the pre-change hash |
| 11 | Fault injection (write drops a skill) | verify fails → automatic rollback |

## Files
- `fleetctl.py` – the CLI (gates, plan, review, apply, rollback)
- `scenario/make_scenario.py` – builds the synthetic fleet and candidates
- `evidence/` – `terminal.txt`, `tests.txt`, PNG renders of the terminal output

## Honest limits
This is a simulation of the pattern, not the production tooling. The real team runs on OpenMausBot (third-party, Apache 2.0); this demo does not call it.
