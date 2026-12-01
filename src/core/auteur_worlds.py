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
        ay = t * (0.24 + other * 0.14) + z1 * 0.7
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
# 2. PRISMATIC CRYSTAL CAUSTICS — BLOWN-GLASS 3D CRYSTAL CLUSTER + REFRACTED CAUSTICS
# ==============================================================================
class PrismaticCrystalCausticsWorld:
    """
    A floating 3D cluster of faceted blown-glass quartz prisms casting soft chromatic caustic
    ribbons and optical glints locked to the song's palette. Governed by `other` (guitar/piano),
    `vocal_f0` tilt, `bass` crystal resonance, and `hihat_shimmer` diamond facets.
    """

    def __init__(self, width: int, height: int, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)

        # Build 7 intersecting elongated hexagonal crystal prisms (vertices + face indices)
        self.prisms = []
        configs = [
            (0.0, 0.0, 0.0, 0.52, 1.55, 0.0, 0.0, 0.0),      # Central hero spire
            (-0.62, -0.18, 0.25, 0.34, 1.15, 0.42, 0.35, 0.55),
            (0.60, -0.15, -0.22, 0.36, 1.18, -0.38, -0.40, -0.52),
            (0.18, -0.30, 0.62, 0.30, 1.02, 0.55, -0.25, 0.22),
            (-0.24, -0.26, -0.58, 0.31, 1.05, -0.50, 0.32, -0.28),
            (0.75, 0.20, 0.42, 0.24, 0.85, 0.28, 0.72, -0.78),
            (-0.74, 0.22, -0.38, 0.24, 0.82, -0.25, -0.68, 0.80),
        ]
        for ci, (ox, oy, oz, rad, h_len, rx, ry, rz) in enumerate(configs):
            verts, faces = self._make_crystal_prism(rad, h_len)
            # Rotate prism into its natural crystal cluster orientation
            vx, vy, vz = SynapticOrigamiWorld._rot_3d(verts[:, 0], verts[:, 1], verts[:, 2], rx, ry, rz)
            verts_r = np.stack([vx + ox, vy + oy, vz + oz], axis=-1).astype(np.float32)
            self.prisms.append((verts_r, faces, ci))

        ns = 280
        self.bg_stars = np.column_stack([
            self.rng.uniform(0, self.w, ns),
            self.rng.uniform(0, self.h, ns),
            self.rng.uniform(35, 185, ns),
        ]).astype(np.float32)

    @staticmethod
    def _make_crystal_prism(rad: float, half_h: float):
        """Creates a double-terminated hexagonal quartz crystal (14 vertices, 24 triangles)."""
        angs = np.linspace(0.0, math.tau, 6, endpoint=False)
        top_tip = np.array([[0.0, half_h * 1.35, 0.0]], dtype=np.float32)
        bot_tip = np.array([[0.0, -half_h * 1.25, 0.0]], dtype=np.float32)
        ring_top = np.stack([rad * np.cos(angs), np.full(6, half_h * 0.58), rad * np.sin(angs)], axis=-1).astype(np.float32)
        ring_bot = np.stack([rad * 0.88 * np.cos(angs + 0.12), np.full(6, -half_h * 0.55), rad * 0.88 * np.sin(angs + 0.12)], axis=-1).astype(np.float32)
        verts = np.vstack([top_tip, bot_tip, ring_top, ring_bot])  # 0=top, 1=bot, 2..7=rtop, 8..13=rbot
        faces = []
        for k in range(6):
            kn = (k + 1) % 6
            rt0, rt1 = 2 + k, 2 + kn
            rb0, rb1 = 8 + k, 8 + kn
            faces.append((0, rt0, rt1))    # Top pyramid facet
            faces.append((1, rb1, rb0))    # Bottom pyramid facet
            faces.append((rt0, rb0, rb1))  # Side quad tri 1
            faces.append((rt0, rb1, rt1))  # Side quad tri 2
        return verts, faces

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
        c_hot = np.array([253.0, 251.0, 255.0], dtype=np.float32)

        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        # 1. Background Prismatic Caustic Light Rays refracting outward from the crystal center!
        w4, h4 = max(32, self.w // 4), max(32, self.h // 4)
        yy, xx = np.mgrid[0:h4, 0:w4].astype(np.float32)
        nx = (xx - w4 * 0.5) / max(min(w4, h4) * 0.5, 1.0)
        ny = (yy - h4 * 0.5) / max(min(w4, h4) * 0.5, 1.0)
        rr = np.sqrt(nx * nx + ny * ny) + 1e-4
        th = np.arctan2(ny, nx)
        ray1 = np.power(np.abs(np.cos(th * 6.0 - t * 0.55 + np.sin(rr * 3.5 - t * 1.4) * 0.7)), 6.0)
        ray2 = np.power(np.abs(np.cos(th * 9.0 + t * 0.42 + z1 * 1.5)), 8.0)
        rad_env = np.exp(-rr * 1.15) * np.clip(rr * 2.5, 0.0, 1.0)
        caustic_bg = (
            (ray1 * rad_env)[..., None] * c_pri.reshape(1, 1, 3) * (0.48 + other * 0.35)
            + (ray2 * rad_env)[..., None] * c_acc.reshape(1, 1, 3) * (0.42 + vocals * 0.32)
        )
        caustic_bg = cv2.GaussianBlur(caustic_bg, (0, 0), 3.2)
        hdr = canvas.astype(np.float32) + cv2.resize(caustic_bg, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        # 2. Render 3D Blown-Glass Faceted Crystal Cluster with Fresnel + Chromatic Dispersion!
        sw, sh = max(320, int(self.w * 0.75) & ~1), max(320, int(self.h * 0.75) & ~1)
        ax = 0.25 + math.sin(t * 0.32 + z2 * 0.6) * 0.32 + (float(vocal_f0) - 0.5) * 0.34
        ay = t * (0.30 + other * 0.22) + z1 * 0.9
        az = math.cos(t * 0.24 + z3 * 0.5) * 0.22
        breath = 1.0 + bass * 0.16 + bass_punch * 0.10 + k_hit * 0.08

        all_tris = []
        for verts_r, faces, ci in self.prisms:
            # Gentle harmonic crystal breathing outward on bass/kick
            v_sc = verts_r * breath
            vx, vy, vz = SynapticOrigamiWorld._rot_3d(v_sc[:, 0], v_sc[:, 1], v_sc[:, 2], ax, ay, az)
            depth = vz + 5.35
            inv_d = 1.0 / np.maximum(depth, 0.9)
            scale = min(sw, sh) * (1.22 if sh > sw else 1.12)
            px = sw * 0.5 + vx * inv_d * scale
            py = sh * 0.5 - vy * inv_d * scale
            p3 = np.stack([vx, vy, vz], axis=-1)
            p2 = np.stack([px, py], axis=-1)

            for (i0, i1, i2) in faces:
                a3, b3, c3 = p3[i0], p3[i1], p3[i2]
                nrm = np.cross(b3 - a3, c3 - a3)
                nl = float(np.linalg.norm(nrm)) + 1e-6
                nrm /= nl
                nz = abs(float(nrm[2]))
                fres = (1.0 - min(1.0, nz)) ** 2.1
                ndotl = abs(float(nrm[0] * (-0.50) + nrm[1] * 0.58 + nrm[2] * 0.64))
                spec = ndotl ** 16.0
                dm = float((a3[2] + b3[2] + c3[2]) / 3.0) + 4.25
                all_tris.append((dm, np.array([p2[i0], p2[i1], p2[i2]], dtype=np.int32), fres, spec, ci))

        all_tris.sort(key=lambda item: -item[0])
        surf_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        edge_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        glint_pts = []

        glow_g = 0.78 + vocals * 0.24 + snare_hit * 0.28 + other * 0.16
        for dm, tri, fv, spv, ci in all_tris:
            ph_disp = 0.5 + 0.5 * math.sin(fv * 5.0 + ci * 1.2 + t * 1.1)
            base_c = c_pri * (1.0 - ph_disp) + c_acc * ph_disp
            c_face = (c_sec * (0.26 * (1.0 - fv)) + base_c * (0.12 + 0.64 * fv) + c_hot * (spv * 0.50 + (fv ** 2.6) * 0.24)) * (0.64 + vocals * 0.18 + snare_hit * 0.20)
            col_f = (int(min(255, c_face[0])), int(min(255, c_face[1])), int(min(255, c_face[2])))
            lay = np.zeros((sh, sw, 3), dtype=np.uint8)
            cv2.fillPoly(lay, [tri], col_f, cv2.LINE_AA)
            surf_hdr += lay.astype(np.float32) * (0.08 + 0.17 * fv)

            # Razor-sharp luminous crystal facet edges!
            c_ed = (base_c * 0.65 + c_hot * 0.45) * (0.85 + snare_hit * 0.40)
            col_e = (int(min(255, c_ed[0])), int(min(255, c_ed[1])), int(min(255, c_ed[2])))
            cv2.polylines(edge_hdr, [tri], True, col_e, 1, cv2.LINE_AA)

            if spv > 0.48 and len(glint_pts) < 8:
                glint_pts.append((int(np.mean(tri[:, 0])), int(np.mean(tri[:, 1])), spv))

        # Crisp diamond star glints on brightest specular crystal tips sparkling with HI-HATS!
        for gx_i, gy_i, spv in glint_pts:
            if 18 <= gx_i < sw - 18 and 18 <= gy_i < sh - 18:
                r_arm = int((8 + 14 * spv) * (0.65 + hihat_shimmer * 0.55))
                cv2.line(edge_hdr, (gx_i - r_arm, gy_i), (gx_i + r_arm, gy_i), (255, 252, 255), 1, cv2.LINE_AA)
                cv2.line(edge_hdr, (gx_i, gy_i - r_arm), (gx_i, gy_i + r_arm), (255, 252, 255), 1, cv2.LINE_AA)
                cv2.circle(edge_hdr, (gx_i, gy_i), 2, (255, 255, 255), -1, cv2.LINE_AA)

        glass_s = cv2.GaussianBlur(surf_hdr, (3, 3), 0.9)
        aura = cv2.GaussianBlur(surf_hdr * 0.55 + edge_hdr * 0.70, (0, 0), 8.0) * 0.52
        hdr += cv2.resize(glass_s + edge_hdr * 0.88 + aura, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        hdr_n = hdr / 255.0
        hdr_n = hdr_n / (1.0 + np.maximum(hdr_n - 0.56, 0.0) * 1.35)
        out = np.clip(hdr_n * 255.0, 0, 255).astype(np.uint8)
        if skip_finish:
            return out
        return _add_subtle_bloom(out, threshold=0.42, strength=0.44 + k_hit * 0.16 + snare_hit * 0.16)


AUTEUR_WORLDS_V34 = {
    "SYNAPTIC_ORIGAMI": SynapticOrigamiWorld,
    "PRISMATIC_CRYSTAL_CAUSTICS": PrismaticCrystalCausticsWorld,
}
