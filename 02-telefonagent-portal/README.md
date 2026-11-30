# 02 · Read-only customer portal for an AI phone agent (Next.js + TypeScript)

Read-only portal over **synthetic** call data for two fictitious tenants. Shows the data side of the phone/chat agent pilot:
callbacks with case numbers, “number unconfirmed” and “handoff to human” flags, refused actions (e.g. “delete all customer data”) logged, and **only approved FAQ entries** (an unapproved draft never appears).

- Next.js 16 (App Router) + TypeScript (strict), server components.
- Storage: **SQLite via `node:sqlite`, one database file per tenant**. Docker is not available on this box, so local Supabase was **not** used; the per-tenant file stands in for per-tenant isolation (in Supabase this would be RLS policies).
- The session tenant comes only from a cookie; the data layer opens only that tenant's DB, read-only. Demo sign-in has no password (synthetic users).
- Phone numbers use the non-existent area code `000`.

## Run
```bash
cd portal && npm install       # first time only
cd .. && ./run_demo.sh          # seed, tsc, build, start on 127.0.0.1:3123, 7 checks, screenshots, stop
```
Manual: `cd portal && node data/seed.mjs && npm run build && npm start` → http://127.0.0.1:3123

## Evidence (`evidence/`)
- `terminal.txt` – seed, `tsc: 0 errors`, build, 7/7 checks
- `portal-desktop-1440.png`, `portal-mobile-390.png`, `portal-cross-tenant-403.png`

## Honest limits
- The 403 is a rendered page with HTTP status 200; the isolation is enforced in the data layer, and the checks confirm no foreign rows in the HTML.
- No voice/phone part here; the voice pilot is a separate local project (last tests 13.11.2026).
- No Supabase, no AWS, nothing deployed.
