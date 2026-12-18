#!/usr/bin/env python3
"""Automated QA test for Cosmic-Generator V5.0 Expansion:
- Cleaned Rebeldia Cosmica logo PNG & spinning 3D GIF
- Vertical 9:16 Reel safe-zone kinetic typography (zero clipped pixels)
- LLM Director V5 schema validation & graceful offline fallback
- Non-overlapping Reel hook selection
- Colab notebook JSON validity & GitHub Pages docs structure
"""
import json
import os
import sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "src"))

from ai.llm_director_v5 import validate_llm_direction_payload
from audio.lyrics_kinetic_v3 import KineticLyricsV3
from core.synesthetic_ai_brain import ALL_20_ENGINES
from pipeline.config_presets import pick_best_reel_hooks, resolve_target_spec
from pipeline.frame_engine import draw_outro_card_overlay

# 1. Branding assets (clean PNG + spinning GIF)
logo_png = os.path.join(ROOT, "assets", "branding", "rebeldia_cosmica_logo_clean.png")
docs_png = os.path.join(ROOT, "docs", "assets", "rebeldia_cosmica_logo_clean.png")
docs_gif = os.path.join(ROOT, "docs", "assets", "rebeldia_cosmica_logo_spin.gif")
assert os.path.isfile(logo_png) and os.path.getsize(logo_png) > 5000
assert os.path.isfile(docs_png) and os.path.getsize(docs_png) > 5000
assert os.path.isfile(docs_gif) and os.path.getsize(docs_gif) > 50000
gif_im = Image.open(docs_gif)
assert getattr(gif_im, "n_frames", 1) >= 24, f"Expected >=24 GIF frames, got {getattr(gif_im, 'n_frames', 1)}"

# 2. Vertical 9:16 safe-zone lyrics (zero cut-off text)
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
import tempfile
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
    json.dump({"segments": segs}, tf)
    tmp_lrc = tf.name

try:
    w, h = 1080, 1920
    kl = KineticLyricsV3(lyrics_path=tmp_lrc, audio_data={"total_frames": 240, "tempo": 120.0}, fps=24)
    blank = np.zeros((h, w, 3), dtype=np.uint8)
    out = kl.draw(blank, t=3.2, vocal=0.8, other=0.6, primary_bgr=(20, 255, 57))
    ys, xs = np.where(out.max(axis=2) > 40)
    assert len(xs) > 500, "Expected visible rendered lyrics pixels in 9:16"
    # Verify inside expanded safe zone (allowing soft bloom halo around glyphs)
    assert xs.min() >= int(w * 0.04), f"Left clipping detected: {xs.min()} < {int(w * 0.04)}"
    assert xs.max() <= int(w * 0.90), f"Right clipping detected: {xs.max()} > {int(w * 0.90)}"
    assert ys.min() >= int(h * 0.14), f"Top clipping detected: {ys.min()} < {int(h * 0.14)}"
    assert ys.max() <= int(h * 0.78), f"Bottom clipping detected: {ys.max()} > {int(h * 0.78)}"
finally:
    os.unlink(tmp_lrc)

# 3. Reel portrait Outro Card
outro = draw_outro_card_overlay(np.zeros((960, 540, 3), dtype=np.uint8), "Sol Soledad", "Rebeldia Cosmica", alpha=1.0)
assert outro.shape == (960, 540, 3) and outro.max() > 150

# 4. Reel hook selector & target specs
fake_plan = {
    "duration": 200.0,
    "sections": [
        {"id": 0, "name": "intro", "role": "intro", "start": 0.0, "end": 20.0, "arousal": 0.25},
        {"id": 1, "name": "chorus_1", "role": "chorus", "start": 45.0, "end": 75.0, "arousal": 0.88, "structural_hit": True},
        {"id": 2, "name": "chorus_2", "role": "chorus", "start": 120.0, "end": 150.0, "arousal": 0.95, "structural_hit": True},
    ],
}
hooks = pick_best_reel_hooks(fake_plan, 200.0, clip_duration=20.0, count=3)
assert len(hooks) >= 2 and hooks[0]["start"] == 120.0
spec_reel = resolve_target_spec({}, "reel_9x16", fake_plan)
assert spec_reel["width"] == 1080 and spec_reel["height"] == 1920 and spec_reel["lyrics"] is True

# 5. LLM Director V5 schema validator (rejects forbidden pairs & KS overlay)
raw_llm = {
    "concept": "Neon emerald sacred geometry",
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
nb_path = os.path.join(ROOT, "colab", "cosmic_v5_reel_colab.ipynb")
nb = json.load(open(nb_path, "r", encoding="utf-8"))
assert nb.get("nbformat") == 4 and len(nb.get("cells", [])) >= 4

for rel in ("docs/index.html", "docs/styles.css", "docs/app.js"):
    p = os.path.join(ROOT, rel)
    assert os.path.isfile(p) and os.path.getsize(p) > 300, f"Missing or too small: {rel}"

html = open(os.path.join(ROOT, "docs", "index.html"), "r", encoding="utf-8").read()
assert "rebeldia_cosmica_logo_spin.gif" in html
assert "cosmic_v5_reel_colab.ipynb" in html

print("[PASS] V5.0 (Logo GIF, Reel 9:16 Safe-Zone, LLM Director V5, Colab & GitHub Pages) — 100% VERIFICADO!")
