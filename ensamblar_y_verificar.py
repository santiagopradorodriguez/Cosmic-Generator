#!/usr/bin/env python3
"""Verificador Maestro de Ensamblaje de los 4 Modulos de Cosmic-Generator V4.0.1 Studio.
Ejecutar desde la carpeta raiz donde descomprimiste los 4 ZIPs:
  python ensamblar_y_verificar.py
"""
from __future__ import annotations

import os
import py_compile
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

REQUIRED_MODULES = [
    ("MODULO 1 (Audio & Sync-Lock)",      "src/audio/word_aligner_v35.py",      "tests/test_mod1_audio_sync.py"),
    ("MODULO 2 (Motor Visual 22 Motores)","src/core/multistem_compositor.py",   "tests/test_mod2_visual_engine.py"),
    ("MODULO 3 (Backend API & Render)",   "api/server.py",                      "tests/test_mod3_backend_api.py"),
    ("MODULO 4 (Web Frontend Zero-CDN)",  "web/index.html",                     "tests/test_mod4_web_frontend.py"),
]


def main():
    print("\n=== ENSAMBLAJE Y VERIFICACION — COSMIC GENERATOR V4.0.1 (4 MODULOS) ===")

    # 1. Check presence of all 4 modules
    missing = []
    for name, sentinel, _ in REQUIRED_MODULES:
        p = os.path.join(ROOT, sentinel)
        if os.path.isfile(p):
            print(f"  [OK] {name} detectado ({sentinel})")
        else:
            print(f"  [FALTA] {name} — no se encontro {sentinel}")
            missing.append(name)
    if missing:
        print("\n[ERROR] Descomprimi los 4 ZIPs en la MISMA carpeta raiz antes de continuar.")
        sys.exit(1)

    # 2. Compile EVERY Python file across all 4 modules
    pyc_tmp = os.path.join(ROOT, ".verify_pyc_tmp")
    if os.path.exists(pyc_tmp):
        shutil.rmtree(pyc_tmp)
    os.makedirs(pyc_tmp, exist_ok=True)
    py_cnt = 0
    try:
        for r, dirs, fs in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".verify_pyc_tmp", "STUDIO_PROJECTS", "RENDERS", ".git")]
            for fn in sorted(fs):
                if fn.endswith(".py"):
                    py_compile.compile(os.path.join(r, fn), cfile=os.path.join(pyc_tmp, f"m_{py_cnt}.pyc"), doraise=True)
                    py_cnt += 1
        print(f"  [OK] Compilacion global: {py_cnt} archivos Python sin errores de sintaxis.")
    finally:
        shutil.rmtree(pyc_tmp, ignore_errors=True)

    # 3. Execute all 4 module test suites sequentially
    for name, _, test_rel in REQUIRED_MODULES:
        tp = os.path.join(ROOT, test_rel)
        print(f"\n--- Ejecutando {test_rel} ---")
        res = subprocess.run([sys.executable, tp], cwd=ROOT, capture_output=True, text=True)
        if res.stdout.strip():
            print(" ", res.stdout.strip().replace("\n", "\n  "))
        if res.returncode != 0:
            print(f"[FALLO] {name}:\n{res.stderr}")
            sys.exit(res.returncode)

    print("\n======================================================================")
    print("  [ENSAMBLAJE 100% FUNCIONAL] Los 4 modulos integrados pasaron QA!")
    print("  Siguiente paso: pip install -r requirements_studio.txt && python run_studio.py")
    print("======================================================================\n")


if __name__ == "__main__":
    main()
