# (C) Rebeldia Cosmica | Cosmic Generator V6.0 Final
# Dynamic 2.5D Media Deck:
# - Conserva el efecto organico de ondulacion liquida + paralaje + ecos vocales.
# - Elimina la limitacion de solo 2 imagenes fijas: carga galerias ilimitadas de
#   ilustraciones/sprites y las secuencia dinamicamente por actos/tiempo con transiciones suaves.
# - Aplica vignette/feathering suave automatico a imagenes rectangulares para fundirlas
#   organicamente con la fisica (o conserva transparencia limpia si son PNG recortados).

import os
import cv2
import numpy as np


def trim_alpha_bbox(rgba: np.ndarray, threshold: int = 12, pad: int = 6) -> np.ndarray:
    if rgba is None or rgba.ndim != 3 or rgba.shape[2] != 4:
        return rgba
    alpha = rgba[:, :, 3]
    ys, xs = np.where(alpha > threshold)
    if len(ys) == 0 or len(xs) == 0:
        return rgba
    h, w = rgba.shape[:2]
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(h, int(ys.max()) + 1 + pad)
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(w, int(xs.max()) + 1 + pad)
    return rgba[y0:y1, x0:x1].copy()


def apply_soft_feather_mask(rgba: np.ndarray, feather_ratio: float = 0.14) -> np.ndarray:
    """
    Si una imagen es casi totalmente opaca (tarjeta rectangular sin recorte),
    suaviza sus bordes con una mascara eliptica/feather organica para integrarla
    en la simulacion fisica sin bordes duros artificiales.
    """
    if rgba is None or rgba.ndim != 3 or rgba.shape[2] != 4:
        return rgba
    transparent_ratio = float(np.mean(rgba[:, :, 3] < 20))
    if transparent_ratio > 0.25:
        return rgba  # Ya esta recortada profesionalmente

    h, w = rgba.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(w - 1, 1)) * 2.0 - 1.0
    ny = (yy / max(h - 1, 1)) * 2.0 - 1.0
    # Superelipse suave (borde organico sin cortar las esquinas demasiado)
    dist = np.power(np.abs(nx) ** 4.0 + np.abs(ny) ** 4.0, 0.25)
    inner = max(0.55, 1.0 - float(feather_ratio) * 2.2)
    mask = np.clip((1.0 - dist) / max(1.0 - inner, 1e-3), 0.0, 1.0)
    mask = mask * mask * (3.0 - 2.0 * mask)

    out = rgba.copy()
    out[:, :, 3] = np.clip(out[:, :, 3].astype(np.float32) * mask, 0, 255).astype(np.uint8)
    return out


def auto_cutout_rgba(img: np.ndarray, force_rekey: bool = False, tolerance: float = 26.0, soft_feather: bool = True) -> np.ndarray:
    if img is None:
        return None
    if img.ndim == 3 and img.shape[2] == 4 and not force_rekey:
        transparent_ratio = float(np.mean(img[:, :, 3] < 16))
        if transparent_ratio > 0.22:
            return trim_alpha_bbox(img)
        return apply_soft_feather_mask(trim_alpha_bbox(img)) if soft_feather else trim_alpha_bbox(img)

    bgr = img[:, :, :3].copy() if (img.ndim == 3 and img.shape[2] >= 3) else cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

    try:
        from rembg import remove
        from PIL import Image
        pil_rgb = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        cut_pil = remove(pil_rgb)
        cut_rgba = np.array(cut_pil)
        return trim_alpha_bbox(cv2.cvtColor(cut_rgba, cv2.COLOR_RGBA2BGRA))
    except Exception:
        pass

    if not force_rekey and soft_feather:
        full_a = np.full(bgr.shape[:2], 255, dtype=np.uint8)
        return apply_soft_feather_mask(cv2.merge((*cv2.split(bgr), full_a)))

    border_pixels = np.concatenate([
        bgr[0, :, :], bgr[-1, :, :], bgr[:, 0, :], bgr[:, -1, :]
    ], axis=0).astype(np.float32)
    bg_color = np.median(border_pixels, axis=0)
    dist = np.linalg.norm(bgr.astype(np.float32) - bg_color.reshape(1, 1, 3), axis=2)

    alpha = np.clip((dist - float(tolerance)) * 5.2, 0, 255).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, kernel)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, kernel)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    res = trim_alpha_bbox(cv2.merge((*cv2.split(bgr), alpha)))
    return apply_soft_feather_mask(res) if soft_feather else res


def make_checkerboard_preview(rgba: np.ndarray, max_dim: int = 360, tile: int = 16) -> np.ndarray:
    if rgba is None:
        return np.zeros((120, 120, 3), dtype=np.uint8)
    if rgba.ndim == 3 and rgba.shape[2] == 3:
        rgba = cv2.merge((*cv2.split(rgba), np.full(rgba.shape[:2], 255, dtype=np.uint8)))
    h, w = rgba.shape[:2]
    scale = min(1.0, float(max_dim) / max(h, w, 1))
    nw, nh = max(2, int(w * scale)), max(2, int(h * scale))
    small = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA)

    yy, xx = np.mgrid[0:nh, 0:nw]
    check = (((xx // tile) + (yy // tile)) % 2 == 0)
    bg = np.where(check[..., None], 44, 24).astype(np.float32)
    bg = np.repeat(bg, 3, axis=2)

    alpha = small[:, :, 3:4].astype(np.float32) / 255.0
    fg_rgb = cv2.cvtColor(small[:, :, :3], cv2.COLOR_BGR2RGB).astype(np.float32)
    return np.clip(fg_rgb * alpha + bg * (1.0 - alpha), 0, 255).astype(np.uint8)


class Stage25D:
    """
    Dynamic 2.5D Media Deck V6.0:
    - Soporta galerias ilimitadas de imagenes (PNG/JPG/WEBP) en `media_deck` o `chica_lunar`.
    - Alterna dinamicamente los estados visuales (solo flotante, duo orbital, espejo caleidoscopico,
      apariciones por pulso) para que nunca sea monotono aunque haya pocas imagenes.
    - Conserva total compatibilidad con los roles clasicos (`protagonist`, `lunar_girl`, `eclipse`).
    """

    def __init__(self, width: int, height: int, sprite_settings: dict = None):
        self.w = int(width)
        self.h = int(height)
        self.sprites = {}
        self.deck_keys = []
        self._warp_grids = {}
        self.echo_trail = []
        self.settings = sprite_settings or {}
        self._presence = {}
        self._prev_x = {}

    def has_any_sprite(self) -> bool:
        return len(self.sprites) > 0

    def load_sprite(self, name: str, path: str, max_height_ratio: float = 0.54, force_rekey: bool = False) -> bool:
        if not path or not os.path.exists(path):
            return False
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if img is None:
            return False
        soft_feather = bool(self.settings.get("soft_feather", True))
        rgba = auto_cutout_rgba(img, force_rekey=force_rekey, soft_feather=soft_feather)
        custom_scale = float(self.settings.get(f"{name}_scale", self.settings.get("global_sprite_scale", 1.0)))
        target_h = max(32, int(self.h * max_height_ratio * custom_scale))
        scale = target_h / max(rgba.shape[0], 1)
        target_w = max(32, int(rgba.shape[1] * scale))
        if target_w > int(self.w * 0.72):
            shrink = (self.w * 0.72) / float(target_w)
            target_w = max(32, int(target_w * shrink))
            target_h = max(32, int(target_h * shrink))
        resized = cv2.resize(rgba, (target_w, target_h), interpolation=cv2.INTER_AREA)
        self.sprites[name] = resized
        if name not in self.deck_keys:
            self.deck_keys.append(name)
        yy, xx = np.mgrid[0:target_h, 0:target_w].astype(np.float32)
        self._warp_grids[name] = (xx, yy)
        self._presence.setdefault(name, 1.0)
        self._prev_x.setdefault(name, self.w * 0.5)
        return True

    def load_directory(self, folder: str, force_rekey: bool = False) -> list:
        """
        Carga TODAS las imagenes validas (.png, .jpg, .jpeg, .webp) de la carpeta.
        Si existen los nombres clasicos (`protagonist`, `lunar_girl`, `eclipse`), los mapea primero;
        luego agrega cualquier otra imagen extra al Dynamic Media Deck.
        """
        loaded = []
        if not folder or not os.path.isdir(folder):
            return loaded

        used_files = set()
        classic_map = {
            "protagonist": (["protagonist.png", "protagonista.png", "ref_protagonista_act1.png", "protagonist.jpg"], 0.50),
            "lunar_girl": (["lunar_girl.png", "chica_lunar.png", "ref_chica_lunar_act2.png", "lunar_girl.jpg"], 0.54),
            "eclipse": (["eclipse.png", "ref_eclipse.png", "eclipse.jpg"], 0.48),
        }
        for key, (candidates, ratio) in classic_map.items():
            for fname in candidates:
                fpath = os.path.join(folder, fname)
                if os.path.exists(fpath):
                    if self.load_sprite(key, fpath, max_height_ratio=ratio, force_rekey=force_rekey):
                        loaded.append(key)
                        used_files.add(os.path.abspath(fpath))
                        break

        valid_exts = (".png", ".jpg", ".jpeg", ".webp")
        for fname in sorted(os.listdir(folder)):
            if not fname.lower().endswith(valid_exts):
                continue
            fpath = os.path.abspath(os.path.join(folder, fname))
            if fpath in used_files:
                continue
            stem = os.path.splitext(fname)[0]
            if self.load_sprite(stem, fpath, max_height_ratio=0.52, force_rekey=force_rekey):
                loaded.append(stem)
                used_files.add(fpath)

        return loaded

    def _liquid_rubber_warp(self, name: str, rgba: np.ndarray, t: float, amp: float) -> np.ndarray:
        if amp < 0.35 or name not in self._warp_grids:
            return rgba
        xx, yy = self._warp_grids[name]
        mx = xx + np.sin(yy * 0.030 + t * 4.6) * amp
        my = yy + np.cos(xx * 0.022 + t * 3.4) * (amp * 0.45)
        return cv2.remap(
            rgba, mx, my,
            interpolation=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )

    def _blit_rgba_pro(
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
        glow_bgr=None,
        glow_strength: float = 0.0,
        shadow_offset: int = 0,
        blend_screen: bool = False,
    ) -> None:
        if opacity <= 0.01:
            return
        sh, sw = rgba.shape[:2]
        nw = max(4, int(sw * scale_x))
        nh = max(4, int(sh * scale_y))
        scaled = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_LINEAR)

        pad = int(max(nw, nh) * 0.28)
        padded = cv2.copyMakeBorder(scaled, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
        ph, pw = padded.shape[:2]
        M = cv2.getRotationMatrix2D((pw * 0.5, ph * 0.5), angle_deg, 1.0)
        rot = cv2.warpAffine(
            padded, M, (pw, ph),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )

        x0, y0 = int(cx - pw // 2), int(cy - ph // 2)
        x1, y1 = x0 + pw, y0 + ph
        cx0, cy0 = max(0, x0), max(0, y0)
        cx1, cy1 = min(self.w, x1), min(self.h, y1)
        if cx1 <= cx0 or cy1 <= cy0:
            return

        patch = rot[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
        raw_alpha = patch[:, :, 3].astype(np.float32) / 255.0
        bg_roi = canvas[cy0:cy1, cx0:cx1].astype(np.float32)

        if shadow_offset > 0 and not blend_screen:
            sh_mask = np.roll(np.roll(raw_alpha, shadow_offset, axis=0), shadow_offset, axis=1)
            sh_blur = cv2.GaussianBlur(sh_mask, (15, 15), 0)[..., None] * (0.38 * opacity)
            bg_roi = bg_roi * (1.0 - sh_blur)

        if glow_bgr is not None and glow_strength > 0.02:
            g_blur = cv2.GaussianBlur(raw_alpha, (0, 0), 11.0)[..., None]
            g_col = np.array(glow_bgr, dtype=np.float32).reshape(1, 1, 3)
            bg_roi = np.clip(bg_roi + g_col * g_blur * (glow_strength * opacity), 0, 255)

        alpha = raw_alpha[..., None] * float(opacity)
        fg = patch[:, :, :3].astype(np.float32)
        if tint_bgr is not None:
            tvec = np.array(tint_bgr, dtype=np.float32).reshape(1, 1, 3)
            fg = fg * 0.50 + tvec * 0.50

        if blend_screen:
            fg_n, bg_n = fg / 255.0, bg_roi / 255.0
            scr = (1.0 - (1.0 - fg_n) * (1.0 - bg_n)) * 255.0
            comp = scr * alpha + bg_roi * (1.0 - alpha)
        else:
            comp = fg * alpha + bg_roi * (1.0 - alpha)

        canvas[cy0:cy1, cx0:cx1] = np.clip(comp, 0, 255).astype(np.uint8)

    def render_act(
        self,
        bg_bgr: np.ndarray,
        act_idx: int,
        t: float,
        kick: float,
        harm: float,
        vocal: float,
        progress: float = 0.0,
        act_cfg: dict = None,
        instant: bool = False,
    ) -> np.ndarray:
        """
        Compone el Media Deck 2.5D con variacion automatica de estados:
        - Si hay 1 imagen: alterna presencia dramatica (entra en versos/coros, desaparece en respiros).
        - Si hay 2+ imagenes: rota y combina imagenes por ventanas temporales (`cycle_sec`)
          con coreografia cambiante (solo, duo tangente, espejo psicodelico, orbita climax).
        """
        if not self.deck_keys:
            return bg_bgr

        canvas = bg_bgr.copy()
        act_cfg = act_cfg or {}
        glow_col = act_cfg.get("accent", (240, 120, 255))
        glow_base = float(self.settings.get("glow_strength", 0.55)) * (0.65 + kick * 0.75)
        parallax_amt = float(self.settings.get("parallax_strength", 1.0))
        cycle_sec = max(6.0, float(self.settings.get("cycle_sec", 14.0)))
        blend_screen = bool(self.settings.get("blend_screen", False))

        # Respira y deja momentos puros de fisica en intros muy tempranas o pausas silenciosas
        if not instant and progress < 0.04 and vocal < 0.15:
            return canvas

        cam_dx = (np.sin(t * 0.52) * 38.0 + np.cos(t * 0.23) * 18.0) * parallax_amt
        cam_dy = (np.cos(t * 0.41) * 26.0 + np.sin(t * 0.19) * 14.0) * parallax_amt

        sx = 1.0 + kick * 0.14 - harm * 0.04
        sy = 1.0 - kick * 0.09 + harm * 0.06
        warp_amp = 1.8 + harm * 5.2 + vocal * 3.0

        # Seleccion dinamica de imagenes del Deck segun la ventana temporal actual
        non_eclipse = [k for k in self.deck_keys if k != "eclipse"] or list(self.deck_keys)
        slot = int(t // cycle_sec)
        slot_phase = (t % cycle_sec) / cycle_sec  # 0..1 dentro de la ventana
        # Suavizado de entrada y salida de cada ciclo para evitar cortes bruscos
        cycle_env = 1.0 if instant else float(np.clip(min(slot_phase / 0.12, (1.0 - slot_phase) / 0.12), 0.0, 1.0))

        primary_key = non_eclipse[slot % len(non_eclipse)]
        secondary_key = non_eclipse[(slot + 1) % len(non_eclipse)] if len(non_eclipse) > 1 else None

        # Modo coreografico ciclico (evita monotonia aunque solo haya 2 imagenes!)
        # 0 = Solo protagonista con ecos | 1 = Duo paralelo tangente | 2 = Espejo psicodelico | 3 = Orbita convergente
        choreo_mode = (act_idx + slot) % 4 if len(non_eclipse) >= 2 else (slot % 2) * 2

        # Eclipse de fondo si existe y estamos en Acto 3
        if "eclipse" in self.sprites and act_idx == 2:
            ecl = self._liquid_rubber_warp("eclipse", self.sprites["eclipse"], t * 0.55, 1.5 + kick * 4.5)
            es = 1.0 + kick * 0.18
            self._blit_rgba_pro(
                canvas, ecl,
                self.w * 0.5 + cam_dx * 0.35, self.h * 0.5 + cam_dy * 0.35,
                es, es, np.sin(t * 0.4) * 7.0,
                opacity=0.90, glow_bgr=glow_col, glow_strength=glow_base * 0.9,
            )

        # Renderizar imagen principal
        sp1 = self._liquid_rubber_warp(primary_key, self.sprites[primary_key], t, warp_amp)
        if choreo_mode == 0:
            px = self.w * 0.50 + np.sin(t * 0.92) * self.w * 0.12 + cam_dx
            py = self.h * 0.52 + np.cos(t * 1.35) * self.h * 0.09 + cam_dy
            ang1 = np.sin(t * 0.85) * 10.0 + kick * 4.5
        elif choreo_mode == 1:
            px = self.w * 0.28 + np.sin(t * 1.15) * self.w * 0.07 + cam_dx
            py = self.h * 0.54 + np.cos(t * 1.50) * self.h * 0.08 + cam_dy
            ang1 = np.sin(t * 1.05) * 9.0
        elif choreo_mode == 2:
            # Modo espejo psicodelico: dos copias simetricas respirando en screen
            px = self.w * 0.32 + np.sin(t * 0.9) * self.w * 0.06 + cam_dx
            py = self.h * 0.50 + np.cos(t * 1.2) * self.h * 0.08 + cam_dy
            ang1 = np.sin(t * 0.8) * 12.0
            sp1_flip = cv2.flip(sp1, 1)
            self._blit_rgba_pro(
                canvas, sp1_flip, self.w - px, py, sx * 0.92, sy * 0.92, -ang1,
                opacity=0.68 * cycle_env, glow_bgr=glow_col, glow_strength=glow_base * 0.7,
                blend_screen=True,
            )
        else:
            ot = t * 1.25
            px = self.w * 0.50 - np.cos(ot) * self.w * 0.23 + cam_dx
            py = self.h * 0.52 + np.sin(ot) * self.h * 0.14 + cam_dy
            ang1 = np.sin(ot) * 14.0

        # Ecos fantasmales sincronizados al stem vocal
        if vocal > 0.38:
            self.echo_trail.append((px, py, sx, sy, ang1))
            self.echo_trail = self.echo_trail[-5:]
        elif self.echo_trail and int(t * 30) % 4 == 0:
            self.echo_trail.pop(0)

        for idx_e, (ex, ey, esx, esy, eang) in enumerate(self.echo_trail):
            op = 0.16 * (idx_e + 1) / max(len(self.echo_trail), 1)
            self._blit_rgba_pro(
                canvas, sp1, ex - (idx_e + 1) * 13, ey, esx, esy, eang,
                opacity=op * cycle_env, tint_bgr=glow_col, blend_screen=True,
            )

        self._blit_rgba_pro(
            canvas, sp1, px, py, sx, sy, ang1,
            opacity=max(0.25, cycle_env), glow_bgr=glow_col, glow_strength=glow_base,
            shadow_offset=10, blend_screen=blend_screen,
        )

        # Renderizar imagen secundaria en modos Duo / Orbita
        if secondary_key and choreo_mode in (1, 3):
            sp2 = self._liquid_rubber_warp(secondary_key, self.sprites[secondary_key], t * 0.85, warp_amp * 0.85)
            if choreo_mode == 1:
                lx = self.w * 0.72 + np.cos(t * 0.88) * self.w * 0.07 + cam_dx * 0.72
                ly = self.h * 0.46 + np.sin(t * 1.22) * self.h * 0.09 + cam_dy * 0.72
                ang2 = -np.sin(t * 0.8) * 10.0
            else:
                ot = t * 1.25
                lx = self.w * 0.50 + np.cos(ot) * self.w * 0.23 + cam_dx * 0.72
                ly = self.h * 0.49 - np.sin(ot) * self.h * 0.14 + cam_dy * 0.72
                ang2 = -np.sin(ot) * 13.0

            self._blit_rgba_pro(
                canvas, sp2, lx, ly, sy, sx, ang2,
                opacity=max(0.22, cycle_env * 0.94), glow_bgr=glow_col, glow_strength=glow_base * 0.85,
                shadow_offset=8, blend_screen=blend_screen,
            )

        return canvas
