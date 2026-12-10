# (C) Rebeldia Cosmica | Cosmic-Generator V3.4 Auteur Edition
# 4 Auteur Film-Direction Modules (100% Song-Invariant):
#   1. 4-Act Dramatic Color Arc (`compute_4act_palette_bgr`)
#      Act I Genesis (contained/abyssal) -> Act II Eruption (electric) ->
#      Act III Singularity (extreme bridge contrast shift!) -> Act IV Apotheosis (spectral climax -> circular return)
#   2. Metamorphic Match-Cut Physics Seeding (`seed_engine_from_prev_frame`)
#      Uses the luminous silhouette of the last rendered frame of Scene N as the initial physical
#      condition (V field in GS, biomass in LENIA, particles in CHLADNI, perturbation in KS/WAVE) of Scene N+1!
#   3. 70s Analog Cel / Gouache & Ink Shader (`apply_analog_cel_70s`)
#      Optional Moebius / Rene Laloux / 1970s hand-inked psychedelic aesthetic (selectable via --art-mode or auto)
#   4. Shared Optical Rack-Focus (`apply_shared_rack_focus`)
#      Softly pulls lens focus off the 3D background while intimate editorial lyrics enter razor-sharp focus,
#      then smoothly returns focus to 100% on the physical simulation when the voice rests!
#   5. Pre-Drop Physical Time Dilation (`compute_time_dilation_scale`)
#      Contracts physical simulation speed to ~0.28x during pre-drop anticipation, snapping to 1.55x on drop bar!

import math
import cv2
import numpy as np


# ==============================================================================
# 1. 4-ACT DRAMATIC COLOR ARC (SMOOTH CROSS-ACT PALETTE EVOLUTION)
# ==============================================================================
def _lerp_bgr(c0: tuple, c1: tuple, u: float) -> tuple:
    u = float(np.clip(u, 0.0, 1.0))
    return (
        int(round(c0[0] * (1.0 - u) + c1[0] * u)),
        int(round(c0[1] * (1.0 - u) + c1[1] * u)),
        int(round(c0[2] * (1.0 - u) + c1[2] * u)),
    )


def _scale_sat_bgr(bgr: tuple, sat_mul: float, val_mul: float = 1.0) -> tuple:
    px = np.uint8([[list(bgr)]])
    hsv = cv2.cvtColor(px, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[0, 0, 1] = np.clip(hsv[0, 0, 1] * float(sat_mul), 0, 255)
    hsv[0, 0, 2] = np.clip(hsv[0, 0, 2] * float(val_mul), 0, 255)
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)[0, 0]
    return (int(out[0]), int(out[1]), int(out[2]))


def _bgr_luma(bgr: tuple) -> float:
    return 0.114 * float(bgr[0]) + 0.587 * float(bgr[1]) + 0.299 * float(bgr[2])


def _cap_luma_bgr(bgr: tuple, max_luma: float) -> tuple:
    luma = _bgr_luma(bgr)
    if luma <= max_luma or luma <= 1e-4:
        return (int(bgr[0]), int(bgr[1]), int(bgr[2]))
    scale = float(max_luma) / luma
    return (
        int(np.clip(round(bgr[0] * scale), 0, 255)),
        int(np.clip(round(bgr[1] * scale), 0, 255)),
        int(np.clip(round(bgr[2] * scale), 0, 255)),
    )


def _derive_singularity_contrast_palette(base_pal: dict) -> dict:
    """
    Act III (Bridge / Singularity) creates genuine dramatic contrast from the main song palette
    while keeping the background obsidian-dark and saturated (zero pale/beige washout):
      - If the main palette is cool/electric (high Blue/Cyan), Act III shifts to Deep Velvet Violet
        + Molten Amber over deep obsidian void.
      - If the main palette is warm/amber (high Red), Act III shifts to Electric Cyan + Abyssal Indigo.
    """
    pri = base_pal.get("primary", (255, 240, 0))
    is_cool = (pri[0] >= pri[2])  # BGR: Blue >= Red
    if is_cool:
        return {
            "base_bg": (6, 4, 10),
            "primary": (135, 62, 160),    # Deep velvet plum-violet (high contrast under white lyrics)
            "secondary": (32, 14, 48),    # Abyssal plum shadow
            "accent": (35, 138, 232),     # Rich molten amber-gold highlight (BGR)
        }
    else:
        return {
            "base_bg": (14, 5, 4),
            "primary": (215, 175, 25),    # Electric cyan contrast
            "secondary": (100, 30, 60),   # Deep astral indigo
            "accent": (185, 58, 228),     # Electric orchid highlight
        }


def compute_4act_palette(
    base_sec_pal: dict,
    act_name: str,
    act_blend: float = 1.0,
    energy: float = 0.5,
    has_vocals: bool = False,
) -> dict:
    """
    Modulates the locked section palette according to the song's 4-Act Dramatic Arc:
      - act_1_genesis:     Contained atmospheric mystery (deeper darks, restrained saturation)
      - act_2_eruption:    Full electric vibrancy (song's signature core identity)
      - act_3_singularity: Extreme dramatic contrast shift in bridge/breakdown (legibility-locked)
      - act_4_apotheosis:  Climax spectral brilliance (+ warm incandescent energy lift)
    """
    pal = dict(base_sec_pal)
    b = float(np.clip(act_blend, 0.0, 1.0))

    if act_name == "act_1_genesis":
        # Keep velvet deep background contrast while PRESERVING vivid electric neon saturation! (Fixes "neon en low"!)
        pal["primary"] = _lerp_bgr(pal["primary"], _scale_sat_bgr(pal["primary"], 1.02, 1.00), b)
        pal["secondary"] = _lerp_bgr(pal["secondary"], _scale_sat_bgr(pal["secondary"], 0.96, 0.92), b)
        pal["accent"] = _lerp_bgr(pal["accent"], _scale_sat_bgr(pal["accent"], 1.04, 1.00), b)
        pal["accent_mix"] = max(0.48, float(pal.get("accent_mix", 0.55)))
        pal["atmosphere"] = float(pal.get("atmosphere", 0.14))
    elif act_name == "act_3_singularity":
        alt = _derive_singularity_contrast_palette(pal)
        pal["base_bg"] = _cap_luma_bgr(_lerp_bgr(pal["base_bg"], alt["base_bg"], b * 0.90), 18.0)
        pri_cap = 115.0 if has_vocals else 140.0
        sec_cap = 65.0 if has_vocals else 80.0
        acc_cap = 155.0 if has_vocals else 180.0
        pal["primary"] = _cap_luma_bgr(_lerp_bgr(pal["primary"], alt["primary"], b * 0.85), pri_cap)
        pal["secondary"] = _cap_luma_bgr(_lerp_bgr(pal["secondary"], alt["secondary"], b * 0.85), sec_cap)
        pal["accent"] = _cap_luma_bgr(_lerp_bgr(pal["accent"], alt["accent"], b * 0.88), acc_cap)
        pal["accent_mix"] = min(0.68, max(0.48, float(pal.get("accent_mix", 0.58))))
        pal["atmosphere"] = min(0.15, float(pal.get("atmosphere", 0.12)))
    elif act_name == "act_4_apotheosis":
        pal["primary"] = _lerp_bgr(pal["primary"], _scale_sat_bgr(pal["primary"], 1.14, 1.08), b)
        pal["accent"] = _lerp_bgr(pal["accent"], _scale_sat_bgr(pal["accent"], 1.16, 1.08), b)
        pal["accent_mix"] = min(1.0, float(pal.get("accent_mix", 0.75)) + 0.18 * b)
        pal["atmosphere"] = min(0.24, float(pal.get("atmosphere", 0.14)) + 0.04 * b)
    # act_2_eruption keeps the vivid core song palette untouched!
    return pal


# ==============================================================================
# 2. METAMORPHIC MATCH-CUT PHYSICS SEEDING (SCENE N SILHOUETTE -> SCENE N+1 SEED)
# ==============================================================================
def seed_engine_from_prev_frame(mv, next_engine: str, prev_frame_bgr: np.ndarray) -> bool:
    """
    Injects the luminous silhouette of the last rendered frame of Scene N directly into
    the physical state variables of Scene N+1 so the next simulation literally blooms out
    of the exact geometry of the previous scene!
    """
    if prev_frame_bgr is None or mv is None:
        return False
    eng = str(next_engine).upper()
    gray = cv2.cvtColor(prev_frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    p95 = float(np.percentile(gray, 96)) + 1e-4
    sil = np.clip((gray - 0.12) / max(0.25, p95 - 0.12), 0.0, 1.0)
    if float(np.mean(sil)) < 0.015:
        return False

    try:
        if eng == "GS":
            # Seed Gray-Scott chemical V along the previous frame's luminous shape + fast 45-step bloom!
            s_gs = cv2.resize(sil, (mv.sw, mv.sh), interpolation=cv2.INTER_AREA)
            s_gs = cv2.GaussianBlur(s_gs, (5, 5), 1.2)
            # Blend 55% previous silhouette with 45% existing living Turing coral so frame 1 is rich & continuous!
            mv.V = np.clip(mv.V * 0.45 + np.power(s_gs, 1.2) * 0.58, 0.0, 1.0).astype(np.float32)
            mv.U = np.clip(1.0 - mv.V * 0.62, 0.15, 1.0).astype(np.float32)
            from core.nucleo_visual import simulacion_gray_scott
            for _ in range(42):
                simulacion_gray_scott(mv.U, mv.V, mv.U_next, mv.V_next, 0.18, 0.09, 0.038, 0.060, 1.0)
                mv.U, mv.U_next = mv.U_next, mv.U
                mv.V, mv.V_next = mv.V_next, mv.V
            mv._warmed_engines.add("GS")
            return True

        elif eng == "LENIA":
            s_ln = cv2.resize(sil, (mv.lenia_w, mv.lenia_h), interpolation=cv2.INTER_AREA)
            s_ln = cv2.GaussianBlur(s_ln, (5, 5), 1.4)
            mv.lenia_grid = np.clip(mv.lenia_grid * 0.40 + s_ln * 0.68, 0.0, 1.0).astype(np.float32)
            mv._warmed_engines.add("LENIA")
            return True

        elif eng == "KS":
            s_ks = cv2.resize(sil, (mv.ks_w, mv.ks_h), interpolation=cv2.INTER_AREA)
            s_ks = (cv2.GaussianBlur(s_ks, (5, 5), 1.2) - float(np.mean(s_ks))) * 1.4
            mv.ks_u_hat = mv.ks_u_hat * 0.55 + (np.fft.fft2(s_ks) * mv.ks_spec.mask_dealias) * 0.45
            mv._warmed_engines.add("KS")
            return True

        elif eng == "WAVE":
            s_wv = cv2.resize(sil, (mv.sw, mv.sh), interpolation=cv2.INTER_AREA)
            mv.wave_u = (mv.wave_u * 0.35 + (s_wv - 0.35) * 2.2).astype(np.float32)
            mv.wave_prev = mv.wave_u.copy()
            return True

        elif eng == "CHLADNI_CYMATICS":
            world = mv._astro_worlds.get("CHLADNI_CYMATICS")
            if world is not None and hasattr(world, "px") and hasattr(world, "py"):
                # Teleport 45% of stardust grains to the brightest silhouette pixels of Scene N!
                s_ch = cv2.resize(sil, (160, 90), interpolation=cv2.INTER_AREA)
                ys, xs = np.where(s_ch > 0.35)
                if len(xs) > 30:
                    n_move = int(len(world.px) * 0.45)
                    sel = np.random.choice(len(xs), size=n_move, replace=True)
                    nx_p = (xs[sel] / 160.0 - 0.5) * 1.85 + np.random.normal(0.0, 0.025, n_move)
                    ny_p = (ys[sel] / 90.0 - 0.5) * 1.85 + np.random.normal(0.0, 0.025, n_move)
                    world.px[:n_move] = np.clip(nx_p, -0.96, 0.96).astype(np.float32)
                    world.py[:n_move] = np.clip(ny_p, -0.96, 0.96).astype(np.float32)
                    return True
    except Exception:
        return False
    return False


def blend_metamorphic_match_cut(
    frame_a: np.ndarray,
    frame_b: np.ndarray,
    progress: float,
    accent_bgr: tuple = (255, 240, 0),
) -> np.ndarray:
    """
    Metamorphic Match-Cut Transition:
    Expands Frame A slightly in a liquid dolly while Frame B emerges FIRST along the bright
    luminous silhouettes of Frame A, creating the illusion that Scene A physically transforms into Scene B!
    """
    p = float(np.clip(progress, 0.0, 1.0))
    s = p * p * (3.0 - 2.0 * p)
    h, w = frame_a.shape[:2]

    # Subtle perpetual dolly zoom continuity across the morph
    z_a = 1.0 + 0.06 * s
    z_b = 1.04 - 0.04 * s
    Ma = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), 0.0, z_a)
    Mb = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), 0.0, z_b)
    wa = cv2.warpAffine(frame_a, Ma, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
    wb = cv2.warpAffine(frame_b, Mb, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)

    # Luminance-guided morph mask: bright structures morph first, dark cosmos follows smoothly!
    luma_a = cv2.cvtColor(wa.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    luma_b = cv2.cvtColor(wb.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    guide = cv2.GaussianBlur(0.55 * luma_a + 0.45 * luma_b, (0, 0), 8.0)
    mask = np.clip((s * 1.42) + (guide - 0.35) * 0.55 - 0.20, 0.0, 1.0)[..., None]

    # Delicate luminous contour flash right at the morphing boundary
    seam = np.exp(-(((mask[:, :, 0] - 0.5) / 0.14) ** 2))[..., None] * math.sin(p * math.pi)
    ac = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)

    out = wa * (1.0 - mask) + wb * mask + seam * ac * 0.24
    return np.clip(out, 0, 255).astype(np.uint8)


# ==============================================================================
# 3. 70s ANALOG CEL / GOUACHE & INK SHADER (MOEBIUS / RENE LALOUX / FOOTHEAD)
# ==============================================================================
def apply_analog_cel_70s(
    frame_bgr: np.ndarray,
    strength: float = 0.85,
    ink_weight: float = 0.65,
    t: float = 0.0,
) -> np.ndarray:
    """
    1970s Hand-Inked Psychedelic Cel Animation Shader (Moebius / Rene Laloux / Dr. D Foothead):
      1. Fast edge-preserving bilateral-like smoothing at half-res (flat gouache color planes!)
      2. Smooth continuous cel-shading quantization (6 rich gouache value bands, zero harsh banding)
      3. Fine organic black-indigo hand-drawn ink contours along strong curvature edges
      4. Subtle warm 16mm watercolor-paper analog texture
    """
    st = float(np.clip(strength, 0.0, 1.0))
    if st <= 0.02:
        return frame_bgr

    h, w = frame_bgr.shape[:2]
    # Fast edge-preserving gouache smoothing at 1/2 resolution (~8ms!)
    half = cv2.resize(frame_bgr, (max(8, w // 2), max(8, h // 2)), interpolation=cv2.INTER_AREA)
    sm_h = cv2.bilateralFilter(half, d=7, sigmaColor=55, sigmaSpace=14)
    sm = cv2.resize(sm_h, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0

    # Soft continuous gouache cel-quantization in HSV Value channel (preserves vivid palette hues!)
    hsv = cv2.cvtColor(np.clip(sm * 255.0, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    v = hsv[:, :, 2] / 255.0
    levels = 7.0
    v_q = (np.floor(v * levels) + 0.5 * (1.0 + np.tanh(((v * levels) % 1.0 - 0.5) * 6.0))) / levels
    hsv[:, :, 2] = np.clip((v * 0.30 + v_q * 0.70) * 255.0, 0, 255)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.12, 0, 255)
    cel_bgr = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)

    # Fine hand-drawn dark ink contour lines on strong structural boundaries (Sobel on smoothed luma)
    gray = cv2.cvtColor(sm_h, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    edge = np.sqrt(gx * gx + gy * gy)
    edge_n = np.clip((edge - 0.14) * 3.8, 0.0, 1.0)
    edge_full = cv2.resize(edge_n, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]

    # Deep warm-indigo ink color (never dead digital #000000)
    ink_col = np.array([18.0, 10.0, 14.0], dtype=np.float32).reshape(1, 1, 3)
    ink_a = edge_full * float(np.clip(ink_weight, 0.0, 0.90))
    cel_inked = cel_bgr * (1.0 - ink_a) + ink_col * ink_a

    # Soft warm 16mm film halation on high-brightness edges/highlights (orange-red emulsion scatter)
    luma_hi = cv2.cvtColor(np.clip(cel_inked, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    hi_mask = np.clip((luma_hi - 0.58) / 0.42, 0.0, 1.0)
    hi_edge = hi_mask * (0.65 + 0.35 * np.clip(edge_full[:, :, 0] * 1.4, 0.0, 1.0))
    hi_small = cv2.resize(hi_edge, (max(8, w // 4), max(8, h // 4)), interpolation=cv2.INTER_AREA)
    hi_blur = cv2.GaussianBlur(hi_small, (0, 0), sigmaX=max(1.4, min(w, h) * 0.008))
    halation_glow = cv2.resize(hi_blur, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
    halation_bgr = np.array([0.18, 0.42, 1.00], dtype=np.float32).reshape(1, 1, 3)
    cel_inked = cel_inked + halation_glow * halation_bgr * (28.0 * st)

    # Blend original with 70s cel + subtle 16mm projector gate weave (+-1.2 px, BORDER_REFLECT_101)
    out = np.clip(frame_bgr.astype(np.float32) * (1.0 - st) + cel_inked * st, 0, 255).astype(np.uint8)
    dx = (0.75 * math.sin(float(t) * 7.3 + 0.4) + 0.45 * math.sin(float(t) * 17.9 + 1.7)) * st
    dy = (0.75 * math.cos(float(t) * 6.1 + 1.1) + 0.45 * math.sin(float(t) * 14.7 + 2.5)) * st
    if abs(dx) > 1e-4 or abs(dy) > 1e-4:
        m_weave = np.float32([[1.0, 0.0, dx], [0.0, 1.0, dy]])
        out = cv2.warpAffine(out, m_weave, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return out


# ==============================================================================
# 4. SHARED OPTICAL RACK-FOCUS BETWEEN 3D BACKGROUND & EDITORIAL LYRICS
# ==============================================================================
def apply_shared_rack_focus(frame_bgr: np.ndarray, focus_pull: float) -> np.ndarray:
    """
    True Cinema Rack-Focus (La Sesion / La Formula optical craft):
    When `focus_pull` in [0..1] rises during an intimate vocal lyric phrase, softly pulls optical
    bokeh defocus onto the 3D background (sigma up to 3.8px) + subtle 14% exposure dim so the
    foreground typography snaps into razor-sharp focus inside the same camera lens!
    """
    fp = float(np.clip(focus_pull, 0.0, 1.0))
    if fp <= 0.03:
        return frame_bgr
    h, w = frame_bgr.shape[:2]
    # Fast half-res optical bokeh blur -> ~4ms!
    half = cv2.resize(frame_bgr, (max(8, w // 2), max(8, h // 2)), interpolation=cv2.INTER_AREA)
    sig = 0.8 + fp * 2.4
    blur_h = cv2.GaussianBlur(half, (0, 0), sig)
    blur_full = cv2.resize(blur_h, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)

    dim = 1.0 - 0.14 * fp
    out = (frame_bgr.astype(np.float32) * (1.0 - fp * 0.82) + blur_full * (fp * 0.82)) * dim
    return np.clip(out, 0, 255).astype(np.uint8)


# ==============================================================================
# 5. PRE-DROP PHYSICAL TIME DILATION (SLOW-MOTION CONTRACTION -> 150% DROP SNAP!)
# ==============================================================================
def compute_time_dilation(t_sec: float, timeline: list, suspension: float = 0.0) -> dict:
    """
    Detects imminent structural chorus drops (`transition == 'light_portal'`):
      - In the final 1.8s before a drop (or high vocal suspension): contracts physical time step
        `time_scale` down to ~0.28x (slow-motion anticipation) + tightens subtle cinema vignette!
      - In the first 1.2s AFTER the drop: releases physical time to ~1.55x explosive surge!
    """
    drop_times = [float(sc["start"]) for sc in (timeline or []) if str(sc.get("transition", "")) == "light_portal"]
    time_scale = 1.0
    anticipation_lvl = 0.0
    release_surge = 0.0

    for dt_drop in drop_times:
        delta = dt_drop - t_sec
        if 0.0 < delta <= 1.85:
            # Smoothly decelerate into 0.28x physical slow-motion right before the drop!
            u = 1.0 - (delta / 1.85)  # 0 -> 1 approaching drop
            anticipation_lvl = max(anticipation_lvl, u * u)
            time_scale = min(time_scale, 1.0 - 0.72 * (u ** 1.4))
        elif -1.25 <= delta <= 0.0:
            # Explosive 1.55x time surge right on the drop impact!
            u_rel = 1.0 - (abs(delta) / 1.25)
            release_surge = max(release_surge, u_rel)
            time_scale = max(time_scale, 1.0 + 0.55 * (u_rel ** 1.3))

    if anticipation_lvl < 0.2 and suspension > 0.55:
        s_amt = float(np.clip((suspension - 0.55) / 0.45, 0.0, 1.0))
        anticipation_lvl = max(anticipation_lvl, s_amt * 0.65)
        time_scale = min(time_scale, 1.0 - 0.48 * s_amt)

    return {
        "time_scale": round(float(np.clip(time_scale, 0.25, 1.60)), 3),
        "anticipation": round(float(anticipation_lvl), 3),
        "release_surge": round(float(release_surge), 3),
    }
