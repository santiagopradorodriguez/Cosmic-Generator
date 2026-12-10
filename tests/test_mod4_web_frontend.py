#!/usr/bin/env python3
"""Verificacion automatizada del MODULO 4 (Frontend Web Comercial 100% Local Zero-CDN)."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")

required = [
    "index.html",
    "styles.css",
    "js/api.js",
    "js/app.js",
    "js/sync_editor.js",
    "js/timeline_view.js",
]
for rel in required:
    fp = os.path.join(WEB, rel)
    assert os.path.isfile(fp) and os.path.getsize(fp) > 200, f"Falta o vacio: web/{rel}"

html = open(os.path.join(WEB, "index.html"), "r", encoding="utf-8").read()
css = open(os.path.join(WEB, "styles.css"), "r", encoding="utf-8").read()

# Strict ZERO external CDN policy (so IDE preview / offline always renders 100% styled!)
assert "http://" not in html and "https://" not in html, "CDN externo detectado en web/index.html!"
assert "http://" not in css and "https://" not in css, "CDN externo detectado en web/styles.css!"
assert "/static/styles.css" in html
assert "/static/js/app.js" in html
assert "@font-face" in css and "/fonts/" in css
assert ".hidden" in css and "!important" in css

# Check all key DOM IDs referenced by app.js exist in index.html
app_js = open(os.path.join(WEB, "js/app.js"), "r", encoding="utf-8").read()
dom_ids = set(re.findall(r"\$\('([A-Za-z0-9_]+)'\)", app_js))
missing_ids = [did for did in sorted(dom_ids) if f'id="{did}"' not in html]
assert not missing_ids, f"IDs usados en app.js pero ausentes en index.html: {missing_ids}"

# Check Plans & Precios modal + 3-tier pricing ladder
for token in ["btnOpenPlans", "plansModal", "btnClosePlans", "Free Preview", "Single Release Pack", "Studio / Sello Pro", "$0", "$49", "$179"]:
    assert token in html, f"Falta elemento de Planes en index.html: {token}"
for css_cls in [".modal-backdrop", ".modal-card", ".plans-grid", ".plan-card.featured"]:
    assert css_cls in css, f"Falta estilo {css_cls} en styles.css"

# Check Outro Card & Export Config JSON wiring
api_js = open(os.path.join(WEB, "js/api.js"), "r", encoding="utf-8").read()
assert 'id="toggleOutroCard"' in html and "Outro Card (3s final)" in html
assert "outro_card" in app_js
assert 'id="btnExportConfig"' in html and "export-config" in api_js

# Check Sync-Lock keyboard shortcuts
sync_js = open(os.path.join(WEB, "js/sync_editor.js"), "r", encoding="utf-8").read()
for key_tok in ["Space", "ArrowLeft", "ArrowRight", "KeyS"]:
    assert key_tok in sync_js, f"Falta atajo de teclado {key_tok} en sync_editor.js"

print(f"[PASS] MODULO 4 (Web Studio Zero-CDN, {len(dom_ids)} DOM hooks validados) — 100% VERIFICADO!")
