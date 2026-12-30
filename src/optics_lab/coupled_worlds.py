# (C) Rebeldía Cósmica | Cosmic Optics Lab v6.1
# 3 Ecosistemas Físicos Acoplados Calibrados + Vectorizados

import cv2
import numpy as np
from optics_lab.optics_engine import OPTICAL_PALETTES, OpticalRenderer


class OilSlickLBMGrayScottWorld:
    def __init__(self, width: int, height: int, seed: int = 42, palette: str = "chica_lunar_oil"):
        self.w = width
        self.h = height
        self.palette = palette
        self.optics = OpticalRenderer(width, height)
        np.random.seed(seed)

        # Aspect-preserving LBM/GS simulation grid (zero vertical stretch in 9:16 Reels!)
        if height > width:
            self.nx = max(96, int(round(256 * (width / max(float(height), 1.0)))) & ~1)
            self.ny = 256
        else:
            self.nx = 256
            self.ny = max(96, int(round(256 * (height / max(float(width), 1.0)))) & ~1)

        self.lbm_w = np.array([4/9, 1/9, 1/9, 1/9, 1/9, 1/36, 1/36, 1/36, 1/36], dtype=np.float32)
        self.lbm_cx = np.array([0, 1, 0, -1, 0, 1, -1, -1, 1], dtype=np.int32)
        self.lbm_cy = np.array([0, 0, 1, 0, -1, 1, 1, -1, -1], dtype=np.int32)
        self.F = np.ones((9, self.ny, self.nx), dtype=np.float32) + 0.02 * np.random.randn(9, self.ny, self.nx).astype(np.float32)
        for k in range(9):
            self.F[k] *= self.lbm_w[k]

        yy, xx = np.mgrid[0:self.ny, 0:self.nx].astype(np.float32)
        self.grid_x = xx
        self.grid_y = yy

        nx_n = (xx - self.nx * 0.5) / (self.ny * 0.5)
        ny_n = (yy - self.ny * 0.5) / (self.ny * 0.5)
        rr = np.sqrt(nx_n * nx_n + ny_n * ny_n)
        th = np.arctan2(ny_n, nx_n)
        self.oil_dye = np.clip(
            0.48 + 0.38 * np.sin(rr * 4.5 + th * 2.0) * np.cos(nx_n * 2.8 - ny_n * 2.4),
            0.05, 1.0,
        ).astype(np.float32)

        self.U = np.ones((self.ny, self.nx), dtype=np.float32)
        self.V = np.zeros((self.ny, self.nx), dtype=np.float32)
        self._seed_chemicals(count=24)
        for _ in range(35):
            lu = self._laplacian_periodic(self.U)
            lv = self._laplacian_periodic(self.V)
            uvv = self.U * self.V * self.V
            self.U = np.clip(self.U + (0.16 * lu - uvv + 0.045 * (1.0 - self.U)), 0.0, 1.0)
            self.V = np.clip(self.V + (0.08 * lv + uvv - (0.045 + 0.061) * self.V), 0.0, 1.0)

        self.phase_acc = 0.0
        self.feedback = np.zeros((self.h, self.w, 3), dtype=np.float32)

    def _seed_chemicals(self, count: int = 16):
        for _ in range(count):
            ry = np.random.randint(10, self.ny - 10)
            rx = np.random.randint(10, self.nx - 10)
            sz = np.random.randint(5, 13)
            # Smooth circular Gaussian seed (ZERO square box artifacts!)
            _yy, _xx = np.ogrid[-sz:sz, -sz:sz]
            _g = np.exp(-(_xx * _xx + _yy * _yy) / max(1.0, (sz * 0.55) ** 2)).astype(np.float32)
            _amp = float(np.random.uniform(0.55, 0.90))
            self.V[ry - sz:ry + sz, rx - sz:rx + sz] = np.clip(np.maximum(self.V[ry - sz:ry + sz, rx - sz:rx + sz], _g * _amp), 0.0, 1.0)
            self.U[ry - sz:ry + sz, rx - sz:rx + sz] = np.clip(self.U[ry - sz:ry + sz, rx - sz:rx + sz] * (1.0 - _g * 0.78), 0.15, 1.0)

    @staticmethod
    def _laplacian_periodic(arr: np.ndarray) -> np.ndarray:
        return (
            0.20 * (np.roll(arr, 1, axis=0) + np.roll(arr, -1, axis=0) + np.roll(arr, 1, axis=1) + np.roll(arr, -1, axis=1))
            + 0.05 * (
                np.roll(np.roll(arr, 1, axis=0), 1, axis=1)
                + np.roll(np.roll(arr, 1, axis=0), -1, axis=1)
                + np.roll(np.roll(arr, -1, axis=0), 1, axis=1)
                + np.roll(np.roll(arr, -1, axis=0), -1, axis=1)
            )
            - arr
        ) * 4.0

    def step_and_render(self, t: float, drums: float, bass: float, vocals: float, other: float, tension: float, obstacle_mask=None, skip_finish: bool = False, drums_hit: float = 0.0, bass_punch: float = 0.0, vocal_attack: float = 0.0, chord_change: float = 0.0) -> np.ndarray:
        for idx_j, (fx_r, fy_r, spd, sgn) in enumerate([(0.30, 0.26, 0.95, 1.0), (0.28, 0.24, 0.72, -1.0), (0.18, 0.30, 1.35, 1.0)]):
            cx = int(self.nx * (0.5 + fx_r * np.sin(t * spd + idx_j * 2.1)))
            cy = int(self.ny * (0.5 + fy_r * np.cos(t * spd * 0.85 + idx_j * 1.4)))
            r = 7
            y0, y1 = max(1, cy - r), min(self.ny - 1, cy + r)
            x0, x1 = max(1, cx - r), min(self.nx - 1, cx + r)
            _jy, _jx = np.ogrid[y0 - cy:y1 - cy, x0 - cx:x1 - cx]
            _jg = np.exp(-(_jx * _jx + _jy * _jy) / max(1.0, (r * 0.55) ** 2)).astype(np.float32)
            force = (0.020 + bass * 0.055 + drums * 0.060 + drums_hit * 0.11) * sgn
            ang = t * 1.7 * sgn + idx_j * 1.2
            self.F[1, y0:y1, x0:x1] += force * np.cos(ang) * _jg
            self.F[3, y0:y1, x0:x1] -= force * np.cos(ang) * _jg
            self.F[2, y0:y1, x0:x1] += force * np.sin(ang) * _jg
            self.F[4, y0:y1, x0:x1] -= force * np.sin(ang) * _jg
            self.oil_dye[y0:y1, x0:x1] = np.clip(self.oil_dye[y0:y1, x0:x1] + (0.14 + drums * 0.18 + drums_hit * 0.28) * _jg, 0.0, 1.0)

        tau = float(np.clip(0.90 - tension * 0.22, 0.64, 0.95))
        omega = 1.0 / tau
        for _ in range(3):
            rho = np.sum(self.F, axis=0)
            rho_s = np.maximum(rho, 1e-4)
            ux = (self.F[1] - self.F[3] + self.F[5] - self.F[6] - self.F[7] + self.F[8]) / rho_s
            uy = (self.F[2] - self.F[4] + self.F[5] + self.F[6] - self.F[7] - self.F[8]) / rho_s
            u2 = np.clip(ux * ux + uy * uy, 0.0, 0.22)
            for k in range(9):
                cu = self.lbm_cx[k] * ux + self.lbm_cy[k] * uy
                feq = self.lbm_w[k] * rho * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * u2)
                self.F[k] += omega * (feq - self.F[k])
                if self.lbm_cx[k] != 0:
                    self.F[k] = np.roll(self.F[k], int(self.lbm_cx[k]), axis=1)
                if self.lbm_cy[k] != 0:
                    self.F[k] = np.roll(self.F[k], int(self.lbm_cy[k]), axis=0)

        if np.any(np.isnan(self.F)) or np.max(np.abs(self.F)) > 6.0:
            self.F[:] = 1.0
            for k in range(9):
                self.F[k] *= self.lbm_w[k]

        rho = np.sum(self.F, axis=0)
        ux = np.clip((self.F[1] - self.F[3] + self.F[5] - self.F[6] - self.F[7] + self.F[8]) / np.maximum(rho, 1e-4), -0.35, 0.35)
        uy = np.clip((self.F[2] - self.F[4] + self.F[5] + self.F[6] - self.F[7] - self.F[8]) / np.maximum(rho, 1e-4), -0.35, 0.35)

        adv = 5.5 + bass * 11.5 + drums * 5.5 + drums_hit * 9.5 + bass_punch * 6.0
        mx = ((self.grid_x - ux * adv) % self.nx).astype(np.float32)
        my = ((self.grid_y - uy * adv) % self.ny).astype(np.float32)
        self.oil_dye = cv2.remap(self.oil_dye, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) * 0.992
        self.U = cv2.remap(self.U, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        self.V = cv2.remap(self.V, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

        f_rate = 0.036 + tension * 0.020 + vocals * 0.006
        k_rate = 0.064 - tension * 0.004 - drums * 0.002
        if float(np.mean(self.V)) < 0.03 or float(np.mean(self.V)) > 0.78:
            self._seed_chemicals(count=12)

        for _ in range(5):
            lu = self._laplacian_periodic(self.U)
            lv = self._laplacian_periodic(self.V)
            uvv = self.U * self.V * self.V
            self.U = np.clip(self.U + (0.16 * lu - uvv + f_rate * (1.0 - self.U)), 0.0, 1.0)
            self.V = np.clip(self.V + (0.08 * lv + uvv - (f_rate + k_rate) * self.V), 0.0, 1.0)

        if obstacle_mask is not None:
            om = cv2.resize(obstacle_mask, (self.nx, self.ny), interpolation=cv2.INTER_AREA)
            self.V = np.clip(self.V + om * 0.40, 0.0, 1.0)
            self.oil_dye = np.clip(self.oil_dye + om * 0.50, 0.0, 1.0)

        dy_ux, dx_ux = np.gradient(ux)
        dy_uy, dx_uy = np.gradient(uy)
        vort = np.clip(np.abs(dx_uy - dy_ux) * 10.0, 0.0, 1.0)
        v_norm = self.V / (float(np.percentile(self.V, 98)) + 0.08)

        raw_thick = self.oil_dye * 0.55 + np.clip(v_norm, 0.0, 1.0) * 0.45 + vort * 0.35
        t_lo, t_hi = float(np.percentile(raw_thick, 5)), float(np.percentile(raw_thick, 98))
        thickness = cv2.GaussianBlur(np.clip((raw_thick - t_lo) / (t_hi - t_lo + 1e-4), 0.0, 1.0), (5, 5), 0)
        energy_mask = np.clip(np.power(thickness, 0.78) * 0.85 + vort * 0.45, 0.0, 1.0)

        self.phase_acc += 2.4 + other * 10.5 + drums * 12.0 + chord_change * 38.0 + drums_hit * 18.0
        oil_bgr = self.optics.thin_film_interference(
            thickness, energy_mask=energy_mask, palette_key=self.palette,
            phase_shift_nm=self.phase_acc, light_angle=t * 0.48 + 0.6,
            spec_strength=0.85 + drums * 0.55,
        )

        M = cv2.getRotationMatrix2D((self.w * 0.5, self.h * 0.5), float(np.sin(t * 0.4) * 0.4), 1.005 + bass * 0.008)
        prev_z = cv2.warpAffine(self.feedback, M, (self.w, self.h), borderMode=cv2.BORDER_REFLECT_101)
        blend = np.maximum(oil_bgr.astype(np.float32), prev_z * (0.35 + vocals * 0.22))
        self.feedback = blend

        raw_out = np.clip(blend, 0, 255).astype(np.uint8)
        if skip_finish:
            return raw_out
        return self.optics.film_finish(
            raw_out,
            bloom=0.44 + drums * 0.35,
            halation=0.35 + vocals * 0.25,
            ca_strength=1.2 + drums * 3.0,
            grain=0.04,
            contrast=1.18,
        )


class CausticsWaveCliffordWorld:
    def __init__(self, width: int, height: int, seed: int = 42, palette: str = "acid_liquid_60s"):
        self.w = width
        self.h = height
        self.palette = palette
        self.optics = OpticalRenderer(width, height)
        np.random.seed(seed)

        # Aspect-preserving wave/Clifford simulation grid (zero portrait squash!)
        if height > width:
            self.sw = max(160, int(round(480 * (width / max(float(height), 1.0)))) & ~1)
            self.sh = 480
        else:
            self.sw = 480
            self.sh = max(160, int(round(480 * (height / max(float(width), 1.0)))) & ~1)
        self.wave_u = np.zeros((self.sh, self.sw), dtype=np.float32)
        self.wave_prev = np.zeros_like(self.wave_u)
        self.cliff_grid = np.zeros((self.sh, self.sw), dtype=np.float32)

        self.n_pts = 24000
        self.px = np.random.uniform(-2.0, 2.0, self.n_pts).astype(np.float32)
        self.py = np.random.uniform(-2.0, 2.0, self.n_pts).astype(np.float32)

        yy, xx = np.mgrid[0:self.sh, 0:self.sw].astype(np.float32)
        rr = np.sqrt(((xx - self.sw * 0.5) / 32.0) ** 2 + ((yy - self.sh * 0.5) / 32.0) ** 2)
        self.wave_u = (np.cos(rr * 2.6) * np.exp(-rr * 0.30)).astype(np.float32)
        self.wave_prev = self.wave_u.copy()

    def step_and_render(self, t: float, drums: float, bass: float, vocals: float, other: float, tension: float, obstacle_mask=None, skip_finish: bool = False, drums_hit: float = 0.0, bass_punch: float = 0.0, vocal_attack: float = 0.0, chord_change: float = 0.0) -> np.ndarray:
        pal = OPTICAL_PALETTES.get(self.palette, OPTICAL_PALETTES["acid_liquid_60s"])

        if drums > 0.25 or (int(t * 24) % 5 == 0):
            angle = t * 1.9
            rad_x = self.sw * (0.14 + 0.24 * bass)
            rad_y = self.sh * (0.14 + 0.24 * bass)
            for sgn in (-1.0, 1.0):
                px = int(np.clip(self.sw * 0.5 + sgn * np.cos(angle) * rad_x, 4, self.sw - 5))
                py = int(np.clip(self.sh * 0.5 + sgn * np.sin(angle) * rad_y, 4, self.sh - 5))
                _wy, _wx = np.ogrid[-4:5, -4:5]
                _wg = np.exp(-(_wx * _wx + _wy * _wy) / 5.5).astype(np.float32)
                self.wave_u[py - 4:py + 5, px - 4:px + 5] += _wg * (0.42 + drums * 0.95 + drums_hit * 1.65) * sgn

        if obstacle_mask is not None:
            om = cv2.resize(obstacle_mask, (self.sw, self.sh), interpolation=cv2.INTER_AREA)
            self.wave_u += om * np.sin(t * 9.0) * 0.45

        c2 = 0.22 + bass * 0.08
        for _ in range(3):
            lap = (
                np.roll(self.wave_u, 1, axis=0) + np.roll(self.wave_u, -1, axis=0)
                + np.roll(self.wave_u, 1, axis=1) + np.roll(self.wave_u, -1, axis=1)
                - 4.0 * self.wave_u
            )
            nxt = (2.0 * self.wave_u - self.wave_prev + c2 * lap) * 0.988
            self.wave_prev, self.wave_u = self.wave_u, nxt

        if np.max(np.abs(self.wave_u)) > 18.0 or np.any(np.isnan(self.wave_u)):
            self.wave_u = np.nan_to_num(self.wave_u) * 0.35
            self.wave_prev = np.nan_to_num(self.wave_prev) * 0.35

        a = -1.60 + np.sin(t * 0.28) * 0.30 + tension * 0.24 + chord_change * 0.22
        b = 1.72 + np.cos(t * 0.23) * 0.26 - other * 0.18 - chord_change * 0.16
        c = 1.05 + np.sin(t * 0.17) * 0.35
        d = 0.74 + np.cos(t * 0.31) * 0.32 + vocals * 0.16

        self.cliff_grid *= 0.70
        s_iso = min(self.sw, self.sh) / 4.8
        sx, sy = s_iso, s_iso
        cx, cy = self.sw * 0.5, self.sh * 0.5
        for step_k in range(5):
            nx = np.sin(a * self.py) + c * np.cos(a * self.px)
            ny = np.sin(b * self.px) + d * np.cos(b * self.py)
            self.px, self.py = nx, ny
            if step_k >= 1:
                ix = (self.px * sx + cx).astype(np.int32)
                iy = (self.py * sy + cy).astype(np.int32)
                m = (ix >= 0) & (ix < self.sw) & (iy >= 0) & (iy < self.sh)
                np.add.at(self.cliff_grid, (iy[m], ix[m]), 1.0)

        cliff_log = np.log1p(self.cliff_grid)
        cliff_norm = cliff_log / (float(np.percentile(cliff_log, 99.5)) + 1e-6)
        cliff_norm = np.clip(cliff_norm, 0.0, 1.0)

        cliff_smooth = cv2.GaussianBlur(cliff_norm, (5, 5), 1.1)
        cliff_bgr = self.optics.thin_film_interference(
            cliff_smooth, energy_mask=np.power(cliff_smooth, 0.60), palette_key=self.palette,
            phase_shift_nm=t * 55.0, spec_strength=0.75,
        )

        wave_norm = np.tanh(self.wave_u * 0.55)
        refracted = self.optics.refract_and_caustics(
            wave_heightfield=wave_norm,
            bg_layer_bgr=cliff_bgr,
            refract_strength=16.0 + bass * 26.0 + drums * 12.0 + bass_punch * 18.0,
            dispersion=0.28 + vocals * 0.22,
            caustic_intensity=0.45 + bass * 0.35 + drums * 0.30,
            caustic_tint_bgr=pal["caustic_tint_bgr"],
        )

        if skip_finish:
            return refracted
        return self.optics.film_finish(
            refracted,
            bloom=0.44 + vocals * 0.32,
            halation=0.32 + drums * 0.25,
            ca_strength=1.0 + drums * 2.8,
            grain=0.04,
            contrast=1.22,
        )


class QuantumKerrGPEWorld:
    def __init__(self, width: int, height: int, seed: int = 42, palette: str = "quantum_obsidian"):
        self.w = width
        self.h = height
        self.palette = palette
        self.optics = OpticalRenderer(width, height)
        np.random.seed(seed)

        # Aspect-preserving isotropic GPE grid (dx ~= dy in both 16:9 and 9:16!)
        if height > width:
            self.sw = max(96, int(round(224 * (width / max(float(height), 1.0)))) & ~1)
            self.sh = 224
            x = np.linspace(-3.4, 3.4, self.sw, dtype=np.float32)
            y = np.linspace(-6.0, 6.0, self.sh, dtype=np.float32)
        else:
            self.sw = 224
            self.sh = max(96, int(round(224 * (height / max(float(width), 1.0)))) & ~1)
            x = np.linspace(-6.0, 6.0, self.sw, dtype=np.float32)
            y = np.linspace(-3.4, 3.4, self.sh, dtype=np.float32)
        self.X, self.Y = np.meshgrid(x, y)
        self.R2 = self.X * self.X + self.Y * self.Y
        self.TH = np.arctan2(self.Y, self.X)

        dx = float(x[1] - x[0])
        dy = float(y[1] - y[0])
        kx = np.fft.fftfreq(self.sw, d=dx) * 2.0 * np.pi
        ky = np.fft.fftfreq(self.sh, d=dy) * 2.0 * np.pi
        KX, KY = np.meshgrid(kx, ky)
        self.K2 = (KX * KX + KY * KY).astype(np.float32)

        env = np.exp(-self.R2 * 0.055)
        vort_phase = np.zeros_like(self.X)
        vort_centers = [(-2.4, -1.0, 1), (2.4, 1.0, -1), (-1.4, 1.5, -1), (1.4, -1.5, 1), (0.0, 0.0, 2), (3.5, -0.5, -1)]
        for vx, vy, charge in vort_centers:
            vort_phase += charge * np.arctan2(self.Y - vy, self.X - vx)
        carrier = 0.75 * np.cos(self.X * 1.4) + 0.75 * np.sin(self.Y * 1.6)
        self.psi = (env * (0.65 + 0.35 * np.cos(self.X * 1.1 + self.Y * 1.3)) * np.exp(1j * (vort_phase + carrier))).astype(np.complex64)
        self.psi /= np.sqrt(np.mean(np.abs(self.psi) ** 2) + 1e-8)

    def step_and_render(self, t: float, drums: float, bass: float, vocals: float, other: float, tension: float, obstacle_mask=None, skip_finish: bool = False, drums_hit: float = 0.0, bass_punch: float = 0.0, vocal_attack: float = 0.0, chord_change: float = 0.0) -> np.ndarray:
        pal = OPTICAL_PALETTES.get(self.palette, OPTICAL_PALETTES["quantum_obsidian"])

        omega_rot = t * (0.85 + other * 0.65)
        xr = self.X * np.cos(omega_rot) - self.Y * np.sin(omega_rot)
        yr = self.X * np.sin(omega_rot) + self.Y * np.cos(omega_rot)
        V = (
            0.055 * self.R2
            + (0.40 + drums * 0.85) * np.cos(xr * 0.95) * np.cos(yr * 0.95)
            + (0.45 + vocals * 1.05) * np.sin(self.TH * 4.0 - t * 2.4) * np.exp(-self.R2 * 0.05)
        ).astype(np.float32)

        if obstacle_mask is not None:
            om = cv2.resize(obstacle_mask, (self.sw, self.sh), interpolation=cv2.INTER_AREA)
            V += om * 3.2

        g = 1.1 + tension * 1.8 + bass * 1.0
        dt = 0.022
        prop_k = np.exp((-0.5j * dt - 0.018 * dt) * self.K2).astype(np.complex64)

        for _ in range(3):
            dens = self.psi.real ** 2 + self.psi.imag ** 2
            self.psi *= np.exp(-0.5j * (V + g * dens) * dt)
            self.psi = np.fft.ifft2(np.fft.fft2(self.psi) * prop_k).astype(np.complex64)
            dens2 = self.psi.real ** 2 + self.psi.imag ** 2
            self.psi *= np.exp(-0.5j * (V + g * dens2) * dt)

        norm = float(np.sqrt(np.mean(np.abs(self.psi) ** 2) + 1e-8))
        if np.isnan(norm) or norm < 1e-5:
            self.psi = (np.exp(-self.R2 * 0.06) * np.exp(1j * self.TH * 2.0)).astype(np.complex64)
        else:
            self.psi /= norm

        quantum_bgr = self.optics.quantum_domain_coloring(
            self.psi,
            phase_offset=t * 0.06 + other * 0.28 + chord_change * 0.35,
            vortex_boost=1.05 + vocals * 0.95 + drums * 0.60,
        )

        rs_norm = min(0.14, 0.055 + bass * 0.055 + tension * 0.03 + bass_punch * 0.025)
        spin = 0.35 + other * 0.85 + tension * 0.55
        off_x = float(np.sin(t * 0.45) * 0.14)
        off_y = float(np.cos(t * 0.37) * 0.09)

        lensed = self.optics.apply_relativistic_lensing(
            quantum_bgr,
            rs_norm=rs_norm,
            spin=spin,
            center_offset=(off_x, off_y),
            beaming_tint_bgr=pal["accent_bgr"],
        )

        if skip_finish:
            return lensed
        return self.optics.film_finish(
            lensed,
            bloom=0.46 + drums * 0.35,
            halation=0.38 + vocals * 0.25,
            ca_strength=1.4 + drums * 3.4,
            grain=0.04,
            contrast=1.22,
        )


WORLDS_REGISTRY = {
    "oil_slick_lbm_gs": {
        "cls": OilSlickLBMGrayScottWorld,
        "title": "Proyección Líquida Iridiscente (LBM + Gray-Scott + Thin-Film)",
        "default_palette": "chica_lunar_oil",
    },
    "caustics_wave_clifford": {
        "cls": CausticsWaveCliffordWorld,
        "title": "Cáusticas Refractivas (Wave Snell + Clifford Flame)",
        "default_palette": "acid_liquid_60s",
    },
    "quantum_kerr_gpe": {
        "cls": QuantumKerrGPEWorld,
        "title": "Óptica Cuántica + Relatividad (GPE SSFM + Vórtices + Kerr)",
        "default_palette": "quantum_obsidian",
    },
}


def create_world(world_name: str, width: int, height: int, seed: int = 42, palette: str = None):
    info = WORLDS_REGISTRY.get(world_name, WORLDS_REGISTRY["oil_slick_lbm_gs"])
    pal = palette or info["default_palette"]
    return info["cls"](width, height, seed=seed, palette=pal)
