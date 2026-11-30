# TokenEconomizer benchmark handoff

The detached coordinator started as a process group. Status was checked with `./check.sh` in the run directory (`20261128-0745-te-bench`). Final outputs are RESULT.md, ledger.json and MANIFEST.sha256 in this directory. Expected end is the first budget stop or completion of all 12 pairs, by 11:30 Berlin.

Treatment calibration consumed 14,307 input and 5 output tokens. The first-turn rollout developer input contains the exact expected fixture text (SHA-256 659d359bea2f521e521fe988232e3902bc086baff7045cf123d2bcb1e0a4445d). The event stream also matched; thread/read alone did not. Baseline used 13,877 input and 5 output, with neither marker nor plugin hook. Raw usage reconciled in both. Pilot 2's initial input was 14,310. No context-window change was tested. The treatment fold was present. The two calibration processes exited zero.

Frozen configuration/evidence manifest SHA-256 f92566e838b33ecb09274646af3a6ece9eb6e72b6abbf6290602bbd20879fd7a. Production configuration SHA-256 b748ceda3317fdee939ce012fd20e8e44c827b965419835d28ddf0fbb06c9305. Both benchmark arms use the same literal search, file reading and answer-writing interfaces over the pinned export. No model-supplied command is evaluated by the harness.

The gate reserves max(65000, largest observed arm + 25000) per arm, twice before each pair, within 360000. The other 40000 form the safety buffer. Usage crossing 40000 (30000 for calibration) triggers interruption and process-group termination. Protection is post-response and conditional on single responses staying within 65000. First-run evidence remains under its numbered filenames.
