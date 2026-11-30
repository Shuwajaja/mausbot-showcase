#!/usr/bin/env bash
set -u; cd "$(dirname "$0")"
for d in 01-agenten-flotte 02-telefonagent-portal 03-token-benchmark 04-installer-bonus; do echo "===== $d"; "./$d/run_demo.sh" > /dev/null 2>&1; echo "exit=$? (see $d/evidence/terminal.txt)"; done
