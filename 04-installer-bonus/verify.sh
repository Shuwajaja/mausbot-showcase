#!/usr/bin/env bash
# Checks the rendered target state against the house rules.
R="$1"; FAIL=0
chk(){ if eval "$2"; then echo "[PASS] $1"; else echo "[FAIL] $1"; FAIL=1; fi; }
chk "firewall: deny incoming by default" "grep -qx 'default incoming deny' $R/etc/firewall/rules.conf"
chk "firewall: only port 22/tcp allowed" "[ \"\$(grep '^allow' $R/etc/firewall/rules.conf | grep -v '^allow 22/tcp' | wc -l)\" = 0 ]"
chk "exposure: funnel disabled" "grep -q '\"funnel\": false' $R/etc/tailscale/serve.json"
chk "exposure: proxies to 127.0.0.1 only" "grep -q '127.0.0.1' $R/etc/tailscale/serve.json"
chk "docker binds to 127.0.0.1 (docker can bypass ufw)" "grep -q '127.0.0.1' $R/etc/docker/daemon.json"
chk "secrets dir is 0700" "[ \"\$(stat -c %a $R/srv/team/secrets)\" = 700 ]"
chk "no secret-like strings in rendered files" "! grep -rEq 'sk-[A-Za-z0-9]{16,}|api[_-]?key *=|password *=' $R/etc $R/srv"
exit $FAIL
