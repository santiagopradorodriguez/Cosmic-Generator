# (C) Rebeldia Cosmica | Cosmic-Generator V3 Sinestesica
# Dedicated High-Art Optical Shaders for PDE & Fluid Simulations:
#   - GS (Gray-Scott):        Topographic Bioluminescent Isolines (razor-sharp neon contour cartography)
#   - KS (Kuramoto-Sivash.):  Dark Plasma Filaments (70% obsidian void + 30% scorching neon caustic veins)
#   - LENIA:                  Translucent Fluorescence Microscopy (delicate glowing cell membranes, zero plastic)
#   - WAVE:                   Interference Caustic Ripples (fine concentric light filaments)
#   - OPTICS_LAB Harmonizer:  Blends native optical interference cleanly into the active song palette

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


def shade_gs_topographic_isolines(
    field_01: np.ndarray,
    out_w: int,
    out_h: int,
    sec_pal: dict,
    t: float = 0.0,
    drums_hit: float = 0.0,
    bass: float = 0.5,
) -> np.ndarray:
    """
    V3.3 Gray-Scott Liquid Bioluminescent Coral Shader (ZERO concentric target/bullseye rings!):
    Renders organic reaction-diffusion labyrinths as smooth translucent liquid glass veins
    with Fresnel-style optical rim glow and subtle thin-film iridescence locked to the song palette.
    """
    c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix = _pal_vecs(sec_pal)
    # Smooth bicubic upscale + anti-aliasing blur before any derivative -> silky fluid curves!
    f = cv2.resize(field_01.astype(np.float32), (out_w, out_h), interpolation=cv2.INTER_CUBIC)
    f = cv2.GaussianBlur(np.clip(f, 0.0, 1.0), (0, 0), max(2.0, min(out_w, out_h) * 0.0034))

    # Smooth organic contrast curve (deep velvet abyssal valleys + luminous coral ridges)
    body = np.power(np.clip((f - 0.10) / 0.90, 0.0, 1.0), 1.35)

    # Single clean Fresnel-like translucent membrane rim (smooth Sobel magnitude, NO cos() bullseyes!)
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=5)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=5)
    grad = np.sqrt(gx * gx + gy * gy)
    p99 = float(np.percentile(grad, 99.0)) + 1e-5
    rim = np.power(np.clip(grad / p99, 0.0, 1.0), 1.45)

    # Gentle liquid directional specular highlight from virtual 3D coral curvature (not plastic Phong!)
    nz = np.ones_like(grad) * (p99 * 0.45 + 1e-4)
    inv_n = 1.0 / (np.sqrt(gx * gx + gy * gy + nz * nz) + 1e-5)
    lx, ly = math.cos(t * 0.45) * 0.65, math.sin(t * 0.45) * 0.65
    sheen = np.power(np.clip(((-gx * lx - gy * ly) * inv_n) * 0.5 + 0.5, 0.0, 1.0), 3.6) * body

    # Smooth spatial hue flow across the coral strictly inside locked palette (primary <-> accent)
    yy, xx = np.mgrid[0:out_h:4, 0:out_w:4].astype(np.float32)
    flow_sm = 0.5 + 0.5 * np.sin(xx * 0.015 + yy * 0.012 - t * 0.65)
    flow = cv2.resize(flow_sm, (out_w, out_h), interpolation=cv2.INTER_LINEAR)[..., None]
    coral_tint = c_pri * (1.0 - flow * acc_mix) + c_acc * (flow * acc_mix)

    img = (
        c_bg * 0.72
        + c_sec * (body[..., None] * 0.42)
        + coral_tint * (np.power(body, 1.65)[..., None] * (0.62 + bass * 0.25))
        + (c_pri * 0.50 + c_acc * 0.50 + c_hot * 0.22) * (rim[..., None] * (0.92 + drums_hit * 0.40))
        + c_hot * (sheen[..., None] * (0.42 + drums_hit * 0.25))
    )
    small = cv2.resize(np.maximum(img - 0.34, 0.0), (max(8, out_w // 4), max(8, out_h // 4)), interpolation=cv2.INTER_AREA)
    aura = cv2.resize(cv2.GaussianBlur(small, (0, 0), 4.0), (out_w, out_h), interpolation=cv2.INTER_LINEAR)
    img = img + aura * 0.52
    img = img / (1.0 + np.maximum(img - 0.85, 0.0) * 0.55)
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


def shade_ks_plasma_filaments(
    field_01: np.ndarray,
    out_w: int,
    out_h: int,
    sec_pal: dict,
    t: float = 0.0,
    drums_hit: float = 0.0,
    tension: float = 0.5,
) -> np.ndarray:
    """
    Kuramoto-Sivashinsky Spectral Chaos rendered as high-contrast dark plasma filaments:
    ~68% deep abyssal darkness + ~32% razor-sharp glowing neon caustic veins boiling with transients.
    """
    c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix = _pal_vecs(sec_pal)
    f = cv2.resize(field_01.astype(np.float32), (out_w, out_h), interpolation=cv2.INTER_CUBIC)
    f = cv2.GaussianBlur(np.clip(f, 0.0, 1.0), (0, 0), max(1.3, min(out_w, out_h) * 0.0024))

    # Extract thin ridge filaments at zero-crossings of the chaotic wavefield (f ~ 0.5) AND steep fronts!
    zero_veins = np.exp(-(((f - 0.50) / (0.042 + tension * 0.014)) ** 2))
    crest_veins = np.power(np.clip((f - 0.72) / 0.28, 0.0, 1.0), 3.0)

    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.sqrt(gx * gx + gy * gy)
    p98 = float(np.percentile(grad, 98.5)) + 1e-5
    sharp_front = np.power(np.clip(grad / p98, 0.0, 1.0), 2.35)

    # Deep abyssal negative space (75% obsidian dark + crisp glowing neon plasma veins)
    ink = np.power(f, 2.8) * 0.10
    img = (
        c_bg * 0.72
        + c_sec * ink[..., None]
        + c_pri * (zero_veins[..., None] * (0.78 + drums_hit * 0.35))
        + c_acc * (sharp_front[..., None] * (0.92 * acc_mix + drums_hit * 0.45))
        + (c_pri * 0.45 + c_acc * 0.45 + c_hot * 0.45) * (crest_veins[..., None] * 0.68)
        + c_hot * (np.power(zero_veins * sharp_front, 0.75)[..., None] * (0.62 + drums_hit * 0.35))
    )
    small = cv2.resize(np.maximum(img - 0.35, 0.0), (max(8, out_w // 4), max(8, out_h // 4)), interpolation=cv2.INTER_AREA)
    aura = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3.4), (out_w, out_h), interpolation=cv2.INTER_LINEAR)
    img = img + aura * (0.48 + drums_hit * 0.20)
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


def shade_lenia_bio_fluorescence(
    field_01: np.ndarray,
    out_w: int,
    out_h: int,
    sec_pal: dict,
    t: float = 0.0,
    vocals: float = 0.5,
    bass: float = 0.5,
) -> np.ndarray:
    """
    Lenia Artificial Life rendered as dark-field bioluminescent fluorescence microscopy:
    translucent glowing cell membranes + luminous organelle cores on deep void (zero plastic Phong!).
    """
    c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix = _pal_vecs(sec_pal)
    f = cv2.resize(field_01.astype(np.float32), (out_w, out_h), interpolation=cv2.INTER_CUBIC)
    f = cv2.GaussianBlur(np.clip(f, 0.0, 1.0), (0, 0), max(1.4, min(out_w, out_h) * 0.0025))

    # Outer translucent cytoplasm glow
    cyto = np.power(np.clip((f - 0.06) / 0.94, 0.0, 1.0), 1.45) * 0.34
    # Crisp glowing cell membrane ring (where density transitions 0.20..0.55)
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.sqrt(gx * gx + gy * gy)
    p99 = float(np.percentile(grad, 99.0)) + 1e-5
    membrane = np.power(np.clip(grad / p99, 0.0, 1.0), 1.25)

    # Inner bright organelle nuclei at peak density (> 0.68)
    nuclei = np.power(np.clip((f - 0.62) / 0.38, 0.0, 1.0), 2.0)

    img = (
        c_bg * 0.72
        + (c_sec * 0.65 + c_pri * 0.35) * cyto[..., None]
        + c_pri * (membrane[..., None] * (0.95 + vocals * 0.35))
        + (c_acc * acc_mix + c_hot * 0.32) * (nuclei[..., None] * (0.90 + bass * 0.35))
        + c_hot * (np.power(membrane * nuclei, 0.8)[..., None] * 0.45)
    )
    small = cv2.resize(np.maximum(img - 0.30, 0.0), (max(8, out_w // 4), max(8, out_h // 4)), interpolation=cv2.INTER_AREA)
    aura = cv2.resize(cv2.GaussianBlur(small, (0, 0), 4.2), (out_w, out_h), interpolation=cv2.INTER_LINEAR)
    img = img + aura * 0.56
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


def shade_wave_caustic_ripples(
    field_01: np.ndarray,
    out_w: int,
    out_h: int,
    sec_pal: dict,
    drums_hit: float = 0.0,
) -> np.ndarray:
    """V3.7 Razor-Sharp Bioluminescent Water-Caustic Filaments over Deep Obsidian Ocean (ZERO blurry stripes!)."""
    c_bg, c_sec, c_pri, c_acc, c_hot, acc_mix = _pal_vecs(sec_pal)
    f = cv2.resize(field_01.astype(np.float32), (out_w, out_h), interpolation=cv2.INTER_CUBIC)
    f = cv2.GaussianBlur(np.clip(f, 0.0, 1.0), (0, 0), max(1.1, min(out_w, out_h) * 0.0016))

    # Extract fine razor caustic ridges where wave curvature focuses light (zero-crossing + steep ridge!)
    ridge = np.exp(-(((f - 0.50) / 0.055) ** 2))
    gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
    slope = np.sqrt(gx * gx + gy * gy)
    p99 = float(np.percentile(slope, 99.0)) + 1e-5
    caustic = np.power(np.clip(slope / p99, 0.0, 1.0), 2.15)
    spark = np.power(ridge * caustic, 0.65)

    split = np.clip((f - 0.30) * 2.0, 0.0, 1.0)[..., None]
    neon_col = c_pri * (1.0 - split * acc_mix) + c_acc * (split * acc_mix)
    img = (
        c_bg * 0.80
        + c_sec * (np.power(f, 2.4)[..., None] * 0.18)
        + neon_col * ((caustic * 0.82 + ridge * 0.52)[..., None] * (1.05 + drums_hit * 0.42))
        + c_hot * (spark[..., None] * (0.65 + drums_hit * 0.30))
    )
    small = cv2.resize(np.maximum(img - 0.32, 0.0), (max(8, out_w // 4), max(8, out_h // 4)), interpolation=cv2.INTER_AREA)
    aura = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3.2), (out_w, out_h), interpolation=cv2.INTER_LINEAR)
    img = img + aura * 0.52
    img = img / (1.0 + np.maximum(img - 0.86, 0.0) * 0.58)
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


def harmonize_optics_frame(frame_bgr: np.ndarray, pal_engine, sec_pal: dict, strength: float = 0.68) -> np.ndarray:
    """Keeps native optical depth of OPTICS_LAB worlds while locking hue cleanly into the song palette."""
    smooth = cv2.GaussianBlur(frame_bgr, (3, 3), 0.7)
    mapped = pal_engine.harmonize_legacy_frame(smooth, sec_pal, strength=1.0)
    return cv2.addWeighted(smooth, 1.0 - float(strength), mapped, float(strength), 0)
