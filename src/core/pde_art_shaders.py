# (C) Rebeldia Cosmica | Cosmic-Generator V3 Sinestesica
# Dedicated High-Art Optical Shaders for PDE & Fluid Simulations:
#   - GS (Gray-Scott):        Topographic Bioluminescent Coral + Antialiased Isolines
#   - KS (Kuramoto-Sivash.):  Dark Plasma Filaments (obsidian void + antialiased neon caustic veins)
#   - LENIA:                  Translucent Fluorescence Microscopy (Fresnel cell membranes + organelle cores)
#   - WAVE:                   Interference Caustic Ripples (Hessian focal filaments + prism dispersion)
#   - OPTICS_LAB Harmonizer:  Detail-preserving optical palette harmonization

import math
import cv2
import numpy as np


def _pal_vecs(sec_pal: dict):
    c_bg = np.array(sec_pal.get("base_bg", (12, 4, 8)), dtype=np.float32).reshape(1, 1, 3) / 255.0
    c_sec = np.array(sec_pal.get("secondary", (191, 44, 123)), dtype=np.float32).reshape(1, 1, 3) / 255.0
    c_pri = np.array(sec_pal.get("primary", (255, 240, 0)), dtype=np.float32).reshape(1, 1, 3) / 255.0
    c_acc = np.array(sec_pal.get("accent", (158, 30, 255)), dtype=np.float32).reshape(1, 1, 3) / 255.0
    c_hot = np.array([0.98, 0.97, 1.00], dtype=np.float32).reshape(1, 1, 3)
    acc_mix = float(np.clip(sec_pal.get("accent_mix", 0.65), 0.15, 1.0))
    return c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix


def _resize_cover(img: np.ndarray, out_w: int, out_h: int, interp: int = cv2.INTER_CUBIC) -> np.ndarray:
    """Aspect-preserving cover resize (zero stretching in 9:16 portrait or 16:9 landscape)."""
    sh, sw = img.shape[:2]
    tw, th = int(out_w), int(out_h)
    if sh == th and sw == tw:
        return img
    ar_src = sw / max(float(sh), 1.0)
    ar_dst = tw / max(float(th), 1.0)
    if abs(ar_src - ar_dst) <= 0.03:
        return cv2.resize(img, (tw, th), interpolation=interp)
    scale = max(tw / max(float(sw), 1.0), th / max(float(sh), 1.0))
    nw = max(tw, int(round(sw * scale)))
    nh = max(th, int(round(sh * scale)))
    resized = cv2.resize(img, (nw, nh), interpolation=interp)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return resized[y0:y0 + th, x0:x0 + tw]


def _dual_bloom(img: np.ndarray, out_w: int, out_h: int, threshold: float = 0.34, tight_sig: float = 2.6, wide_sig: float = 6.5) -> np.ndarray:
    """Two-scale depth-layered bioluminescent glow (tight core corona + wide atmospheric veil)."""
    bright = np.maximum(img - float(threshold), 0.0)
    w4, h4 = max(8, out_w // 4), max(8, out_h // 4)
    w8, h8 = max(4, out_w // 8), max(4, out_h // 8)
    s4 = cv2.resize(bright, (w4, h4), interpolation=cv2.INTER_AREA)
    b_tight = cv2.GaussianBlur(s4, (0, 0), float(tight_sig))
    b_wide = cv2.GaussianBlur(cv2.resize(b_tight, (w8, h8), interpolation=cv2.INTER_AREA), (0, 0), float(wide_sig))
    return (
        cv2.resize(b_tight, (out_w, out_h), interpolation=cv2.INTER_LINEAR) * 0.58
        + cv2.resize(b_wide, (out_w, out_h), interpolation=cv2.INTER_LINEAR) * 0.48
    )


def _filmic_soft_clip(img: np.ndarray, knee: float = 0.84, roll: float = 0.58) -> np.ndarray:
    """Smooth highlight roll-off preventing harsh channel clipping while keeping luminous peak warmth."""
    return img / (1.0 + np.maximum(img - float(knee), 0.0) * float(roll))


def shade_gs_topographic_isolines(
    field_01: np.ndarray,
    out_w: int,
    out_h: int,
    sec_pal: dict,
    t: float = 0.0,
    drums_hit: float = 0.0,
    bass: float = 0.5,
    vocals: float = 0.0,
    other: float = 0.0,
) -> np.ndarray:
    """
    Gray-Scott Liquid Bioluminescent Coral + Antialiased Topographic Isolines:
    Renders reaction-diffusion labyrinths as translucent liquid glass veins with
    gradient-normalized antialiased contour threads, Schlick Fresnel grazing rim,
    and depth-layered bioluminescent glow (zero bullseye rings, zero plastic Phong).
    """
    c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix = _pal_vecs(sec_pal)
    min_dim = float(min(out_w, out_h))
    f_raw = np.nan_to_num(field_01.astype(np.float32), nan=0.0, posinf=1.0, neginf=0.0)
    # Smooth upscale + upscale-aware anti-aliasing sigma (eliminates bicubic grid moire on derivatives!)
    upscale = max(float(out_w) / max(float(f_raw.shape[1]), 1.0), float(out_h) / max(float(f_raw.shape[0]), 1.0))
    f = _resize_cover(f_raw, out_w, out_h, interp=cv2.INTER_CUBIC)
    f = cv2.GaussianBlur(np.clip(f, 0.0, 1.0), (0, 0), max(2.0, min_dim * 0.0036, upscale * 0.55))

    # Deep velvet abyssal valleys + luminous coral elevation body (preserves dramatic dark negative space)
    b0 = np.clip((f - 0.18) / 0.82, 0.0, 1.0)
    body = b0 * np.sqrt(b0)

    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=5, borderType=cv2.BORDER_REFLECT_101)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=5, borderType=cv2.BORDER_REFLECT_101)
    grad = np.sqrt(gx * gx + gy * gy)
    p99 = float(np.percentile(grad, 99.0)) + 1e-5
    g_n = np.clip(grad / p99, 0.0, 1.0)
    rim = g_n * np.sqrt(g_n)

    # True Schlick Fresnel grazing rim + soft directional liquid sheen (no plastic Phong!)
    nz = np.ones_like(grad) * (p99 * 0.42 + 1e-4)
    inv_n = 1.0 / (np.sqrt(gx * gx + gy * gy + nz * nz) + 1e-5)
    om_nz = np.clip(1.0 - nz * inv_n, 0.0, 1.0)
    fresnel = (om_nz * om_nz) * np.clip(body * 1.3 + 0.10, 0.0, 1.0)
    lx, ly = math.cos(t * 0.44) * 0.65, math.sin(t * 0.44) * 0.65
    sh0 = np.clip(((-gx * lx - gy * ly) * inv_n) * 0.5 + 0.5, 0.0, 1.0)
    sh2 = sh0 * sh0
    sheen = (sh2 * sh2) * body

    # Gradient-normalized antialiased topographic contour threads (uniform optical width, zero bullseye ringing)
    grad_px = grad / 16.0 + 0.0035
    d_iso1 = np.abs(f - 0.40) / grad_px
    d_iso2 = np.abs(f - 0.68) / grad_px
    iso_w = 1.25 + float(bass) * 0.25
    g_gate = np.clip(grad / (p99 * 0.20 + 1e-5), 0.0, 1.0)
    isoline_1 = np.exp(-((d_iso1 / iso_w) ** 2)) * g_gate
    isoline_2 = np.exp(-((d_iso2 / (iso_w * 0.85)) ** 2)) * g_gate
    isolines = np.clip(isoline_1 * 0.65 + isoline_2 * 0.85, 0.0, 1.0)

    # Isotropic spatial hue flow across the coral strictly inside locked palette
    sh4, sw4 = max(4, out_h // 4), max(4, out_w // 4)
    yy, xx = np.mgrid[0:sh4, 0:sw4].astype(np.float32)
    min_s4 = max(float(min(sw4, sh4)), 1.0)
    xn = (xx - sw4 * 0.5) / min_s4
    yn = (yy - sh4 * 0.5) / min_s4
    flow_sm = 0.5 + 0.5 * np.sin(xn * 4.2 + yn * 3.4 - t * 0.62 + float(other) * 1.1)
    flow = cv2.resize(flow_sm, (out_w, out_h), interpolation=cv2.INTER_LINEAR)[..., None]
    coral_tint = c_pri * (1.0 - flow * acc_mix) + c_acc * (flow * acc_mix)

    # Velvet dark valleys + sculpted bioluminescent ridges (calibrated against over-bright pastel washout)
    ao = 0.55 + 0.45 * body
    shimmer_gain = 0.82 + float(drums_hit) * 0.36 + float(vocals) * 0.14

    img = (
        c_bg * (0.64 * ao)[..., None]
        + c_sec * (body[..., None] * 0.32)
        + coral_tint * ((body * body)[..., None] * (0.46 + float(bass) * 0.24))
        + (c_pri * 0.45 + c_acc * 0.55 + c_hot * 0.12) * ((rim * 0.58 + fresnel * 0.42)[..., None] * shimmer_gain)
        + (c_pri * 0.45 + c_hot * 0.55) * (isolines[..., None] * (0.38 + float(drums_hit) * 0.30))
        + c_hot * (sheen[..., None] * (0.28 + float(drums_hit) * 0.20 + float(vocals) * 0.14))
    )
    aura = _dual_bloom(img, out_w, out_h, threshold=0.38, tight_sig=2.8, wide_sig=6.8)
    img = img + aura * (0.38 + float(drums_hit) * 0.14)
    img = _filmic_soft_clip(img, knee=0.78, roll=0.72)
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


def shade_ks_plasma_filaments(
    field_01: np.ndarray,
    out_w: int,
    out_h: int,
    sec_pal: dict,
    t: float = 0.0,
    drums_hit: float = 0.0,
    tension: float = 0.5,
    vocals: float = 0.0,
    bass: float = 0.0,
) -> np.ndarray:
    """
    Kuramoto-Sivashinsky Spectral Chaos rendered as museum-grade dark plasma filaments:
    ~70% deep obsidian negative space + razor-sharp antialiased neon caustic veins & hot thermal cores.
    """
    c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix = _pal_vecs(sec_pal)
    min_dim = float(min(out_w, out_h))
    f_raw = np.nan_to_num(field_01.astype(np.float32), nan=0.0, posinf=1.0, neginf=0.0)
    upscale = max(float(out_w) / max(float(f_raw.shape[1]), 1.0), float(out_h) / max(float(f_raw.shape[0]), 1.0))
    f = _resize_cover(f_raw, out_w, out_h, interp=cv2.INTER_CUBIC)
    f = cv2.GaussianBlur(np.clip(f, 0.0, 1.0), (0, 0), max(1.6, min_dim * 0.0028, upscale * 0.50))

    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    grad = np.sqrt(gx * gx + gy * gy)
    p98 = float(np.percentile(grad, 98.5)) + 1e-5
    g_n = np.clip(grad / p98, 0.0, 1.0)
    sharp_front = g_n * g_n * np.sqrt(g_n)

    # Gradient-normalized antialiased zero-crossing plasma filament (uniform razor width across slopes)
    grad_px = grad / 8.0 + 0.004
    dist_zero = np.abs(f - 0.50) / grad_px
    aa_vein = np.exp(-((dist_zero / (1.45 + float(tension) * 0.45)) ** 2))
    soft_vein = np.exp(-(((f - 0.50) / (0.044 + float(tension) * 0.014)) ** 2))
    zero_veins = np.clip(aa_vein * 0.65 + soft_vein * 0.55, 0.0, 1.0)

    # Secondary hot crest ember filament
    crest_veins = np.power(np.clip((f - 0.72) / 0.28, 0.0, 1.0), 2.8)
    # Subtle micro-shimmer along high-gradient filament ridges
    shimmer = 0.88 + 0.12 * np.sin(f * 28.0 + t * 2.6)

    # Deep abyssal negative space (~72% obsidian dark + scorching glowing filaments)
    ink = np.power(f, 2.8) * (0.10 + float(bass) * 0.04)
    img = (
        c_bg * 0.70
        + c_sec * ink[..., None]
        + c_pri * ((zero_veins * shimmer)[..., None] * (0.78 + float(drums_hit) * 0.36))
        + c_acc * (sharp_front[..., None] * (0.92 * acc_mix + float(drums_hit) * 0.46))
        + (c_pri * 0.42 + c_acc * 0.42 + c_hot * 0.48) * (crest_veins[..., None] * (0.64 + float(vocals) * 0.22))
        + c_hot * (np.power(zero_veins * sharp_front, 0.72)[..., None] * (0.64 + float(drums_hit) * 0.36))
    )
    aura = _dual_bloom(img, out_w, out_h, threshold=0.33, tight_sig=2.4, wide_sig=6.0)
    img = img + aura * (0.48 + float(drums_hit) * 0.22)
    img = _filmic_soft_clip(img, knee=0.84, roll=0.58)
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


def shade_lenia_bio_fluorescence(
    field_01: np.ndarray,
    out_w: int,
    out_h: int,
    sec_pal: dict,
    t: float = 0.0,
    vocals: float = 0.5,
    bass: float = 0.5,
    drums_hit: float = 0.0,
) -> np.ndarray:
    """
    Lenia Artificial Life rendered as dark-field confocal bioluminescent fluorescence microscopy:
    translucent depth-layered cytoplasm + Fresnel glowing cell membranes + luminous organelle cores.
    """
    c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix = _pal_vecs(sec_pal)
    min_dim = float(min(out_w, out_h))
    f_raw = np.nan_to_num(field_01.astype(np.float32), nan=0.0, posinf=1.0, neginf=0.0)
    upscale = max(float(out_w) / max(float(f_raw.shape[1]), 1.0), float(out_h) / max(float(f_raw.shape[0]), 1.0))
    f = _resize_cover(f_raw, out_w, out_h, interp=cv2.INTER_CUBIC)
    f = cv2.GaussianBlur(np.clip(f, 0.0, 1.0), (0, 0), max(1.6, min_dim * 0.0028, upscale * 0.50))

    # Multi-depth translucent cytoplasm (preserves ~55-65% deep dark-field microscopy abyss!)
    co = np.clip((f - 0.16) / 0.84, 0.0, 1.0)
    ci = np.clip((f - 0.36) / 0.64, 0.0, 1.0)
    cyto_outer = (co * np.sqrt(co)) * 0.18
    cyto_inner = (ci * ci) * 0.24

    # Crisp Fresnel-style glowing cell membrane boundary
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    grad = np.sqrt(gx * gx + gy * gy)
    p99 = float(np.percentile(grad, 99.0)) + 1e-5
    g_n = np.clip(grad / p99, 0.0, 1.0)
    membrane = g_n * np.sqrt(g_n)

    # Antialiased delicate membrane rim contour around transition f ~ 0.34
    grad_px = grad / 8.0 + 0.0035
    rim_contour = np.exp(-((np.abs(f - 0.34) / grad_px / 1.35) ** 2)) * np.clip(grad / (p99 * 0.18 + 1e-5), 0.0, 1.0)

    # Inner bright organelle nuclei (> 0.64) + delicate internal Laplacian fibril detail
    n0 = np.clip((f - 0.64) / 0.36, 0.0, 1.0)
    nuclei = n0 * n0
    lap = cv2.Laplacian(f, cv2.CV_32F, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    fibril = np.clip(-lap / (float(np.percentile(np.abs(lap), 98.5)) + 1e-5), 0.0, 1.0) * cyto_inner

    # Gentle biological chromatic breathe locked to palette
    phase_bio = 0.5 + 0.5 * math.sin(t * 0.75)
    cyto_col = c_sec * (0.64 - 0.12 * phase_bio) + c_pri * (0.36 + 0.12 * phase_bio)

    img = (
        c_bg * 0.74
        + cyto_col * (cyto_outer + cyto_inner)[..., None]
        + c_pri * ((membrane * 0.76 + rim_contour * 0.45)[..., None] * (0.82 + float(vocals) * 0.34))
        + (c_acc * acc_mix + c_hot * 0.26) * ((nuclei + fibril * 0.55)[..., None] * (0.78 + float(bass) * 0.34 + float(drums_hit) * 0.18))
        + c_hot * ((membrane * nuclei + rim_contour * 0.32)[..., None] * (0.42 + float(vocals) * 0.20))
    )
    aura = _dual_bloom(img, out_w, out_h, threshold=0.34, tight_sig=2.8, wide_sig=6.8)
    img = img + aura * (0.42 + float(vocals) * 0.14)
    img = _filmic_soft_clip(img, knee=0.80, roll=0.68)
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


def shade_wave_caustic_ripples(
    field_01: np.ndarray,
    out_w: int,
    out_h: int,
    sec_pal: dict,
    drums_hit: float = 0.0,
    t: float = 0.0,
    bass: float = 0.5,
    other: float = 0.0,
) -> np.ndarray:
    """
    Bioluminescent Water-Caustic Filaments over Deep Obsidian Ocean:
    Combines optical Hessian convergence (light focusing), ray-divergence trough darkening,
    antialiased wave zero-crossing threads, and gradient-aligned prismatic micro-dispersion.
    """
    c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix = _pal_vecs(sec_pal)
    min_dim = float(min(out_w, out_h))
    f_raw = np.nan_to_num(field_01.astype(np.float32), nan=0.0, posinf=1.0, neginf=0.0)
    upscale = max(float(out_w) / max(float(f_raw.shape[1]), 1.0), float(out_h) / max(float(f_raw.shape[0]), 1.0))
    f = _resize_cover(f_raw, out_w, out_h, interp=cv2.INTER_CUBIC)
    f = cv2.GaussianBlur(np.clip(f, 0.0, 1.0), (0, 0), max(1.6, min_dim * 0.0028, upscale * 0.52))

    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    slope = np.sqrt(gx * gx + gy * gy)
    p99_s = float(np.percentile(slope, 99.0)) + 1e-5

    # Analytical Hessian convergence (focusing caustics) & divergence (dark underwater troughs)
    dxx = cv2.Sobel(gx, cv2.CV_32F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    dyy = cv2.Sobel(gy, cv2.CV_32F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    lap = dxx + dyy
    conv = np.maximum(-lap, 0.0)
    div = np.maximum(lap, 0.0)
    p99_c = float(np.percentile(conv, 99.0)) + 1e-5
    p99_d = float(np.percentile(div, 99.0)) + 1e-5

    cf_n = np.clip(conv / p99_c, 0.0, 1.15)
    cs_n = np.clip(slope / p99_s, 0.0, 1.0)
    caustic_focus = cf_n * np.sqrt(cf_n)
    caustic_slope = cs_n * cs_n
    caustic = np.clip(caustic_focus * 0.65 + caustic_slope * 0.55, 0.0, 1.2)

    # Gradient-normalized antialiased zero-crossing interference filament
    grad_px = slope / 8.0 + 0.004
    ridge_aa = np.exp(-((np.abs(f - 0.50) / grad_px / 1.55) ** 2))
    ridge_soft = np.exp(-(((f - 0.50) / 0.056) ** 2))
    ridge = np.clip(ridge_aa * 0.60 + ridge_soft * 0.50, 0.0, 1.0)
    spark = np.power(ridge * caustic, 0.68)

    # Trough darkening from diverging light rays enhances 3D liquid depth
    trough_ao = 1.0 - 0.25 * np.clip(div / p99_d, 0.0, 1.0)

    # Subtle gradient-aligned prismatic dispersion on caustic highlights (zero edge wraparound)
    g_mag = slope + 1e-5
    disp_px = (1.3 + float(drums_hit) * 1.8 + float(other) * 1.2) * (min_dim / 540.0)
    yy, xx = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    dx_d = (gx / g_mag) * disp_px
    dy_d = (gy / g_mag) * disp_px
    c_b = cv2.remap(caustic.astype(np.float32), (xx + dx_d).astype(np.float32), (yy + dy_d).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    c_r = cv2.remap(caustic.astype(np.float32), (xx - dx_d).astype(np.float32), (yy - dy_d).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    caustic_prism = np.stack([c_b, caustic, c_r], axis=-1)

    split = np.clip((f - 0.30) * 2.0, 0.0, 1.0)[..., None]
    neon_col = c_pri * (1.0 - split * acc_mix) + c_acc * (split * acc_mix)
    drive = 1.04 + float(drums_hit) * 0.44 + float(bass) * 0.14

    img = (
        c_bg * (0.78 * trough_ao)[..., None]
        + c_sec * (np.power(f, 2.3) * trough_ao)[..., None] * 0.20
        + neon_col * (caustic_prism * 0.80 + ridge[..., None] * 0.50) * drive
        + c_hot * (spark[..., None] * (0.64 + float(drums_hit) * 0.32))
    )
    aura = _dual_bloom(img, out_w, out_h, threshold=0.30, tight_sig=2.4, wide_sig=6.2)
    img = img + aura * (0.50 + float(drums_hit) * 0.18)
    img = _filmic_soft_clip(img, knee=0.86, roll=0.58)
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


def harmonize_optics_frame(frame_bgr: np.ndarray, pal_engine, sec_pal: dict, strength: float = 0.68) -> np.ndarray:
    """
    Preserves crisp optical caustics, Fresnel rims, and vortex cores of OPTICS_LAB worlds
    while locking hue cleanly into the active song palette (detail-preserving harmonization).
    """
    src_f = frame_bgr.astype(np.float32)
    # Extract fine high-frequency optical detail before palette mapping so razor-sharp filaments never blur
    base_smooth = cv2.GaussianBlur(frame_bgr, (3, 3), 0.75)
    hf_detail = src_f - base_smooth.astype(np.float32)

    mapped = pal_engine.harmonize_legacy_frame(base_smooth, sec_pal, strength=1.0).astype(np.float32)
    s = float(np.clip(strength, 0.0, 1.0))
    blended = base_smooth.astype(np.float32) * (1.0 - s) + mapped * s + hf_detail * 0.85
    return np.clip(blended, 0.0, 255.0).astype(np.uint8)
