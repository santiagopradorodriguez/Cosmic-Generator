# (C) Rebeldía Cósmica | Cosmic Generator V3.0 Pro
# Escenario 2.5D Audio-Reactivo para animar recortes propios (PNG/JPG) sobre simulaciones físicas

import os
import cv2
import numpy as np


def auto_cutout_rgba(img: np.ndarray) -> np.ndarray:
    """
    Si el usuario sube un PNG con canal alfa, lo respeta tal cual.
    Si sube un JPG/PNG sin transparencia, intenta rembg (si está instalado)
    o hace recorte inteligente por distancia de color al borde.
    """
    if img.ndim == 3 and img.shape[2] == 4:
        return img

    try:
        from rembg import remove
        from PIL import Image
        pil_rgb = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        cut_pil = remove(pil_rgb)
        cut_rgba = np.array(cut_pil)
        return cv2.cvtColor(cut_rgba, cv2.COLOR_RGBA2BGRA)
    except Exception:
        pass

    border_pixels = np.concatenate([
        img[0, :, :], img[-1, :, :], img[:, 0, :], img[:, -1, :]
    ], axis=0).astype(np.float32)
    bg_color = np.median(border_pixels, axis=0)
    dist = np.linalg.norm(img.astype(np.float32) - bg_color.reshape(1, 1, 3), axis=2)

    alpha = np.clip((dist - 24.0) * 5.5, 0, 255).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, kernel)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    return cv2.merge((*cv2.split(img), alpha))


class Stage25D:
    """
    Anima tus propios personajes 2D (Protagonista, Chica Lunar, Eclipse)
    en capas 2.5D con squash & stretch, deformación líquida rubber-hose,
    estelas fantasmales vocales y coreografía por Actos.
    """

    def __init__(self, width: int, height: int):
        self.w = int(width)
        self.h = int(height)
        self.sprites = {}
        self._warp_grids = {}
        self.echo_trail = []

    def has_any_sprite(self) -> bool:
        return len(self.sprites) > 0

    def load_sprite(self, name: str, path: str, max_height_ratio: float = 0.56) -> bool:
        if not path or not os.path.exists(path):
            return False
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if img is None:
            return False
        rgba = auto_cutout_rgba(img)
        target_h = max(32, int(self.h * max_height_ratio))
        scale = target_h / max(rgba.shape[0], 1)
        target_w = max(32, int(rgba.shape[1] * scale))
        resized = cv2.resize(rgba, (target_w, target_h), interpolation=cv2.INTER_AREA)
        self.sprites[name] = resized
        yy, xx = np.mgrid[0:target_h, 0:target_w].astype(np.float32)
        self._warp_grids[name] = (xx, yy)
        return True

    def load_directory(self, folder: str) -> list:
        loaded = []
        if not folder or not os.path.isdir(folder):
            return loaded
        mapping = {
            "protagonist": (["protagonist.png", "protagonista.png", "ref_protagonista_act1.png", "protagonist.jpg"], 0.54),
            "lunar_girl": (["lunar_girl.png", "chica_lunar.png", "ref_chica_lunar_act2.png", "lunar_girl.jpg"], 0.58),
            "eclipse": (["eclipse.png", "ref_eclipse.png", "eclipse.jpg"], 0.52),
        }
        for key, (candidates, ratio) in mapping.items():
            for fname in candidates:
                fpath = os.path.join(folder, fname)
                if os.path.exists(fpath):
                    if self.load_sprite(key, fpath, max_height_ratio=ratio):
                        loaded.append(key)
                        break
        return loaded

    def _liquid_rubber_warp(self, name: str, rgba: np.ndarray, t: float, amp: float) -> np.ndarray:
        if amp < 0.4 or name not in self._warp_grids:
            return rgba
        xx, yy = self._warp_grids[name]
        mx = xx + np.sin(yy * 0.032 + t * 4.8) * amp
        my = yy + np.cos(xx * 0.024 + t * 3.6) * (amp * 0.45)
        return cv2.remap(
            rgba, mx, my,
            interpolation=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )

    def _blit_rgba(
        self,
        canvas: np.ndarray,
        rgba: np.ndarray,
        cx: float,
        cy: float,
        scale_x: float,
        scale_y: float,
        angle_deg: float,
        opacity: float = 1.0,
        tint_bgr=None,
    ) -> None:
        if opacity <= 0.01:
            return
        sh, sw = rgba.shape[:2]
        nw = max(4, int(sw * scale_x))
        nh = max(4, int(sh * scale_y))
        scaled = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_LINEAR)

        pad = int(max(nw, nh) * 0.25)
        padded = cv2.copyMakeBorder(scaled, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
        ph, pw = padded.shape[:2]
        M = cv2.getRotationMatrix2D((pw * 0.5, ph * 0.5), angle_deg, 1.0)
        rot = cv2.warpAffine(
            padded, M, (pw, ph),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )

        x0 = int(cx - pw // 2)
        y0 = int(cy - ph // 2)
        x1, y1 = x0 + pw, y0 + ph

        cx0, cy0 = max(0, x0), max(0, y0)
        cx1, cy1 = min(self.w, x1), min(self.h, y1)
        if cx1 <= cx0 or cy1 <= cy0:
            return

        patch = rot[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
        alpha = (patch[..., 3:4].astype(np.float32) / 255.0) * float(opacity)
        fg = patch[..., :3].astype(np.float32)
        if tint_bgr is not None:
            tvec = np.array(tint_bgr, dtype=np.float32).reshape(1, 1, 3)
            fg = fg * 0.45 + tvec * 0.55
        bg = canvas[cy0:cy1, cx0:cx1].astype(np.float32)
        canvas[cy0:cy1, cx0:cx1] = np.clip(fg * alpha + bg * (1.0 - alpha), 0, 255).astype(np.uint8)

    def render_act(
        self,
        bg_bgr: np.ndarray,
        act_idx: int,
        t: float,
        kick: float,
        harm: float,
        vocal: float,
        progress: float = 0.0,
    ) -> np.ndarray:
        if not self.sprites:
            return bg_bgr

        canvas = bg_bgr.copy()
        sx = 1.0 + kick * 0.13 - harm * 0.04
        sy = 1.0 - kick * 0.09 + harm * 0.06
        warp_amp = 1.8 + harm * 5.5 + vocal * 2.5

        if act_idx == 2 and "eclipse" in self.sprites:
            ecl = self._liquid_rubber_warp("eclipse", self.sprites["eclipse"], t * 0.55, 1.5 + kick * 4.5)
            ecl_scale = 1.0 + kick * 0.18 + (0.15 if progress > 0.80 else 0.0)
            self._blit_rgba(canvas, ecl, self.w * 0.5, self.h * 0.5, ecl_scale, ecl_scale, np.sin(t * 0.4) * 7.0)

        if "protagonist" in self.sprites:
            if act_idx == 0:
                px = self.w * 0.50 + np.sin(t * 0.95) * self.w * 0.11
                py = self.h * 0.52 + np.cos(t * 1.40) * self.h * 0.09
                ang = np.sin(t * 0.85) * 12.0 + kick * 4.0
            elif act_idx == 1:
                px = self.w * 0.28 + np.sin(t * 1.25) * self.w * 0.07
                py = self.h * 0.56 + np.cos(t * 1.60) * self.h * 0.08
                ang = np.sin(t * 1.1) * 10.0
            else:
                converge = np.clip((progress - 0.72) / 0.22, 0.0, 1.0)
                radius_x = self.w * (0.28 * (1.0 - converge * 0.75))
                radius_y = self.h * (0.16 * (1.0 - converge * 0.65))
                orbit_t = t * (1.1 + converge * 1.8)
                px = self.w * 0.50 - np.cos(orbit_t) * radius_x
                py = self.h * 0.52 + np.sin(orbit_t) * radius_y
                ang = np.sin(orbit_t) * 14.0

            sp = self._liquid_rubber_warp("protagonist", self.sprites["protagonist"], t, warp_amp)

            if vocal > 0.42:
                self.echo_trail.append((px, py, sx, sy, ang))
                self.echo_trail = self.echo_trail[-5:]
            elif len(self.echo_trail) > 0 and int(t * 30) % 4 == 0:
                self.echo_trail.pop(0)

            echo_tint = (230, 60, 255) if act_idx == 0 else ((255, 220, 40) if act_idx == 1 else (255, 130, 210))
            for idx_e, (ex, ey, esx, esy, eang) in enumerate(self.echo_trail):
                op = 0.14 * (idx_e + 1) / max(len(self.echo_trail), 1)
                self._blit_rgba(canvas, sp, ex - (idx_e + 1) * 12, ey, esx, esy, eang, opacity=op, tint_bgr=echo_tint)

            self._blit_rgba(canvas, sp, px, py, sx, sy, ang, opacity=1.0)

        if act_idx >= 1 and "lunar_girl" in self.sprites:
            if act_idx == 1:
                lx = self.w * 0.73 + np.cos(t * 0.90) * self.w * 0.07
                ly = self.h * 0.45 + np.sin(t * 1.25) * self.h * 0.09
                lang = -np.sin(t * 0.8) * 10.0
                lop = 0.88 + harm * 0.12
            else:
                converge = np.clip((progress - 0.72) / 0.22, 0.0, 1.0)
                radius_x = self.w * (0.28 * (1.0 - converge * 0.75))
                radius_y = self.h * (0.16 * (1.0 - converge * 0.65))
                orbit_t = t * (1.1 + converge * 1.8)
                lx = self.w * 0.50 + np.cos(orbit_t) * radius_x
                ly = self.h * 0.50 - np.sin(orbit_t) * radius_y
                lang = -np.sin(orbit_t) * 13.0
                lop = 1.0

            lg = self._liquid_rubber_warp("lunar_girl", self.sprites["lunar_girl"], t * 0.85, warp_amp * 0.85)
            self._blit_rgba(canvas, lg, lx, ly, sy, sx, lang, opacity=lop)

        return canvas
