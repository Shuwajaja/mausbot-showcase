#!/usr/bin/env bash
# Shows the harness method on SYNTHETIC prompts with a local token PROXY (no model calls).
set -u; cd "$(dirname "$0")"; E=evidence; mkdir -p $E
{
echo "### 1. Budget too small for 12 pairs -> hard stop -> NO-RESULT (same failure mode as the real pilot)"
python3 bench.py --budget 1200 --reservation 120 --out $E/run1-small-budget.json
echo; echo "### 2. Budget large enough -> all 12 pairs valid -> proxy result (toy pruner, NOT model tokens)"
python3 bench.py --budget 5000 --reservation 120 --out $E/run2-proxy.json
echo; echo "### 3. Real TokenEconomizer ledger (run 20261128-0745-te-bench)"
python3 bench.py --ledger ledger/real.json --required 12 --out $E/real.json
echo "Official RESULT.md: NO-RESULT, 0 of 12 valid pairs, 218011 of 400000 tokens used."
echo "Per-arm cap 40000 was too low (arms used 41909, 60241, 42996, 44299). Injection proven (fixture sha 659d359bea2f521e521fe988232e3902bc086baff7045cf123d2bcb1e0a4445d). Savings unproven."
} 2>&1 | tee $E/terminal.txt
