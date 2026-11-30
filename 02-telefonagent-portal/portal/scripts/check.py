#!/usr/bin/env python3
"""HTTP + browser checks against the local portal (127.0.0.1 only). Writes screenshots to ../evidence."""
import sys, urllib.request, http.cookiejar
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3123"
EV = sys.argv[1]
results = []
def check(name, cond):
    results.append((name, cond)); print(f"[{'PASS' if cond else 'FAIL'}] {name}")

def get(path, tenant_cookie=None):
    req = urllib.request.Request(BASE + path)
    if tenant_cookie: req.add_header("Cookie", f"demo_tenant={tenant_cookie}")
    with urllib.request.urlopen(req) as r: return r.status, r.read().decode()

s, h = get("/portal/demo-schreinerei", "demo-schreinerei")
check("own tenant sees its portal (Schreinerei Musterholz)", "Schreinerei Musterholz" in h)
check("own tenant sees its own Vorgang numbers (MH-2026-...)", "MH-2026-" in h)
check("no rows of the other tenant leak (no BH-2026-...)", "BH-2026-" not in h and "Beispielhof" not in h)
check("unapproved FAQ draft is never shown", "Winter-Aktion" not in h)
s, h = get("/portal/demo-pension", "demo-schreinerei")
check("cross-tenant URL with foreign session -> 403 page (HTTP 200), no data", "403" in h and "BH-2026-" not in h and "MH-2026-" not in h)
s, h = get("/portal/demo-pension")
check("no session -> 403 page (HTTP 200), no data", "403" in h and "BH-2026-" not in h)
s, h = get("/portal/demo-pension", "demo-pension")
check("second tenant sees only its own data", "BH-2026-" in h and "MH-2026-" not in h)

with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    for name, vp in (("desktop-1440", {"width": 1440, "height": 900}), ("mobile-390", {"width": 390, "height": 844})):
        ctx = br.new_context(viewport=vp, device_scale_factor=2 if "mobile" in name else 1)
        pg = ctx.new_page(); pg.goto(BASE + "/login/demo-schreinerei"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=f"{EV}/portal-{name}.png", full_page=True); ctx.close()
    ctx = br.new_context(viewport={"width": 1000, "height": 500})
    pg = ctx.new_page(); pg.goto(BASE + "/login/demo-schreinerei"); pg.goto(BASE + "/portal/demo-pension")
    pg.screenshot(path=f"{EV}/portal-cross-tenant-403.png"); br.close()
print(f"{sum(c for _, c in results)}/{len(results)} checks passed")
sys.exit(0 if all(c for _, c in results) else 1)
