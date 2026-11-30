"""Behaviour tests for fleetctl: each refusal path and each success path."""
import json, os, subprocess, sys, tempfile, unittest, hashlib, fcntl
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CTL = os.path.join(HERE, "fleetctl.py")

def run(state, *args, now="2026-11-28T10:00:00"):
    env = dict(os.environ, DEMO_NOW=now)
    return subprocess.run([sys.executable, CTL, "--state", state, *args], capture_output=True, text=True, env=env)

class FleetTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.s = os.path.join(self.d, "state"); self.c = os.path.join(self.d, "c")
        for sub in ("live", "runtime", "backups"):
            os.makedirs(os.path.join(self.s, sub))
        subprocess.run([sys.executable, os.path.join(HERE, "scenario", "make_scenario.py"), self.c], check=True)
        with open(os.path.join(self.c, "fleet.base.json")) as f:
            open(os.path.join(self.s, "live", "fleet.json"), "w").write(f.read())
        json.dump({b: "idle" for b in ["chief", "dev-engineer", "dev-reviewer", "research-scout", "content-pilot"]},
                  open(os.path.join(self.s, "runtime", "bots.json"), "w"))
        self.A = os.path.join(self.c, "candidate-A-shared-skills.json")
        self.B = os.path.join(self.c, "candidate-B-delete-skill.json")

    def review(self, cand, name):
        out = os.path.join(self.d, name); run(self.s, "review", cand, "--out", out); return out

    def live_sha(self):
        return hashlib.sha256(open(os.path.join(self.s, "live", "fleet.json"), "rb").read()).hexdigest()

    def test_apply_creates_and_verifies(self):
        r = run(self.s, "apply", self.A, "--review", self.review(self.A, "ra.json"))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Applied: 10 created, 0 changed, 0 deleted.", r.stdout)
        self.assertIn("No changes.", run(self.s, "plan", self.A).stdout)

    def test_busy_bot_blocks(self):
        run(self.s, "set-bot", "dev-engineer", "busy")
        r = run(self.s, "apply", self.A, "--review", self.review(self.A, "ra.json"))
        self.assertEqual(r.returncode, 3)

    def test_backup_window_blocks(self):
        r = run(self.s, "apply", self.A, "--review", self.review(self.A, "ra.json"), now="2026-11-28T02:10:00")
        self.assertEqual(r.returncode, 3)

    def test_lock_blocks(self):
        fd = os.open(os.path.join(self.s, "goal.lock"), os.O_RDWR | os.O_CREAT)
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            r = run(self.s, "apply", self.A, "--review", self.review(self.A, "ra.json"))
            self.assertEqual(r.returncode, 2)
        finally:
            os.close(fd)

    def test_bad_candidate_rejected_by_review(self):
        bad = os.path.join(self.c, "candidate-BAD.json")
        r = run(self.s, "apply", bad, "--review", self.review(bad, "rb.json"))
        self.assertEqual(r.returncode, 4)

    def test_review_bound_to_candidate(self):
        r = run(self.s, "apply", self.B, "--review", self.review(self.A, "ra.json"))
        self.assertEqual(r.returncode, 4)

    def test_delete_needs_matching_card(self):
        rv = self.review(self.B, "rb.json")
        before = self.live_sha()
        self.assertEqual(run(self.s, "apply", self.B, "--review", rv).returncode, 5)
        self.assertEqual(self.live_sha(), before)
        card = os.path.join(self.d, "card.json")
        h = hashlib.sha256(open(self.B, "rb").read()).hexdigest()
        json.dump({"card_id": "t", "decision": "approved", "candidate_sha256": h}, open(card, "w"))
        self.assertEqual(run(self.s, "apply", self.B, "--review", rv, "--approval", card).returncode, 0)

    def test_fault_triggers_auto_rollback(self):
        before = self.live_sha()
        r = run(self.s, "apply", self.A, "--review", self.review(self.A, "ra.json"), "--inject-fault")
        self.assertEqual(r.returncode, 6)
        self.assertEqual(self.live_sha(), before)

    def test_cooldown(self):
        run(self.s, "apply", self.A, "--review", self.review(self.A, "ra.json"))
        self.assertEqual(run(self.s, "gates", now="2026-11-28T10:05:00").returncode, 1)
        self.assertEqual(run(self.s, "gates", now="2026-11-28T10:25:00").returncode, 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
