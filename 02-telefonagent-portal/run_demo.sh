#!/usr/bin/env bash
# Seed synthetic data, type-check, build, start the portal on 127.0.0.1:3123, run checks, stop.
set -u
cd "$(dirname "$0")"; E="$PWD/evidence"; mkdir -p "$E"; cd portal
{
echo "### seed (synthetic, deterministic)"; node data/seed.mjs
echo; echo "### typecheck"; npx tsc --noEmit && echo "tsc: 0 errors"
echo; echo "### build"; npx next build 2>&1 | grep -E "Compiled|Route|/portal|/login|error" 
echo; echo "### start (127.0.0.1 only)"
if curl -s -o /dev/null http://127.0.0.1:3123/; then echo "port 3123 already in use, aborting"; exit 1; fi
setsid ./node_modules/.bin/next start -p 3123 -H 127.0.0.1 > /tmp/portal-demo.log 2>&1 & PID=$!
for i in $(seq 1 40); do curl -s -o /dev/null http://127.0.0.1:3123/ && break; sleep 0.5; done
echo "server pid $PID up"
echo; echo "### checks"; python3 scripts/check.py "$E"; RC=$?
kill -- -$PID 2>/dev/null; wait $PID 2>/dev/null; sleep 1
if curl -s -o /dev/null http://127.0.0.1:3123/; then echo "WARNING: server still running"; else echo "server stopped"; fi; echo "checks exit=$RC"
} 2>&1 | tee "$E/terminal.txt"
