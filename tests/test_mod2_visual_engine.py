#!/usr/bin/env python3
"""Verificacion automatizada del MODULO 2 (22 Motores Fisicos, Multi-Stem, Camara 3D & Cerebro)."""
import os
import sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from core.auteur_fx import apply_analog_cel_70s, compute_4act_palette, compute_time_dilation
from core.auteur_worlds import AUTEUR_WORLDS_V34
from core.cinema_camera import CinemaCamera
from core.multistem_compositor import HYBRID_PAIR_CATALOG, pick_hybrid_overlay_engine
from core.synesthetic_ai_brain import ALL_20_ENGINES, compose_v3_synesthetic_plan
from render.stable.render_v3_cinema import _synth_audio_data

# 1. Verify all 22 engines & Auteur worlds
assert len(ALL_20_ENGINES) == 22, f"Esperaba 22 motores, hay {len(ALL_20_ENGINES)}"
assert "SYNAPTIC_ORIGAMI" in AUTEUR_WORLDS_V34 and "PRISMATIC_CRYSTAL_CAUSTICS" in AUTEUR_WORLDS_V34

# 2. Verify Zero-Black-Border 3D Camera across extreme angles & smooth intro kick
cam = CinemaCamera(640, 360, intensity=1.0)
solid = np.full((360, 640, 3), (210, 170, 50), dtype=np.uint8)
max_dz = 0.0
prev_z = cam.zoom
for k in range(36):
    out = cam.step_and_apply(
        solid, t=k * 0.04, dt=1.0 / 24.0,
        drums=0.9 if k % 6 == 0 else 0.2, bass=0.75, vocals=0.5, other=0.6, tension=0.6,
        mode="kinetic_zoom", kick_hit=1.0 if k % 6 == 0 else 0.0, snare_hit=0.8 if k % 6 == 3 else 0.0,
        latent_z=(0.8, -0.8, 0.7), section_role="intro",
    )
    max_dz = max(max_dz, abs(cam.zoom - prev_z))
    prev_z = cam.zoom
    assert min(out[0, :].min(), out[-1, :].min(), out[:, 0].min(), out[:, -1].min()) > 30
assert max_dz < 0.015, f"Camara intro muy brusca: {max_dz}"

# 3. Verify curated hybrid rules (no tunnel+glass blowout, KS always pure!)
for tun in ("LIGHT_GATE_TUNNEL", "MOIRE_TUNNEL"):
    assert "QUANTUM_ORBITALS" not in HYBRID_PAIR_CATALOG[tun]
    assert "PRISMATIC_CRYSTAL_CAUSTICS" not in HYBRID_PAIR_CATALOG[tun]
assert HYBRID_PAIR_CATALOG["KS"] == []

# 4. Verify stochastic brain produces valid plans & differs across seeds
ad = _synth_audio_data(120.0, 24)
p1 = compose_v3_synesthetic_plan(ad, 24, 120.0, ALL_20_ENGINES, seed=11111)
p2 = compose_v3_synesthetic_plan(ad, 24, 120.0, ALL_20_ENGINES, seed=88888)
assert p1["audit"]["passed"] and p2["audit"]["passed"]
e1 = [s["engine"] for s in p1["timeline"]]
e2 = [s["engine"] for s in p2["timeline"]]
assert sum(1 for a, b in zip(e1, e2) if a != b) >= 4
for sc in p1["timeline"]:
    assert not (sc["section_role"] == "chorus" and sc["color_act"] == "act_3_singularity")

# 5. Verify Analog Cel 70s (16mm gate weave + warm halation) & 4-Act Color Arc run cleanly
cel = apply_analog_cel_70s(solid, strength=0.8, t=1.2)
assert cel.shape == solid.shape and cel.dtype == np.uint8

# Test 16mm gate weave (different t produces subtle organic shift, zero black borders)
grad_img = np.zeros((180, 320, 3), dtype=np.uint8)
grad_img[40:140, 80:240] = (230, 235, 245)  # Bright center block for halation + weave edge test
cel_t0 = apply_analog_cel_70s(grad_img, strength=0.9, t=0.2)
cel_t1 = apply_analog_cel_70s(grad_img, strength=0.9, t=1.7)
assert cel_t0.shape == grad_img.shape and cel_t1.shape == grad_img.shape
assert np.mean(np.abs(cel_t0.astype(np.float32) - cel_t1.astype(np.float32))) > 0.1, "Gate weave should vary with t"
# Warm halation outside the bright block: R channel lift > B channel lift
halo_patch = cel_t0[34:38, 120:200].astype(np.float32)
assert float(np.mean(halo_patch[:, :, 2])) > float(np.mean(halo_patch[:, :, 0])), "Expected warm red-orange halation"

# Test act_3_singularity legibility guards (never bright/beige washout, never under active vocals)
def _luma(bgr):
    return 0.114 * bgr[0] + 0.587 * bgr[1] + 0.299 * bgr[2]

pal3 = compute_4act_palette(
    {"base_bg": (6, 4, 18), "primary": (255, 240, 0), "secondary": (191, 44, 123), "accent": (158, 30, 255)},
    "act_3_singularity",
)
assert "primary" in pal3
assert _luma(pal3["base_bg"]) <= 20.0, f"act_3_singularity base_bg too bright: {pal3['base_bg']}"
assert _luma(pal3["primary"]) <= 145.0, f"act_3_singularity primary washed out: {pal3['primary']}"
pal3_vox = compute_4act_palette(
    {"base_bg": (40, 35, 45), "primary": (255, 240, 200), "secondary": (191, 144, 163), "accent": (200, 220, 255)},
    "act_3_singularity",
    has_vocals=True,
)
assert _luma(pal3_vox["base_bg"]) <= 20.0
assert _luma(pal3_vox["primary"]) <= 120.0

# Test act_3_singularity never fires beneath active lyrics_segments
dense_lyrics = [{"start": float(k * 2), "end": float(k * 2 + 1.8), "text": "active vocal"} for k in range(60)]
p_vox = compose_v3_synesthetic_plan(ad, 24, 120.0, ALL_20_ENGINES, lyrics_segments=dense_lyrics, seed=33333)
for sc in p_vox["timeline"]:
    assert sc["color_act"] != "act_3_singularity", f"act_3_singularity fired over active vocals: {sc}"

# 6. Verify Zero-Black-Border 3D Camera in 9:16 vertical format too
cam_v = CinemaCamera(360, 640, intensity=1.0)
solid_v = np.full((640, 360, 3), (210, 170, 50), dtype=np.uint8)
for k in range(18):
    out_v = cam_v.step_and_apply(
        solid_v, t=k * 0.04, dt=1.0 / 24.0,
        drums=0.95, bass=0.85, vocals=0.6, other=0.7, tension=0.8,
        mode="elastic_punch", kick_hit=1.0 if k % 4 == 0 else 0.0, snare_hit=0.9 if k % 4 == 2 else 0.0,
        latent_z=(1.0, -1.0, 1.0), section_role="chorus",
    )
    assert min(out_v[0, :].min(), out_v[-1, :].min(), out_v[:, 0].min(), out_v[:, -1].min()) > 30

# 7. Verify pick_hybrid_overlay_engine never produces forbidden pairs
for base in ALL_20_ENGINES:
    for role in ("verse", "chorus", "bridge"):
        for s_idx in range(10):
            hyb = pick_hybrid_overlay_engine(base, role, 0.85, 0.5, scene_idx=s_idx, allowed_engines=ALL_20_ENGINES)
            if base == "KS":
                assert hyb is None
            if hyb and base in ("LIGHT_GATE_TUNNEL", "MOIRE_TUNNEL"):
                assert hyb["overlay_engine"] not in ("QUANTUM_ORBITALS", "PRISMATIC_CRYSTAL_CAUSTICS")

print("[PASS] MODULO 2 (22 Motores, Multi-Stem, Camara 3D & Cerebro) — 100% VERIFICADO!")
