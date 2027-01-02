# (C) Rebeldia Cosmica | Cosmic-Generator V3.1 Sinestesica
# Studio-Grade Kinetic Typography Renderer Driven Exclusively by `LyricSynestheticBrain`:
#   - 6 Refined Studio Archetypes (chosen dynamically PER PHRASE by the Lyric Brain):
#       1. editorial_formula     - Clean white sans + large sculpted Serif Hero in 1 vivid accent color (La Formula / La Sesion)
#       2. sobremesa_gradient    - Bold display with silky vertical palette-to-white gradient + clean shadow (HISPA Sobremesa)
#       3. cyber_neon_glow       - Crisp white display with clean dual neon glow strictly BEHIND glyphs
#       4. frosted_editorial_plate - Subtle dark frosted acrylic glass with 1px hairline rim (auto-engaged on busy/bright frames)
#       5. electric_perimeter_arc  - High-voltage fractal arcs strictly masked to OUTER glyph perimeter (NEVER crosses letter centers!)
#       6. retro_prism_shadow    - Clean 3D extruded chromatic shadow + fine dark keyline
#   - 4 Kinesthetic Motion Choreographies (`rack_focus_emerge`, `stacked_poster_build`, `breath_expand`, `kinetic_punch_slide`)
#   - Live CV Negative-Space Placement (reads actual frame luminance/edges once per phrase -> locks cleanest zone)
#   - 1.5x Supersampled Anti-Aliased Sprites + Strict Zero Phrase Overlap + Balanced DP Wrapping (Zero Orphans)
#   - ZERO strikethrough flare lines, ZERO dirty scanlines!

import math
import cv2
import numpy as np
from PIL import Image, ImageDraw

from audio.lyrics_v2 import (
    balanced_wrap_words,
    resolve_font,
    _measure_tracked_word,
)
from audio.lyric_synesthetic_brain import (
    LyricSynestheticBrain,
    analyze_frame_negative_space,
)

TYPOGRAPHY_ARCHETYPES = {
    "editorial_formula": {
        "primary_font": "editorial_clean",
        "hero_font": "editorial_serif",
        "tracking": 0.05,
        "hero_scale": 1.44,
        "case": "original",
        "stroke_ratio": 0.0,
    },
    "sobremesa_gradient": {
        "primary_font": "geometric_bold",
        "hero_font": "monumental_display",
        "tracking": 0.09,
        "hero_scale": 1.28,
        "case": "upper",
        "stroke_ratio": 0.018,
    },
    "cyber_neon_glow": {
        "primary_font": "geometric_bold",
        "hero_font": "monumental_display",
        "tracking": 0.11,
        "hero_scale": 1.28,
        "case": "upper",
        "stroke_ratio": 0.025,
    },
    "frosted_editorial_plate": {
        "primary_font": "geometric_bold",
        "hero_font": "editorial_serif",
        "tracking": 0.08,
        "hero_scale": 1.32,
        "case": "upper",
        "stroke_ratio": 0.014,
    },
    "electric_perimeter_arc": {
        "primary_font": "monumental_display",
        "hero_font": "cyber_speed_italic",
        "tracking": 0.10,
        "hero_scale": 1.28,
        "case": "upper",
        "stroke_ratio": 0.032,
    },
    "retro_prism_shadow": {
        "primary_font": "retro_avantgarde",
        "hero_font": "monumental_display",
        "tracking": 0.09,
        "hero_scale": 1.26,
        "case": "upper",
        "stroke_ratio": 0.036,
    },
}


def _ease_out_back(u: float, overshoot: float = 0.95) -> float:
    u = float(np.clip(u, 0.0, 1.0))
    t = u - 1.0
    return 1.0 + (overshoot + 1.0) * (t ** 3) + overshoot * (t ** 2)


def _ease_out_cubic(u: float) -> float:
    u = float(np.clip(u, 0.0, 1.0))
    return 1.0 - (1.0 - u) ** 3


def _fractal_lightning_polyline(p0: tuple, p1: tuple, rng: np.random.RandomState, depth: int = 4, jitter: float = 0.24) -> list:
    pts = [np.array(p0, dtype=np.float32), np.array(p1, dtype=np.float32)]
    scale = float(jitter)
    for _ in range(depth):
        new_pts = [pts[0]]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            mid = 0.5 * (a + b)
            d = b - a
            length = float(np.hypot(d[0], d[1])) + 1e-5
            perp = np.array([-d[1] / length, d[0] / length], dtype=np.float32)
            new_pts.append(mid + perp * (rng.normal(0.0, 1.0) * length * scale))
            new_pts.append(b)
        pts = new_pts
        scale *= 0.62
    return pts


class KineticLyricsV3:
    """
    V3.1 Studio Kinetic Typography Renderer driven by an exclusive `LyricSynestheticBrain`.
    """

    def __init__(
        self,
        lyrics_path: str = None,
        audio_data: dict = None,
        fps: int = 24,
        visual_plan: dict = None,
        save_lyric_plan_path: str = None,
        lyric_brain: LyricSynestheticBrain = None,
        max_lines: int = 2,
        text_color_bgr: tuple = (248, 250, 255),
        primary_color_bgr: tuple = (255, 240, 0),
        secondary_color_bgr: tuple = (191, 44, 123),
        accent_color_bgr: tuple = (158, 30, 255),
        **legacy_kwargs,
    ):
        self.brain = lyric_brain if lyric_brain is not None else LyricSynestheticBrain(
            lyrics_path=lyrics_path,
            audio_data=audio_data,
            fps=fps,
            visual_plan=visual_plan,
            save_plan_path=save_lyric_plan_path,
        )
        self.segments = self.brain.segments
        self.warnings = self.brain.warnings
        self._enriched = self.brain.phrases
        self.max_lines = int(max_lines)
        self._audio_data = audio_data if isinstance(audio_data, dict) else {}
        self._fps = max(1, int(fps))
        self._smooth_f0 = 0.5
        self._last_draw_t = None

        self.text_rgb = (int(text_color_bgr[2]), int(text_color_bgr[1]), int(text_color_bgr[0]))
        self.pri_rgb = (int(primary_color_bgr[2]), int(primary_color_bgr[1]), int(primary_color_bgr[0]))
        self.sec_rgb = (int(secondary_color_bgr[2]), int(secondary_color_bgr[1]), int(secondary_color_bgr[0]))
        self.acc_rgb = (int(accent_color_bgr[2]), int(accent_color_bgr[1]), int(accent_color_bgr[0]))

        self._word_sprite_cache = {}
        self._phrase_zone_lock = {}  # Locks live CV negative-space choice per phrase so text never jitters!

    def _sample_audio_curve(self, key: str, t: float, default: float) -> float:
        arr = self._audio_data.get(key)
        if arr is None:
            return float(default)
        try:
            n = len(arr)
            if n == 0:
                return float(default)
            idx = max(0, min(n - 1, int(round(float(t) * self._fps))))
            val = float(arr[idx])
            return val if math.isfinite(val) else float(default)
        except Exception:
            return float(default)

    @staticmethod
    def _blit_rear_harmonic_glow(
        canvas_f32: np.ndarray,
        core_mask: np.ndarray,
        x_left: int,
        y_top: int,
        pri_bgr: tuple,
        acc_bgr: tuple,
        glow_strength: float,
        is_hero: bool,
        safe_bounds: tuple = None,
        res_scale: float = 1.0,
    ):
        """
        Soft synesthetic harmonic aura strictly BEHIND actively sung letters.
        Clamped cleanly inside `safe_bounds` so glow pixels never bleed outside safe zones!
        """
        if glow_strength <= 0.03:
            return
        ch, cw = canvas_f32.shape[:2]
        sh, sw = core_mask.shape[:2]
        rs = float(np.clip(res_scale, 0.85, 2.2))
        pad = int(round((16 if is_hero else 12) * rs))
        rx0 = max(0, x_left - pad)
        ry0 = max(0, y_top - pad)
        rx1 = min(cw, x_left + sw + pad)
        ry1 = min(ch, y_top + sh + pad)
        if safe_bounds is not None:
            sb_l, sb_t, sb_r, sb_b = safe_bounds
            rx0 = max(rx0, int(sb_l))
            ry0 = max(ry0, int(sb_t))
            rx1 = min(rx1, int(sb_r))
            ry1 = min(ry1, int(sb_b))
        rw, rh = rx1 - rx0, ry1 - ry0
        if rw <= 4 or rh <= 4:
            return

        # Place core_mask into ROI
        mask_roi = np.zeros((rh, rw), dtype=np.float32)
        cx0 = max(rx0, x_left)
        cy0 = max(ry0, y_top)
        cx1 = min(rx1, x_left + sw)
        cy1 = min(ry1, y_top + sh)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        mask_roi[cy0 - ry0:cy1 - ry0, cx0 - rx0:cx1 - rx0] = core_mask[cy0 - y_top:cy1 - y_top, cx0 - x_left:cx1 - x_left]

        sig = (7.5 if is_hero else 5.2) * rs
        halo = cv2.GaussianBlur(mask_roi, (0, 0), sig)
        # Taper halo smoothly at ROI edges to prevent any hard clipping at safe_bounds
        if rw > 8 and rh > 8:
            fe_x = np.minimum(np.linspace(0.0, 1.0, rw, dtype=np.float32), np.linspace(1.0, 0.0, rw, dtype=np.float32))
            fe_y = np.minimum(np.linspace(0.0, 1.0, rh, dtype=np.float32), np.linspace(1.0, 0.0, rh, dtype=np.float32))
            edge_w = np.clip(fe_x * 6.0, 0.0, 1.0)[None, :] * np.clip(fe_y * 6.0, 0.0, 1.0)[:, None]
            halo = halo * edge_w

        col = np.array(acc_bgr if is_hero else pri_bgr, dtype=np.float32).reshape(1, 1, 3)
        gain = float(np.clip(glow_strength, 0.0, 0.58))
        canvas_f32[ry0:ry1, rx0:rx1] += halo[..., None] * col * gain

    @staticmethod
    def _format_tok(tok: str, archetype: str, is_hero: bool) -> str:
        t = tok.strip()
        if archetype == "editorial_formula":
            # La Formula signature: crisp clean sentence/lowercase sans paired with UPPERCASE SERIF HERO!
            return t.upper() if is_hero else t
        return t.upper()

    def _draw_tracked_text_pil(self, draw: ImageDraw.ImageDraw, x0: float, y0: float, text: str,
                               font, track_px: float, fill: tuple, stroke_width: int = 0, stroke_fill=None):
        cx = float(x0)
        for ci, ch in enumerate(text):
            if stroke_width > 0 and stroke_fill is not None:
                draw.text((cx, y0), ch, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)
            else:
                draw.text((cx, y0), ch, font=font, fill=fill)
            bb = draw.textbbox((0, 0), ch, font=font)
            cx += max(2.0, float(bb[2] - bb[0])) + (track_px if ci < len(text) - 1 else 0.0)

    def _get_word_sprite(self, text: str, archetype: str, font_key: str, font_size: int, track_px: float,
                         is_hero: bool, is_echo: bool, pri_rgb: tuple, sec_rgb: tuple, acc_rgb: tuple):
        """
        1.5x Supersampled Studio Sprite:
          Returns (bgr, alpha, core_mask, outer_anchors, tw, pad, th).
        """
        q = lambda c: (int(c[0] // 8) * 8, int(c[1] // 8) * 8, int(c[2] // 8) * 8)
        key = (text, archetype, font_key, font_size, round(track_px, 1), is_hero, is_echo, q(pri_rgb), q(sec_rgb), q(acc_rgb))
        cached = self._word_sprite_cache.get(key)
        if cached is not None:
            return cached

        SS = 1.5
        fs_s = max(16, int(round(font_size * SS)))
        tr_s = float(track_px * SS)
        font = resolve_font(font_key, fs_s)

        tmp = ImageDraw.Draw(Image.new("L", (4, 4), 0))
        tw_s = _measure_tracked_word(tmp, text, font, tr_s)
        bb_ref = tmp.textbbox((0, 0), "ÁÉÍÓÚÑgjpqy", font=font)
        th_s = max(fs_s, int(bb_ref[3] - bb_ref[1]) + 10)

        pad_s = max(34, int(fs_s * 0.58))
        cw_s = int(math.ceil(tw_s)) + pad_s * 2
        ch_s = int(th_s) + pad_s * 2
        cx = float(pad_s)
        cy = float(pad_s - bb_ref[1] * 0.34)

        spec = TYPOGRAPHY_ARCHETYPES.get(archetype, TYPOGRAPHY_ARCHETYPES["editorial_formula"])
        sw_px = max(0, int(round(fs_s * spec["stroke_ratio"])))

        out_bgr = np.zeros((ch_s, cw_s, 3), dtype=np.float32)
        out_a = np.zeros((ch_s, cw_s, 1), dtype=np.float32)

        def _over(layer_rgba: np.ndarray, blur_sig: float = 0.0, alpha_gain: float = 1.0, additive: bool = False):
            nonlocal out_bgr, out_a
            arr = layer_rgba.astype(np.float32)
            if blur_sig > 0.2:
                arr = cv2.GaussianBlur(arr, (0, 0), blur_sig)
            la = np.clip((arr[:, :, 3:4] / 255.0) * float(alpha_gain), 0.0, 1.0)
            lbgr = arr[:, :, :3][:, :, ::-1] * la
            if additive:
                out_bgr = out_bgr + lbgr
                out_a = np.clip(out_a + la * (1.0 - out_a) * 0.80, 0.0, 1.0)
            else:
                out_bgr = lbgr + out_bgr * (1.0 - la)
                out_a = np.clip(la + out_a * (1.0 - la), 0.0, 1.0)

        # ---- LAYER 1: CLEAN AMBIENT / 3D SHADOW ----
        if archetype == "retro_prism_shadow":
            sh_d = Image.new("RGBA", (cw_s, ch_s), (0, 0, 0, 0))
            self._draw_tracked_text_pil(ImageDraw.Draw(sh_d), cx + fs_s * 0.11, cy + fs_s * 0.12, text, font, tr_s, (4, 2, 10, 235))
            _over(np.array(sh_d), blur_sig=fs_s * 0.10)
            extr_im = Image.new("RGBA", (cw_s, ch_s), (0, 0, 0, 0))
            ed = ImageDraw.Draw(extr_im)
            steps = 6 if is_hero else 4
            ext_col = acc_rgb if is_hero else sec_rgb
            for si in range(steps, 0, -1):
                ox, oy = si * max(1.5, fs_s * 0.018), si * max(1.5, fs_s * 0.020)
                c_step = tuple(int(np.clip(ext_col[k] * (0.48 + 0.52 * (1.0 - si / (steps + 1))), 0, 255)) for k in range(3))
                self._draw_tracked_text_pil(ed, cx + ox, cy + oy, text, font, tr_s, (*c_step, 245))
            _over(np.array(extr_im), blur_sig=0.4)
        else:
            # Refined soft ambient cinema shadow (lifts text cleanly without hard black outline!)
            sh_im = Image.new("RGBA", (cw_s, ch_s), (0, 0, 0, 0))
            sh_off_y = fs_s * (0.055 if archetype == "editorial_formula" else 0.070)
            sh_off_x = fs_s * (0.025 if archetype == "editorial_formula" else 0.045)
            self._draw_tracked_text_pil(ImageDraw.Draw(sh_im), cx + sh_off_x, cy + sh_off_y, text, font, tr_s, (2, 2, 8, 245))
            _over(np.array(sh_im), blur_sig=max(4.5, fs_s * 0.16), alpha_gain=0.92)

        # ---- LAYER 2: REAR ATMOSPHERIC GLOW (STRICTLY BEHIND LETTERS!) ----
        glow_col = acc_rgb if is_hero else pri_rgb
        if archetype in ("cyber_neon_glow", "electric_perimeter_arc"):
            gw_im = Image.new("RGBA", (cw_s, ch_s), (0, 0, 0, 0))
            self._draw_tracked_text_pil(ImageDraw.Draw(gw_im), cx, cy, text, font, tr_s, (*glow_col, 255), stroke_width=max(2, sw_px + 2), stroke_fill=(*glow_col, 255))
            _over(np.array(gw_im), blur_sig=max(9.0, fs_s * 0.28), alpha_gain=0.78 if is_hero else 0.52, additive=True)

            gn_im = Image.new("RGBA", (cw_s, ch_s), (0, 0, 0, 0))
            self._draw_tracked_text_pil(ImageDraw.Draw(gn_im), cx, cy, text, font, tr_s, (*pri_rgb, 255))
            _over(np.array(gn_im), blur_sig=max(2.6, fs_s * 0.08), alpha_gain=0.65 if is_hero else 0.42, additive=True)
        elif archetype == "editorial_formula" and is_hero:
            # Whisper-soft color aura behind the vivid Serif Hero word (La Formula / La Sesion polish)
            gw_im = Image.new("RGBA", (cw_s, ch_s), (0, 0, 0, 0))
            self._draw_tracked_text_pil(ImageDraw.Draw(gw_im), cx, cy, text, font, tr_s, (*pri_rgb, 255))
            _over(np.array(gw_im), blur_sig=max(10.0, fs_s * 0.30), alpha_gain=0.40, additive=True)
        elif archetype == "sobremesa_gradient":
            gw_im = Image.new("RGBA", (cw_s, ch_s), (0, 0, 0, 0))
            self._draw_tracked_text_pil(ImageDraw.Draw(gw_im), cx, cy, text, font, tr_s, (*pri_rgb, 255))
            _over(np.array(gw_im), blur_sig=max(8.0, fs_s * 0.24), alpha_gain=0.35 if is_hero else 0.20, additive=True)

        # ---- LAYER 3: RAZOR-SHARP CLEAN FOREGROUND (EDITORIAL CONTRAST / SILKY VERTICAL GRADIENT) ----
        fg_im = Image.new("RGBA", (cw_s, ch_s), (0, 0, 0, 0))
        core_only = Image.new("L", (cw_s, ch_s), 0)
        self._draw_tracked_text_pil(ImageDraw.Draw(core_only), cx, cy, text, font, tr_s, 255)

        if is_echo:
            core_fill = (int(pri_rgb[0] * 0.35 + 165), int(pri_rgb[1] * 0.35 + 165), int(pri_rgb[2] * 0.35 + 165), 255)
            stroke_c = None
        elif archetype == "editorial_formula":
            # La Formula signature: crisp pure white sans + ONE vivid luminous palette color on the Serif Hero!
            if is_hero:
                # Bright vivid primary-cyan or electric-accent (boosted cleanly for dark cosmos legibility!)
                hc = tuple(int(np.clip(pri_rgb[k] * 0.78 + 76, 0, 255)) for k in range(3))
                core_fill = (*hc, 255)
            else:
                core_fill = (250, 251, 255, 255)
            stroke_c = None
        elif archetype == "sobremesa_gradient":
            core_fill = (255, 255, 255, 255)
            stroke_c = (6, 5, 16, 180) if sw_px > 0 else None
        else:
            core_fill = (255, 255, 255, 255)
            stroke_c = (6, 5, 16, 215) if sw_px > 0 else None

        self._draw_tracked_text_pil(ImageDraw.Draw(fg_im), cx, cy, text, font, tr_s, core_fill, stroke_width=sw_px if stroke_c else 0, stroke_fill=stroke_c)
        fg_np = np.array(fg_im, dtype=np.float32)

        # Silky vertical color-to-white studio gradient (inspired directly by HISPA Sobremesa title cards!)
        if archetype == "sobremesa_gradient" or (is_hero and archetype in ("cyber_neon_glow", "electric_perimeter_arc", "frosted_editorial_plate")):
            gy = np.linspace(0.0, 1.0, ch_s, dtype=np.float32)[:, None, None]
            # Normalize gradient strictly inside the vertical span of the glyphs
            y_top_f = max(0.0, (pad_s - 4) / max(ch_s, 1.0))
            y_bot_f = min(1.0, (ch_s - pad_s + 4) / max(ch_s, 1.0))
            u_y = np.clip((gy - y_top_f) / max(y_bot_f - y_top_f, 0.1), 0.0, 1.0)
            top_c = np.array(acc_rgb if (is_hero and archetype != "sobremesa_gradient") else pri_rgb, dtype=np.float32).reshape(1, 1, 3)
            # Blend from vivid saturated neon at top -> crisp luminous white at bottom!
            top_c = np.clip(top_c * 0.88 + 45.0, 0.0, 255.0)
            bot_c = np.array([255.0, 255.0, 255.0], dtype=np.float32).reshape(1, 1, 3)
            grad_rgb = (top_c * (1.0 - np.power(u_y, 0.85)) + bot_c * np.power(u_y, 0.85)) / 255.0
            fg_np[:, :, :3] *= grad_rgb

        _over(fg_np, blur_sig=0.0)

        cw_1 = max(2, int(round(cw_s / SS)))
        ch_1 = max(2, int(round(ch_s / SS)))
        bgr_1 = cv2.resize(out_bgr, (cw_1, ch_1), interpolation=cv2.INTER_AREA)
        a_1 = cv2.resize(out_a, (cw_1, ch_1), interpolation=cv2.INTER_AREA)
        cm_1 = cv2.resize(np.array(core_only, dtype=np.float32) / 255.0, (cw_1, ch_1), interpolation=cv2.INTER_AREA)
        if a_1.ndim == 2:
            a_1 = a_1[..., None]

        # Extract OUTER perimeter anchors (dilated 4px outside the letter body!) so electric arcs
        # hug the outside silhouette and NEVER obscure or strike through the center of any letter!
        cm_u8 = (cm_1 > 0.35).astype(np.uint8) * 255
        dil_outer = cv2.dilate(cm_u8, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        outer_ring = cv2.subtract(dil_outer, cv2.dilate(cm_u8, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))))
        ey, ex = np.where(outer_ring > 0)
        if len(ex) > 0:
            order_x = np.argsort(ex)
            ex, ey = ex[order_x], ey[order_x]
            n_anc = min(44, len(ex))
            idxs_a = np.linspace(0, len(ex) - 1, n_anc).astype(np.int32)
            anchors = np.stack([ex[idxs_a].astype(np.float32), ey[idxs_a].astype(np.float32)], axis=-1)
        else:
            anchors = np.zeros((0, 2), dtype=np.float32)

        if len(self._word_sprite_cache) > 260:
            self._word_sprite_cache.clear()
        val = (bgr_1.astype(np.float32), a_1.astype(np.float32), cm_1.astype(np.float32), anchors, float(tw_s / SS), int(round(pad_s / SS)), int(round(th_s / SS)))
        self._word_sprite_cache[key] = val
        return val

    # ==========================================================================
    # OUTER-PERIMETER-ONLY ELECTRIC PLASMA ARCS (STRICTLY MASKED OUTSIDE LETTERS!)
    # ==========================================================================
    @staticmethod
    def _draw_perimeter_electric_arcs(
        canvas_f32: np.ndarray,
        core_mask: np.ndarray,
        anchors: np.ndarray,
        bx: int, by: int,
        pri_bgr: tuple, acc_bgr: tuple,
        intensity: float,
        t: float,
        is_hero: bool,
        word_seed: int = 0,
    ):
        """
        High-voltage fractal lightning arcs strictly constrained to the OUTER PERIMETER of letters:
        Multiplies the bolt layer by `(1 - core_mask)` so rays NEVER cross over or cross out the glyphs!
        """
        if len(anchors) < 4 or intensity <= 0.10:
            return
        H, W = canvas_f32.shape[:2]
        sh, sw = core_mask.shape[:2]
        pad = 28
        rx0, ry0 = max(0, bx - pad), max(0, by - pad)
        rx1, ry1 = min(W, bx + sw + pad), min(H, by + sh + pad)
        rw, rh = rx1 - rx0, ry1 - ry0
        if rw <= 8 or rh <= 8:
            return

        tick = int(math.floor(t * 12.0))
        rng = np.random.RandomState((word_seed * 1009 + tick * 7919) % (2**31 - 1))
        ox, oy = bx - rx0, by - ry0

        bolt_core = np.zeros((rh, rw), dtype=np.float32)
        bolt_mid = np.zeros((rh, rw, 3), dtype=np.float32)
        bolt_wide = np.zeros((rh, rw, 3), dtype=np.float32)

        c_pri = np.array(pri_bgr, dtype=np.float32)
        c_acc = np.array(acc_bgr, dtype=np.float32)
        col_main = tuple(float(v) for v in np.clip(c_pri * 0.90 + np.array([50.0, 25.0, 0.0]), 0, 255))
        col_fork = tuple(float(v) for v in np.clip(c_acc * 0.85 + c_pri * 0.20, 0, 255))

        # Word center to gently bias lightning arcs OUTWARD from the glyph body
        mid_y = sh * 0.5 + oy
        n_anc = len(anchors)
        n_arcs = max(2, min(7, int(round((4 if is_hero else 2) * (0.65 + 0.65 * intensity)))))

        for ai in range(n_arcs):
            i0 = int(rng.randint(0, max(1, n_anc - 3)))
            span = int(rng.randint(max(2, n_anc // 12), max(4, n_anc // 4)))
            i1 = min(n_anc - 1, i0 + span)
            p0 = (float(anchors[i0, 0] + ox), float(anchors[i0, 1] + oy))
            p1 = (float(anchors[i1, 0] + ox), float(anchors[i1, 1] + oy))
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 9.0:
                continue

            # Bow midpoint slightly outward (away from letter vertical center)
            out_dir = -1.0 if (0.5 * (p0[1] + p1[1]) <= mid_y) else 1.0
            pm_bow = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]) + out_dir * rng.uniform(6.0, 14.0))
            pts = _fractal_lightning_polyline(p0, pm_bow, rng, depth=3, jitter=0.22) + _fractal_lightning_polyline(pm_bow, p1, rng, depth=3, jitter=0.22)[1:]
            poly = np.array(pts, dtype=np.int32).reshape((-1, 1, 2))
            arc_c = col_fork if (is_hero and ai % 2 == 0) else col_main

            cv2.polylines(bolt_wide, [poly], False, arc_c, 5, cv2.LINE_AA)
            cv2.polylines(bolt_mid, [poly], False, arc_c, 2, cv2.LINE_AA)
            cv2.polylines(bolt_core, [poly], False, 0.95, 1, cv2.LINE_AA)

            # Short outward corona whisker flying off the outer edge
            if is_hero:
                pm = pts[len(pts) // 2]
                ang_f = (-math.pi * 0.5 if out_dir < 0 else math.pi * 0.5) + float(rng.uniform(-0.85, 0.85))
                len_f = float(rng.uniform(12.0, 28.0)) * (0.7 + 0.4 * intensity)
                pf = (float(pm[0] + math.cos(ang_f) * len_f), float(pm[1] + math.sin(ang_f) * len_f))
                f_poly = np.array(_fractal_lightning_polyline((float(pm[0]), float(pm[1])), pf, rng, depth=3, jitter=0.26), dtype=np.int32).reshape((-1, 1, 2))
                cv2.polylines(bolt_wide, [f_poly], False, col_fork, 4, cv2.LINE_AA)
                cv2.polylines(bolt_mid, [f_poly], False, col_fork, 1, cv2.LINE_AA)
                cv2.polylines(bolt_core, [f_poly], False, 0.72, 1, cv2.LINE_AA)

        # Build inverse glyph core mask inside ROI so arcs stay 100% OUTSIDE the crisp letters!
        outer_allow = np.ones((rh, rw), dtype=np.float32)
        cx0, cy0 = max(0, ox), max(0, oy)
        cx1, cy1 = min(rw, ox + sw), min(rh, oy + sh)
        if cx1 > cx0 and cy1 > cy0:
            cm_crop = core_mask[cy0 - oy:cy1 - oy, cx0 - ox:cx1 - ox]
            cm_soft = cv2.GaussianBlur(cm_crop, (5, 5), 1.2)
            outer_allow[cy0:cy1, cx0:cx1] = np.clip(1.0 - cm_soft * 1.25, 0.0, 1.0)

        wide_blur = cv2.GaussianBlur(bolt_wide, (0, 0), 6.5)
        mid_blur = cv2.GaussianBlur(bolt_mid, (0, 0), 1.8)
        core_rgb = bolt_core[..., None] * np.array([255.0, 254.0, 255.0], dtype=np.float32).reshape(1, 1, 3)

        # Keep soft atmospheric wide corona around edge, strictly mask sharp bolts outside letter interiors!
        gain = float(np.clip(intensity, 0.0, 1.10))
        electric_add = (wide_blur * 0.48 + (mid_blur * 0.85 + core_rgb * 0.92) * outer_allow[..., None]) * gain
        canvas_f32[ry0:ry1, rx0:rx1] += electric_add

    # ==========================================================================
    # SLEEK DARK FROSTED EDITORIAL GLASS PLATE (ONLY WHEN BACKGROUND IS BUSY!)
    # ==========================================================================
    @staticmethod
    def _draw_frosted_editorial_plate(
        canvas_f32: np.ndarray, x0: int, y0: int, x1: int, y1: int,
        pri_bgr: tuple, acc_bgr: tuple, alpha: float,
    ):
        if alpha <= 0.02 or x1 <= x0 + 8 or y1 <= y0 + 8:
            return
        H, W = canvas_f32.shape[:2]
        pad = 22
        rx0, ry0 = max(0, x0 - pad), max(0, y0 - pad)
        rx1, ry1 = min(W, x1 + pad), min(H, y1 + pad)
        rw, rh = rx1 - rx0, ry1 - ry0
        if rw <= 8 or rh <= 8:
            return

        lx0, ly0, lx1, ly1 = x0 - rx0, y0 - ry0, x1 - rx0, y1 - ry0
        r_c = min(14, max(4, (ly1 - ly0) // 5))
        # Clean rounded editorial pill/card (zero arcade skew!)
        mask = np.zeros((rh, rw), dtype=np.float32)
        cv2.rectangle(mask, (lx0 + r_c, ly0), (lx1 - r_c, ly1), 1.0, -1)
        cv2.rectangle(mask, (lx0, ly0 + r_c), (lx1, ly1 - r_c), 1.0, -1)
        for cx_c, cy_c in [(lx0 + r_c, ly0 + r_c), (lx1 - r_c, ly0 + r_c), (lx0 + r_c, ly1 - r_c), (lx1 - r_c, ly1 - r_c)]:
            cv2.circle(mask, (cx_c, cy_c), r_c, 1.0, -1, cv2.LINE_AA)
        mask_s = cv2.GaussianBlur(mask, (3, 3), 0.7)[..., None]

        # Refined 1px hairline luminous edge around the frosted dark glass
        edge_m = cv2.subtract(cv2.dilate(mask, np.ones((3, 3), np.float32)), mask)[..., None]
        roi = canvas_f32[ry0:ry1, rx0:rx1]
        frosted = cv2.GaussianBlur(roi, (0, 0), 14.0) * 0.36 + np.array([14.0, 10.0, 22.0], dtype=np.float32).reshape(1, 1, 3)

        gx = np.linspace(0.0, 1.0, rw, dtype=np.float32)[None, :, None]
        rim_col = (np.array(pri_bgr, dtype=np.float32).reshape(1, 1, 3) * (1.0 - gx) + np.array(acc_bgr, dtype=np.float32).reshape(1, 1, 3) * gx) * 0.85

        pa = mask_s * (0.76 * alpha)
        out = roi * (1.0 - pa) + frosted * pa + edge_m * rim_col * (0.55 * alpha)
        canvas_f32[ry0:ry1, rx0:rx1] = out

    @staticmethod
    def _apply_liquid_evaporate(spr_bgr, spr_a, dissolve_amt, t):
        if dissolve_amt <= 0.05:
            return spr_bgr, spr_a
        sh, sw = spr_bgr.shape[:2]
        yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
        amp = dissolve_amt * 10.0
        dx = np.sin(yy * 0.22 - t * 10.0) * amp
        dy = -dissolve_amt * 6.0
        wb = cv2.remap(spr_bgr, np.clip(xx + dx, 0, sw - 1).astype(np.float32), np.clip(yy + dy, 0, sh - 1).astype(np.float32), interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        wa = cv2.remap(spr_a, np.clip(xx + dx, 0, sw - 1).astype(np.float32), np.clip(yy + dy, 0, sh - 1).astype(np.float32), interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        sig = 0.6 + dissolve_amt * 2.8
        wb = cv2.GaussianBlur(wb, (0, 0), sig)
        wa = cv2.GaussianBlur(wa, (0, 0), sig)
        if wa.ndim == 2:
            wa = wa[..., None]
        return wb, wa

    @staticmethod
    def _blit_premul(canvas_f32, spr_bgr, spr_a, x_left, y_top, alpha_mul=1.0):
        if alpha_mul <= 0.01:
            return
        ch, cw = canvas_f32.shape[:2]
        sh, sw = spr_bgr.shape[:2]
        x0, y0 = max(0, x_left), max(0, y_top)
        x1, y1 = min(cw, x_left + sw), min(ch, y_top + sh)
        if x1 <= x0 or y1 <= y0:
            return
        sx0, sy0 = x0 - x_left, y0 - y_top
        sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
        a = np.clip(spr_a[sy0:sy1, sx0:sx1] * float(alpha_mul), 0.0, 1.0)
        fg = spr_bgr[sy0:sy1, sx0:sx1] * float(alpha_mul)
        roi = canvas_f32[y0:y1, x0:x1]
        canvas_f32[y0:y1, x0:x1] = fg + roi * (1.0 - a)

    def _active_phrases(self, t: float) -> list:
        """V3.7 Zero-Amputation Gating:
        Keeps current active phrase plus (if in final <=0.36s handoff) the previous phrase
        marked with `_exiting_handoff=True` so its final word finishes cleanly while lifting out of the way!"""
        cands = [p for p in self._enriched if p["start"] - 0.08 <= t <= p["hard_end"]]
        if len(cands) <= 1:
            for c in cands:
                c["_exiting_handoff"] = False
            return cands
        non_echo = [p for p in cands if not p["is_echo"]]
        echoes = [p for p in cands if p["is_echo"]]
        out = []
        if len(non_echo) >= 2:
            prev_p = dict(non_echo[-2])
            cur_p = dict(non_echo[-1])
            cur_p["_exiting_handoff"] = False
            # Only keep outgoing phrase during a brief <=0.24s opposite-side handoff; otherwise cut cleanly!
            if (t - float(cur_p["start"])) <= 0.24:
                prev_p["_exiting_handoff"] = True
                out.extend([prev_p, cur_p])
            else:
                out.append(cur_p)
        elif non_echo:
            cur_p = dict(non_echo[-1])
            cur_p["_exiting_handoff"] = False
            out.append(cur_p)
        if echoes:
            ec = dict(echoes[-1])
            ec["_exiting_handoff"] = False
            out.append(ec)
        return out


    def compute_rack_focus_demand(self, t: float) -> float:
        """
        Shared Optical Rack-Focus signal in [0..1]:
        Rises smoothly when an intimate/editorial vocal phrase (`editorial_formula`, `sobremesa_gradient`,
        or `rack_focus_emerge`) is actively speaking, asking the camera lens to softly pull bokeh onto
        the 3D background while the typography snaps into crisp foreground focus!
        """
        active = self._active_phrases(t)
        if not active:
            return 0.0
        demand = 0.0
        for ph in active:
            if ph.get("is_echo"):
                continue
            arch = ph.get("archetype", "editorial_formula")
            mot = ph.get("motion", "rack_focus_emerge")
            st, en = float(ph["start"]), float(ph["hard_end"])
            u_in = float(np.clip((t - (st - 0.10)) / 0.30, 0.0, 1.0))
            u_out = float(np.clip((en - t) / 0.30, 0.0, 1.0))
            env = min(u_in, u_out)
            env = env * env * (3.0 - 2.0 * env)
            if arch == "editorial_formula" or mot == "rack_focus_emerge":
                demand = max(demand, env * 0.88)
            elif arch == "sobremesa_gradient":
                demand = max(demand, env * 0.52)
            else:
                demand = max(demand, env * 0.28)
        return float(np.clip(demand, 0.0, 1.0))

    def draw(
        self,
        frame_bgr: np.ndarray,
        t: float,
        vocal: float = 0.5,
        vocal_attack: float = 0.0,
        drums_hit: float = 0.0,
        snare_hit: float = None,
        other: float = 0.5,
        vocal_f0: float = None,
        beat_phase: float = 0.0,
        accent_bgr: tuple = None,
        primary_bgr: tuple = None,
        secondary_bgr: tuple = None,
        archetype_override: str = None,
        cam_pan: tuple = (0.0, 0.0),
        vocal_vibrato: float = None,
        vocal_f0_stability: float = None,
        harmonic_flux: float = None,
        buildup_tension: float = None,
        **legacy_kwargs,
    ) -> np.ndarray:
        active_list = self._active_phrases(t)
        if not active_list:
            return frame_bgr

        # Auto-enrich optional musical micro-signals from attached audio_data ONLY when caller omitted them (None)
        v_vib = float(vocal_vibrato) if vocal_vibrato is not None else self._sample_audio_curve("vocal_vibrato", t, 0.0)
        v_stab = float(vocal_f0_stability) if vocal_f0_stability is not None else self._sample_audio_curve("vocal_f0_stability", t, 0.5)
        h_flux = float(harmonic_flux) if harmonic_flux is not None else self._sample_audio_curve("harmonic_flux", t, 0.0)
        b_tens = float(buildup_tension) if buildup_tension is not None else self._sample_audio_curve("buildup_tension", t, 0.0)
        snare_hit = float(snare_hit) if snare_hit is not None else self._sample_audio_curve("snare_hit", t, 0.0)
        vocal_f0 = float(vocal_f0) if vocal_f0 is not None else self._sample_audio_curve("vocal_f0", t, 0.5)

        # Damped smooth pitch contour on sequential playback; instant snap on seek/same-t comparisons
        f0_target = float(np.clip(vocal_f0, 0.0, 1.0))
        if self._last_draw_t is None or abs(float(t) - self._last_draw_t) < 1e-4 or abs(float(t) - self._last_draw_t) > 0.25:
            self._smooth_f0 = f0_target
        else:
            self._smooth_f0 += (f0_target - self._smooth_f0) * 0.42
        self._last_draw_t = float(t)
        smooth_f0 = self._smooth_f0

        pri_bgr = primary_bgr if primary_bgr is not None else (self.pri_rgb[2], self.pri_rgb[1], self.pri_rgb[0])
        sec_bgr = secondary_bgr if secondary_bgr is not None else (self.sec_rgb[2], self.sec_rgb[1], self.sec_rgb[0])
        acc_bgr = accent_bgr if accent_bgr is not None else (self.acc_rgb[2], self.acc_rgb[1], self.acc_rgb[0])
        pri_rgb = (int(pri_bgr[2]), int(pri_bgr[1]), int(pri_bgr[0]))
        sec_rgb = (int(sec_bgr[2]), int(sec_bgr[1]), int(sec_bgr[0]))
        acc_rgb = (int(acc_bgr[2]), int(acc_bgr[1]), int(acc_bgr[0]))

        h, w = frame_bgr.shape[:2]
        is_portrait = h > w
        canvas = frame_bgr.astype(np.float32)

        for ph in active_list:
            st, en = ph["start"], ph["hard_end"]
            fade_out = float(np.clip((en - t) / 0.24, 0.0, 1.0))
            e_out = 1.0 - (1.0 - fade_out) ** 2
            if e_out <= 0.01:
                continue
            dissolve_amt = float(np.clip(1.0 - fade_out, 0.0, 1.0))

            p_idx = ph["idx"]
            is_echo = ph["is_echo"]
            words = ph["words"]
            hero_set = set(ph["hero_indices"])
            motion = ph["motion"]
            exit_fx = ph["exit_fx"]

            # Live Computer-Vision Negative-Space Lock + STRICT ZERO-COLLISION AGAINST PREVIOUS PHRASE!
            z_info = self._phrase_zone_lock.get(p_idx)
            if z_info is None:
                pref_s = ph.get("prefer_side")
                prev_z = self._phrase_zone_lock.get(p_idx - 1)
                if prev_z is not None and not is_portrait:
                    # Force opposite horizontal side when previous phrase was on left/right so handoffs NEVER collide!
                    if "left" in prev_z["zone"]:
                        pref_s = "right"
                    elif "right" in prev_z["zone"]:
                        pref_s = "left"
                z_info = analyze_frame_negative_space(frame_bgr, is_portrait=is_portrait, prefer_side=pref_s)
                if prev_z is not None and not is_portrait and z_info["zone"] == prev_z["zone"]:
                    z_info = dict(z_info)
                    z_info["zone"] = "right_editorial" if "left" in prev_z["zone"] else "left_editorial"
                self._phrase_zone_lock[p_idx] = z_info

            # Resolve phrase archetype from Lyric Brain (or auto-switch to frosted_editorial_plate if frame is too bright!)
            active_arch = archetype_override if (archetype_override in TYPOGRAPHY_ARCHETYPES) else ph["archetype"]
            if archetype_override is None and z_info["needs_frosted_plate"] and active_arch == "editorial_formula" and not is_echo:
                active_arch = "frosted_editorial_plate"

            arch_spec = TYPOGRAPHY_ARCHETYPES[active_arch]
            p_font = arch_spec["primary_font"]
            h_font = arch_spec["hero_font"]
            tr_ratio = arch_spec["tracking"]

            # Guaranteed Title-Safe Zones for BOTH 9:16 Portrait (Reels/TikTok UI-safe) AND 16:9 Landscape (Cinema-safe)
            ref_dim = w if is_portrait else h
            if is_portrait:
                safe_left = int(w * 0.08)
                safe_right = int(w * 0.84)
                safe_top = int(h * 0.18)
                safe_bottom = int(h * 0.72)
                glow_bounds = (int(w * 0.05), int(h * 0.15), int(w * 0.89), int(h * 0.77))
            else:
                safe_left = int(w * 0.06)
                safe_right = int(w * 0.94)
                safe_top = int(h * 0.09)
                safe_bottom = int(h * 0.88)
                glow_bounds = (int(w * 0.04), int(h * 0.06), int(w * 0.96), int(h * 0.92))
            safe_w = max(120, safe_right - safe_left)
            safe_h = max(80, safe_bottom - safe_top)
            safe_cx = (safe_left + safe_right) * 0.5

            base_fs = int(ref_dim * (0.058 if not is_portrait else 0.052))
            if is_echo:
                base_fs = int(base_fs * 0.82)
            hero_fs = int(base_fs * arch_spec["hero_scale"])
            norm_fs = int(base_fs * 0.96)

            disp_toks = [self._format_tok(wo["text"], active_arch, wi in hero_set) for wi, wo in enumerate(words)]
            f_wrap = resolve_font(p_font, base_fs)
            base_track = max(1.0, base_fs * tr_ratio)
            base_space = max(11.0, base_fs * (0.34 + tr_ratio * 0.45))

            zone = z_info["zone"]
            is_side_block = (zone in ("left_editorial", "right_editorial", "upper_left", "upper_right")) and (not is_portrait)
            max_w_px = min(float(safe_w) * 0.92, w * (0.48 if is_side_block else 0.72)) if not is_portrait else float(safe_w) * 0.92
            max_l = 3 if (is_portrait or (is_side_block and len(words) >= 6)) else self.max_lines

            line_indices = balanced_wrap_words(
                disp_toks, f_wrap, max_width_px=max_w_px, track_px=base_track, space_px=base_space, max_lines=max_l
            )

            # Subtle camera-coupled drift (living inside the shot, zero jitter!)
            drift_x = float(cam_pan[0]) * (0.08 if is_portrait else 0.16) + math.sin(t * 0.45 + p_idx) * (w * 0.002 if is_portrait else w * 0.003)
            drift_y = float(cam_pan[1]) * (0.08 if is_portrait else 0.16) + math.cos(t * 0.38 + p_idx) * (h * 0.002 if is_portrait else h * 0.003)
            is_handoff = bool(ph.get("_exiting_handoff", False))
            exit_lift = -(1.0 - e_out) * (46.0 if is_handoff else 14.0) - (28.0 if is_handoff else 0.0)

            if is_portrait:
                ax_mode = "center"
                cy_anchor = int(h * (0.28 if is_echo else 0.56))
                margin_x = safe_left
            elif is_echo:
                ax_mode = "right" if ("left" in zone) else "left"
                cy_anchor, margin_x = int(h * 0.22), max(safe_left, int(w * 0.08))
            elif zone == "left_editorial":
                ax_mode, cy_anchor, margin_x = "left", int(h * 0.68), max(safe_left, int(w * 0.075))
            elif zone == "right_editorial":
                ax_mode, cy_anchor, margin_x = "right", int(h * 0.68), max(safe_left, int(w * 0.075))
            elif zone == "upper_left":
                ax_mode, cy_anchor, margin_x = "left", int(h * 0.28), max(safe_left, int(w * 0.075))
            elif zone == "upper_right":
                ax_mode, cy_anchor, margin_x = "right", int(h * 0.28), max(safe_left, int(w * 0.075))
            elif zone == "upper_center":
                ax_mode, cy_anchor, margin_x = "center", int(h * 0.26), max(safe_left, int(w * 0.08))
            else:
                ax_mode, cy_anchor, margin_x = "center", int(h * 0.74), max(safe_left, int(w * 0.075))

            # Build all line sprites with BOTH 9:16 and 16:9 zero-overflow auto-fit loop!
            fit_scale = 1.0
            att_boost = float(np.clip(vocal_attack, 0.0, 1.0))
            for _fit_iter in range(5):
                cur_base_fs = max(14, int(round(base_fs * fit_scale)))
                cur_hero_fs = max(16, int(round(hero_fs * fit_scale)))
                cur_norm_fs = max(14, int(round(norm_fs * fit_scale)))
                cur_base_space = max(7.0, cur_base_fs * (0.34 + tr_ratio * 0.45))

                if _fit_iter > 0:
                    f_wrap_fit = resolve_font(p_font, cur_base_fs)
                    cur_track_fit = max(1.0, cur_base_fs * tr_ratio)
                    fit_max_w = float(safe_w) * 0.90 if is_portrait else min(float(safe_w) * 0.90, max_w_px)
                    line_indices = balanced_wrap_words(
                        disp_toks, f_wrap_fit, max_width_px=fit_max_w,
                        track_px=cur_track_fit, space_px=cur_base_space, max_lines=max_l
                    )

                line_h = int(cur_hero_fs * (1.16 if active_arch == "editorial_formula" else 1.24))
                total_h = len(line_indices) * line_h
                y_start = max(safe_top, min(max(safe_top, safe_bottom - total_h), int(cy_anchor - total_h * 0.5 + drift_y + exit_lift)))

                built_lines = []
                block_x0, block_x1 = w, 0
                block_vis_alpha = 0.0
                max_rendered_line_w = 0.0

                for l_i, idxs in enumerate(line_indices):
                    word_items, line_w, line_max_h = [], 0.0, cur_norm_fs
                    for wi in idxs:
                        wo = words[wi]
                        is_hero = (wi in hero_set) and (not is_echo)
                        w_st, w_en = wo["start"], wo["end"]
                        w_dur = max(0.10, w_en - w_st)
                        # V5.2 Zero-Lag Syllable-Locked Entrance: vocal_attack tightens onset snap right onto w_st!
                        base_in = 0.088 if motion == "rack_focus_emerge" else 0.068
                        in_dur = float(np.clip(w_dur * 0.28, 0.040, base_in)) * (1.0 - 0.22 * att_boost)
                        u_in = float(np.clip((t - (w_st - 0.038)) / max(0.030, in_dur), 0.0, 1.0))
                        w_alpha = 0.0 if u_in <= 0.005 else (_ease_out_cubic(u_in) * e_out * (0.82 if is_echo else 1.0))
                        block_vis_alpha = max(block_vis_alpha, w_alpha)

                        # Active-word sung envelope [0..1]: locks tightly to the exact sung syllable window [w_st..w_en]
                        if w_st - 0.025 <= t <= w_en + 0.065:
                            sung_env = math.sin(float(np.clip((t - (w_st - 0.025)) / max(0.10, w_dur + 0.09), 0.0, 1.0)) * math.pi)
                        else:
                            sung_env = 0.0

                        # Continuous beat + vibrato + buildup tracking breath on held hero notes
                        hold_u = float(np.clip((t - w_st) / max(0.28, w_dur), 0.0, 1.0)) if (is_hero and (motion == "breath_expand" or w_dur > 0.55)) else 0.0
                        beat_breath = max(0.0, math.cos(float(beat_phase) * math.tau)) * 1.4 if is_hero else 0.0
                        vib_breath = v_vib * sung_env * (1.3 if is_hero else 0.0)
                        tr_extra = round(hold_u * 4.0 + beat_breath + vib_breath) * 0.75

                        fs_use, fk_use = (cur_hero_fs, h_font) if is_hero else (cur_norm_fs, p_font)
                        tr_use = max(1.0, fs_use * tr_ratio + tr_extra)
                        spr_bgr, spr_a, core_m, anchors, tw_px, pad_px, th_px = self._get_word_sprite(
                            disp_toks[wi], active_arch, fk_use, fs_use, tr_use,
                            is_hero=is_hero, is_echo=is_echo, pri_rgb=pri_rgb, sec_rgb=sec_rgb, acc_rgb=acc_rgb,
                        )
                        line_max_h = max(line_max_h, th_px)
                        word_items.append((wi, is_hero, u_in, w_alpha, sung_env, spr_bgr, spr_a, core_m, anchors, tw_px, pad_px, th_px))
                        line_w += tw_px
                    # Compute Hero-aware inter-word gaps so scaled Hero words NEVER collide with adjacent words!
                    word_gaps = []
                    for pos_k in range(len(word_items) - 1):
                        h_left = word_items[pos_k][1]
                        h_right = word_items[pos_k + 1][1]
                        gap_mul = 1.65 if (h_left or h_right) else 1.15
                        word_gaps.append(cur_base_space * gap_mul)
                    line_w += sum(word_gaps)
                    max_rendered_line_w = max(max_rendered_line_w, line_w)

                    if is_portrait:
                        x_line0 = float(safe_cx - line_w * 0.5) + drift_x
                    elif ax_mode == "left":
                        x_line0 = float(margin_x) + drift_x
                    elif ax_mode == "right":
                        x_line0 = float(w - margin_x - line_w) + drift_x
                    else:
                        x_line0 = float((w - line_w) * 0.5) + drift_x
                    # Strict horizontal safe-zone clamp on BOTH 9:16 and 16:9!
                    x_line0 = max(float(safe_left), min(float(max(safe_left, safe_right - line_w)), x_line0))

                    block_x0 = min(block_x0, int(x_line0))
                    block_x1 = max(block_x1, int(x_line0 + line_w))
                    built_lines.append((l_i, x_line0, line_w, line_max_h, word_items, word_gaps))

                w_ok = max_rendered_line_w <= float(safe_w) * 0.96
                h_ok = total_h <= int(safe_h * 0.92)
                if (w_ok and h_ok) or fit_scale <= 0.52:
                    break
                scale_w = (float(safe_w) * 0.88 / max(1.0, max_rendered_line_w)) if not w_ok else 1.0
                scale_h = (float(safe_h) * 0.86 / max(1.0, float(total_h))) if not h_ok else 1.0
                fit_scale = max(0.50, fit_scale * min(scale_w, scale_h))

            base_fs = cur_base_fs

            # Optional Sleek Frosted Editorial Glass Card (ONLY for frosted_editorial_plate!)
            if active_arch == "frosted_editorial_plate" and block_vis_alpha > 0.02 and block_x1 > block_x0:
                self._draw_frosted_editorial_plate(
                    canvas,
                    max(safe_left - 8, block_x0 - int(base_fs * 0.50)),
                    max(safe_top - 8, y_start - int(base_fs * 0.32)),
                    min(safe_right + 8, block_x1 + int(base_fs * 0.50)),
                    min(safe_bottom + 8, y_start + total_h + int(base_fs * 0.26)),
                    pri_bgr=pri_bgr, acc_bgr=acc_bgr, alpha=block_vis_alpha,
                )
            elif block_vis_alpha > 0.02:
                # Adaptive feather-soft dark breathing scrim (reads both mean & p90 highlight luminance for guaranteed legibility!)
                sy0, sy1 = max(0, y_start - int(base_fs * 0.90)), min(h, y_start + total_h + int(base_fs * 0.95))
                sx0, sx1 = max(0, block_x0 - int(w * 0.08)), min(w, block_x1 + int(w * 0.08))
                if sy1 > sy0 + 4 and sx1 > sx0 + 4:
                    yy_s = np.linspace(-1.0, 1.0, sy1 - sy0, dtype=np.float32)[:, None]
                    xx_s = np.linspace(-1.0, 1.0, sx1 - sx0, dtype=np.float32)[None, :]
                    # Exact 0.000 raised-cosine feather at boundaries -> NEVER shows rectangular edges on white flashes!
                    env_s = (np.cos(yy_s * (math.pi * 0.5)) ** 2 * np.cos(xx_s * (math.pi * 0.5)) ** 2)[..., None]
                    roi_s = canvas[sy0:sy1, sx0:sx1]
                    luma_mean = float(np.mean(roi_s)) / 255.0
                    luma_p90 = float(np.percentile(roi_s, 90)) / 255.0
                    eff_luma = 0.62 * luma_mean + 0.38 * luma_p90
                    scrim_str = float(np.clip(0.32 + eff_luma * 0.56, 0.30, 0.80)) * block_vis_alpha
                    canvas[sy0:sy1, sx0:sx1] = roi_s * (1.0 - env_s * scrim_str)

            # Minimalist rhythmic corner mark (+) ONLY on recurring chorus/hook blocks (clamped inside safe bounds!)
            if ph.get("hook_id") and not is_echo and not is_handoff and active_arch in ("editorial_formula", "sobremesa_gradient") and block_vis_alpha > 0.72:
                mx_c = int(block_x0 - 20) if ax_mode == "left" else int(block_x1 + 16)
                my_c = int(y_start + 12)
                if safe_left <= mx_c <= safe_right and safe_top <= my_c <= safe_bottom:
                    c_m = tuple(float(v) for v in pri_bgr)
                    cv2.line(canvas, (mx_c - 5, my_c), (mx_c + 5, my_c), c_m, 1, cv2.LINE_AA)
                    cv2.line(canvas, (mx_c, my_c - 5), (mx_c, my_c + 5), c_m, 1, cv2.LINE_AA)

            # Detect long sustained vocal tail (e.g. phrase remains visible >0.45s after last word onset)
            last_w_end = max((w_item["end"] for w_item in words), default=st + 0.5)
            tail_age = max(0.0, t - last_w_end)
            beat_pulse = math.exp(-float(beat_phase) * 4.5)
            snare_lvl = float(np.clip(snare_hit, 0.0, 1.0))

            # Render words with LIVE Kinesthetic Motion: damped vocal_f0 melody + vibrato + snare accents + harmonic glow!
            for (l_i, x_line0, line_w, line_max_h, word_items, word_gaps) in built_lines:
                y_line = y_start + l_i * line_h
                x_cur = x_line0
                for w_pos, (wi, is_hero, u_in, w_alpha, sung_env, spr_bgr, spr_a, core_m, anchors, tw_px, pad_px, th_px) in enumerate(word_items):
                    if w_alpha > 0.01:
                        if motion == "kinetic_punch_slide":
                            sp = _ease_out_back(u_in, overshoot=1.08 if is_hero else 0.62)
                            slide_y = (1.0 - sp) * (20.0 if is_hero else 13.0)
                            slide_x = (1.0 - _ease_out_cubic(u_in)) * (-16.0 if ax_mode == "left" else (16.0 if ax_mode == "right" else 0.0))
                        elif motion == "stacked_poster_build":
                            sp = _ease_out_back(u_in, overshoot=0.65 if is_hero else 0.25)
                            slide_y = (1.0 - sp) * (15.0 if is_hero else 10.0)
                            slide_x = 0.0
                        elif motion == "breath_expand":
                            slide_y = (1.0 - _ease_out_cubic(u_in)) * 10.0 - min(12.0, max(0.0, t - st) * 2.4)
                            slide_x = 0.0
                        else:
                            slide_y = (1.0 - _ease_out_cubic(u_in)) * 13.0
                            slide_x = 0.0

                        # 1. LIVE Vocal f0 melodic tracking + vibrato micro-float + snare accent lift (resolution-scaled!)
                        res_s = float(np.clip(ref_dim / 540.0, 0.85, 2.2))
                        melody_y = float(np.clip(-(smooth_f0 - 0.5) * (13.0 if is_hero else 7.5) * (0.40 + 0.60 * sung_env), -14.0, 14.0)) * res_s
                        vib_x = math.sin(t * 24.0 + wi * 1.1) * (1.8 * v_vib * sung_env) * res_s if v_vib > 0.15 else 0.0
                        snare_lift = snare_lvl * (4.8 if is_hero else (2.4 * sung_env)) * res_s
                        active_lift = (-sung_env * (8.0 if is_hero else 4.8) * res_s) - snare_lift
                        live_wave_y = math.sin(t * 2.6 + wi * 0.85) * (1.8 + vocal * 1.8) * (0.7 + 0.3 * (1.0 - v_stab)) * res_s

                        y_align = (line_max_h - th_px) * 0.55
                        bx = int(round(x_cur - pad_px + slide_x + vib_x))
                        by = int(round(y_line + y_align - pad_px + slide_y + melody_y + active_lift + live_wave_y))

                        eff_bgr, eff_a, eff_cm = spr_bgr, spr_a, core_m

                        # 2. Active-word & Snare-accent micro-scale pop (1.00x -> 1.08x) + crisp luminance punch
                        snare_pop = snare_lvl * (0.036 if is_hero else (0.018 * sung_env))
                        scale_pop = 1.0 + sung_env * (0.048 if is_hero else 0.030) + snare_pop + (0.014 * b_tens if is_hero else 0.0)
                        if scale_pop > 1.012:
                            sh0, sw0 = eff_bgr.shape[:2]
                            nw, nh = max(2, int(round(sw0 * scale_pop))), max(2, int(round(sh0 * scale_pop)))
                            eff_bgr = cv2.resize(eff_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
                            eff_a = cv2.resize(eff_a, (nw, nh), interpolation=cv2.INTER_LINEAR)
                            eff_cm = cv2.resize(eff_cm, (nw, nh), interpolation=cv2.INTER_LINEAR)
                            if eff_a.ndim == 2:
                                eff_a = eff_a[..., None]
                            bx -= (nw - sw0) // 2
                            by -= (nh - sh0) // 2
                            luma_boost = 1.0 + sung_env * 0.16 + snare_lvl * (0.14 if is_hero else 0.08 * sung_env) + v_vib * sung_env * 0.08
                            eff_bgr = np.clip(eff_bgr * luma_boost, 0.0, 255.0)

                        # 3. Strict safe-zone clamp on BOTH 9:16 and 16:9 BEFORE glow/echo/blit so ZERO pixels ever clip!
                        sh_b, sw_b = eff_bgr.shape[:2]
                        eff_pad = int(round(pad_px * scale_pop))
                        bx = max(safe_left - eff_pad, min(safe_right + eff_pad - sw_b, bx))
                        by = max(safe_top - eff_pad, min(safe_bottom + eff_pad - sh_b, by))

                        # 4. Rear Synesthetic Harmonic Glow (strictly BEHIND razor-sharp foreground glyphs!)
                        harm_glow = (
                            (sung_env * (0.24 + 0.30 * float(other) + 0.24 * h_flux + 0.18 * v_vib) + snare_lvl * (0.26 if is_hero else 0.12 * sung_env))
                            * w_alpha * (1.0 - dissolve_amt * 0.75)
                        )
                        if harm_glow > 0.05 and not is_echo:
                            self._blit_rear_harmonic_glow(
                                canvas, eff_cm, bx, by,
                                pri_bgr=pri_bgr, acc_bgr=acc_bgr,
                                glow_strength=harm_glow, is_hero=is_hero,
                                safe_bounds=glow_bounds,
                                res_scale=res_s,
                            )

                        # 5. Rhythmic Depth-Echo Cascade on sustained vocal tails or echo phrases (clamped inside safe zone!)
                        if (tail_age > 0.35 or is_echo) and (is_hero or is_echo) and dissolve_amt < 0.65:
                            echo_vis = min(1.0, (tail_age - 0.30) * 1.4 if not is_echo else 0.75) * (0.28 + 0.34 * beat_pulse) * w_alpha
                            if echo_vis > 0.04:
                                ex_off = int(math.sin(t * 1.8 + wi) * 8.0)
                                ey_off = -int(12.0 + beat_pulse * 10.0)
                                ex_b = max(safe_left - eff_pad, min(safe_right + eff_pad - sw_b, bx + ex_off))
                                ey_b = max(safe_top - eff_pad, min(safe_bottom + eff_pad - sh_b, by + ey_off))
                                eb_s = cv2.GaussianBlur(eff_bgr, (0, 0), 3.4)
                                ea_s = cv2.GaussianBlur(eff_a, (0, 0), 3.4)
                                if ea_s.ndim == 2:
                                    ea_s = ea_s[..., None]
                                self._blit_premul(canvas, eb_s, ea_s, ex_b, ey_b, alpha_mul=echo_vis)

                        # Rack-Focus Optical Blur-In (crisp zero-lag settle by u_in >= 0.85)
                        if motion in ("rack_focus_emerge", "stacked_poster_build") and u_in < 0.85:
                            sig = max(0.45, (1.0 - u_in) * (3.2 if motion == "rack_focus_emerge" else 1.9))
                            eff_bgr = cv2.GaussianBlur(eff_bgr, (0, 0), sig)
                            eff_a = cv2.GaussianBlur(eff_a, (0, 0), sig)
                            if eff_a.ndim == 2:
                                eff_a = eff_a[..., None]

                        # Exit Choreography (Rack-Blur Out vs Subtle Liquid Evaporate)
                        if dissolve_amt > 0.05:
                            if exit_fx == "liquid_evaporate":
                                eff_bgr, eff_a = self._apply_liquid_evaporate(eff_bgr, eff_a, dissolve_amt, t)
                            else:
                                sig_o = 0.5 + dissolve_amt * 3.2
                                eff_bgr = cv2.GaussianBlur(eff_bgr, (0, 0), sig_o)
                                eff_a = cv2.GaussianBlur(eff_a, (0, 0), sig_o)
                                if eff_a.ndim == 2:
                                    eff_a = eff_a[..., None]

                        # 6. Blit razor-sharp foreground word
                        self._blit_premul(canvas, eff_bgr, eff_a, bx, by, alpha_mul=w_alpha)

                        # 7. OUTER-PERIMETER-ONLY Electric Plasma Arcs (strictly on electric_perimeter_arc)
                        if active_arch == "electric_perimeter_arc" and u_in > 0.40 and dissolve_amt < 0.55:
                            e_chg = max(float(ph.get("electric_charge", 0.0)), 0.78 if is_hero else 0.42)
                            dyn_e = e_chg * (0.68 + 0.30 * drums_hit + 0.24 * snare_lvl + 0.18 * other) * w_alpha
                            if dyn_e > 0.12:
                                self._draw_perimeter_electric_arcs(
                                    canvas, core_m, anchors, bx, by,
                                    pri_bgr=pri_bgr, acc_bgr=acc_bgr,
                                    intensity=dyn_e, t=t, is_hero=is_hero, word_seed=p_idx * 31 + wi,
                                )

                    x_cur += tw_px + (word_gaps[w_pos] if w_pos < len(word_gaps) else 0.0)

        return np.clip(canvas, 0, 255).astype(np.uint8)
