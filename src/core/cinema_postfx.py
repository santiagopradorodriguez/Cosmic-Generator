import math
# (C) Rebeldía Cósmica | Cosmic Generator V4.0 Ultra Pro
# Mastering Cinematográfico ACES Filmic, Relieve 3D Phong, Moiré Óptico y Motor de Transiciones Reales

import cv2
import numpy as np
import matplotlib.pyplot as plt

ART_PRESETS = {
    "liquid_oil_cinema": {
        "name": "Liquid Oil-Slick Cinema (Optica Fisica Real)",
        "description": "Preserva la iridiscencia real de peliculas delgadas, causticas refractivas y fase cuantica con ACES Filmic y halacion 16mm.",
        "acts": [
            {"name": "Act 1 - Subcritical Flow", "tint": None, "accent": (55, 235, 255), "tint_mix": 0.0, "contrast": 1.18, "bloom": 0.44, "halation": 0.34, "moire": 0.14, "relief": 0.65, "eclipse_mode": False},
            {"name": "Act 2 - Refractive Bifurcation", "tint": None, "accent": (255, 215, 45), "tint_mix": 0.0, "contrast": 1.24, "bloom": 0.50, "halation": 0.28, "moire": 0.22, "relief": 0.68, "eclipse_mode": False},
            {"name": "Act 3 - Chaotic Singularity", "tint": None, "accent": (245, 95, 225), "tint_mix": 0.0, "contrast": 1.32, "bloom": 0.60, "halation": 0.42, "moire": 0.16, "relief": 0.72, "eclipse_mode": False},
        ],
        "posterize_fps": 12,
        "grain": 0.06,
    },
    "chica_lunar_3_actos": {
        "name": "Chica Lunar (3 Actos: Magenta -> Cian -> Eclipse Negro)",
        "description": "Paleta monocromática por actos inspirada en If Not Now, Then When? + arte underground Rebeldía Cósmica.",
        "acts": [
            {
                "name": "Acto 1 - Encierro Ultravioleta",
                "tint": (195, 25, 235),       # Magenta neón / Violeta (BGR)
                "accent": (45, 230, 255),     # Amarillo ácido (BGR)
                "tint_mix": 0.60,
                "contrast": 1.20,
                "bloom": 0.48,
                "halation": 0.38,
                "moire": 0.28,
                "relief": 0.62,
                "eclipse_mode": False,
            },
            {
                "name": "Acto 2 - Líneas Tangentes Cian",
                "tint": (250, 195, 20),       # Cian eléctrico / Cobalto (BGR)
                "accent": (70, 50, 255),      # Rojo coral (BGR)
                "tint_mix": 0.66,
                "contrast": 1.24,
                "bloom": 0.52,
                "halation": 0.22,
                "moire": 0.40,
                "relief": 0.64,
                "eclipse_mode": False,
            },
            {
                "name": "Acto 3 - Vacío Negro y Eclipse",
                "tint": (245, 115, 185),      # Rim-light blanco-violeta (BGR)
                "accent": (75, 55, 255),      # Neón carmesí (BGR)
                "tint_mix": 0.72,
                "contrast": 1.42,
                "bloom": 0.68,
                "halation": 0.48,
                "moire": 0.22,
                "relief": 0.68,
                "eclipse_mode": True,
            },
        ],
        "posterize_fps": 12,
        "grain": 0.07,
    },
    "acid_moire_gizzard": {
        "name": "Acid Moiré 2D (Dr D Foothead / King Gizzard)",
        "description": "Lavado ácido limpio, ondas concéntricas intensas sobre toda la escena y cadencia indie 12fps.",
        "acts": [
            {
                "name": "Acid Moiré",
                "tint": (245, 185, 25),
                "accent": (210, 40, 240),
                "tint_mix": 0.65,
                "contrast": 1.28,
                "bloom": 0.38,
                "halation": 0.26,
                "moire": 0.48,
                "relief": 0.38,
                "eclipse_mode": False,
            }
        ],
        "posterize_fps": 12,
        "grain": 0.06,
    },
    "rebeldia_underground": {
        "name": "Rebeldía Underground (Tinta + Cósmico Naranja/Turquesa)",
        "description": "Paleta fiel a las tapas de Rebeldía Cósmica: alto contraste de tinta, grano 16mm y brillo cálido.",
        "acts": [
            {
                "name": "Underground Cósmico",
                "tint": (30, 125, 245),
                "accent": (220, 200, 30),
                "tint_mix": 0.42,
                "contrast": 1.30,
                "bloom": 0.42,
                "halation": 0.45,
                "moire": 0.20,
                "relief": 0.58,
                "eclipse_mode": False,
            }
        ],
        "posterize_fps": 12,
        "grain": 0.10,
    },
    "liquid_mercury_hq": {
        "name": "Mercurio Líquido HQ (Cine Limpio 3D)",
        "description": "Física con relieve especular 3D metálico, ACES Filmic puro y movimiento fluido sin posterización.",
        "acts": [
            {
                "name": "Mercurio 3D",
                "tint": None,
                "accent": (255, 220, 180),
                "tint_mix": 0.0,
                "contrast": 1.18,
                "bloom": 0.42,
                "halation": 0.18,
                "moire": 0.0,
                "relief": 0.85,
                "eclipse_mode": False,
            }
        ],
        "posterize_fps": 0,
        "grain": 0.04,
    },
    "black_midi_chaos": {
        "name": "Black Midi Chaos (Vértigo Cinético)",
        "description": "Alto contraste, fisheye agresivo con el bombo, aberración óptica marcada y líneas cortantes.",
        "acts": [
            {
                "name": "Chaos Vértigo",
                "tint": (245, 70, 80),
                "accent": (40, 240, 255),
                "tint_mix": 0.45,
                "contrast": 1.38,
                "bloom": 0.55,
                "halation": 0.35,
                "moire": 0.32,
                "relief": 0.72,
                "eclipse_mode": False,
            }
        ],
        "posterize_fps": 15,
        "grain": 0.09,
    },
}


def lerp_act_config(act_a: dict, act_b: dict, alpha: float) -> dict:
    """Interpolación suave (morphing de paleta) entre dos configuraciones de acto."""
    a = float(np.clip(alpha, 0.0, 1.0))
    if a <= 0.001:
        return dict(act_a)
    if a >= 0.999:
        return dict(act_b)

    out = dict(act_b)
    for k in ("tint_mix", "contrast", "bloom", "halation", "moire", "relief"):
        va = float(act_a.get(k, 0.0))
        vb = float(act_b.get(k, 0.0))
        out[k] = va * (1.0 - a) + vb * a

    ta, tb = act_a.get("tint"), act_b.get("tint")
    if ta is not None and tb is not None:
        out["tint"] = tuple(int(ta[c] * (1.0 - a) + tb[c] * a) for c in range(3))
    else:
        out["tint"] = tb if a > 0.5 else ta

    aa, ab = act_a.get("accent", (240, 120, 255)), act_b.get("accent", (240, 120, 255))
    out["accent"] = tuple(int(aa[c] * (1.0 - a) + ab[c] * a) for c in range(3))
    out["eclipse_mode"] = act_b.get("eclipse_mode", False) if a >= 0.5 else act_a.get("eclipse_mode", False)
    return out


class TransitionEngine:
    """
    Motor de transiciones cinematográficas entre escenas y actos:
    - cut: corte duro limpio
    - cross_dissolve: disolvencia suave
    - glitch_warp: distorsión horizontal RGB + onda audio-reactiva
    - beat_flash: fogonazo analógico cálido con halación en el punto medio
    - palette_morph: disolvencia sedosa con interpolación de paleta
    """

    @staticmethod
    def blend(
        frame_old: np.ndarray,
        frame_new: np.ndarray,
        progress: float,
        mode: str = "cross_dissolve",
        kick: float = 0.5,
        accent_bgr=(240, 120, 255),
    ) -> np.ndarray:
        p = float(np.clip(progress, 0.0, 1.0))
        if mode == "cut" or frame_old is None:
            return frame_new
        if frame_old.shape != frame_new.shape:
            frame_old = cv2.resize(frame_old, (frame_new.shape[1], frame_new.shape[0]))

        # Curva S (smoothstep) para transiciones sedosas
        s = p * p * (3.0 - 2.0 * p)

        if mode in ("cross_dissolve", "palette_morph"):
            # Equal-power optical cosine/sine crossfade with soft-knee rolloff (zero muddy mid-frame dip)
            a_old = float(math.cos(s * math.pi * 0.5))
            a_new = float(math.sin(s * math.pi * 0.5))
            fo = frame_old.astype(np.float32) / 255.0
            fn = frame_new.astype(np.float32) / 255.0
            comp = fo * a_old + fn * a_new
            peak = np.maximum(np.max(comp, axis=2, keepdims=True), 1e-6)
            comp = comp * (peak / (1.0 + np.maximum(peak - 0.88, 0.0) * 0.55) / peak)
            return np.clip(comp * 255.0, 0, 255).astype(np.uint8)

        if mode == "beat_flash":
            # Radial optical bloom flash peaking cleanly at cut midpoint (zero flat solid-color wash)
            h, w = frame_new.shape[:2]
            flash = float(math.sin(p * math.pi) ** 1.5) * (0.62 + kick * 0.42)
            a_old = float(math.cos(s * math.pi * 0.5))
            a_new = float(math.sin(s * math.pi * 0.5))
            base = frame_old.astype(np.float32) * a_old + frame_new.astype(np.float32) * a_new
            w8, h8 = max(16, w // 8), max(16, h // 8)
            yy8, xx8 = np.mgrid[0:h8, 0:w8].astype(np.float32)
            min8 = max(min(w8, h8) * 0.5, 1.0)
            rad2 = ((xx8 - w8 * 0.5) / min8) ** 2 + ((yy8 - h8 * 0.5) / min8) ** 2
            glow_env = cv2.resize(np.exp(-rad2 * 0.72), (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
            acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)
            flash_col = acc * 0.45 + 185.0
            comp = base + flash_col * (min(flash, 0.88) * (0.35 + 0.65 * glow_env))
            comp = comp / (1.0 + np.maximum(comp / 255.0 - 0.86, 0.0) * 0.58)
            return np.clip(comp, 0, 255).astype(np.uint8)

        if mode == "glitch_warp":
            h, w = frame_new.shape[:2]
            intensity = float(np.sin(p * np.pi)) * (0.6 + kick * 0.8)
            base = cv2.addWeighted(frame_old, 1.0 - s, frame_new, s, 0)
            out = base.copy()

            # Desplazar franjas horizontales y separar canales R/B
            bands = 14
            bh = max(4, h // bands)
            rng = np.random.RandomState(int(p * 1000) + 17)
            for b_idx in range(bands):
                y0 = b_idx * bh
                y1 = h if b_idx == bands - 1 else min(h, y0 + bh)
                if rng.rand() < 0.55 * intensity:
                    shift = int(rng.uniform(-w * 0.08, w * 0.08) * intensity)
                    src = frame_new if (rng.rand() < p) else frame_old
                    out[y0:y1] = np.roll(src[y0:y1], shift, axis=1)

            # RGB Split agresivo durante el pico de glitch
            rgb_shift = int(max(2, w * 0.015 * intensity))
            b_ch, g_ch, r_ch = cv2.split(out)
            r_ch = np.roll(r_ch, rgb_shift, axis=1)
            b_ch = np.roll(b_ch, -rgb_shift, axis=1)
            return cv2.merge((b_ch, g_ch, r_ch))

        if mode == "light_portal":
            # Luminous portal bloom sweep between major acts (inspired by The Harmony Codex)
            h, w = frame_new.shape[:2]
            z_old = 1.0 + s * 0.14
            z_new = 1.12 - s * 0.12
            m_old = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), 0.0, z_old)
            m_new = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), 0.0, z_new)
            fo = cv2.warpAffine(frame_old, m_old, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            fn = cv2.warpAffine(frame_new, m_new, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            a_old = float(math.cos(s * math.pi * 0.5))
            a_new = float(math.sin(s * math.pi * 0.5))
            # Soft radial white-accent flash peaking at s=0.5 (never harsh full-frame clipping)
            peak = float(math.sin(s * math.pi) ** 1.25)
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            rad2 = ((xx - w * 0.5) / max(w * 0.5, 1.0)) ** 2 + ((yy - h * 0.5) / max(h * 0.5, 1.0)) ** 2
            portal = np.exp(-rad2 * 1.15)[..., None] * peak
            # Horizontal anamorphic light sweep right at the drop peak!
            h_streak = np.exp(-(((yy - h * 0.5) / max(h * 0.045, 1.0)) ** 2))[..., None] * np.exp(-((xx - w * 0.5) / max(w * 0.48, 1.0)) ** 2)[..., None] * peak * 0.85
            acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)
            flash_col = acc * 0.45 + 195.0
            portal = np.clip(portal + h_streak, 0.0, 1.35)
            comp = fo.astype(np.float32) * a_old + fn.astype(np.float32) * a_new + portal * flash_col
            return np.clip(comp, 0, 255).astype(np.uint8)

        if mode == "additive_crossfade":
            # Smooth optical additive crossfade without mid-dissolve muddiness
            a_old = float(math.cos(s * math.pi * 0.5))
            a_new = float(math.sin(s * math.pi * 0.5))
            comp = frame_old.astype(np.float32) * a_old + frame_new.astype(np.float32) * a_new
            # Subtle highlight compression to avoid over-bright center
            comp = comp / (1.0 + np.maximum(comp / 255.0 - 0.88, 0.0) * 0.45)
            return np.clip(comp, 0, 255).astype(np.uint8)

        if mode == "camera_zoom_drift":
            # Organic cinema dolly-in dissolve (zero abrupt cut, gentle motion continuity)
            h, w = frame_new.shape[:2]
            z_old = 1.0 + s * 0.09
            z_new = 1.08 - s * 0.08
            m_old = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), s * 1.2, z_old)
            m_new = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), -(1.0 - s) * 1.2, z_new)
            fo = cv2.warpAffine(frame_old, m_old, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            fn = cv2.warpAffine(frame_new, m_new, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            a_old = float(math.cos(s * math.pi * 0.5))
            a_new = float(math.sin(s * math.pi * 0.5))
            comp = fo.astype(np.float32) * a_old + fn.astype(np.float32) * a_new
            comp = comp / (1.0 + np.maximum(comp / 255.0 - 0.88, 0.0) * 0.48)
            return np.clip(comp, 0, 255).astype(np.uint8)

        if mode == "metamorphic_morph":
            from core.auteur_fx import blend_metamorphic_match_cut
            return blend_metamorphic_match_cut(frame_old, frame_new, progress, accent_bgr=accent_bgr)

        if mode == "particle_dissolve":
            # Delicate celestial stardust dissolve (smooth radial base + pin-sharp star glitter, zero blotches)
            h, w = frame_new.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            rad = np.sqrt(((xx - w * 0.5) / max(w * 0.5, 1.0)) ** 2 + ((yy - h * 0.5) / max(h * 0.5, 1.0)) ** 2)
            rad_n = np.clip(rad / 1.42, 0.0, 1.0)
            # Smooth outward dissolve wave + crisp 1px stardust glints right along the transition front
            edge = 0.42
            mask = np.clip((s * (1.0 + edge) - rad_n) / edge, 0.0, 1.0)
            m3 = (mask * mask * (3.0 - 2.0 * mask))[..., None]
            a_old = np.cos(m3 * (math.pi * 0.5))
            a_new = np.sin(m3 * (math.pi * 0.5))
            # Fine pin-sharp star glints (only top 2% brightest random pixels along the active front)
            rng_d = np.random.RandomState(int(s * 1000) + 7)
            glint = (rng_d.uniform(0.0, 1.0, (h, w)) > 0.988).astype(np.float32)[..., None]
            front = (4.0 * m3 * (1.0 - m3))
            acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)
            comp = frame_old.astype(np.float32) * a_old + frame_new.astype(np.float32) * a_new + glint * front * (acc * 0.65 + 140.0)
            return np.clip(comp, 0, 255).astype(np.uint8)

        if mode == "cyber_slice":
            # Crisp 6-8 frame cyberpunk diagonal neon scanline slice transition
            h, w = frame_new.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            # Diagonal coordinate 0..1 across frame
            diag = (xx / max(w, 1)) * 0.82 + (yy / max(h, 1)) * 0.18
            # Quantize slightly into horizontal cyber bands for sleek motion offset
            band_id = (yy // max(8, h // 18)).astype(np.int32)
            jitter = ((band_id * 37) % 11 - 5) * 0.014
            edge = 0.06
            mask = np.clip((s * (1.0 + edge * 2.0) - (diag + jitter)) / edge, 0.0, 1.0)
            mask3 = (mask * mask * (3.0 - 2.0 * mask))[..., None]
            # Razor glowing neon laser line right at the cut frontier
            frontier = (4.0 * mask3 * (1.0 - mask3)) * (0.85 + kick * 0.55)
            acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)
            comp = frame_old.astype(np.float32) * (1.0 - mask3) + frame_new.astype(np.float32) * mask3 + frontier * (acc * 0.75 + 95.0)
            return np.clip(comp, 0, 255).astype(np.uint8)

        if mode == "liquid_dissolve":
            h, w = frame_new.shape[:2]
            gh, gw = max(16, h // 16), max(16, w // 16)
            rng = np.random.RandomState(4207)
            n_lo = rng.rand(gh, gw).astype(np.float32)
            n_hi = rng.rand(gh * 2, gw * 2).astype(np.float32)
            field = (
                cv2.resize(n_lo, (w, h), interpolation=cv2.INTER_CUBIC) * 0.65
                + cv2.resize(n_hi, (w, h), interpolation=cv2.INTER_CUBIC) * 0.35
            )
            field = cv2.GaussianBlur(field, (0, 0), 7.0)
            edge = 0.16
            mask = np.clip((s * (1.0 + edge) - field) / edge, 0.0, 1.0)
            mask = (mask * mask * (3.0 - 2.0 * mask))[..., None]
            rim = (4.0 * mask * (1.0 - mask)) * (0.45 + kick * 0.55)
            acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)
            comp = frame_old.astype(np.float32) * (1.0 - mask) + frame_new.astype(np.float32) * mask + rim * acc * 0.85
            return np.clip(comp, 0, 255).astype(np.uint8)

        if mode == "zoom_whip":
            h, w = frame_new.shape[:2]
            cx, cy = w * 0.5, h * 0.5
            bell = float(np.sin(p * np.pi) ** 1.3)
            z_old = 1.0 + p * 0.38
            z_new = 1.32 - s * 0.32
            rot = bell * 4.5 * (1.0 if p < 0.5 else -1.0)
            M1 = cv2.getRotationMatrix2D((cx, cy), rot, z_old)
            M2 = cv2.getRotationMatrix2D((cx, cy), -rot * 0.6, z_new)
            w_old = cv2.warpAffine(frame_old, M1, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            w_new = cv2.warpAffine(frame_new, M2, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            a_old = float(math.cos(s * math.pi * 0.5))
            a_new = float(math.sin(s * math.pi * 0.5))
            mixed = w_old.astype(np.float32) * a_old + w_new.astype(np.float32) * a_new
            if bell > 0.15:
                M_b = cv2.getRotationMatrix2D((cx, cy), 0.0, 1.0 + bell * 0.045)
                blur_tap = cv2.warpAffine(mixed, M_b, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
                mixed = mixed * 0.62 + blur_tap * 0.38
            mixed = mixed / (1.0 + np.maximum(mixed / 255.0 - 0.88, 0.0) * 0.48)
            return np.clip(mixed, 0, 255).astype(np.uint8)

        if mode == "luma_burn":
            burn = float(np.sin(p * np.pi) ** 1.45)
            base = cv2.addWeighted(frame_old, 1.0 - s, frame_new, s, 0).astype(np.float32) / 255.0
            warm = np.array([0.28, 0.58, 1.0], dtype=np.float32).reshape(1, 1, 3)
            acc_n = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3) / 255.0
            burn_col = warm * 0.55 + acc_n * 0.45
            luma = (0.114 * base[..., 0] + 0.587 * base[..., 1] + 0.299 * base[..., 2])[..., None]
            burned = base + burn_col * (burn * (0.45 + luma * 0.95) * (0.85 + kick * 0.35))
            burned = np.clip(burned / (1.0 + burned * 0.35), 0.0, 1.0)
            return (burned * 255.0).astype(np.uint8)

        return cv2.addWeighted(frame_old, 1.0 - s, frame_new, s, 0)


class ColormapLUTCache:
    """Convierte colormaps Matplotlib a LUT BGR de 256 entradas (corrige RGB->BGR)."""

    def __init__(self):
        self._cache = {}

    def apply(self, field_01: np.ndarray, cmap_name: str, gamma: float = 1.15) -> np.ndarray:
        if cmap_name not in self._cache:
            try:
                cmap = plt.get_cmap(cmap_name)
            except ValueError:
                cmap = plt.get_cmap("magma")
            rgb = (cmap(np.linspace(0.0, 1.0, 256))[:, :3] * 255.0).astype(np.uint8)
            bgr = rgb[:, ::-1].copy()
            self._cache[cmap_name] = bgr.reshape(256, 1, 3)

        lut = self._cache[cmap_name]
        clamped = np.clip(np.nan_to_num(field_01, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0)
        if abs(gamma - 1.0) > 1e-3:
            clamped = np.power(clamped, gamma)
        idx = (clamped * 255.0).astype(np.uint8)
        idx_3c = cv2.merge([idx, idx, idx])
        return cv2.LUT(idx_3c, lut)


class CinemaPostFX:
    """Pipeline cinematográfico V4.0 con mapas espaciales precalculados."""

    def __init__(self, width: int, height: int):
        self.w = int(width)
        self.h = int(height)
        self.min_dim = float(min(self.w, self.h))

        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.base_x = xx
        self.base_y = yy
        self.nx = (xx - self.w * 0.5) / (self.min_dim * 0.5)
        self.ny = (yy - self.h * 0.5) / (self.min_dim * 0.5)
        self.r = np.sqrt(self.nx * self.nx + self.ny * self.ny) + 1e-6
        self.theta = np.arctan2(self.ny, self.nx)

        self.vignette = np.clip(1.0 - 0.30 * (self.r ** 1.75), 0.32, 1.0)[..., None].astype(np.float32)
        self.feedback_buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        # Precomputed 24-frame 16mm film grain bank (~5x faster than per-frame np.random.normal!)
        _grng = np.random.RandomState(1337)
        self._grain_bank = [
            _grng.normal(0.0, 1.0, (self.h, self.w, 1)).astype(np.float32)
            for _ in range(12)
        ]
        self._grain_idx = 0
        # Soft radial atmospheric gradient (eliminates flat #000000 digital void)
        self._atmo_rad = np.exp(-(self.r * self.r) * 1.05)[..., None].astype(np.float32)

    @staticmethod
    def shade_heightfield_3d(
        field: np.ndarray,
        bgr_color_img: np.ndarray,
        light_angle: float = 0.7,
        strength: float = 0.60,
    ) -> np.ndarray:
        if strength <= 0.01:
            return bgr_color_img

        h, w = bgr_color_img.shape[:2]
        f = cv2.resize(field.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        f = cv2.GaussianBlur(f, (3, 3), 0)

        gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3) * 4.2
        gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3) * 4.2
        nz = np.ones_like(gx)
        inv_len = 1.0 / (np.sqrt(gx * gx + gy * gy + nz * nz) + 1e-6)
        nx = -gx * inv_len
        ny = -gy * inv_len
        nz = nz * inv_len

        lx = float(np.cos(light_angle) * 0.62)
        ly = float(np.sin(light_angle) * 0.62)
        lz = 0.78
        diffuse = np.clip(nx * lx + ny * ly + nz * lz, 0.14, 1.0)

        hx, hy, hz = lx, ly, lz + 1.0
        hlen = np.sqrt(hx * hx + hy * hy + hz * hz)
        ndoth = np.clip((nx * hx + ny * hy + nz * hz) / hlen, 0.0, 1.0)
        spec = np.power(ndoth, 30.0)
        fresnel = np.power(1.0 - np.clip(nz, 0.0, 1.0), 2.2)

        base = bgr_color_img.astype(np.float32) / 255.0
        lit = (
            base * ((1.0 - strength) + strength * (diffuse[..., None] * 1.15))
            + (spec[..., None] * 0.65 * strength)
            + (base * fresnel[..., None] * 0.45 * strength)
        )
        return np.clip(lit * 255.0, 0, 255).astype(np.uint8)

    def render_moire_tunnel(
        self,
        t: float,
        kick: float,
        harm: float,
        beat_phase: float,
        act_idx: int = 0,
        palette_key: str = None,
        palette_bgr: dict = None,
    ) -> np.ndarray:
        """Fast 3D optical perspective moire tunnel (u=theta, v=1/r) natively respecting locked palettes & 9:16."""
        # Native HD resolution -> zero pixelation / jagged rings
        nx_h = self.nx
        ny_h = self.ny

        ox = float(np.sin(t * 0.42) * 0.14)
        oy = float(np.cos(t * 0.33) * 0.10)
        dx = nx_h - ox
        dy = ny_h - oy
        r = np.sqrt(dx * dx + dy * dy) + 0.08
        th = np.arctan2(dy, dx)

        inv_r = 1.0 / r
        twist = th + 0.46 * np.sin(inv_r * 0.55 - t * 0.95) + t * 0.24

        f1 = np.sin(inv_r * (3.4 + harm * 1.5) - t * 4.6 - beat_phase * 2.2)
        f2 = np.cos(twist * 6.0 + np.sin(inv_r * 1.45 - t * 2.1) * (1.35 + kick * 1.25))
        f3 = np.sin(r * (14.5 + harm * 6.0) - t * 3.8 + np.cos(twist * 3.0))
        field = np.clip(0.46 * (0.5 + 0.5 * f1 * f2) + 0.34 * (0.5 + 0.5 * f3) + 0.20 * (0.5 + 0.5 * f1), 0.0, 1.0)
        wave_split = 0.5 + 0.5 * np.sin(twist * 3.0 - inv_r * 0.8 + t * 1.1)

        depth_fog = np.clip((r - 0.10) / 0.36, 0.0, 1.0)
        depth_fog = depth_fog * depth_fog * (3.0 - 2.0 * depth_fog)

        if isinstance(palette_bgr, dict):
            # Strict cohesive locked-palette rendering (zero rainbow mud!)
            c_bg = np.array(palette_bgr.get("base_bg", (12, 4, 8)), dtype=np.float32).reshape(1, 1, 3) / 255.0
            c_sec = np.array(palette_bgr.get("secondary", (191, 44, 123)), dtype=np.float32).reshape(1, 1, 3) / 255.0
            c_pri = np.array(palette_bgr.get("primary", (255, 240, 0)), dtype=np.float32).reshape(1, 1, 3) / 255.0
            c_acc = np.array(palette_bgr.get("accent", (158, 30, 255)), dtype=np.float32).reshape(1, 1, 3) / 255.0
            c_hot = np.array([0.98, 0.96, 1.0], dtype=np.float32).reshape(1, 1, 3)

            # V3 Razor-Sharp Optical Interference Fringes (eliminates soft blurry wash!)
            aa_damp = np.clip((r - 0.12) / 0.28, 0.0, 1.0)
            ring_fringe = np.power(np.abs(np.cos(inv_r * (3.6 + harm * 1.0) - t * 4.4 - beat_phase * 2.0)), 8.0) * aa_damp
            radial_spoke = np.power(np.abs(np.cos(twist * 6.0 + np.sin(inv_r * 1.1 - t * 1.6) * 0.85)), 7.0) * aa_damp
            interference = np.clip(ring_fringe * 0.85 + radial_spoke * 0.65 + np.power(field, 3.6) * 0.55, 0.0, 1.35)

            mix_col = c_pri * (1.0 - wave_split[..., None]) + c_acc * wave_split[..., None]
            body = c_bg * 0.70 + c_sec * (np.power(field, 2.2)[..., None] * 0.30) + mix_col * (interference[..., None] * (0.92 + kick * 0.52))
            crest = np.power(ring_fringe * (0.5 + radial_spoke), 1.4)[..., None] * c_hot * (0.72 + kick * 0.45)
            img = (body + crest) * depth_fog[..., None]
            core = np.exp(-(((r - 0.08) / 0.11) ** 2))[..., None] * (0.55 + kick * 0.50)
            img = img + core * (c_pri * 0.45 + c_acc * 0.35 + c_hot * 0.50)
        else:
            opd = field * 2.4 + inv_r * 0.32 + t * 0.35
            b_ch = 0.5 + 0.5 * np.cos(6.28318 * (opd + 0.00 + act_idx * 0.18))
            g_ch = 0.5 + 0.5 * np.cos(6.28318 * (opd + 0.27 + act_idx * 0.14))
            r_ch = 0.5 + 0.5 * np.cos(6.28318 * (opd + 0.58 + act_idx * 0.10))
            irid = np.stack([b_ch, g_ch, r_ch], axis=-1).astype(np.float32)
            if palette_key:
                try:
                    from core.physics_optics import CURATED_PALETTES
                    pal = CURATED_PALETTES.get(palette_key)
                    if pal:
                        mid = np.array(pal["mid"], dtype=np.float32).reshape(1, 1, 3) / 255.0
                        hi = np.array(pal["highlight"], dtype=np.float32).reshape(1, 1, 3) / 255.0
                        irid = irid * 0.55 + (mid * (1.0 - field[..., None]) + hi * field[..., None]) * 0.65
                except Exception:
                    pass
            ridge_glow = np.power(field, 2.2) * (0.75 + kick * 0.65)
            img = irid * (depth_fog * (0.25 + 0.95 * ridge_glow))[..., None]
            core = np.exp(-(((r - 0.08) / 0.14) ** 2))[..., None] * (0.35 + kick * 0.45)
            img = img + core * (0.55 + 0.45 * irid)

        return np.clip(img * 255.0, 0, 255).astype(np.uint8)

    def render_tangent_lines_and_eclipse(
        self,
        canvas: np.ndarray,
        t: float,
        act_idx: int,
        kick: float,
        harm: float,
        vocal: float,
        beat_phase: float,
        show_tesseract: bool = False,
        phenomenon_type: str = None,
        accent_bgr: tuple = (235, 90, 245),
        strength: float = 1.0,
        event_progress: float = 0.5,
    ) -> np.ndarray:
        """Delegates procedural phenomena to shader-grade OpticalPhenomenaFX (V7)."""
        if not hasattr(self, "_phenomena_fx"):
            from core.phenomena_fx import OpticalPhenomenaFX
            self._phenomena_fx = OpticalPhenomenaFX(self.w, self.h)
        pfx = self._phenomena_fx

        kind = phenomenon_type
        if kind is None:
            if show_tesseract:
                kind = "tesseract"
            elif act_idx == 0:
                kind = "eclipse"
            elif act_idx == 1:
                kind = "tangent_lines"
            else:
                kind = "eclipse_ring"

        if kind == "eclipse":
            return pfx.render_gravitational_eclipse(canvas, t, kick=kick, bass=harm, accent_bgr=accent_bgr, strength=strength)
        if kind == "tangent_lines":
            return pfx.render_plasma_tangent_ribbons(canvas, t, kick=kick, harm=harm, vocal=vocal, accent_bgr=accent_bgr, strength=strength)
        if kind == "eclipse_ring":
            return pfx.render_volumetric_corona_ring(canvas, t, kick=kick, harm=harm, accent_bgr=accent_bgr, strength=strength)
        if kind == "tesseract":
            return pfx.render_4d_tesseract(canvas, t, kick=kick, harm=harm, other=harm, accent_bgr=accent_bgr, strength=strength)
        if kind == "shockwave_burst":
            return pfx.render_shockwave_burst(canvas, t, progress=event_progress, kick=kick, accent_bgr=accent_bgr, strength=strength)
        if kind == "anamorphic_flare":
            return pfx.render_anamorphic_flare(canvas, t, kick=kick, accent_bgr=accent_bgr, strength=strength)
        return canvas

    @staticmethod
    def aces_filmic(img_float: np.ndarray) -> np.ndarray:
        # Refined ACES Narkowicz filmic tone curve with gentle chroma-preserving highlight rolloff
        a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
        x = np.maximum(img_float, 0.0)
        mapped = (x * (a * x + b)) / (x * (c * x + d) + e)
        # Preserve neon chromatic richness in upper midtones while gently rolling intense highlights to silk
        luma = (0.114 * mapped[..., 0] + 0.587 * mapped[..., 1] + 0.299 * mapped[..., 2])[..., None]
        hi_desat = np.clip((luma - 0.82) / 0.24, 0.0, 0.28)
        mapped = mapped * (1.0 - hi_desat) + luma * hi_desat
        return np.clip(mapped, 0.0, 1.0)

    def apply_moire_wash(self, img_f: np.ndarray, t: float, beat_phase: float, intensity: float) -> np.ndarray:
        if intensity <= 0.01:
            return img_f
        freq = 24.0 + np.sin(t * 0.65) * 5.0
        w1 = 0.5 + 0.5 * np.sin(self.r * freq - t * 4.2 - beat_phase * 2.2)
        w2 = 0.5 + 0.5 * np.sin((self.r + 0.07 * np.sin(self.theta * 3.0 + t)) * (freq * 1.13) - t * 3.1)
        moire = (w1 * 0.6 + w2 * 0.4)[..., None]
        return img_f * (1.0 - intensity * 0.42 + intensity * 0.62 * moire)

    def fisheye_kick_warp(self, img: np.ndarray, kick_strength: float) -> np.ndarray:
        if kick_strength <= 0.08:
            return img
        k = -0.11 * min(kick_strength, 1.0)
        scale = 1.0 + k * (self.r * self.r)
        mx = (self.w * 0.5 + self.nx * scale * (self.min_dim * 0.5)).astype(np.float32)
        my = (self.h * 0.5 + self.ny * scale * (self.min_dim * 0.5)).astype(np.float32)
        return cv2.remap(img, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    def radial_chromatic_aberration(self, img: np.ndarray, strength: float) -> np.ndarray:
        if strength <= 0.10:
            return img
        # Edge-weighted r^2 radial dispersion keeps hero center 100% tack-sharp while adding cinema glass edge fringe
        s = float(min(strength, 1.5)) * 0.0028
        r_weight = np.minimum(self.r * self.r, 2.4)
        dx = self.nx * r_weight * self.min_dim * s
        dy = self.ny * r_weight * self.min_dim * s
        b, g, r = cv2.split(img)
        r_out = cv2.remap(r, (self.base_x + dx).astype(np.float32), (self.base_y + dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        b_out = cv2.remap(b, (self.base_x - dx).astype(np.float32), (self.base_y - dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return cv2.merge((b_out, g, r_out))

    def smooth_hdr_feedback(self, bgr_frame: np.ndarray, decay: float = 0.35, zoom: float = 1.006) -> np.ndarray:
        if decay <= 0.01:
            self.feedback_buf = bgr_frame.astype(np.float32)
            return bgr_frame
        curr = bgr_frame.astype(np.float32)
        M = cv2.getRotationMatrix2D((self.w * 0.5, self.h * 0.5), 0.0, zoom)
        prev_z = cv2.warpAffine(self.feedback_buf, M, (self.w, self.h), borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
        blended = np.maximum(curr, prev_z * decay)
        self.feedback_buf = blended
        return np.clip(blended, 0, 255).astype(np.uint8)



    def apply_psychedelic_liquid_layer(
        self,
        frame_bgr: np.ndarray,
        t: float,
        other: float = 0.5,
        snare_hit: float = 0.0,
        kick_hit: float = 0.0,
        latent_z: tuple = (0.0, 0.0, 0.0),
        palette_bgr: dict = None,
        strength: float = 0.45,
    ) -> np.ndarray:
        """
        Controlled Palette-Locked Liquid Psychedelia (ZERO muddy rainbow!):
          1. Gentle liquid spiral optical echo driven by `other` (guitars/synths) + `latent_z3`
             with highlights tinted strictly between primary & accent palette hues
          2. Subtle organic liquid heat-refraction swirl on peak psychedelic swells
          3. Crisp brief radial RGB prismatic dispersion strictly on `snare_hit` impacts!
        """
        if not hasattr(self, "_psych_buf"):
            self._psych_buf = np.zeros((self.h, self.w, 3), dtype=np.float32)

        eff_str = float(np.clip(strength * (0.35 + other * 0.70 + abs(float(latent_z[2])) * 0.35), 0.0, 0.85))
        if eff_str <= 0.04 and snare_hit < 0.35:
            self._psych_buf *= 0.72
            return frame_bgr

        f_cur = frame_bgr.astype(np.float32)
        pri = np.array((palette_bgr or {}).get("primary", (255, 240, 0)), dtype=np.float32).reshape(1, 1, 3) / 255.0
        acc = np.array((palette_bgr or {}).get("accent", (158, 30, 255)), dtype=np.float32).reshape(1, 1, 3) / 255.0

        # 1. Spiral zoom-rotational liquid echo on luminous highlights only (keeps dark shadows velvet!)
        rot_deg = (0.85 + other * 1.45) * (1.0 if float(latent_z[0]) >= 0 else -1.0)
        zoom_e = 1.016 + kick_hit * 0.018 + other * 0.010
        M = cv2.getRotationMatrix2D((self.w * 0.5, self.h * 0.5), rot_deg, zoom_e)
        prev_rot = cv2.warpAffine(self._psych_buf, M, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

        # Shift trail tint gently between primary & accent across time (strictly locked to song palette!)
        ph = 0.5 + 0.5 * math.sin(t * 0.85 + float(latent_z[1]) * 1.8)
        tint_trail = pri * (1.0 - ph) + acc * ph
        bright_only = np.maximum(f_cur - 72.0, 0.0)
        decay = 0.56 + eff_str * 0.24
        self._psych_buf = np.clip(prev_rot * decay + bright_only * (0.48 * eff_str) * (0.55 + 0.65 * tint_trail), 0.0, 220.0)

        out = f_cur + self._psych_buf * (0.34 + eff_str * 0.28)

        # 2. Subtle organic liquid lens refraction ripple when guitars/other swell (> 0.62)
        if other > 0.62 and eff_str > 0.25:
            amp = (other - 0.58) * eff_str * 6.5
            # Evaluate smooth low-frequency displacement at 1/8 res for ultra-fast silky warp!
            w8, h8 = max(16, self.w // 8), max(16, self.h // 8)
            yy8, xx8 = np.mgrid[0:h8, 0:w8].astype(np.float32)
            dx8 = np.sin(yy8 * 0.22 + t * 2.4 + float(latent_z[2]) * 2.0) * amp
            dy8 = np.cos(xx8 * 0.18 - t * 2.0 + float(latent_z[0]) * 2.0) * amp
            dx_full = cv2.resize(dx8, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
            dy_full = cv2.resize(dy8, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
            mx = np.clip(self.base_x + dx_full, 0, self.w - 1).astype(np.float32)
            my = np.clip(self.base_y + dy_full, 0, self.h - 1).astype(np.float32)
            out = cv2.remap(out, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

        # 3. Crisp brief prismatic RGB dispersion ONLY on strong SNARE hits!
        if snare_hit > 0.42:
            sh_px = max(2, int(round((snare_hit - 0.35) * 9.5)))
            disp = out.copy()
            if self.w > sh_px * 2:
                disp[:, sh_px:, 2] = out[:, :-sh_px, 2]   # Red/magenta shifts right
                disp[:, :-sh_px, 0] = out[:, sh_px:, 0]   # Blue/cyan shifts left
            out = out * 0.42 + disp * 0.58

        # Soft highlight rolloff so liquid glow stays rich & saturated
        out_n = out / 255.0
        out_n = out_n / (1.0 + np.maximum(out_n - 0.88, 0.0) * 0.55)
        return np.clip(out_n * 255.0, 0, 255).astype(np.uint8)

    def apply_anamorphic_streak(self, frame_bgr: np.ndarray, strength: float, accent_bgr: tuple) -> np.ndarray:
        """Subtle horizontal cinema anamorphic lens flare triggered only on strong drops/peaks."""
        if strength <= 0.04:
            return frame_bgr
        w8, h8 = max(16, self.w // 8), max(16, self.h // 8)
        small = cv2.resize(frame_bgr, (w8, h8), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        bright = np.maximum(small - 0.72, 0.0)
        # Wide horizontal blur, tight vertical blur -> authentic anamorphic streak!
        streak = cv2.GaussianBlur(bright, (0, 0), sigmaX=max(8.0, w8 * 0.14), sigmaY=1.2)
        acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3) / 255.0
        tint = acc * 0.45 + 0.65
        streak_full = cv2.resize(streak * tint, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        out = frame_bgr.astype(np.float32) + streak_full * (255.0 * float(strength) * 0.65)
        return np.clip(out, 0, 255).astype(np.uint8)

    def master_grade(
        self,
        bgr_frame: np.ndarray,
        t: float,
        kick: float,
        harm: float,
        beat_phase: float,
        act_cfg: dict,
        grain: float = 0.025,
        fisheye_kick: float = 0.0,
        moire_scale: float = 1.0,
        preserve_optical_color: bool = False,
        ca_strength: float = 0.0,
        bloom_scale: float = 0.72,
        atmosphere_glow: float = 0.0,
        base_bg_bgr: tuple = None,
        secondary_bgr: tuple = None,
        snare_hit: float = 0.0,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        vocals: float = 0.0,
        anamorphic_bloom: float = 0.0,
    ) -> np.ndarray:
        frame = self.fisheye_kick_warp(bgr_frame, kick * fisheye_kick)
        img_f = frame.astype(np.float32) / 255.0

        tint = act_cfg.get("tint")
        tint_mix = float(act_cfg.get("tint_mix", 0.6))
        if (not preserve_optical_color) and tint is not None and tint_mix > 0.0:
            luma = (0.114 * img_f[..., 0] + 0.587 * img_f[..., 1] + 0.299 * img_f[..., 2])[..., None]
            tint_vec = np.array(tint, dtype=np.float32).reshape(1, 1, 3) / 255.0
            if act_cfg.get("eclipse_mode", False):
                edges = cv2.Canny(frame, 65, 165).astype(np.float32)[..., None] / 255.0
                edges = cv2.GaussianBlur(edges, (3, 3), 0)[..., None]
                dark_base = img_f * 0.45 + (np.power(luma, 1.55) * tint_vec * 0.85) * 0.55
                img_f = dark_base + edges * (tint_vec * 1.25 + 0.35)
            else:
                washed = luma * tint_vec * 1.38
                img_f = img_f * (1.0 - tint_mix) + washed * tint_mix

        moire_amt = float(act_cfg.get("moire", 0.0)) * moire_scale
        if moire_amt > 0.01:
            img_f = self.apply_moire_wash(img_f, t, beat_phase, moire_amt)

        sn_h = float(np.clip(snare_hit, 0.0, 1.0))
        dr_h = float(np.clip(drums_hit, 0.0, 1.0))
        bloom_amt = float(act_cfg.get("bloom", 0.35)) * float(bloom_scale) * (0.55 + kick * 0.42 + dr_h * 0.22 + vocals * 0.14)
        if bloom_amt > 0.02:
            # Smooth soft-knee bloom extraction + instrument-reactive horizontal anamorphic wing
            excess = np.maximum(img_f - 0.66, 0.0)
            bright = (excess * excess) / (excess + 0.14)
            w4, h4 = max(self.w // 4, 2), max(self.h // 4, 2)
            w8, h8 = max(self.w // 8, 2), max(self.h // 8, 2)
            b_small4 = cv2.resize(bright, (w4, h4), interpolation=cv2.INTER_AREA)
            b1 = cv2.GaussianBlur(b_small4, (0, 0), 3.5)
            b2 = cv2.GaussianBlur(cv2.resize(b1, (w8, h8), interpolation=cv2.INTER_AREA), (0, 0), 7.5)
            glow = cv2.resize(b1, (self.w, self.h)) * 0.55 + cv2.resize(b2, (self.w, self.h)) * 0.75
            ana_gain = float(anamorphic_bloom) + max(sn_h, dr_h * 0.75) * 0.38
            if ana_gain > 0.06:
                b_ana = cv2.GaussianBlur(cv2.resize(b_small4, (w8, h8), interpolation=cv2.INTER_AREA), (0, 0), sigmaX=max(6.0, w8 * 0.12), sigmaY=1.2)
                glow = glow + cv2.resize(b_ana, (self.w, self.h), interpolation=cv2.INTER_LINEAR) * min(0.55, ana_gain)
            hal = float(act_cfg.get("halation", 0.25))
            glow[..., 2] *= (1.0 + hal * 0.65)
            img_f = img_f + glow * bloom_amt

        contrast = float(act_cfg.get("contrast", 1.18))
        img_f = np.maximum((img_f - 0.5) * contrast + 0.5, 0.0)
        img_f = self.aces_filmic(img_f * (1.08 + harm * 0.14 + float(bass_punch) * 0.05)) * self.vignette

        if atmosphere_glow > 0.005:
            bg_v = np.array(base_bg_bgr if base_bg_bgr is not None else (14, 5, 6), dtype=np.float32).reshape(1, 1, 3) / 255.0
            sec_v = np.array(secondary_bgr if secondary_bgr is not None else (105, 50, 74), dtype=np.float32).reshape(1, 1, 3) / 255.0
            atmo_bed = bg_v * 0.65 + self._atmo_rad * sec_v * (0.15 * float(atmosphere_glow) * (0.85 + harm * 0.25))
            img_f = np.clip(img_f + atmo_bed * (1.0 - np.clip(img_f * 1.8, 0.0, 1.0)), 0.0, 1.0)

        if grain > 0.005:
            g_tex = self._grain_bank[self._grain_idx % len(self._grain_bank)]
            self._grain_idx += 1
            luma_g = (0.114 * img_f[..., 0] + 0.587 * img_f[..., 1] + 0.299 * img_f[..., 2])[..., None]
            g_mask = 1.0 - 0.45 * np.clip(luma_g, 0.0, 1.0)
            img_f = np.clip(img_f + g_tex * (grain * 0.28) * g_mask, 0.0, 1.0)

        out = (img_f * 255.0).astype(np.uint8)
        eff_ca = float(ca_strength) * (0.70 + kick * 0.45) + (sn_h * 0.26 if sn_h > 0.45 else 0.0)
        if eff_ca > 0.08:
            out = self.radial_chromatic_aberration(out, strength=eff_ca)
        return out
