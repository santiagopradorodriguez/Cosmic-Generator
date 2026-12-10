#!/usr/bin/env python3
"""Lanzador 1-clic de Cosmic-Generator V4.0 Web Studio (FastAPI + Uvicorn)."""
from __future__ import annotations

import argparse
import os
import sys
import threading
import time
import webbrowser

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)


def main():
    ap = argparse.ArgumentParser(description="Inicia Cosmic-Generator V4.0 Web Studio")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    try:
        import fastapi  # noqa: F401
        import uvicorn
    except ImportError:
        print("\n[!] Faltan dependencias del Web Studio.")
        print("    Instala con:  pip install -r requirements_studio.txt\n")
        sys.exit(1)

    url = f"http://{args.host}:{args.port}"
    print("\n=== COSMIC GENERATOR WEB STUDIO V4.0 ===")
    print(f"  Abriendo cabina comercial en: {url}")
    print(f"  Documentacion OpenAPI:        {url}/docs\n")

    if not args.no_browser:
        def _open():
            time.sleep(1.2)
            webbrowser.open(url)
        threading.Thread(target=_open, daemon=True).start()

    uvicorn.run("api.server:app", host=args.host, port=args.port, reload=False)


if __name__ == "__main__":
    main()
