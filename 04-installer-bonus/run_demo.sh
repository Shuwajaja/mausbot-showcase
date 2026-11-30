#!/usr/bin/env bash
# Runs the installer against a throwaway directory: dry-run, apply, re-apply, tamper, verify, rollback.
set -u; cd "$(dirname "$0")"; E=evidence; mkdir -p $E
R=$(mktemp -d /tmp/installer-demo.XXXX)
{
echo "### target root: throwaway dir under /tmp (no real system paths)"
echo "### 1. refuse a real system path"; ./install.sh --root /etc; echo "exit=$?"
echo; echo "### 2. refuse public exposure (funnel)"; ./install.sh --root $R --expose funnel; echo "exit=$?"
echo; echo "### 3. dry-run"; ./install.sh --root $R --dry-run; echo "exit=$?"
echo; echo "### 4. apply"; ./install.sh --root $R; echo "exit=$?"
echo; echo "### 5. second apply must be idempotent"; ./install.sh --root $R
echo; echo "### 6. verify against house rules"; ./verify.sh $R; echo "exit=$?"
echo; echo "### 7. drift: someone opens port 80 by hand"; echo "allow 80/tcp" >> $R/etc/firewall/rules.conf; ./verify.sh $R; echo "exit=$?"
echo; echo "### 8. re-apply repairs drift (old file backed up)"; ./install.sh --root $R | grep -E "changed|Applied|No changes"; ./verify.sh $R >/dev/null && echo "verify: all PASS"
echo; echo "### 9. rollback restores the file that was replaced (the drifted one) - proves the backup/restore path"; ./install.sh --root $R --rollback; grep -c '^allow 80' $R/etc/firewall/rules.conf | sed 's/^/port-80 lines after rollback: /'
} 2>&1 | tee $E/terminal.txt
rm -rf "$R"
