# (C) Rebeldia Cosmica | Cosmic Optics Lab v7.0
# Motor de Optica Fisica Real Calibrado Cinematograficamente

import cv2
import numpy as np


OPTICAL_PALETTES = {
    "chica_lunar_oil": {
        "name": "Chica Lunar (Pelicula Ultravioleta / Cian / Oro)",
        "film_offset_nm": 410.0,
        "film_span_nm": 760.0,
        "n_film": 1.48,
        "ambient_bgr": (14, 4, 20),
        "caustic_tint_bgr": (255, 190, 55),
        "accent_bgr": (235, 55, 255),
    },
    "acid_liquid_60s": {
        "name": "Proyeccion Liquida 60s (Aceite Psicodelico Puro)",
        "film_offset_nm": 290.0,
        "film_span_nm": 920.0,
        "n_film": 1.54,
        "ambient_bgr": (10, 6, 14),
        "caustic_tint_bgr": (255, 220, 60),
        "accent_bgr": (195, 35, 255),
    },
    "quantum_obsidian": {
        "name": "Obsidiana Cuantica (Eclipse Violeta + Cian Electrico)",
        "film_offset_nm": 510.0,
        "film_span_nm": 640.0,
        "n_film": 1.40,
        "ambient_bgr": (8, 3, 14),
        "caustic_tint_bgr": (255, 130, 230),
        "accent_bgr": (255, 215, 45),
    },
    "solar_amber": {
        "name": "Fosforo Ambar / Oxido Cosmico",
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
        # Aspect-aware smooth optical vignette (radial in normalized diagonal so 9:16 top/bottom stay luminous)
        rx = (xx - self.w * 0.5) / max(self.w * 0.5, 1.0)
        ry = (yy - self.h * 0.5) / max(self.h * 0.5, 1.0)
        r_ell = np.sqrt(rx * rx + ry * ry)
        self.vignette = np.clip(1.0 - 0.24 * np.power(r_ell, 2.0), 0.42, 1.0)[..., None].astype(np.float32)

    @staticmethod
    def _surface_normals(heightfield: np.ndarray, slope_scale: float = 5.5) -> tuple:
        f = cv2.GaussianBlur(heightfield.astype(np.float32), (3, 3), 0)
        gx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3) * float(slope_scale)
        gy = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3) * float(slope_scale)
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
        thickness_bias_nm: float = 0.0,
        iridescence_boost: float = 1.0,
        rim_tint_bgr: tuple = None,
    ) -> np.ndarray:
        pal = OPTICAL_PALETTES.get(palette_key, OPTICAL_PALETTES["chica_lunar_oil"])
        f = self._resize_cover(thickness_field.astype(np.float32), self.w, self.h, interp=cv2.INTER_CUBIC)
        blur_sig = max(1.6, self.min_dim * 0.0036)
        f = cv2.GaussianBlur(np.clip(np.nan_to_num(f, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0), (0, 0), blur_sig)

        slope_scale = 5.4 * (540.0 / max(self.min_dim, 128.0)) ** 0.35
        nx, ny, nz = self._surface_normals(f, slope_scale=slope_scale)

        # Optical path difference with physical refractive index + bass thickness bias
        d_nm = float(pal["film_offset_nm"]) + float(thickness_bias_nm) + f * float(pal["film_span_nm"]) + float(phase_shift_nm)
        cos_theta = np.clip(nz, 0.20, 1.0)
        opd = 2.0 * float(pal["n_film"]) * d_nm * cos_theta

        # Two-order Airy interference using exact cos(2p) = 2*cos^2(p) - 1 identity (2x faster!)
        two_pi = 2.0 * np.pi
        c_r = np.cos(two_pi * opd / 648.0 + np.pi)
        c_g = np.cos(two_pi * opd / 532.0 + np.pi)
        c_b = np.cos(two_pi * opd / 458.0 + np.pi)

        coh = 1.0 - np.clip(f * 0.28, 0.0, 0.45)
        i_r = 0.50 + 0.44 * coh * c_r + 0.07 * (2.0 * c_r * c_r - 1.0)
        i_g = 0.50 + 0.44 * coh * c_g + 0.07 * (2.0 * c_g * c_g - 1.0)
        i_b = 0.50 + 0.44 * coh * c_b + 0.07 * (2.0 * c_b * c_b - 1.0)

        irid_bgr = np.clip(np.stack([i_b, i_g, i_r], axis=-1), 0.0, 1.0).astype(np.float32)
        irid_bgr = np.sqrt(irid_bgr) * (0.28 + 0.72 * irid_bgr)
        # Subtle saturation lift controlled by iridescence_boost
        if abs(iridescence_boost - 1.0) > 1e-3:
            luma = (0.114 * irid_bgr[..., 0] + 0.587 * irid_bgr[..., 1] + 0.299 * irid_bgr[..., 2])[..., None]
            irid_bgr = np.clip(luma + (irid_bgr - luma) * float(iridescence_boost), 0.0, 1.0)

        # Schlick Fresnel grazing reflection + dual-light key/rim sculpture (fast mul, zero slow pow!)
        one_minus_cos = np.clip(1.0 - cos_theta, 0.0, 1.0)
        fresnel = 0.12 + 0.88 * (one_minus_cos * one_minus_cos)

        lx, ly, lz = float(np.cos(light_angle) * 0.68), float(np.sin(light_angle) * 0.68), 0.74
        diffuse_key = np.clip(nx * lx + ny * ly + nz * lz, 0.14, 1.0)
        rx_l, ry_l, rz_l = -lx * 0.85, -ly * 0.85, 0.52
        rl_base = np.clip(nx * rx_l + ny * ry_l + nz * rz_l, 0.0, 1.0)
        rim_light = (rl_base * rl_base) * fresnel

        hx, hy, hz = lx, ly, lz + 1.0
        hlen = float(np.sqrt(hx * hx + hy * hy + hz * hz))
        ndoth = np.clip((nx * hx + ny * hy + nz * hz) / hlen, 0.0, 1.0)
        n2 = ndoth * ndoth
        n4 = n2 * n2
        n8 = n4 * n4
        n12 = n8 * n4
        n32 = n8 * n8 * n8 * n8
        spec_crisp = n32 * 0.76 + n12 * 0.22

        if energy_mask is not None:
            em = self._resize_cover(energy_mask.astype(np.float32), self.w, self.h, interp=cv2.INTER_CUBIC)
            em = np.clip(np.nan_to_num(em, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0)
            vis = np.clip(np.sqrt(em) * (0.35 + 0.65 * em), 0.02, 1.0)
        else:
            vis = np.clip(np.sqrt(f) * (0.35 + 0.65 * f), 0.02, 1.0)

        # Valley ambient occlusion keeps dark liquid wells rich and velvety
        valley_ao = 0.16 + 0.84 * (vis * np.sqrt(vis))

        amb = np.array(pal["ambient_bgr"], dtype=np.float32).reshape(1, 1, 3) / 255.0
        if rim_tint_bgr is not None:
            rim_col = np.array(rim_tint_bgr, dtype=np.float32).reshape(1, 1, 3) / 255.0
        else:
            rim_col = np.array(pal["accent_bgr"], dtype=np.float32).reshape(1, 1, 3) / 255.0

        body_gain = (valley_ao * (0.34 + 0.82 * diffuse_key) * (0.70 + 0.55 * fresnel))[..., None]
        spec_gain = (spec_crisp * float(spec_strength) * 0.58 * vis)[..., None]
        rim_gain = (rim_light * 0.65 * vis)[..., None]

        color = (
            amb * (1.0 - vis * 0.72)[..., None]
            + irid_bgr * body_gain
            + rim_gain * (0.55 * rim_col + 0.45 * irid_bgr)
            + spec_gain * (0.30 + 0.70 * irid_bgr)
        )
        # Soft highlight rolloff so thin-film crests never clip harshly
        color = color / (1.0 + np.maximum(color - 0.88, 0.0) * 0.65)
        return np.clip(color * 255.0, 0, 255).astype(np.uint8)

    def refract_and_caustics(
        self,
        wave_heightfield: np.ndarray,
        bg_layer_bgr: np.ndarray,
        refract_strength: float = 38.0,
        dispersion: float = 0.25,
        caustic_intensity: float = 1.15,
        caustic_tint_bgr: tuple = (255, 190, 55),
        shimmer: float = 0.0,
    ) -> np.ndarray:
        h_f = self._resize_cover(wave_heightfield.astype(np.float32), self.w, self.h, interp=cv2.INTER_CUBIC)
        h_f = np.nan_to_num(h_f, nan=0.0, posinf=1.0, neginf=-1.0)
        blur_sig = max(2.2, self.min_dim * 0.0055)
        h_f = cv2.GaussianBlur(h_f, (0, 0), blur_sig)
        gx = cv2.Sobel(h_f, cv2.CV_32F, 1, 0, ksize=5) * 0.25
        gy = cv2.Sobel(h_f, cv2.CV_32F, 0, 1, ksize=5) * 0.25

        if bg_layer_bgr.shape[:2] != (self.h, self.w):
            bg_layer_bgr = self._resize_cover(bg_layer_bgr, self.w, self.h, interp=cv2.INTER_CUBIC)

        b, g, r = cv2.split(bg_layer_bgr)
        disp = float(np.clip(dispersion, 0.0, 0.75))
        s_g = float(refract_strength)
        s_r = s_g * (1.0 - disp)
        s_b = s_g * (1.0 + disp)

        r_ref = cv2.remap(r, (self.xx + gx * s_r).astype(np.float32), (self.yy + gy * s_r).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        g_ref = cv2.remap(g, (self.xx + gx * s_g).astype(np.float32), (self.yy + gy * s_g).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        b_ref = cv2.remap(b, (self.xx + gx * s_b).astype(np.float32), (self.yy + gy * s_b).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        refracted = cv2.merge((b_ref, g_ref, r_ref)).astype(np.float32)

        # Analytical Hessian convergence & divergence (energy-conserving liquid optics!)
        dxx = cv2.Sobel(gx, cv2.CV_32F, 1, 0, ksize=3)
        dyy = cv2.Sobel(gy, cv2.CV_32F, 0, 1, ksize=3)
        lap = dxx + dyy
        conv_raw = np.maximum(-lap, 0.0)
        div_raw = np.maximum(lap, 0.0)

        # Dual-scale caustics: soft-saturated against 96th percentile so entire caustic web glows evenly without hotspots
        conv_fine = cv2.GaussianBlur(conv_raw, (0, 0), max(1.3, self.min_dim * 0.0026))
        conv_wide = cv2.GaussianBlur(conv_raw, (0, 0), max(3.2, self.min_dim * 0.0068))
        c_ref = float(np.percentile(conv_fine, 96.0)) * 2.1 + 1e-6
        d_max = float(np.percentile(div_raw, 98.0)) + 1e-6

        cf_n = np.tanh(conv_fine / c_ref) * 1.15
        cw_n = np.tanh(conv_wide / (c_ref * 0.85 + 1e-6))
        caustic_core = cf_n * cf_n
        caustic_halo = cw_n * np.sqrt(np.maximum(cw_n, 0.0)) * 0.42
        caustics_hd = np.clip(caustic_core + caustic_halo, 0.0, 1.45).astype(np.float32)

        # Ray-divergence trough darkening creates dramatic 3D underwater depth
        trough_shadow = 1.0 - 0.24 * np.clip(div_raw / d_max, 0.0, 1.0)

        # Gradient-aligned prismatic spectral dispersion (ZERO wraparound edge artifacts!)
        g_mag = np.sqrt(gx * gx + gy * gy) + 1e-5
        shift_px = (1.6 + disp * 4.5 + float(shimmer) * 1.8) * (self.min_dim / 540.0)
        dx_d = (gx / g_mag) * shift_px
        dy_d = (gy / g_mag) * shift_px
        c_b = cv2.remap(caustics_hd, (self.xx + dx_d).astype(np.float32), (self.yy + dy_d).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        c_r = cv2.remap(caustics_hd, (self.xx - dx_d).astype(np.float32), (self.yy - dy_d).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

        # Crisp specular glint on steep crests
        cc_cl = np.clip(caustic_core, 0.0, 1.0)
        crest_glint = (cc_cl * cc_cl * cc_cl) * (46.0 + 36.0 * float(shimmer))

        tint = np.array(caustic_tint_bgr, dtype=np.float32).reshape(1, 1, 3)
        caustic_rgb = np.stack([c_b, caustics_hd, c_r], axis=-1) * (tint * 0.90 + 28.0) + crest_glint[..., None]

        out = refracted * (0.94 * trough_shadow[..., None]) + caustic_rgb * float(caustic_intensity)
        # Soft shoulder rolloff prevents washed-out white clipping
        out_n = out / 255.0
        out_n = out_n / (1.0 + np.maximum(out_n - 0.92, 0.0) * 0.55)
        return np.clip(out_n * 255.0, 0, 255).astype(np.uint8)

    def quantum_domain_coloring(
        self,
        psi_complex: np.ndarray,
        phase_offset: float = 0.0,
        vortex_boost: float = 1.35,
        ribbon_glow: float = 0.0,
        current_boost: float = 0.45,
    ) -> np.ndarray:
        psi_clean = np.nan_to_num(psi_complex, nan=0.0, posinf=0.0, neginf=0.0)
        amp = np.abs(psi_clean).astype(np.float32)
        phase = np.angle(psi_clean).astype(np.float32)

        def _wrap(d):
            return (d + np.pi) % (2.0 * np.pi) - np.pi

        # Exact topological winding number around each 2x2 plaquette (masked to active condensate, zero border wrap!)
        p_x = np.roll(phase, -1, axis=1)
        p_y = np.roll(phase, -1, axis=0)
        p_xy = np.roll(p_x, -1, axis=0)
        d1 = _wrap(p_x - phase)
        d2 = _wrap(p_xy - p_x)
        d3 = _wrap(p_y - p_xy)
        d4 = _wrap(phase - p_y)
        winding = np.abs(d1 + d2 + d3 + d4) / (2.0 * np.pi)

        dens = amp * amp
        p97 = float(np.percentile(dens, 97.5)) + 1e-8
        dens_n = np.clip(dens / p97, 0.0, 1.35)
        lum = np.clip(dens_n, 0.0, 1.0)

        # Gate vortices by local condensate density + strip 2px periodic border so zero outer-corner speckles appear
        dens_gate = np.clip((dens_n - 0.06) * 4.5, 0.0, 1.0)
        vortex_core = (np.clip((winding - 0.48) * 3.0, 0.0, 1.0) * dens_gate).astype(np.float32)
        vortex_core[:2, :] = 0.0
        vortex_core[-2:, :] = 0.0
        vortex_core[:, :2] = 0.0
        vortex_core[:, -2:] = 0.0
        vortex_tight = cv2.GaussianBlur(vortex_core, (3, 3), 0.7)
        vortex_halo = cv2.GaussianBlur(vortex_core, (9, 9), 2.4)

        # Superfluid probability current magnitude: |J| ~ |psi|^2 * |grad(phase)|
        grad_p_sq = d1 * d1 + d4 * d4
        j_mag = dens_n * np.sqrt(grad_p_sq + 1e-6)
        j_p98 = float(np.percentile(j_mag, 98.5)) + 1e-6
        jn = np.clip(j_mag / j_p98, 0.0, 1.2)
        current_lines = jn * np.sqrt(jn)

        # Perceptually balanced harmonic domain coloring (indigo -> electric cyan -> violet -> solar gold)
        t = (phase + np.pi) / (2.0 * np.pi) + float(phase_offset)
        r = 0.46 + 0.50 * np.cos(2.0 * np.pi * (t + 0.02))
        g = 0.36 + 0.50 * np.cos(2.0 * np.pi * (t + 0.28))
        b = 0.58 + 0.42 * np.cos(2.0 * np.pi * (t + 0.62))
        base_col = np.clip(np.stack([b, g, r], axis=-1), 0.0, 1.0).astype(np.float32)

        # Crisp antialiased phase-contour streamlines + vocal harmonic ribbon enhancement
        iso_phase = 0.58 + 0.48 * np.power(0.5 + 0.5 * np.cos(phase * 6.0), 2.4)
        ribbon = np.power(0.5 + 0.5 * np.cos(phase * 3.0 + float(phase_offset) * 6.28318), 4.0) * lum
        bgr = (
            base_col * (lum * iso_phase * 1.12)[..., None]
            + (0.35 + 0.65 * base_col) * (current_lines * float(current_boost))[..., None]
            + np.array([0.92, 0.84, 1.0], dtype=np.float32).reshape(1, 1, 3) * (ribbon * float(ribbon_glow) * 0.55)[..., None]
        )

        # Multi-scale glowing topological vortex cores (pinpoint white-gold core + electric cyan-violet halo)
        vortex_core_col = np.array([1.0, 0.92, 0.72], dtype=np.float32).reshape(1, 1, 3)
        vortex_halo_col = np.array([1.0, 0.74, 0.38], dtype=np.float32).reshape(1, 1, 3)
        vb = float(vortex_boost)
        bgr = (
            bgr
            + vortex_tight[..., None] * vortex_core_col * (vb * 0.95)
            + vortex_halo[..., None] * vortex_halo_col * (vb * 0.55)
        )

        bgr = bgr / (1.0 + np.maximum(bgr - 0.90, 0.0) * 0.55)
        bgr_hd = self._resize_cover(np.clip(bgr * 255.0, 0, 255).astype(np.uint8), self.w, self.h, interp=cv2.INTER_CUBIC)
        return bgr_hd

    def apply_relativistic_lensing(
        self,
        bgr_frame: np.ndarray,
        rs_norm: float = 0.16,
        spin: float = 0.35,
        center_offset: tuple = (0.0, 0.0),
        beaming_tint_bgr: tuple = (255, 130, 220),
        lensing_pulse: float = 0.0,
        spin_phase: float = 0.6,
    ) -> np.ndarray:
        if rs_norm <= 0.01:
            return bgr_frame

        ox, oy = float(center_offset[0]), float(center_offset[1])
        dx = self.nx - ox
        dy = self.ny - oy
        r = np.sqrt(dx * dx + dy * dy) + 1e-5
        th = np.arctan2(dy, dx)

        rs = float(rs_norm) * (1.0 + 0.12 * float(lensing_pulse))
        r_src = r - (rs * rs) / np.maximum(r, rs * 0.68)
        d_theta = float(spin) * (rs ** 2.25) / (np.power(r, 2.05) + 0.012)
        th_src = th + d_theta

        # Subtle gravitational chromatic dispersion near the Einstein ring
        cos_t = np.cos(th_src)
        sin_t = np.sin(th_src)
        half_min = self.min_dim * 0.5
        mx_g = (self.w * 0.5 + (ox + r_src * cos_t) * half_min).astype(np.float32)
        my_g = (self.h * 0.5 + (oy + r_src * sin_t) * half_min).astype(np.float32)

        disp_r = (0.008 + 0.012 * float(lensing_pulse)) * rs / (r + rs * 0.5)
        r_b = r_src - disp_r
        r_r = r_src + disp_r
        mx_b = (self.w * 0.5 + (ox + r_b * cos_t) * half_min).astype(np.float32)
        my_b = (self.h * 0.5 + (oy + r_b * sin_t) * half_min).astype(np.float32)
        mx_r = (self.w * 0.5 + (ox + r_r * cos_t) * half_min).astype(np.float32)
        my_r = (self.h * 0.5 + (oy + r_r * sin_t) * half_min).astype(np.float32)

        ch_b, ch_g, ch_r = cv2.split(bgr_frame)
        lb = cv2.remap(ch_b, mx_b, my_b, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        lg = cv2.remap(ch_g, mx_g, my_g, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        lr = cv2.remap(ch_r, mx_r, my_r, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        lensed = cv2.merge((lb, lg, lr)).astype(np.float32)

        # Smooth antialiased event horizon shadow
        eh_mask = np.clip((r - rs * 0.84) / (rs * 0.14 + 1e-4), 0.0, 1.0)[..., None]

        # Primary photon ring (n=1) + razor-thin secondary sub-ring (n=2) + soft relativistic accretion halo
        sub_ring = np.exp(-(((r - rs * 1.03) / (rs * 0.032 + 1e-4)) ** 2)) * (0.72 + 0.45 * float(lensing_pulse))
        photon_ring = np.exp(-(((r - rs * 1.15) / (rs * 0.085 + 1e-4)) ** 2)) * (0.92 + 0.35 * float(lensing_pulse))
        inner_halo = np.exp(-(((r - rs * 1.42) / (rs * 0.28 + 1e-4)) ** 2)) * 0.42

        # Kerr relativistic Doppler beaming (approaching side hotter/brighter, receding side deeper)
        beam_ang = th - float(spin_phase)
        doppler = 0.58 + 0.62 * np.cos(beam_ang)
        shear_arc = (0.78 + 0.22 * np.cos(2.0 * beam_ang + float(spin) * 2.2))

        ring_col = np.array(beaming_tint_bgr, dtype=np.float32).reshape(1, 1, 3) * 0.72 + 88.0
        hot_col = np.array([255.0, 240.0, 225.0], dtype=np.float32).reshape(1, 1, 3)

        glow_ring = ((photon_ring + inner_halo) * doppler * shear_arc)[..., None] * ring_col
        glow_core = (sub_ring * np.clip(doppler * 1.15, 0.35, 1.45))[..., None] * hot_col

        out = lensed * eh_mask + glow_ring + glow_core
        out_n = out / 255.0
        out_n = out_n / (1.0 + np.maximum(out_n - 0.94, 0.0) * 0.55)
        return np.clip(out_n * 255.0, 0, 255).astype(np.uint8)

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
            bright = np.maximum(img_f - 0.46, 0.0)
            w4, h4 = max(2, self.w // 4), max(2, self.h // 4)
            w8, h8 = max(2, self.w // 8), max(2, self.h // 8)
            b1 = cv2.GaussianBlur(cv2.resize(bright, (w4, h4), interpolation=cv2.INTER_AREA), (0, 0), 3.2)
            b2 = cv2.GaussianBlur(cv2.resize(b1, (w8, h8), interpolation=cv2.INTER_AREA), (0, 0), 7.5)
            glow = cv2.resize(b1, (self.w, self.h)) * 0.52 + cv2.resize(b2, (self.w, self.h)) * 0.78
            glow[..., 2] *= (1.0 + float(halation) * 0.65)
            img_f = img_f + glow * float(bloom)

        img_f = np.maximum((img_f - 0.5) * float(contrast) + 0.5, 0.0)
        img_f = self._aces_filmic(img_f * 1.12) * self.vignette

        if grain > 0.003:
            gh, gw = max(2, self.h // 2), max(2, self.w // 2)
            g_n = np.random.normal(0.0, float(grain) * 0.38, (gh, gw)).astype(np.float32)
            g_n = cv2.resize(g_n, (self.w, self.h), interpolation=cv2.INTER_NEAREST)[..., None]
            img_f = np.clip(img_f + g_n, 0.0, 1.0)

        out = (img_f * 255.0).astype(np.uint8)

        if ca_strength > 0.2:
            # Isotropic radial chromatic aberration (identical optical angle in 9:16 and 16:9!)
            s = float(ca_strength) * 0.0024
            dx = self.nx * self.r * self.min_dim * s
            dy = self.ny * self.r * self.min_dim * s
            b, g, r = cv2.split(out)
            r_o = cv2.remap(r, (self.xx + dx).astype(np.float32), (self.yy + dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            b_o = cv2.remap(b, (self.xx - dx).astype(np.float32), (self.yy - dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            out = cv2.merge((b_o, g, r_o))

        return out
