# (C) Rebeldía Cósmica | Cosmic Optics Lab v6.1
# Motor de Óptica Física Real Calibrado Cinematográficamente

import cv2
import numpy as np


OPTICAL_PALETTES = {
    "chica_lunar_oil": {
        "name": "Chica Lunar (Película Ultravioleta / Cian / Oro)",
        "film_offset_nm": 410.0,
        "film_span_nm": 760.0,
        "n_film": 1.48,
        "ambient_bgr": (14, 4, 20),
        "caustic_tint_bgr": (255, 190, 55),
        "accent_bgr": (235, 55, 255),
    },
    "acid_liquid_60s": {
        "name": "Proyección Líquida 60s (Aceite Psicodélico Puro)",
        "film_offset_nm": 290.0,
        "film_span_nm": 920.0,
        "n_film": 1.54,
        "ambient_bgr": (10, 6, 14),
        "caustic_tint_bgr": (255, 220, 60),
        "accent_bgr": (195, 35, 255),
    },
    "quantum_obsidian": {
        "name": "Obsidiana Cuántica (Eclipse Violeta + Cian Eléctrico)",
        "film_offset_nm": 510.0,
        "film_span_nm": 640.0,
        "n_film": 1.40,
        "ambient_bgr": (8, 3, 14),
        "caustic_tint_bgr": (255, 130, 230),
        "accent_bgr": (255, 215, 45),
    },
    "solar_amber": {
        "name": "Fósforo Ámbar / Óxido Cósmico",
        "film_offset_nm": 620.0,
        "film_span_nm": 520.0,
        "n_film": 1.50,
        "ambient_bgr": (6, 8, 16),
        "caustic_tint_bgr": (55, 195, 255),
        "accent_bgr": (40, 120, 255),
    },
}


class OpticalRenderer:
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
        self.vignette = np.clip(1.0 - 0.26 * (self.r ** 1.9), 0.34, 1.0)[..., None].astype(np.float32)

    @staticmethod
    def _surface_normals(heightfield: np.ndarray, slope_scale: float = 5.5) -> tuple:
        f = cv2.GaussianBlur(heightfield.astype(np.float32), (3, 3), 0)
        gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3) * slope_scale
        gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3) * slope_scale
        nz = np.ones_like(gx)
        inv = 1.0 / (np.sqrt(gx * gx + gy * gy + nz * nz) + 1e-6)
        return -gx * inv, -gy * inv, nz * inv

    @staticmethod
    def _resize_cover(img: np.ndarray, target_w: int, target_h: int, interp: int = cv2.INTER_CUBIC) -> np.ndarray:
        """Aspect-preserving resize: scales uniformly and center-crops if aspect ratios differ."""
        sh, sw = img.shape[:2]
        if sh == target_h and sw == target_w:
            return img
        ar_src = sw / max(float(sh), 1.0)
        ar_dst = target_w / max(float(target_h), 1.0)
        if abs(ar_src - ar_dst) <= 0.04:
            return cv2.resize(img, (target_w, target_h), interpolation=interp)
        scale = max(target_w / max(float(sw), 1.0), target_h / max(float(sh), 1.0))
        nw = max(target_w, int(round(sw * scale)))
        nh = max(target_h, int(round(sh * scale)))
        resized = cv2.resize(img, (nw, nh), interpolation=interp)
        x0 = (nw - target_w) // 2
        y0 = (nh - target_h) // 2
        return resized[y0:y0 + target_h, x0:x0 + target_w]

    def thin_film_interference(
        self,
        thickness_field: np.ndarray,
        energy_mask: np.ndarray = None,
        palette_key: str = "chica_lunar_oil",
        phase_shift_nm: float = 0.0,
        light_angle: float = 0.8,
        spec_strength: float = 0.95,
    ) -> np.ndarray:
        pal = OPTICAL_PALETTES.get(palette_key, OPTICAL_PALETTES["chica_lunar_oil"])
        f = self._resize_cover(thickness_field.astype(np.float32), self.w, self.h, interp=cv2.INTER_CUBIC)
        f = cv2.GaussianBlur(np.clip(np.nan_to_num(f), 0.0, 1.0), (0, 0), 2.2)

        nx, ny, nz = self._surface_normals(f, slope_scale=5.2)

        d_nm = pal["film_offset_nm"] + f * pal["film_span_nm"] + phase_shift_nm
        cos_theta = np.clip(nz, 0.22, 1.0)
        opd = 2.0 * float(pal["n_film"]) * d_nm * cos_theta

        two_pi = 2.0 * np.pi
        i_r = 0.5 + 0.5 * np.cos(two_pi * opd / 650.0 + np.pi)
        i_g = 0.5 + 0.5 * np.cos(two_pi * opd / 532.0 + np.pi)
        i_b = 0.5 + 0.5 * np.cos(two_pi * opd / 460.0 + np.pi)

        irid_bgr = np.stack([i_b, i_g, i_r], axis=-1).astype(np.float32)
        irid_bgr = np.power(np.clip(irid_bgr, 0.0, 1.0), 0.82)

        fresnel = 0.35 + 0.85 * np.power(1.0 - cos_theta, 1.6)
        lx, ly, lz = float(np.cos(light_angle) * 0.65), float(np.sin(light_angle) * 0.65), 0.76
        diffuse = np.clip(nx * lx + ny * ly + nz * lz, 0.24, 1.0)
        hx, hy, hz = lx, ly, lz + 1.0
        hlen = np.sqrt(hx * hx + hy * hy + hz * hz)
        spec = np.power(np.clip((nx * hx + ny * hy + nz * hz) / hlen, 0.0, 1.0), 28.0)

        if energy_mask is not None:
            em = self._resize_cover(energy_mask.astype(np.float32), self.w, self.h, interp=cv2.INTER_CUBIC)
            vis = np.clip(np.power(np.clip(em, 0.0, 1.0), 0.68), 0.03, 1.0)
        else:
            vis = np.clip(np.power(f, 0.65), 0.03, 1.0)

        amb = np.array(pal["ambient_bgr"], dtype=np.float32).reshape(1, 1, 3) / 255.0
        color = (
            amb * (1.0 - vis * 0.7)[..., None]
            + irid_bgr * (np.power(vis, 1.35) * (0.48 + 0.72 * diffuse) * (0.68 + 0.48 * fresnel))[..., None]
            + (spec * spec_strength * 0.55 * np.power(vis, 1.2))[..., None] * (0.35 + 0.65 * irid_bgr)
        )
        return np.clip(color * 255.0, 0, 255).astype(np.uint8)

    def refract_and_caustics(
        self,
        wave_heightfield: np.ndarray,
        bg_layer_bgr: np.ndarray,
        refract_strength: float = 38.0,
        dispersion: float = 0.25,
        caustic_intensity: float = 1.15,
        caustic_tint_bgr: tuple = (255, 190, 55),
    ) -> np.ndarray:
        h_f = self._resize_cover(wave_heightfield.astype(np.float32), self.w, self.h, interp=cv2.INTER_CUBIC)
        h_f = cv2.GaussianBlur(h_f, (0, 0), 4.5)
        gx = cv2.Sobel(h_f, cv2.CV_32F, 1, 0, ksize=5) * 0.25
        gy = cv2.Sobel(h_f, cv2.CV_32F, 0, 1, ksize=5) * 0.25

        if bg_layer_bgr.shape[:2] != (self.h, self.w):
            bg_layer_bgr = self._resize_cover(bg_layer_bgr, self.w, self.h, interp=cv2.INTER_CUBIC)

        b, g, r = cv2.split(bg_layer_bgr)
        s_g = float(refract_strength)
        s_r = s_g * (1.0 - dispersion)
        s_b = s_g * (1.0 + dispersion)

        r_ref = cv2.remap(r, (self.xx + gx * s_r).astype(np.float32), (self.yy + gy * s_r).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        g_ref = cv2.remap(g, (self.xx + gx * s_g).astype(np.float32), (self.yy + gy * s_g).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        b_ref = cv2.remap(b, (self.xx + gx * s_b).astype(np.float32), (self.yy + gy * s_b).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        refracted = cv2.merge((b_ref, g_ref, r_ref)).astype(np.float32)

        # Cáusticas analíticas continuas por convergencia del Hessiano (Laplaciano negativo del frente de onda)
        # Produce cintas de luz líquida sedosas sin ruido granulado
        dxx = cv2.Sobel(gx, cv2.CV_32F, 1, 0, ksize=3)
        dyy = cv2.Sobel(gy, cv2.CV_32F, 0, 1, ksize=3)
        conv = np.maximum(-(dxx + dyy), 0.0)
        conv = cv2.GaussianBlur(conv, (0, 0), 2.5)
        c_max = float(np.percentile(conv, 99.2)) + 1e-6
        caustics_hd = np.power(np.clip(conv / c_max, 0.0, 1.25), 1.65)

        tint = np.array(caustic_tint_bgr, dtype=np.float32).reshape(1, 1, 3)
        c_b = np.roll(caustics_hd, 3, axis=1)
        c_r = np.roll(caustics_hd, -3, axis=1)
        caustic_rgb = np.stack([c_b, caustics_hd, c_r], axis=-1) * (tint * 0.92 + 25.0)

        out = refracted * 0.95 + caustic_rgb * float(caustic_intensity)
        return np.clip(out, 0, 255).astype(np.uint8)

    def quantum_domain_coloring(
        self,
        psi_complex: np.ndarray,
        phase_offset: float = 0.0,
        vortex_boost: float = 1.35,
    ) -> np.ndarray:
        amp = np.abs(psi_complex).astype(np.float32)
        phase = np.angle(psi_complex).astype(np.float32)

        def _wrap(d):
            return (d + np.pi) % (2.0 * np.pi) - np.pi

        d1 = _wrap(np.roll(phase, -1, axis=1) - phase)
        d2 = _wrap(np.roll(np.roll(phase, -1, axis=1), -1, axis=0) - np.roll(phase, -1, axis=1))
        d3 = _wrap(np.roll(phase, -1, axis=0) - np.roll(np.roll(phase, -1, axis=1), -1, axis=0))
        d4 = _wrap(phase - np.roll(phase, -1, axis=0))
        winding = np.abs(d1 + d2 + d3 + d4) / (2.0 * np.pi)
        vortex_mask = np.clip((winding - 0.50) * 2.8, 0.0, 1.0)
        vortex_mask = cv2.GaussianBlur(vortex_mask, (5, 5), 0)

        dens = amp * amp
        p97 = float(np.percentile(dens, 97.5)) + 1e-8
        dens_n = np.clip(dens / p97, 0.0, 1.3)
        lum = np.power(np.clip(dens_n, 0.0, 1.0), 1.05)

        t = (phase + np.pi) / (2.0 * np.pi) + phase_offset
        r = 0.50 + 0.50 * np.cos(2.0 * np.pi * (t + 0.00))
        g = 0.38 + 0.52 * np.cos(2.0 * np.pi * (t + 0.30))
        b = 0.58 + 0.42 * np.cos(2.0 * np.pi * (t + 0.64))

        iso_phase = 0.55 + 0.55 * np.power(0.5 + 0.5 * np.cos(phase * 8.0), 2.2)
        bgr = np.stack([b, g, r], axis=-1).astype(np.float32) * (lum * iso_phase * 1.15)[..., None]

        vortex_col = np.array([255.0, 210.0, 120.0], dtype=np.float32) / 255.0
        bgr = bgr + vortex_mask[..., None] * vortex_col * float(vortex_boost)

        bgr_hd = self._resize_cover(np.clip(bgr * 255.0, 0, 255).astype(np.uint8), self.w, self.h, interp=cv2.INTER_CUBIC)
        bgr_hd = cv2.GaussianBlur(bgr_hd, (3, 3), 0)
        return bgr_hd

    def apply_relativistic_lensing(
        self,
        bgr_frame: np.ndarray,
        rs_norm: float = 0.16,
        spin: float = 0.35,
        center_offset: tuple = (0.0, 0.0),
        beaming_tint_bgr: tuple = (255, 130, 220),
    ) -> np.ndarray:
        if rs_norm <= 0.01:
            return bgr_frame

        ox, oy = center_offset
        dx = self.nx - ox
        dy = self.ny - oy
        r = np.sqrt(dx * dx + dy * dy) + 1e-5
        th = np.arctan2(dy, dx)

        rs = float(rs_norm)
        r_src = r - (rs * rs) / np.maximum(r, rs * 0.70)
        d_theta = spin * (rs ** 2.3) / (np.power(r, 2.1) + 0.014)
        th_src = th + d_theta

        mx = (self.w * 0.5 + (ox + r_src * np.cos(th_src)) * (self.min_dim * 0.5)).astype(np.float32)
        my = (self.h * 0.5 + (oy + r_src * np.sin(th_src)) * (self.min_dim * 0.5)).astype(np.float32)

        lensed = cv2.remap(bgr_frame, mx, my, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)

        eh_mask = np.clip((r - rs * 0.86) / (rs * 0.12 + 1e-4), 0.0, 1.0)[..., None]
        photon_ring = np.exp(-(((r - rs * 1.14) / (rs * 0.09 + 1e-4)) ** 2))
        inner_halo = np.exp(-(((r - rs * 1.38) / (rs * 0.24 + 1e-4)) ** 2)) * 0.45

        doppler = 0.65 + 0.55 * np.cos(th - 0.6)
        ring_col = np.array(beaming_tint_bgr, dtype=np.float32).reshape(1, 1, 3) * 0.72 + 95.0

        out = lensed * eh_mask + ((photon_ring + inner_halo) * doppler)[..., None] * ring_col
        return np.clip(out, 0, 255).astype(np.uint8)

    @staticmethod
    def _aces_filmic(x: np.ndarray) -> np.ndarray:
        a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
        x = np.maximum(x, 0.0)
        return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)

    def film_finish(
        self,
        bgr_frame: np.ndarray,
        bloom: float = 0.45,
        halation: float = 0.32,
        ca_strength: float = 0.0,
        grain: float = 0.04,
        contrast: float = 1.16,
    ) -> np.ndarray:
        img_f = bgr_frame.astype(np.float32) / 255.0

        if bloom > 0.02:
            bright = np.maximum(img_f - 0.48, 0.0)
            w4, h4 = max(2, self.w // 4), max(2, self.h // 4)
            w8, h8 = max(2, self.w // 8), max(2, self.h // 8)
            b1 = cv2.GaussianBlur(cv2.resize(bright, (w4, h4), interpolation=cv2.INTER_AREA), (0, 0), 3.5)
            b2 = cv2.GaussianBlur(cv2.resize(b1, (w8, h8), interpolation=cv2.INTER_AREA), (0, 0), 8.0)
            glow = cv2.resize(b1, (self.w, self.h)) * 0.55 + cv2.resize(b2, (self.w, self.h)) * 0.80
            glow[..., 2] *= (1.0 + halation * 0.65)
            img_f = img_f + glow * bloom

        img_f = np.maximum((img_f - 0.5) * contrast + 0.5, 0.0)
        img_f = self._aces_filmic(img_f * 1.14) * self.vignette

        if grain > 0.003:
            gh, gw = max(2, self.h // 2), max(2, self.w // 2)
            g_n = np.random.normal(0.0, grain * 0.40, (gh, gw)).astype(np.float32)
            g_n = cv2.resize(g_n, (self.w, self.h), interpolation=cv2.INTER_NEAREST)[..., None]
            img_f = np.clip(img_f + g_n, 0.0, 1.0)

        out = (img_f * 255.0).astype(np.uint8)

        if ca_strength > 0.2:
            s = ca_strength * 0.0028
            dx = self.nx * self.r * self.w * s
            dy = self.ny * self.r * self.h * s
            b, g, r = cv2.split(out)
            r_o = cv2.remap(r, (self.xx + dx).astype(np.float32), (self.yy + dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            b_o = cv2.remap(b, (self.xx - dx).astype(np.float32), (self.yy - dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            out = cv2.merge((b_o, g, r_o))

        return out
