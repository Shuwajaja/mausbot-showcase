# 04 · Idempotent host installer prototype (bonus)

Renders the target state of an agent-team host into a **throwaway directory** (no ufw, tailscale or systemd calls, no real system paths): firewall rules with deny-by-default and only 22/tcp, fail2ban, Docker bound to 127.0.0.1, tailnet-only exposure (funnel refused), backup cron, secrets dir 0700.

## Run
```bash
./run_demo.sh       # refuse /etc, refuse funnel, dry-run, apply, idempotent re-apply, verify, drift, repair, rollback
```

## Honest limits
Prototype only: it writes files into a temp root. It has not configured a real host or VM. The real installer design (D1) is still a draft.
