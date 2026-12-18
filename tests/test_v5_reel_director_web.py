#!/usr/bin/env python3
"""Automated QA test for Cosmic-Generator V5.2:
- Real rotating-hypercube eye sting MP4 & GIF + Official EP Cover Art
- Vertical 9:16 Reel safe-zone kinetic typography (zero clipped pixels)
- 2-Beat Outro (EP Cover Card + Pure Black Eye Watermark Sting)
- Distinct EP Trilogy Synesthetic Palettes (solar_emerald, solar_twilight, martian_dusk)
- Explicit palette preservation bug fix (never overwritten by Chica Lunar purple)
- LLM Director V5 (gemini-4-helium primary) schema validation
- Colab notebook JSON validity & GitHub Pages docs structure
"""
import json
import os
import sys
import tempfile
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "src"))

from ai.llm_director_v5 import DEFAULT_PRIMARY_MODEL, validate_llm_direction_payload
from audio.lyrics_kinetic_v3 import KineticLyricsV3
from core.palette_engine import COMMERCIAL_PRESETS
from core.synesthetic_ai_brain import ALL_20_ENGINES
from pipeline.config_presets import pick_best_reel_hooks, resolve_palette_and_postfx, resolve_target_spec
from pipeline.frame_engine import draw_black_eye_sting_frame, draw_outro_card_overlay

# 1. Branding & EP Cover assets
eye_mp4 = os.path.join(ROOT, "assets", "branding", "rebeldia_cosmica_eye_sting.mp4")
ep_cov = os.path.join(ROOT, "assets", "ep_marte", "portada_ep_te_va_a_llevar_a_marte.jpg")
docs_gif = os.path.join(ROOT, "docs", "assets", "rebeldia_cosmica_logo_spin.gif")
assert os.path.isfile(eye_mp4) and os.path.getsize(eye_mp4) > 100000
assert os.path.isfile(ep_cov) and os.path.getsize(ep_cov) > 50000
assert os.path.isfile(docs_gif) and os.path.getsize(docs_gif) > 50000
gif_im = Image.open(docs_gif)
assert getattr(gif_im, "n_frames", 1) >= 24, f"Expected >=24 GIF frames, got {getattr(gif_im, 'n_frames', 1)}"

# 2. EP Synesthetic Palettes & Explicit Palette Preservation (no purple overwrite!)
for pname in ("solar_emerald", "solar_twilight", "martian_dusk"):
    assert pname in COMMERCIAL_PRESETS, f"Missing preset {pname}"

fake_purple_plan = {
    "auto_color": {
        "palette": {
            "base_bg": "#060412",
            "primary": "#00F0FF",
            "secondary": "#7B2CBF",
            "accent": "#FF1E9E",
        }
    }
}
explicit_cfg = {
    "preset": "auto",
    "palette": {"mode": "explicit", "base_bg": "#030804", "primary": "#2EE86C", "secondary": "#0C6639", "accent": "#F4C430"},
}
resolved_pal, _ = resolve_palette_and_postfx(explicit_cfg, fake_purple_plan)
assert resolved_pal["primary"] == "#2EE86C", f"Explicit green palette was overwritten: {resolved_pal}"
preset_pal, _ = resolve_palette_and_postfx({"preset": "martian_dusk"}, fake_purple_plan)
assert preset_pal["primary"] == "#FF5A1F", f"Martian preset mismatch: {preset_pal}"

# 3. Vertical 9:16 safe-zone lyrics (zero cut-off text)
segs = [
    {
        "start": 1.0,
        "end": 4.5,
        "text": "Sol Soledad ilumina la oscuridad infinita",
        "words": [
            {"text": "Sol", "start": 1.0, "end": 1.5},
            {"text": "Soledad", "start": 1.5, "end": 2.1},
            {"text": "ilumina", "start": 2.1, "end": 2.7},
            {"text": "la", "start": 2.7, "end": 3.0},
            {"text": "oscuridad", "start": 3.0, "end": 3.7},
            {"text": "infinita", "start": 3.7, "end": 4.5},
        ],
    }
]
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
    json.dump({"segments": segs}, tf)
    tmp_lrc = tf.name

try:
    w, h = 1080, 1920
    kl = KineticLyricsV3(lyrics_path=tmp_lrc, audio_data={"total_frames": 240, "tempo": 120.0}, fps=24)
    blank = np.zeros((h, w, 3), dtype=np.uint8)
    out = kl.draw(blank, t=3.2, vocal=0.8, other=0.6, primary_bgr=(108, 232, 46))
    ys, xs = np.where(out.max(axis=2) > 40)
    assert len(xs) > 500
    assert xs.min() >= int(w * 0.04) and xs.max() <= int(w * 0.90)
    assert ys.min() >= int(h * 0.14) and ys.max() <= int(h * 0.78)
finally:
    os.unlink(tmp_lrc)

# 4. 2-Beat Outro: EP Cover Card + Pure Black Eye Watermark Sting
outro = draw_outro_card_overlay(np.zeros((960, 540, 3), dtype=np.uint8), "Sol Soledad", "Rebeldia Cosmica", cover_path=ep_cov, alpha=1.0)
assert outro.shape == (960, 540, 3) and outro.max() > 150
sting = draw_black_eye_sting_frame(540, 960, sting_t=1.0, sting_duration=2.4)
assert sting.shape == (960, 540, 3)
assert int(sting[5, 5].max()) == 0, "Black eye sting corner must be pure #000000!"
assert int(sting[:, :, 1].max()) > 120, "Neon green eye must be visible in sting frame!"

# 5. Gemini 4 Helium default & schema validator
assert DEFAULT_PRIMARY_MODEL == "gemini-4-helium"
raw_llm = {
    "concept": "Solar emerald sacred geometry",
    "art_mode": "cinema_hdr",
    "neon_level": "high",
    "section_direction": {
        "1": {"primary_engine": "LIGHT_GATE_TUNNEL", "overlay_engine": "QUANTUM_ORBITALS", "camera_intensity": 0.8},
        "2": {"primary_engine": "KS", "overlay_engine": "WAVE", "camera_intensity": 0.7},
    },
    "reel_hooks": [{"start": 120.0, "end": 140.0, "label": "Final Chorus", "reason": "Peak"}],
}
clean_llm = validate_llm_direction_payload(raw_llm, ALL_20_ENGINES, {1, 2}, 200.0)
assert clean_llm is not None
assert clean_llm["section_direction"][1]["overlay_engine"] is None
assert clean_llm["section_direction"][2]["overlay_engine"] is None

# 6. Colab notebook & GitHub Pages docs
nb = json.load(open(os.path.join(ROOT, "colab", "cosmic_v5_reel_colab.ipynb"), "r", encoding="utf-8"))
assert nb.get("nbformat") == 4 and len(nb.get("cells", [])) >= 4
for rel in ("docs/index.html", "docs/styles.css", "docs/app.js"):
    p = os.path.join(ROOT, rel)
    assert os.path.isfile(p) and os.path.getsize(p) > 300

print("[PASS] V5.2 (Real Eye Sting, EP Palettes, Reel 9:16 Safe-Zone, Gemini 4 Helium, Colab & Pages) — 100% VERIFICADO!")
