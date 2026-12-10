#!/usr/bin/env python3
"""Verificacion automatizada del MODULO 1 (Audio, Manifold PCA, Letras & CTC 20ms Sync-Lock)."""
import json
import os
import re
import sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from audio.lyric_synesthetic_brain import LyricSynestheticBrain
from audio.lyrics_v2 import validate_and_load_lyrics
from audio.word_aligner_v35 import (
    _run_anchored_ctc_over_emissions,
    detect_linear_fake_timestamps,
    repair_ctc_segments_cohesion,
    spanish_to_ctc_phonetic,
    viterbi_ctc_forced_align,
)
from core.neural_manifold import enrich_audio_data_with_ml

# 1. Phonetic normalization for Spanish CTC
assert spanish_to_ctc_phonetic("hay", "es") == "ai"
assert spanish_to_ctc_phonetic("Aquí,", "es") == "aki"
assert spanish_to_ctc_phonetic("ya", "es") == "ya"
assert spanish_to_ctc_phonetic("quiero", "es") == "kiero"
assert spanish_to_ctc_phonetic("chica", "es") == "chika"

# 2. Validate chica_lunar_v2_clean.json has corrected lyric & zero "y a dónde estás"
cl_path = os.path.join(ROOT, "presets_json", "chica_lunar_v2_clean.json")
assert os.path.exists(cl_path), f"Falta {cl_path}"
txt_cl = open(cl_path, "r", encoding="utf-8").read()
assert not re.search(r"y\s+a\s+d[oó]nde\s+est[aá]s", txt_cl, flags=re.I), "Quedo 'y a dónde estás' sin corregir!"
segs, warns = validate_and_load_lyrics(cl_path)
assert len(segs) >= 38, f"Esperaba >=38 segmentos, hay {len(segs)}"
assert sum(1 for s in segs if s["text"].strip() == "¿Y ya dónde estás?") == 4
for s in segs:
    for k in range(1, len(s.get("words", []))):
        assert s["words"][k]["start"] >= s["words"][k - 1]["end"]
chk = detect_linear_fake_timestamps(segs)
assert chk["is_fake_linear"] is True

# 3. Cohesion & strict monotonicity repair (orphan rescue + silence split + inversion fix)
buggy = [
    {"start": 98.29, "end": 111.28, "text": "¿Y ya dónde estás?", "words": [
        {"text": "¿Y", "start": 98.29, "end": 98.36},
        {"text": "ya", "start": 101.41, "end": 101.48},
        {"text": "dónde", "start": 109.36, "end": 109.68},
        {"text": "estás?", "start": 110.02, "end": 110.96},
    ]},
    {"start": 205.06, "end": 221.93, "text": "chica lunar, chica lunar", "words": [
        {"text": "chica", "start": 205.06, "end": 205.33},
        {"text": "lunar,", "start": 205.48, "end": 207.36},
        {"text": "chica", "start": 217.55, "end": 218.45},
        {"text": "lunar", "start": 218.63, "end": 219.70},
    ]},
]
rep, fixes = repair_ctc_segments_cohesion(buggy)
assert fixes["orphans_rescued"] == 2
assert fixes["splits_performed"] == 1
assert len(rep) == 3
for s in rep:
    for k in range(1, len(s["words"])):
        assert s["words"][k]["start"] >= s["words"][k - 1]["end"]

# 4. Viterbi CTC exact alignment check
log_p = np.full((200, 10), -5.0, dtype=np.float32)
log_p[:, 0] = -0.05
for idx, (f0, f1) in enumerate([(20, 30), (32, 42), (45, 58)], 1):
    log_p[f0:f1, 0] = -5.0
    log_p[f0:f1, idx] = -0.05
sp = viterbi_ctc_forced_align(log_p, [1, 2, 3], blank_id=0)
assert sp[0][1] == 20 and sp[1][1] == 32 and sp[2][1] == 45

# 5. Neural Manifold PCA 3D check
n = 240
ad = {
    "total_frames": n, "tempo": 128.0,
    "drums": np.linspace(0.2, 0.9, n, dtype=np.float32),
    "bass": np.sin(np.linspace(0, 6, n)).astype(np.float32) * 0.4 + 0.5,
    "vocals": np.cos(np.linspace(0, 4, n)).astype(np.float32) * 0.4 + 0.5,
    "other": np.linspace(0.8, 0.3, n, dtype=np.float32),
    "cent": np.full(n, 0.6, dtype=np.float32),
}
ad_ml = enrich_audio_data_with_ml(ad, fps=24)
assert "latent_z1" in ad_ml and len(ad_ml["latent_z1"]) == n

# 6. Comma-pause symmetric split for >= 6 word phrases with >= 0.25s pause
comma_seg = [
    {
        "start": 10.0,
        "end": 13.0,
        "text": "Solo espero encontrar, solo espero encontrar",
        "words": [
            {"text": "Solo", "start": 10.00, "end": 10.35},
            {"text": "espero", "start": 10.36, "end": 10.75},
            {"text": "encontrar,", "start": 10.76, "end": 11.20},
            {"text": "solo", "start": 11.55, "end": 11.90},
            {"text": "espero", "start": 11.91, "end": 12.30},
            {"text": "encontrar", "start": 12.31, "end": 12.80},
        ],
    }
]
rep_c, fixes_c = repair_ctc_segments_cohesion(comma_seg)
assert len(rep_c) == 2, f"Esperaba 2 frases simetricas, obtuvo {len(rep_c)}"
assert fixes_c["splits_performed"] == 1 and fixes_c["comma_splits_performed"] == 1
assert rep_c[0]["text"] == "Solo espero encontrar,"
assert rep_c[1]["text"] == "solo espero encontrar"
for s in rep_c:
    for k in range(1, len(s["words"])):
        assert s["words"][k]["start"] >= s["words"][k - 1]["end"]

# Verify < 0.25s pause does NOT split
comma_no_split = [
    {
        "start": 10.0,
        "end": 12.5,
        "text": "Solo espero encontrar, solo espero encontrar",
        "words": [
            {"text": "Solo", "start": 10.00, "end": 10.35},
            {"text": "espero", "start": 10.36, "end": 10.75},
            {"text": "encontrar,", "start": 10.76, "end": 11.20},
            {"text": "solo", "start": 11.30, "end": 11.65},
            {"text": "espero", "start": 11.66, "end": 12.00},
            {"text": "encontrar", "start": 12.01, "end": 12.40},
        ],
    }
]
rep_ns, fixes_ns = repair_ctc_segments_cohesion(comma_no_split)
assert len(rep_ns) == 1 and fixes_ns["comma_splits_performed"] == 0

# 7. Final phrase protection (< 1.5s after > 4s silence) in CTC aligner & LyricSynestheticBrain
ratio_t = 0.02
T_t = 10400  # 208.0s
vocab_t = {"a": 1, "c": 2, "h": 3, "i": 4, "k": 5, "l": 6, "u": 7, "n": 8, "r": 9}
logp_t = np.full((T_t, 12), -5.0, dtype=np.float32)
logp_t[:, 0] = -0.05
segs_final = [
    {"start": 195.82, "end": 200.44, "text": "chica lunar"},
    {"start": 204.91, "end": 206.14, "text": "Chica lunar"},
]
aligned_final = _run_anchored_ctc_over_emissions(logp_t, ratio_t, segs_final, vocab_t, blank_id=0, language="es")
assert len(aligned_final) == 2, f"Frase final descartada: {len(aligned_final)}"
assert aligned_final[-1]["text"] == "Chica lunar"
assert aligned_final[-1]["words"][-1]["end"] - aligned_final[-1]["words"][0]["start"] >= 0.40

brain = LyricSynestheticBrain(cl_path, ad_ml, fps=24)
assert len(brain.phrases) == len(segs)
last_p = brain.phrases[-1]
assert last_p["text"] == "Chica lunar"
assert last_p["hard_end"] - last_p["start"] >= 1.50

print("[PASS] MODULO 1 (Audio, Manifold PCA & CTC 20ms Sync-Lock) — 100% VERIFICADO!")
