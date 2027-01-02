# (C) Rebeldia Cosmica | Cosmic Optics Lab v7.0
# 3 Ecosistemas Fisicos Acoplados Instrumento-Reactivos + Vectorizados (9:16 & 16:9 Isotropicos)

import cv2
import numpy as np
from optics_lab.optics_engine import OPTICAL_PALETTES, OpticalRenderer


def _safe_f(val, default: float = 0.0, lo: float = 0.0, hi: float = 2.0) -> float:
    try:
        v = float(val)
        if not np.isfinite(v):
            return default
        return float(np.clip(v, lo, hi))
    except (TypeError, ValueError):
        return default


def _extract_instrument_features(
    drums: float,
    bass: float,
    vocals: float,
    other: float,
    tension: float,
    drums_hit: float,
    bass_punch: float,
    vocal_attack: float,
    chord_change: float,
    stems: dict = None,
    extra: dict = None,
) -> dict:
    """Reads optional extended stem keys safely while remaining 100% backwards compatible."""
    src = {}
    if isinstance(stems, dict):
        src.update(stems)
    if isinstance(extra, dict):
        src.update(extra)

    dr = _safe_f(drums, 0.0, 0.0, 1.5)
    ba = _safe_f(bass, 0.0, 0.0, 1.5)
    vo = _safe_f(vocals, 0.0, 0.0, 1.5)
    ot = _safe_f(other, 0.0, 0.0, 1.5)
    te = _safe_f(tension, 0.0, 0.0, 1.5)
    dh = _safe_f(drums_hit, 0.0, 0.0, 1.5)
    bp = _safe_f(bass_punch, 0.0, 0.0, 1.5)
    va = _safe_f(vocal_attack, 0.0, 0.0, 1.5)
    cc = _safe_f(chord_change, 0.0, 0.0, 1.5)

    kick_hit = _safe_f(src.get("kick_hit", dh), dh, 0.0, 1.5)
    snare_hit = _safe_f(src.get("snare_hit", dh * 0.65), dh * 0.65, 0.0, 1.5)
    hihat = _safe_f(src.get("hihat_shimmer", src.get("hihat_hit", ot * 0.45)), ot * 0.45, 0.0, 1.5)
    cymbal_crash = _safe_f(src.get("cymbal_crash", 0.0), 0.0, 0.0, 1.5)
    sub_bass = _safe_f(src.get("sub_bass", ba), ba, 0.0, 1.5)
    sub_bass_punch = _safe_f(src.get("sub_bass_punch", bp), bp, 0.0, 1.5)
    mid_bass_groove = _safe_f(src.get("mid_bass_groove", ba), ba, 0.0, 1.5)
    harmonic_flux = _safe_f(src.get("harmonic_flux", src.get("guitar_flux", ot)), ot, 0.0, 1.5)
    melodic_bright = _safe_f(src.get("melodic_brightness", ot), ot, 0.0, 1.5)
    vocal_f0 = _safe_f(src.get("vocal_f0", 0.5), 0.5, 0.0, 1.5)
    vocal_presence = _safe_f(src.get("vocal_presence", vo), vo, 0.0, 1.5)
    vocal_vibrato = _safe_f(src.get("vocal_vibrato", 0.0), 0.0, 0.0, 1.5)
    vocal_phrase = _safe_f(src.get("vocal_phrase_energy", vo), vo, 0.0, 1.5)
    buildup = _safe_f(src.get("buildup_tension", src.get("buildup", te)), te, 0.0, 1.5)
    drop_impact = _safe_f(src.get("drop_impact", 0.0), 0.0, 0.0, 1.5)

    return {
        "drums": dr,
        "bass": max(ba, 0.55 * sub_bass + 0.45 * mid_bass_groove),
        "vocals": max(vo, 0.60 * vocal_presence + 0.40 * vocal_phrase),
        "other": ot,
        "tension": max(te, buildup * 0.85),
        "drums_hit": max(dh, kick_hit * 0.92, drop_impact * 0.95),
        "kick_hit": kick_hit,
        "snare_hit": snare_hit,
        "hihat": max(hihat, cymbal_crash * 0.85),
        "cymbal_crash": cymbal_crash,
        "bass_punch": max(bp, sub_bass_punch, drop_impact * 0.75),
        "sub_bass": sub_bass,
        "mid_bass_groove": mid_bass_groove,
        "vocal_attack": va,
        "vocal_f0": vocal_f0,
        "vocal_vibrato": vocal_vibrato,
        "guitar_flux": max(harmonic_flux, melodic_bright * 0.85),
        "melodic_brightness": melodic_bright,
        "chord_change": cc,
        "buildup": buildup,
        "drop_impact": drop_impact,
    }


class OilSlickLBMGrayScottWorld:
    def __init__(self, width: int, height: int, seed: int = 42, palette: str = "chica_lunar_oil"):
        self.w = int(width)
        self.h = int(height)
        self.palette = palette
        self.optics = OpticalRenderer(self.w, self.h)
        self._rng = np.random.RandomState(seed)

        # Aspect-preserving LBM/GS simulation grid (zero vertical stretch in 9:16 Reels!)
        if self.h > self.w:
            self.nx = max(96, int(round(256 * (self.w / max(float(self.h), 1.0)))) & ~1)
            self.ny = 256
        else:
            self.nx = 256
            self.ny = max(96, int(round(256 * (self.h / max(float(self.w), 1.0)))) & ~1)

        self.lbm_w = np.array([4 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 36, 1 / 36, 1 / 36, 1 / 36], dtype=np.float32)
        self.lbm_cx = np.array([0, 1, 0, -1, 0, 1, -1, -1, 1], dtype=np.int32)
        self.lbm_cy = np.array([0, 0, 1, 0, -1, 1, 1, -1, -1], dtype=np.int32)
        self.F = np.ones((9, self.ny, self.nx), dtype=np.float32) + 0.018 * self._rng.randn(9, self.ny, self.nx).astype(np.float32)
        for k in range(9):
            self.F[k] *= self.lbm_w[k]

        yy, xx = np.mgrid[0:self.ny, 0:self.nx].astype(np.float32)
        self.grid_x = xx
        self.grid_y = yy

        # Strictly isotropic normalized coordinates (same metric in 9:16 and 16:9)
        min_s = float(min(self.nx, self.ny)) * 0.5
        self.nx_iso = (xx - self.nx * 0.5) / min_s
        self.ny_iso = (yy - self.ny * 0.5) / min_s
        self.rr_iso = np.sqrt(self.nx_iso * self.nx_iso + self.ny_iso * self.ny_iso)
        self.th_iso = np.arctan2(self.ny_iso, self.nx_iso)

        self.oil_dye = np.clip(
            0.46 + 0.38 * np.sin(self.rr_iso * 4.2 + self.th_iso * 2.0) * np.cos(self.nx_iso * 2.6 - self.ny_iso * 2.4),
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
        self._chord_phase_vel = 0.0
        self._hit_idx = 0
        self._smooth_bass = 0.25
        self._smooth_vocals = 0.2
        self._smooth_other = 0.25
        self._vocal_ribbon = 0.0
        self.feedback = np.zeros((self.h, self.w, 3), dtype=np.float32)

    def _seed_chemicals(self, count: int = 16):
        margin = 10
        for _ in range(count):
            ry = int(self._rng.randint(margin, max(margin + 1, self.ny - margin)))
            rx = int(self._rng.randint(margin, max(margin + 1, self.nx - margin)))
            sz = int(self._rng.randint(5, 12))
            y0, y1 = max(0, ry - sz), min(self.ny, ry + sz)
            x0, x1 = max(0, rx - sz), min(self.nx, rx + sz)
            _yy, _xx = np.ogrid[y0 - ry:y1 - ry, x0 - rx:x1 - rx]
            _g = np.exp(-(_xx * _xx + _yy * _yy) / max(1.0, (sz * 0.55) ** 2)).astype(np.float32)
            _amp = float(self._rng.uniform(0.55, 0.90))
            self.V[y0:y1, x0:x1] = np.clip(np.maximum(self.V[y0:y1, x0:x1], _g * _amp), 0.0, 1.0)
            self.U[y0:y1, x0:x1] = np.clip(self.U[y0:y1, x0:x1] * (1.0 - _g * 0.78), 0.15, 1.0)

    def _inject_vortex_impulse(self, cx: int, cy: int, radius: int, strength: float, swirl_sign: float = 1.0, seed_gs: bool = False):
        y0, y1 = max(1, cy - radius), min(self.ny - 1, cy + radius + 1)
        x0, x1 = max(1, cx - radius), min(self.nx - 1, cx + radius + 1)
        if y1 <= y0 or x1 <= x0:
            return
        dy, dx = np.ogrid[y0 - cy:y1 - cy, x0 - cx:x1 - cx]
        r2 = (dx * dx + dy * dy).astype(np.float32)
        sig2 = max(2.0, (radius * 0.52) ** 2)
        g = np.exp(-r2 / sig2).astype(np.float32)
        r_safe = np.sqrt(r2 + 1.5).astype(np.float32)
        # Tangential vortex swirl + subtle radial shock ring
        tx = (-dy / r_safe) * swirl_sign + (dx / r_safe) * 0.35
        ty = (dx / r_safe) * swirl_sign + (dy / r_safe) * 0.35
        fx = tx * g * strength
        fy = ty * g * strength
        self.F[1, y0:y1, x0:x1] += fx
        self.F[3, y0:y1, x0:x1] -= fx
        self.F[2, y0:y1, x0:x1] += fy
        self.F[4, y0:y1, x0:x1] -= fy
        self.oil_dye[y0:y1, x0:x1] = np.clip(self.oil_dye[y0:y1, x0:x1] + g * min(0.45, strength * 2.2), 0.0, 1.0)
        if seed_gs:
            self.V[y0:y1, x0:x1] = np.clip(np.maximum(self.V[y0:y1, x0:x1], g * 0.72), 0.0, 1.0)
            self.U[y0:y1, x0:x1] = np.clip(self.U[y0:y1, x0:x1] * (1.0 - g * 0.42), 0.12, 1.0)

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

    def step_and_render(
        self,
        t: float,
        drums: float,
        bass: float,
        vocals: float,
        other: float,
        tension: float,
        obstacle_mask=None,
        skip_finish: bool = False,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        vocal_attack: float = 0.0,
        chord_change: float = 0.0,
        stems: dict = None,
        **extra,
    ) -> np.ndarray:
        feat = _extract_instrument_features(
            drums, bass, vocals, other, tension, drums_hit, bass_punch, vocal_attack, chord_change, stems, extra
        )
        dr = feat["drums"]
        ba = feat["bass"]
        vo = feat["vocals"]
        ot = feat["other"]
        te = feat["tension"]
        dh = feat["drums_hit"]
        bp = feat["bass_punch"]
        va = feat["vocal_attack"]
        cc = feat["chord_change"]
        gf = feat["guitar_flux"]

        # Smooth temporal envelopes for silky museum-grade continuity
        self._smooth_bass = self._smooth_bass * 0.72 + ba * 0.28
        self._smooth_vocals = self._smooth_vocals * 0.76 + vo * 0.24
        self._smooth_other = self._smooth_other * 0.75 + gf * 0.25
        self._vocal_ribbon = self._vocal_ribbon * 0.80 + (vo * 0.65 + va * 0.75) * 0.20
        self._chord_phase_vel = self._chord_phase_vel * 0.82 + cc * 26.0

        # 1. Continuous orbital fluid jets modulated by bass & other/guitar curl
        curl_twist = self._smooth_other * 1.35 + cc * 1.1
        for idx_j, (fx_r, fy_r, spd, sgn) in enumerate([(0.30, 0.26, 0.88, 1.0), (0.28, 0.24, 0.68, -1.0), (0.19, 0.29, 1.22, 1.0)]):
            cx = int(self.nx * (0.5 + fx_r * np.sin(t * spd + idx_j * 2.1 + curl_twist * 0.35)))
            cy = int(self.ny * (0.5 + fy_r * np.cos(t * spd * 0.85 + idx_j * 1.4 - curl_twist * 0.25)))
            r = 7
            y0, y1 = max(1, cy - r), min(self.ny - 1, cy + r)
            x0, x1 = max(1, cx - r), min(self.nx - 1, cx + r)
            _jy, _jx = np.ogrid[y0 - cy:y1 - cy, x0 - cx:x1 - cx]
            _jg = np.exp(-(_jx * _jx + _jy * _jy) / max(1.0, (r * 0.55) ** 2)).astype(np.float32)
            force = (0.018 + self._smooth_bass * 0.050 + dr * 0.048 + dh * 0.085) * sgn
            ang = t * 1.55 * sgn + idx_j * 1.2 + curl_twist * 0.8
            self.F[1, y0:y1, x0:x1] += force * np.cos(ang) * _jg
            self.F[3, y0:y1, x0:x1] -= force * np.cos(ang) * _jg
            self.F[2, y0:y1, x0:x1] += force * np.sin(ang) * _jg
            self.F[4, y0:y1, x0:x1] -= force * np.sin(ang) * _jg
            self.oil_dye[y0:y1, x0:x1] = np.clip(self.oil_dye[y0:y1, x0:x1] + (0.11 + dr * 0.14 + dh * 0.22) * _jg, 0.0, 1.0)

        # 2. DRUMS / DRUMS_HIT -> Localized counter-rotating vortex dipole + mitosis shock impulse
        if dh > 0.18 or dr > 0.62:
            self._hit_idx += 1
            golden_a = self._hit_idx * 2.399963 + t * 0.45
            rad_n = 0.24 + 0.16 * float(np.sin(self._hit_idx * 1.7))
            hx = int(np.clip(self.nx * (0.5 + rad_n * np.cos(golden_a)), 10, self.nx - 11))
            hy = int(np.clip(self.ny * (0.5 + rad_n * np.sin(golden_a)), 10, self.ny - 11))
            imp = float(np.clip(0.05 + dh * 0.14 + feat["snare_hit"] * 0.06, 0.04, 0.22))
            self._inject_vortex_impulse(hx, hy, radius=10, strength=imp, swirl_sign=1.0 if (self._hit_idx % 2 == 0) else -1.0, seed_gs=(dh > 0.35))
            # Counter-rotating dipole companion
            hx2 = int(np.clip(self.nx - hx, 10, self.nx - 11))
            hy2 = int(np.clip(self.ny - hy, 10, self.ny - 11))
            self._inject_vortex_impulse(hx2, hy2, radius=8, strength=imp * 0.72, swirl_sign=-1.0 if (self._hit_idx % 2 == 0) else 1.0, seed_gs=False)

        # 3. BASS -> Fluid viscosity (tau): heavy bass creates deep viscous shear curls
        tau = float(np.clip(0.94 - te * 0.18 - self._smooth_bass * 0.10 - bp * 0.06, 0.62, 0.98))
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

        if np.any(~np.isfinite(self.F)) or float(np.max(np.abs(self.F))) > 6.0:
            self.F[:] = 1.0
            for k in range(9):
                self.F[k] *= self.lbm_w[k]

        rho = np.sum(self.F, axis=0)
        ux = np.clip((self.F[1] - self.F[3] + self.F[5] - self.F[6] - self.F[7] + self.F[8]) / np.maximum(rho, 1e-4), -0.35, 0.35)
        uy = np.clip((self.F[2] - self.F[4] + self.F[5] + self.F[6] - self.F[7] - self.F[8]) / np.maximum(rho, 1e-4), -0.35, 0.35)

        # Advection depth driven by bass & drum transients + subtle guitar curl shear
        adv = 5.0 + self._smooth_bass * 10.5 + dr * 4.8 + dh * 8.5 + bp * 7.2
        curl_x = np.sin(self.ny_iso * 3.2 + t * 0.9) * self._smooth_other * 1.15
        curl_y = np.cos(self.nx_iso * 3.2 - t * 0.85) * self._smooth_other * 1.15
        mx = ((self.grid_x - ux * adv - curl_x) % self.nx).astype(np.float32)
        my = ((self.grid_y - uy * adv - curl_y) % self.ny).astype(np.float32)
        self.oil_dye = cv2.remap(self.oil_dye, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) * 0.988
        self.U = cv2.remap(self.U, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        self.V = cv2.remap(self.V, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

        # 4. VOCALS / VOCAL_ATTACK -> Luminous standing harmonic ribbons sculpted across the fluid
        ribbon_amp = float(np.clip(self._vocal_ribbon * 0.16 + va * 0.18 + feat["vocal_vibrato"] * 0.06, 0.0, 0.34))
        if ribbon_amp > 0.01:
            f0_freq = 2.6 + feat["vocal_f0"] * 1.8
            vib_mod = 1.0 + 0.18 * feat["vocal_vibrato"] * float(np.sin(t * 14.0))
            ribbon_wave = np.exp(-((np.sin(self.nx_iso * f0_freq * vib_mod + np.cos(self.ny_iso * 2.1 - t * 1.15) * 1.1 + t * 0.65)) / 0.24) ** 2)
            ribbon_env = np.exp(-self.rr_iso * self.rr_iso * 0.28).astype(np.float32)
            vocal_ribbon_field = (ribbon_wave * ribbon_env).astype(np.float32)
            self.oil_dye = np.clip(self.oil_dye + vocal_ribbon_field * ribbon_amp * 0.35, 0.0, 1.0)
        else:
            vocal_ribbon_field = None

        # 5. OTHER / TENSION / CHORD_CHANGE -> Gray-Scott coral bifurcation manifold (strictly bounded active zone)
        f_rate = float(np.clip(0.035 + te * 0.012 + self._smooth_other * 0.006 + vo * 0.004 + cc * 0.004, 0.031, 0.050))
        k_rate = float(np.clip(0.0635 - te * 0.0035 - dr * 0.0020 - bp * 0.0015, 0.0575, 0.0650))
        mean_v = float(np.mean(self.V))
        if mean_v < 0.035 or mean_v > 0.76:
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
        vort = np.clip(np.abs(dx_uy - dy_ux) * 11.5, 0.0, 1.0).astype(np.float32)
        v_norm = np.clip(self.V / (float(np.percentile(self.V, 98)) + 0.08), 0.0, 1.0)

        raw_thick = self.oil_dye * 0.52 + v_norm * 0.44 + vort * (0.32 + gf * 0.18)
        if vocal_ribbon_field is not None:
            raw_thick = raw_thick + vocal_ribbon_field * (0.28 * self._smooth_vocals + 0.35 * va)

        t_lo, t_hi = float(np.percentile(raw_thick, 5)), float(np.percentile(raw_thick, 98))
        thickness = cv2.GaussianBlur(np.clip((raw_thick - t_lo) / (t_hi - t_lo + 1e-4), 0.0, 1.0), (5, 5), 0)
        energy_mask = np.clip(np.power(thickness, 0.78) * 0.82 + vort * 0.42 + (vocal_ribbon_field * (0.35 * vo + 0.40 * va) if vocal_ribbon_field is not None else 0.0), 0.0, 1.0)

        # Smooth damped phase evolution (chord_change glides spectrum cleanly, bass shifts film thickness)
        self.phase_acc += 2.2 + self._smooth_other * 9.5 + dr * 9.0 + dh * 16.0 + self._chord_phase_vel
        bass_thickness_shift = (self._smooth_bass * 95.0 + bp * 135.0)
        pal = OPTICAL_PALETTES.get(self.palette, OPTICAL_PALETTES["chica_lunar_oil"])

        oil_bgr = self.optics.thin_film_interference(
            thickness,
            energy_mask=energy_mask,
            palette_key=self.palette,
            phase_shift_nm=self.phase_acc,
            light_angle=t * 0.46 + 0.6 + self._smooth_vocals * 0.35,
            spec_strength=0.82 + dr * 0.45 + dh * 0.45 + va * 0.35,
            thickness_bias_nm=bass_thickness_shift,
            iridescence_boost=1.04 + gf * 0.22 + feat["hihat"] * 0.14,
            rim_tint_bgr=pal["caustic_tint_bgr"] if vo > 0.45 else pal["accent_bgr"],
        )

        # Energy-preserving crisp temporal trail (eliminates muddy np.maximum washout!)
        M = cv2.getRotationMatrix2D(
            (self.w * 0.5, self.h * 0.5),
            float(np.sin(t * 0.38) * 0.35 + self._smooth_other * 0.22),
            1.003 + self._smooth_bass * 0.006 + bp * 0.005,
        )
        prev_z = cv2.warpAffine(self.feedback, M, (self.w, self.h), borderMode=cv2.BORDER_REFLECT_101)
        trail_w = float(np.clip(0.24 + self._smooth_vocals * 0.20 + va * 0.10 - dh * 0.08, 0.14, 0.46))
        oil_f = oil_bgr.astype(np.float32)
        blend = oil_f * (1.0 - trail_w * 0.35) + np.maximum(oil_f, prev_z) * (trail_w * 0.35) + prev_z * (trail_w * 0.28)
        blend = np.clip(blend / (1.0 + np.maximum(blend / 255.0 - 0.90, 0.0) * 0.45), 0.0, 255.0)
        self.feedback = blend

        raw_out = blend.astype(np.uint8)
        if skip_finish:
            return raw_out
        return self.optics.film_finish(
            raw_out,
            bloom=0.40 + dr * 0.28 + dh * 0.20,
            halation=0.30 + vo * 0.28 + va * 0.18,
            ca_strength=0.9 + dh * 2.6 + dr * 1.2,
            grain=0.035,
            contrast=1.16,
        )


class CausticsWaveCliffordWorld:
    # Curated museum-grade Clifford attractors (guaranteed lush silk folds, zero fixed-point collapse)
    _ATTRACTOR_PRESETS = (
        (-1.62, 1.72, 1.06, 0.74),
        (-1.42, 1.62, 1.02, 0.72),
        (-1.74, 1.80, -0.92, -0.78),
        (1.52, -1.78, 1.56, 0.72),
        (-1.82, -1.92, -0.52, -0.92),
    )

    def __init__(self, width: int, height: int, seed: int = 42, palette: str = "acid_liquid_60s"):
        self.w = int(width)
        self.h = int(height)
        self.palette = palette
        self.optics = OpticalRenderer(self.w, self.h)
        self._rng = np.random.RandomState(seed)

        # Aspect-preserving wave/Clifford simulation grid (zero portrait squash!)
        if self.h > self.w:
            self.sw = max(160, int(round(480 * (self.w / max(float(self.h), 1.0)))) & ~1)
            self.sh = 480
        else:
            self.sw = 480
            self.sh = max(160, int(round(480 * (self.h / max(float(self.w), 1.0)))) & ~1)

        self.wave_u = np.zeros((self.sh, self.sw), dtype=np.float32)
        self.wave_prev = np.zeros_like(self.wave_u)
        self.cliff_grid = np.zeros((self.sh, self.sw), dtype=np.float32)

        self.n_pts = 26000
        self.px = self._rng.uniform(-2.0, 2.0, self.n_pts).astype(np.float32)
        self.py = self._rng.uniform(-2.0, 2.0, self.n_pts).astype(np.float32)

        yy, xx = np.mgrid[0:self.sh, 0:self.sw].astype(np.float32)
        min_s = float(min(self.sw, self.sh)) * 0.5
        self.nx_iso = (xx - self.sw * 0.5) / min_s
        self.ny_iso = (yy - self.sh * 0.5) / min_s
        rr = np.sqrt(self.nx_iso * self.nx_iso + self.ny_iso * self.ny_iso) * 4.5
        self.wave_u = (np.cos(rr * 2.6) * np.exp(-rr * 0.30)).astype(np.float32)
        self.wave_prev = self.wave_u.copy()

        self._preset_idx = 0
        self._cur_params = np.array(self._ATTRACTOR_PRESETS[0], dtype=np.float32)
        self._hit_idx = 0
        self._smooth_bass = 0.25
        self._smooth_vocals = 0.2
        self._smooth_other = 0.25
        self._phase_acc = 0.0

    _WAVE_LAP_KERNEL = np.array([
        [0.0,  1.0, 0.0],
        [1.0, -4.0, 1.0],
        [0.0,  1.0, 0.0],
    ], dtype=np.float32)

    def _drop_wave_impulse(self, cx: int, cy: int, amp: float, radius: int = 34, angle: float = 0.0):
        y0, y1 = max(2, cy - radius), min(self.sh - 2, cy + radius + 1)
        x0, x1 = max(2, cx - radius), min(self.sw - 2, cx + radius + 1)
        if y1 <= y0 or x1 <= x0:
            return
        dy, dx = np.ogrid[y0 - cy:y1 - cy, x0 - cx:x1 - cx]
        # Broad smooth organic liquid swell (forges wide colliding ocean caustic webs, zero isolated target rings!)
        ca, sa = float(np.cos(angle)), float(np.sin(angle))
        u_rot = dx * ca + dy * sa
        v_rot = -dx * sa + dy * ca
        sig2 = max(36.0, (radius * 0.58) ** 2)
        env = np.exp(-(u_rot * u_rot * 0.55 + v_rot * v_rot * 1.15) / sig2)
        self.wave_u[y0:y1, x0:x1] += env.astype(np.float32) * float(amp * 0.34)

    def step_and_render(
        self,
        t: float,
        drums: float,
        bass: float,
        vocals: float,
        other: float,
        tension: float,
        obstacle_mask=None,
        skip_finish: bool = False,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        vocal_attack: float = 0.0,
        chord_change: float = 0.0,
        stems: dict = None,
        **extra,
    ) -> np.ndarray:
        feat = _extract_instrument_features(
            drums, bass, vocals, other, tension, drums_hit, bass_punch, vocal_attack, chord_change, stems, extra
        )
        dr = feat["drums"]
        ba = feat["bass"]
        vo = feat["vocals"]
        ot = feat["other"]
        te = feat["tension"]
        dh = feat["drums_hit"]
        bp = feat["bass_punch"]
        va = feat["vocal_attack"]
        cc = feat["chord_change"]
        gf = feat["guitar_flux"]

        self._smooth_bass = self._smooth_bass * 0.72 + ba * 0.28
        self._smooth_vocals = self._smooth_vocals * 0.76 + vo * 0.24
        self._smooth_other = self._smooth_other * 0.75 + gf * 0.25

        pal = OPTICAL_PALETTES.get(self.palette, OPTICAL_PALETTES["acid_liquid_60s"])

        # 1. DRUMS / DRUMS_HIT -> Organic flowing caustic wave packets across the full canvas (zero polka-dot rings!)
        min_dim_sim = float(min(self.sw, self.sh))
        max_dim_sim = float(max(self.sw, self.sh))
        if dh > 0.16 or dr > 0.28 or (int(t * 24) % 6 == 0):
            self._hit_idx += 1
            angle = t * 1.35 + self._hit_idx * 2.399963 * (1.0 if dh > 0.16 else 0.15)
            rad_x = self.sw * (0.18 + 0.20 * self._smooth_bass)
            rad_y = self.sh * (0.20 + 0.22 * self._smooth_bass)
            amp = 0.25 + dr * 0.45 + dh * 0.85 + feat["snare_hit"] * 0.35
            for sgn in (-1.0, 1.0):
                px = int(np.clip(self.sw * 0.5 + sgn * np.cos(angle) * rad_x, 16, self.sw - 17))
                py = int(np.clip(self.sh * 0.5 + sgn * np.sin(angle) * rad_y, 16, self.sh - 17))
                self._drop_wave_impulse(px, py, amp=amp * sgn, radius=32 + int(dh * 10.0), angle=angle + 0.7)
            # Also excite a global directional interference ripple wave on drum hits so entire caustic net shimmers
            if dh > 0.16:
                dir_w = np.sin((self.nx_iso * np.cos(angle) + self.ny_iso * np.sin(angle)) * 6.5 - t * 4.2)
                self.wave_u += (dir_w * (0.12 * dh + 0.06 * feat["snare_hit"])).astype(np.float32)

        # 2. BASS / BASS_PUNCH -> Continuous multi-angle ocean cross-swell filling entire 9:16 & 16:9 canvas
        swell_amp = 0.036 + 0.045 * self._smooth_bass + 0.060 * bp
        swell = (
            np.sin(self.nx_iso * 3.8 + self.ny_iso * 2.1 - t * 1.75) * 0.55
            + np.cos(self.nx_iso * 2.3 - self.ny_iso * 4.2 + t * 1.45) * 0.45
        )
        self.wave_u += (swell * swell_amp).astype(np.float32)

        if obstacle_mask is not None:
            om = cv2.resize(obstacle_mask, (self.sw, self.sh), interpolation=cv2.INTER_AREA)
            self.wave_u += om * np.sin(t * 9.0) * 0.45

        # Strictly CFL-stable wave equation with reflective Neumann borders (ZERO top/bottom wrap seam!)
        c2 = float(np.clip(0.21 + self._smooth_bass * 0.08 + bp * 0.05, 0.16, 0.38))
        damp = float(np.clip(0.985 + self._smooth_vocals * 0.005, 0.978, 0.993))
        for _ in range(3):
            lap = cv2.filter2D(self.wave_u, cv2.CV_32F, self._WAVE_LAP_KERNEL, borderType=cv2.BORDER_REFLECT_101)
            nxt = (2.0 * self.wave_u - self.wave_prev + c2 * lap) * damp
            self.wave_prev, self.wave_u = self.wave_u, nxt

        if np.any(~np.isfinite(self.wave_u)) or float(np.max(np.abs(self.wave_u))) > 16.0:
            self.wave_u = np.nan_to_num(self.wave_u, nan=0.0, posinf=0.0, neginf=0.0) * 0.35
            self.wave_prev = np.nan_to_num(self.wave_prev, nan=0.0, posinf=0.0, neginf=0.0) * 0.35

        # 3. CHORD_CHANGE -> Smooth attractor bifurcation across curated lush presets
        if cc > 0.35:
            self._preset_idx = (self._preset_idx + 1) % len(self._ATTRACTOR_PRESETS)
        target = np.array(self._ATTRACTOR_PRESETS[self._preset_idx], dtype=np.float32)
        lerp_rate = 0.08 + cc * 0.25
        self._cur_params = self._cur_params * (1.0 - lerp_rate) + target * lerp_rate

        a = float(self._cur_params[0]) + np.sin(t * 0.26) * 0.16 + te * 0.14
        b = float(self._cur_params[1]) + np.cos(t * 0.22) * 0.15 - self._smooth_other * 0.14
        c = float(self._cur_params[2]) + np.sin(t * 0.17) * 0.18 + va * 0.12
        d = float(self._cur_params[3]) + np.cos(t * 0.29) * 0.16 + self._smooth_vocals * 0.15

        # Fast vectorized Clifford density accumulation using np.bincount (isotropic scale filling full 9:16 & 16:9!)
        self.cliff_grid *= float(np.clip(0.68 + self._smooth_vocals * 0.12, 0.62, 0.84))
        s_iso = max_dim_sim * 0.235
        cx, cy = self.sw * 0.5, self.sh * 0.5
        n_cells = self.sh * self.sw
        rot_a = float(t * 0.08 + self._smooth_other * 0.25)
        ca_r, sa_r = float(np.cos(rot_a)), float(np.sin(rot_a))
        for step_k in range(5):
            nx = np.sin(a * self.py) + c * np.cos(a * self.px)
            ny = np.sin(b * self.px) + d * np.cos(b * self.py)
            self.px, self.py = nx, ny
            if step_k >= 1:
                rx = self.px * ca_r - self.py * sa_r
                ry = self.px * sa_r + self.py * ca_r
                ix = (rx * s_iso + cx).astype(np.int32)
                iy = (ry * s_iso + cy).astype(np.int32)
                m = (ix >= 0) & (ix < self.sw) & (iy >= 0) & (iy < self.sh)
                if np.any(m):
                    flat_idx = iy[m] * self.sw + ix[m]
                    counts = np.bincount(flat_idx, minlength=n_cells).astype(np.float32)
                    self.cliff_grid += counts.reshape(self.sh, self.sw)

        # Guard against rare degenerate collapse: re-scatter if active density drops too low
        cliff_log = np.log1p(self.cliff_grid)
        p995 = float(np.percentile(cliff_log, 99.5))
        if p995 < 1e-3:
            self.px = self._rng.uniform(-2.0, 2.0, self.n_pts).astype(np.float32)
            self.py = self._rng.uniform(-2.0, 2.0, self.n_pts).astype(np.float32)
        cliff_norm = np.clip(cliff_log / (p995 + 1e-6), 0.0, 1.0)

        # 4. VOCALS / VOCAL_ATTACK -> Luminous harmonic focal ribbons woven into background layer
        cliff_fine = cv2.GaussianBlur(cliff_norm, (3, 3), 0.85)
        cliff_halo = cv2.GaussianBlur(cliff_norm, (9, 9), 2.5)
        cliff_smooth = np.clip(cliff_fine * 0.78 + cliff_halo * 0.34, 0.0, 1.0)
        if self._smooth_vocals > 0.08 or va > 0.08:
            vox_curve = np.exp(-((self.ny_iso - 0.38 * np.sin(self.nx_iso * 2.4 + t * 1.1)) / (0.28 + 0.14 * self._smooth_vocals)) ** 2)
            vox_glow = (vox_curve * np.exp(-self.nx_iso * self.nx_iso * 0.22)).astype(np.float32)
            cliff_smooth = np.clip(cliff_smooth + vox_glow * (0.24 * self._smooth_vocals + 0.32 * va), 0.0, 1.0)

        self._phase_acc += 2.6 + self._smooth_other * 10.0 + cc * 32.0 + dh * 10.0
        cliff_bgr = self.optics.thin_film_interference(
            cliff_smooth,
            energy_mask=np.power(cliff_smooth, 0.58),
            palette_key=self.palette,
            phase_shift_nm=self._phase_acc,
            light_angle=t * 0.42 + 0.4,
            spec_strength=0.72 + va * 0.45 + feat["hihat"] * 0.35,
            thickness_bias_nm=self._smooth_bass * 70.0 + bp * 95.0,
            iridescence_boost=1.05 + gf * 0.25,
        )

        # 5. Snell refraction + prismatic spectral dispersion + caustic convergence
        wave_norm = np.tanh(self.wave_u * 0.58)
        refracted = self.optics.refract_and_caustics(
            wave_heightfield=wave_norm,
            bg_layer_bgr=cliff_bgr,
            refract_strength=16.0 + self._smooth_bass * 24.0 + dr * 11.0 + bp * 20.0 + dh * 10.0,
            dispersion=0.24 + self._smooth_other * 0.26 + vo * 0.14 + te * 0.12,
            caustic_intensity=0.52 + self._smooth_bass * 0.32 + dr * 0.28 + dh * 0.45 + va * 0.18,
            caustic_tint_bgr=pal["caustic_tint_bgr"],
            shimmer=feat["hihat"] * 0.65 + dh * 0.55,
        )

        if skip_finish:
            return refracted
        return self.optics.film_finish(
            refracted,
            bloom=0.42 + vo * 0.28 + va * 0.18,
            halation=0.30 + dr * 0.22 + dh * 0.16,
            ca_strength=0.9 + dh * 2.4 + dr * 1.1,
            grain=0.035,
            contrast=1.18,
        )


class QuantumKerrGPEWorld:
    def __init__(self, width: int, height: int, seed: int = 42, palette: str = "quantum_obsidian"):
        self.w = int(width)
        self.h = int(height)
        self.palette = palette
        self.optics = OpticalRenderer(self.w, self.h)
        self._rng = np.random.RandomState(seed)

        # Strictly isotropic GPE grid (dx == dy in both 16:9 and 9:16!)
        if self.h > self.w:
            self.sw = max(96, int(round(224 * (self.w / max(float(self.h), 1.0)))) & ~1)
            self.sh = 224
        else:
            self.sw = 224
            self.sh = max(96, int(round(224 * (self.h / max(float(self.w), 1.0)))) & ~1)

        max_s = float(max(self.sw, self.sh))
        x_span = 6.0 * (self.sw / max_s)
        y_span = 6.0 * (self.sh / max_s)
        x = np.linspace(-x_span, x_span, self.sw, dtype=np.float32)
        y = np.linspace(-y_span, y_span, self.sh, dtype=np.float32)
        self.X, self.Y = np.meshgrid(x, y)
        self.R2 = self.X * self.X + self.Y * self.Y
        self.R = np.sqrt(self.R2 + 1e-6)
        self.TH = np.arctan2(self.Y, self.X)

        dx = float(x[1] - x[0])
        dy = float(y[1] - y[0])
        kx = np.fft.fftfreq(self.sw, d=dx) * 2.0 * np.pi
        ky = np.fft.fftfreq(self.sh, d=dy) * 2.0 * np.pi
        KX, KY = np.meshgrid(kx, ky)
        self.K2 = (KX * KX + KY * KY).astype(np.float32)

        env = np.exp(-self.R2 * 0.052)
        vort_phase = np.zeros_like(self.X)
        # Aspect-aware vortex lattice so both portrait and landscape have rich dipole fields
        sx_v = x_span / 6.0
        sy_v = y_span / 6.0
        vort_centers = [
            (-2.6 * sx_v, -1.6 * sy_v, 1),
            (2.6 * sx_v, 1.6 * sy_v, -1),
            (-1.5 * sx_v, 2.2 * sy_v, -1),
            (1.5 * sx_v, -2.2 * sy_v, 1),
            (0.0, 0.0, 2),
            (3.4 * sx_v, -0.6 * sy_v, -1),
        ]
        for vx, vy, charge in vort_centers:
            vort_phase += charge * np.arctan2(self.Y - vy, self.X - vx)
        carrier = 0.72 * np.cos(self.X * 1.35) + 0.72 * np.sin(self.Y * 1.45)
        self.psi = (env * (0.65 + 0.35 * np.cos(self.X * 1.1 + self.Y * 1.25)) * np.exp(1j * (vort_phase + carrier))).astype(np.complex64)
        self.psi /= np.sqrt(np.mean(np.abs(self.psi) ** 2) + 1e-8)

        self._phase_acc = 0.0
        self._harmonic_m = 4.0
        self._target_m = 4.0
        self._smooth_bass = 0.25
        self._smooth_vocals = 0.2
        self._smooth_other = 0.25
        self._lensing_pulse = 0.0
        self._hit_idx = 0

    def step_and_render(
        self,
        t: float,
        drums: float,
        bass: float,
        vocals: float,
        other: float,
        tension: float,
        obstacle_mask=None,
        skip_finish: bool = False,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        vocal_attack: float = 0.0,
        chord_change: float = 0.0,
        stems: dict = None,
        **extra,
    ) -> np.ndarray:
        feat = _extract_instrument_features(
            drums, bass, vocals, other, tension, drums_hit, bass_punch, vocal_attack, chord_change, stems, extra
        )
        dr = feat["drums"]
        ba = feat["bass"]
        vo = feat["vocals"]
        ot = feat["other"]
        te = feat["tension"]
        dh = feat["drums_hit"]
        bp = feat["bass_punch"]
        va = feat["vocal_attack"]
        cc = feat["chord_change"]
        gf = feat["guitar_flux"]

        self._smooth_bass = self._smooth_bass * 0.72 + ba * 0.28
        self._smooth_vocals = self._smooth_vocals * 0.76 + vo * 0.24
        self._smooth_other = self._smooth_other * 0.75 + gf * 0.25
        self._lensing_pulse = max(self._lensing_pulse * 0.72, float(np.clip(dh * 0.95 + bp * 0.55 + feat["drop_impact"] * 0.85, 0.0, 1.3)))

        # CHORD_CHANGE -> Subtle azimuthal harmonic mode bifurcation (m in {3, 4, 5, 6})
        if cc > 0.35:
            modes = (3.0, 4.0, 5.0, 6.0)
            self._hit_idx += 1
            self._target_m = modes[self._hit_idx % len(modes)]
        self._harmonic_m = self._harmonic_m * 0.88 + self._target_m * 0.12

        pal = OPTICAL_PALETTES.get(self.palette, OPTICAL_PALETTES["quantum_obsidian"])

        # Rotating optical lattice driven by other/guitars + azimuthal vocal ribbons + drum shock rings
        omega_rot = t * (0.78 + self._smooth_other * 0.55)
        cos_w = float(np.cos(omega_rot))
        sin_w = float(np.sin(omega_rot))
        xr = self.X * cos_w - self.Y * sin_w
        yr = self.X * sin_w + self.Y * cos_w

        # DRUMS / DRUMS_HIT -> Expanding quantum shock ring potential
        shock_r = 1.2 + 2.4 * ((t * 1.35) % 1.0)
        shock_ring = (dh * 1.45 + dr * 0.45) * np.exp(-((self.R - shock_r) / 0.55) ** 2)

        # VOCALS / VOCAL_ATTACK -> Spiraling angular-momentum harmonic ribbon potential
        m_int = float(round(self._harmonic_m))
        vocal_spiral = (0.42 + self._smooth_vocals * 1.05 + va * 0.85) * np.sin(
            self.TH * m_int + self.R * 0.85 - t * 2.3
        ) * np.exp(-self.R2 * 0.045)

        V = (
            0.048 * self.R2
            + (0.36 + dr * 0.72 + self._smooth_other * 0.35) * np.cos(xr * 0.92) * np.cos(yr * 0.92)
            + vocal_spiral
            + shock_ring
        ).astype(np.float32)

        if obstacle_mask is not None:
            om = cv2.resize(obstacle_mask, (self.sw, self.sh), interpolation=cv2.INTER_AREA)
            V += om * 3.2

        # BASS -> Nonlinear Bogoliubov self-interaction strength g
        g = 1.05 + te * 1.65 + self._smooth_bass * 1.25 + bp * 0.95
        dt = 0.022
        prop_k = np.exp((-0.5j * dt - 0.016 * dt) * self.K2).astype(np.complex64)

        for _ in range(3):
            dens = self.psi.real * self.psi.real + self.psi.imag * self.psi.imag
            self.psi *= np.exp(-0.5j * (V + g * dens) * dt)
            self.psi = np.fft.ifft2(np.fft.fft2(self.psi) * prop_k).astype(np.complex64)
            dens2 = self.psi.real * self.psi.real + self.psi.imag * self.psi.imag
            self.psi *= np.exp(-0.5j * (V + g * dens2) * dt)

        # Gentle localized phase-imprint dipole on strong drum hits to keep vortex field vibrant
        if dh > 0.45:
            ang_d = t * 1.7 + self._hit_idx * 2.399963
            vx = float(np.cos(ang_d) * 1.6)
            vy = float(np.sin(ang_d) * 1.6)
            imprint = np.exp(-((self.X - vx) ** 2 + (self.Y - vy) ** 2) * 0.55) * (dh * 0.55)
            self.psi *= np.exp(1j * imprint).astype(np.complex64)

        norm = float(np.sqrt(np.mean(np.abs(self.psi) ** 2) + 1e-8))
        if not np.isfinite(norm) or norm < 1e-5:
            self.psi = (np.exp(-self.R2 * 0.055) * np.exp(1j * self.TH * 2.0)).astype(np.complex64)
        else:
            self.psi /= norm

        self._phase_acc += 0.012 + self._smooth_other * 0.032 + cc * 0.14
        quantum_bgr = self.optics.quantum_domain_coloring(
            self.psi,
            phase_offset=self._phase_acc,
            vortex_boost=1.05 + self._smooth_vocals * 0.85 + va * 0.65 + dr * 0.50 + dh * 0.55,
            ribbon_glow=self._smooth_vocals * 0.85 + va * 0.75,
            current_boost=0.40 + self._smooth_other * 0.45 + te * 0.25,
        )

        # BASS -> Gravitational curvature rs_norm; OTHER/TENSION -> Kerr frame-dragging spin; DRUMS -> lensing pulse
        rs_norm = float(np.clip(0.058 + self._smooth_bass * 0.052 + te * 0.025 + bp * 0.032, 0.045, 0.155))
        spin = float(np.clip(0.35 + self._smooth_other * 0.90 + te * 0.55 + feat["hihat"] * 0.25, 0.20, 2.10))
        off_x = float(np.sin(t * 0.42) * 0.12)
        off_y = float(np.cos(t * 0.34) * 0.09)

        lensed = self.optics.apply_relativistic_lensing(
            quantum_bgr,
            rs_norm=rs_norm,
            spin=spin,
            center_offset=(off_x, off_y),
            beaming_tint_bgr=pal["accent_bgr"],
            lensing_pulse=self._lensing_pulse,
            spin_phase=0.6 + t * 0.28 + self._smooth_other * 0.65,
        )

        if skip_finish:
            return lensed
        return self.optics.film_finish(
            lensed,
            bloom=0.44 + dr * 0.30 + dh * 0.22,
            halation=0.34 + vo * 0.26 + va * 0.18,
            ca_strength=1.1 + dh * 2.8 + dr * 1.4,
            grain=0.035,
            contrast=1.18,
        )


WORLDS_REGISTRY = {
    "oil_slick_lbm_gs": {
        "cls": OilSlickLBMGrayScottWorld,
        "title": "Proyeccion Liquida Iridiscente (LBM + Gray-Scott + Thin-Film)",
        "default_palette": "chica_lunar_oil",
    },
    "caustics_wave_clifford": {
        "cls": CausticsWaveCliffordWorld,
        "title": "Causticas Refractivas (Wave Snell + Clifford Flame)",
        "default_palette": "acid_liquid_60s",
    },
    "quantum_kerr_gpe": {
        "cls": QuantumKerrGPEWorld,
        "title": "Optica Cuantica + Relatividad (GPE SSFM + Vortices + Kerr)",
        "default_palette": "quantum_obsidian",
    },
}


def create_world(world_name: str, width: int, height: int, seed: int = 42, palette: str = None):
    info = WORLDS_REGISTRY.get(world_name, WORLDS_REGISTRY["oil_slick_lbm_gs"])
    pal = palette or info["default_palette"]
    return info["cls"](width, height, seed=seed, palette=pal)
