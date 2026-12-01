# (C) Rebeldia Cosmica | Cosmic Generator V7.0 Cinema
# Shader-grade procedural optical phenomena replacing primitive OpenCV shapes:
#   - eclipse       : Real gravitational lensing singularity + turbulent plasma corona
#   - tangent_lines : Multi-harmonic glowing plasma ribbons + magnetic spark field
#   - eclipse_ring  : Volumetric chromatic dispersion corona ring with radial rays
#   - tesseract     : True 4D Hypercube (16 vertices, 32 edges, 4D stereographic projection)

import cv2
import numpy as np


class OpticalPhenomenaFX:
    """High-craft procedural physics overlays with volumetric glow and optical lensing."""

    def __init__(self, width: int, height: int):
        self.w = int(width)
        self.h = int(height)
        self.min_dim = float(min(self.w, self.h))

        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.xx = xx
        self.yy = yy
        self.nx = (xx - self.w * 0.5) / (self.min_dim * 0.5)
        self.ny = (yy - self.h * 0.5) / (self.min_dim * 0.5)
        self.r = np.sqrt(self.nx * self.nx + self.ny * self.ny) + 1e-6
        self.theta = np.arctan2(self.ny, self.nx)

        verts = []
        for mask in range(16):
            verts.append([
                1.0 if (mask & 1) else -1.0,
                1.0 if (mask & 2) else -1.0,
                1.0 if (mask & 4) else -1.0,
                1.0 if (mask & 8) else -1.0,
            ])
        self._tess_verts = np.array(verts, dtype=np.float32)
        edges = []
        for a in range(16):
            for b in range(a + 1, 16):
                if bin(a ^ b).count("1") == 1:
                    edges.append((a, b))
        self._tess_edges = edges

    def render_gravitational_eclipse(
        self,
        canvas: np.ndarray,
        t: float,
        kick: float,
        bass: float,
        accent_bgr: tuple = (235, 85, 255),
        strength: float = 1.0,
    ) -> np.ndarray:
        if strength <= 0.01:
            return canvas

        rs = (0.14 + bass * 0.06 + kick * 0.03) * (0.45 + 0.55 * strength)
        spin = 0.25 + bass * 0.45

        r = self.r
        th = self.theta
        r_src = r - (rs * rs) / np.maximum(r, rs * 0.72)
        d_th = spin * (rs ** 2.2) / (np.power(r, 2.0) + 0.018)
        th_src = th + d_th

        mx = (self.w * 0.5 + r_src * np.cos(th_src) * (self.min_dim * 0.5)).astype(np.float32)
        my = (self.h * 0.5 + r_src * np.sin(th_src) * (self.min_dim * 0.5)).astype(np.float32)
        lensed = cv2.remap(canvas, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)

        turb = (
            0.55
            + 0.25 * np.sin(th * 5.0 - t * 2.4 + r * 6.0)
            + 0.14 * np.cos(th * 9.0 + t * 3.1 - r * 11.0)
            + 0.08 * np.sin(th * 15.0 - t * 4.7)
        )
        eh_mask = np.clip((r - rs * 0.84) / (rs * 0.16 + 1e-4), 0.0, 1.0)[..., None]
        photon_ring = np.exp(-(((r - rs * 1.12) / (rs * 0.085 + 1e-4)) ** 2))
        outer_corona = np.exp(-(((r - rs * 1.38) / (rs * 0.34 + 1e-4)) ** 2)) * turb * 0.75

        doppler = 0.65 + 0.55 * np.cos(th - t * 0.45)
        acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)
        hot_core = np.array([255.0, 248.0, 255.0], dtype=np.float32).reshape(1, 1, 3)

        corona_light = (
            (photon_ring * doppler)[..., None] * (acc * 0.55 + hot_core * 0.55)
            + (outer_corona * doppler)[..., None] * (acc * 0.95)
        ) * (0.85 + kick * 0.65)

        out = lensed * eh_mask + corona_light
        if strength < 0.99:
            out = canvas.astype(np.float32) * (1.0 - strength) + out * strength
        return np.clip(out, 0, 255).astype(np.uint8)

    def render_volumetric_corona_ring(
        self,
        canvas: np.ndarray,
        t: float,
        kick: float,
        harm: float,
        accent_bgr: tuple = (245, 110, 225),
        strength: float = 1.0,
    ) -> np.ndarray:
        if strength <= 0.01:
            return canvas

        r0 = 0.46 + harm * 0.10 + kick * 0.05
        th = self.theta
        wobble = 0.045 * np.sin(th * 3.0 - t * 2.1) + 0.025 * np.cos(th * 7.0 + t * 3.4)
        r_ring = r0 + wobble

        sigma = 0.048 + kick * 0.022
        ring_r = np.exp(-(((self.r - (r_ring + 0.018)) / sigma) ** 2))
        ring_g = np.exp(-(((self.r - r_ring) / (sigma * 0.85)) ** 2))
        ring_b = np.exp(-(((self.r - (r_ring - 0.018)) / sigma) ** 2))

        rays = np.power(0.5 + 0.5 * np.sin(th * 12.0 + t * 1.9 + np.sin(self.r * 5.0 - t)), 2.2)
        radial_falloff = np.exp(-(((self.r - r_ring) / 0.24) ** 2))

        acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3) / 255.0
        prism = np.stack([ring_b, ring_g, ring_r], axis=-1)
        glow_layer = (prism * (0.65 + 0.55 * acc) + (radial_falloff * rays)[..., None] * acc * 0.55) * (175.0 + kick * 95.0)

        out = canvas.astype(np.float32) + glow_layer * float(strength)
        return np.clip(out, 0, 255).astype(np.uint8)

    def render_plasma_tangent_ribbons(
        self,
        canvas: np.ndarray,
        t: float,
        kick: float,
        harm: float,
        vocal: float,
        accent_bgr: tuple = (255, 220, 60),
        strength: float = 1.0,
    ) -> np.ndarray:
        if strength <= 0.01:
            return canvas

        cx, cy = self.w // 2, self.h // 2
        layer = np.zeros((self.h, self.w, 3), dtype=np.float32)

        xs = np.linspace(0, self.w - 1, 220, dtype=np.float32)
        norm_x = (xs - cx) / max(cx, 1)
        pinch = (0.25 + harm * 0.48 + kick * 0.22) * np.exp(-(norm_x ** 2) * 3.0)
        sep = self.h * 0.26

        acc = tuple(int(c) for c in accent_bgr)
        comp = (min(255, 255 - acc[0] + 60), min(255, acc[1] + 40), min(255, 255 - acc[2] + 80))

        for strand in range(-1, 3):
            phase_s = strand * 0.85
            amp_s = (4.0 + vocal * 18.0 + abs(strand) * 5.0)
            y_top = (
                cy - sep * (1.0 - pinch * 1.25)
                + np.sin(xs * 0.012 + t * 3.1 + phase_s) * amp_s
                + np.cos(xs * 0.028 - t * 2.2) * (amp_s * 0.35)
                + strand * 5.0
            )
            y_bot = (
                cy + sep * (1.0 - pinch * 1.25)
                - np.sin(xs * 0.012 - t * 2.9 + phase_s) * amp_s
                - np.cos(xs * 0.028 + t * 2.5) * (amp_s * 0.35)
                - strand * 5.0
            )

            pts_t = np.column_stack([xs, y_top]).astype(np.int32).reshape((-1, 1, 2))
            pts_b = np.column_stack([xs, y_bot]).astype(np.int32).reshape((-1, 1, 2))
            thick = 3 if strand == 0 else 1
            tmp = np.zeros((self.h, self.w, 3), dtype=np.uint8)
            cv2.polylines(tmp, [pts_t], False, acc, thick + 2, cv2.LINE_AA)
            cv2.polylines(tmp, [pts_b], False, comp, thick + 2, cv2.LINE_AA)
            if strand == 0:
                cv2.polylines(tmp, [pts_t], False, (255, 255, 255), 1, cv2.LINE_AA)
                cv2.polylines(tmp, [pts_b], False, (255, 255, 255), 1, cv2.LINE_AA)
            layer += tmp.astype(np.float32) * (0.95 if strand == 0 else 0.38)

        flare_r = 0.042 + (kick + vocal) * 0.045
        flare = np.exp(-((self.r / max(flare_r, 0.02)) ** 2))
        flare_col = np.array([255.0, 240.0, 220.0], dtype=np.float32).reshape(1, 1, 3)
        layer += flare[..., None] * flare_col * (0.28 + kick * 0.25)

        glow_soft = cv2.GaussianBlur(layer, (0, 0), 9.0)
        glow_wide = cv2.GaussianBlur(layer, (0, 0), 22.0)
        fx_sum = layer * 0.85 + glow_soft * 0.42 + glow_wide * 0.18

        out = canvas.astype(np.float32) + fx_sum * float(strength)
        return np.clip(out, 0, 255).astype(np.uint8)

    def render_4d_tesseract(
        self,
        canvas: np.ndarray,
        t: float,
        kick: float,
        harm: float,
        other: float,
        accent_bgr: tuple = (240, 120, 255),
        strength: float = 1.0,
    ) -> np.ndarray:
        if strength <= 0.01:
            return canvas

        v = self._tess_verts.copy()

        def _rot4(pts, i, j, ang):
            c, s = float(np.cos(ang)), float(np.sin(ang))
            pi, pj = pts[:, i].copy(), pts[:, j].copy()
            pts[:, i] = c * pi - s * pj
            pts[:, j] = s * pi + c * pj

        spd = 0.65 + other * 0.45
        _rot4(v, 0, 3, t * spd * 0.95)
        _rot4(v, 1, 2, t * spd * 0.70)
        _rot4(v, 2, 3, t * spd * 0.55)
        _rot4(v, 0, 1, t * 0.35 + harm * 0.5)

        w_dist = 3.1 - kick * 0.35
        scale4 = 1.0 / np.maximum(w_dist - v[:, 3], 0.6)
        p3 = v[:, :3] * scale4[:, None]

        z_dist = 3.4
        scale3 = 1.0 / np.maximum(z_dist - p3[:, 2], 0.6)
        radius = self.min_dim * (2.65 + kick * 0.35 + harm * 0.20)
        cx, cy = self.w * 0.5, self.h * 0.5
        px = cx + p3[:, 0] * scale3 * radius
        py = cy + p3[:, 1] * scale3 * radius
        depth = np.clip((scale4 * scale3) * 4.5, 0.25, 1.35)

        layer = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        acc = np.array(accent_bgr, dtype=np.float32)

        edge_order = sorted(self._tess_edges, key=lambda e: depth[e[0]] + depth[e[1]])
        for a, b in edge_order:
            d_avg = float(0.5 * (depth[a] + depth[b]))
            pt1 = (int(px[a]), int(py[a]))
            pt2 = (int(px[b]), int(py[b]))
            col = tuple(int(np.clip(c * (0.45 + 0.65 * d_avg), 0, 255)) for c in acc)
            thick = max(1, int(round(1.0 + d_avg * 1.6)))
            cv2.line(layer, pt1, pt2, col, thick, cv2.LINE_AA)
            if d_avg > 0.72:
                cv2.line(layer, pt1, pt2, (255, 248, 255), 1, cv2.LINE_AA)

        for k_v in range(16):
            pt = (int(px[k_v]), int(py[k_v]))
            dv = float(depth[k_v])
            rad = max(2, int(round(1.8 + dv * 2.4 + kick * 1.2)))
            col_v = tuple(int(np.clip(c * 0.6 + 115 * dv, 0, 255)) for c in acc)
            cv2.circle(layer, pt, rad + 2, col_v, -1, cv2.LINE_AA)
            cv2.circle(layer, pt, max(1, rad // 2), (255, 255, 255), -1, cv2.LINE_AA)

        lf = layer.astype(np.float32)
        glow1 = cv2.GaussianBlur(lf, (0, 0), 7.0)
        glow2 = cv2.GaussianBlur(lf, (0, 0), 19.0)
        fx_sum = lf * 0.95 + glow1 * 0.42 + glow2 * 0.18

        out = canvas.astype(np.float32) + fx_sum * float(strength)
        return np.clip(out, 0, 255).astype(np.uint8)

    def render_shockwave_burst(
        self,
        canvas: np.ndarray,
        t: float,
        progress: float,
        kick: float,
        accent_bgr: tuple = (255, 210, 75),
        strength: float = 1.0,
    ) -> np.ndarray:
        """
        Spontaneous optical shockwave & chromatic dispersion ripple expanding outward
        from the center on major drum drops/hits. Pure light refraction, zero black circle.
        """
        if strength <= 0.01:
            return canvas

        p = float(np.clip(progress, 0.0, 1.0))
        # Fast initial expansion slowing organically
        ease = 1.0 - (1.0 - p) ** 2.4
        r_wave = 0.08 + ease * 1.15
        fade = float(np.sin(p * np.pi) ** 0.85) * float(strength)

        width = 0.045 + kick * 0.025
        # Radial chromatic prism rings (R, G, B slightly separated)
        w_r = np.exp(-(((self.r - (r_wave + 0.018)) / width) ** 2))
        w_g = np.exp(-(((self.r - r_wave) / (width * 0.82)) ** 2))
        w_b = np.exp(-(((self.r - (r_wave - 0.018)) / width) ** 2))

        # Subtle fluid displacement along the shockwave front
        disp = (w_g * (16.0 + kick * 18.0) * fade).astype(np.float32)
        mx = (self.xx - (self.nx / self.r) * disp).astype(np.float32)
        my = (self.yy - (self.ny / self.r) * disp).astype(np.float32)
        warped = cv2.remap(canvas, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)

        acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3) / 255.0
        prism = np.stack([w_b, w_g, w_r], axis=-1)
        shimmer = 0.70 + 0.30 * np.sin(self.theta * 10.0 + t * 4.5)
        light = prism * (0.65 + 0.55 * acc) * shimmer[..., None] * (165.0 + kick * 85.0) * fade

        return np.clip(warped + light, 0, 255).astype(np.uint8)

    def render_anamorphic_flare(
        self,
        canvas: np.ndarray,
        t: float,
        kick: float,
        accent_bgr: tuple = (255, 220, 65),
        strength: float = 0.85,
    ) -> np.ndarray:
        """Crisp 1-2px cinema horizontal anamorphic lens flare for intense chorus impacts."""
        if strength <= 0.01:
            return canvas
        cy = int(self.h * (0.50 + 0.06 * np.sin(t * 0.8)))
        y_dist = np.abs(self.yy - cy)
        x_norm = np.abs(self.nx)
        # Razor-sharp core streak + wide subtle optical ribbon
        core = np.exp(-((y_dist / 1.8) ** 2)) * np.exp(-(x_norm * 1.45))
        ribbon = np.exp(-((y_dist / 8.5) ** 2)) * np.exp(-(x_norm * 0.95)) * 0.42
        acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)
        white = np.array([255.0, 250.0, 255.0], dtype=np.float32).reshape(1, 1, 3)
        flare = (core[..., None] * (white * 0.72 + acc * 0.35) + ribbon[..., None] * acc) * float(strength) * (0.75 + kick * 0.45)
        return np.clip(canvas.astype(np.float32) + flare, 0, 255).astype(np.uint8)

