# (C) Rebeldia Cosmica | Cosmic Generator V6.0 Final — Entrypoint CLI & API
import os, sys, runpy
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from render.stable.render_v3_cinema import (
    PhysicsMultiverseV4,
    generar_video_cinema_v3,
    generar_video_cinema_v4,
    generar_video_cinema_v5,
    generar_video_cinema_v6,
    load_preset_config,
    render_preview_burst,
    render_preview_frame,
)

if __name__ == "__main__":
    target = os.path.join(os.path.dirname(__file__), "render_v3_cinema.py")
    runpy.run_path(target, run_name="__main__")
