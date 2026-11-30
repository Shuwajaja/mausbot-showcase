#!/usr/bin/env bash
# Runs the full gated-apply story on a synthetic 5-bot fleet and records the output.
set -u
cd "$(dirname "$0")"
S=state; C=scenario/out; E=evidence
rm -rf "$S" "$C"; mkdir -p "$S/live" "$S/runtime" "$S/backups" "$E"
python3 scenario/make_scenario.py "$C"
cp "$C/fleet.base.json" "$S/live/fleet.json"
echo '{"chief":"idle","dev-engineer":"idle","dev-reviewer":"idle","research-scout":"idle","content-pilot":"idle"}' > "$S/runtime/bots.json"
F="python3 fleetctl.py --state $S"
step(){ echo; echo "### $*"; }
export DEMO_NOW="2026-11-28T10:00:00"
{
echo "fleetctl demo  (synthetic fleet, pinned clock)"
step "0. Live fleet sha256"; sha256sum "$S/live/fleet.json" | cut -c1-12
step "1. Candidate A adds 2 shared skills to all 5 bots: dry-run"; $F plan $C/candidate-A-shared-skills.json
step "2. Gate test: a bot is busy"; $F set-bot dev-engineer busy; $F gates; echo "exit=$?"
$F set-bot dev-engineer idle
step "3. Gate test: clock inside the nightly backup window (02:10)"; DEMO_NOW="2026-11-28T02:10:00" $F gates; echo "exit=$?"
step "4. Gate test: another run holds goal.lock"
python3 -c "import fcntl,os,time; fd=os.open('$S/goal.lock',os.O_RDWR|os.O_CREAT); fcntl.flock(fd,fcntl.LOCK_EX); open('$S/holder.ready','w').close(); time.sleep(4)" &
HOLDER=$!; while [ ! -f "$S/holder.ready" ]; do sleep 0.1; done
$F gates; echo "exit=$?"
$F review $C/candidate-A-shared-skills.json --out $S/review-A.json >/dev/null
$F apply $C/candidate-A-shared-skills.json --review $S/review-A.json; echo "exit=$?"
wait $HOLDER; rm -f "$S/holder.ready"
step "5. Independent review rejects a bad candidate (Claude/Opus model, chat tool unlocked)"; $F review $C/candidate-BAD.json --out $S/review-BAD.json; echo "exit=$?"
$F apply $C/candidate-BAD.json --review $S/review-BAD.json; echo "exit=$?"
step "6. Review PASS for candidate A, gates, apply, verify"; $F review $C/candidate-A-shared-skills.json --out $S/review-A.json; $F gates; $F apply $C/candidate-A-shared-skills.json --review $S/review-A.json; echo "exit=$?"
step "7. Second dry-run right after apply"; $F plan $C/candidate-A-shared-skills.json
step "8. Cooldown gate: 5 minutes later"; DEMO_NOW="2026-11-28T10:05:00" $F gates; echo "exit=$?"
export DEMO_NOW="2026-11-28T10:30:00"
step "9. Candidate B deletes a skill: hard rule -> approval card required"
$F review $C/candidate-B-delete-skill.json --out $S/review-B.json
$F apply $C/candidate-B-delete-skill.json --review $S/review-B.json; echo "exit=$?"
step "9b. Card bound to a different candidate is rejected"
echo '{"card_id":"card-demo-1","decision":"approved","candidate_sha256":"0000000000000000"}' > $S/card-wrong.json
$F apply $C/candidate-B-delete-skill.json --review $S/review-B.json --approval $S/card-wrong.json; echo "exit=$?"
step "9c. Card approved for exactly this candidate"
python3 -c "import hashlib,json; h=hashlib.sha256(open('$C/candidate-B-delete-skill.json','rb').read()).hexdigest(); json.dump({'card_id':'card-demo-2','decision':'approved','candidate_sha256':h},open('$S/card-ok.json','w'))"
$F apply $C/candidate-B-delete-skill.json --review $S/review-B.json --approval $S/card-ok.json; echo "exit=$?"
step "10. Manual rollback to the backup taken before step 9c"
$F rollback 20261128T103000; sha256sum "$S/live/fleet.json" | cut -c1-12
step "11. Fault injection: write drops a skill -> verify fails -> automatic rollback"
export DEMO_NOW="2026-11-28T11:00:00"
$F apply $C/candidate-B-delete-skill.json --review $S/review-B.json --approval $S/card-ok.json --inject-fault; echo "exit=$?"
sha256sum "$S/live/fleet.json" | cut -c1-12
step "Done."
} 2>&1 | tee "$E/terminal.txt"
