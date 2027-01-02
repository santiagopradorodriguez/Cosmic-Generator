# (C) Rebeldia Cosmica | Cosmic Generator V7.0
# Motor de Optica Fisica Real y Paletas Cinematograficas Curadas
# Reemplaza colormaps cientificos planos por fisica optica autentica:
#   - Interferencia de peliculas delgadas (Thin-Film / Oil-Slick Liquid Light Show)
#   - Causticas refractivas por Ley de Snell con dispersion espectral direccional
#   - Coloracion de fase cuantica (Domain Coloring + deteccion topologica de vortices)
#   - Lente gravitacional de Schwarzschild/Kerr con anillo de fotones Doppler

import cv2
import numpy as np

CURATED_PALETTES = {
    "obsidian_magenta": {
        "label": "Obsidian Magenta (Nocturno Psicodelico)",
        "shadow": (14, 5, 22),
        "mid": (175, 24, 185),
        "highlight": (240, 145, 255),
        "accent": (55, 235, 255),
        "thin_film_shift": 0.15,
    },
    "electric_cobalt": {
        "label": "Electric Cobalt (Cian Profundo & Coral)",
        "shadow": (28, 10, 4),
        "mid": (225, 165, 18),
        "highlight": (255, 245, 200),
        "accent": (68, 52, 255),
        "thin_film_shift": 0.48,
    },
    "liquid_oil_70s": {
        "label": "Liquid Oil 70s (Proyeccion Analoga Iridiscente)",
        "shadow": (18, 6, 12),
        "mid": (140, 60, 230),
        "highlight": (60, 220, 255),
        "accent": (245, 195, 35),
        "thin_film_shift": 0.0,
    },
    "amber_phosphor": {
        "label": "Amber Phosphor (Osciloscopio & Oro Fundido)",
        "shadow": (6, 8, 16),
        "mid": (18, 115, 235),
        "highlight": (150, 235, 255),
        "accent": (255, 180, 40),
        "thin_film_shift": 0.72,
    },
    "mercury_monochrome": {
        "label": "Mercury Monochrome (Plata Liquida & Halo Violeta)",
        "shadow": (8, 7, 12),
        "mid": (135, 128, 148),
        "highlight": (250, 246, 255),
        "accent": (235, 105, 215),
        "thin_film_shift": 0.85,
    },
    "acid_emerald": {
        "label": "Acid Emerald (Bioluminiscencia & Ultravioleta)",
        "shadow": (16, 12, 4),
        "mid": (125, 215, 30),
        "highlight": (220, 255, 195),
        "accent": (225, 45, 235),
        "thin_film_shift": 0.32,
    },
    "crimson_eclipse": {
        "label": "Crimson Eclipse (Vacio Negro & Corona Carmesi)",
        "shadow": (5, 3, 8),
        "mid": (55, 25, 210),
        "highlight": (225, 175, 255),
        "accent": (75, 65, 255),
        "thin_film_shift": 0.92,
    },
    "rust_turquoise_zine": {
        "label": "Rust & Turquoise (Estetica Tinta / Vinilo Underground)",
        "shadow": (14, 12, 18),
        "mid": (205, 175, 25),
        "highlight": (40, 155, 250),
        "accent": (50, 235, 255),
        "thin_film_shift": 0.60,
    },
}


def apply_curated_palette(field_01: np.ndarray, palette_key: str = "obsidian_magenta", gamma: float = 1.15) -> np.ndarray:
    """Mapea un campo escalar [0,1] a una paleta cinematografica de 3 tonos en BGR con transicion suave."""
    pal = CURATED_PALETTES.get(palette_key, CURATED_PALETTES["obsidian_magenta"])
    f = np.clip(np.nan_to_num(field_01.astype(np.float32), nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0)
    if abs(gamma - 1.0) > 1e-3:
        f = np.power(f, float(gamma))

    c0 = np.array(pal["shadow"], dtype=np.float32).reshape(1, 1, 3)
    c1 = np.array(pal["mid"], dtype=np.float32).reshape(1, 1, 3)
    c2 = np.array(pal["highlight"], dtype=np.float32).reshape(1, 1, 3)
    ca = np.array(pal["accent"], dtype=np.float32).reshape(1, 1, 3)

    # Smooth quadratic Bezier + accent peak sheen (eliminates hard linear crease at f=0.5)
    t = f[..., None]
    omt = 1.0 - t
    out = (omt * omt) * c0 + (2.0 * omt * t) * c1 + (t * t) * c2
    peak = np.power(np.clip((f - 0.78) / 0.22, 0.0, 1.0), 2.0)[..., None]
    out = out * (1.0 - peak * 0.24) + ca * (peak * 0.24)
    return np.clip(out, 0, 255).astype(np.uint8)


def thin_film_iridescence(
    thickness_field: np.ndarray,
    phase_shift: float = 0.0,
    film_scale: float = 2.6,
    palette_key: str = "liquid_oil_70s",
    dark_floor: float = 0.14,
) -> np.ndarray:
    """
    Simula interferencia optica real de peliculas delgadas (oil-slick / proyeccion liquida 70s).
    Evaluada en longitudes de onda reales R=650nm, G=532nm, B=460nm con coherencia finita,
    reflexion Fresnel de Schlick y negros profundos.
    """
    f = np.clip(np.nan_to_num(thickness_field.astype(np.float32), nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0)
    f_smooth = cv2.GaussianBlur(f, (3, 3), 0, borderType=cv2.BORDER_REFLECT_101)

    gx = cv2.Sobel(f_smooth, cv2.CV_32F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101) * 3.0
    gy = cv2.Sobel(f_smooth, cv2.CV_32F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101) * 3.0
    slope = np.sqrt(gx * gx + gy * gy)
    cos_theta = 1.0 / np.sqrt(1.0 + slope * slope)

    pal = CURATED_PALETTES.get(palette_key, CURATED_PALETTES["liquid_oil_70s"])
    base_shift = float(pal.get("thin_film_shift", 0.0)) * 6.28318

    n_oil = 1.48
    opd = 2.0 * n_oil * (f_smooth * float(film_scale) + 0.12) * cos_theta
    phi = float(phase_shift) + base_shift

    k_b = 2.0 * np.pi / 0.458
    k_g = 2.0 * np.pi / 0.532
    k_r = 2.0 * np.pi / 0.648

    # Two-order coherent Airy interference for luminous pearl/oil depth
    coh = np.exp(-f_smooth * 0.30)
    pb = k_b * opd + phi
    pg = k_g * opd + phi * 0.92 + 0.3
    pr = k_r * opd + phi * 0.85 + 0.6
    ch_b = 0.50 + 0.43 * coh * np.cos(pb) + 0.07 * np.cos(2.0 * pb)
    ch_g = 0.50 + 0.43 * coh * np.cos(pg) + 0.07 * np.cos(2.0 * pg)
    ch_r = 0.50 + 0.43 * coh * np.cos(pr) + 0.07 * np.cos(2.0 * pr)

    irid = np.clip(np.stack([ch_b, ch_g, ch_r], axis=-1), 0.0, 1.0)

    energy_mask = np.clip((f_smooth - float(dark_floor)) / max(1.0 - float(dark_floor), 1e-3), 0.0, 1.0)
    energy_mask = np.power(energy_mask, 0.80)[..., None]

    mid_col = np.array(pal["mid"], dtype=np.float32).reshape(1, 1, 3) / 255.0
    shad_col = np.array(pal["shadow"], dtype=np.float32).reshape(1, 1, 3) / 255.0
    fresnel = np.power(np.clip(1.0 - cos_theta, 0.0, 1.0), 1.85)[..., None]
    spec_rim = np.power(np.clip(slope * 0.62, 0.0, 1.0), 1.65)[..., None]

    color = shad_col * (1.0 - energy_mask) + (irid * 0.78 + mid_col * 0.22) * energy_mask * (0.85 + 0.45 * fresnel)
    color = color + (spec_rim * 0.42 + fresnel * 0.22 * energy_mask) * (0.48 * irid + 0.24)
    color = color / (1.0 + np.maximum(color - 0.88, 0.0) * 0.55)
    return np.clip(color * 255.0, 0, 255).astype(np.uint8)


def _resize_cover(img: np.ndarray, target_w: int, target_h: int, interp: int = cv2.INTER_CUBIC) -> np.ndarray:
    """Aspect-preserving cover resize (crop-to-fill) to prevent vertical/horizontal stretching."""
    ih, iw = img.shape[:2]
    tw, th = int(target_w), int(target_h)
    if iw == tw and ih == th:
        return img
    src_ar = iw / max(float(ih), 1.0)
    dst_ar = tw / max(float(th), 1.0)
    if abs(src_ar - dst_ar) < 0.02:
        return cv2.resize(img, (tw, th), interpolation=interp)
    scale = max(tw / max(float(iw), 1.0), th / max(float(ih), 1.0))
    nw = max(tw, int(round(iw * scale)))
    nh = max(th, int(round(ih * scale)))
    resized = cv2.resize(img, (nw, nh), interpolation=interp)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return resized[y0:y0 + th, x0:x0 + tw]


def snell_caustics_refract(
    heightfield: np.ndarray,
    background_bgr: np.ndarray,
    refract_strength: float = 28.0,
    caustic_gain: float = 0.85,
    accent_bgr: tuple = (255, 220, 80),
) -> np.ndarray:
    """
    Aplica refraccion real por Ley de Snell con dispersion cromatica usando heightfield
    como lente liquida y calcula redes de causticas direccionales (sin artefactos de borde).
    """
    h, w = background_bgr.shape[:2]
    min_dim = float(min(w, h))
    hf_raw = np.nan_to_num(heightfield.astype(np.float32), nan=0.0, posinf=1.0, neginf=-1.0)
    upscale = max(float(w) / max(float(hf_raw.shape[1]), 1.0), float(h) / max(float(hf_raw.shape[0]), 1.0))
    hf = _resize_cover(hf_raw, w, h, interp=cv2.INTER_CUBIC)
    hf = cv2.GaussianBlur(hf, (0, 0), max(2.0, min_dim * 0.0036, upscale * 0.55), borderType=cv2.BORDER_REFLECT_101)

    gx = cv2.Sobel(hf, cv2.CV_32F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    gy = cv2.Sobel(hf, cv2.CV_32F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s_g = float(refract_strength)
    s_r = s_g * 0.86
    s_b = s_g * 1.14

    b_ch, g_ch, r_ch = cv2.split(background_bgr)
    b_ref = cv2.remap(b_ch, (xx + gx * s_b).astype(np.float32), (yy + gy * s_b).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    g_ref = cv2.remap(g_ch, (xx + gx * s_g).astype(np.float32), (yy + gy * s_g).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    r_ref = cv2.remap(r_ch, (xx + gx * s_r).astype(np.float32), (yy + gy * s_r).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    refracted = cv2.merge((b_ref, g_ref, r_ref))

    if caustic_gain <= 0.01:
        return refracted

    gxx = cv2.Sobel(gx, cv2.CV_32F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    gyy = cv2.Sobel(gy, cv2.CV_32F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    lap = gxx + gyy
    conv = np.maximum(-lap, 0.0)
    div = np.maximum(lap, 0.0)

    conv_fine = cv2.GaussianBlur(conv, (0, 0), max(1.0, min_dim * 0.0020))
    conv_wide = cv2.GaussianBlur(conv, (0, 0), max(2.6, min_dim * 0.0055))
    p99 = float(np.percentile(conv_fine, 99.0)) + 1e-5
    p99_d = float(np.percentile(div, 99.0)) + 1e-5

    caustics = np.clip(
        np.power(np.clip(conv_fine / p99, 0.0, 1.2), 1.80)
        + np.power(np.clip(conv_wide / (p99 * 0.85 + 1e-5), 0.0, 1.0), 1.35) * 0.35,
        0.0, 1.35,
    ).astype(np.float32)

    # Gradient-aligned spectral dispersion (zero horizontal wraparound artifacts)
    g_mag = np.sqrt(gx * gx + gy * gy) + 1e-5
    disp_px = 2.0 * (min_dim / 540.0)
    dx_d = (gx / g_mag) * disp_px
    dy_d = (gy / g_mag) * disp_px
    c_b = cv2.remap(caustics, (xx + dx_d).astype(np.float32), (yy + dy_d).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    c_r = cv2.remap(caustics, (xx - dx_d).astype(np.float32), (yy - dy_d).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    caustic_rgb = np.stack([c_b, caustics, c_r], axis=-1)
    acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3) / 255.0
    caustic_colored = caustic_rgb * (0.50 + 0.50 * acc) * (255.0 * float(caustic_gain))

    trough_ao = (1.0 - 0.22 * np.clip(div / p99_d, 0.0, 1.0))[..., None]
    out = refracted.astype(np.float32) * trough_ao + caustic_colored
    out_n = out / 255.0
    out_n = out_n / (1.0 + np.maximum(out_n - 0.90, 0.0) * 0.55)
    return np.clip(out_n * 255.0, 0, 255).astype(np.uint8)


def quantum_phase_coloring(
    psi_real: np.ndarray,
    psi_imag: np.ndarray,
    out_w: int,
    out_h: int,
    phase_offset: float = 0.0,
) -> np.ndarray:
    """Domain Coloring autentico para Gross-Pitaevskii con deteccion topologica exacta de vortices."""
    pr = np.nan_to_num(psi_real.astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    pi = np.nan_to_num(psi_imag.astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    dens = pr * pr + pi * pi
    dens_n = np.clip(dens / (float(np.percentile(dens, 98.5)) + 1e-6), 0.0, 1.25)

    phase_raw = np.arctan2(pi, pr)
    phase = phase_raw + float(phase_offset)

    # Exact 2x2 plaquette topological winding number for true quantum vortices
    def _wrap(d):
        return (d + np.pi) % (2.0 * np.pi) - np.pi

    px = np.roll(phase_raw, -1, axis=1)
    py = np.roll(phase_raw, -1, axis=0)
    pxy = np.roll(px, -1, axis=0)
    d1 = _wrap(px - phase_raw)
    d2 = _wrap(pxy - px)
    d3 = _wrap(py - pxy)
    d4 = _wrap(phase_raw - py)
    winding = np.abs(d1 + d2 + d3 + d4) / (2.0 * np.pi)
    dens_gate = np.clip((dens_n - 0.06) * 4.5, 0.0, 1.0)
    vort_core = (np.clip((winding - 0.48) * 3.0, 0.0, 1.0) * dens_gate).astype(np.float32)
    vort_core[:2, :] = 0.0
    vort_core[-2:, :] = 0.0
    vort_core[:, :2] = 0.0
    vort_core[:, -2:] = 0.0
    vort = cv2.GaussianBlur(vort_core, (5, 5), 1.1)[..., None]

    # Superfluid probability current streamlines
    j_mag = dens_n * np.sqrt(d1 * d1 + d4 * d4 + 1e-6)
    j_norm = np.power(np.clip(j_mag / (float(np.percentile(j_mag, 98.5)) + 1e-6), 0.0, 1.0), 1.55)[..., None]

    ch_r = 0.48 + 0.48 * np.cos(phase + 0.05)
    ch_g = 0.38 + 0.50 * np.cos(phase + 1.85)
    ch_b = 0.56 + 0.42 * np.cos(phase + 3.95)
    base_col = np.clip(np.stack([ch_b, ch_g, ch_r], axis=-1), 0.0, 1.0)

    iso_phase = (0.62 + 0.42 * np.power(0.5 + 0.5 * np.cos(phase * 6.0), 2.2))[..., None]
    lum = np.power(np.clip(dens_n, 0.0, 1.0), 0.78)[..., None]

    vort_tint = np.array([1.0, 0.86, 0.55], dtype=np.float32).reshape(1, 1, 3)
    bgr = base_col * lum * iso_phase + (0.35 + 0.65 * base_col) * j_norm * 0.45 + vort * vort_tint * 1.15
    bgr = bgr / (1.0 + np.maximum(bgr - 0.90, 0.0) * 0.55)
    img = np.clip(bgr * 255.0, 0, 255).astype(np.uint8)
    return _resize_cover(img, int(out_w), int(out_h), interp=cv2.INTER_CUBIC)


def advect_field_by_velocity(field: np.ndarray, ux: np.ndarray, uy: np.ndarray, strength: float = 2.2) -> np.ndarray:
    """Advecta un campo escalar usando el campo de velocidad (ux, uy) de LBM."""
    fh, fw = field.shape[:2]
    f_clean = np.nan_to_num(field.astype(np.float32), nan=0.0, posinf=1.0, neginf=0.0)
    ux_c = np.nan_to_num(ux.astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    uy_c = np.nan_to_num(uy.astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    if ux_c.shape != (fh, fw):
        ux_r = cv2.resize(ux_c, (fw, fh), interpolation=cv2.INTER_LINEAR)
        uy_r = cv2.resize(uy_c, (fw, fh), interpolation=cv2.INTER_LINEAR)
    else:
        ux_r = ux_c
        uy_r = uy_c

    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    mx = (xx - ux_r * float(strength)) % float(fw)
    my = (yy - uy_r * float(strength)) % float(fh)
    return cv2.remap(f_clean, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def apply_kerr_optical_lens(
    frame_bgr: np.ndarray,
    rs_ratio: float = 0.11,
    spin: float = 0.14,
    ring_bgr: tuple = (240, 120, 255),
) -> np.ndarray:
    """
    Aplica la metrica de lente gravitacional de Schwarzschild/Kerr sobre cualquier fondo,
    con horizonte de sucesos antialiasado y anillo de fotones con beaming relativista Doppler.
    """
    from core.nucleo_visual import compute_lensing_map

    h, w = frame_bgr.shape[:2]
    cx, cy = w * 0.5, h * 0.5
    rs = max(12.0, min(w, h) * float(rs_ratio))
    mx, my, _ = compute_lensing_map(w, h, cx, cy, rs, float(spin))
    warped = cv2.remap(frame_bgr, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = xx - cx
    dy = yy - cy
    r = np.sqrt(dx * dx + dy * dy) + 1e-4
    th = np.arctan2(dy, dx)

    # Smooth antialiased event horizon transition + primary/secondary relativistic photon rings
    eh_keep = np.clip((r - rs * 0.90) / (rs * 0.14 + 1.0), 0.0, 1.0)[..., None]
    sub_ring = np.exp(-(((r - rs * 1.03) / (rs * 0.045 + 0.8)) ** 2))
    photon_ring = np.exp(-(((r - rs * 1.13) / (rs * 0.10 + 1.2)) ** 2)) * 0.85
    outer_halo = np.exp(-(((r - rs * 1.36) / (rs * 0.28 + 2.0)) ** 2)) * 0.36

    doppler = (0.62 + 0.52 * np.cos(th - 0.55))[..., None]
    r_col = np.array(ring_bgr, dtype=np.float32).reshape(1, 1, 3) * 0.78 + 55.0
    hot_col = np.array([255.0, 244.0, 232.0], dtype=np.float32).reshape(1, 1, 3)

    void_col = np.array([4.0, 2.0, 8.0], dtype=np.float32).reshape(1, 1, 3)
    out = (
        warped * eh_keep + void_col * (1.0 - eh_keep)
        + ((photon_ring + outer_halo)[..., None] * doppler) * r_col
        + (sub_ring[..., None] * np.clip(doppler * 1.1, 0.35, 1.35)) * hot_col * 0.75
    )
    out_n = out / 255.0
    out_n = out_n / (1.0 + np.maximum(out_n - 0.92, 0.0) * 0.55)
    return np.clip(out_n * 255.0, 0, 255).astype(np.uint8)
