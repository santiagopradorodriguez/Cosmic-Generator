# (C) Rebeldia Cosmica | Cosmic-Generator V3 Sinestesica
# 4-Layer Superintelligent Synesthetic Director (100% Song-Invariant, Zero Hardcoded Timestamps):
#   Layer 1 (MIR Perception):
#     - Exact Beat & Bar-Downbeat Grid locked to real drum accents (zero arbitrary decimal cuts)
#     - Per-bar 6D Perceptual Vector: [arousal, tension, temperature, valence, intimacy, anticipation]
#     - Self-Similarity Matrix (SSM) + Foote Checkerboard Novelty + Section Clustering (A, B, C, B'...)
#   Layer 2 (Global Optimal Choreography — Viterbi DP over ALL 20 physical simulation engines):
#     - Matches 6D bar perception to 6D engine fingerprints + enforces visual family contrast
#       & 60/40 density breathing (sparse <-> medium <-> dense)
#     - Phrase-Lock: aligns scene cuts strictly to bar downbeats & avoids slicing vocal words
#     - Structural Leitmotiv Memory: recognizes returning choruses (B -> B') and escalates intensity
#   Layer 3 (Autonomous Synesthetic Color Engine):
#     - Derives a vivid, cohesive 4-color cinema palette from any song's acoustic DNA if no preset/cover given
#     - Modulates saturation, accent mix, and vibrancy continuously per bar
#   Layer 4 (Hybrid Optional Semantic Co-Director + Self-Audit):
#     - Optional Gemini / Ollama lyric-mood co-director (--ai-director) with 100% offline local fallback
#     - Audits beat-lock error (ms), engine entropy, dynamic contrast, and exports `director_plan.json`

import json
import math
import os
import re
import urllib.request
import numpy as np
from core.neural_manifold import compute_optional_clap_bar_affinities, load_taste_profile_weights
from core.multistem_compositor import pick_hybrid_overlay_engine


# ==============================================================================
# 20-ENGINE SYNESTHETIC FINGERPRINT CATALOG (6D Perceptual Space)
# Vector order: [arousal, tension, temperature, valence, intimacy, anticipation]
#   arousal:      0=ambient/still .. 1=explosive/heavy drums
#   tension:      0=resolved/calm .. 1=dissonant/turbulent/distorted
#   temperature:  0=warm/organic  .. 1=crisp/cold/electric neon
#   valence:      0=dark/abyssal  .. 1=luminous/euphoric
#   intimacy:     0=wall of sound .. 1=delicate vocal/solo focus
#   anticipation: 0=steady groove .. 1=build-up/suspension/pre-drop
# ==============================================================================
ENGINE_SYNESTHESIA_20 = {
    "SPACETIME_FABRIC": {
        "vec": [0.68, 0.72, 0.78, 0.45, 0.55, 0.65],
        "family": "spacetime",
        "density": "medium",
        "shader": "native",
        "tags": ["space", "gravity", "curve", "tangent", "orbit", "cosmos", "time", "dimension", "espacio", "curva", "tangente", "tiempo"],
    },
    "CHLADNI_CYMATICS": {
        "vec": [0.46, 0.45, 0.68, 0.62, 0.72, 0.42],
        "family": "cymatics",
        "density": "sparse",
        "shader": "native",
        "tags": ["sound", "resonance", "crystal", "sand", "pattern", "geometry", "symmetry", "sonido", "resonancia", "cristal", "forma"],
    },
    "QUANTUM_ORBITALS": {
        "vec": [0.58, 0.52, 0.74, 0.68, 0.66, 0.50],
        "family": "quantum",
        "density": "medium",
        "shader": "native",
        "tags": ["atom", "quantum", "light", "flower", "orbit", "electron", "soul", "aura", "luz", "alma", "cuantico", "estrella"],
    },
    "CURL_SPIRITS": {
        "vec": [0.42, 0.36, 0.52, 0.64, 0.85, 0.58],
        "family": "spirits",
        "density": "sparse",
        "shader": "native",
        "tags": ["wind", "voice", "ghost", "spirit", "silk", "breath", "dream", "viento", "voz", "espiritu", "sueño", "suspiro"],
    },
    "LIGHT_GATE_TUNNEL": {
        "vec": [0.92, 0.78, 0.90, 0.52, 0.22, 0.72],
        "family": "tunnel",
        "density": "dense",
        "shader": "native",
        "tags": ["portal", "speed", "tunnel", "escape", "future", "neon", "gate", "run", "portal", "tunel", "velocidad", "futuro", "correr"],
    },
    "MIRROR_FEEDBACK_CHAMBER": {
        "vec": [0.55, 0.62, 0.82, 0.48, 0.58, 0.88],
        "family": "mirror",
        "density": "medium",
        "shader": "native",
        "tags": ["mirror", "reflection", "alone", "mind", "echo", "infinite", "chamber", "espejo", "reflejo", "mente", "eco", "infinito", "final"],
    },
    "EVENT_HORIZON_REFLECTION": {
        "vec": [0.30, 0.48, 0.60, 0.32, 0.82, 0.76],
        "family": "horizon",
        "density": "sparse",
        "shader": "native",
        "tags": ["moon", "lunar", "eclipse", "night", "water", "horizon", "black hole", "mystery", "luna", "lunar", "noche", "agua", "eclipse", "misteriosa"],
    },
    "GS": {
        "vec": [0.56, 0.58, 0.48, 0.55, 0.48, 0.44],
        "family": "pde_topo",
        "density": "medium",
        "shader": "topo_isolines",
        "tags": ["body", "skin", "organic", "cell", "coral", "nature", "grow", "life", "cuerpo", "piel", "organico", "vida", "naturaleza"],
    },
    "KS": {
        "vec": [0.88, 0.94, 0.66, 0.28, 0.20, 0.52],
        "family": "pde_plasma",
        "density": "dense",
        "shader": "plasma_filaments",
        "tags": ["fire", "chaos", "storm", "burn", "rage", "electric", "turbulence", "fuego", "caos", "tormenta", "electrico", "plasma"],
    },
    "LENIA": {
        "vec": [0.34, 0.32, 0.42, 0.70, 0.78, 0.46],
        "family": "pde_bio",
        "density": "sparse",
        "shader": "bio_fluorescence",
        "tags": ["bio", "ocean", "float", "cell", "dream", "gentle", "bloom", "oceano", "flotar", "celula", "suave", "florecer"],
    },
    "MOIRE_TUNNEL": {
        "vec": [0.84, 0.76, 0.86, 0.56, 0.25, 0.62],
        "family": "moire",
        "density": "dense",
        "shader": "sharp_moire",
        "tags": ["hypnotic", "spiral", "vortex", "trance", "pulse", "wave", "espiral", "vortice", "trance", "hipnotico", "pulso"],
    },
    "WAVE": {
        "vec": [0.38, 0.34, 0.56, 0.65, 0.70, 0.48],
        "family": "wave",
        "density": "sparse",
        "shader": "wave_caustics",
        "tags": ["sea", "rain", "ripple", "water", "drop", "mar", "lluvia", "onda", "gota"],
    },
    "CLIFFORD": {
        "vec": [0.78, 0.80, 0.76, 0.58, 0.34, 0.48],
        "family": "chaos",
        "density": "medium",
        "shader": "chaos_neon",
        "tags": ["smoke", "nebula", "fractal", "dance", "drift", "eternity", "nebulosa", "eternidad", "humo", "danza"],
    },
    "CHAOS": {
        "vec": [0.82, 0.88, 0.70, 0.38, 0.28, 0.54],
        "family": "chaos",
        "density": "dense",
        "shader": "chaos_neon",
        "tags": ["entropy", "spiral", "wild", "lost", "vertigo", "caos", "vertigo", "perdido"],
    },
    "IFS": {
        "vec": [0.74, 0.66, 0.84, 0.66, 0.36, 0.46],
        "family": "fractal",
        "density": "medium",
        "shader": "chaos_neon",
        "tags": ["sacred", "mandala", "crystal", "infinite", "eternal", "fractal", "sagrado", "cristal", "infinito"],
    },
    "DEEP_SPACE_WARP": {
        "vec": [0.86, 0.70, 0.88, 0.54, 0.26, 0.64],
        "family": "space",
        "density": "sparse",
        "shader": "native",
        "tags": ["stars", "galaxy", "travel", "fly", "cosmos", "line", "straight", "estrellas", "galaxia", "viaje", "volar", "recta"],
    },
    "CONSTELLATION_WEB": {
        "vec": [0.22, 0.26, 0.64, 0.60, 0.88, 0.52],
        "family": "space",
        "density": "sparse",
        "shader": "native",
        "tags": ["network", "stars", "sky", "quiet", "connect", "distance", "cielo", "distancia", "red", "calma"],
    },
    "OPTICS_OIL_SLICK": {
        "vec": [0.52, 0.48, 0.36, 0.66, 0.56, 0.44],
        "family": "optics",
        "density": "dense",
        "shader": "harmonized_optics",
        "tags": ["liquid", "psychedelic", "oil", "retro", "melt", "color", "liquido", "psicodelico", "derretir"],
    },
    "OPTICS_CAUSTICS": {
        "vec": [0.70, 0.68, 0.72, 0.64, 0.40, 0.50],
        "family": "optics",
        "density": "medium",
        "shader": "harmonized_optics",
        "tags": ["prism", "glass", "refract", "shimmer", "ocean", "prisma", "cristal", "brillo"],
    },
    "OPTICS_QUANTUM_KERR": {
        "vec": [0.64, 0.74, 0.68, 0.36, 0.48, 0.68],
        "family": "optics",
        "density": "medium",
        "shader": "harmonized_optics",
        "tags": ["singularity", "black hole", "lens", "gravity", "warp", "singularidad", "agujero", "gravedad"],
    },
    "SYNAPTIC_ORIGAMI": {
        "vec": [0.66, 0.70, 0.74, 0.58, 0.56, 0.64],
        "family": "origami_3d",
        "density": "medium",
        "shader": "fresnel_glass",
        "tags": ["mind", "neural", "fold", "origami", "electric", "wings", "mente", "origami", "alas", "sinapsis", "red"],
    },
    "PRISMATIC_CRYSTAL_CAUSTICS": {
        "vec": [0.60, 0.54, 0.80, 0.72, 0.62, 0.56],
        "family": "crystal_3d",
        "density": "medium",
        "shader": "fresnel_glass",
        "tags": ["crystal", "prism", "diamond", "glass", "light", "shine", "cristal", "prisma", "luz", "brillo", "espejo"],
    },
}

ALL_20_ENGINES = list(ENGINE_SYNESTHESIA_20.keys())
ALL_22_ENGINES = ALL_20_ENGINES


def _safe_arr(audio_data: dict, key: str, n: int, default: float = 0.0) -> np.ndarray:
    a = audio_data.get(key)
    if a is None:
        return np.full(n, float(default), dtype=np.float32)
    arr = np.asarray(a, dtype=np.float32).ravel()
    if len(arr) == 0:
        return np.full(n, float(default), dtype=np.float32)
    if len(arr) < n:
        return np.pad(arr, (0, n - len(arr)), mode="edge")
    return arr[:n]


# ==============================================================================
# LAYER 1: EXACT BEAT / DOWNBEAT GRID & SELF-SIMILARITY STRUCTURE DISCOVERY
# ==============================================================================
def extract_exact_beat_and_bar_grid(audio_data: dict, fps: int, duration: float) -> dict:
    """
    Extracts exact beat timestamps and 4-beat musical bar downbeats from real audio cues
    (`beat_impulses`, `beat_phase`, `drums_hit`, `tempo`) — 100% song-invariant.
    """
    n = int(audio_data.get("total_frames", max(1, int(round(duration * fps)))))
    bpm = float(audio_data.get("tempo", 120.0) or 120.0)
    bpm = float(np.clip(bpm, 58.0, 200.0))
    beat_dur = 60.0 / bpm

    drums_hit = _safe_arr(audio_data, "drums_hit", n, 0.0)
    drums = _safe_arr(audio_data, "drums", n, 0.0)
    bass_punch = _safe_arr(audio_data, "bass_punch", n, 0.0)
    beat_imp = _safe_arr(audio_data, "beat_impulses", n, 0.0)
    beat_ph = _safe_arr(audio_data, "beat_phase", n, 0.0)

    # 1. Detect raw beat frames from beat_impulses peaks or beat_phase wrap-arounds
    beat_times = []
    if float(np.max(beat_imp)) > 0.35:
        min_gap_fr = max(2, int(round(beat_dur * 0.55 * fps)))
        last_f = -min_gap_fr
        for i in range(1, n - 1):
            if beat_imp[i] >= 0.45 and beat_imp[i] >= beat_imp[i - 1] and beat_imp[i] >= beat_imp[i + 1]:
                if i - last_f >= min_gap_fr:
                    beat_times.append(i / float(fps))
                    last_f = i

    if len(beat_times) < max(4, int(duration / max(beat_dur * 2.0, 0.5))):
        # Fallback: beat_phase zero crossings
        beat_times = []
        for i in range(1, n):
            if beat_ph[i] < beat_ph[i - 1] - 0.45:
                beat_times.append(i / float(fps))

    if len(beat_times) < 4:
        # Clean onset-anchored periodic beat grid from BPM
        accent = drums_hit * 0.65 + bass_punch * 0.35
        n_phase_bins = 24
        best_off = 0.0
        best_sc = -1.0
        for b in range(n_phase_bins):
            off = (b / float(n_phase_bins)) * beat_dur
            ts = np.arange(off, duration, beat_dur)
            idxs = np.clip(np.round(ts * fps).astype(np.int32), 0, n - 1)
            sc = float(np.mean(accent[idxs])) if len(idxs) else 0.0
            if sc > best_sc:
                best_sc = sc
                best_off = off
        beat_times = list(np.arange(best_off, duration, beat_dur))

    beat_times = sorted(set(round(float(t), 4) for t in beat_times if 0.0 <= t < duration))
    if not beat_times or beat_times[0] > beat_dur * 0.65:
        beat_times = [0.0] + beat_times

    # 2. Identify musical downbeat phase (0, 1, 2, or 3) with strongest periodic drum+bass accent!
    accent = drums_hit * 0.55 + bass_punch * 0.30 + drums * 0.15
    phase_scores = []
    for ph in range(4):
        cand_ts = beat_times[ph::4]
        if not cand_ts:
            phase_scores.append(-1.0)
            continue
        idxs = np.clip(np.round(np.array(cand_ts) * fps).astype(np.int32), 0, n - 1)
        # Check narrow ±1 frame window around each beat for crisp transient alignment
        vals = [float(np.max(accent[max(0, ix - 1):min(n, ix + 2)])) for ix in idxs]
        phase_scores.append(float(np.mean(vals)))
    downbeat_phase = int(np.argmax(phase_scores))

    bar_starts = [beat_times[i] for i in range(downbeat_phase, len(beat_times), 4)]
    if not bar_starts or bar_starts[0] > 0.25:
        bar_starts = [0.0] + bar_starts

    # Build bar intervals [(t0, t1), ...]
    bars = []
    for i in range(len(bar_starts)):
        t0 = bar_starts[i]
        t1 = bar_starts[i + 1] if i + 1 < len(bar_starts) else float(duration)
        if t1 - t0 >= 0.45:
            bars.append((round(t0, 4), round(t1, 4)))
    if not bars:
        bars = [(0.0, float(duration))]

    return {
        "bpm": round(bpm, 2),
        "beat_dur": round(beat_dur, 4),
        "beat_times": beat_times,
        "bar_starts": [b[0] for b in bars],
        "bars": bars,
        "downbeat_phase": downbeat_phase,
    }


def compute_bar_synesthetic_features(audio_data: dict, bars: list, fps: int) -> tuple:
    """
    Computes:
      - `bar_vecs_6d`: (M, 6) perceptual vector [arousal, tension, temperature, valence, intimacy, anticipation]
      - `bar_ssm_feats`: (M, 10) rich MIR descriptor for Self-Similarity Matrix clustering
    """
    n = int(audio_data.get("total_frames", max(1, int(round(bars[-1][1] * fps)))))
    drums = _safe_arr(audio_data, "drums", n, 0.3)
    bass = _safe_arr(audio_data, "bass", n, 0.3)
    vocals = _safe_arr(audio_data, "vocals", n, 0.2)
    other = _safe_arr(audio_data, "other", n, 0.3)
    drums_hit = _safe_arr(audio_data, "drums_hit", n, 0.0)
    bass_punch = _safe_arr(audio_data, "bass_punch", n, 0.0)
    vocal_att = _safe_arr(audio_data, "vocal_attack", n, 0.0)
    chord_chg = _safe_arr(audio_data, "chord_change", n, 0.0)
    cent = _safe_arr(audio_data, "cent", n, 0.5)
    dom_note = _safe_arr(audio_data, "dom_note", n, 0.0)

    M = len(bars)
    raw = np.zeros((M, 10), dtype=np.float32)
    for i, (t0, t1) in enumerate(bars):
        f0 = max(0, min(n - 1, int(round(t0 * fps))))
        f1 = max(f0 + 1, min(n, int(round(t1 * fps))))
        d_m = float(np.mean(drums[f0:f1]))
        b_m = float(np.mean(bass[f0:f1]))
        v_m = float(np.mean(vocals[f0:f1]))
        o_m = float(np.mean(other[f0:f1]))
        dh_m = float(np.mean(drums_hit[f0:f1]))
        bp_m = float(np.mean(bass_punch[f0:f1]))
        va_m = float(np.mean(vocal_att[f0:f1]))
        cc_m = float(np.mean(chord_chg[f0:f1]))
        ce_m = float(np.mean(cent[f0:f1]))
        # Pitch-class diversity inside bar (harmonic movement indicator)
        notes = dom_note[f0:f1]
        pitch_var = float(np.std(np.sin(notes * (math.tau / 12.0))) + np.std(np.cos(notes * (math.tau / 12.0)))) * 0.5
        raw[i] = [d_m, b_m, v_m, o_m, dh_m, bp_m, va_m, cc_m, ce_m, pitch_var]

    # Robust song-relative normalization so quiet ambient songs & loud metal songs both have full dynamic range!
    def _nrm(col):
        lo = float(np.percentile(col, 8))
        hi = float(np.percentile(col, 95))
        if hi - lo < 1e-4:
            return np.clip(col, 0.0, 1.0)
        return np.clip((col - lo) / (hi - lo), 0.0, 1.0)

    d_n, b_n, v_n, o_n = _nrm(raw[:, 0]), _nrm(raw[:, 1]), _nrm(raw[:, 2]), _nrm(raw[:, 3])
    dh_n, bp_n, cc_n, ce_n = _nrm(raw[:, 4]), _nrm(raw[:, 5]), _nrm(raw[:, 7]), _nrm(raw[:, 8])
    pv_n = _nrm(raw[:, 9])

    # Local energy slope (rising into drop vs falling)
    energy_bar = 0.36 * d_n + 0.30 * b_n + 0.24 * o_n + 0.10 * dh_n
    slope = np.zeros(M, dtype=np.float32)
    for i in range(M):
        nxt = energy_bar[min(M - 1, i + 1)]
        prv = energy_bar[max(0, i - 1)]
        slope[i] = np.clip((nxt - prv) * 0.8 + 0.5, 0.0, 1.0)

    # 6D Perceptual Space per bar
    arousal = np.clip(0.38 * d_n + 0.28 * b_n + 0.18 * dh_n + 0.16 * o_n, 0.0, 1.0)
    tension = np.clip(0.35 * cc_n + 0.25 * pv_n + 0.22 * o_n + 0.18 * slope, 0.0, 1.0)
    temperature = np.clip(0.55 * ce_n + 0.25 * dh_n + 0.20 * (1.0 - b_n * 0.4), 0.0, 1.0)
    valence = np.clip(0.42 * ce_n + 0.34 * v_n + 0.24 * (1.0 - cc_n * 0.5), 0.0, 1.0)
    intimacy = np.clip(0.62 * v_n + 0.26 * (1.0 - d_n) + 0.12 * (1.0 - b_n), 0.0, 1.0)
    # Anticipation peaks when vocals/other/slope are high while drums dip right before a higher-energy bar!
    next_jump = np.zeros(M, dtype=np.float32)
    for i in range(M - 1):
        next_jump[i] = max(0.0, float(arousal[i + 1] - arousal[i]))
    anticipation = np.clip(
        0.42 * np.clip(v_n * 0.6 + o_n * 0.4 - d_n * 0.75 + 0.35, 0.0, 1.0)
        + 0.38 * np.clip(next_jump * 2.2, 0.0, 1.0)
        + 0.20 * tension,
        0.0, 1.0,
    )

    bar_vecs_6d = np.stack([arousal, tension, temperature, valence, intimacy, anticipation], axis=-1).astype(np.float32)
    bar_ssm_feats = np.stack([d_n, b_n, v_n, o_n, dh_n, bp_n, cc_n, ce_n, arousal, intimacy], axis=-1).astype(np.float32)
    abs_stats = {
        "raw_drums": float(np.mean(raw[:, 0])),
        "raw_bass": float(np.mean(raw[:, 1])),
        "raw_vocals": float(np.mean(raw[:, 2])),
        "raw_other": float(np.mean(raw[:, 3])),
        "raw_cent": float(np.mean(raw[:, 8])),
        "raw_chord_chg": float(np.mean(raw[:, 7])),
        "raw_dyn": float(np.percentile(raw[:, 0] + raw[:, 1], 95) - np.percentile(raw[:, 0] + raw[:, 1], 10)),
    }
    return bar_vecs_6d, bar_ssm_feats, abs_stats


def discover_structure_ssm(bar_vecs_6d: np.ndarray, bar_ssm_feats: np.ndarray, bars: list) -> dict:
    """
    Foote (2000) Self-Similarity Matrix + Checkerboard Novelty Curve + Section Clustering.
    Autonomously discovers Intro / Verse (A) / Chorus (B) / Bridge (C) / Returning Chorus (B') / Outro
    strictly on bar boundaries — ZERO manual timestamps!
    """
    M = len(bars)
    if M <= 4:
        return {
            "sections": [{"id": 0, "cluster": "A", "role": "verse", "bar_start": 0, "bar_end": M,
                          "start": bars[0][0], "end": bars[-1][1], "arousal": float(np.mean(bar_vecs_6d[:, 0])),
                          "structural_hit": False, "returning_from": None}],
            "novelty": [0.0] * M,
            "ssm_mean": 1.0,
        }

    # 1. Cosine Self-Similarity Matrix (M x M)
    norms = np.linalg.norm(bar_ssm_feats, axis=1, keepdims=True) + 1e-6
    X = bar_ssm_feats / norms
    ssm = np.clip(X @ X.T, 0.0, 1.0)

    # 2. Checkerboard Gaussian kernel novelty curve along main diagonal (Foote kernel half-width L=4 bars)
    L = min(4, max(2, M // 8))
    k_sz = 2 * L
    ax = np.linspace(-1.0, 1.0, k_sz, dtype=np.float32)
    gx, gy = np.meshgrid(ax, ax)
    gauss = np.exp(-(gx * gx + gy * gy) * 2.2)
    checker = np.ones((k_sz, k_sz), dtype=np.float32)
    checker[:L, L:] = -1.0
    checker[L:, :L] = -1.0
    kern = checker * gauss

    novelty = np.zeros(M, dtype=np.float32)
    ssm_pad = np.pad(ssm, ((L, L), (L, L)), mode="edge")
    arousal = bar_vecs_6d[:, 0]
    drums_bar = bar_ssm_feats[:, 0]
    sharp_drop_bars = set()
    for i in range(2, M - 1):
        patch = ssm_pad[i:i + k_sz, i:i + k_sz]
        nov_ssm = float(np.sum(patch * kern)) if (L <= i <= M - L) else 0.0
        # Short 2-bar local jump captures exact sudden chorus drops with ZERO lag!
        e_b2 = float(np.mean(arousal[max(0, i - 2):i]))
        e_a2 = float(np.mean(arousal[i:min(M, i + 2)]))
        d_jump = float(np.mean(drums_bar[i:min(M, i + 2)])) - float(np.mean(drums_bar[max(0, i - 2):i]))
        jump_a = e_a2 - e_b2
        drop_bonus = 0.0
        if jump_a >= 0.16 and d_jump >= 0.16:
            # Exact musical drop/chorus entry detected -> give decisive novelty peak right on this bar!
            drop_bonus = (jump_a + d_jump) * 6.5
            sharp_drop_bars.add(i)
        novelty[i] = max(0.0, nov_ssm) + abs(jump_a) * 3.8 + drop_bonus

    nv_max = float(np.max(novelty)) + 1e-6
    novelty_n = novelty / nv_max

    # 3. Pick structural section boundaries (min spacing 4 bars, prefer peaks >= 0.42)
    min_sec_bars = max(4, min(8, M // 9))
    cand_peaks = []
    for i in range(min_sec_bars, M - min_sec_bars + 1):
        if novelty_n[i] >= 0.36 and novelty_n[i] >= novelty_n[i - 1] and novelty_n[i] >= novelty_n[i + 1]:
            cand_peaks.append((float(novelty_n[i]), i))
    cand_peaks.sort(reverse=True)

    boundaries = [0, M]
    target_max_secs = max(4, min(9, int(round(M / 7.5))))
    # Prioritize exact sharp musical drop bars first so chorus entries NEVER miss by 1-2 bars!
    drop_peaks = sorted([(float(novelty_n[i]), i) for i in sharp_drop_bars if min_sec_bars <= i <= M - 2], reverse=True)
    for sc, idx in drop_peaks:
        if len(boundaries) - 1 >= target_max_secs:
            break
        if all(abs(idx - b) >= max(3, min_sec_bars - 1) for b in boundaries):
            boundaries.append(idx)
    for sc, idx in cand_peaks:
        if len(boundaries) - 1 >= target_max_secs:
            break
        if all(abs(idx - b) >= min_sec_bars for b in boundaries):
            boundaries.append(idx)
    boundaries.sort()

    # Subdivide any excessively long section (> 18 bars) at its strongest internal novelty bar
    changed = True
    while changed:
        changed = False
        for bi in range(len(boundaries) - 1):
            a, b = boundaries[bi], boundaries[bi + 1]
            if b - a > 18:
                mid_sub = novelty_n[a + 4:b - 3]
                split_i = a + 4 + int(np.argmax(mid_sub))
                boundaries.insert(bi + 1, split_i)
                changed = True
                break

    # 4. Cluster sections by mean SSM feature cosine similarity to detect repeating Chorus (B -> B') & Verse (A -> A')!
    sec_means = []
    for bi in range(len(boundaries) - 1):
        a, b = boundaries[bi], boundaries[bi + 1]
        v = np.mean(bar_ssm_feats[a:b], axis=0)
        v = v / (float(np.linalg.norm(v)) + 1e-6)
        sec_means.append(v)

    cluster_labels = []
    cluster_reps = []  # list of (label_char, vec, first_sec_idx)
    next_char = ord("A")
    returning_from = []

    for si, vec in enumerate(sec_means):
        best_sim = -1.0
        best_lbl = None
        best_first = None
        for lbl, rep_v, first_idx in cluster_reps:
            sim = float(np.dot(vec, rep_v))
            if sim > best_sim:
                best_sim = sim
                best_lbl = lbl
                best_first = first_idx
        if best_sim >= 0.905 and si > 0:
            cluster_labels.append(best_lbl)
            returning_from.append(best_first)
        else:
            lbl = chr(next_char)
            next_char = min(ord("Z"), next_char + 1)
            cluster_labels.append(lbl)
            cluster_reps.append((lbl, vec, si))
            returning_from.append(None)

    # 5. Assign musical roles (intro, verse, chorus, bridge, outro) purely from arousal + recurrence + position
    sec_arousals = [float(np.mean(bar_vecs_6d[boundaries[i]:boundaries[i + 1], 0])) for i in range(len(boundaries) - 1)]
    med_a = float(np.median(sec_arousals))
    hi_a = float(np.percentile(sec_arousals, 68))

    sections = []
    n_s = len(boundaries) - 1
    for si in range(n_s):
        a, b = boundaries[si], boundaries[si + 1]
        ar = sec_arousals[si]
        prev_ar = sec_arousals[si - 1] if si > 0 else ar
        is_drop = (si > 0) and ((ar - prev_ar >= 0.14) or (ar >= hi_a and prev_ar < hi_a))

        if si == 0 and ar < med_a + 0.05:
            role = "intro"
        elif si == n_s - 1 and ar < hi_a:
            role = "outro"
        elif ar >= hi_a or is_drop:
            role = "chorus"
        elif returning_from[si] is None and si > 1 and si < n_s - 1:
            role = "bridge"
        else:
            role = "verse"

        sections.append({
            "id": si,
            "cluster": cluster_labels[si],
            "role": role,
            "name": f"{role}_{si + 1}",
            "bar_start": int(a),
            "bar_end": int(b),
            "start": round(float(bars[a][0]), 4),
            "end": round(float(bars[b - 1][1]), 4),
            "arousal": round(ar, 3),
            "structural_hit": bool(is_drop),
            "returning_from": returning_from[si],
        })

    return {
        "sections": sections,
        "novelty": [round(float(x), 3) for x in novelty_n],
        "ssm_mean": round(float(np.mean(ssm)), 3),
    }


# ==============================================================================
# LAYER 4 (OPTIONAL): HYBRID SEMANTIC CO-DIRECTOR (GEMINI / OLLAMA / OFFLINE LEXICAL)
# ==============================================================================
_LAST_LLM_DIRECTION_META = None


def compute_semantic_engine_biases(
    sections: list,
    lyrics_segments: list,
    allowed_engines: list,
    use_llm: bool = False,
) -> tuple:
    """
    Computes soft semantic affinity biases [0.0 .. 0.55] per section over `allowed_engines`.
    - Works 100% offline via multilingual lexical mood/imagery matching if `use_llm=False` or no API/Ollama available.
    - If `use_llm=True`, attempts Gemini 4 Helium / LLM Director V5 or local Ollama, falling back silently.
    """
    global _LAST_LLM_DIRECTION_META
    _LAST_LLM_DIRECTION_META = None
    biases = {sec["id"]: {} for sec in sections}
    mode_used = "local_mir_lexical"
    if not lyrics_segments and not use_llm:
        return biases, "pure_audio_mir"

    # Group lyric text per discovered section
    sec_texts = {}
    for sec in sections:
        s0, s1 = sec["start"], sec["end"]
        txts = [str(seg.get("text", "")) for seg in (lyrics_segments or []) if s0 - 0.5 <= 0.5 * (seg["start"] + seg["end"]) <= s1 + 0.5]
        sec_texts[sec["id"]] = " ".join(txts).strip()

    # Optional LLM Co-Director V5 pass (google-genai Gemini 4 Helium/Neon/Hydrogen, or local Ollama fallback)
    llm_direction_meta = None
    if use_llm:
        llm_json = None
        try:
            from ai.llm_director_v5 import direct_song_with_llm
            dur_est = max((float(s.get("end", 0.0)) for s in sections), default=180.0)
            llm_v5 = direct_song_with_llm(
                sections=sections,
                lyrics_segments=lyrics_segments,
                allowed_engines=allowed_engines,
                duration=dur_est,
            )
            if llm_v5 is not None:
                llm_direction_meta = llm_v5
                _LAST_LLM_DIRECTION_META = llm_v5
                mode_used = f"hybrid_llm_v5_{llm_v5.get('model', 'gemini')}"
                for sid, spec in (llm_v5.get("section_direction") or {}).items():
                    if sid in biases:
                        pri = str(spec.get("primary_engine", "")).upper()
                        ov = str(spec.get("overlay_engine") or "").upper()
                        if pri in allowed_engines:
                            biases[sid][pri] = 0.55
                        if ov in allowed_engines and ov != pri:
                            biases[sid][ov] = 0.22
        except Exception:
            llm_direction_meta = None

        if llm_direction_meta is None:
            prompt = (
                "You are a visionary music video art director. Given song sections with lyrics and energy, "
                "pick 1-2 best matching physics engines per section from this exact list: "
                + ", ".join(allowed_engines)
                + ". Reply ONLY valid JSON mapping section_id (string int) to list of engine names.\n"
                + json.dumps([{"id": s["id"], "role": s["role"], "arousal": s["arousal"], "lyrics": sec_texts[s["id"]][:280]} for s in sections], ensure_ascii=False)
            )
            try:
                body = json.dumps({"model": "llama3.2", "prompt": prompt, "stream": False}).encode("utf-8")
                req = urllib.request.Request("http://localhost:11434/api/generate", data=body, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=5) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                m = re.search(r"\{.*\}", res.get("response", ""), re.S)
                if m:
                    llm_json = json.loads(m.group(0))
                    mode_used = "hybrid_ollama_mir"
            except Exception:
                llm_json = None

            if isinstance(llm_json, dict):
                for k_str, eng_list in llm_json.items():
                    try:
                        sid = int(k_str)
                    except Exception:
                        continue
                    if sid in biases and isinstance(eng_list, list):
                        for rank, eng in enumerate(eng_list[:2]):
                            eu = str(eng).upper()
                            if eu in allowed_engines:
                                biases[sid][eu] = 0.24 if rank == 0 else 0.14

    # Universal offline multilingual lexical mood/imagery alignment (subtle soft bias, never overrides beat/MIR!)
    for sec in sections:
        sid = sec["id"]
        txt_l = sec_texts.get(sid, "").lower()
        if not txt_l:
            continue
        for eng in allowed_engines:
            info = ENGINE_SYNESTHESIA_20.get(eng)
            if not info:
                continue
            hits = sum(1 for tag in info["tags"] if tag in txt_l)
            if hits > 0:
                cur = biases[sid].get(eng, 0.0)
                biases[sid][eng] = max(cur, min(0.20, 0.10 * hits))

    return biases, mode_used


# ==============================================================================
# LAYER 2: GLOBAL OPTIMAL CHOREOGRAPHY SOLVER (VITERBI DP OVER ALL 20 ENGINES)
# ==============================================================================
def _snap_to_phrase_if_close(t_bar: float, lyrics_segments: list, max_snap: float = 0.30) -> float:
    """
    If a bar downbeat falls right inside the middle of a spoken word or within +-0.30s
    of a vocal phrase onset, gently align to the phrase onset while preserving musical beat-lock.
    """
    if not lyrics_segments:
        return t_bar
    best_t = t_bar
    best_d = max_snap
    for seg in lyrics_segments:
        st = float(seg["start"])
        d = abs(st - t_bar)
        if d < best_d:
            best_d = d
            best_t = st
    return best_t


def solve_viterbi_choreography(
    sections: list,
    bars: list,
    bar_vecs_6d: np.ndarray,
    allowed_engines: list,
    semantic_biases: dict,
    lyrics_segments: list = None,
    seed: int = None,
) -> list:
    """
    Divides each discovered musical section into exact 2-bar or 4-bar musical phrases (strictly Beat-Locked!)
    and runs Global Viterbi Dynamic Programming over `allowed_engines` to maximize:
      1. 6D Synesthetic Perceptual Affinity
      2. Visual Family Contrast & 60/40 Density Breathing (sparse <-> medium <-> dense)
      3. Zero Consecutive Repeats & Anti-Loop Diversity
      4. Structural Leitmotiv Escalation (returning Chorus B' recalls signature of B with higher escalation!)
    """
    engines = [e for e in allowed_engines if e in ENGINE_SYNESTHESIA_20] or list(ALL_20_ENGINES)
    E = len(engines)

    # 1. Build exact Beat-Locked musical phrase blocks (2 or 4 bars each) inside every section
    blocks = []
    for sec in sections:
        b0, b1 = sec["bar_start"], sec["bar_end"]
        n_bars = max(1, b1 - b0)
        # High arousal sections cut faster (every 2-3 bars ~4.5-6.5s); calm sections breathe longer (3-4 bars ~6.5-8.5s)
        avg_bar_s = (sec["end"] - sec["start"]) / float(n_bars)
        sec_intimacy = float(np.mean(bar_vecs_6d[b0:b1, 4]))
        target_s = 5.6 if sec["role"] == "chorus" else (8.8 if (sec["role"] in ("intro", "outro") or (sec_intimacy > 0.65 and sec["arousal"] < 0.45)) else 7.0)
        bars_per_blk = max(2, min(4, int(round(target_s / max(avg_bar_s, 0.8)))))

        cur = b0
        local_idx = 0
        while cur < b1:
            rem = b1 - cur
            step_b = rem if rem <= bars_per_blk + 1 else bars_per_blk
            end_b = min(b1, cur + step_b)
            t_start = float(bars[cur][0])
            t_end = float(bars[end_b - 1][1])
            vec6 = np.mean(bar_vecs_6d[cur:end_b], axis=0)
            blocks.append({
                "section_id": sec["id"],
                "section_name": sec["name"],
                "section_role": sec["role"],
                "cluster": sec["cluster"],
                "returning_from": sec["returning_from"],
                "is_section_entry": (local_idx == 0),
                "structural_hit": bool(sec["structural_hit"] and local_idx == 0),
                "bar_start": cur,
                "bar_end": end_b,
                "beat_start": round(t_start, 4),
                "start": round(t_start, 4),
                "end": round(t_end, 4),
                "vec6": vec6,
                "arousal": float(vec6[0]),
                "tension": float(vec6[1]),
                "intimacy": float(vec6[4]),
                "anticipation": float(vec6[5]),
            })
            cur = end_b
            local_idx += 1

    # Optional micro-alignment on non-entry cuts only if within +-0.12s (keeps beat-lock ultra tight < 120ms!)
    for bi in range(1, len(blocks)):
        if not blocks[bi]["structural_hit"]:
            snapped = _snap_to_phrase_if_close(blocks[bi]["start"], lyrics_segments, max_snap=0.11)
            blocks[bi]["start"] = round(snapped, 4)
            blocks[bi - 1]["end"] = round(snapped, 4)

    T = len(blocks)
    if T == 0:
        return []

    # 2. Precompute emission matrix Em[t, e] (6D perceptual match + semantic bias)
    eng_vecs = np.array([ENGINE_SYNESTHESIA_20[e]["vec"] for e in engines], dtype=np.float32)  # (E, 6)
    weights_6d = np.array([1.45, 1.15, 0.85, 0.70, 1.10, 1.05], dtype=np.float32)

    rng_v = np.random.RandomState(int(seed) % (2**31 - 1)) if seed is not None else np.random.RandomState()
    rng_tr = np.random.RandomState((int(seed) + 7919) % (2**31 - 1)) if seed is not None else np.random.RandomState()
    explore_noise = rng_v.gumbel(loc=0.0, scale=0.14, size=(T, E)).astype(np.float32)
    Em = np.zeros((T, E), dtype=np.float32)
    for t_i, blk in enumerate(blocks):
        v = blk["vec6"]
        diff = (eng_vecs - v[None, :]) * np.sqrt(weights_6d)[None, :]
        dist = np.sqrt(np.sum(diff * diff, axis=1))
        # High affinity in [0..1]
        aff = np.exp(-dist * 1.15)
        sec_bias = semantic_biases.get(blk["section_id"], {})
        taste_w = load_taste_profile_weights()
        for ei, eng in enumerate(engines):
            score_e = float(aff[ei]) + float(sec_bias.get(eng, 0.0)) + float(taste_w.get(eng, 0.0))
            # Hard art-direction guard: explosive chorus drops MUST hit with dynamic high-impact engines!
            if blk["structural_hit"] or (blk["section_role"] == "chorus" and blk["arousal"] > 0.62):
                eng_arousal = float(ENGINE_SYNESTHESIA_20[eng]["vec"][0])
                if eng_arousal < 0.48:
                    score_e -= 0.55
                elif eng in ("LIGHT_GATE_TUNNEL", "SPACETIME_FABRIC", "QUANTUM_ORBITALS", "KS", "MOIRE_TUNNEL", "CLIFFORD", "OPTICS_OIL_SLICK", "SYNAPTIC_ORIGAMI", "PRISMATIC_CRYSTAL_CAUSTICS"):
                    score_e += 0.14
            # Subtle signature boost for beloved LIGHT_GATE_TUNNEL on drops/choruses & KS (Kuramoto-Sivashinsky) on high tension!
            if eng == "LIGHT_GATE_TUNNEL" and (blk["section_role"] == "chorus" or blk["structural_hit"]):
                score_e += 0.10
            elif eng == "KS" and blk["tension"] >= 0.50:
                score_e += 0.10
            elif eng == "OPTICS_CAUSTICS":
                score_e -= 0.08
            Em[t_i, ei] = score_e + float(explore_noise[t_i, ei])

    # 3. Precompute transition matrix Tr[e_prev, e_cur] (contrast + density breathing + zero repeat!)
    Tr = np.zeros((E, E), dtype=np.float32)
    fams = [ENGINE_SYNESTHESIA_20[e]["family"] for e in engines]
    dens = [ENGINE_SYNESTHESIA_20[e]["density"] for e in engines]
    for i in range(E):
        for j in range(E):
            if i == j:
                Tr[i, j] = -1e6  # STRICT hard ban on consecutive duplicate engines
                continue
            score = 0.0
            if fams[i] == fams[j]:
                score -= 0.45  # Avoid two consecutive engines from same visual family
            else:
                score += 0.10
            # Reward 60/40 density breathing (sparse <-> dense or medium <-> sparse/dense)
            if dens[i] != dens[j]:
                score += 0.14
            elif dens[i] == "dense" and dens[j] == "dense":
                score -= 0.24  # Avoid visual fatigue from back-to-back dense full-screen engines
            Tr[i, j] = score

    # 4. Forward Viterbi with Anti-Loop Diversity Penalty + Structural Leitmotiv Memory!
    dp = np.full((T, E), -1e9, dtype=np.float32)
    back = np.zeros((T, E), dtype=np.int32)
    dp[0] = Em[0]

    # Track greedy/online usage to ensure broad showcase across all 20 engines over the song
    chosen_so_far = [int(np.argmax(dp[0]))]
    cluster_signature_engine = {blocks[0]["cluster"]: chosen_so_far[0]}

    for t_i in range(1, T):
        blk = blocks[t_i]
        # Count how often each engine appeared in the greedy prefix so far (gentle novelty pressure)
        counts = np.zeros(E, dtype=np.float32)
        recent_3 = set(chosen_so_far[-3:])
        for c_e in chosen_so_far:
            counts[c_e] += 1.0

        # Structural Leitmotiv bonus on returning Chorus entry!
        leitmotiv_bonus = np.zeros(E, dtype=np.float32)
        if blk["is_section_entry"] and blk["returning_from"] is not None and blk["section_role"] == "chorus":
            sig_e = cluster_signature_engine.get(blk["cluster"])
            if sig_e is not None and sig_e not in recent_3:
                leitmotiv_bonus[sig_e] = 0.32

        for j in range(E):
            novelty_pen = -0.14 * counts[j] - (0.55 if j in recent_3 else 0.0)
            cand_scores = dp[t_i - 1] + Tr[:, j] + Em[t_i, j] + novelty_pen + leitmotiv_bonus[j]
            best_i = int(np.argmax(cand_scores))
            dp[t_i, j] = cand_scores[best_i]
            back[t_i, j] = best_i

        best_now = int(np.argmax(dp[t_i]))
        chosen_so_far.append(best_now)
        if blk["is_section_entry"] and blk["cluster"] not in cluster_signature_engine:
            cluster_signature_engine[blk["cluster"]] = best_now

    # Backtrack optimal sequence
    seq_idx = [0] * T
    seq_idx[T - 1] = int(np.argmax(dp[T - 1]))
    for t_i in range(T - 2, -1, -1):
        seq_idx[t_i] = int(back[t_i + 1, seq_idx[t_i + 1]])

    # 5. Assemble final timeline entries with smart transitions, shaders, escalation & human-readable rationale
    transitions_calm = ["metamorphic_morph", "additive_crossfade", "camera_zoom_drift", "particle_dissolve"]
    lyric_layouts = ["monumental_center", "asymmetric_left", "diagonal_kinetic", "asymmetric_right"]

    timeline = []
    seen_clusters = {}
    for t_i, blk in enumerate(blocks):
        eng = engines[seq_idx[t_i]]
        info = ENGINE_SYNESTHESIA_20[eng]
        cl = blk["cluster"]
        visit_num = seen_clusters.get(cl, 0) + (1 if blk["is_section_entry"] else 0)
        if blk["is_section_entry"]:
            seen_clusters[cl] = visit_num
        escalation = 1.0 + min(0.28, max(0, visit_num - 1) * 0.14)

        if t_i == 0:
            tr = "cut"
        elif blk["structural_hit"]:
            tr = "light_portal"
        elif blk["arousal"] > 0.72 and info["density"] == "dense":
            tr = "camera_zoom_drift"
        else:
            tr = transitions_calm[int(rng_tr.randint(0, len(transitions_calm)))]

        # Pick artistic lyric layout matching engine density (sparse -> monumental/diagonal; dense -> asymmetric/lower)
        if info["density"] == "sparse":
            l_layout = lyric_layouts[0 if t_i % 2 == 0 else 2]
        else:
            l_layout = lyric_layouts[1 if t_i % 2 == 0 else 3]

        reason = (
            f"role={blk['section_role']}(cluster {cl}, visit #{max(1, visit_num)}) | "
            f"arousal={blk['arousal']:.2f}, tension={blk['tension']:.2f}, intimacy={blk['intimacy']:.2f} -> "
            f"{eng} ({info['family']}/{info['shader']}, affinity={Em[t_i, seq_idx[t_i]]:.2f})"
        )
        # 4-Act Dramatic Color Arc (Act III Singularity ONLY on instrumental bridges/low-arousal interludes,
        # NEVER on choruses and NEVER beneath active vocals!)
        song_frac = float(blk["start"]) / max(float(bars[-1][1]), 1.0)
        has_active_lyrics = any(
            float(seg.get("start", 0.0)) < float(blk["end"])
            and float(seg.get("end", 0.0)) > float(blk["start"])
            and bool(str(seg.get("text", "")).strip())
            for seg in (lyrics_segments or [])
        )
        if blk["section_role"] == "intro" or (song_frac < 0.22 and blk["section_role"] != "chorus"):
            color_act = "act_1_genesis"
        elif blk["section_role"] == "outro":
            color_act = "act_1_genesis"
        elif blk["section_role"] == "chorus":
            color_act = "act_4_apotheosis" if song_frac >= 0.58 else "act_2_eruption"
        elif (
            (blk["section_role"] == "bridge" or (0.45 <= song_frac <= 0.68 and blk["arousal"] < 0.42))
            and not has_active_lyrics
            and blk["intimacy"] < 0.72
        ):
            color_act = "act_3_singularity"
        else:
            color_act = "act_2_eruption"

        # V3.7 Multi-Stem Dual-Layer Hybrid Pairing (Foundation=Bass+Drums + Overlay=Vocals+Guitars/Other!)
        hyb = pick_hybrid_overlay_engine(
            eng, blk["section_role"], blk["arousal"], blk["intimacy"], scene_idx=t_i, allowed_engines=engines, rng=rng_tr
        )

        timeline.append({
            "start": blk["start"],
            "end": blk["end"],
            "color_act": color_act,
            "overlay_engine": hyb["overlay_engine"] if hyb else None,
            "overlay_strength": hyb["overlay_strength"] if hyb else 0.0,
            "beat_start": blk["beat_start"],
            "bar_start": blk["bar_start"],
            "bar_end": blk["bar_end"],
            "section": blk["section_name"],
            "section_role": blk["section_role"],
            "cluster": cl,
            "escalation": round(escalation, 2),
            "energy": "high" if blk["arousal"] > 0.62 else ("low" if blk["arousal"] < 0.32 else "mid"),
            "arousal": round(blk["arousal"], 3),
            "tension": round(blk["tension"], 3),
            "anticipation": round(blk["anticipation"], 3),
            "engine": eng,
            "family": info["family"],
            "density": info["density"],
            "shader": info["shader"],
            "psychedelia": round(float(np.clip(0.14 + blk["tension"] * 0.34 + blk["arousal"] * 0.24 + (0.14 if blk["section_role"] in ("chorus", "bridge") else 0.0), 0.10, 0.72)), 3),
            "transition": tr,
            "lyric_layout": l_layout,
            "reason": reason,
        })

    return timeline


# ==============================================================================
# LAYER 3: AUTONOMOUS SYNESTHETIC PALETTE GENERATOR (100% AUDIO-DRIVEN)
# ==============================================================================
def derive_synesthetic_palette(bar_vecs_6d: np.ndarray, bpm: float, abs_stats: dict = None) -> dict:
    """
    Translates ANY song's TRUE absolute acoustic DNA (brightness/centroid, percussive arousal,
    vocal intimacy, harmonic tension, dynamic range, BPM) into a vivid, cohesive 4-color palette!
    """
    abs_s = abs_stats or {}
    mean_arousal = float(abs_s.get("raw_drums", np.mean(bar_vecs_6d[:, 0]))) * 0.55 + float(abs_s.get("raw_bass", 0.5)) * 0.45
    mean_tension = float(np.mean(bar_vecs_6d[:, 1])) * 0.55 + float(abs_s.get("raw_chord_chg", 0.35)) * 0.45
    mean_temp = float(abs_s.get("raw_cent", np.mean(bar_vecs_6d[:, 2])))
    mean_valence = float(np.clip(mean_temp * 0.55 + float(abs_s.get("raw_vocals", 0.5)) * 0.45, 0.0, 1.0))
    dyn_range = float(abs_s.get("raw_dyn", np.percentile(bar_vecs_6d[:, 0], 95) - np.percentile(bar_vecs_6d[:, 0], 10)))

    # Map continuous absolute acoustic DNA into curated cinema-grade vivid harmonies (never muddy!)
    if mean_temp >= 0.52 and (mean_arousal >= 0.46 or bpm >= 112.0):
        # Electric / Prog / Cyberpunk Neon: Deep Indigo + Electric Cyan + Ultraviolet + Neon Magenta
        name = "synesthetic_cyber_neon"
        pal = {
            "base_bg": "#060412",
            "primary": "#00F0FF",
            "secondary": "#7B2CBF",
            "accent": "#FF1E9E",
            "text_color": "#F5F7FF",
        }
        vib, ca = 1.44, 0.16
    elif mean_temp < 0.46 and mean_tension >= 0.48:
        # Dark Analog Prog / Stoner / Dramatic: Warm Obsidian + Molten Amber + Deep Plum + Crimson/Copper
        name = "synesthetic_solar_obsidian"
        pal = {
            "base_bg": "#0C0708",
            "primary": "#FFB703",
            "secondary": "#6A1B4D",
            "accent": "#FF3B5C",
            "text_color": "#F9F3EA",
        }
        vib, ca = 1.24, 0.10
    elif mean_valence >= 0.56 and mean_arousal < 0.50:
        # Ethereal / Dream-Pop / Ambient: Abyssal Teal + Bioluminescent Turquoise + Astral Cobalt + Orchid
        name = "synesthetic_bioluminescent"
        pal = {
            "base_bg": "#040A12",
            "primary": "#38EFCE",
            "secondary": "#284B9B",
            "accent": "#E040FB",
            "text_color": "#F0FAFF",
        }
        vib, ca = 1.26, 0.12
    else:
        # Nocturnal Lunar / Indie Psychedelic: Midnight Indigo + Ice Azure + Astral Violet + Electric Orchid
        name = "synesthetic_lunar_prism"
        pal = {
            "base_bg": "#060513",
            "primary": "#4CC9F0",
            "secondary": "#562C91",
            "accent": "#F72585",
            "text_color": "#F3F2FA",
        }
        vib, ca = 1.40, 0.15

    return {
        "name": name,
        "acoustic_dna": {
            "bpm": round(bpm, 1),
            "arousal": round(mean_arousal, 3),
            "tension": round(mean_tension, 3),
            "temperature": round(mean_temp, 3),
            "valence": round(mean_valence, 3),
            "dynamic_range": round(dyn_range, 3),
        },
        "palette": {
            "mode": "auto_synesthetic",
            **pal,
            "section_evolution": {
                "intro":  {"saturation": 0.98, "accent_mix": 0.56, "atmosphere": 0.14},
                "verse":  {"saturation": 1.04, "accent_mix": 0.72, "atmosphere": 0.15},
                "chorus": {"saturation": 1.14, "accent_mix": 1.00, "atmosphere": 0.18},
                "bridge": {"saturation": 0.92, "accent_mix": 0.68, "atmosphere": 0.13},
                "outro":  {"saturation": 0.90, "accent_mix": 0.56, "atmosphere": 0.12},
            },
        },
        "postfx_hints": {
            "neon_vibrancy": vib,
            "chromatic_aberration": ca,
            "bloom_strength": 0.54 if mean_arousal >= 0.45 else 0.44,
        },
    }


# ==============================================================================
# LAYER 4: PRE-RENDER SELF-AUDIT & MASTER V3 ORCHESTRATOR
# ==============================================================================
def audit_director_plan(timeline: list, events: list, beat_times: list, sections: list) -> dict:
    """Self-critique before rendering: verifies exact beat-lock, entropy, contrast & zero repeats."""
    if not timeline:
        return {"passed": False, "reason": "empty_timeline"}

    # 1. Exact Beat-Lock audit (distance of every cut > 0 to nearest real beat in milliseconds)
    bt_arr = np.array(beat_times, dtype=np.float32) if beat_times else np.array([0.0], dtype=np.float32)
    cut_errors_ms = []
    for sc in timeline[1:]:
        t_cut = float(sc["start"])
        d_ms = float(np.min(np.abs(bt_arr - t_cut))) * 1000.0
        cut_errors_ms.append(round(d_ms, 1))
    max_err_ms = max(cut_errors_ms) if cut_errors_ms else 0.0
    mean_err_ms = float(np.mean(cut_errors_ms)) if cut_errors_ms else 0.0

    # 2. Engine diversity (Shannon entropy & consecutive repeat check)
    engs = [sc["engine"] for sc in timeline]
    consec_repeats = sum(1 for i in range(1, len(engs)) if engs[i] == engs[i - 1])
    unique_engs = sorted(set(engs))
    probs = np.array([engs.count(e) / float(len(engs)) for e in unique_engs], dtype=np.float32)
    entropy = float(-np.sum(probs * np.log2(probs + 1e-9)))
    max_ent = math.log2(max(2, len(unique_engs)))

    # 3. Dynamic contrast between chorus & verse scenes
    ch_a = [sc["arousal"] for sc in timeline if sc["section_role"] == "chorus"]
    vs_a = [sc["arousal"] for sc in timeline if sc["section_role"] in ("verse", "intro")]
    contrast_delta = round((float(np.mean(ch_a)) - float(np.mean(vs_a))), 3) if (ch_a and vs_a) else 0.0

    # 4. Leitmotiv recurrences detected
    recurrences = [s for s in sections if s.get("returning_from") is not None]

    passed = (consec_repeats == 0) and (len(unique_engs) >= min(6, len(timeline))) and (max_err_ms <= 130.0)
    return {
        "passed": bool(passed),
        "total_scenes": len(timeline),
        "unique_engines_used": len(unique_engs),
        "engines_list": unique_engs,
        "consecutive_repeats": int(consec_repeats),
        "shannon_entropy": round(entropy, 3),
        "normalized_diversity": round(entropy / max(max_ent, 1e-6), 3),
        "beat_lock_mean_err_ms": round(mean_err_ms, 1),
        "beat_lock_max_err_ms": round(max_err_ms, 1),
        "chorus_vs_verse_arousal_delta": contrast_delta,
        "structural_events_count": len(events),
        "leitmotiv_recurrences": len(recurrences),
    }


def compose_v3_synesthetic_plan(
    audio_data: dict,
    fps: int,
    duration: float,
    allowed_engines: list = None,
    lyrics_segments: list = None,
    use_ai_director: bool = False,
    save_plan_path: str = None,
    seed: int = None,
) -> dict:
    """
    Master 4-Layer V3 Synesthetic Brain entry point.
    Takes ANY audio_data dict (zero manual timestamps or sections needed!) and returns a
    complete, audited audiovisual direction plan.
    """
    engines_pool = [e for e in (allowed_engines or ALL_20_ENGINES) if e in ENGINE_SYNESTHESIA_20] or list(ALL_20_ENGINES)

    # Layer 1: MIR Beat/Bar Grid + 6D Perception + SSM Structure Discovery
    grid = extract_exact_beat_and_bar_grid(audio_data, fps=fps, duration=duration)
    bar_vecs_6d, bar_ssm_feats, abs_stats = compute_bar_synesthetic_features(audio_data, grid["bars"], fps=fps)
    struct = discover_structure_ssm(bar_vecs_6d, bar_ssm_feats, grid["bars"])
    sections = struct["sections"]

    # Layer 4 (Semantic Co-Director bias — optional Gemini/Ollama or 100% offline lexical)
    sem_biases, sem_mode = compute_semantic_engine_biases(sections, lyrics_segments or [], engines_pool, use_llm=use_ai_director)

    # Layer 2: Global Viterbi DP Choreography Solver (Beat-Locked + Phrase-Locked + Leitmotivs)
    timeline = solve_viterbi_choreography(
        sections, grid["bars"], bar_vecs_6d, engines_pool, sem_biases, lyrics_segments=lyrics_segments
    , seed=seed)

    # Structural-only optical events strictly locked to discovered section drops & climax
    events = []
    for sec in sections:
        if sec.get("structural_hit") and sec["start"] > 2.0:
            if not any(abs(sec["start"] - e["start"]) < 6.0 for e in events if e["type"] == "shockwave_burst"):
                events.append({
                    "type": "shockwave_burst",
                    "start": round(sec["start"], 4),
                    "end": round(min(duration, sec["start"] + 0.90), 4),
                    "fade": 0.14,
                    "style_act": 1,
                    "reason": f"auto_ssm_drop:{sec['name']}",
                })

    # Place signature 4D tesseract strictly at the peak-arousal chorus climax!
    choruses = [s for s in sections if s["role"] == "chorus"]
    if choruses:
        peak_ch = max(choruses, key=lambda s: (s["arousal"], s["start"]))
        c_mid = 0.5 * (peak_ch["start"] + peak_ch["end"])
        events.append({
            "type": "tesseract",
            "start": round(max(0.0, c_mid - 2.2), 4),
            "end": round(min(duration, c_mid + 2.4), 4),
            "fade": 0.6,
            "style_act": 2,
            "reason": f"auto_climax_4d:{peak_ch['name']}",
        })
    events.sort(key=lambda e: e["start"])

    # Layer 3: Autonomous Synesthetic Palette derived from acoustic DNA
    auto_color = derive_synesthetic_palette(bar_vecs_6d, grid["bpm"], abs_stats=abs_stats)

    # Layer 4: Self-Audit before rendering
    audit = audit_director_plan(timeline, events, grid["beat_times"], sections)

    # Derive non-overlapping Reel 9:16 hooks (preferring LLM Director V5 hooks first!)
    reel_hooks = []
    llm_dir = _LAST_LLM_DIRECTION_META if use_ai_director else None
    if isinstance(llm_dir, dict) and llm_dir.get("reel_hooks"):
        for hk in llm_dir["reel_hooks"]:
            try:
                st_h = max(0.0, min(float(duration) - 8.0, float(hk["start"])))
                en_h = max(st_h + 8.0, min(float(duration), float(hk["end"])))
                reel_hooks.append({
                    "start": round(st_h, 2),
                    "end": round(en_h, 2),
                    "duration": round(en_h - st_h, 2),
                    "label": str(hk.get("label") or "LLM Hook"),
                    "reason": str(hk.get("reason") or f"Directed by {llm_dir.get('model', 'LLM')}"),
                })
            except Exception:
                continue

    chorus_sorted = sorted(
        sections,
        key=lambda s: float(s.get("arousal", 0.5)) + (0.6 if s.get("role") == "chorus" else 0.0) + (0.45 if s.get("structural_hit") else 0.0),
        reverse=True,
    )
    clip_d = min(float(duration), 20.0)
    for s in chorus_sorted:
        if len(reel_hooks) >= 3:
            break
        st_h = max(0.0, min(max(0.0, float(duration) - clip_d), float(s["start"])))
        en_h = min(float(duration), st_h + clip_d)
        if not any(st_h < h["end"] - 1.5 and en_h > h["start"] + 1.5 for h in reel_hooks):
            reel_hooks.append({
                "start": round(st_h, 2),
                "end": round(en_h, 2),
                "duration": round(en_h - st_h, 2),
                "label": f"{str(s.get('role', 'peak')).title()} Hook",
                "reason": f"MIR peak ({s.get('name', 'section')})",
            })

    plan = {
        "version": "5.2-helium-synesthesia",
        "seed": seed,
        "art_mode_hint": (llm_dir.get("art_mode") if isinstance(llm_dir, dict) and llm_dir.get("art_mode") else ("analog_cel" if (abs_stats.get("raw_cent", 0.55) < 0.44 and grid["bpm"] < 142.0) else "cinema_hdr")),
        "semantic_mode": sem_mode,
        "bpm": grid["bpm"],
        "duration": round(float(duration), 3),
        "bar_count": len(grid["bars"]),
        "downbeat_phase": grid["downbeat_phase"],
        "auto_color": auto_color,
        "sections": sections,
        "timeline": timeline,
        "events": events,
        "reel_hooks": reel_hooks,
        "llm_direction": llm_dir,
        "audit": audit,
    }

    if save_plan_path:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(save_plan_path)), exist_ok=True)
            with open(save_plan_path, "w", encoding="utf-8") as f:
                json.dump(plan, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    return plan
