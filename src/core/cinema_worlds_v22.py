# (C) Rebeldia Cosmica | Cosmic-Generator V2.3 Commercial
# Reference-grade, 4-stem-choreographed, CPU-fast, locked-palette 3D/optical worlds:
#   1. LIGHT_GATE_TUNNEL        - Incandescent volumetric core + radial god rays on drums_hit,
#                                 multi-layer thick 3D octagonal gates + speed streaks
#   2. MIRROR_FEEDBACK_CHAMBER  - Active glowing octagonal central core (never empty in pre-drop!),
#                                 orbiting 3D wireframe cubes scaled by `other`, bass zoom-feedback
#   3. EVENT_HORIZON_REFLECTION - Razor white+orchid photon ring, tilted swirling ice-blue stardust
#                                 accretion disk, 3D bokeh constellations, bass-rippled obsidian water
#   4. ForegroundParallaxDust   - Continuous out-of-focus foreground bokeh dust unifying all scenes

import math
import cv2
import numpy as np


def _resolve_pal(palette_bgr: dict, accent_bgr: tuple):
    if isinstance(palette_bgr, dict):
        bg = palette_bgr.get("base_bg", (14, 5, 6))
        pri = palette_bgr.get("primary", (191, 153, 106))
        sec = palette_bgr.get("secondary", (121, 59, 83))
        acc = palette_bgr.get("accent", accent_bgr)
        return bg, pri, sec, acc
    return (14, 5, 6), accent_bgr, (121, 59, 83), (202, 62, 199)


def _bloom_cinema(canvas: np.ndarray, threshold: float = 0.42, strength: float = 0.48) -> np.ndarray:
    h, w = canvas.shape[:2]
    f = canvas.astype(np.float32) / 255.0
    bright = np.maximum(f - threshold, 0.0)
    b1 = cv2.GaussianBlur(cv2.resize(bright, (max(2, w // 4), max(2, h // 4)), interpolation=cv2.INTER_AREA), (0, 0), 3.2)
    b2 = cv2.GaussianBlur(cv2.resize(b1, (max(2, w // 8), max(2, h // 8)), interpolation=cv2.INTER_AREA), (0, 0), 7.0)
    glow = cv2.resize(b1, (w, h), interpolation=cv2.INTER_LINEAR) * 0.55 + cv2.resize(b2, (w, h), interpolation=cv2.INTER_LINEAR) * 0.70
    out = f + glow * float(strength)
    out = out / (1.0 + np.maximum(out - 0.88, 0.0) * 0.50)
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


# ==============================================================================
# 1. LIGHT_GATE_TUNNEL V2.3 — Volumetric Core + Radial God Rays + Crisp 3D Gates
# ==============================================================================
class LightGateTunnelWorld:
    def __init__(self, width: int, height: int, seed: int = 42, n_gates: int = 16):
        self.w = int(width)
        self.h = int(height)
        self.n_gates = int(n_gates)
        self.rng = np.random.RandomState(seed)

        self.z_max = 12.0
        self.z_min = 0.28
        self.gate_z = np.linspace(self.z_min, self.z_max, self.n_gates, endpoint=False).astype(np.float32)
        self.gate_sides = np.array([8 if i % 4 != 0 else 6 for i in range(self.n_gates)], dtype=np.int32)
        self.gate_rot0 = np.full(self.n_gates, math.pi / 8.0, dtype=np.float32)

        # Speed-streak stars flying past camera
        n_stars = 240
        self.star_xy = self.rng.uniform(-3.6, 3.6, (n_stars, 2)).astype(np.float32)
        r_s = np.sqrt(self.star_xy[:, 0] ** 2 + self.star_xy[:, 1] ** 2) + 1e-5
        m_in = r_s < 0.80
        self.star_xy[m_in] *= (0.90 / r_s[m_in])[:, None]
        self.star_z = self.rng.uniform(self.z_min, self.z_max, n_stars).astype(np.float32)

        # Precompute 1/8-res polar grid for fast volumetric core + radial god rays!
        self.sw8 = max(16, self.w // 8)
        self.sh8 = max(16, self.h // 8)
        yy8, xx8 = np.mgrid[0:self.sh8, 0:self.sw8].astype(np.float32)
        self.nx8 = (xx8 - self.sw8 * 0.5) / max(min(self.sw8, self.sh8) * 0.5, 1.0)
        self.ny8 = (yy8 - self.sh8 * 0.47) / max(min(self.sw8, self.sh8) * 0.5, 1.0)
        self.r8 = np.sqrt(self.nx8 ** 2 + self.ny8 ** 2) + 1e-5
        self.ang8 = np.arctan2(self.ny8, self.nx8)

        self.twist = 0.0
        self.trail_buf = np.zeros((self.h, self.w, 3), dtype=np.float32)

    def step_and_render(
        self,
        t: float,
        drums: float = 0.5,
        bass: float = 0.6,
        vocals: float = 0.4,
        other: float = 0.5,
        tension: float = 0.6,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        chord_change: float = 0.0,
        suspension: float = 0.0,
        accent_bgr: tuple = (202, 62, 199),
        palette_bgr: dict = None,
        skip_finish: bool = False,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([252.0, 248.0, 255.0], dtype=np.float32)

        # DRUMS drives forward Z velocity; OTHER drives subtle rotation
        speed_scale = 1.0 - suspension * 0.45
        dz = (0.13 + bass * 0.14 + drums * 0.16 + drums_hit * 0.26) * speed_scale
        self.gate_z -= dz
        wrap = self.gate_z < self.z_min
        if np.any(wrap):
            self.gate_z[wrap] += (self.z_max - self.z_min)

        self.star_z -= dz * 1.45
        sw = self.star_z < self.z_min
        if np.any(sw):
            self.star_z[sw] += (self.z_max - self.z_min)

        self.twist += (0.008 + other * 0.014 + chord_change * 0.04) * speed_scale

        # 1. Incandescent Volumetric Core + Radial God Rays (1/8 res -> ultra fast, silky smooth!)
        core_r = 0.16 + bass * 0.05 + drums_hit * 0.07 + suspension * 0.06
        core_white = np.exp(-((self.r8 / max(core_r * 0.55, 0.04)) ** 2.2))
        core_ice = np.exp(-((self.r8 / max(core_r * 1.45, 0.08)) ** 1.6))
        core_orchid = np.exp(-((self.r8 / max(core_r * 2.80, 0.14)) ** 1.35))

        # Radial god rays piercing through the octagonal gates on drums_hit / tension
        ray_pat = np.power(np.clip(np.cos(self.ang8 * 8.0 + self.twist * 1.2) * 0.5 + 0.5, 0.0, 1.0), 3.0)
        ray_pat2 = np.power(np.clip(np.cos(self.ang8 * 16.0 - t * 0.9) * 0.5 + 0.5, 0.0, 1.0), 4.0)
        ray_falloff = np.exp(-self.r8 * (1.15 - drums_hit * 0.30))
        ray_int = (ray_pat * 0.65 + ray_pat2 * 0.35) * ray_falloff * (0.28 + drums * 0.32 + drums_hit * 0.58)

        vol8 = (
            core_white[..., None] * c_hot * (0.95 + drums_hit * 0.35)
            + core_ice[..., None] * (c_pri * 0.78 + c_hot * 0.22) * (0.72 + vocals * 0.22)
            + core_orchid[..., None] * (c_acc * 0.55 + c_sec * 0.45) * (0.45 + other * 0.30)
            + ray_int[..., None] * (c_pri * 0.55 + c_acc * 0.45 + c_hot * 0.30)
        )
        canvas = cv2.resize(np.clip(vol8, 0, 255).astype(np.uint8), (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        cx = self.w * (0.5 + math.sin(t * 0.38) * 0.025)
        cy = self.h * (0.47 + math.cos(t * 0.31) * 0.020)
        focal = min(self.w, self.h) * (0.98 if self.h > self.w else 0.90)

        # 2. Starfield streaks flying past camera
        inv_z1 = 1.0 / np.maximum(self.star_z, 0.2)
        inv_z2 = 1.0 / np.maximum(self.star_z + dz * 2.1, 0.2)
        x1 = (cx + self.star_xy[:, 0] * inv_z1 * focal).astype(np.int32)
        y1 = (cy + self.star_xy[:, 1] * inv_z1 * focal).astype(np.int32)
        x2 = (cx + self.star_xy[:, 0] * inv_z2 * focal).astype(np.int32)
        y2 = (cy + self.star_xy[:, 1] * inv_z2 * focal).astype(np.int32)
        m_st = (x1 >= 0) & (x1 < self.w) & (y1 >= 0) & (y1 < self.h)
        st_segs = np.stack([np.stack([x1[m_st], y1[m_st]], axis=-1), np.stack([x2[m_st], y2[m_st]], axis=-1)], axis=1)
        if len(st_segs) > 0:
            st_col = tuple(int(np.clip(v * 0.72 + 45, 0, 255)) for v in c_pri)
            cv2.polylines(canvas, list(st_segs), False, st_col, 1, cv2.LINE_AA)

        # 3. Concentric 3D geometric light gates with foreground depth thickness (far -> near)
        order = np.argsort(-self.gate_z)
        for idx in order:
            z = float(self.gate_z[idx])
            prox = float(np.clip(1.0 - (z - self.z_min) / (self.z_max - self.z_min), 0.0, 1.0))
            fade = math.pow(prox, 1.25)
            sides = int(self.gate_sides[idx])
            rot = float(self.gate_rot0[idx]) + self.twist * (0.55 if idx % 2 == 0 else -0.45) + z * 0.04
            rad_3d = 1.62 + 0.10 * math.sin(z * 0.65 - t * 2.0) + bass_punch * 0.16
            rad_px = (rad_3d / max(z, 0.25)) * focal
            if rad_px < 10.0 or rad_px > max(self.w, self.h) * 1.48:
                continue

            angs = np.linspace(0.0, math.tau, sides, endpoint=False) + rot
            pts = np.column_stack([cx + np.cos(angs) * rad_px, cy + np.sin(angs) * rad_px]).astype(np.int32).reshape((-1, 1, 2))

            is_accent = (idx % 3 == 0)
            base_c = c_acc if is_accent else c_pri
            # Foreground gates get crisp luminous outer bezel + incandescent white inner core
            col_outer = base_c * (0.34 + 0.90 * fade + drums_hit * 0.35)
            col_t = (int(min(255, col_outer[0])), int(min(255, col_outer[1])), int(min(255, col_outer[2])))
            thick_outer = 4 if prox > 0.76 else (3 if prox > 0.50 else (2 if prox > 0.25 else 1))
            cv2.polylines(canvas, [pts], True, col_t, thick_outer, cv2.LINE_AA)

            if prox > 0.38:
                core_w = c_hot * (0.45 + 0.55 * fade)
                col_core = (int(min(255, core_w[0])), int(min(255, core_w[1])), int(min(255, core_w[2])))
                cv2.polylines(canvas, [pts], True, col_core, 1, cv2.LINE_AA)

            # Secondary inner frame bezel on close accent gates (depth & architectural feel)
            if is_accent and prox > 0.32:
                pts_in = np.column_stack([cx + np.cos(angs) * rad_px * 0.94, cy + np.sin(angs) * rad_px * 0.94]).astype(np.int32).reshape((-1, 1, 2))
                col_in = tuple(int(min(255, v * 0.65 * fade)) for v in c_pri)
                cv2.polylines(canvas, [pts_in], True, col_in, 1, cv2.LINE_AA)

        # 4. Crisp radial motion-blur feedback
        zoom = 1.014 + drums * 0.012 + drums_hit * 0.016
        M = cv2.getRotationMatrix2D((cx, cy), math.sin(t * 0.5) * 0.18, zoom)
        prev_z = cv2.warpAffine(self.trail_buf, M, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        decay = 0.50 + tension * 0.14
        blended = np.maximum(canvas.astype(np.float32), prev_z * decay)
        self.trail_buf = blended
        out = np.clip(blended, 0, 255).astype(np.uint8)

        if skip_finish:
            return out
        return _bloom_cinema(out, threshold=0.38, strength=0.48 + drums_hit * 0.24)


# ==============================================================================
# 2. MIRROR_FEEDBACK_CHAMBER V2.3 — Active Octagonal Core + Stem Density Scaling
# ==============================================================================
class MirrorFeedbackChamberWorld:
    def __init__(self, width: int, height: int, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)
        self.fb = np.zeros((self.h, self.w, 3), dtype=np.float32)

        self.cube_v = np.array([
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1,  1], [1, -1,  1], [1, 1,  1], [-1, 1,  1],
        ], dtype=np.float32)
        self.cube_edges = [
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        ]
        self.phase = 0.0

    def _draw_wire_cube(self, img: np.ndarray, cx: float, cy: float, size: float, ax: float, ay: float, col: tuple, thick: int = 1):
        ca, sa = math.cos(ax), math.sin(ax)
        cb, sb = math.cos(ay), math.sin(ay)
        v = self.cube_v
        x1 = v[:, 0] * cb + v[:, 2] * sb
        z1 = -v[:, 0] * sb + v[:, 2] * cb
        y2 = v[:, 1] * ca - z1 * sa
        z2 = v[:, 1] * sa + z1 * ca
        inv = 1.0 / np.maximum(z2 + 3.4, 0.5)
        px = (cx + x1 * inv * size).astype(np.int32)
        py = (cy + y2 * inv * size).astype(np.int32)
        segs = np.array([[[px[i], py[i]], [px[j], py[j]]] for i, j in self.cube_edges], dtype=np.int32)
        cv2.polylines(img, list(segs), False, col, thick, cv2.LINE_AA)

    def step_and_render(
        self,
        t: float,
        drums: float = 0.4,
        bass: float = 0.5,
        vocals: float = 0.4,
        other: float = 0.4,
        tension: float = 0.5,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        chord_change: float = 0.0,
        suspension: float = 0.0,
        accent_bgr: tuple = (202, 62, 199),
        palette_bgr: dict = None,
        skip_finish: bool = False,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([250.0, 246.0, 255.0], dtype=np.float32)

        energy = float(np.clip(0.32 * drums + 0.28 * bass + 0.40 * other, 0.0, 1.0))
        self.phase += 0.028 + other * 0.036 + drums * 0.025

        # 1. BASS drives recursive zoom-feedback breathing (slow & hypnotic during suspension!)
        zoom = 1.010 + bass * 0.015 + bass_punch * 0.012 + suspension * 0.012
        rot_deg = math.sin(t * 0.34) * (0.35 + other * 0.55)
        M = cv2.getRotationMatrix2D((self.w * 0.5, self.h * 0.5), rot_deg, zoom)
        prev = cv2.warpAffine(self.fb, M, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        decay = 0.74 + energy * 0.14 + suspension * 0.06
        prev *= min(0.92, decay)

        # 2. Quadrant mirrored wireframe cubes + arcs (density strictly controlled by OTHER stem!)
        hw, hh = self.w // 2, self.h // 2
        quad = np.zeros((hh, hw, 3), dtype=np.uint8)
        min_q = float(min(hw, hh))

        n_arcs = 2 + int(round(other * 4))
        for k in range(n_arcs):
            r_k = int(min_q * (0.28 + k * 0.17 + 0.04 * math.sin(self.phase * 1.3 + k)))
            ang0 = (self.phase * 42.0 * (1 if k % 2 == 0 else -1) + k * 37.0) % 360.0
            span = 42.0 + vocals * 60.0 + other * 55.0
            col_f = (c_pri if k % 2 == 0 else c_acc) * (0.60 + energy * 0.45)
            col_t = (int(min(255, col_f[0])), int(min(255, col_f[1])), int(min(255, col_f[2])))
            cv2.ellipse(quad, (hw, hh), (max(8, r_k), max(8, r_k)), 0, ang0, ang0 + span, col_t, 1, cv2.LINE_AA)

        # Orbiting 3D wireframe cubes (other stem scales density 1..4 cubes per quadrant = 4..16 mirrored!)
        n_cubes = 1 + int(round(other * 3))
        for ci in range(n_cubes):
            orbit_a = self.phase * (0.72 + ci * 0.20) + ci * 1.55
            orbit_r = min_q * (0.42 + 0.16 * ci + 0.06 * math.sin(t * 0.85 + ci))
            qcx = hw - math.cos(orbit_a * 0.5) * orbit_r * 0.88
            qcy = hh - abs(math.sin(orbit_a * 0.5)) * orbit_r * 0.82
            sz = min_q * (0.14 + bass * 0.05 + (0.04 if ci == 0 else 0.0))
            col_c = c_hot * 0.32 + (c_acc if ci % 2 == 1 else c_pri) * 0.78
            col_t = (int(min(255, col_c[0])), int(min(255, col_c[1])), int(min(255, col_c[2])))
            self._draw_wire_cube(quad, qcx, qcy, sz, t * 0.85 + ci, t * 0.65 - ci * 0.45, col_t, thick=1)

        top = np.concatenate([quad, quad[:, ::-1]], axis=1)
        full_sym = np.concatenate([top, top[::-1, :]], axis=0)
        if full_sym.shape[0] != self.h or full_sym.shape[1] != self.w:
            full_sym = cv2.resize(full_sym, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        # 3. ACTIVE LUMINOUS CENTRAL OCTAGONAL CORE (NEVER empty, swells dramatically during pre-drop suspension!)
        cx_i, cy_i = self.w // 2, int(self.h * 0.48)
        min_d = float(min(self.w, self.h))
        core_glow = 0.68 + vocals * 0.45 + suspension * 0.55 + drums_hit * 0.35
        base_r = min_d * (0.17 + bass * 0.035 + vocals * 0.025 + suspension * 0.055)
        for ring_i, (r_mul, thick, mix_acc) in enumerate([
            (1.18, 1, 0.72),
            (1.00, 3, 0.18),
            (0.84, 2, 0.55),
            (0.66, 1, 0.80),
        ]):
            rad_r = base_r * r_mul
            ang_r = np.linspace(0.0, math.tau, 8, endpoint=False) + math.pi / 8.0 + math.sin(t * 0.45 + ring_i) * 0.08
            pts_o = np.column_stack([cx_i + np.cos(ang_r) * rad_r, cy_i + np.sin(ang_r) * rad_r]).astype(np.int32).reshape((-1, 1, 2))
            c_ring = (c_pri * (1.0 - mix_acc) + c_acc * mix_acc) * core_glow
            col_r = (int(min(255, c_ring[0])), int(min(255, c_ring[1])), int(min(255, c_ring[2])))
            cv2.polylines(full_sym, [pts_o], True, col_r, thick, cv2.LINE_AA)
            if ring_i == 1:
                # Incandescent white-ice inner highlight on primary octagonal ring
                cv2.polylines(full_sym, [pts_o], True, (250, 248, 255), 1, cv2.LINE_AA)

        blended = np.clip(prev + full_sym.astype(np.float32) * (0.88 + drums_hit * 0.28), 0.0, 255.0)
        self.fb = blended
        out = blended.astype(np.uint8)
        if skip_finish:
            return out
        return _bloom_cinema(out, threshold=0.40, strength=0.46 + suspension * 0.18 + drums_hit * 0.18)


# ==============================================================================
# 3. EVENT_HORIZON_REFLECTION V2.3 — Accretion Eclipse + Bokeh + Obsidian Mirror
# ==============================================================================
class EventHorizonReflectionWorld:
    def __init__(self, width: int, height: int, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)

        n_nodes = 60
        self.nodes_x = self.rng.uniform(-1.12, 1.12, n_nodes).astype(np.float32)
        self.nodes_y = self.rng.uniform(-0.96, -0.02, n_nodes).astype(np.float32)
        self.nodes_z = self.rng.uniform(0.35, 2.2, n_nodes).astype(np.float32)
        self.nodes_vx = self.rng.uniform(-0.006, 0.006, n_nodes).astype(np.float32)

        # Richer 3,600-grain tilted stardust accretion disk (front & back arcs)
        n_disk = 3600
        self.disk_ang = self.rng.uniform(0.0, math.tau, n_disk).astype(np.float32)
        self.disk_rad = (1.04 + np.power(self.rng.uniform(0.0, 1.0, n_disk), 1.45) * 1.55).astype(np.float32)
        self.disk_spd = (0.048 / np.power(self.disk_rad, 1.35)).astype(np.float32)
        self.disk_thick = self.rng.normal(0.0, 0.06, n_disk).astype(np.float32)

        self.horizon_y = int(self.h * 0.65)
        self.ref_h = self.h - self.horizon_y
        yy, xx = np.mgrid[0:self.ref_h, 0:self.w].astype(np.float32)
        self.ref_yy = yy
        self.ref_xx = xx
        self.ref_fade = np.power(1.0 - (yy / max(self.ref_h, 1.0)), 1.05)[..., None].astype(np.float32)

    def step_and_render(
        self,
        t: float,
        drums: float = 0.4,
        bass: float = 0.5,
        vocals: float = 0.4,
        other: float = 0.4,
        tension: float = 0.5,
        drums_hit: float = 0.0,
        bass_punch: float = 0.0,
        chord_change: float = 0.0,
        suspension: float = 0.0,
        accent_bgr: tuple = (202, 62, 199),
        palette_bgr: dict = None,
        skip_finish: bool = False,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([252.0, 248.0, 255.0], dtype=np.float32)

        sky_h = self.horizon_y
        sky = np.zeros((sky_h, self.w, 3), dtype=np.uint8)

        # 1. 3D Constellation web + depth bokeh stars
        self.nodes_x += self.nodes_vx * (0.7 + other * 0.55)
        self.nodes_x = ((self.nodes_x + 1.15) % 2.30) - 1.15
        nx = (self.w * 0.5 + self.nodes_x * self.w * 0.48).astype(np.int32)
        ny = (sky_h + self.nodes_y * sky_h * 0.94).astype(np.int32)

        line_col = tuple(int(c * 0.36) for c in c_pri)
        max_d2 = (min(self.w, self.h) * 0.16) ** 2
        for i in range(len(nx)):
            for j in range(i + 1, len(nx)):
                dx = int(nx[i] - nx[j])
                dy = int(ny[i] - ny[j])
                if dx * dx + dy * dy < max_d2:
                    cv2.line(sky, (int(nx[i]), int(ny[i])), (int(nx[j]), int(ny[j])), line_col, 1, cv2.LINE_AA)

        bokeh_layer = np.zeros_like(sky)
        for i in range(len(nx)):
            z = float(self.nodes_z[i])
            r_b = max(1, int(round(4.4 / z)))
            bright = float(np.clip(1.30 / z, 0.35, 1.0)) * (0.78 + 0.22 * math.sin(t * 1.7 + i))
            c_node = c_acc if (i % 7 == 0) else (c_pri * 0.72 + c_hot * 0.28)
            col_b = tuple(int(min(255, c * bright)) for c in c_node)
            if r_b >= 3:
                cv2.circle(bokeh_layer, (int(nx[i]), int(ny[i])), r_b, col_b, -1, cv2.LINE_AA)
            else:
                cv2.circle(sky, (int(nx[i]), int(ny[i])), r_b, col_b, -1, cv2.LINE_AA)
        bokeh_layer = cv2.GaussianBlur(bokeh_layer, (0, 0), 2.8)
        sky = np.clip(sky.astype(np.float32) + bokeh_layer.astype(np.float32) * 0.90, 0, 255).astype(np.uint8)

        # 2. Event Horizon Eclipse + Tilted Luminous Stardust Accretion Disk (back arc -> core -> front arc)
        ecx = self.w // 2
        ecy = int(sky_h * 0.56)
        e_rad = int(min(self.w, self.h) * (0.165 + bass * 0.018 + bass_punch * 0.012))

        self.disk_ang += self.disk_spd * (1.0 + bass * 0.8 + other * 0.5)
        sin_a = np.sin(self.disk_ang)
        cos_a = np.cos(self.disk_ang)
        rx = cos_a * self.disk_rad * e_rad * 1.95
        ry = (sin_a * self.disk_rad * 0.30 + self.disk_thick) * e_rad
        tilt = math.radians(-14.0 + math.sin(t * 0.22) * 3.5)
        ct, st = math.cos(tilt), math.sin(tilt)
        px = (ecx + rx * ct - ry * st).astype(np.int32)
        py = (ecy + rx * st + ry * ct).astype(np.int32)

        def _render_disk_mask(mask_sel):
            m = mask_sel & (px >= 0) & (px < self.w) & (py >= 0) & (py < sky_h)
            am = np.zeros((sky_h, self.w), dtype=np.float32)
            np.add.at(am, (py[m], px[m]), 1.2)
            core_d = np.clip(np.log1p(cv2.GaussianBlur(am, (3, 3), 0) * 3.2) / 1.8, 0.0, 1.0)
            soft_d = np.clip(np.log1p(cv2.GaussianBlur(am, (0, 0), 4.5) * 4.5) / 1.9, 0.0, 1.0)
            col_d = (c_pri * 0.72 + c_hot * 0.40).reshape(1, 1, 3)
            col_h = (c_pri * 0.45 + c_acc * 0.55).reshape(1, 1, 3)
            return (core_d[..., None] * col_d + soft_d[..., None] * col_h * 0.72) * (0.92 + vocals * 0.35 + other * 0.20)

        # Back half of accretion disk (behind eclipse)
        sky = np.clip(sky.astype(np.float32) + _render_disk_mask(sin_a < 0.0), 0, 255).astype(np.uint8)

        # Radiant orchid/white photon halo + deep black eclipse core
        halo_layer = np.zeros_like(sky)
        ring_acc = tuple(int(min(255, c * (1.05 + bass * 0.28 + drums_hit * 0.28))) for c in (c_acc * 0.72 + c_pri * 0.28))
        cv2.circle(halo_layer, (ecx, ecy), e_rad + 4, ring_acc, 10, cv2.LINE_AA)
        halo_blur = cv2.GaussianBlur(halo_layer, (0, 0), 10.0)
        sky = np.clip(sky.astype(np.float32) + halo_blur.astype(np.float32) * 1.15, 0, 255).astype(np.uint8)

        cv2.circle(sky, (ecx, ecy), e_rad, (4, 3, 8), -1, cv2.LINE_AA)
        cv2.circle(sky, (ecx, ecy), e_rad + 3, ring_acc, 4, cv2.LINE_AA)
        cv2.circle(sky, (ecx, ecy), e_rad + 1, (252, 248, 255), 2, cv2.LINE_AA)

        # Front half of accretion disk crossing cleanly IN FRONT of the black eclipse!
        sky = np.clip(sky.astype(np.float32) + _render_disk_mask(sin_a >= 0.0), 0, 255).astype(np.uint8)

        # Subtle horizontal anamorphic lens streak through the eclipse center
        fl_w = int(self.w * (0.34 + drums_hit * 0.14))
        fl_layer = np.zeros_like(sky)
        fl_col = tuple(int(min(255, v * 0.42)) for v in (c_acc * 0.55 + c_pri * 0.45))
        cv2.line(fl_layer, (max(0, ecx - fl_w), ecy), (min(self.w - 1, ecx + fl_w), ecy), fl_col, 2, cv2.LINE_AA)
        fl_layer = cv2.GaussianBlur(fl_layer, (0, 0), 4.0)
        sky = np.clip(sky.astype(np.float32) + fl_layer.astype(np.float32), 0, 255).astype(np.uint8)

        # Crisp thin horizon line
        h_line_col = tuple(int(min(255, c * 0.48)) for c in c_pri)
        cv2.line(sky, (0, sky_h - 1), (self.w - 1, sky_h - 1), h_line_col, 1, cv2.LINE_AA)

        # 3. Richly rippled dark obsidian water reflection driven by BASS!
        src_strip = sky[max(0, sky_h - self.ref_h):sky_h, :][::-1, :]
        if src_strip.shape[0] != self.ref_h:
            src_strip = cv2.resize(src_strip, (self.w, self.ref_h), interpolation=cv2.INTER_LINEAR)

        rip_amp = 4.2 + bass * 6.5 + bass_punch * 4.5
        wave_dx = (
            np.sin(self.ref_yy * 0.16 - t * 3.4) * rip_amp
            + np.sin(self.ref_yy * 0.38 + t * 2.1) * (rip_amp * 0.35)
        ) * (0.28 + self.ref_yy / max(self.ref_h, 1.0))
        map_x = np.clip(self.ref_xx + wave_dx.astype(np.float32), 0, self.w - 1).astype(np.float32)
        reflected = cv2.remap(src_strip, map_x, self.ref_yy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        reflected = cv2.GaussianBlur(reflected, (0, 0), 1.3)
        # Water surface horizontal shimmer lines
        shimmer = (0.78 + 0.22 * np.sin(self.ref_yy * 0.26 - t * 2.8))[..., None].astype(np.float32)
        reflected = np.clip(reflected.astype(np.float32) * self.ref_fade * shimmer * 0.78, 0, 255).astype(np.uint8)

        out = np.vstack([sky, reflected])
        if skip_finish:
            return out
        return _bloom_cinema(out, threshold=0.42, strength=0.45 + drums_hit * 0.18)


# ==============================================================================
# 4. FOREGROUND PARALLAX BOKEH DUST (Unifies ALL scenes in one physical space!)
# ==============================================================================
class ForegroundParallaxDust:
    def __init__(self, width: int, height: int, seed: int = 77, n_particles: int = 44):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)
        self.x = self.rng.uniform(0.0, self.w, n_particles).astype(np.float32)
        self.y = self.rng.uniform(0.0, self.h * 0.88, n_particles).astype(np.float32)
        self.z = self.rng.uniform(0.45, 1.6, n_particles).astype(np.float32)  # parallax depth
        self.vx = self.rng.uniform(-14.0, 14.0, n_particles).astype(np.float32)
        self.vy = self.rng.uniform(-18.0, -4.0, n_particles).astype(np.float32)
        self.rad = np.clip((3.2 / self.z), 1.5, 6.5).astype(np.int32)
        self.phase = self.rng.uniform(0.0, math.tau, n_particles).astype(np.float32)

    def step_and_composite(
        self,
        frame_bgr: np.ndarray,
        t: float,
        dt: float,
        drums: float = 0.4,
        vocals: float = 0.4,
        hihat_shimmer: float = None,
        palette_bgr: dict = None,
    ) -> np.ndarray:
        _, pri_c, _, acc_c = _resolve_pal(palette_bgr, (202, 62, 199))
        hh = float(drums if hihat_shimmer is None else hihat_shimmer)
        spd = 0.85 + hh * 1.45 + drums * 0.35
        self.x = (self.x + self.vx * dt * spd / self.z) % float(self.w)
        self.y = (self.y + self.vy * dt * spd / self.z) % float(self.h)

        # Render onto 1/4-res layer and upsample -> natural soft cinema bokeh at <0.8 ms/frame!
        w4, h4 = max(16, self.w // 4), max(16, self.h // 4)
        layer = np.zeros((h4, w4, 3), dtype=np.uint8)
        for i in range(len(self.x)):
            px = int(self.x[i] * 0.25)
            py = int(self.y[i] * 0.25)
            twinkle = 0.55 + 0.45 * math.sin(t * 2.1 + float(self.phase[i]))
            b_mul = (0.28 + hh * 0.34 + vocals * 0.16) * twinkle
            base = acc_c if (i % 5 == 0) else pri_c
            col = (int(min(255, base[0] * b_mul + 22)), int(min(255, base[1] * b_mul + 22)), int(min(255, base[2] * b_mul + 22)))
            r4 = max(1, int(round(self.rad[i] * 0.42)))
            cv2.circle(layer, (px, py), r4, col, -1, cv2.LINE_AA)

        layer = cv2.GaussianBlur(layer, (0, 0), 1.4)
        dust_full = cv2.resize(layer, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        return cv2.add(frame_bgr, dust_full)


CINEMA_WORLDS_V22 = {
    "LIGHT_GATE_TUNNEL": LightGateTunnelWorld,
    "MIRROR_FEEDBACK_CHAMBER": MirrorFeedbackChamberWorld,
    "EVENT_HORIZON_REFLECTION": EventHorizonReflectionWorld,
}
