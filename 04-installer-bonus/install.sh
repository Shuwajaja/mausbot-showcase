#!/usr/bin/env bash
# Idempotent installer PROTOTYPE for an agent-team host, run against a throwaway root dir.
# It renders the target state into --root (nothing touches the real system: no ufw, no
# tailscale, no systemd calls). Each phase compares desired vs actual, skips matches,
# backs up what it replaces, and a second run must report "No changes".
set -euo pipefail
ROOT=""; MODE=apply; EXPOSE="serve"
while [ $# -gt 0 ]; do case "$1" in
  --root) ROOT="$2"; shift 2;; --dry-run) MODE=dry; shift;; --rollback) MODE=rollback; shift;;
  --expose) EXPOSE="$2"; shift 2;; *) echo "unknown arg $1"; exit 2;; esac; done
[ -n "$ROOT" ] || { echo "need --root DIR"; exit 2; }
case "$ROOT" in /|/etc|/usr|/home|/root) echo "refusing real system path $ROOT"; exit 2;; esac
mkdir -p "$ROOT"; BK="$ROOT/.installer-backup"; CHANGES=0

phase(){ echo "== phase: $1"; }
want_file(){ # want_file PATH MODE CONTENT
  local p="$ROOT/$1" m="$2" c="$3"
  if [ -f "$p" ] && [ "$(cat "$p")" = "$c" ] && [ "$(stat -c %a "$p")" = "$m" ]; then echo "  ok      $1"; return; fi
  CHANGES=$((CHANGES+1))
  if [ $MODE = dry ]; then echo "  would   write $1 ($m)"; return; fi
  if [ -f "$p" ]; then mkdir -p "$BK/$(dirname "$1")"; cp -p "$p" "$BK/$1"; fi
  mkdir -p "$(dirname "$p")"; printf '%s\n' "$c" > "$p.tmp"; chmod "$m" "$p.tmp"; mv "$p.tmp" "$p"
  echo "  changed $1 ($m)"
}
want_dir(){ local p="$ROOT/$1" m="$2"
  if [ -d "$p" ] && [ "$(stat -c %a "$p")" = "$m" ]; then echo "  ok      $1/"; return; fi
  CHANGES=$((CHANGES+1)); [ $MODE = dry ] && { echo "  would   mkdir $1/ ($m)"; return; }
  mkdir -p "$p"; chmod "$m" "$p"; echo "  changed $1/ ($m)"; }

if [ $MODE = rollback ]; then
  [ -d "$BK" ] || { echo "no backup to roll back"; exit 1; }
  (cd "$BK" && find . -type f) | while read -r f; do cp -p "$BK/$f" "$ROOT/$f"; echo "  restored ${f#./}"; done
  exit 0
fi

phase "preflight"
[ "$EXPOSE" = "serve" ] || { echo "  REFUSED: exposure '$EXPOSE' is not allowed (only tailnet 'serve', never public funnel)"; exit 3; }
echo "  ok      exposure=serve (tailnet only)"

phase "identity"
want_dir srv/team 750
want_dir srv/team/state 700
want_dir srv/team/secrets 700

phase "network (rendered rules, not executed)"
want_file etc/firewall/rules.conf 644 "default incoming deny
default outgoing allow
allow 22/tcp
allow 22/tcp (v6)"
want_file etc/fail2ban/jail.local 644 "[sshd]
enabled = true
maxretry = 5"
want_file etc/docker/daemon.json 644 '{"ip": "127.0.0.1"}'

phase "exposure"
want_file etc/tailscale/serve.json 644 '{"mode": "serve", "funnel": false, "https": 8443, "proxy": "http://127.0.0.1:8787"}'

phase "schedules"
want_file etc/cron.d/team-backup 644 "0 3 * * * team /srv/team/bin/backup.sh"

phase "secrets (placeholders only, filled by a human later)"
want_file srv/team/secrets/README 600 "Put provider keys here by hand (umask 077). Never pass them as arguments or log them."

if [ $CHANGES -eq 0 ]; then echo "No changes."; else
  [ $MODE = dry ] && echo "Plan: $CHANGES change(s)." || echo "Applied: $CHANGES change(s)."; fi
