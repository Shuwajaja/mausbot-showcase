#!/usr/bin/env python3
"""Render a text file (terminal capture) to a PNG via headless Chrome. Usage: term2png.py in.txt out.png [title] [start_line] [end_line]"""
import html, sys
from playwright.sync_api import sync_playwright
src, dst = sys.argv[1], sys.argv[2]
title = sys.argv[3] if len(sys.argv) > 3 else src
lines = open(src).read().splitlines()
a = int(sys.argv[4]) if len(sys.argv) > 4 else 1
b = int(sys.argv[5]) if len(sys.argv) > 5 else len(lines)
body = []
for l in lines[a-1:b]:
    e = html.escape(l)
    for word, col in (("[PASS]", "#3fb950"), ("[FAIL]", "#f85149"), ("REFUSED", "#f85149"), ("VERIFY OK", "#3fb950"), ("VERIFY FAILED", "#f85149"), ("ALL PASS", "#3fb950"), ("BLOCKED", "#f85149"), ("No changes.", "#3fb950")):
        e = e.replace(word, f'<span style="color:{col};font-weight:600">{word}</span>')
    if l.startswith("###"):
        e = f'<span style="color:#58a6ff;font-weight:600">{e}</span>'
    body.append(e)
page = f"""<html><body style="margin:0;background:#0d1117"><div style="padding:18px 22px;font:13px/1.45 'DejaVu Sans Mono',monospace;color:#c9d1d9">
<div style="color:#8b949e;margin-bottom:10px">$ {html.escape(title)}</div><pre style="margin:0;white-space:pre-wrap">{chr(10).join(body)}</pre></div></body></html>"""
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = br.new_page(viewport={"width": 900, "height": 400}, device_scale_factor=2)
    pg.set_content(page); pg.screenshot(path=dst, full_page=True); br.close()
print(dst)
