# (C) Rebeldia Cosmica | Cosmic-Generator V2 Commercial
# Locked Art-Direction Palette System + Automatic Cover-Art Color Extractor

import os
import cv2
import numpy as np


def hex_to_bgr(hex_str: str) -> tuple:
    s = str(hex_str or "#FFFFFF").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    r = int(s[0:2], 16)
    g = int(s[2:4], 16)
    b = int(s[4:6], 16)
    return (b, g, r)


def hex_to_rgb(hex_str: str) -> tuple:
    b, g, r = hex_to_bgr(hex_str)
    return (r, g, b)


def bgr_to_hex(bgr: tuple) -> str:
    b, g, r = [int(np.clip(round(v), 0, 255)) for v in bgr]
    return f"#{r:02X}{g:02X}{b:02X}"


def _scale_saturation_bgr(bgr: tuple, sat_mul: float, val_mul: float = 1.0) -> tuple:
    arr = np.uint8([[list(bgr)]])
    hsv = cv2.cvtColor(arr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[0, 0, 1] = np.clip(hsv[0, 0, 1] * sat_mul, 0, 255)
    hsv[0, 0, 2] = np.clip(hsv[0, 0, 2] * val_mul, 0, 255)
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)[0, 0]
    return (int(out[0]), int(out[1]), int(out[2]))


def _lerp_bgr(c1: tuple, c2: tuple, a: float) -> tuple:
    a = float(np.clip(a, 0.0, 1.0))
    return tuple(int(np.clip(round(c1[i] * (1.0 - a) + c2[i] * a), 0, 255)) for i in range(3))


# 4 Curated Commercial V2 Presets (locked palettes + approved physics engines)
COMMERCIAL_PRESETS = {
        "cyberpunk_neon": {
        "display_name": "Cyberpunk Neon (Cian Electrico + Magenta Neon + Violeta)",
        "description": "Colores vivos y neones limpios (cian electrico, magenta/fucsia neon, violeta ultravioleta) con alto brillo controlado.",
        "palette": {
            "base_bg": "#060412",
            "primary": "#00F0FF",
            "secondary": "#7B2CBF",
            "accent": "#FF1E9E",
            "text_color": "#F5F7FF",
        },
        "typography": {
            "style": "editorial_drift",
            "font": "geometric_bold",
            "tracking": 0.14,
            "case": "upper",
            "position": "lower_third",
        },
        "allowed_engines": [
            "LIGHT_GATE_TUNNEL", "SPACETIME_FABRIC", "GS", "KS", "MOIRE_TUNNEL", "LENIA",
            "QUANTUM_ORBITALS", "MIRROR_FEEDBACK_CHAMBER", "CHLADNI_CYMATICS",
            "CLIFFORD", "IFS", "EVENT_HORIZON_REFLECTION", "CURL_SPIRITS", "DEEP_SPACE_WARP",
        ],
        "postfx": {
            "film_grain": 0.035,
            "vignette": 0.28,
            "bloom_strength": 0.56,
            "atmosphere_glow": 0.14,
            "chromatic_aberration": 0.18,
            "neon_vibrancy": 1.35,
        },
    },
    "acid_synth_neon": {
        "display_name": "Acid Synth Neon (Fucsia + Cian + Violeta Electrico)",
        "description": "Neones intensos de sintetizador y club nocturno con contraste limpio y estelas vivas.",
        "palette": {
            "base_bg": "#050610",
            "primary": "#00E5FF",
            "secondary": "#5E17EB",
            "accent": "#FF2A85",
            "text_color": "#F2F8FF",
        },
        "typography": {
            "style": "editorial_drift",
            "font": "geometric_bold",
            "tracking": 0.13,
            "case": "upper",
            "position": "lower_third",
        },
        "allowed_engines": [
            "LIGHT_GATE_TUNNEL", "MOIRE_TUNNEL", "KS", "GS", "LENIA",
            "MIRROR_FEEDBACK_CHAMBER", "SPACETIME_FABRIC", "CLIFFORD", "IFS", "QUANTUM_ORBITALS", "CHLADNI_CYMATICS",
        ],
        "postfx": {
            "film_grain": 0.032,
            "vignette": 0.26,
            "bloom_strength": 0.58,
            "atmosphere_glow": 0.12,
            "chromatic_aberration": 0.22,
            "neon_vibrancy": 1.42,
        },
    },
    "lunar_physics": {
        "display_name": "Lunar Physics (Cosmico / Psicodelico Elegante)",
        "description": "Paleta nocturna lunar (indigo profundo, azul hielo, violeta astral, acento orquidea) con fisica matematica nitida.",
        "palette": {
            "base_bg": "#05040C",
            "primary": "#6A99BF",
            "secondary": "#533B79",
            "accent": "#C73ECA",
            "text_color": "#EAE6F0",
        },
        "typography": {
            "style": "editorial_drift",
            "font": "editorial_clean",
            "tracking": 0.14,
            "case": "upper",
            "position": "lower_third",
        },
        "allowed_engines": [
            "LIGHT_GATE_TUNNEL", "MIRROR_FEEDBACK_CHAMBER", "EVENT_HORIZON_REFLECTION",
            "SPACETIME_FABRIC", "GS", "KS", "LENIA", "MOIRE_TUNNEL",
            "CHLADNI_CYMATICS", "QUANTUM_ORBITALS", "CLIFFORD", "IFS",
        ],
        "postfx": {
            "film_grain": 0.036,
            "vignette": 0.34,
            "bloom_strength": 0.40,
            "atmosphere_glow": 0.14,
            "chromatic_aberration": 0.0,
        },
    },
    "obsidian_minimal": {
        "display_name": "Obsidian Minimal (Minimalista Oscuro / Indie / Ambient)",
        "description": "Alto contraste grafito profundo, plata fria y acento hielo tenue. Ultra sobrio para indie, ambient y techno.",
        "palette": {
            "base_bg": "#090A0E",
            "primary": "#C8D1DC",
            "secondary": "#3D4B5E",
            "accent": "#7AB8FF",
            "text_color": "#F0F2F6",
        },
        "typography": {
            "style": "editorial_drift",
            "font": "editorial_light",
            "tracking": 0.18,
            "case": "upper",
            "position": "lower_third",
        },
        "allowed_engines": [
            "CHLADNI_CYMATICS", "SPACETIME_FABRIC", "CONSTELLATION_WEB",
            "CURL_SPIRITS", "QUANTUM_ORBITALS", "DEEP_SPACE_WARP",
        ],
        "postfx": {
            "film_grain": 0.045,
            "vignette": 0.38,
            "bloom_strength": 0.34,
            "atmosphere_glow": 0.14,
            "chromatic_aberration": 0.0,
        },
    },
    "kinetic_pulse": {
        "display_name": "Kinetic Pulse (Electronica / Synthwave Elegante)",
        "description": "Geometria reactiva precisa en azul noche, cian limpio y acento magenta controlado sin saturacion arcoiris.",
        "palette": {
            "base_bg": "#060813",
            "primary": "#56C7E8",
            "secondary": "#3B288A",
            "accent": "#E83E8C",
            "text_color": "#EDF2FA",
        },
        "typography": {
            "style": "editorial_drift",
            "font": "geometric_bold",
            "tracking": 0.14,
            "case": "upper",
            "position": "center",
        },
        "allowed_engines": [
            "SPACETIME_FABRIC", "MOIRE_TUNNEL", "KS", "GS", "DEEP_SPACE_WARP", "CHLADNI_CYMATICS",
            "CLIFFORD", "IFS", "QUANTUM_ORBITALS", "CURL_SPIRITS",
        ],
        "postfx": {
            "film_grain": 0.042,
            "vignette": 0.30,
            "bloom_strength": 0.44,
            "atmosphere_glow": 0.16,
            "chromatic_aberration": 0.0,
        },
    },
    "analog_prog": {
        "display_name": "Analog Prog (Rock / Progresivo 70s Cinematografico)",
        "description": "Estetica analogica 16mm con negros calidos, oro envejecido, terracota y tipografia serif editorial.",
        "palette": {
            "base_bg": "#0E0907",
            "primary": "#D9A86C",
            "secondary": "#6B3C2E",
            "accent": "#D95D39",
            "text_color": "#F3EADF",
        },
        "typography": {
            "style": "editorial_serif",
            "font": "editorial_serif",
            "tracking": 0.12,
            "case": "upper",
            "position": "lower_third",
        },
        "allowed_engines": [
            "SPACETIME_FABRIC", "GS", "KS", "LENIA", "MOIRE_TUNNEL", "CHLADNI_CYMATICS",
            "CLIFFORD", "IFS", "QUANTUM_ORBITALS", "CURL_SPIRITS", "CONSTELLATION_WEB",
        ],
        "postfx": {
            "film_grain": 0.058,
            "vignette": 0.38,
            "bloom_strength": 0.38,
            "atmosphere_glow": 0.20,
            "chromatic_aberration": 0.0,
        },
    },
    "solar_emerald": {
        "display_name": "Solar Emerald (Verde Neon + Oro Solar — Sol Soledad)",
        "description": "Paleta sinestesica verde esmeralda y fosforo neon con destellos dorados solares sobre obsidiana profunda (cero violeta).",
        "palette": {
            "base_bg": "#030804",
            "primary": "#2EE86C",
            "secondary": "#0C6639",
            "accent": "#F4C430",
            "text_color": "#F0FFF4",
        },
        "typography": {
            "style": "editorial_drift",
            "font": "geometric_bold",
            "tracking": 0.12,
            "case": "upper",
            "position": "center",
        },
        "allowed_engines": [
            "GS", "LENIA", "CHLADNI_CYMATICS", "OPTICS_CAUSTICS", "OPTICS_OIL_SLICK",
            "SPACETIME_FABRIC", "CURL_SPIRITS", "WAVE", "SYNAPTIC_ORIGAMI", "CONSTELLATION_WEB",
            "LIGHT_GATE_TUNNEL", "PRISMATIC_CRYSTAL_CAUSTICS", "CLIFFORD", "IFS",
        ],
        "postfx": {
            "film_grain": 0.032,
            "vignette": 0.28,
            "bloom_strength": 0.54,
            "atmosphere_glow": 0.16,
            "chromatic_aberration": 0.08,
            "neon_vibrancy": 1.38,
        },
    },
    "solar_twilight": {
        "display_name": "Solar Twilight (Ocaso Dorado + Carmesi — Sol que se va)",
        "description": "Atardecer progresivo calido en oro ambar, carmesi crepuscular y azul horizonte sobre negro organico.",
        "palette": {
            "base_bg": "#0A0505",
            "primary": "#FFB03B",
            "secondary": "#B83B2E",
            "accent": "#3B7EA1",
            "text_color": "#FFF6EA",
        },
        "typography": {
            "style": "editorial_serif",
            "font": "editorial_serif",
            "tracking": 0.11,
            "case": "upper",
            "position": "center",
        },
        "allowed_engines": [
            "OPTICS_OIL_SLICK", "SYNAPTIC_ORIGAMI", "PRISMATIC_CRYSTAL_CAUSTICS", "WAVE",
            "SPACETIME_FABRIC", "CURL_SPIRITS", "EVENT_HORIZON_REFLECTION", "GS", "LENIA",
            "CHLADNI_CYMATICS", "CONSTELLATION_WEB", "OPTICS_CAUSTICS", "CLIFFORD",
        ],
        "postfx": {
            "film_grain": 0.044,
            "vignette": 0.34,
            "bloom_strength": 0.48,
            "atmosphere_glow": 0.18,
            "chromatic_aberration": 0.06,
            "neon_vibrancy": 1.24,
        },
    },
    "martian_dusk": {
        "display_name": "Martian Dusk (Naranja Marciano + Tierra Cian — Te va a llevar a Marte)",
        "description": "Dunas marcianas en naranja intenso, ambar de ocaso y acento verde-azul Tierra inspirado en la portada del EP.",
        "palette": {
            "base_bg": "#0B0402",
            "primary": "#FF5A1F",
            "secondary": "#C43E14",
            "accent": "#2EC4B6",
            "text_color": "#FFF5EB",
        },
        "typography": {
            "style": "editorial_drift",
            "font": "geometric_bold",
            "tracking": 0.12,
            "case": "upper",
            "position": "center",
        },
        "allowed_engines": [
            "DEEP_SPACE_WARP", "EVENT_HORIZON_REFLECTION", "SPACETIME_FABRIC", "CURL_SPIRITS",
            "CONSTELLATION_WEB", "OPTICS_QUANTUM_KERR", "WAVE", "KS", "GS",
            "LIGHT_GATE_TUNNEL", "CHLADNI_CYMATICS", "CLIFFORD", "IFS", "OPTICS_CAUSTICS",
        ],
        "postfx": {
            "film_grain": 0.036,
            "vignette": 0.30,
            "bloom_strength": 0.56,
            "atmosphere_glow": 0.18,
            "chromatic_aberration": 0.10,
            "neon_vibrancy": 1.36,
        },
    },
}

DEFAULT_SECTION_EVOLUTION = {
    "intro":  {"saturation": 0.74, "accent_mix": 0.18, "atmosphere": 0.14},
    "verse":  {"saturation": 0.86, "accent_mix": 0.34, "atmosphere": 0.18},
    "chorus": {"saturation": 1.00, "accent_mix": 0.88, "atmosphere": 0.24},
    "bridge": {"saturation": 0.80, "accent_mix": 0.46, "atmosphere": 0.16},
    "outro":  {"saturation": 0.70, "accent_mix": 0.24, "atmosphere": 0.14},
}


def extract_palette_from_cover(image_path: str) -> dict:
    """Extracts a refined dark-cinema locked 4-color palette from any single cover art via K-Means."""
    if not image_path or not os.path.exists(image_path):
        return dict(COMMERCIAL_PRESETS["lunar_physics"]["palette"])
    img = cv2.imread(image_path)
    if img is None:
        return dict(COMMERCIAL_PRESETS["lunar_physics"]["palette"])

    small = cv2.resize(img, (128, 128), interpolation=cv2.INTER_AREA)
    pixels = small.reshape(-1, 3).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 25, 1.0)
    _, labels, centers = cv2.kmeans(pixels, 6, None, criteria, 6, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten())

    # Analyze luminance and saturation of clusters
    clusters = []
    for idx, c in enumerate(centers):
        b, g, r = [float(v) for v in c]
        hsv = cv2.cvtColor(np.uint8([[[b, g, r]]]), cv2.COLOR_BGR2HSV)[0, 0]
        luma = 0.114 * b + 0.587 * g + 0.299 * r
        sat = float(hsv[1]) / 255.0
        clusters.append({
            "bgr": (int(b), int(g), int(r)),
            "luma": luma,
            "sat": sat,
            "weight": float(counts[idx]) / len(pixels),
        })

    # Base background: darkest cluster tinted very deep (luma ~ 10-16)
    darkest = min(clusters, key=lambda x: x["luma"])
    bg_scale = 14.0 / max(darkest["luma"], 18.0)
    base_bg = tuple(int(np.clip(v * min(bg_scale, 0.45), 4, 24)) for v in darkest["bgr"])

    # Accent: highest saturation cluster with decent presence (clamped to classy cinema brightness)
    accent_c = max(clusters, key=lambda x: x["sat"] * (x["luma"] / 255.0) * (0.45 + x["weight"]))
    accent_bgr = _scale_saturation_bgr(accent_c["bgr"], sat_mul=min(1.15, 0.85 / max(accent_c["sat"], 0.35)), val_mul=1.05)

    # Primary: cleanest medium-bright color distinct from accent
    rem = [c for c in clusters if c is not accent_c]
    rem.sort(key=lambda x: abs(x["luma"] - 165.0))
    primary_bgr = rem[0]["bgr"] if rem else (191, 153, 106)
    if sum(primary_bgr) / 3.0 < 105:
        primary_bgr = _scale_saturation_bgr(primary_bgr, 0.92, 1.45)

    # Secondary: mid-dark atmospheric tone
    rem2 = [c for c in rem[1:]] if len(rem) > 1 else clusters
    rem2.sort(key=lambda x: abs(x["luma"] - 95.0))
    secondary_bgr = rem2[0]["bgr"] if rem2 else (121, 59, 83)

    # Pearl-tinted clean text color
    text_bgr = _lerp_bgr((242, 242, 244), primary_bgr, 0.10)

    return {
        "base_bg": bgr_to_hex(base_bg),
        "primary": bgr_to_hex(primary_bgr),
        "secondary": bgr_to_hex(secondary_bgr),
        "accent": bgr_to_hex(accent_bgr),
        "text_color": bgr_to_hex(text_bgr),
    }


class LockedPaletteEngine:
    """Resolves per-frame colors from a single locked project palette + section evolution."""

    def __init__(self, palette_cfg: dict, cover_art_path: str = None):
        cfg = dict(palette_cfg or {})
        if cfg.get("extract_from_cover") and cover_art_path and os.path.exists(cover_art_path):
            extracted = extract_palette_from_cover(cover_art_path)
            for k, v in extracted.items():
                cfg.setdefault(k, v)
                if cfg.get("mode") == "cover_auto":
                    cfg[k] = v

        base = COMMERCIAL_PRESETS["lunar_physics"]["palette"]
        self.base_bg = hex_to_bgr(cfg.get("base_bg", base["base_bg"]))
        self.primary = hex_to_bgr(cfg.get("primary", base["primary"]))
        self.secondary = hex_to_bgr(cfg.get("secondary", base["secondary"]))
        self.accent = hex_to_bgr(cfg.get("accent", base["accent"]))
        self.text_color = hex_to_bgr(cfg.get("text_color", base["text_color"]))

        self.evolution = dict(DEFAULT_SECTION_EVOLUTION)
        if isinstance(cfg.get("section_evolution"), dict):
            for sec_k, sec_v in cfg["section_evolution"].items():
                if isinstance(sec_v, dict):
                    self.evolution[sec_k] = {**self.evolution.get(sec_k, DEFAULT_SECTION_EVOLUTION["verse"]), **sec_v}

        # Prebuild a 256-entry BGR LUT for re-mapping any scalar/legacy field strictly into this locked palette
        self._lut = self._build_lut(accent_mix=0.55)

    def _build_lut(self, accent_mix: float = 0.55) -> np.ndarray:
        t = np.linspace(0.0, 1.0, 256, dtype=np.float32)
        c0 = np.array(self.base_bg, dtype=np.float32)
        c1 = np.array(self.secondary, dtype=np.float32)
        c2 = np.array(self.primary, dtype=np.float32)
        c3 = np.array(_lerp_bgr(self.primary, self.accent, accent_mix), dtype=np.float32)
        c4 = np.array(_lerp_bgr(self.text_color, (255, 255, 255), 0.35), dtype=np.float32)
        stops = [(0.0, c0), (0.28, c1), (0.60, c2), (0.84, c3), (1.0, c4)]
        lut = np.zeros((256, 3), dtype=np.float32)
        for i in range(len(stops) - 1):
            t0, col0 = stops[i]
            t1, col1 = stops[i + 1]
            m = (t >= t0) & (t <= t1)
            u = np.clip((t[m] - t0) / max(t1 - t0, 1e-6), 0.0, 1.0)[:, None]
            lut[m] = col0[None, :] * (1.0 - u) + col1[None, :] * u
        return np.clip(lut, 0, 255).astype(np.uint8)

    def section_palette(self, section_name: str = "verse", energy: float = 0.5) -> dict:
        key = str(section_name or "verse").lower()
        for cand in ("intro", "verse", "chorus", "bridge", "outro"):
            if cand in key:
                key = cand
                break
        else:
            key = "chorus" if energy > 0.65 else ("intro" if energy < 0.25 else "verse")

        ev = self.evolution.get(key, DEFAULT_SECTION_EVOLUTION["verse"])
        sat = float(ev.get("saturation", 0.9))
        acc_mix = float(np.clip(ev.get("accent_mix", 0.45) + energy * 0.15, 0.10, 1.0))
        atmo = float(ev.get("atmosphere", 0.18))

        pri = _scale_saturation_bgr(self.primary, sat)
        sec = _scale_saturation_bgr(self.secondary, sat)
        acc = _lerp_bgr(pri, _scale_saturation_bgr(self.accent, min(1.05, sat + 0.08)), acc_mix)
        return {
            "base_bg": self.base_bg,
            "primary": pri,
            "secondary": sec,
            "accent": acc,
            "text_color": self.text_color,
            "atmosphere": atmo,
            "accent_mix": acc_mix,
            "section": key,
        }


    def apply_neon_vibrancy(self, bgr_frame: np.ndarray, vibrancy: float = 1.25, sec_pal: dict = None) -> np.ndarray:
        """Boosts vivid neon saturation and clean bi-color split without turning into muddy white/gray."""
        if abs(vibrancy - 1.0) < 0.03:
            return bgr_frame
        hsv = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2HSV).astype(np.float32)
        sat = hsv[:, :, 1]
        val = hsv[:, :, 2]
        sat_boost = np.where(val > 25.0, sat * float(vibrancy) + 18.0 * max(0.0, float(vibrancy) - 1.0), sat)
        hsv[:, :, 1] = np.clip(sat_boost, 0.0, 255.0)
        out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        if sec_pal is not None and vibrancy > 1.15:
            pri = np.array(sec_pal.get("primary", self.primary), dtype=np.float32).reshape(1, 1, 3) / 255.0
            acc = np.array(sec_pal.get("accent", self.accent), dtype=np.float32).reshape(1, 1, 3) / 255.0
            f = out.astype(np.float32)
            luma = (0.114 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.299 * f[:, :, 2])[..., None] / 255.0
            mid_mask = np.clip((luma - 0.12) * 3.2, 0.0, 1.0) * np.clip((0.92 - luma) * 2.5, 0.0, 1.0)
            split_c = pri * 0.52 + acc * 0.48
            mix_w = 0.16 * min(0.45, (vibrancy - 1.0))
            f = f * (1.0 - mid_mask * mix_w) + (f * (split_c * 1.35)) * (mid_mask * mix_w)
            out = np.clip(f, 0.0, 255.0).astype(np.uint8)
        return out


    def colorize_scalar_field(
        self,
        field_01: np.ndarray,
        sec_pal: dict,
        gamma: float = 1.05,
        ridge_accent: bool = True,
    ) -> np.ndarray:
        """
        Maps a normalized [0..1] PDE/chaos scalar field directly into the locked project palette
        with deep obsidian shadows, vivid primary body, glowing accent ridges, and crisp crests.
        Designed to run BEFORE 3D Phong heightfield shading so specular highlights stay razor sharp.
        """
        f = np.clip(np.nan_to_num(field_01.astype(np.float32), nan=0.0), 0.0, 1.0)
        if abs(gamma - 1.0) > 1e-3:
            f = np.power(f, float(gamma))

        c_bg = np.array(sec_pal.get("base_bg", self.base_bg), dtype=np.float32)
        c_sec = np.array(sec_pal.get("secondary", self.secondary), dtype=np.float32)
        c_pri = np.array(sec_pal.get("primary", self.primary), dtype=np.float32)
        c_acc = np.array(sec_pal.get("accent", self.accent), dtype=np.float32)
        c_hot = np.array([250.0, 248.0, 255.0], dtype=np.float32)

        acc_mix = float(sec_pal.get("accent_mix", 0.65))
        c_mid_hi = c_pri * (1.0 - acc_mix * 0.48) + c_acc * (acc_mix * 0.48)

        # Build 256-entry locked LUT with deep velvet shadow floor so dark regions stay dark cinema
        t = np.linspace(0.0, 1.0, 256, dtype=np.float32)
        stops = [
            (0.00, c_bg * 0.70),
            (0.18, c_bg * 0.85 + c_sec * 0.25),
            (0.45, c_sec * 0.88 + c_pri * 0.22),
            (0.72, c_pri * 0.92 + c_acc * (0.28 * acc_mix)),
            (0.90, c_acc * 0.78 + c_mid_hi * 0.32),
            (1.00, c_acc * 0.30 + c_hot * 0.72),
        ]
        lut = np.zeros((256, 3), dtype=np.float32)
        for i in range(len(stops) - 1):
            t0, col0 = stops[i]
            t1, col1 = stops[i + 1]
            m = (t >= t0) & (t <= t1)
            u = np.clip((t[m] - t0) / max(t1 - t0, 1e-6), 0.0, 1.0)[:, None]
            lut[m] = col0[None, :] * (1.0 - u) + col1[None, :] * u
        lut_u8 = np.clip(lut, 0, 255).astype(np.uint8)

        idx = (f * 255.0).astype(np.uint8)
        out = lut_u8[idx]

        # Optional bioluminescent edge/gradient accent (makes Gray-Scott Turing borders & KS flame fronts pop!)
        if ridge_accent:
            gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3)
            grad = np.sqrt(gx * gx + gy * gy)
            p98 = float(np.percentile(grad, 98.5)) + 1e-5
            edge = np.clip(grad / p98, 0.0, 1.0)
            edge = np.power(edge, 1.65)[..., None]
            glow_col = (c_acc * 0.62 + c_pri * 0.45 + c_hot * 0.18).reshape(1, 1, 3)
            comp = out.astype(np.float32) + edge * glow_col * (0.42 + 0.30 * acc_mix)
            out = np.clip(comp, 0, 255).astype(np.uint8)
        return out

    def harmonize_legacy_frame(self, bgr_frame: np.ndarray, sec_pal: dict, strength: float = 0.82) -> np.ndarray:
        """Remaps legacy/rainbow engines (CLIFFORD, IFS, CHAOS) cleanly into the locked palette."""
        gray = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2GRAY)
        lut = self._build_lut(accent_mix=sec_pal.get("accent_mix", 0.55))
        mapped = lut[gray]
        if strength >= 0.99:
            return mapped
        return cv2.addWeighted(bgr_frame, 1.0 - strength, mapped, strength, 0)
