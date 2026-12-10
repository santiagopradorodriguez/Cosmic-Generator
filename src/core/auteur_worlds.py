# (C) Rebeldia Cosmica | Cosmic-Generator V3.4 Auteur Edition
# Two New Native-Resolution Volumetric Fresnel Blown-Glass Physical Worlds:
#   1. SYNAPTIC_ORIGAMI          - 3D folding translucent Fresnel origami lattice + glowing neural synaptic arcs
#   2. PRISMATIC_CRYSTAL_CAUSTICS - 3D refractive blown-glass crystal cluster + live caustic light beams & glints

import math
import cv2
import numpy as np

from core.astrophysics_worlds import _add_subtle_bloom, _draw_bg_stars, _resolve_pal


# ==============================================================================
# 1. SYNAPTIC ORIGAMI — FOLDING 3D FRESNEL ORIGAMI + PULSING NEURAL FILAMENTS
# ==============================================================================
class SynapticOrigamiWorld:
    """
    Translucent 3D origami polyhedral sheets that physically fold/unfold on `chord_change`
    and `latent_z`, woven with glowing neural synaptic filaments that fire action-potential
    pulses on `kick_hit` and `snare_hit`. Matches the blown-glass Fresnel language of QUANTUM_ORBITALS.
    """

    def __init__(self, width: int, height: int, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)

        # Build a clean 9x9 folding Miura-ori inspired origami grid (64 crisp folded diamond/triangle facets)
        self.nu = 9
        self.nv = 9
        u = np.linspace(-2.4, 2.4, self.nu, dtype=np.float32)
        v = np.linspace(-2.4, 2.4, self.nv, dtype=np.float32)
        self.UU, self.VV = np.meshgrid(u, v, indexing="ij")
        # Alternating Miura-ori crease signs (+1 / -1)
        ii, jj = np.mgrid[0:self.nu, 0:self.nv]
        self.crease_sign = (((ii + jj) % 2) * 2 - 1).astype(np.float32)
        self.zigzag = ((ii % 2) * 2 - 1).astype(np.float32)

        # Pick 22 synaptic node pairs across non-adjacent origami vertices for neural arcs
        self.synapse_pairs = []
        for _ in range(24):
            i0, j0 = int(self.rng.randint(1, self.nu - 1)), int(self.rng.randint(1, self.nv - 1))
            di, dj = int(self.rng.choice([-2, -1, 1, 2])), int(self.rng.choice([-2, -1, 1, 2]))
            i1 = max(0, min(self.nu - 1, i0 + di))
            j1 = max(0, min(self.nv - 1, j0 + dj))
            if (i0, j0) != (i1, j1):
                self.synapse_pairs.append(((i0, j0), (i1, j1), float(self.rng.uniform(0.0, 1.0))))

        self.fold_angle = 0.55
        self.fold_target = 0.55
        self.pulse_phase = 0.0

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

    def _project(self, x3, y3, z2, sw, sh):
        depth = z2 + 5.95
        inv_d = 1.0 / np.maximum(depth, 0.9)
        scale = min(sw, sh) * (1.20 if sh > sw else 1.08)
        px = sw * 0.5 + x3 * inv_d * scale
        py = sh * 0.5 - y3 * inv_d * scale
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
        accent_bgr: tuple = (158, 30, 255),
        palette_bgr: dict = None,
        skip_finish: bool = False,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        k_hit = float(drums_hit if kick_hit is None else kick_hit)
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        # Origami folding angle morphs smoothly on chord changes + bass breathing + latent_z1!
        if chord_change > 0.35:
            self.fold_target = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 1.7 + z1 * 2.5))
        else:
            self.fold_target = 0.52 + 0.32 * math.sin(t * 0.42 + z1 * 1.4) + bass * 0.22
        self.fold_angle += (self.fold_target - self.fold_angle) * 0.16
        self.pulse_phase += 0.065 + k_hit * 0.18 + drums * 0.06

        # Miura-ori 3D folding geometry with organic harmonic wave curvature
        fold = float(np.clip(self.fold_angle, 0.20, 1.15))
        comp = 1.0 - 0.24 * fold
        x0 = self.UU * comp + 0.22 * fold * self.zigzag
        y0 = self.VV * comp + 0.14 * np.sin(self.UU * 1.1 + t * 0.9) * fold
        r_uv = np.sqrt(self.UU ** 2 + self.VV ** 2)
        z0 = (
            self.crease_sign * (0.34 * fold + k_hit * 0.18)
            + 0.45 * np.cos(r_uv * 0.95 - t * 1.1) * np.exp(-r_uv * 0.18)
            + 0.18 * (float(vocal_f0) - 0.5) * np.sin(self.UU + self.VV)
        )

        ax = 0.52 + math.sin(t * 0.30 + z2 * 0.6) * 0.38
        # Keep origami sheet facing the camera dynamically (+-38 deg) so it NEVER collapses edge-on!
        ay = math.sin(t * (0.36 + other * 0.12) + z1 * 0.6) * 0.64
        az = math.cos(t * 0.22 + z3 * 0.5) * 0.28

        x3, y3, z2_p = self._rot_3d(x0, y0, z0, ax, ay, az)

        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        sw, sh = max(320, int(self.w * 0.75) & ~1), max(320, int(self.h * 0.75) & ~1)
        px, py, depth = self._project(x3, y3, z2_p, sw, sh)

        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([252.0, 250.0, 255.0], dtype=np.float32)

        # Build 2 triangles per origami quad (128 facets), compute exact 3D normals & Fresnel translucency!
        tris_2d = []
        tri_d = []
        tri_fres = []
        tri_spec = []
        tri_sign = []
        pts3 = np.stack([x3, y3, z2_p], axis=-1)
        pts2 = np.stack([px, py], axis=-1)

        for i in range(self.nu - 1):
            for j in range(self.nv - 1):
                p00, p01, p11, p10 = pts3[i, j], pts3[i, j + 1], pts3[i + 1, j + 1], pts3[i + 1, j]
                q00, q01, q11, q10 = pts2[i, j], pts2[i, j + 1], pts2[i + 1, j + 1], pts2[i + 1, j]
                for (a3, b3, c3, a2, b2, c2, sgn) in [
                    (p00, p01, p11, q00, q01, q11, 1 if (i + j) % 2 == 0 else -1),
                    (p00, p11, p10, q00, q11, q10, -1 if (i + j) % 2 == 0 else 1),
                ]:
                    nrm = np.cross(b3 - a3, c3 - a3)
                    nl = float(np.linalg.norm(nrm)) + 1e-6
                    nrm /= nl
                    nz = abs(float(nrm[2]))
                    fres = (1.0 - min(1.0, nz)) ** 1.9
                    ndotl = abs(float(nrm[0] * (-0.45) + nrm[1] * 0.55 + nrm[2] * 0.70))
                    spec = ndotl ** 10.0
                    d_m = float((a3[2] + b3[2] + c3[2]) / 3.0) + 4.8
                    tris_2d.append(np.array([a2, b2, c2], dtype=np.int32))
                    tri_d.append(d_m)
                    tri_fres.append(fres)
                    tri_spec.append(spec)
                    tri_sign.append(sgn)

        surf_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        edge_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        order = np.argsort(-np.array(tri_d))

        glow_g = 0.76 + vocals * 0.24 + snare_hit * 0.26
        for idx_t in order:
            tri = tris_2d[idx_t]
            fv = tri_fres[idx_t]
            spv = tri_spec[idx_t]
            base_c = c_pri if tri_sign[idx_t] > 0 else c_acc
            alt_c = c_acc if tri_sign[idx_t] > 0 else c_pri

            # Translucent blown-glass origami face
            c_face = (c_sec * (0.28 * (1.0 - fv)) + base_c * (0.18 + 0.72 * fv) + alt_c * (0.18 * fv) + c_hot * (spv * 0.55)) * glow_g
            col_f = (int(min(255, c_face[0])), int(min(255, c_face[1])), int(min(255, c_face[2])))
            lay = np.zeros((sh, sw, 3), dtype=np.uint8)
            cv2.fillPoly(lay, [tri], col_f, cv2.LINE_AA)
            surf_hdr += lay.astype(np.float32) * (0.14 + 0.26 * fv)

            # Razor-clean glowing origami crease lines
            c_ed = (base_c * (0.55 + 0.45 * fv) + c_hot * (0.25 + 0.35 * spv)) * (0.78 + snare_hit * 0.40)
            col_e = (int(min(255, c_ed[0])), int(min(255, c_ed[1])), int(min(255, c_ed[2])))
            cv2.polylines(edge_hdr, [tri], True, col_e, 1, cv2.LINE_AA)

        # Neural Synaptic Filaments curving between origami vertices with traveling action-potential sparks!
        syn_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        for s_idx, ((i0, j0), (i1, j1), ph_off) in enumerate(self.synapse_pairs):
            p_a = pts2[i0, j0]
            p_b = pts2[i1, j1]
            # Control point bowed gently toward center/normal
            mid = 0.5 * (p_a + p_b)
            vec = p_b - p_a
            perp = np.array([-vec[1], vec[0]], dtype=np.float32) * (0.24 if s_idx % 2 == 0 else -0.24)
            ctrl = mid + perp
            u_b = np.linspace(0.0, 1.0, 18, dtype=np.float32)[:, None]
            curve = ((1.0 - u_b) ** 2) * p_a + 2.0 * (1.0 - u_b) * u_b * ctrl + (u_b ** 2) * p_b
            c_pts = curve.astype(np.int32).reshape((-1, 1, 2))
            arc_c = c_acc if s_idx % 2 == 0 else c_pri
            col_a = (int(min(255, arc_c[0] * 0.85)), int(min(255, arc_c[1] * 0.85)), int(min(255, arc_c[2] * 0.85)))
            cv2.polylines(syn_hdr, [c_pts], False, col_a, 1, cv2.LINE_AA)

            # Traveling glowing synaptic pulse bead along the axon!
            u_p = (self.pulse_phase * 0.38 + ph_off) % 1.0
            bead = ((1.0 - u_p) ** 2) * p_a + 2.0 * (1.0 - u_p) * u_p * ctrl + (u_p ** 2) * p_b
            bx_i, by_i = int(round(bead[0])), int(round(bead[1]))
            if 4 <= bx_i < sw - 4 and 4 <= by_i < sh - 4:
                b_col = tuple(int(min(255, v * 0.55 + 130)) for v in arc_c)
                cv2.circle(syn_hdr, (bx_i, by_i), 3 if (k_hit > 0.45 or hihat_shimmer > 0.65) else 2, b_col, -1, cv2.LINE_AA)

        # Luminous glowing synaptic vertex nodes
        for i in range(1, self.nu - 1, 2):
            for j in range(1, self.nv - 1, 2):
                vx_i, vy_i = int(round(px[i, j])), int(round(py[i, j]))
                if 3 <= vx_i < sw - 3 and 3 <= vy_i < sh - 3:
                    cv2.circle(syn_hdr, (vx_i, vy_i), 2, (250, 248, 255), -1, cv2.LINE_AA)

        glass_soft = cv2.GaussianBlur(surf_hdr, (5, 5), 1.2)
        aura = cv2.GaussianBlur(surf_hdr * 0.55 + edge_hdr * 0.65 + syn_hdr * 0.90, (0, 0), 7.5) * 0.55
        full_add = cv2.resize(glass_soft + edge_hdr * 0.85 + syn_hdr * 0.95 + aura, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        hdr = canvas.astype(np.float32) + full_add
        hdr_n = hdr / 255.0
        hdr_n = hdr_n / (1.0 + np.maximum(hdr_n - 0.68, 0.0) * 0.95)
        out = np.clip(hdr_n * 255.0, 0, 255).astype(np.uint8)
        if skip_finish:
            return out
        return _add_subtle_bloom(out, threshold=0.44, strength=0.42 + k_hit * 0.16 + snare_hit * 0.15)


# ==============================================================================
# 2. PRISMATIC CRYSTAL CAUSTICS V3.8 — SCULPTED BLOWN-GLASS REFRACTIVE PRISM TORUS
#    (ZERO spiky low-poly wireframes, ZERO harsh sunburst spokes -> silky chromatic Fresnel glass!)
# ==============================================================================
class PrismaticCrystalCausticsWorld:
    """
    V3.8 Complete Redesign:
    A floating, smoothly sculpted 3D blown-glass refractive torus-knot prism (56x96 smooth
    parametric surface) shaded with true 3D surface normals, grazing Fresnel chromatic
    dispersion (cyan -> ultraviolet -> magenta spectral split locked to palette), deep
    translucent jewel interior, delicate refractive caustic water-light arcs behind, and
    soft bokeh crystal dust sparkling to `hihat_shimmer`.
    """

    def __init__(self, width: int, height: int, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)

        # Smooth parametric (u, v) surface grid for sculpted trefoil/toroidal optical prism
        self.nu = 84   # along the closed sculpted knot spine
        self.nv = 30   # around the sculpted fluted glass cross-section
        u = np.linspace(0.0, math.tau, self.nu, dtype=np.float32)
        v = np.linspace(0.0, math.tau, self.nv, dtype=np.float32)
        self.U, self.V = np.meshgrid(u, v, indexing="ij")  # (nu, nv)
        self.cos_v = np.cos(self.V)
        self.sin_v = np.sin(self.V)

        # Delicate floating refractive prism dust orbiting the glass body
        n_d = 18000
        self.du = self.rng.uniform(0.0, math.tau, n_d).astype(np.float32)
        self.dv = self.rng.uniform(0.0, math.tau, n_d).astype(np.float32)
        self.dr_mul = self.rng.uniform(0.85, 1.42, n_d).astype(np.float32)

        ns = 260
        self.bg_stars = np.column_stack([
            self.rng.uniform(0, self.w, ns),
            self.rng.uniform(0, self.h, ns),
            self.rng.uniform(35, 185, ns),
        ]).astype(np.float32)

    @staticmethod
    def _eval_torus_knot_frame(u_1d: np.ndarray, p: int, q: int, R: float, r_mod: float, t: float):
        """Evaluates smooth 3D (p, q) torus-knot centerline + Frenet-like orthonormal (N, B) frame."""
        cu, su = np.cos(p * u_1d), np.sin(p * u_1d)
        cq, sq = np.cos(q * u_1d + t * 0.25), np.sin(q * u_1d + t * 0.25)
        rad = R + r_mod * cq
        cx = rad * cu
        cy = rad * su
        cz = (r_mod * 1.12) * sq

        # Tangent T via periodic central difference
        tx = np.roll(cx, -1) - np.roll(cx, 1)
        ty = np.roll(cy, -1) - np.roll(cy, 1)
        tz = np.roll(cz, -1) - np.roll(cz, 1)
        tl = np.sqrt(tx * tx + ty * ty + tz * tz) + 1e-6
        tx, ty, tz = tx / tl, ty / tl, tz / tl

        # Radial outward reference -> stable twist-free normal N and binormal B
        rx, ry, rz = cx, cy, cz
        rl = np.sqrt(rx * rx + ry * ry + rz * rz) + 1e-6
        rx, ry, rz = rx / rl, ry / rl, rz / rl
        # B = normalize(T x R)
        bx = ty * rz - tz * ry
        by = tz * rx - tx * rz
        bz = tx * ry - ty * rx
        bl = np.sqrt(bx * bx + by * by + bz * bz) + 1e-6
        bx, by, bz = bx / bl, by / bl, bz / bl
        # N = B x T
        nx = by * tz - bz * ty
        ny = bz * tx - bx * tz
        nz = bx * ty - by * tx
        return (cx, cy, cz), (nx, ny, nz), (bx, by, bz)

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
        accent_bgr: tuple = (158, 30, 255),
        palette_bgr: dict = None,
        skip_finish: bool = False,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        k_hit = float(drums_hit if kick_hit is None else kick_hit)
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([252.0, 250.0, 255.0], dtype=np.float32)

        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        # 1. Soft Ambient Refractive Caustic Nebula in Deep Space (delicate liquid light arcs, ZERO sunburst spokes!)
        w4, h4 = max(32, self.w // 4), max(32, self.h // 4)
        yy, xx = np.mgrid[0:h4, 0:w4].astype(np.float32)
        nx_b = (xx - w4 * 0.5) / max(min(w4, h4) * 0.5, 1.0)
        ny_b = (yy - h4 * 0.5) / max(min(w4, h4) * 0.5, 1.0)
        rr_b = np.sqrt(nx_b * nx_b + ny_b * ny_b)
        caust = np.exp(-(((rr_b - (0.72 + 0.14 * math.sin(t * 0.6))) / 0.32) ** 2))
        wave_c = 0.5 + 0.5 * np.sin(nx_b * 3.2 - ny_b * 2.6 + t * 0.7 + np.cos(rr_b * 3.8 - t * 0.5))
        bg_glow = (
            (caust * wave_c)[..., None] * c_sec.reshape(1, 1, 3) * (0.28 + bass * 0.16)
            + (caust * (1.0 - wave_c) * 0.35)[..., None] * c_pri.reshape(1, 1, 3) * (0.18 + other * 0.14)
        )
        hdr = canvas.astype(np.float32) + cv2.resize(cv2.GaussianBlur(bg_glow, (0, 0), 6.0), (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        # 2. Build Sculpted 3D Refractive Glass Torus-Knot Surface (3, 2) with organic harmonic fluting!
        u_1d = self.U[:, 0]
        R_maj = 1.02 + bass * 0.14 + k_hit * 0.06
        r_mod = 0.44 + other * 0.10 + 0.06 * math.sin(t * 0.45 + z1)
        (cx, cy, cz), (fnx, fny, fnz), (fbx, fby, fbz) = self._eval_torus_knot_frame(u_1d, p=2, q=3, R=R_maj, r_mod=r_mod, t=t)

        # Fluted liquid optical cross-section radius (sculpted glass facets without sharp polygonal spikes!)
        tube_base = 0.28 + bass * 0.06 + vocals * 0.04
        flute = 1.0 + (0.14 + other * 0.08) * np.cos(self.V * 3.0 + self.U * 2.0 - t * 1.1)
        tube_r = tube_base * flute

        sx3 = cx[:, None] + tube_r * (self.cos_v * fnx[:, None] + self.sin_v * fbx[:, None])
        sy3 = cy[:, None] + tube_r * (self.cos_v * fny[:, None] + self.sin_v * fby[:, None])
        sz3 = cz[:, None] + tube_r * (self.cos_v * fnz[:, None] + self.sin_v * fbz[:, None])

        ax = 0.42 + math.sin(t * 0.28 + z2 * 0.6) * 0.38 + (float(vocal_f0) - 0.5) * 0.26
        ay = t * (0.28 + other * 0.18) + z1 * 0.7
        az = math.cos(t * 0.22 + z3 * 0.5) * 0.26

        mx, my, mz = SynapticOrigamiWorld._rot_3d(sx3, sy3, sz3, ax, ay, az)

        sw, sh = max(320, int(self.w * 0.75) & ~1), max(320, int(self.h * 0.75) & ~1)
        depth = mz + 5.15
        inv_d = 1.0 / np.maximum(depth, 0.75)
        scale = min(sw, sh) * (1.28 if sh > sw else 1.24)
        px_m = sw * 0.5 + mx * inv_d * scale
        py_m = sh * 0.5 - my * inv_d * scale

        # True 3D surface normals via tangent cross products in view space!
        dux, duy, duz = np.gradient(mx, axis=0), np.gradient(my, axis=0), np.gradient(mz, axis=0)
        dvx, dvy, dvz = np.gradient(mx, axis=1), np.gradient(my, axis=1), np.gradient(mz, axis=1)
        nx_v = duy * dvz - duz * dvy
        ny_v = duz * dvx - dux * dvz
        nz_v = dux * dvy - duy * dvx
        n_len = np.sqrt(nx_v * nx_v + ny_v * ny_v + nz_v * nz_v) + 1e-6
        nx_v /= n_len
        ny_v /= n_len
        nz_v /= n_len

        # Quad face averages
        q_nz = np.abs(0.25 * (nz_v[:-1, :-1] + nz_v[:-1, 1:] + nz_v[1:, :-1] + nz_v[1:, 1:]))
        q_nx = 0.25 * (nx_v[:-1, :-1] + nx_v[:-1, 1:] + nx_v[1:, :-1] + nx_v[1:, 1:])
        q_ny = 0.25 * (ny_v[:-1, :-1] + ny_v[:-1, 1:] + ny_v[1:, :-1] + ny_v[1:, 1:])
        q_u  = 0.25 * (self.U[:-1, :-1] + self.U[:-1, 1:] + self.U[1:, :-1] + self.U[1:, 1:])
        q_d  = 0.25 * (depth[:-1, :-1] + depth[:-1, 1:] + depth[1:, :-1] + depth[1:, 1:])

        # Optical Fresnel Glass + Chromatic Prism Dispersion along grazing angles!
        fresnel = np.power(np.clip(1.0 - q_nz, 0.0, 1.0), 2.45)
        ndotl = np.clip(np.abs(q_nx * (-0.48) + q_ny * 0.56 + q_nz * 0.67), 0.0, 1.0)
        spec = np.power(ndotl, 16.0)
        disp_ph = 0.5 + 0.5 * np.sin(q_u * 2.0 + fresnel * 4.8 + t * 0.9 + z2 * 1.6)

        p00 = np.stack([px_m[:-1, :-1], py_m[:-1, :-1]], axis=-1)
        p01 = np.stack([px_m[:-1, 1:],  py_m[:-1, 1:]],  axis=-1)
        p11 = np.stack([px_m[1:, 1:],   py_m[1:, 1:]],   axis=-1)
        p10 = np.stack([px_m[1:, :-1],  py_m[1:, :-1]],  axis=-1)
        quads = np.stack([p00, p01, p11, p10], axis=2).reshape(-1, 4, 2).astype(np.int32)

        f_fl = fresnel.ravel()
        s_fl = spec.ravel()
        dp_fl = disp_ph.ravel()
        d_fl = q_d.ravel()

        order = np.argsort(-d_fl)
        quads_o = quads[order]
        f_o, s_o, dp_o = f_fl[order], s_fl[order], dp_fl[order]

        surf_body = np.zeros((sh, sw, 3), dtype=np.float32)
        surf_spec = np.zeros((sh, sw, 3), dtype=np.float32)
        glow_mul = 0.76 + vocals * 0.24 + snare_hit * 0.22 + other * 0.14

        # Split smoothly into Primary-dominant vs Accent-dominant dispersion bands -> silky prismatic glass!
        for band_i in (0, 1):
            mb = (dp_o < 0.5) if band_i == 0 else (dp_o >= 0.5)
            if not np.any(mb):
                continue
            q_b, f_b, sp_b, dp_b = quads_o[mb], f_o[mb], s_o[mb], dp_o[mb]
            c_main = c_pri if band_i == 0 else c_acc
            c_comp = c_acc if band_i == 0 else c_pri

            tiers = np.linspace(0.0, 1.001, 10)
            for ti in range(9):
                mt = (f_b >= tiers[ti]) & (f_b < tiers[ti + 1])
                if not np.any(mt):
                    continue
                fv = 0.5 * (tiers[ti] + tiers[ti + 1])
                dm = float(np.mean(dp_b[mt]))
                spm = float(np.mean(sp_b[mt]))
                c_face = (
                    c_sec * (0.20 * (1.0 - fv))
                    + c_main * (0.14 + 0.80 * fv) * (0.78 + 0.22 * dm)
                    + c_comp * (0.30 * fv * (1.0 - dm if band_i == 0 else dm))
                    + c_hot * (spm * 0.52 + (fv ** 2.6) * 0.38)
                ) * glow_mul
                lay = np.zeros((sh, sw, 3), dtype=np.uint8)
                col_t = (int(min(255, c_face[0])), int(min(255, c_face[1])), int(min(255, c_face[2])))
                cv2.fillPoly(lay, list(q_b[mt]), col_t, cv2.LINE_AA)
                surf_body += lay.astype(np.float32) * (0.11 + 0.30 * fv)

            m_sp = sp_b > 0.42
            if np.any(m_sp):
                lay_sp = np.zeros((sh, sw, 3), dtype=np.uint8)
                col_sp = tuple(int(min(255, v * 0.40 + 155)) for v in c_main)
                cv2.fillPoly(lay_sp, list(q_b[m_sp]), col_sp, cv2.LINE_AA)
                surf_spec += lay_sp.astype(np.float32) * 0.45

        # Silky blown-glass smoothing + soft chromatic Fresnel dispersion bloom!
        glass_s = cv2.GaussianBlur(surf_body, (5, 5), 1.35) + cv2.GaussianBlur(surf_spec, (0, 0), 2.5)
        halo_s = cv2.GaussianBlur(surf_body, (0, 0), 9.5) * 0.46
        hdr += cv2.resize(glass_s + halo_s, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        # 3. Delicate Caustic Stardust Orbiting the Blown-Glass Prism (sparkling to HI-HATS!)
        (dcx, dcy, dcz), (dnx, dny, dnz), (dbx, dby, dbz) = self._eval_torus_knot_frame(self.du, p=2, q=3, R=R_maj, r_mod=r_mod, t=t)
        dr = (tube_base * 1.18) * self.dr_mul
        dx0 = dcx + dr * (np.cos(self.dv) * dnx + np.sin(self.dv) * dbx)
        dy0 = dcy + dr * (np.cos(self.dv) * dny + np.sin(self.dv) * dby)
        dz0 = dcz + dr * (np.cos(self.dv) * dnz + np.sin(self.dv) * dbz)
        dx3, dy3, dz2 = SynapticOrigamiWorld._rot_3d(dx0, dy0, dz0, ax, ay, az)
        d_dep = dz2 + 5.15
        d_inv = 1.0 / np.maximum(d_dep, 0.75)
        d_sc = min(self.w, self.h) * (1.28 if self.h > self.w else 1.24)
        ix_d = (self.w * 0.5 + dx3 * d_inv * d_sc).astype(np.int32)
        iy_d = (self.h * 0.5 - dy3 * d_inv * d_sc).astype(np.int32)
        m_d = (ix_d >= 0) & (ix_d < self.w) & (iy_d >= 0) & (iy_d < self.h)

        d_map1 = np.zeros((self.h, self.w), dtype=np.float32)
        d_map2 = np.zeros((self.h, self.w), dtype=np.float32)
        m1 = m_d & (np.sin(self.du * 2.0 + t) >= 0.0)
        m2 = m_d & (~m1)
        np.add.at(d_map1, (iy_d[m1], ix_d[m1]), 1.2)
        np.add.at(d_map2, (iy_d[m2], ix_d[m2]), 1.2)

        s1 = np.clip(np.log1p(cv2.GaussianBlur(d_map1, (3, 3), 0) * 2.4) / 2.2, 0.0, 1.0)
        s2 = np.clip(np.log1p(cv2.GaussianBlur(d_map2, (3, 3), 0) * 2.4) / 2.2, 0.0, 1.0)
        sp_g = 0.48 + hihat_shimmer * 0.46 + vocals * 0.22
        hdr += (
            s1[..., None] * (c_pri * 0.65 + c_hot * 0.40).reshape(1, 1, 3)
            + s2[..., None] * (c_acc * 0.65 + c_hot * 0.40).reshape(1, 1, 3)
        ) * sp_g

        hdr_n = hdr / 255.0
        hdr_n = hdr_n / (1.0 + np.maximum(hdr_n - 0.62, 0.0) * 1.18)
        out = np.clip(hdr_n * 255.0, 0, 255).astype(np.uint8)
        if skip_finish:
            return out
        return _add_subtle_bloom(out, threshold=0.44, strength=0.42 + k_hit * 0.16 + snare_hit * 0.14)


AUTEUR_WORLDS_V34 = {
    "SYNAPTIC_ORIGAMI": SynapticOrigamiWorld,
    "PRISMATIC_CRYSTAL_CAUSTICS": PrismaticCrystalCausticsWorld,
}
