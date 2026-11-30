# 03 · Paired token benchmark harness (method demo)

Shows the method behind the real TokenEconomizer comparison: paired A/B runs, alternating order, a per-request reservation checked **before** dispatch, hard stop at the budget, pairs only valid if both halves finish, and **NO-RESULT** when there are fewer valid pairs than required.

The bundled runner also has a local proxy (4 characters ≈ 1 token) over 12 synthetic prompts, with a toy prompt pruner as “treatment”. Those proxy numbers say nothing about real token savings.

## Run
```bash
./run_demo.sh      # run 1: small budget -> NO-RESULT; run 2: proxy only; step 3: real ledger
python3 bench.py --ledger ledger/real.json --required 12 --out evidence/real.json
```

## Status of real figures (28.11.2026, Europe/Berlin)

The real comparison ran on 28.11.2026 (run folder `20261128-0745-te-bench`). Official result: **NO-RESULT**. Savings remain unproven. No savings figure is reported.

- Valid pairs: **0 of 12**. Only two pairs were started; all four arms finished incomplete.
- Tokens used: **218,011 of 400,000** (includes calibration).
- Cause: the per-arm cap of 40,000 was too low. The four attempted arms used 41,909, 60,241, 42,996 and 44,299 input tokens (about 42,000–60,000).
- Injection: proven on the treatment arm. The first-turn input contained the expected fixture, SHA-256 `659d359bea2f521e521fe988232e3902bc086baff7045cf123d2bcb1e0a4445d`. Baseline had no such marker.
- A proper 12-pair run needs about 1.5 million tokens with an 80,000 per-arm cap, or a smaller protocol. (`RESULT.md` also records a descriptive estimate of 1,167,096 tokens if the interrupted pattern had continued.)

Sources: `ledger/real.json` and the run’s `RESULT.md` (copy under `ledger/raw/`).
