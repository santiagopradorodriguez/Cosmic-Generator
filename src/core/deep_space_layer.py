# (C) Rebeldia Cosmica | Cosmic Generator V9.0 Dynamic Deep Space
# Native full-resolution (1080p/4K) vector astrophysics layer:
#   - Dynamic Breathing Containment: portal shrinks in quiet verses (pure #000000 space)
#     and expands open on bass + tension drops, drifting organically with camera sway.
#   - 4 Distinct Space Framing Modes (no longer repeating the same 4 Kepler rings every scene!):
#       1. abyss_void             : Pure deep starfield + beat-driven warp streaks only
#       2. constellation_reactive : Dynamic 1px astronomical webs triggered by other + vocals + chord_change
#       3. pulsar_rings           : Precision concentric radar/pulsar rings pulsing to beat_phase + drums_hit
#       4. kepler_orbits          : Tilted Keplerian orbital tracks with orbiting moons

import math
import cv2
import numpy as np


SPACE_FRAMING_MODES = [
    "abyss_void",
    "constellation_reactive",
    "pulsar_rings",
    "kepler_orbits",
]


class DeepSpaceVectorLayer:
    """
    Draws crisp full-resolution vector space elements over pure black (#000000)
    or layered cleanly over dynamically breathing physics nebulae.
    """

    def __init__(self, width: int, height: int, seed: int = 42, num_stars: int = 440, num_nodes: int = 48):
        self.w = int(width)
        self.h = int(height)
        self.cx = self.w * 0.5
        self.cy = self.h * 0.5
        self.min_dim = float(min(self.w, self.h))
        self.focal = self.min_dim * 0.92
        self.rng = np.random.RandomState(seed)

        self.num_stars = int(num_stars)
        self.stars = np.zeros((self.num_stars, 3), dtype=np.float32)
        self._respawn_stars(np.arange(self.num_stars), full_z=True)
        temps = self.rng.rand(self.num_stars)
        self.star_colors = np.zeros((self.num_stars, 3), dtype=np.float32)
        for i, tv in enumerate(temps):
            if tv < 0.35:
                self.star_colors[i] = (255, 225, 195)
            elif tv < 0.78:
                self.star_colors[i] = (248, 248, 255)
            else:
                self.star_colors[i] = (190, 225, 255)

        self.num_nodes = int(num_nodes)
        phi = self.rng.uniform(0.0, math.tau, self.num_nodes).astype(np.float32)
        rad = self.rng.uniform(0.28, 1.05, self.num_nodes).astype(np.float32)
        z_n = self.rng.uniform(-0.45, 0.45, self.num_nodes).astype(np.float32)
        self.node_base = np.stack([rad * np.cos(phi), rad * np.sin(phi) * 0.65, z_n], axis=-1)
        self.node_speeds = self.rng.uniform(0.06, 0.22, self.num_nodes).astype(np.float32) * self.rng.choice([-1.0, 1.0], self.num_nodes).astype(np.float32)

        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self._nx = (xx - self.cx) / (self.w * 0.5)
        self._ny = (yy - self.cy) / (self.h * 0.5)

        self.warp_vel = 0.0
        self.const_angle = 0.0
        self.smooth_containment = 0.58

    def _respawn_stars(self, indices, full_z: bool = False):
        n = len(indices)
        if n == 0:
            return
        self.stars[indices, 0] = self.rng.uniform(-1.9, 1.9, n).astype(np.float32)
        self.stars[indices, 1] = self.rng.uniform(-1.2, 1.2, n).astype(np.float32)
        if full_z:
            self.stars[indices, 2] = self.rng.uniform(0.18, 4.0, n).astype(np.float32)
        else:
            self.stars[indices, 2] = self.rng.uniform(3.2, 4.0, n).astype(np.float32)

    def contain_physics_in_space(
        self,
        physics_bgr: np.ndarray,
        base_containment: float = 0.60,
        t: float = 0.0,
        bass: float = 0.3,
        tension: float = 0.4,
        drums_hit: float = 0.0,
        exposure_cap: float = 0.92,
    ) -> np.ndarray:
        """
        Breathing spatial portal:
        - Quiet verses (low tension/bass) -> tight cosmic portal (containment ~0.78), leaving deep #000000 space.
        - Explosive drops/choruses (high bass + tension + drums_hit) -> opens wide (containment ~0.16).
        """
        bc = float(np.clip(base_containment, 0.0, 1.0))
        img = physics_bgr.astype(np.float32)
        if exposure_cap < 0.99:
            img *= float(exposure_cap)
        if bc <= 0.01:
            return np.clip(img, 0, 255).astype(np.uint8)

        # Modulate containment dynamically around base_containment
        open_drive = float(np.clip(tension * 0.55 + bass * 0.45 + drums_hit * 0.30, 0.0, 1.25))
        target_c = float(np.clip(bc + 0.24 - open_drive * 0.48, 0.12, 0.88))
        self.smooth_containment += (target_c - self.smooth_containment) * 0.14
        c = self.smooth_containment

        # Gentle orbital drift of the portal center so it never feels like a static vignette
        ox = float(np.sin(t * 0.24) * 0.08 * (0.4 + c))
        oy = float(np.cos(t * 0.19) * 0.06 * (0.4 + c))
        ellip_r = np.sqrt(((self._nx - ox) ** 2) * 0.90 + ((self._ny - oy) ** 2) * 1.10)

        r_inner = 0.42 * (1.0 - c * 0.36)
        r_outer = 1.36 - c * 0.48
        mask = 1.0 - np.clip((ellip_r - r_inner) / max(r_outer - r_inner, 0.15), 0.0, 1.0)
        mask = (mask * mask * (3.0 - 2.0 * mask))[..., None]
        return np.clip(img * mask, 0, 255).astype(np.uint8)

    def render_starfield_and_warp(
        self,
        canvas: np.ndarray,
        dt: float,
        drums: float,
        bass: float,
        tension: float,
        drums_hit: float = 0.0,
        warp_boost: float = 1.0,
    ) -> np.ndarray:
        target_speed = (0.10 + bass * 0.42 + tension * 0.50 + drums * 0.65 + drums_hit * 1.45) * float(warp_boost)
        self.warp_vel += (target_speed - self.warp_vel) * min(1.0, dt * 8.0)

        self.stars[:, 2] -= self.warp_vel * dt
        dead = np.where(self.stars[:, 2] <= 0.14)[0]
        if len(dead) > 0:
            self._respawn_stars(dead, full_z=False)

        inv_z = 1.0 / np.maximum(self.stars[:, 2], 0.12)
        x_cur = self.cx + self.stars[:, 0] * inv_z * self.focal
        y_cur = self.cy + self.stars[:, 1] * inv_z * self.focal

        streak_lag = min(0.34, self.warp_vel * dt * (1.6 + drums_hit * 3.5))
        inv_z_prev = 1.0 / np.maximum(self.stars[:, 2] + streak_lag, 0.14)
        x_prev = self.cx + self.stars[:, 0] * inv_z_prev * self.focal
        y_prev = self.cy + self.stars[:, 1] * inv_z_prev * self.focal

        out = canvas
        for i in range(self.num_stars):
            xc, yc = int(x_cur[i]), int(y_cur[i])
            if 0 <= xc < self.w and 0 <= yc < self.h:
                depth_b = float(np.clip((4.0 - self.stars[i, 2]) / 3.6, 0.12, 1.0))
                col = tuple(int(c * depth_b) for c in self.star_colors[i])
                xp, yp = int(x_prev[i]), int(y_prev[i])
                dist_sq = (xc - xp) ** 2 + (yc - yp) ** 2
                if dist_sq >= 4 and self.warp_vel > 0.30:
                    cv2.line(out, (xp, yp), (xc, yc), col, 1, cv2.LINE_AA)
                    if depth_b > 0.72:
                        cv2.circle(out, (xc, yc), 1, (255, 255, 255), -1, cv2.LINE_AA)
                else:
                    rad = 2 if depth_b > 0.86 else 1
                    cv2.circle(out, (xc, yc), rad, col, -1, cv2.LINE_AA)
        return out

    def render_constellations(
        self,
        canvas: np.ndarray,
        t: float,
        other: float,
        vocals: float,
        chord_change: float = 0.0,
        accent_bgr: tuple = (255, 190, 75),
        opacity: float = 0.55,
    ) -> np.ndarray:
        dyn_op = float(np.clip(opacity * (0.45 + other * 0.65 + vocals * 0.35 + chord_change * 0.55), 0.0, 1.0))
        if dyn_op <= 0.03:
            return canvas

        self.const_angle += 0.003 + other * 0.015 + chord_change * 0.018
        ca, sa = math.cos(self.const_angle), math.sin(self.const_angle)

        pts_2d = []
        for i in range(self.num_nodes):
            bx, by, bz = self.node_base[i]
            ang_i = t * float(self.node_speeds[i])
            ci, si = math.cos(ang_i), math.sin(ang_i)
            rx = bx * ci - by * si
            ry = bx * si + by * ci
            gx = rx * ca + bz * sa
            gz = -rx * sa + bz * ca
            persp = 2.6 / max(2.6 - gz, 0.8)
            px = self.cx + gx * persp * (self.min_dim * 0.54)
            py = self.cy + ry * persp * (self.min_dim * 0.54)
            pts_2d.append((px, py))

        layer = np.zeros_like(canvas)
        max_dist = self.min_dim * (0.16 + other * 0.11 + chord_change * 0.05)
        max_d2 = max_dist * max_dist
        acc = np.array(accent_bgr, dtype=np.float32)

        for i in range(self.num_nodes):
            x1, y1 = pts_2d[i]
            if not (-40 <= x1 <= self.w + 40 and -40 <= y1 <= self.h + 40):
                continue
            for j in range(i + 1, self.num_nodes):
                x2, y2 = pts_2d[j]
                dx, dy = x2 - x1, y2 - y1
                d2 = dx * dx + dy * dy
                if d2 < max_d2:
                    fade = 1.0 - math.sqrt(d2) / max_dist
                    col = tuple(int(np.clip(c * fade * (0.60 + vocals * 0.50 + chord_change * 0.40), 0, 255)) for c in acc)
                    cv2.line(layer, (int(x1), int(y1)), (int(x2), int(y2)), col, 1, cv2.LINE_AA)

            if 0 <= x1 < self.w and 0 <= y1 < self.h:
                cv2.circle(layer, (int(x1), int(y1)), 2, (245, 248, 255), -1, cv2.LINE_AA)

        return cv2.addWeighted(canvas, 1.0, layer, dyn_op, 0)

    def render_pulsar_rings(
        self,
        canvas: np.ndarray,
        t: float,
        beat_phase: float,
        drums_hit: float,
        bass: float,
        accent_bgr: tuple = (255, 200, 90),
        opacity: float = 0.52,
    ) -> np.ndarray:
        """Precision concentric pulsar / radar rings expanding and ticking on every beat_phase."""
        if opacity <= 0.02:
            return canvas

        layer = np.zeros_like(canvas)
        cx, cy = int(self.cx), int(self.cy)
        acc = np.array(accent_bgr, dtype=np.float32)

        # 3 expanding beat-synced shockwave rings
        for k in range(3):
            phase_k = (beat_phase + k) / 3.0
            rad = int(self.min_dim * (0.12 + phase_k * 0.62) * (1.0 + bass * 0.04))
            fade = (1.0 - phase_k) * (0.55 + drums_hit * 0.65)
            col = tuple(int(np.clip(c * fade, 0, 255)) for c in acc)
            if rad > 4 and fade > 0.04:
                cv2.circle(layer, (cx, cy), rad, col, 1, cv2.LINE_AA)

        # Fine radial tick marks around an outer astrolabe ring
        astro_r = int(self.min_dim * (0.42 + drums_hit * 0.025))
        tick_col = tuple(int(c * 0.50) for c in acc)
        cv2.circle(layer, (cx, cy), astro_r, tick_col, 1, cv2.LINE_AA)
        for deg in range(0, 360, 15):
            ang = math.radians(deg) + t * 0.12
            r0 = astro_r - (8 if deg % 45 == 0 else 4)
            r1 = astro_r + (8 if deg % 45 == 0 else 4)
            p0 = (int(cx + math.cos(ang) * r0), int(cy + math.sin(ang) * r0))
            p1 = (int(cx + math.cos(ang) * r1), int(cy + math.sin(ang) * r1))
            cv2.line(layer, p0, p1, tick_col, 1, cv2.LINE_AA)

        return cv2.addWeighted(canvas, 1.0, layer, float(np.clip(opacity, 0.0, 1.0)), 0)

    def render_kepler_orbits(
        self,
        canvas: np.ndarray,
        t: float,
        beat_phase: float,
        bass: float,
        other: float,
        accent_bgr: tuple = (255, 200, 90),
        opacity: float = 0.48,
    ) -> np.ndarray:
        if opacity <= 0.02:
            return canvas

        layer = np.zeros_like(canvas)
        cx, cy = int(self.cx), int(self.cy)
        acc = tuple(int(c * 0.72) for c in accent_bgr)
        dim_white = (165, 175, 195)

        ring_specs = [
            (0.24, 0.24, 0.0, 1.0, dim_white),
            (0.38, 0.21, 14.0 + math.sin(t * 0.18) * 8.0, -0.75, acc),
            (0.54, 0.30, -18.0 + math.cos(t * 0.14) * 9.0, 0.52, dim_white),
            (0.72, 0.72, 0.0, -0.35, tuple(int(c * 0.42) for c in accent_bgr)),
        ]

        for idx, (rx_f, ry_f, tilt_deg, spd, col) in enumerate(ring_specs):
            rx = int(self.min_dim * rx_f * (1.0 + bass * 0.045))
            ry = int(self.min_dim * ry_f * (1.0 + bass * 0.045))
            cv2.ellipse(layer, (cx, cy), (max(8, rx), max(8, ry)), tilt_deg, 0, 360, col, 1, cv2.LINE_AA)

            ang = t * spd + idx * 1.7 + beat_phase * 0.12
            rad_t = math.radians(tilt_deg)
            lx = rx * math.cos(ang)
            ly = ry * math.sin(ang)
            px = int(cx + lx * math.cos(rad_t) - ly * math.sin(rad_t))
            py = int(cy + lx * math.sin(rad_t) + ly * math.cos(rad_t))
            if 0 <= px < self.w and 0 <= py < self.h:
                cv2.circle(layer, (px, py), 3 if idx < 3 else 2, (255, 255, 255), -1, cv2.LINE_AA)
                cv2.circle(layer, (px, py), 7, acc, 1, cv2.LINE_AA)

        return cv2.addWeighted(canvas, 1.0, layer, float(np.clip(opacity, 0.0, 1.0)), 0)

    def render_standalone_warp_scene(
        self,
        t: float,
        dt: float,
        drums: float,
        bass: float,
        vocals: float,
        other: float,
        tension: float,
        beat_phase: float,
        drums_hit: float = 0.0,
        chord_change: float = 0.0,
        accent_bgr: tuple = (255, 195, 75),
    ) -> np.ndarray:
        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        canvas = self.render_starfield_and_warp(canvas, dt, drums, bass, tension, drums_hit=drums_hit, warp_boost=1.45)
        canvas = self.render_pulsar_rings(canvas, t, beat_phase, drums_hit, bass, accent_bgr=accent_bgr, opacity=0.58)
        canvas = self.render_constellations(canvas, t, other, vocals, chord_change=chord_change, accent_bgr=accent_bgr, opacity=0.55)
        return canvas

    def render_constellation_scene(
        self,
        t: float,
        dt: float,
        drums: float,
        bass: float,
        vocals: float,
        other: float,
        tension: float,
        beat_phase: float,
        drums_hit: float = 0.0,
        chord_change: float = 0.0,
        accent_bgr: tuple = (158, 30, 255),
        primary_bgr: tuple = None,
    ) -> np.ndarray:
        """V3.6.1 Vivid Dual-Color Neon Constellation Web with Luminous Star Nodes & Soft Bloom."""
        pri_c = primary_bgr if primary_bgr is not None else (255, 240, 0)
        acc_c = accent_bgr
        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)

        # Subtle luminous dual-tone cosmic nebula glow behind web
        ellip_r = np.sqrt((self._nx ** 2) * 0.88 + (self._ny ** 2) * 1.06)
        glow_r = np.exp(-((ellip_r / 0.76) ** 2))[..., None]
        p_arr = np.array(pri_c, dtype=np.float32).reshape(1, 1, 3)
        a_arr = np.array(acc_c, dtype=np.float32).reshape(1, 1, 3)
        neb_c = p_arr * 0.45 + a_arr * 0.55
        canvas = np.clip(glow_r * neb_c * (0.16 + bass * 0.22 + drums_hit * 0.12), 0, 255).astype(np.uint8)
        canvas = self.render_starfield_and_warp(canvas, dt, drums, bass, tension, drums_hit=drums_hit, warp_boost=0.72)

        # Dual-color glowing constellation mesh (cyan primary + magenta accent + luminous bokeh nodes!)
        self.const_angle += 0.004 + other * 0.016 + chord_change * 0.020
        ca, sa = math.cos(self.const_angle), math.sin(self.const_angle)
        pts_2d = []
        for i in range(self.num_nodes):
            bx, by, bz = self.node_base[i]
            ang_i = t * float(self.node_speeds[i])
            ci, si = math.cos(ang_i), math.sin(ang_i)
            rx = bx * ci - by * si
            ry = bx * si + by * ci
            gx = rx * ca + bz * sa
            gz = -rx * sa + bz * ca
            persp = 2.6 / max(2.6 - gz, 0.8)
            px = self.cx + gx * persp * (self.min_dim * 0.58)
            py = self.cy + ry * persp * (self.min_dim * 0.58)
            pts_2d.append((px, py, persp))

        sharp = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        max_dist = self.min_dim * (0.20 + other * 0.10 + chord_change * 0.05)
        max_d2 = max_dist * max_dist
        glow_boost = 0.88 + vocals * 0.42 + drums_hit * 0.35

        for i in range(self.num_nodes):
            x1, y1, p1 = pts_2d[i]
            if not (-40 <= x1 <= self.w + 40 and -40 <= y1 <= self.h + 40):
                continue
            for j in range(i + 1, self.num_nodes):
                x2, y2, p2 = pts_2d[j]
                d2 = (x2 - x1) ** 2 + (y2 - y1) ** 2
                if d2 < max_d2:
                    fade = 1.0 - math.sqrt(d2) / max_dist
                    mix_u = 0.5 + 0.5 * math.sin((i + j) * 0.7 + t * 0.8)
                    c_vec = p_arr.ravel() * (1.0 - mix_u) + a_arr.ravel() * mix_u
                    col = tuple(int(np.clip(c * fade * glow_boost, 0, 255)) for c in c_vec)
                    cv2.line(sharp, (int(x1), int(y1)), (int(x2), int(y2)), col, 2 if fade > 0.65 else 1, cv2.LINE_AA)

            if 4 <= x1 < self.w - 4 and 4 <= y1 < self.h - 4:
                nc = pri_c if (i % 2 == 0) else acc_c
                cv2.circle(sharp, (int(x1), int(y1)), 4, nc, -1, cv2.LINE_AA)
                cv2.circle(sharp, (int(x1), int(y1)), 2, (252, 250, 255), -1, cv2.LINE_AA)

        sf = sharp.astype(np.float32)
        bloom_s = cv2.GaussianBlur(sf, (0, 0), 4.5)
        bloom_w = cv2.resize(
            cv2.GaussianBlur(cv2.resize(sf, (max(8, self.w // 4), max(8, self.h // 4)), interpolation=cv2.INTER_AREA), (0, 0), 5.5),
            (self.w, self.h), interpolation=cv2.INTER_LINEAR,
        )
        out = canvas.astype(np.float32) + sf * 0.95 + bloom_s * 0.62 + bloom_w * 0.58
        return np.clip(out, 0, 255).astype(np.uint8)

    def composite_over(
        self,
        physics_bgr: np.ndarray,
        t: float,
        dt: float,
        drums: float,
        bass: float,
        vocals: float,
        other: float,
        tension: float,
        beat_phase: float,
        drums_hit: float = 0.0,
        chord_change: float = 0.0,
        accent_bgr: tuple = (255, 195, 75),
        containment: float = 0.60,
        space_mode: str = "abyss_void",
    ) -> np.ndarray:
        """
        Frames physics inside a breathing deep-space portal and overlays ONLY the
        scene's designated vector framing mode so every scene feels distinct.
        """
        out = self.contain_physics_in_space(
            physics_bgr, base_containment=containment, t=t, bass=bass, tension=tension, drums_hit=drums_hit, exposure_cap=0.90
        )
        out = self.render_starfield_and_warp(out, dt, drums, bass, tension, drums_hit=drums_hit, warp_boost=1.0)

        mode = str(space_mode or "abyss_void").lower()
        if mode == "constellation_reactive":
            out = self.render_constellations(out, t, other, vocals, chord_change=chord_change, accent_bgr=accent_bgr, opacity=0.62)
        elif mode == "pulsar_rings":
            out = self.render_pulsar_rings(out, t, beat_phase, drums_hit, bass, accent_bgr=accent_bgr, opacity=0.50)
        elif mode == "kepler_orbits":
            out = self.render_kepler_orbits(out, t, beat_phase, bass, other, accent_bgr=accent_bgr, opacity=0.45)
        # "abyss_void" intentionally leaves pure starfield + contained physics with zero geometric rings!
        return out
