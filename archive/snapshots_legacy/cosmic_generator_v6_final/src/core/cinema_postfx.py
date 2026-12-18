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
            return cv2.addWeighted(frame_old, 1.0 - s, frame_new, s, 0)

        if mode == "beat_flash":
            # Curva de campana en el centro del corte
            flash = float(np.sin(p * np.pi) ** 1.6) * (0.65 + kick * 0.45)
            base = frame_old if p < 0.48 else frame_new
            tint_layer = np.full_like(base, accent_bgr, dtype=np.uint8)
            white_mix = cv2.addWeighted(tint_layer, 0.45, np.full_like(base, 255), 0.55, 0)
            return cv2.addWeighted(base, 1.0 - min(flash, 0.88), white_mix, min(flash, 0.88), 0)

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
    ) -> np.ndarray:
        swirl = self.theta + (0.45 + harm * 0.6) * np.sin(self.r * 2.2 - t * 1.4)
        inv_r = 1.0 / (self.r + 0.14)

        ring_freq = 18.0 + harm * 10.0
        rings_a = 0.5 + 0.5 * np.sin(self.r * ring_freq - t * 5.0 - beat_phase * 2.5)
        rings_b = 0.5 + 0.5 * np.sin(
            inv_r * 5.2 + np.sin(swirl * 3.0 + t * 0.9) * (1.2 + kick * 1.5) - t * 3.8
        )
        pattern = np.clip(rings_a * 0.55 + rings_b * 0.45, 0.0, 1.0)
        sharp = np.power(pattern, 1.35)

        if act_idx == 0:
            c1 = np.array([65, 8, 55], dtype=np.float32)
            c2 = np.array([215, 35, 245], dtype=np.float32)
            c3 = np.array([50, 230, 255], dtype=np.float32)
        elif act_idx == 1:
            c1 = np.array([70, 20, 5], dtype=np.float32)
            c2 = np.array([255, 205, 30], dtype=np.float32)
            c3 = np.array([255, 250, 210], dtype=np.float32)
        else:
            c1 = np.array([6, 4, 10], dtype=np.float32)
            c2 = np.array([110, 25, 95], dtype=np.float32)
            c3 = np.array([245, 190, 255], dtype=np.float32)

        w1 = np.clip(sharp * 1.5, 0.0, 1.0)[..., None]
        w2 = np.clip((sharp - 0.65) * 2.8, 0.0, 1.0)[..., None]
        img = c1 * (1.0 - w1) + c2 * w1 + (c3 - c2) * w2 * (0.45 + kick * 0.55)
        return np.clip(img, 0, 255).astype(np.uint8)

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
    ) -> np.ndarray:
        out = canvas.copy()
        cx, cy = self.w // 2, self.h // 2
        overlay = np.zeros_like(out)

        if act_idx == 0:
            orb_r = int(self.min_dim * (0.07 + kick * 0.025))
            for k in range(3):
                rad = int(((t * 110.0 + k * 90.0) % (self.min_dim * 0.45)) + orb_r)
                cv2.circle(overlay, (cx, cy), rad, (220, 70, 255), 2, cv2.LINE_AA)
            cv2.circle(out, (cx, cy), orb_r + 4, (235, 80, 255), 3, cv2.LINE_AA)
            cv2.circle(out, (cx, cy), orb_r, (4, 2, 8), -1, cv2.LINE_AA)

        elif act_idx == 1:
            xs = np.linspace(0, self.w - 1, 140)
            norm_x = (xs - cx) / max(cx, 1)
            curve_pull = (0.18 + harm * 0.35 + kick * 0.15) * np.exp(-(norm_x ** 2) * 3.2)
            sep = self.h * 0.24
            y_top = cy - sep * (1.0 - curve_pull * 1.35) + np.sin(xs * 0.015 + t * 3.0) * (6.0 + vocal * 14.0)
            y_bot = cy + sep * (1.0 - curve_pull * 1.35) - np.sin(xs * 0.015 - t * 2.8) * (6.0 + vocal * 14.0)

            pts_top = np.column_stack([xs, y_top]).astype(np.int32).reshape((-1, 1, 2))
            pts_bot = np.column_stack([xs, y_bot]).astype(np.int32).reshape((-1, 1, 2))

            cv2.polylines(overlay, [pts_top], False, (255, 225, 40), 7, cv2.LINE_AA)
            cv2.polylines(overlay, [pts_top], False, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.polylines(overlay, [pts_bot], False, (90, 65, 255), 7, cv2.LINE_AA)
            cv2.polylines(overlay, [pts_bot], False, (255, 255, 255), 2, cv2.LINE_AA)

            if harm > 0.35 or kick > 0.45:
                spark_r = int(10 + (kick + harm) * 28)
                cv2.circle(overlay, (cx, cy), spark_r, (255, 240, 140), 3, cv2.LINE_AA)

        else:
            ecl_r = int(self.min_dim * (0.20 + kick * 0.04))
            axes_a = (int(self.w * 0.40), int(self.h * 0.24 + kick * 24))
            axes_b = (int(self.w * 0.36), int(self.h * 0.20 + harm * 20))
            ang = float(np.sin(t * 0.55) * 14.0)
            cv2.ellipse(overlay, (cx, cy), axes_a, ang, 0, 360, (245, 95, 220), 5, cv2.LINE_AA)
            cv2.ellipse(overlay, (cx, cy), axes_b, -ang * 0.8, 0, 360, (70, 55, 255), 4, cv2.LINE_AA)

            cv2.circle(overlay, (cx, cy), ecl_r + 10, (235, 90, 210), 8, cv2.LINE_AA)
            cv2.circle(overlay, (cx, cy), ecl_r + 3, (255, 245, 255), 3, cv2.LINE_AA)
            cv2.circle(out, (cx, cy), ecl_r, (3, 2, 6), -1, cv2.LINE_AA)

            if show_tesseract:
                self._draw_wireframe_cube(overlay, cx, cy, size=ecl_r * 0.42, t=t, color=(255, 230, 255), thick=2)
                self._draw_wireframe_cube(overlay, cx, cy, size=ecl_r * 0.22, t=-t * 1.4, color=(240, 120, 255), thick=1)

        glow = cv2.GaussianBlur(overlay, (0, 0), 7.0)
        out = cv2.addWeighted(out, 1.0, overlay, 0.95, 0)
        out = cv2.addWeighted(out, 1.0, glow, 0.65, 0)
        return out

    @staticmethod
    def _draw_wireframe_cube(img: np.ndarray, cx: int, cy: int, size: float, t: float, color: tuple, thick: int = 2):
        verts = np.array([
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1,  1], [1, -1,  1], [1, 1,  1], [-1, 1,  1],
        ], dtype=np.float32)
        ax, ay, az = t * 0.9, t * 1.25, t * 0.55
        rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]], dtype=np.float32)
        ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]], dtype=np.float32)
        rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]], dtype=np.float32)
        rot = verts @ rx @ ry @ rz
        proj = []
        for vx, vy, vz in rot:
            persp = 3.2 / (3.2 - vz)
            proj.append((int(cx + vx * size * persp), int(cy + vy * size * persp)))
        edges = [
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        ]
        for a, b in edges:
            cv2.line(img, proj[a], proj[b], color, thick, cv2.LINE_AA)

    @staticmethod
    def aces_filmic(img_float: np.ndarray) -> np.ndarray:
        a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
        x = np.maximum(img_float, 0.0)
        return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)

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
        if strength <= 0.15:
            return img
        s = strength * 0.0032
        dx = self.nx * self.r * self.w * s
        dy = self.ny * self.r * self.h * s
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

    def master_grade(
        self,
        bgr_frame: np.ndarray,
        t: float,
        kick: float,
        harm: float,
        beat_phase: float,
        act_cfg: dict,
        grain: float = 0.06,
        fisheye_kick: float = 0.5,
        moire_scale: float = 1.0,
    ) -> np.ndarray:
        frame = self.fisheye_kick_warp(bgr_frame, kick * fisheye_kick)
        img_f = frame.astype(np.float32) / 255.0

        tint = act_cfg.get("tint")
        tint_mix = float(act_cfg.get("tint_mix", 0.6))
        if tint is not None and tint_mix > 0.0:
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

        bloom_amt = float(act_cfg.get("bloom", 0.4)) * (0.65 + kick * 0.65)
        if bloom_amt > 0.02:
            bright = np.maximum(img_f - 0.58, 0.0)
            w4, h4 = max(self.w // 4, 2), max(self.h // 4, 2)
            w8, h8 = max(self.w // 8, 2), max(self.h // 8, 2)
            b1 = cv2.GaussianBlur(cv2.resize(bright, (w4, h4), interpolation=cv2.INTER_AREA), (0, 0), 3.5)
            b2 = cv2.GaussianBlur(cv2.resize(b1, (w8, h8), interpolation=cv2.INTER_AREA), (0, 0), 7.5)
            glow = cv2.resize(b1, (self.w, self.h)) * 0.55 + cv2.resize(b2, (self.w, self.h)) * 0.75
            hal = float(act_cfg.get("halation", 0.25))
            glow[..., 2] *= (1.0 + hal * 0.65)
            img_f = img_f + glow * bloom_amt

        contrast = float(act_cfg.get("contrast", 1.18))
        img_f = np.maximum((img_f - 0.5) * contrast + 0.5, 0.0)
        img_f = self.aces_filmic(img_f * (1.04 + harm * 0.16)) * self.vignette

        if grain > 0.005:
            gh, gw = max(self.h // 2, 2), max(self.w // 2, 2)
            g_noise = np.random.normal(0.0, grain * 0.45, (gh, gw)).astype(np.float32)
            g_noise = cv2.resize(g_noise, (self.w, self.h), interpolation=cv2.INTER_NEAREST)[..., None]
            img_f = np.clip(img_f + g_noise, 0.0, 1.0)

        out = (img_f * 255.0).astype(np.uint8)
        return self.radial_chromatic_aberration(out, strength=0.9 + kick * 3.8)
