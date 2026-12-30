# (C) Rebeldia Cosmica | Cosmic Generator V6.0 Final
# Motor de Optica Fisica Real y Paletas Cinematograficas Curadas
# Reemplaza colormaps cientificos planos por fisica optica autentica:
#   - Interferencia de peliculas delgadas (Thin-Film / Oil-Slick Liquid Light Show)
#   - Causticas refractivas por Ley de Snell sobre campos de altura
#   - Coloracion de fase cuantica (Domain Coloring + brillo de vortices)
#   - Lente gravitacional de Schwarzschild/Kerr acoplable a cualquier capa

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
    """Mapea un campo escalar [0,1] a una paleta cinematografica de 3 tonos en BGR."""
    pal = CURATED_PALETTES.get(palette_key, CURATED_PALETTES["obsidian_magenta"])
    f = np.clip(np.nan_to_num(field_01, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0)
    if abs(gamma - 1.0) > 1e-3:
        f = np.power(f, gamma)

    c0 = np.array(pal["shadow"], dtype=np.float32).reshape(1, 1, 3)
    c1 = np.array(pal["mid"], dtype=np.float32).reshape(1, 1, 3)
    c2 = np.array(pal["highlight"], dtype=np.float32).reshape(1, 1, 3)

    w_low = np.clip(f * 2.0, 0.0, 1.0)[..., None]
    w_hi = np.clip((f - 0.5) * 2.0, 0.0, 1.0)[..., None]
    low_part = c0 * (1.0 - w_low) + c1 * w_low
    hi_part = c1 * (1.0 - w_hi) + c2 * w_hi
    out = np.where((f < 0.5)[..., None], low_part, hi_part)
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
    Evaluada en longitudes de onda reales R=650nm, G=532nm, B=460nm con modulacion
    de amplitud por gradiente para crear negros profundos y crestas iridiscentes.
    """
    f = np.clip(np.nan_to_num(thickness_field.astype(np.float32), nan=0.0), 0.0, 1.0)
    f_smooth = cv2.GaussianBlur(f, (3, 3), 0)

    gx = cv2.Sobel(f_smooth, cv2.CV_32F, 1, 0, ksize=3) * 3.0
    gy = cv2.Sobel(f_smooth, cv2.CV_32F, 0, 1, ksize=3) * 3.0
    slope = np.sqrt(gx * gx + gy * gy)
    cos_theta = 1.0 / np.sqrt(1.0 + slope * slope)

    pal = CURATED_PALETTES.get(palette_key, CURATED_PALETTES["liquid_oil_70s"])
    base_shift = float(pal.get("thin_film_shift", 0.0)) * 6.28318

    n_oil = 1.48
    opd = 2.0 * n_oil * (f_smooth * film_scale + 0.12) * cos_theta
    phi = float(phase_shift) + base_shift

    k_b = 2.0 * np.pi / 0.460
    k_g = 2.0 * np.pi / 0.532
    k_r = 2.0 * np.pi / 0.650

    ch_b = 0.5 + 0.5 * np.cos(k_b * opd + phi)
    ch_g = 0.5 + 0.5 * np.cos(k_g * opd + phi * 0.92 + 0.3)
    ch_r = 0.5 + 0.5 * np.cos(k_r * opd + phi * 0.85 + 0.6)

    irid = np.stack([ch_b, ch_g, ch_r], axis=-1)

    energy_mask = np.clip((f_smooth - dark_floor) / max(1.0 - dark_floor, 1e-3), 0.0, 1.0)
    energy_mask = np.power(energy_mask, 0.78)[..., None]

    mid_col = np.array(pal["mid"], dtype=np.float32).reshape(1, 1, 3) / 255.0
    shad_col = np.array(pal["shadow"], dtype=np.float32).reshape(1, 1, 3) / 255.0
    spec_rim = np.clip(slope * 0.65, 0.0, 1.0)[..., None] ** 1.6

    color = shad_col * (1.0 - energy_mask) + (irid * 0.78 + mid_col * 0.22) * energy_mask
    color = color + spec_rim * (0.45 * irid + 0.25)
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
    Aplica refraccion real por Ley de Snell usando heightfield como lente liquida
    y calcula redes de causticas donde convergen los rayos refractados.
    """
    h, w = background_bgr.shape[:2]
    hf = _resize_cover(heightfield.astype(np.float32), w, h, interp=cv2.INTER_CUBIC)
    hf = cv2.GaussianBlur(hf, (5, 5), 0)

    gx = cv2.Sobel(hf, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(hf, cv2.CV_32F, 0, 1, ksize=3)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mx = np.clip(xx + gx * float(refract_strength), 0, w - 1)
    my = np.clip(yy + gy * float(refract_strength), 0, h - 1)
    refracted = cv2.remap(background_bgr, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    if caustic_gain <= 0.01:
        return refracted

    gxx = cv2.Sobel(gx, cv2.CV_32F, 1, 0, ksize=3)
    gyy = cv2.Sobel(gy, cv2.CV_32F, 0, 1, ksize=3)
    conv = np.maximum(-(gxx + gyy), 0.0)
    p99 = float(np.percentile(conv, 99)) + 1e-5
    caustics = np.clip(conv / p99, 0.0, 1.0)
    caustics = np.power(caustics, 1.75)

    c_r = np.roll(caustics, 2, axis=1)
    c_b = np.roll(caustics, -2, axis=1)
    caustic_rgb = np.stack([c_b, caustics, c_r], axis=-1)
    acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3) / 255.0
    caustic_colored = caustic_rgb * (0.55 + 0.45 * acc) * (255.0 * float(caustic_gain))

    out = refracted.astype(np.float32) + caustic_colored
    return np.clip(out, 0, 255).astype(np.uint8)


def quantum_phase_coloring(
    psi_real: np.ndarray,
    psi_imag: np.ndarray,
    out_w: int,
    out_h: int,
    phase_offset: float = 0.0,
) -> np.ndarray:
    """Domain Coloring autentico para la ecuacion cuantica Gross-Pitaevskii."""
    pr = np.nan_to_num(psi_real.astype(np.float32))
    pi = np.nan_to_num(psi_imag.astype(np.float32))
    dens = pr * pr + pi * pi
    dens_n = dens / (float(np.percentile(dens, 99)) + 1e-6)
    dens_n = np.clip(dens_n, 0.0, 1.0)

    phase = np.arctan2(pi, pr) + float(phase_offset)
    ch_r = 0.5 + 0.5 * np.cos(phase + 0.0)
    ch_g = 0.5 + 0.5 * np.cos(phase + 2.094)
    ch_b = 0.5 + 0.5 * np.cos(phase + 4.188)

    vx = cv2.Sobel(np.cos(phase), cv2.CV_32F, 1, 0, ksize=3)
    vy = cv2.Sobel(np.sin(phase), cv2.CV_32F, 0, 1, ksize=3)
    vort = np.clip(np.sqrt(vx * vx + vy * vy) * 0.45, 0.0, 1.0)
    vort = np.power(vort, 2.0)[..., None]

    lum = np.power(dens_n, 0.72)[..., None]
    bgr = np.stack([ch_b, ch_g, ch_r], axis=-1) * lum + vort * 0.75
    img = np.clip(bgr * 255.0, 0, 255).astype(np.uint8)
    return _resize_cover(img, int(out_w), int(out_h), interp=cv2.INTER_CUBIC)


def advect_field_by_velocity(field: np.ndarray, ux: np.ndarray, uy: np.ndarray, strength: float = 2.2) -> np.ndarray:
    """Advecta un campo escalar usando el campo de velocidad (ux, uy) de LBM."""
    fh, fw = field.shape[:2]
    if ux.shape != (fh, fw):
        ux_r = cv2.resize(ux.astype(np.float32), (fw, fh), interpolation=cv2.INTER_LINEAR)
        uy_r = cv2.resize(uy.astype(np.float32), (fw, fh), interpolation=cv2.INTER_LINEAR)
    else:
        ux_r = ux.astype(np.float32)
        uy_r = uy.astype(np.float32)

    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    mx = (xx - ux_r * float(strength)) % float(fw)
    my = (yy - uy_r * float(strength)) % float(fh)
    return cv2.remap(field.astype(np.float32), mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def apply_kerr_optical_lens(
    frame_bgr: np.ndarray,
    rs_ratio: float = 0.11,
    spin: float = 0.14,
    ring_bgr: tuple = (240, 120, 255),
) -> np.ndarray:
    """Aplica la metrica de lente gravitacional de Schwarzschild/Kerr sobre cualquier fondo."""
    from core.nucleo_visual import compute_lensing_map

    h, w = frame_bgr.shape[:2]
    cx, cy = w * 0.5, h * 0.5
    rs = max(12.0, min(w, h) * float(rs_ratio))
    mx, my, eh_mask = compute_lensing_map(w, h, cx, cy, rs, float(spin))
    warped = cv2.remap(frame_bgr, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    warped[eh_mask] = (4, 2, 8)
    cv2.circle(warped, (int(cx), int(cy)), int(rs) + 2, ring_bgr, 2, cv2.LINE_AA)
    return warped
