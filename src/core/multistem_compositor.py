# (C) Rebeldia Cosmica | Cosmic-Generator V4.1 Multi-Stem Hybrid Compositor
# True Multi-Stem Visual Architecture (100% Song-Invariant):
#   Separates the musical mix into two orthogonal visual stem buses:
#     - FOUNDATION BUS (`drums`, `kick_hit`, `snare_hit`, `bass`, `bass_punch`, `sub_bass_punch`):
#       Drives a deep spatial world leaning into velvet shadows + Primary hue.
#     - MELODIC/SCULPTURAL OVERLAY BUS (`vocals`, `vocal_attack`, `vocal_f0`, `other`, `chord_change`,
#       `hihat_shimmer`, `guitar_flux`, `melodic_brightness`):
#       Drives a translucent sculptural world leaning into luminous Accent + Crystal highlights.
#
#   Compositing Mathematics:
#     Uses groove-locked musical sidechain harmony + luminance-aware optical depth occlusion:
#       - Dark cosmos in the Overlay is 100% transparent (never darkens the Foundation).
#       - When drums/bass punch, the Foundation breathes crisply forward while the Overlay yields gently.
#       - When vocals/guitars bloom, the Overlay glides forward with soft depth occlusion and a delicate
#         Fresnel separation halo so primary world + overlay + parallax dust breathe together cleanly.

import math
import cv2
import numpy as np


# V3.8+ STRICTLY CURATED ZERO-CLASH HYBRID CATALOG:
#   - Dense full-frame textures (`OPTICS_OIL_SLICK`, `GS`, `KS`, `LENIA`, `WAVE`, `OPTICS_CAUSTICS`)
#     NEVER mix with heavy polygons/spheres (`PRISMATIC_CRYSTAL`, `SYNAPTIC_ORIGAMI`, `CHAOS`, `CHLADNI`).
#     They run PURE solo ~75% of the time, or pair ONLY with ultra-airy `CONSTELLATION_WEB` / `CURL_SPIRITS`.
#   - Open cosmic worlds (`LIGHT_GATE_TUNNEL`, `DEEP_SPACE_WARP`, `EVENT_HORIZON_REFLECTION`, `MOIRE_TUNNEL`,
#     `SPACETIME_FABRIC`) pair cleanly with translucent blown-glass & light sculptures.
DENSE_SOLO_PREFERRED_ENGINES = {
    "OPTICS_OIL_SLICK", "GS", "KS", "LENIA", "WAVE", "OPTICS_CAUSTICS", "OPTICS_QUANTUM_KERR", "CLIFFORD", "SYNAPTIC_ORIGAMI", "LIGHT_GATE_TUNNEL",
}

HYBRID_PAIR_CATALOG = {
    # Open spatial worlds -> lush sculptural multi-stem pairings
    "LIGHT_GATE_TUNNEL":          ["CONSTELLATION_WEB", "CURL_SPIRITS"],  # Zero central-object blowout on bright tunnel core
    "DEEP_SPACE_WARP":            ["QUANTUM_ORBITALS", "PRISMATIC_CRYSTAL_CAUSTICS", "SYNAPTIC_ORIGAMI", "CONSTELLATION_WEB"],
    "EVENT_HORIZON_REFLECTION":   ["CURL_SPIRITS", "CONSTELLATION_WEB", "QUANTUM_ORBITALS"],
    "MOIRE_TUNNEL":               ["CONSTELLATION_WEB", "CURL_SPIRITS"],
    "SPACETIME_FABRIC":           ["QUANTUM_ORBITALS", "CURL_SPIRITS", "CONSTELLATION_WEB"],
    "MIRROR_FEEDBACK_CHAMBER":    ["CURL_SPIRITS", "CONSTELLATION_WEB"],
    # Sculptural hero worlds -> ONLY ultra-airy background/silk companions
    "QUANTUM_ORBITALS":           ["CONSTELLATION_WEB", "CURL_SPIRITS", "CHLADNI_CYMATICS"],
    "PRISMATIC_CRYSTAL_CAUSTICS": ["CONSTELLATION_WEB", "CURL_SPIRITS"],
    "CHLADNI_CYMATICS":           ["CURL_SPIRITS", "QUANTUM_ORBITALS"],
    "CHAOS":                      ["CURL_SPIRITS", "CONSTELLATION_WEB"],
    "IFS":                        ["QUANTUM_ORBITALS", "CONSTELLATION_WEB", "CURL_SPIRITS"],
    "SYNAPTIC_ORIGAMI":           ["CONSTELLATION_WEB", "CURL_SPIRITS"],
    "CLIFFORD":                   ["CONSTELLATION_WEB", "CURL_SPIRITS"],
    # Dense full-frame textures -> PURE solo preferred; when mixed, ONLY airy constellations or silk
    "OPTICS_OIL_SLICK":           ["CONSTELLATION_WEB"],
    "GS":                         ["CONSTELLATION_WEB", "CURL_SPIRITS"],
    "KS":                         [],  # Kuramoto-Sivashinsky shines 100% PURE (zero clutter)
    "LENIA":                      ["CONSTELLATION_WEB"],
    "WAVE":                       ["CONSTELLATION_WEB", "CURL_SPIRITS"],
    "OPTICS_CAUSTICS":            [],  # Pure solo only
    "OPTICS_QUANTUM_KERR":        ["CONSTELLATION_WEB"],
    "CURL_SPIRITS":               ["CONSTELLATION_WEB"],
    "CONSTELLATION_WEB":          ["QUANTUM_ORBITALS", "PRISMATIC_CRYSTAL_CAUSTICS", "CURL_SPIRITS"],
}

OVERLAY_CAPABLE_ENGINES = {
    "QUANTUM_ORBITALS",
    "CURL_SPIRITS",
    "CHLADNI_CYMATICS",
    "CONSTELLATION_WEB",
    "SYNAPTIC_ORIGAMI",
    "PRISMATIC_CRYSTAL_CAUSTICS",
}


def pick_hybrid_overlay_engine(
    base_engine: str,
    section_role: str,
    arousal: float,
    intimacy: float,
    scene_idx: int,
    allowed_engines: list | None = None,
    rng: np.random.RandomState | None = None,
) -> dict | None:
    """
    Stochastic Zero-Clash Hybrid Selector:
      - Targets ~55% PURE solo scenes & ~45% curated Multi-Stem Hybrids across the song.
      - Dense engines (`KS`, `OPTICS_OIL_SLICK`, `GS`, `CLIFFORD`, etc.) stay PURE ~75-100% of the time.
      - Uses `rng` so every render explores fresh, musical combinations while guaranteeing zero visual soup.
    """
    base = str(base_engine).upper()
    cands = HYBRID_PAIR_CATALOG.get(base) or []
    if not cands:
        return None
    if section_role in ("intro", "outro") or (arousal < 0.25 and intimacy < 0.50):
        return None

    r = rng if rng is not None else np.random.RandomState(42 + scene_idx * 17)
    if base in DENSE_SOLO_PREFERRED_ENGINES:
        p_hybrid = 0.22 if section_role == "chorus" else 0.14
    elif section_role == "chorus":
        p_hybrid = 0.62
    elif section_role == "bridge":
        p_hybrid = 0.48
    else:
        p_hybrid = 0.42

    if float(r.rand()) > p_hybrid:
        return None

    allowed = set(str(e).upper() for e in (allowed_engines or OVERLAY_CAPABLE_ENGINES))
    valid = [e for e in cands if e in allowed and e != base]
    if not valid:
        return None

    ov_eng = valid[int(r.randint(0, len(valid)))]
    return {
        "overlay_engine": ov_eng,
        "base_stem_bus": "drums_bass",
        "overlay_stem_bus": "vocals_other",
        "overlay_strength": round(0.82 if section_role == "chorus" else 0.72, 2),
    }


def split_stems_for_layers(stems: dict) -> tuple[dict, dict]:
    """
    Strictly separates the incoming stem dictionary into two orthogonal physical drivers:
      - `stems_base` (DRUMS + BASS + SUB-BASS): drives foundation physics (vocals/other damped to ~15%).
      - `stems_overlay` (VOCALS + OTHER/GUITARS + HI-HATS): drives floating sculptural overlay (drums/bass damped).
    Safely propagates any optional enriched stem attributes via `.get(...)`.
    """
    s = stems or {}
    dr = float(s.get("drums", 0.35))
    ba = float(s.get("bass", 0.45))
    vo = float(s.get("vocals", 0.35))
    ot = float(s.get("other", 0.40))
    kh = float(s.get("kick_hit", s.get("drums_hit", 0.0)))
    sh = float(s.get("snare_hit", s.get("drums_hit", 0.0) * 0.6))
    bp = max(float(s.get("bass_punch", 0.0)), float(s.get("sub_bass_punch", 0.0)))
    va = float(s.get("vocal_attack", 0.0))
    cc = float(s.get("chord_change", 0.0))
    hh = max(float(s.get("hihat_shimmer", ot)), float(s.get("hihat_hit", 0.0)) * 0.9)
    g_flux = float(s.get("harmonic_flux", s.get("guitar_flux", ot)))
    m_bright = float(s.get("melodic_brightness", ot))
    v_pres = float(s.get("vocal_presence", vo))

    stems_base = dict(s)
    stems_base.update({
        "drums": min(1.0, dr * 1.12),
        "bass": min(1.0, ba * 1.15),
        "drums_hit": min(1.0, max(kh, sh) * 1.12),
        "kick_hit": min(1.0, kh * 1.16),
        "snare_hit": min(1.0, sh * 1.10),
        "bass_punch": min(1.0, bp * 1.16),
        # Suppress melodic stems so Foundation visibly obeys rhythm + low-end groove
        "vocals": vo * 0.14,
        "vocal_attack": va * 0.10,
        "vocal_presence": v_pres * 0.14,
        "other": ot * 0.22,
        "guitar_flux": g_flux * 0.20,
        "tension": float(np.clip(0.55 * dr + 0.45 * ba, 0.0, 1.0)),
    })

    melodic_drive = float(np.clip(0.54 * max(vo, v_pres * 0.9) + 0.46 * max(ot, g_flux * 0.85, m_bright * 0.80), 0.0, 1.0))
    stems_overlay = dict(s)
    stems_overlay.update({
        "vocals": min(1.0, vo * 1.24),
        "vocal_attack": min(1.0, va * 1.28),
        "vocal_presence": min(1.0, v_pres * 1.20),
        "other": min(1.0, ot * 1.20),
        "guitar_flux": min(1.0, g_flux * 1.22),
        "chord_change": min(1.0, cc * 1.25),
        "hihat_shimmer": min(1.0, hh * 1.16),
        # Suppress kick/bass so Overlay dances cleanly to vocals + guitars/synths
        "drums": melodic_drive * 0.26,
        "bass": melodic_drive * 0.34 + vo * 0.24,
        "drums_hit": max(va * 0.82, cc * 0.65),
        "kick_hit": va * 0.62,
        "snare_hit": max(va * 0.72, cc * 0.56),
        "bass_punch": va * 0.42,
        "tension": melodic_drive,
    })
    return stems_base, stems_overlay


def split_palette_for_layers(sec_pal: dict) -> tuple[dict, dict]:
    """
    Complementary Color-Role Separation inside the song's locked palette:
      - Foundation gets deeper shadows + stronger Primary / Secondary grounding.
      - Overlay gets higher Accent presence so the two layers visually interlock cleanly.
    """
    pri = sec_pal.get("primary", (255, 240, 0))
    acc = sec_pal.get("accent", (158, 30, 255))

    pal_base = dict(sec_pal)
    pal_base["accent_mix"] = float(np.clip(float(sec_pal.get("accent_mix", 0.6)) * 0.48, 0.18, 0.52))
    pal_base["accent"] = (
        int(pri[0] * 0.55 + acc[0] * 0.45),
        int(pri[1] * 0.55 + acc[1] * 0.45),
        int(pri[2] * 0.55 + acc[2] * 0.45),
    )

    pal_ov = dict(sec_pal)
    pal_ov["base_bg"] = (0, 0, 0)  # Pure transparent black backdrop for clean optical screen compositing
    pal_ov["primary"] = acc
    pal_ov["accent"] = pri
    pal_ov["accent_mix"] = min(1.0, float(sec_pal.get("accent_mix", 0.65)) + 0.22)
    return pal_base, pal_ov


def composite_multistem_layers(
    base_bgr: np.ndarray,
    overlay_bgr: np.ndarray,
    vocals: float = 0.5,
    other: float = 0.5,
    drums: float = 0.5,
    bass: float = 0.5,
    overlay_strength: float = 0.78,
    kick_hit: float = 0.0,
    snare_hit: float = 0.0,
    bass_punch: float = 0.0,
    vocal_attack: float = 0.0,
    beat_phase: float = 0.0,
) -> np.ndarray:
    """
    Groove-Locked Optical Depth-Screen Hybrid Compositor (ZERO washed-out mush, ZERO fighting layers):
      1. Musical Sidechain Harmony: Foundation swells crisply on drums/bass/kick while Overlay
         breathes forward on vocals/vocal_attack/other with gentle groove-locked micro-ducking.
      2. Clean Dark-Floor Keying: Strips background noise below dark floor so black stays velvet clear.
      3. Optical Depth Occlusion + Edge Separation: Softly attenuates Foundation strictly behind
         luminous Overlay silhouettes so foreground & background occupy unmistakable 3D depth planes.
      4. Chroma-Preserving Soft-Knee HDR Roll-off: Intersecting neon ribbons glow like optical glass
         without clipping to flat chalky white.
    """
    b = base_bgr.astype(np.float32) / 255.0
    o = overlay_bgr.astype(np.float32) / 255.0

    mel_energy = float(np.clip(0.58 * vocals + 0.34 * other + 0.24 * vocal_attack, 0.0, 1.15))
    rhy_energy = float(np.clip(0.52 * drums + 0.42 * bass + 0.22 * max(kick_hit, bass_punch), 0.0, 1.15))

    # Subtle groove-locked musical sidechain breathing between foundation and overlay
    groove_pulse = 0.5 + 0.5 * math.cos(float(beat_phase) * math.tau)
    sidechain_duck = float(np.clip(max(kick_hit, bass_punch) * 0.16, 0.0, 0.18))
    ov_gain = float(np.clip(overlay_strength * (0.44 + 0.74 * min(1.0, mel_energy)) * (1.0 - sidechain_duck), 0.26, 1.06))
    base_gain = float(np.clip(0.68 + 0.26 * min(1.0, rhy_energy) + groove_pulse * 0.04, 0.62, 0.98))

    # Clean foreground luminance mask from Overlay (thresholding dark void cleanly to 0)
    ov_luma = 0.114 * o[:, :, 0] + 0.587 * o[:, :, 1] + 0.299 * o[:, :, 2]
    ov_mask = np.clip((ov_luma - 0.065) / 0.46, 0.0, 1.0)
    ov_alpha = np.clip((ov_luma - 0.042) / 0.135, 0.0, 1.0)
    ov_alpha = ov_alpha * ov_alpha * (3.0 - 2.0 * ov_alpha)

    h, w = b.shape[:2]
    m_small = cv2.resize(ov_mask, (max(8, w // 4), max(8, h // 4)), interpolation=cv2.INTER_AREA)
    depth_occlude = cv2.resize(cv2.GaussianBlur(m_small, (0, 0), 4.2), (w, h), interpolation=cv2.INTER_LINEAR)[..., None]

    # Subtle silhouette rim clarity (separates luminous overlay edges from foundation behind)
    ov_clean = o * ov_alpha[..., None] * ov_gain
    occ_strength = (0.46 + 0.12 * min(1.0, vocals + vocal_attack)) * min(1.0, ov_gain)
    base_sculpted = b * base_gain * (1.0 - depth_occlude * occ_strength)

    # Energy-balanced screen + optical additive fusion
    b_clip = np.clip(base_sculpted, 0.0, 1.0)
    o_clip = np.clip(ov_clean, 0.0, 1.0)
    screen_part = 1.0 - (1.0 - b_clip) * (1.0 - o_clip)
    add_part = base_sculpted + ov_clean * (0.88 + min(0.14, snare_hit * 0.14))
    out = screen_part * 0.52 + add_part * 0.48

    # Chroma-preserving soft-knee HDR highlight rolloff (preserves vivid saturation in peaks!)
    peak = np.maximum(np.max(out, axis=2, keepdims=True), 1e-6)
    compressed_peak = peak / (1.0 + np.maximum(peak - 0.82, 0.0) * 0.72)
    out = out * (compressed_peak / peak)
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)
