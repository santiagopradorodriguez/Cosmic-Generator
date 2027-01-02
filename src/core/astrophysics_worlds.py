# (C) Rebeldia Cosmica | Cosmic-Generator V4.1 Commercial (Backward Compatible with V10-V12.1)
# Four native-resolution (16:9 and 9:16) astrophysics worlds with locked-palette support & multi-stem separation:
#   1. SPACETIME_FABRIC  - Vectorized 3D curved spacetime lattice + orbiting gravity wells + kick ripples + vocal auroras
#   2. CHLADNI_CYMATICS  - 24,000 stardust grains on resonant nodal plates + kick shock rings + vocal rim harmonics
#   3. QUANTUM_ORBITALS  - Real 3D Spherical Harmonics Y_l^m(theta, phi) blown-glass Fresnel + orbital auroras
#   4. CURL_SPIRITS      - Volumetric translucent 3D curl-noise aurora silk veils dancing to vocals + kick spine sparks
#   5. ForegroundOcclusionLayer - Retained for backward compatibility

import math
import cv2
import numpy as np
from scipy import special


def _real_sph_harm(l: int, m: int, theta: np.ndarray, phi: np.ndarray) -> np.ndarray:
    m_abs = abs(int(m))
    if hasattr(special, "sph_harm_y"):
        y_lm = special.sph_harm_y(int(l), m_abs, theta, phi)
    else:
        y_lm = special.sph_harm(m_abs, int(l), phi, theta)
    if m > 0:
        return (math.sqrt(2.0) * np.real(y_lm)).astype(np.float32)
    elif m < 0:
        return (math.sqrt(2.0) * np.imag(y_lm)).astype(np.float32)
    return np.real(y_lm).astype(np.float32)


def _add_subtle_bloom(canvas_bgr: np.ndarray, threshold: float = 0.48, strength: float = 0.42) -> np.ndarray:
    if strength <= 0.01:
        return canvas_bgr
    h, w = canvas_bgr.shape[:2]
    f = canvas_bgr.astype(np.float32) / 255.0
    excess = np.maximum(f - threshold, 0.0)
    # Smooth soft-knee extraction (zero harsh threshold band)
    bright = (excess * excess) / (excess + 0.14)
    b1 = cv2.GaussianBlur(cv2.resize(bright, (max(2, w // 4), max(2, h // 4)), interpolation=cv2.INTER_AREA), (0, 0), 3.0)
    b2 = cv2.GaussianBlur(cv2.resize(b1, (max(2, w // 8), max(2, h // 8)), interpolation=cv2.INTER_AREA), (0, 0), 6.5)
    glow = cv2.resize(b1, (w, h), interpolation=cv2.INTER_LINEAR) * 0.55 + cv2.resize(b2, (w, h), interpolation=cv2.INTER_LINEAR) * 0.65
    out = f + glow * float(strength)
    out = out / (1.0 + np.maximum(out - 0.86, 0.0) * 0.52)
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


def _draw_bg_stars(canvas: np.ndarray, stars_xyb: np.ndarray, tint_bgr: tuple = None):
    h, w = canvas.shape[:2]
    xs = stars_xyb[:, 0].astype(np.int32)
    ys = stars_xyb[:, 1].astype(np.int32)
    bs = stars_xyb[:, 2]
    m = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    xs, ys, bs = xs[m], ys[m], bs[m]
    if tint_bgr is not None:
        tb = np.array(tint_bgr, dtype=np.float32) / 255.0
        mix = 0.72 + 0.28 * tb
        for ch in range(3):
            canvas[ys, xs, ch] = np.clip(canvas[ys, xs, ch].astype(np.float32) + bs * mix[ch], 0, 255).astype(np.uint8)
    else:
        canvas[ys, xs, 0] = np.clip(canvas[ys, xs, 0].astype(np.float32) + bs * 1.05, 0, 255).astype(np.uint8)
        canvas[ys, xs, 1] = np.clip(canvas[ys, xs, 1].astype(np.float32) + bs, 0, 255).astype(np.uint8)
        canvas[ys, xs, 2] = np.clip(canvas[ys, xs, 2].astype(np.float32) + bs * 0.96, 0, 255).astype(np.uint8)


def _chaikin_smooth_2d(pts: np.ndarray, passes: int = 2) -> np.ndarray:
    p = pts.astype(np.float32)
    for _ in range(passes):
        if len(p) < 3:
            break
        q = 0.75 * p[:-1] + 0.25 * p[1:]
        r = 0.25 * p[:-1] + 0.75 * p[1:]
        out = np.empty((len(q) * 2 + 2, 2), dtype=np.float32)
        out[0] = p[0]
        out[1:-1:2] = q
        out[2:-1:2] = r
        out[-1] = p[-1]
        p = out
    return p


def _resolve_pal(palette_bgr: dict, accent_bgr: tuple):
    if isinstance(palette_bgr, dict):
        bg = palette_bgr.get("base_bg", (20, 6, 8))
        pri = palette_bgr.get("primary", (191, 153, 106))
        sec = palette_bgr.get("secondary", (121, 59, 83))
        acc = palette_bgr.get("accent", accent_bgr)
        return bg, pri, sec, acc
    return (0, 0, 0), accent_bgr, (140, 65, 110), (235, 95, 245)


# ==============================================================================
# 1. SPACETIME FABRIC V4.1 -- OPEN COSMIC HORIZON + SHADED WELL + KICK WAVES + VOCAL AURORA
# ==============================================================================
class SpacetimeFabricWorld:
    def __init__(self, width: int, height: int, seed: int = 42, grid_n: int = 46):
        self.w = int(width)
        self.h = int(height)
        self.n = int(grid_n)
        self.is_portrait = self.h > self.w
        self.rng = np.random.RandomState(seed)

        coords = np.linspace(-4.2, 4.2, self.n, dtype=np.float32)
        self.gx, self.gy = np.meshgrid(coords, coords)
        self.gr = np.sqrt(self.gx * self.gx + self.gy * self.gy)
        self.gth = np.arctan2(self.gy, self.gx)

        ns = 380
        self.bg_stars = np.column_stack([
            self.rng.uniform(0, self.w, ns),
            self.rng.uniform(0, self.h * 0.72, ns),
            self.rng.uniform(42, 210, ns),
        ]).astype(np.float32)

        self.wave_phase = 0.0
        self.orbit_ang = 0.0
        self.harm_precess = 0.0
        self.smooth_mass = 1.0
        self.ripples = []
        self.last_ripple_t = -10.0

    def _project(self, x: np.ndarray, y: np.ndarray, z: np.ndarray, yaw: float, pitch: float, zoom_mul: float = 1.0):
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        xr = x * cy - y * sy
        yr = x * sy + y * cy
        zr = z
        yc = yr * cp - zr * sp
        zc = yr * sp + zr * cp
        depth = yc + (7.8 if self.is_portrait else 7.5)
        valid = depth > 0.9
        inv_d = 1.0 / np.maximum(depth, 0.9)
        focal = (self.w * 1.24 if self.is_portrait else min(self.w, self.h) * 1.06) * zoom_mul
        sx = self.w * 0.5 + xr * inv_d * focal
        sy_p = self.h * (0.52 if self.is_portrait else 0.51) - (zc - 0.08) * inv_d * focal
        return sx, sy_p, depth, valid

    def step_and_render(
        self,
        t: float,
        drums: float = 0.4,
        bass: float = 0.5,
        vocals: float = 0.3,
        other: float = 0.4,
        tension: float = 0.5,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        chord_change: float = 0.0,
        kick_hit: float = None,
        snare_hit: float = 0.0,
        hihat_shimmer: float = 0.3,
        vocal_f0: float = 0.5,
        latent_z: tuple = (0.0, 0.0, 0.0),
        accent_bgr: tuple = (255, 195, 55),
        palette_bgr: dict = None,
        skip_finish: bool = False,
        vocal_attack: float = 0.0,
        **kwargs,
    ) -> np.ndarray:
        bg_c, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        k_hit = float(drums_hit if kick_hit is None else kick_hit)
        sn_hit = float(snare_hit)
        bp = float(bass_punch)
        va = float(vocal_attack)
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        c_flat = np.array(sec_c, dtype=np.float32) * 0.36
        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([250.0, 248.0, 255.0], dtype=np.float32)

        # 0. Crisp multi-strand luminous vocal aurora filaments sweeping across the starry horizon
        v_drive = float(np.clip(vocals * 0.85 + va * 0.65, 0.0, 1.25))
        if v_drive > 0.10:
            aur_sharp = np.zeros((self.h, self.w, 3), dtype=np.uint8)
            aur_veil = np.zeros((self.h, self.w, 3), dtype=np.uint8)
            u_a = np.linspace(0.0, 1.0, 72, dtype=np.float32)
            env_a = np.maximum(np.sin(u_a * math.pi), 0.0) ** 1.25
            pitch_shift = (0.5 - float(np.clip(vocal_f0, 0.0, 1.0))) * (self.h * 0.10)
            min_s = float(min(self.w, self.h))
            for ai in range(3):
                ph_a = t * (0.58 + 0.14 * ai) + ai * 1.55
                x_a = self.w * (0.02 + 0.96 * u_a)
                arch = -np.sin(u_a * math.pi) * (self.h * 0.075)
                y_a = (
                    self.h * (0.25 + 0.042 * ai) + arch + pitch_shift
                    + np.sin(u_a * math.tau * 1.30 + ph_a) * (self.h * (0.032 + 0.012 * vocals))
                    + np.cos(u_a * math.tau * 2.3 - ph_a * 0.7) * (self.h * 0.012)
                )
                hw_a = env_a * (min_s * (0.013 + 0.010 * v_drive))
                poly_a = np.vstack([
                    np.column_stack([x_a, y_a - hw_a]),
                    np.column_stack([x_a, y_a + hw_a])[::-1],
                ]).astype(np.int32)
                base_col = c_acc if (ai % 2 == 0) else c_pri
                c_v = (c_sec * 0.35 + base_col * 0.65) * (0.26 + 0.26 * v_drive)
                cv2.fillPoly(aur_veil, [poly_a], (int(min(255, c_v[0])), int(min(255, c_v[1])), int(min(255, c_v[2]))), cv2.LINE_AA)

                pts_mid = np.column_stack([x_a, y_a]).astype(np.int32).reshape((-1, 1, 2))
                pts_top = np.column_stack([x_a, y_a - hw_a * 0.55]).astype(np.int32).reshape((-1, 1, 2))
                c_f1 = (base_col * 0.62 + c_hot * 0.42) * (0.42 + 0.46 * v_drive)
                c_f2 = (base_col * 0.85 + c_hot * 0.18) * (0.34 + 0.36 * v_drive)
                cv2.polylines(aur_sharp, [pts_mid], False, (int(min(255, c_f1[0])), int(min(255, c_f1[1])), int(min(255, c_f1[2]))), 1, cv2.LINE_AA)
                cv2.polylines(aur_sharp, [pts_top], False, (int(min(255, c_f2[0])), int(min(255, c_f2[1])), int(min(255, c_f2[2]))), 1, cv2.LINE_AA)

            veil_soft = cv2.GaussianBlur(aur_veil.astype(np.float32), (0, 0), sigmaX=3.0, sigmaY=2.0) * 0.52
            filament_glow = cv2.GaussianBlur(aur_sharp.astype(np.float32), (0, 0), sigmaX=2.0, sigmaY=1.4) * 0.50
            canvas = np.clip(canvas.astype(np.float32) + veil_soft + aur_sharp.astype(np.float32) * 0.88 + filament_glow, 0, 255).astype(np.uint8)

        # BASS governs primary gravity well mass & volumetric warp depth
        target_mass = 0.95 + bass * 1.25 + tension * 0.48 + bp * 0.85
        self.smooth_mass += (target_mass - self.smooth_mass) * 0.24
        m1 = self.smooth_mass
        m2 = 0.42 + other * 0.56 + vocals * 0.24

        self.harm_precess += float(chord_change) * 0.35 + float(other) * 0.015
        self.orbit_ang += 0.024 + other * 0.032 + chord_change * 0.08
        w1x = math.cos(self.orbit_ang * 0.70 + z1 * 0.7) * 0.45
        w1y = math.sin(self.orbit_ang * 0.70 + z1 * 0.7) * 0.35
        w2x = math.cos(self.orbit_ang * 1.30 + 2.4 + z2 * 0.9 + self.harm_precess) * 1.75
        w2y = math.sin(self.orbit_ang * 1.30 + 2.4 + z2 * 0.9 + self.harm_precess) * 1.40

        # Smooth rounded traveling gravitational shockwaves launched on KICK HIT
        if k_hit > 0.36 and (t - self.last_ripple_t) >= 0.20:
            self.ripples.append([0.0, 0.24 + k_hit * 0.38, w1x, w1y])
            self.last_ripple_t = t
            if len(self.ripples) > 5:
                self.ripples.pop(0)
        elif not self.ripples and drums > 0.20:
            self.ripples.append([0.18, 0.24 + drums * 0.24, w1x, w1y])
            self.last_ripple_t = t

        r1 = np.sqrt((self.gx - w1x) ** 2 + (self.gy - w1y) ** 2)
        r2 = np.sqrt((self.gx - w2x) ** 2 + (self.gy - w2y) ** 2)
        r0 = 0.60
        z_well1 = -m1 / np.sqrt(r1 * r1 + r0 * r0)
        z_well2 = -m2 / np.sqrt(r2 * r2 + 0.76 * 0.76)

        z_ripples = np.zeros_like(self.gr)
        ripple_glow = np.zeros_like(self.gr)
        alive = []
        wave_speed = 2.55 + bass * 0.55
        for rp in self.ripples:
            age, amp, rcx, rcy = rp[0] + 1.0 / 24.0, rp[1], rp[2], rp[3]
            if age < 2.2:
                alive.append([age, amp, rcx, rcy])
                dist_r = np.sqrt((self.gx - rcx) ** 2 + (self.gy - rcy) ** 2)
                front_r = age * wave_speed
                env = np.exp(-(((dist_r - front_r) / 0.78) ** 2)) * np.exp(-age * 0.78)
                z_ripples += amp * env * np.cos((dist_r - front_r) * 2.7)
                ripple_glow = np.maximum(ripple_glow, env * amp * 1.55)
        self.ripples = alive

        self.wave_phase += 0.18 + bass * 0.18 + k_hit * 0.18
        f0_freq = 1.05 + float(vocal_f0) * 0.90
        z_amb = (
            (0.11 + drums * 0.18) * np.cos(2.0 * self.gth - t * 1.1) * np.sin(self.gr * 2.4 - self.wave_phase) * np.exp(-self.gr * 0.34)
            + (0.08 + vocals * 0.16) * np.sin(self.gx * f0_freq + t * 1.4) * np.cos(self.gy * f0_freq - t * 1.1) * np.exp(-self.gr * 0.28)
            + (0.06 + other * 0.12) * np.sin((self.gx - self.gy) * 1.6 + self.harm_precess) * np.exp(-self.gr * 0.32)
        )
        z = z_well1 + z_well2 + z_ripples + z_amb

        dz_dy, dz_dx = np.gradient(z)
        stretch = np.sqrt(dz_dx * dz_dx + dz_dy * dz_dy)
        curv = np.clip(stretch * 3.4 + np.clip(-(z_well1 + z_well2) - 0.34, 0.0, 3.0) * 0.44 + ripple_glow * 1.0, 0.0, 1.42)
        horizon = np.clip(1.0 - np.power(self.gr / 4.25, 2.3), 0.0, 1.0)

        yaw = math.sin(t * 0.22 + z1 * 0.5) * 0.44 + t * 0.06
        pitch = math.radians(24.5 + math.sin(t * 0.26 + z2 * 0.4) * 5.2 + k_hit * 2.8)
        zoom_mul = 1.0 + bass * 0.055 + bp * 0.035 + k_hit * 0.04
        sx, sy, depth, valid = self._project(self.gx, self.gy, z, yaw, pitch, zoom_mul=zoom_mul)
        depth_fog = np.clip(1.42 - (depth - 4.4) / 6.5, 0.10, 1.0)

        # 1. ORGANIC TRANSLUCENT GLASS SURFACE SHADING ON THE CURVED FACES
        sxi = sx.astype(np.int32)
        syi = sy.astype(np.int32)
        q_curv = 0.25 * (curv[:-1, :-1] + curv[:-1, 1:] + curv[1:, :-1] + curv[1:, 1:])
        q_hor = 0.25 * (horizon[:-1, :-1] + horizon[:-1, 1:] + horizon[1:, :-1] + horizon[1:, 1:])
        q_fog = 0.25 * (depth_fog[:-1, :-1] + depth_fog[:-1, 1:] + depth_fog[1:, :-1] + depth_fog[1:, 1:])
        q_rg = 0.25 * (ripple_glow[:-1, :-1] + ripple_glow[:-1, 1:] + ripple_glow[1:, :-1] + ripple_glow[1:, 1:])
        q_val = valid[:-1, :-1] & valid[:-1, 1:] & valid[1:, :-1] & valid[1:, 1:]

        p00 = np.stack([sxi[:-1, :-1], syi[:-1, :-1]], axis=-1)
        p01 = np.stack([sxi[:-1, 1:], syi[:-1, 1:]], axis=-1)
        p11 = np.stack([sxi[1:, 1:], syi[1:, 1:]], axis=-1)
        p10 = np.stack([sxi[1:, :-1], syi[1:, :-1]], axis=-1)
        quads = np.stack([p00, p01, p11, p10], axis=2)[q_val]
        qu = np.clip((q_curv[q_val] * 0.78) * q_hor[q_val] * q_fog[q_val], 0.0, 1.0)
        qrg = q_rg[q_val]

        veil = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        bass_lift = 1.0 + bass * 0.26 + bp * 0.22
        for ti, (lo_q, hi_q) in enumerate([(0.26, 0.48), (0.48, 0.72), (0.72, 1.01)]):
            mq = (qu >= lo_q) & (qu < hi_q)
            if not np.any(mq):
                continue
            wb = min(0.75, float(np.mean(qrg[mq])))
            fc = (c_sec * (0.45 - 0.20 * ti) + c_pri * (0.28 * (1.0 - wb)) + c_acc * (0.42 + 0.35 * wb)) * (0.18 + 0.16 * ti) * bass_lift
            cv2.fillPoly(veil, list(quads[mq]), (int(min(255, fc[0])), int(min(255, fc[1])), int(min(255, fc[2]))), cv2.LINE_AA)
        veil_soft = cv2.GaussianBlur(veil, (0, 0), 7.5)
        canvas = cv2.add(canvas, veil_soft)

        # 2. Silky 20-tier vectorized curvature + traveling-wave + depth-fog lattice
        n = self.n
        for i in range(n):
            dist_c = abs(i - n * 0.5) / (n * 0.5)
            h_line = max(0.0, 1.0 - dist_c ** 2.1)
            if h_line > 0.03:
                base_col = tuple(int(c * h_line) for c in c_flat)
                row_pts = np.stack([sxi[i], syi[i]], axis=-1).reshape((-1, 1, 2))
                col_pts = np.stack([sxi[:, i], syi[:, i]], axis=-1).reshape((-1, 1, 2))
                cv2.polylines(canvas, [row_pts], False, base_col, 1, cv2.LINE_AA)
                cv2.polylines(canvas, [col_pts], False, base_col, 1, cv2.LINE_AA)

        hor_h = 0.5 * (horizon[:, :-1] + horizon[:, 1:]) * 0.5 * (depth_fog[:, :-1] + depth_fog[:, 1:])
        hor_v = 0.5 * (horizon[:-1, :] + horizon[1:, :]) * 0.5 * (depth_fog[:-1, :] + depth_fog[1:, :])
        cv_h = 0.5 * (curv[:, :-1] + curv[:, 1:])
        cv_v = 0.5 * (curv[:-1, :] + curv[1:, :])
        rg_h = 0.5 * (ripple_glow[:, :-1] + ripple_glow[:, 1:])
        rg_v = 0.5 * (ripple_glow[:-1, :] + ripple_glow[1:, :])
        val_h = valid[:, :-1] & valid[:, 1:]
        val_v = valid[:-1, :] & valid[1:, :]

        h_segs = np.stack([np.stack([sxi[:, :-1], syi[:, :-1]], axis=-1), np.stack([sxi[:, 1:], syi[:, 1:]], axis=-1)], axis=2)
        v_segs = np.stack([np.stack([sxi[:-1, :], syi[:-1, :]], axis=-1), np.stack([sxi[1:, :], syi[1:, :]], axis=-1)], axis=2)

        all_segs = np.concatenate([h_segs[val_h], v_segs[val_v]], axis=0)
        all_hor = np.concatenate([hor_h[val_h], hor_v[val_v]], axis=0)
        all_curv = np.concatenate([cv_h[val_h], cv_v[val_v]], axis=0)
        all_rg = np.concatenate([rg_h[val_h], rg_v[val_v]], axis=0)
        all_u = np.clip((all_curv * 0.84) * np.power(all_hor, 1.08), 0.0, 1.0)

        n_tiers = 20
        edges = np.linspace(0.04, 1.001, n_tiers + 1)
        snare_boost = 1.0 + sn_hit * 0.34 + other * 0.14
        c_mid = c_pri * 0.70 + c_acc * 0.30
        for ti in range(n_tiers):
            lo_e, hi_e = edges[ti], edges[ti + 1]
            m = (all_u >= lo_e) & (all_u < hi_e)
            if not np.any(m):
                continue
            u = 0.5 * (lo_e + hi_e)
            wave_bias = min(0.72, float(np.mean(all_rg[m])))
            c_tier_mid = c_mid * (1.0 - wave_bias) + c_acc * wave_bias
            if u < 0.45:
                f = u / 0.45
                col_f = (c_flat * (1.0 - f) + c_tier_mid * f) * (0.36 + 0.64 * f) * snare_boost
            else:
                f = (u - 0.45) / 0.55
                col_f = (c_tier_mid * (1.0 - f * 0.65) + c_hot * (f * 0.65)) * (0.95 + 0.22 * f) * snare_boost
            col_t = (int(min(255, col_f[0])), int(min(255, col_f[1])), int(min(255, col_f[2])))
            cv2.polylines(canvas, list(all_segs[m]), False, col_t, 1, cv2.LINE_AA)

        # Subtle luminous star-nodes on wave crests sparkling to HI-HATS & SNARE
        node_mask = valid & (ripple_glow > 0.22) & (horizon > 0.22)
        if np.any(node_mask):
            nx_n = sxi[node_mask][::2]
            ny_n = syi[node_mask][::2]
            in_b = (nx_n >= 2) & (nx_n < self.w - 2) & (ny_n >= 2) & (ny_n < self.h - 2)
            nx_n, ny_n = nx_n[in_b], ny_n[in_b]
            sp_gain = 0.55 + hihat_shimmer * 0.45 + sn_hit * 0.35
            n_col = tuple(int(min(255, v * sp_gain)) for v in (c_pri * 0.40 + c_hot * 0.60))
            for px_i, py_i in zip(nx_n[:140], ny_n[:140]):
                cv2.circle(canvas, (int(px_i), int(py_i)), 2, n_col, -1, cv2.LINE_AA)

        if skip_finish:
            return canvas
        return _add_subtle_bloom(canvas, threshold=0.40, strength=0.46 + k_hit * 0.18 + sn_hit * 0.14)


# ==============================================================================
# 2. CHLADNI CYMATICS V4.1 (24,000 STARDUST GRAINS + KICK RINGS + VOCAL HARMONIC ARCS)
# ==============================================================================
class ChladniCymaticsWorld:
    MODES = [(2, 3), (3, 4), (2, 5), (3, 5), (4, 5), (3, 7), (4, 7), (5, 7), (3, 8), (5, 8), (4, 9), (6, 7)]

    def __init__(self, width: int, height: int, seed: int = 42, num_particles: int = 24000):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)
        self.n_p = int(num_particles)

        ang = self.rng.uniform(0.0, math.tau, self.n_p).astype(np.float32)
        rad = np.sqrt(self.rng.uniform(0.0, 1.0, self.n_p)).astype(np.float32)
        self.px = (rad * np.cos(ang)).astype(np.float32)
        self.py = (rad * np.sin(ang)).astype(np.float32)

        self.mode_idx = 1
        self.n_cur, self.m_cur = 3.0, 5.0
        self.n_tgt, self.m_tgt = 3.0, 5.0
        self.cooldown = 0.0
        self.trail_calm = np.zeros((self.h, self.w), dtype=np.float32)
        self.trail_hot = np.zeros((self.h, self.w), dtype=np.float32)
        self.shock_rings = []
        self.last_shock_t = -10.0

        ns = 260
        self.bg_stars = np.column_stack([
            self.rng.uniform(0, self.w, ns),
            self.rng.uniform(0, self.h, ns),
            self.rng.uniform(35, 175, ns),
        ]).astype(np.float32)

        for _ in range(26):
            f, gx, gy = self._eval_chladni_and_grad(self.px, self.py, self.n_cur, self.m_cur)
            gnorm = np.sqrt(gx * gx + gy * gy) + 1e-3
            self.px += -(f * gx / gnorm) * 0.011 + self.rng.normal(0.0, 0.004, self.n_p).astype(np.float32) * np.abs(f)
            self.py += -(f * gy / gnorm) * 0.011 + self.rng.normal(0.0, 0.004, self.n_p).astype(np.float32) * np.abs(f)

    @staticmethod
    def _eval_chladni_and_grad(x: np.ndarray, y: np.ndarray, n: float, m: float):
        pn, pm = math.pi * n, math.pi * m
        cnx, snx = np.cos(pn * x), np.sin(pn * x)
        cmy, smy = np.cos(pm * y), np.sin(pm * y)
        cmx, smx = np.cos(pm * x), np.sin(pm * x)
        cny, sny = np.cos(pn * y), np.sin(pn * y)
        f = cnx * cmy - cmx * cny
        df_dx = -pn * snx * cmy + pm * smx * cny
        df_dy = -pm * cnx * smy + pn * cmx * sny
        return f, df_dx, df_dy

    def step_and_render(
        self,
        t: float,
        drums: float = 0.4,
        bass: float = 0.5,
        vocals: float = 0.3,
        other: float = 0.4,
        tension: float = 0.5,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        chord_change: float = 0.0,
        dom_note: int = 0,
        accent_bgr: tuple = (255, 200, 75),
        palette_bgr: dict = None,
        skip_finish: bool = False,
        kick_hit: float = None,
        snare_hit: float = 0.0,
        hihat_shimmer: float = 0.3,
        vocal_attack: float = 0.0,
        vocal_f0: float = 0.5,
        latent_z: tuple = (0.0, 0.0, 0.0),
        **kwargs,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        k_hit = float(drums_hit if kick_hit is None else kick_hit)
        sn_hit = float(snare_hit)
        bp = float(bass_punch)
        va = float(vocal_attack)

        self.cooldown = max(0.0, self.cooldown - 1.0 / 24.0)
        if (chord_change > 0.40 and self.cooldown <= 0.0) or (k_hit > 0.68 and self.cooldown <= 0.0):
            self.mode_idx = (self.mode_idx + 1 + int(dom_note % 3)) % len(self.MODES)
            self.n_tgt, self.m_tgt = map(float, self.MODES[self.mode_idx])
            self.cooldown = 1.4
            jitter = 0.085 + k_hit * 0.14
            self.px += self.rng.normal(0.0, jitter, self.n_p).astype(np.float32)
            self.py += self.rng.normal(0.0, jitter, self.n_p).astype(np.float32)

        if k_hit > 0.38 and (t - self.last_shock_t) >= 0.22:
            self.shock_rings.append([0.0, 0.35 + k_hit * 0.65])
            self.last_shock_t = t
            if len(self.shock_rings) > 3:
                self.shock_rings.pop(0)

        self.n_cur += (self.n_tgt - self.n_cur) * 0.18
        self.m_cur += (self.m_tgt - self.m_cur) * 0.18

        step_lr = 0.010 + bass * 0.006 + bp * 0.004
        last_abs_f = None
        for _ in range(3):
            f, gx, gy = self._eval_chladni_and_grad(self.px, self.py, self.n_cur, self.m_cur)
            last_abs_f = np.abs(f)
            gnorm = np.sqrt(gx * gx + gy * gy) + 1e-3
            vib = last_abs_f * (0.012 + drums * 0.022 + k_hit * 0.038 + sn_hit * 0.018) + 0.0010
            self.px += -(f * gx / gnorm) * step_lr + self.rng.normal(0.0, 1.0, self.n_p).astype(np.float32) * vib
            self.py += -(f * gy / gnorm) * step_lr + self.rng.normal(0.0, 1.0, self.n_p).astype(np.float32) * vib

            rr = np.sqrt(self.px * self.px + self.py * self.py)
            out_m = rr > 0.99
            if np.any(out_m):
                cnt = int(np.sum(out_m))
                ang_o = self.rng.uniform(0.0, math.tau, cnt).astype(np.float32)
                rad_o = np.sqrt(self.rng.uniform(0.05, 0.94, cnt)).astype(np.float32)
                self.px[out_m] = rad_o * np.cos(ang_o)
                self.py[out_m] = rad_o * np.sin(ang_o)

        rot = t * (0.10 + other * 0.09) + math.sin(t * 0.32 + float(latent_z[0])) * 0.14
        cr, sr = math.cos(rot), math.sin(rot)
        rx = self.px * cr - self.py * sr
        ry = self.px * sr + self.py * cr

        plate_r = min(self.w, self.h) * (0.43 + bass * 0.044 + bp * 0.028 + k_hit * 0.022)
        ix = (self.w * 0.5 + rx * plate_r).astype(np.int32)
        iy = (self.h * 0.5 + ry * plate_r).astype(np.int32)
        valid = (ix >= 0) & (ix < self.w) & (iy >= 0) & (iy < self.h)

        self.trail_calm *= 0.62
        self.trail_hot *= 0.55
        calm_m = valid & (last_abs_f < 0.28)
        hot_m = valid & (last_abs_f >= 0.28)
        np.add.at(self.trail_calm, (iy[calm_m], ix[calm_m]), 1.0)
        np.add.at(self.trail_hot, (iy[hot_m], ix[hot_m]), 1.2)

        d_calm = np.log1p(self.trail_calm * 1.5)
        d_calm = np.clip(d_calm / (float(np.percentile(d_calm, 99.6)) + 1e-5), 0.0, 1.0)
        d_hot = np.log1p(self.trail_hot * 1.6)
        d_hot = np.clip(d_hot / (float(np.percentile(d_hot, 99.5)) + 1e-5), 0.0, 1.0)

        soft_c = cv2.GaussianBlur(d_calm, (0, 0), 3.2)
        pri = np.array(pri_c, dtype=np.float32).reshape(1, 1, 3) / 255.0
        sec = np.array(sec_c, dtype=np.float32).reshape(1, 1, 3) / 255.0
        hot_col = np.array(acc_c, dtype=np.float32).reshape(1, 1, 3) / 255.0
        white = np.array([0.96, 0.94, 0.98], dtype=np.float32).reshape(1, 1, 3)

        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        # Bass-driven deep central plate harmonic glow
        w4, h4 = max(16, self.w // 4), max(16, self.h // 4)
        glow_bed = np.zeros((h4, w4, 3), dtype=np.float32)
        cv2.circle(
            glow_bed, (w4 // 2, h4 // 2), max(6, int(plate_r * 0.22)),
            tuple(float(v) * (0.20 + bass * 0.24 + bp * 0.18) for v in (sec[0, 0] * 255.0)),
            -1, cv2.LINE_AA,
        )
        glow_bed = cv2.GaussianBlur(glow_bed, (0, 0), max(5.0, plate_r * 0.08))

        dust_rgb = (
            soft_c[..., None] * pri * (0.78 + other * 0.16)
            + np.power(d_calm, 0.85)[..., None] * (pri * 0.48 + white * (0.62 + hihat_shimmer * 0.20))
            + np.power(d_hot, 0.92)[..., None] * hot_col * (0.68 + k_hit * 0.52 + sn_hit * 0.30)
            + np.power(d_calm, 2.2)[..., None] * white * (0.58 + sn_hit * 0.28)
        )
        out_f = canvas.astype(np.float32) + cv2.resize(glow_bed, (self.w, self.h), interpolation=cv2.INTER_LINEAR) + dust_rgb * 255.0
        out = np.clip(out_f, 0, 255).astype(np.uint8)

        cx_i, cy_i = self.w // 2, self.h // 2
        rim_col = tuple(int(min(255, c * (0.45 + sn_hit * 0.40))) for c in pri_c)
        cv2.circle(out, (cx_i, cy_i), int(plate_r) + 6, rim_col, 2 if sn_hit > 0.45 else 1, cv2.LINE_AA)

        # Expanding kick acoustic shock-rings
        alive_sr = []
        for sr_item in self.shock_rings:
            age, amp = sr_item[0] + 1.0 / 24.0, sr_item[1]
            if age < 0.85:
                alive_sr.append([age, amp])
                rad_sr = int(plate_r * (0.18 + age * 1.08))
                fade_sr = math.exp(-age * 2.4) * amp
                scol = tuple(int(min(255, v * fade_sr)) for v in (np.array(acc_c) * 0.6 + 100.0))
                cv2.circle(out, (cx_i, cy_i), max(4, rad_sr), scol, 2 if age < 0.28 else 1, cv2.LINE_AA)
        self.shock_rings = alive_sr

        # Luminous vocal standing-wave harmonic arcs around the plate perimeter
        v_drive = float(np.clip(vocals * 0.85 + va * 0.65, 0.0, 1.3))
        if v_drive > 0.12:
            arc_r = int(plate_r * (1.03 + 0.04 * (float(vocal_f0) - 0.5)))
            a0 = (t * 36.0 + float(vocal_f0) * 120.0) % 360.0
            span = 45.0 + v_drive * 55.0
            a_col = tuple(int(min(255, v * (0.48 + 0.48 * v_drive))) for v in (np.array(acc_c) * 0.65 + np.array(pri_c) * 0.35))
            cv2.ellipse(out, (cx_i, cy_i), (arc_r, arc_r), 0, a0, a0 + span, a_col, 2, cv2.LINE_AA)
            cv2.ellipse(out, (cx_i, cy_i), (arc_r, arc_r), 0, a0 + 180.0, a0 + 180.0 + span, a_col, 2, cv2.LINE_AA)

        if skip_finish:
            return out
        return _add_subtle_bloom(out, threshold=0.46, strength=0.40 + k_hit * 0.20 + sn_hit * 0.14)


# ==============================================================================
# 3. QUANTUM ORBITALS V4.1 -- VOLUMETRIC FRESNEL GLASS / PLASMA SPHERICAL HARMONICS
# ==============================================================================
class QuantumOrbitalWorld:
    STATES = [(2, 1), (3, 2), (3, 0), (4, 2), (4, 3), (5, 3), (4, 1), (5, 2)]

    def __init__(self, width: int, height: int, seed: int = 42, n_dust: int = 24000):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)

        self.n_th = 58
        self.n_ph = 104
        th = np.linspace(0.06, math.pi - 0.06, self.n_th, dtype=np.float32)
        ph = np.linspace(0.0, math.tau, self.n_ph, dtype=np.float32)
        self.TH, self.PH = np.meshgrid(th, ph, indexing="ij")
        self.sin_th = np.sin(self.TH)
        self.cos_th = np.cos(self.TH)
        self.sin_ph = np.sin(self.PH)
        self.cos_ph = np.cos(self.PH)
        self.ux = self.sin_th * self.cos_ph
        self.uy = self.sin_th * self.sin_ph
        self.uz = self.cos_th

        self.d_th = np.arccos(self.rng.uniform(-0.995, 0.995, n_dust)).astype(np.float32)
        self.d_ph = self.rng.uniform(0.0, math.tau, n_dust).astype(np.float32)
        self.d_shell = np.power(self.rng.uniform(0.55, 1.18, n_dust), 0.65).astype(np.float32)
        self.sin_dt = np.sin(self.d_th)
        self.cos_dt = np.cos(self.d_th)

        self._mesh_y = []
        self._dust_y = []
        for l_q, m_q in self.STATES:
            ym = _real_sph_harm(l_q, m_q, self.TH, self.PH)
            ym /= (float(np.max(np.abs(ym))) + 1e-6)
            self._mesh_y.append(ym)
            yd = _real_sph_harm(l_q, m_q, self.d_th, self.d_ph)
            yd /= (float(np.max(np.abs(yd))) + 1e-6)
            self._dust_y.append(yd)

        self.state_pos = 1.15
        self.shock_shells = []
        self.last_shock_t = -10.0

        ns = 260
        self.bg_stars = np.column_stack([
            self.rng.uniform(0, self.w, ns),
            self.rng.uniform(0, self.h, ns),
            self.rng.uniform(35, 185, ns),
        ]).astype(np.float32)

    @staticmethod
    def _rot_3d(x, y, z, ax, ay, az):
        cx, sx = math.cos(ax), math.sin(ax)
        cy, sy = math.cos(ay), math.sin(ay)
        cz, sz = math.cos(az), math.sin(az)
        x1 = x * cy + z * sy
        z1 = -x * sy + z * cy
        y2 = y * cx - z1 * sx
        z2 = y * sx + z1 * cx
        x3 = x1 * cz - y2 * sz
        y3 = x1 * sz + y2 * cz
        return x3, y3, z2

    def _project_pts(self, x3, y3, z2, w_t, h_t):
        depth = z2 + 3.25
        inv_d = 1.0 / np.maximum(depth, 0.55)
        scale = min(w_t, h_t) * (1.28 if h_t > w_t else 1.24)
        px = w_t * 0.5 + x3 * inv_d * scale
        py = h_t * 0.5 - y3 * inv_d * scale
        return px, py, depth

    def step_and_render(
        self,
        t: float,
        drums: float = 0.4,
        bass: float = 0.5,
        vocals: float = 0.3,
        other: float = 0.4,
        tension: float = 0.5,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        chord_change: float = 0.0,
        kick_hit: float = None,
        snare_hit: float = 0.0,
        hihat_shimmer: float = 0.3,
        vocal_f0: float = 0.5,
        latent_z: tuple = (0.0, 0.0, 0.0),
        accent_bgr: tuple = (255, 205, 65),
        palette_bgr: dict = None,
        skip_finish: bool = False,
        vocal_attack: float = 0.0,
        **kwargs,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        k_hit = float(drums_hit if kick_hit is None else kick_hit)
        sn_hit = float(snare_hit)
        bp = float(bass_punch)
        va = float(vocal_attack)
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        self.state_pos += 0.012 + other * 0.028 + chord_change * 0.32 + sn_hit * 0.06
        n_st = len(self.STATES)
        eff_pos = self.state_pos + z1 * 0.45
        idx0 = int(math.floor(eff_pos)) % n_st
        idx1 = (idx0 + 1) % n_st
        frac = eff_pos - math.floor(eff_pos)
        s = frac * frac * (3.0 - 2.0 * frac)

        y_mesh = self._mesh_y[idx0] * (1.0 - s) + self._mesh_y[idx1] * s
        y_dust = self._dust_y[idx0] * (1.0 - s) + self._dust_y[idx1] * s

        if k_hit > 0.36 and (t - self.last_shock_t) >= 0.22:
            self.shock_shells.append([0.0, 0.35 + k_hit * 0.65])
            self.last_shock_t = t
            if len(self.shock_shells) > 3:
                self.shock_shells.pop(0)

        base_scale = 1.18 + bass * 0.34 + bp * 0.24 + k_hit * 0.14
        ax = 0.45 + math.sin(t * 0.34 + z2 * 0.7) * 0.45 + (float(vocal_f0) - 0.5) * 0.30
        ay = t * (0.34 + other * 0.28) + z1 * 0.8
        az = math.cos(t * 0.24 + z3 * 0.6) * 0.30

        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([252.0, 250.0, 255.0], dtype=np.float32)

        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        w4, h4 = max(16, self.w // 4), max(16, self.h // 4)
        nuc = np.zeros((h4, w4, 3), dtype=np.float32)
        nr = int(min(w4, h4) * (0.14 + bass * 0.06 + bp * 0.04 + vocals * 0.04 + k_hit * 0.04))
        cv2.circle(nuc, (w4 // 2, h4 // 2), max(4, int(nr * 1.55)), tuple(float(v) * (0.32 + bass * 0.18) for v in (c_sec * 0.6 + c_acc * 0.4)), -1, cv2.LINE_AA)
        cv2.circle(nuc, (w4 // 2, h4 // 2), max(3, int(nr * 0.78)), tuple(float(v) * (0.48 + bp * 0.25) for v in (c_pri * 0.7 + c_hot * 0.3)), -1, cv2.LINE_AA)
        nuc = cv2.GaussianBlur(nuc, (0, 0), max(4.0, nr * 0.85))
        hdr = canvas.astype(np.float32) + cv2.resize(nuc, (self.w, self.h), interpolation=cv2.INTER_LINEAR) * (0.52 + vocals * 0.22)

        sw, sh = max(320, int(self.w * 0.75) & ~1), max(320, int(self.h * 0.75) & ~1)
        r_m = 0.09 + np.power(np.abs(y_mesh), 0.88) * base_scale
        if sn_hit > 0.22 or other > 0.50:
            r_m = r_m * (1.0 + (0.03 + sn_hit * 0.065 + other * 0.025) * np.sin(self.TH * 8.0 + self.PH * 6.0 - t * 6.0))

        mx, my, mz = self._rot_3d(r_m * self.ux, r_m * self.uy, r_m * self.uz, ax, ay, az)
        px_m, py_m, depth_m = self._project_pts(mx, my, mz, sw, sh)

        dtx, dty, dtz = np.gradient(mx, axis=0), np.gradient(my, axis=0), np.gradient(mz, axis=0)
        dpx, dpy, dpz = np.gradient(mx, axis=1), np.gradient(my, axis=1), np.gradient(mz, axis=1)
        nx_v = dty * dpz - dtz * dpy
        ny_v = dtz * dpx - dtx * dpz
        nz_v = dtx * dpy - dty * dpx
        n_len = np.sqrt(nx_v * nx_v + ny_v * ny_v + nz_v * nz_v) + 1e-6
        nx_v /= n_len
        ny_v /= n_len
        nz_v /= n_len

        q_nz = np.abs(0.25 * (nz_v[:-1, :-1] + nz_v[:-1, 1:] + nz_v[1:, :-1] + nz_v[1:, 1:]))
        q_nx = 0.25 * (nx_v[:-1, :-1] + nx_v[:-1, 1:] + nx_v[1:, :-1] + nx_v[1:, 1:])
        q_ny = 0.25 * (ny_v[:-1, :-1] + ny_v[:-1, 1:] + ny_v[1:, :-1] + ny_v[1:, 1:])
        q_y = 0.25 * (y_mesh[:-1, :-1] + y_mesh[:-1, 1:] + y_mesh[1:, :-1] + y_mesh[1:, 1:])
        q_d = 0.25 * (depth_m[:-1, :-1] + depth_m[:-1, 1:] + depth_m[1:, :-1] + depth_m[1:, 1:])

        fresnel = np.power(np.clip(1.0 - q_nz, 0.0, 1.0), 2.55)
        ndotl = np.clip(np.abs(q_nx * (-0.45) + q_ny * 0.58 + q_nz * 0.68), 0.0, 1.0)
        spec = np.power(ndotl, 14.0)
        irid = 0.5 + 0.5 * np.sin(fresnel * 5.2 + q_y * 4.5 + t * 1.4 + z2 * 2.2 + chord_change * 1.8)

        p00 = np.stack([px_m[:-1, :-1], py_m[:-1, :-1]], axis=-1)
        p01 = np.stack([px_m[:-1, 1:], py_m[:-1, 1:]], axis=-1)
        p11 = np.stack([px_m[1:, 1:], py_m[1:, 1:]], axis=-1)
        p10 = np.stack([px_m[1:, :-1], py_m[1:, :-1]], axis=-1)
        quads = np.stack([p00, p01, p11, p10], axis=2).reshape(-1, 4, 2).astype(np.int32)

        f_flat = fresnel.ravel()
        s_flat = spec.ravel()
        y_flat = q_y.ravel()
        ir_flat = irid.ravel()
        d_flat = q_d.ravel()

        keep = (np.abs(y_flat) > 0.06) & (d_flat > 0.8)
        quads = quads[keep]
        f_flat, s_flat, y_flat, ir_flat, d_flat = f_flat[keep], s_flat[keep], y_flat[keep], ir_flat[keep], d_flat[keep]

        surf_body = np.zeros((sh, sw, 3), dtype=np.float32)
        surf_rim = np.zeros((sh, sw, 3), dtype=np.float32)

        order = np.argsort(-d_flat)
        quads_o = quads[order]
        f_o, s_o, y_o, ir_o = f_flat[order], s_flat[order], y_flat[order], ir_flat[order]

        for sign_pos in (True, False):
            ms = (y_o >= 0.0) if sign_pos else (y_o < 0.0)
            if not np.any(ms):
                continue
            q_s, f_s, sp_s, ir_s = quads_o[ms], f_o[ms], s_o[ms], ir_o[ms]
            base_lobe = c_pri if sign_pos else c_acc
            alt_lobe = c_acc if sign_pos else c_pri

            tiers = np.linspace(0.0, 1.001, 11)
            for ti in range(10):
                mt = (f_s >= tiers[ti]) & (f_s < tiers[ti + 1])
                if not np.any(mt):
                    continue
                fv = 0.5 * (tiers[ti] + tiers[ti + 1])
                ir_m = float(np.mean(ir_s[mt]))
                sp_m = float(np.mean(sp_s[mt]))
                c_face = (
                    c_sec * (0.22 * (1.0 - fv))
                    + base_lobe * (0.14 + 0.78 * fv) * (0.76 + 0.24 * ir_m)
                    + alt_lobe * (0.28 * fv * ir_m)
                    + c_hot * (sp_m * (0.45 + other * 0.22) + (fv ** 2.6) * 0.36)
                ) * (0.72 + vocals * 0.20 + sn_hit * 0.24)
                layer_t = np.zeros((sh, sw, 3), dtype=np.uint8)
                col_t = (int(min(255, c_face[0])), int(min(255, c_face[1])), int(min(255, c_face[2])))
                cv2.fillPoly(layer_t, list(q_s[mt]), col_t, cv2.LINE_AA)
                surf_body += layer_t.astype(np.float32) * (0.14 + 0.32 * fv)

            m_sp = sp_s > 0.38
            if np.any(m_sp):
                layer_sp = np.zeros((sh, sw, 3), dtype=np.uint8)
                col_sp = tuple(int(min(255, v * 0.45 + 150)) for v in base_lobe)
                cv2.fillPoly(layer_sp, list(q_s[m_sp]), col_sp, cv2.LINE_AA)
                surf_rim += layer_sp.astype(np.float32) * (0.42 + sn_hit * 0.32)

        # Flowing 3D orbital vocal aurora stream arcs around the quantum wave-function
        v_drive = float(np.clip(vocals * 0.85 + va * 0.65, 0.0, 1.3))
        if v_drive > 0.12:
            phi_a = np.linspace(0.0, math.tau * 0.75, 42, dtype=np.float32) + t * 0.9
            for oi in range(2):
                r_orb = base_scale * (1.06 + 0.14 * oi)
                tilt_v = 0.55 * (float(vocal_f0) - 0.5) + (0.65 if oi == 0 else -0.65)
                ox3 = r_orb * np.cos(phi_a)
                oy3 = r_orb * np.sin(phi_a) * math.cos(tilt_v) + 0.14 * np.sin(phi_a * 3.0 - t * 2.0)
                oz3 = r_orb * np.sin(phi_a) * math.sin(tilt_v)
                oxr, oyr, ozr = self._rot_3d(ox3, oy3, oz3, ax * 0.7, ay * 0.8 + oi * 1.4, az)
                opx, opy, _ = self._project_pts(oxr, oyr, ozr, sw, sh)
                opts = np.column_stack([opx, opy]).astype(np.int32).reshape((-1, 1, 2))
                oc = (c_acc if oi == 0 else c_pri) * (0.55 + 0.45 * v_drive) + c_hot * (0.35 * v_drive)
                cv2.polylines(surf_rim, [opts], False, (int(min(255, oc[0])), int(min(255, oc[1])), int(min(255, oc[2]))), 2, cv2.LINE_AA)

        # Expanding spherical quantum probability shock-shells on kick hits
        alive_sh = []
        for sh_item in self.shock_shells:
            age, amp = sh_item[0] + 1.0 / 24.0, sh_item[1]
            if age < 0.85:
                alive_sh.append([age, amp])
                rad_s = int(min(sw, sh) * (0.14 + age * 0.52))
                fade_s = math.exp(-age * 2.5) * amp
                scol = tuple(int(min(255, v * fade_s)) for v in (c_pri * 0.55 + c_hot * 0.45))
                cv2.circle(surf_rim, (sw // 2, sh // 2), max(4, rad_s), scol, 2 if age < 0.25 else 1, cv2.LINE_AA)
        self.shock_shells = alive_sh

        surf_glass = cv2.GaussianBlur(surf_body, (5, 5), 1.35) + cv2.GaussianBlur(surf_rim, (0, 0), 2.6)
        surf_halo = cv2.GaussianBlur(surf_body, (0, 0), 9.0) * 0.42
        surf_full = cv2.resize(surf_glass + surf_halo, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        hdr += surf_full

        # 3. Delicate orbital stardust aura around the glass shell
        r_d = (0.14 + np.power(np.abs(y_dust), 0.90) * base_scale) * self.d_shell
        dx3, dy3, dz2 = self._rot_3d(r_d * self.sin_dt * np.cos(self.d_ph), r_d * self.sin_dt * np.sin(self.d_ph), r_d * self.cos_dt, ax, ay, az)
        px_d, py_d, _ = self._project_pts(dx3, dy3, dz2, self.w, self.h)
        ix_d, iy_d = px_d.astype(np.int32), py_d.astype(np.int32)
        m_d = (ix_d >= 0) & (ix_d < self.w) & (iy_d >= 0) & (iy_d < self.h) & (np.abs(y_dust) > 0.14)

        pos_map = np.zeros((self.h, self.w), dtype=np.float32)
        neg_map = np.zeros((self.h, self.w), dtype=np.float32)
        pm = m_d & (y_dust >= 0.0)
        nm = m_d & (y_dust < 0.0)
        np.add.at(pos_map, (iy_d[pm], ix_d[pm]), np.abs(y_dust[pm]) * 1.4)
        np.add.at(neg_map, (iy_d[nm], ix_d[nm]), np.abs(y_dust[nm]) * 1.4)

        p_c = np.clip(np.log1p(cv2.GaussianBlur(pos_map, (3, 3), 0) * 2.6) / 2.2, 0.0, 1.0)
        n_c = np.clip(np.log1p(cv2.GaussianBlur(neg_map, (3, 3), 0) * 2.6) / 2.2, 0.0, 1.0)
        spark_g = 0.52 + hihat_shimmer * 0.48 + vocals * 0.24
        hdr += (
            p_c[..., None] * (c_pri * 0.65 + c_hot * 0.40).reshape(1, 1, 3)
            + n_c[..., None] * (c_acc * 0.65 + c_hot * 0.40).reshape(1, 1, 3)
        ) * spark_g

        hdr_n = hdr / 255.0
        hdr_n = hdr_n / (1.0 + np.maximum(hdr_n - 0.62, 0.0) * 1.15)
        out = np.clip(hdr_n * 255.0, 0, 255).astype(np.uint8)
        if skip_finish:
            return out
        return _add_subtle_bloom(out, threshold=0.44, strength=0.42 + k_hit * 0.18 + sn_hit * 0.15)


# ==============================================================================
# 4. CURL-NOISE AURORA SILK VEILS V4.1 -- VOLUMETRIC TRANSLUCENT RIBBONS
# ==============================================================================
class CurlSpiritsWorld:
    def __init__(self, width: int, height: int, seed: int = 42, n_ribbons: int = 12, ribbon_len: int = 64):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)
        self.n_r = int(n_ribbons)
        self.r_len = int(ribbon_len)

        self.spirit_id = np.array([0 if i < self.n_r // 2 else 1 for i in range(self.n_r)], dtype=np.int32)
        ang_off = np.linspace(0.0, math.tau, self.n_r, endpoint=False).astype(np.float32)
        rad_off = self.rng.uniform(0.55, 1.38, self.n_r).astype(np.float32)
        self.ribbon_offset = np.stack([
            rad_off * np.cos(ang_off),
            self.rng.uniform(-0.68, 0.68, self.n_r).astype(np.float32),
            rad_off * np.sin(ang_off),
        ], axis=-1)
        self.ribbon_width_mul = self.rng.uniform(0.85, 1.45, self.n_r).astype(np.float32)

        self.head_pos = self.ribbon_offset.copy()
        self.head_vel = np.zeros_like(self.head_pos)
        self.trails = np.repeat(self.head_pos[:, None, :], self.r_len, axis=1)
        self.swirl_sign = 1.0
        self.spark_phase = 0.0

        ns = 260
        self.bg_stars = np.column_stack([
            self.rng.uniform(0, self.w, ns),
            self.rng.uniform(0, self.h, ns),
            self.rng.uniform(35, 185, ns),
        ]).astype(np.float32)

        for wi in range(64):
            self._step_physics(t=-2.56 + wi * 0.04, drums=0.40, bass=0.48, vocals=0.68, other=0.58, drums_hit=0.0)

    @staticmethod
    def _curl_field(pos: np.ndarray, t: float) -> np.ndarray:
        x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
        vx = (
            -0.88 * np.sin(0.82 * x - t * 0.42) * np.sin(0.76 * y + t * 0.46)
            - 0.96 * np.cos(0.80 * z + t * 0.44) * np.cos(0.76 * x + t * 0.32)
        )
        vy = (
            -0.88 * np.sin(0.82 * y + t * 0.48) * np.sin(0.76 * z - t * 0.36)
            - 0.96 * np.cos(0.80 * x - t * 0.42) * np.cos(0.76 * y + t * 0.46)
        )
        vz = (
            -0.88 * np.sin(0.82 * z + t * 0.44) * np.sin(0.76 * x + t * 0.32)
            - 0.96 * np.cos(0.80 * y + t * 0.48) * np.cos(0.76 * z - t * 0.36)
        )
        return np.stack([vx, vy, vz], axis=-1).astype(np.float32)

    def _step_physics(
        self, t: float, drums: float, bass: float, vocals: float, other: float,
        drums_hit: float, vocal_f0: float = 0.5, chord_change: float = 0.0,
    ):
        if chord_change > 0.42:
            self.swirl_sign = -self.swirl_sign
        orbit_r = 1.24 - min(0.32, vocals * 0.18) + bass * 0.10
        ang = t * (0.38 + other * 0.18) * self.swirl_sign
        pitch_lift = (float(vocal_f0) - 0.5) * 0.42
        if self.h > self.w:
            c0 = np.array([math.sin(ang * 1.2) * 0.55, math.cos(ang) * orbit_r * 0.92 + pitch_lift, math.sin(ang) * 0.62], dtype=np.float32)
        else:
            c0 = np.array([math.cos(ang) * orbit_r, math.sin(ang * 1.2) * 0.42 + pitch_lift, math.sin(ang) * 0.70], dtype=np.float32)
        c1 = -c0
        base_centers = np.where((self.spirit_id == 0)[:, None], c0[None, :], c1[None, :])

        ca, sa = math.cos(t * 0.44), math.sin(t * 0.44)
        ox = self.ribbon_offset[:, 0] * ca - self.ribbon_offset[:, 2] * sa
        oz = self.ribbon_offset[:, 0] * sa + self.ribbon_offset[:, 2] * ca
        oy = self.ribbon_offset[:, 1] * (0.88 + 0.24 * math.sin(t * 0.70))
        anchors = base_centers + np.stack([ox, oy, oz], axis=-1) * (0.82 + vocals * 0.36)

        curl_v = self._curl_field(self.head_pos * 1.0, t)
        to_anchor = anchors - self.head_pos
        swirl = np.stack([-to_anchor[:, 2], np.sin(t * 0.75 + self.head_pos[:, 0]) * 0.35, to_anchor[:, 0]], axis=-1) * self.swirl_sign

        target_vel = curl_v * (0.90 + other * 0.52) + to_anchor * 1.05 + swirl * 0.80
        self.head_vel = self.head_vel * 0.82 + target_vel * 0.18

        dt = 0.044 + drums * 0.018 + drums_hit * 0.032
        self.head_pos += self.head_vel * dt

        self.trails[:, 1:, :] = self.trails[:, :-1, :]
        self.trails[:, 0, :] = self.head_pos

    def step_and_render(
        self,
        t: float,
        drums: float = 0.4,
        bass: float = 0.5,
        vocals: float = 0.6,
        other: float = 0.4,
        tension: float = 0.5,
        drums_hit: float = 0.0,
        vocal_attack: float = 0.0,
        accent_bgr: tuple = (255, 210, 75),
        palette_bgr: dict = None,
        skip_finish: bool = False,
        bass_punch: float = 0.0,
        chord_change: float = 0.0,
        kick_hit: float = None,
        snare_hit: float = 0.0,
        hihat_shimmer: float = 0.3,
        vocal_f0: float = 0.5,
        latent_z: tuple = (0.0, 0.0, 0.0),
        **kwargs,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        k_hit = float(drums_hit if kick_hit is None else kick_hit)
        sn_hit = float(snare_hit)
        bp = float(bass_punch)
        self.spark_phase += 0.08 + k_hit * 0.28 + drums * 0.06
        self._step_physics(t, drums, bass, vocals, other, k_hit, vocal_f0=vocal_f0, chord_change=chord_change)

        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        col_a = np.array(pri_c, dtype=np.float32)
        col_b = np.array(acc_c, dtype=np.float32)
        col_sec = np.array(sec_c, dtype=np.float32)
        white = np.array([252.0, 248.0, 255.0], dtype=np.float32)

        focal = min(self.w, self.h) * (0.96 if self.h > self.w else 0.86)
        vocal_glow = 0.68 + vocals * 0.46 + vocal_attack * 0.32 + k_hit * 0.16

        depth = self.trails[:, :, 2] + 3.95
        inv_d = 1.0 / np.maximum(depth, 0.7)
        sx = self.w * 0.5 + self.trails[:, :, 0] * inv_d * focal
        sy = self.h * 0.5 - self.trails[:, :, 1] * inv_d * focal

        sw, sh = max(320, int(self.w * 0.75) & ~1), max(320, int(self.h * 0.75) & ~1)
        scale_xy = float(sw) / float(self.w)
        veil_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        edge_hdr = np.zeros((sh, sw, 3), dtype=np.float32)

        # Bass-driven deep volumetric core aurora glow behind the silk veils
        w4, h4 = max(16, sw // 4), max(16, sh // 4)
        b_core = np.zeros((h4, w4, 3), dtype=np.float32)
        cv2.circle(
            b_core, (w4 // 2, h4 // 2), max(5, int(min(w4, h4) * (0.24 + bass * 0.10 + bp * 0.08))),
            tuple(float(v) * (0.24 + bass * 0.22 + bp * 0.16) for v in col_sec), -1, cv2.LINE_AA,
        )
        veil_hdr += cv2.resize(cv2.GaussianBlur(b_core, (0, 0), 7.5), (sw, sh), interpolation=cv2.INTER_LINEAR)

        order = np.argsort(-np.mean(depth, axis=1))
        base_half_w = min(sw, sh) * (0.042 + bass * 0.018 + bp * 0.010 + vocals * 0.015 + vocal_attack * 0.010)

        # Reuse scratch uint8 buffers across all ribbons (~3x faster than reallocating 60 times!)
        lay_scratch = np.zeros((sh, sw, 3), dtype=np.uint8)
        lay_e_scratch = np.zeros((sh, sw, 3), dtype=np.uint8)

        for r_i in order:
            base_c = col_a if self.spirit_id[r_i] == 0 else col_b
            alt_c = col_b if self.spirit_id[r_i] == 0 else col_a
            raw_pts = np.column_stack([sx[r_i] * scale_xy, sy[r_i] * scale_xy])
            sm_pts = _chaikin_smooth_2d(raw_pts, passes=1)
            n_sm = len(sm_pts)
            if n_sm < 6:
                continue

            tang = np.gradient(sm_pts, axis=0)
            t_len = np.sqrt(tang[:, 0] ** 2 + tang[:, 1] ** 2) + 1e-4
            nx = -tang[:, 1] / t_len
            ny = tang[:, 0] / t_len

            u = np.linspace(0.0, 1.0, n_sm, dtype=np.float32)
            taper_w = np.maximum(np.sin(np.power(u, 0.72) * math.pi), 0.0) * (0.72 + 0.28 * np.sin(u * 9.0 - t * 2.4 + r_i))
            half_w = taper_w * base_half_w * float(self.ribbon_width_mul[r_i])

            left_edge = np.column_stack([sm_pts[:, 0] + nx * half_w, sm_pts[:, 1] + ny * half_w])
            right_edge = np.column_stack([sm_pts[:, 0] - nx * half_w, sm_pts[:, 1] - ny * half_w])

            cuts = [0, int(n_sm * 0.28), int(n_sm * 0.56), int(n_sm * 0.80), n_sm]
            alphas = [0.24, 0.20, 0.14, 0.08]
            for bi in range(4):
                i0 = max(0, cuts[bi] - (1 if bi > 0 else 0))
                i1 = cuts[bi + 1]
                if i1 - i0 < 2:
                    continue
                poly = np.vstack([left_edge[i0:i1], right_edge[i0:i1][::-1]]).astype(np.int32)
                c_body = (col_sec * 0.32 + base_c * 0.58 + alt_c * (0.20 * (bi / 3.0))) * vocal_glow
                col_b_t = (int(min(255, c_body[0])), int(min(255, c_body[1])), int(min(255, c_body[2])))
                lay_scratch.fill(0)
                cv2.fillPoly(lay_scratch, [poly], col_b_t, cv2.LINE_AA)
                veil_hdr += lay_scratch.astype(np.float32) * alphas[bi]

            l_pts = left_edge.astype(np.int32).reshape((-1, 1, 2))
            r_pts = right_edge.astype(np.int32).reshape((-1, 1, 2))
            edge_shimmer = 1.0 + other * 0.22 + sn_hit * 0.26
            c_ed1 = (base_c * 0.72 + white * 0.42) * vocal_glow * edge_shimmer
            c_ed2 = (alt_c * 0.62 + base_c * 0.38) * vocal_glow * 0.75 * edge_shimmer
            col_e1 = (int(min(255, c_ed1[0])), int(min(255, c_ed1[1])), int(min(255, c_ed1[2])))
            col_e2 = (int(min(255, c_ed2[0])), int(min(255, c_ed2[1])), int(min(255, c_ed2[2])))
            lay_e_scratch.fill(0)
            cv2.polylines(lay_e_scratch, [l_pts], False, col_e1, 2, cv2.LINE_AA)
            cv2.polylines(lay_e_scratch, [r_pts], False, col_e2, 1, cv2.LINE_AA)

            # Traveling kinetic drum-spark bead racing down the ribbon spine on beats/hi-hats
            if k_hit > 0.28 or hihat_shimmer > 0.55:
                sp_idx = int(((self.spark_phase * 0.35 + r_i * 0.17) % 0.85) * n_sm)
                spx, spy = int(round(sm_pts[sp_idx, 0])), int(round(sm_pts[sp_idx, 1]))
                if 4 <= spx < sw - 4 and 4 <= spy < sh - 4:
                    cv2.circle(lay_e_scratch, (spx, spy), 3 if k_hit > 0.50 else 2, (252, 248, 255), -1, cv2.LINE_AA)

            edge_hdr += lay_e_scratch.astype(np.float32) * 0.82

        veil_soft = cv2.GaussianBlur(veil_hdr, (5, 5), 1.6)
        aura_wide = cv2.GaussianBlur(veil_hdr + edge_hdr * 0.5, (0, 0), 9.5) * 0.48
        comb_full = cv2.resize(veil_soft + edge_hdr + aura_wide, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        out_f = canvas.astype(np.float32) + comb_full
        out_n = out_f / 255.0
        out_n = out_n / (1.0 + np.maximum(out_n - 0.76, 0.0) * 0.85)
        out = np.clip(out_n * 255.0, 0, 255).astype(np.uint8)
        if skip_finish:
            return out
        return _add_subtle_bloom(out, threshold=0.44, strength=0.38 + k_hit * 0.16 + vocal_attack * 0.14)


class ForegroundOcclusionLayer:
    def __init__(self, width: int, height: int):
        self.w = int(width)
        self.h = int(height)
        self.min_dim = float(min(self.w, self.h))
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.xx = xx
        self.yy = yy

    def apply_obsidian_moon(self, canvas: np.ndarray, t: float, bass: float = 0.4, drums_hit: float = 0.0,
                            accent_bgr: tuple = (255, 200, 95), strength: float = 1.0, mode: str = "crescent_transit") -> np.ndarray:
        if strength <= 0.01:
            return canvas
        cx = self.w * (0.68 + math.sin(t * 0.14) * 0.14)
        cy = self.h * (0.58 + math.cos(t * 0.11) * 0.09)
        rad = self.min_dim * (0.24 + bass * 0.015)
        light_ang = -2.35 + math.sin(t * 0.18) * 0.25
        dx, dy = self.xx - cx, self.yy - cy
        dist = np.sqrt(dx * dx + dy * dy) + 1e-5
        ang = np.arctan2(dy, dx)
        aa_edge = np.clip((dist - rad) / 2.2, 0.0, 1.0)[..., None]
        occluded = canvas.astype(np.float32) * (1.0 - float(strength) * (1.0 - aa_edge))
        crescent = np.power(np.clip(np.cos(ang - light_ang), 0.0, 1.0), 2.2)
        rim_sharp = np.exp(-(((dist - rad) / 2.6) ** 2)) * crescent
        acc = np.array(accent_bgr, dtype=np.float32).reshape(1, 1, 3)
        white = np.array([255.0, 250.0, 245.0], dtype=np.float32).reshape(1, 1, 3)
        out = occluded + rim_sharp[..., None] * (white * 0.78 + acc * 0.35) * float(strength)
        return np.clip(out, 0, 255).astype(np.uint8)


ASTROPHYSICS_ENGINES = {
    "SPACETIME_FABRIC": SpacetimeFabricWorld,
    "CHLADNI_CYMATICS": ChladniCymaticsWorld,
    "QUANTUM_ORBITALS": QuantumOrbitalWorld,
    "CURL_SPIRITS": CurlSpiritsWorld,
}
