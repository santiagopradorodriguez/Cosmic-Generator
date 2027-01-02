# (C) Rebeldia Cosmica | Cosmic-Generator V4.1 Auteur Edition
# Two Native-Resolution Volumetric Fresnel Blown-Glass Physical Worlds:
#   1. SYNAPTIC_ORIGAMI          - 3D folding translucent Fresnel origami lattice + glowing neural synaptic arcs
#   2. PRISMATIC_CRYSTAL_CAUSTICS - 3D refractive blown-glass crystal torus-knot + live caustic shock-rings & glints

import math
import cv2
import numpy as np

from core.astrophysics_worlds import _add_subtle_bloom, _draw_bg_stars, _resolve_pal


def _draw_vocal_aurora_ribbons(
    dst_hdr: np.ndarray,
    t: float,
    vocals: float,
    vocal_attack: float,
    vocal_f0: float,
    pri_c: np.ndarray,
    acc_c: np.ndarray,
    n_ribbons: int = 3,
    phase_offset: float = 0.0,
):
    """Sculpts flowing luminous foreground aurora ribbons driven purely by vocals / vocal_attack / vocal_f0."""
    v_drive = float(np.clip(vocals * 0.85 + vocal_attack * 0.65, 0.0, 1.35))
    if v_drive < 0.08:
        return
    sh, sw = dst_hdr.shape[:2]
    is_portrait = sh > sw
    min_d = float(min(sw, sh))
    pitch_y = (0.5 - float(np.clip(vocal_f0, 0.0, 1.0))) * (sh * 0.24)
    c_hot = np.array([252.0, 248.0, 255.0], dtype=np.float32)

    u = np.linspace(0.0, 1.0, 48, dtype=np.float32)
    env = np.maximum(np.sin(u * math.pi), 0.0) ** 1.15
    rib_layer = np.zeros((sh, sw, 3), dtype=np.uint8)

    for ri in range(n_ribbons):
        ph = phase_offset + ri * 2.09 + t * (0.62 + 0.14 * ri)
        if is_portrait:
            # Flowing S-curve veils framing portrait space gracefully without crowding center
            x_c = sw * (0.5 + (0.28 + 0.08 * ri) * np.sin(u * math.tau * 0.85 + ph))
            y_c = sh * (0.14 + 0.72 * u) + pitch_y * 0.65 + np.cos(u * 5.2 - ph * 1.1) * (min_d * 0.055)
        else:
            x_c = sw * (0.08 + 0.84 * u)
            y_c = sh * (0.48 + (ri - 1) * 0.12) + pitch_y + np.sin(u * math.tau * 1.1 + ph) * (min_d * (0.16 + 0.06 * vocals))

        pts = np.column_stack([x_c, y_c]).astype(np.float32)
        tang = np.gradient(pts, axis=0)
        tl = np.sqrt(tang[:, 0] ** 2 + tang[:, 1] ** 2) + 1e-4
        nx, ny = -tang[:, 1] / tl, tang[:, 0] / tl

        half_w = env * min_d * (0.018 + 0.020 * v_drive) * (0.85 + 0.30 * np.sin(u * 7.0 - t * 2.1 + ri))
        left = np.column_stack([x_c + nx * half_w, y_c + ny * half_w])
        right = np.column_stack([x_c - nx * half_w, y_c - ny * half_w])
        poly = np.vstack([left, right[::-1]]).astype(np.int32)

        base_col = acc_c if (ri % 2 == 0) else pri_c
        c_fill = (base_col * 0.72 + c_hot * 0.28) * min(1.15, 0.38 + 0.58 * v_drive)
        col_f = (int(min(255, c_fill[0])), int(min(255, c_fill[1])), int(min(255, c_fill[2])))
        cv2.fillPoly(rib_layer, [poly], col_f, cv2.LINE_AA)

        c_edge = (base_col * 0.45 + c_hot * 0.65) * min(1.25, 0.55 + 0.65 * v_drive)
        col_e = (int(min(255, c_edge[0])), int(min(255, c_edge[1])), int(min(255, c_edge[2])))
        cv2.polylines(rib_layer, [left.astype(np.int32).reshape((-1, 1, 2))], False, col_e, 1, cv2.LINE_AA)

    rib_f = rib_layer.astype(np.float32)
    rib_soft = cv2.GaussianBlur(rib_f, (5, 5), 1.4) + cv2.GaussianBlur(rib_f, (0, 0), 7.0) * 0.45
    dst_hdr += rib_soft * (0.28 + 0.42 * min(1.0, v_drive))


# ==============================================================================
# 1. SYNAPTIC ORIGAMI -- FOLDING 3D FRESNEL ORIGAMI + PULSING NEURAL FILAMENTS
# ==============================================================================
class SynapticOrigamiWorld:
    """
    Translucent 3D origami polyhedral sheets with true multi-instrument visual separation:
      - drums / kick_hit / snare_hit: expanding kinetic shock-wave ripples across creases + firing synaptic pulses
      - bass / bass_punch: deep central gravitational well sag + volumetric jewel core breathing
      - vocals / vocal_attack / vocal_f0: flowing luminous foreground aurora ribbons curving over the manifold
      - other / chord_change / hihat_shimmer: Miura-ori fold metamorphosis, harmonic curvature & specular glints
    """

    def __init__(self, width: int, height: int, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)

        self.nu = 9
        self.nv = 9
        u = np.linspace(-2.4, 2.4, self.nu, dtype=np.float32)
        v = np.linspace(-2.4, 2.4, self.nv, dtype=np.float32)
        self.UU, self.VV = np.meshgrid(u, v, indexing="ij")
        self.r_uv = np.sqrt(self.UU * self.UU + self.VV * self.VV).astype(np.float32)

        ii, jj = np.mgrid[0:self.nu, 0:self.nv]
        self.crease_sign = (((ii + jj) % 2) * 2 - 1).astype(np.float32)
        self.zigzag = ((ii % 2) * 2 - 1).astype(np.float32)

        # Precompute flat triangle vertex index tables for fully vectorized normal/Fresnel shading (128 facets)
        a_i, a_j, b_i, b_j, c_i, c_j, sgn_l = [], [], [], [], [], [], []
        for i in range(self.nu - 1):
            for j in range(self.nv - 1):
                s0 = 1 if (i + j) % 2 == 0 else -1
                a_i.extend([i, i])
                a_j.extend([j, j])
                b_i.extend([i, i + 1])
                b_j.extend([j + 1, j + 1])
                c_i.extend([i + 1, i + 1])
                c_j.extend([j + 1, j])
                sgn_l.extend([s0, -s0])
        self._ta = (np.array(a_i, dtype=np.int32), np.array(a_j, dtype=np.int32))
        self._tb = (np.array(b_i, dtype=np.int32), np.array(b_j, dtype=np.int32))
        self._tc = (np.array(c_i, dtype=np.int32), np.array(c_j, dtype=np.int32))
        self._t_sgn = np.array(sgn_l, dtype=np.int32)
        self._t_r = (self.r_uv[self._ta] + self.r_uv[self._tb] + self.r_uv[self._tc]) / 3.0

        # Synaptic node pairs across non-adjacent origami vertices for neural arcs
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
        self.harm_phase = 0.0
        self.pulse_phase = 0.0
        self.smooth_bass = 0.45
        self.shock_waves = []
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

    def _project(self, x3, y3, z2, sw, sh):
        depth = z2 + 5.95
        inv_d = 1.0 / np.maximum(depth, 0.9)
        scale = min(sw, sh) * (1.22 if sh > sw else 1.10)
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
        vocal_attack: float = 0.0,
        **kwargs,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        k_hit = float(drums_hit if kick_hit is None else kick_hit)
        sn_hit = float(snare_hit)
        bp = float(bass_punch)
        va = float(vocal_attack)
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        # Bass low-frequency breathing & gravity well depth
        self.smooth_bass += (float(bass) + bp * 0.65 - self.smooth_bass) * 0.22

        # Chord changes + guitars morph origami fold angle & harmonic lattice twist
        self.harm_phase += 0.025 + float(other) * 0.045 + float(chord_change) * 0.42
        if chord_change > 0.32:
            self.fold_target = 0.32 + 0.72 * (0.5 + 0.5 * math.sin(t * 1.7 + z1 * 2.5 + self.harm_phase))
        else:
            self.fold_target = 0.48 + 0.30 * math.sin(t * 0.42 + z1 * 1.4) + self.smooth_bass * 0.24
        self.fold_angle += (self.fold_target - self.fold_angle) * 0.18
        self.pulse_phase += 0.065 + k_hit * 0.22 + drums * 0.06 + sn_hit * 0.10

        # Launch concentric kinetic shock-wave ripples across the origami facets on drum/kick hits
        if k_hit > 0.36 and (t - self.last_shock_t) >= 0.18:
            self.shock_waves.append([0.0, 0.22 + k_hit * 0.38])
            self.last_shock_t = t
            if len(self.shock_waves) > 4:
                self.shock_waves.pop(0)

        z_shock = np.zeros_like(self.r_uv)
        tri_shock = np.zeros(len(self._t_r), dtype=np.float32)
        alive_sw = []
        for sw_item in self.shock_waves:
            age = sw_item[0] + 1.0 / 24.0
            amp = sw_item[1]
            if age < 1.35:
                alive_sw.append([age, amp])
                front = age * 2.85
                env = np.exp(-(((self.r_uv - front) / 0.52) ** 2)) * np.exp(-age * 1.35)
                z_shock += amp * env * np.cos((self.r_uv - front) * 3.8)
                t_env = np.exp(-(((self._t_r - front) / 0.52) ** 2)) * np.exp(-age * 1.25)
                tri_shock = np.maximum(tri_shock, t_env * amp * 2.4)
        self.shock_waves = alive_sw

        # Miura-ori 3D folding geometry + bass gravity sag + guitar harmonic ripple + vocal contour
        fold = float(np.clip(self.fold_angle, 0.20, 1.15))
        breath_scale = 1.0 + self.smooth_bass * 0.09 + bp * 0.07
        comp = (1.0 - 0.24 * fold) * breath_scale
        x0 = self.UU * comp + 0.22 * fold * self.zigzag
        y0 = self.VV * comp + (0.14 + float(other) * 0.08) * np.sin(self.UU * 1.15 + self.harm_phase * 0.6) * fold
        bass_well = -(0.22 + self.smooth_bass * 0.55 + bp * 0.35) / np.sqrt(self.r_uv * self.r_uv + 0.85)
        z0 = (
            self.crease_sign * (0.34 * fold + k_hit * 0.22 + sn_hit * 0.12)
            + bass_well
            + z_shock
            + (0.42 + float(other) * 0.16) * np.cos(self.r_uv * 0.95 - t * 1.1 + self.harm_phase * 0.3) * np.exp(-self.r_uv * 0.18)
            + (0.16 + vocals * 0.16) * (float(vocal_f0) - 0.5) * np.sin(self.UU + self.VV + t * 0.5)
        )

        ax = 0.50 + math.sin(t * 0.30 + z2 * 0.6) * 0.36 + (float(vocal_f0) - 0.5) * 0.16
        ay = math.sin(t * (0.36 + other * 0.14) + z1 * 0.6) * 0.62
        az = math.cos(t * 0.22 + z3 * 0.5) * 0.26 + float(chord_change) * 0.10

        x3, y3, z2_p = self._rot_3d(x0, y0, z0, ax, ay, az)

        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([252.0, 250.0, 255.0], dtype=np.float32)

        sw, sh = max(320, int(self.w * 0.75) & ~1), max(320, int(self.h * 0.75) & ~1)
        px, py, _ = self._project(x3, y3, z2_p, sw, sh)

        # Bass-driven deep volumetric jewel core behind the origami gravity well
        surf_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        edge_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        core_r = int(min(sw, sh) * (0.18 + self.smooth_bass * 0.09 + bp * 0.06))
        core_lay = np.zeros((sh // 4, sw // 4, 3), dtype=np.float32)
        cv2.circle(
            core_lay, (sw // 8, sh // 8), max(4, core_r // 4),
            tuple(float(v) * (0.35 + self.smooth_bass * 0.35) for v in (c_sec * 0.55 + c_acc * 0.45)),
            -1, cv2.LINE_AA,
        )
        core_lay = cv2.GaussianBlur(core_lay, (0, 0), max(5.0, core_r * 0.14))
        surf_hdr += cv2.resize(core_lay, (sw, sh), interpolation=cv2.INTER_LINEAR)

        # Fully vectorized 3D normals, Fresnel translucency, and specular sheen for all 128 facets
        pts3 = np.stack([x3, y3, z2_p], axis=-1)
        pts2 = np.stack([px, py], axis=-1)
        pa3, pb3, pc3 = pts3[self._ta], pts3[self._tb], pts3[self._tc]
        pa2, pb2, pc2 = pts2[self._ta], pts2[self._tb], pts2[self._tc]
        tris_2d = np.stack([pa2, pb2, pc2], axis=1).astype(np.int32)

        nrm = np.cross(pb3 - pa3, pc3 - pa3)
        n_len = np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-6
        nrm = nrm / n_len
        nz = np.abs(nrm[:, 2])
        tri_fres = np.power(np.clip(1.0 - nz, 0.0, 1.0), 1.85)
        ndotl = np.abs(nrm[:, 0] * (-0.45) + nrm[:, 1] * 0.55 + nrm[:, 2] * 0.70)
        tri_spec = np.power(np.clip(ndotl, 0.0, 1.0), 10.0)
        tri_d = (pa3[:, 2] + pb3[:, 2] + pc3[:, 2]) / 3.0 + 4.8

        order = np.argsort(-tri_d)
        tris_o = tris_2d[order]
        fres_o = tri_fres[order]
        spec_o = tri_spec[order]
        sgn_o = self._t_sgn[order]
        shk_o = tri_shock[order]

        glow_g = 0.76 + vocals * 0.20 + sn_hit * 0.28 + other * 0.14
        # Batched Fresnel tier fillPoly (~6x faster than 128 individual full-frame buffer allocations!)
        tiers = np.linspace(0.0, 1.001, 9)
        for sign_val in (1, -1):
            ms = (sgn_o == sign_val)
            if not np.any(ms):
                continue
            base_c = c_pri if sign_val > 0 else c_acc
            alt_c = c_acc if sign_val > 0 else c_pri
            t_s, f_s, sp_s, sh_s = tris_o[ms], fres_o[ms], spec_o[ms], shk_o[ms]
            for ti in range(8):
                mt = (f_s >= tiers[ti]) & (f_s < tiers[ti + 1])
                if not np.any(mt):
                    continue
                fv = 0.5 * (tiers[ti] + tiers[ti + 1])
                spm = float(np.mean(sp_s[mt]))
                shm = float(np.mean(sh_s[mt]))
                c_face = (
                    c_sec * (0.28 * (1.0 - fv))
                    + base_c * (0.18 + 0.72 * fv)
                    + alt_c * (0.20 * fv + 0.25 * shm)
                    + c_hot * (spm * (0.52 + other * 0.30) + shm * 0.45)
                ) * glow_g
                col_f = (int(min(255, c_face[0])), int(min(255, c_face[1])), int(min(255, c_face[2])))
                lay = np.zeros((sh, sw, 3), dtype=np.uint8)
                cv2.fillPoly(lay, list(t_s[mt]), col_f, cv2.LINE_AA)
                surf_hdr += lay.astype(np.float32) * (0.15 + 0.28 * fv + 0.14 * shm)

            # Razor-clean glowing origami crease lines (batched in 3 intensity tiers for speed & crispness!)
            ed_u = np.clip(f_s * 0.65 + sp_s * 0.45 + sh_s * 0.60, 0.0, 1.0)
            for ei, (elo, ehi) in enumerate([(0.0, 0.38), (0.38, 0.70), (0.70, 1.01)]):
                me = (ed_u >= elo) & (ed_u < ehi)
                if not np.any(me):
                    continue
                ev = 0.5 * (elo + ehi)
                c_ed = (base_c * (0.52 + 0.48 * ev) + c_hot * (0.22 + 0.55 * ev)) * (0.76 + sn_hit * 0.46 + other * 0.20)
                col_e = (int(min(255, c_ed[0])), int(min(255, c_ed[1])), int(min(255, c_ed[2])))
                cv2.polylines(edge_hdr, list(t_s[me]), True, col_e, 2 if (ei == 2 and sn_hit > 0.35) else 1, cv2.LINE_AA)

        # Neural Synaptic Filaments curving between origami vertices with traveling action-potential sparks
        syn_hdr = np.zeros((sh, sw, 3), dtype=np.float32)
        u_b = np.linspace(0.0, 1.0, 18, dtype=np.float32)[:, None]
        w0_b = (1.0 - u_b) ** 2
        w1_b = 2.0 * (1.0 - u_b) * u_b
        w2_b = u_b ** 2
        syn_gain = 0.80 + k_hit * 0.45 + sn_hit * 0.35
        for s_idx, ((i0, j0), (i1, j1), ph_off) in enumerate(self.synapse_pairs):
            p_a = pts2[i0, j0]
            p_b = pts2[i1, j1]
            mid = 0.5 * (p_a + p_b)
            vec = p_b - p_a
            perp = np.array([-vec[1], vec[0]], dtype=np.float32) * (0.24 if s_idx % 2 == 0 else -0.24)
            ctrl = mid + perp
            curve = w0_b * p_a + w1_b * ctrl + w2_b * p_b
            c_pts = curve.astype(np.int32).reshape((-1, 1, 2))
            arc_c = c_acc if s_idx % 2 == 0 else c_pri
            col_a = (int(min(255, arc_c[0] * 0.82 * syn_gain)), int(min(255, arc_c[1] * 0.82 * syn_gain)), int(min(255, arc_c[2] * 0.82 * syn_gain)))
            cv2.polylines(syn_hdr, [c_pts], False, col_a, 1, cv2.LINE_AA)

            # Traveling glowing synaptic pulse bead along the axon (flares on drum hits!)
            u_p = (self.pulse_phase * 0.40 + ph_off) % 1.0
            bead = ((1.0 - u_p) ** 2) * p_a + 2.0 * (1.0 - u_p) * u_p * ctrl + (u_p ** 2) * p_b
            bx_i, by_i = int(round(bead[0])), int(round(bead[1]))
            if 5 <= bx_i < sw - 5 and 5 <= by_i < sh - 5:
                b_col = tuple(int(min(255, v * 0.55 + 140)) for v in arc_c)
                b_rad = 4 if k_hit > 0.50 else (3 if (k_hit > 0.25 or hihat_shimmer > 0.60) else 2)
                cv2.circle(syn_hdr, (bx_i, by_i), b_rad, b_col, -1, cv2.LINE_AA)

        # Luminous synaptic vertex nodes sparkling with hi-hats
        node_r = 3 if (hihat_shimmer > 0.65 or sn_hit > 0.50) else 2
        for i in range(1, self.nu - 1, 2):
            for j in range(1, self.nv - 1, 2):
                vx_i, vy_i = int(round(px[i, j])), int(round(py[i, j]))
                if 4 <= vx_i < sw - 4 and 4 <= vy_i < sh - 4:
                    cv2.circle(syn_hdr, (vx_i, vy_i), node_r, (250, 248, 255), -1, cv2.LINE_AA)

        # Flowing luminous foreground aurora ribbons sculpted by vocals / vocal_attack / vocal_f0
        _draw_vocal_aurora_ribbons(
            syn_hdr, t=t, vocals=vocals, vocal_attack=va, vocal_f0=vocal_f0,
            pri_c=c_pri, acc_c=c_acc, n_ribbons=2, phase_offset=0.4,
        )

        glass_soft = cv2.GaussianBlur(surf_hdr, (5, 5), 1.2)
        aura = cv2.GaussianBlur(surf_hdr * 0.55 + edge_hdr * 0.65 + syn_hdr * 0.90, (0, 0), 7.5) * 0.55
        full_add = cv2.resize(glass_soft + edge_hdr * 0.85 + syn_hdr * 0.95 + aura, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        hdr = canvas.astype(np.float32) + full_add
        hdr_n = hdr / 255.0
        hdr_n = hdr_n / (1.0 + np.maximum(hdr_n - 0.68, 0.0) * 0.95)
        out = np.clip(hdr_n * 255.0, 0, 255).astype(np.uint8)
        if skip_finish:
            return out
        return _add_subtle_bloom(out, threshold=0.44, strength=0.42 + k_hit * 0.18 + sn_hit * 0.16)


# ==============================================================================
# 2. PRISMATIC CRYSTAL CAUSTICS V4.1 -- SCULPTED BLOWN-GLASS REFRACTIVE PRISM TORUS
# ==============================================================================
class PrismaticCrystalCausticsWorld:
    """
    Smoothly sculpted 3D blown-glass refractive torus-knot prism with distinct multi-stem reactivity:
      - drums / kick_hit / snare_hit: expanding radial refractive caustic shock-rings + diamond specular glints
      - bass / bass_punch: gravitational lensing warp on caustic nebula + deep breathing glass volume
      - vocals / vocal_attack / vocal_f0: luminous refractive light-veil ribbons threading through the prism
      - other / chord_change / hihat_shimmer: harmonic flute twist, prismatic dispersion phase & stardust glints
    """

    def __init__(self, width: int, height: int, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.rng = np.random.RandomState(seed)

        self.nu = 84
        self.nv = 30
        u = np.linspace(0.0, math.tau, self.nu, dtype=np.float32)
        v = np.linspace(0.0, math.tau, self.nv, dtype=np.float32)
        self.U, self.V = np.meshgrid(u, v, indexing="ij")
        self.cos_v = np.cos(self.V)
        self.sin_v = np.sin(self.V)

        n_d = 18000
        self.du = self.rng.uniform(0.0, math.tau, n_d).astype(np.float32)
        self.dv = self.rng.uniform(0.0, math.tau, n_d).astype(np.float32)
        self.dr_mul = self.rng.uniform(0.85, 1.42, n_d).astype(np.float32)

        # Precompute 1/4-res isotropic background coordinate grid (zero aspect distortion in 9:16 & 16:9)
        self.w4 = max(32, self.w // 4)
        self.h4 = max(32, self.h // 4)
        yy, xx = np.mgrid[0:self.h4, 0:self.w4].astype(np.float32)
        min4 = max(min(self.w4, self.h4) * 0.5, 1.0)
        self.nx_b = (xx - self.w4 * 0.5) / min4
        self.ny_b = (yy - self.h4 * 0.5) / min4
        self.rr_b = np.sqrt(self.nx_b * self.nx_b + self.ny_b * self.ny_b)

        self.disp_shift = 0.0
        self.flute_phase = 0.0
        self.caustic_rings = []
        self.last_ring_t = -10.0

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

        tx = np.roll(cx, -1) - np.roll(cx, 1)
        ty = np.roll(cy, -1) - np.roll(cy, 1)
        tz = np.roll(cz, -1) - np.roll(cz, 1)
        tl = np.sqrt(tx * tx + ty * ty + tz * tz) + 1e-6
        tx, ty, tz = tx / tl, ty / tl, tz / tl

        rx, ry, rz = cx, cy, cz
        rl = np.sqrt(rx * rx + ry * ry + rz * rz) + 1e-6
        rx, ry, rz = rx / rl, ry / rl, rz / rl
        bx = ty * rz - tz * ry
        by = tz * rx - tx * rz
        bz = tx * ry - ty * rx
        bl = np.sqrt(bx * bx + by * by + bz * bz) + 1e-6
        bx, by, bz = bx / bl, by / bl, bz / bl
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
        vocal_attack: float = 0.0,
        **kwargs,
    ) -> np.ndarray:
        _, pri_c, sec_c, acc_c = _resolve_pal(palette_bgr, accent_bgr)
        k_hit = float(drums_hit if kick_hit is None else kick_hit)
        sn_hit = float(snare_hit)
        bp = float(bass_punch)
        va = float(vocal_attack)
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        c_pri = np.array(pri_c, dtype=np.float32)
        c_sec = np.array(sec_c, dtype=np.float32)
        c_acc = np.array(acc_c, dtype=np.float32)
        c_hot = np.array([252.0, 250.0, 255.0], dtype=np.float32)

        # Harmonic dispersion & flute twist driven by chord_change + guitars/other
        self.disp_shift += 0.02 + float(chord_change) * 0.55 + float(other) * 0.03
        self.flute_phase += 0.03 + float(other) * 0.05 + float(chord_change) * 0.25

        # Launch crisp refractive caustic shock-rings on drum/kick transients
        if k_hit > 0.36 and (t - self.last_ring_t) >= 0.20:
            self.caustic_rings.append([0.0, 0.30 + k_hit * 0.55])
            self.last_ring_t = t
            if len(self.caustic_rings) > 4:
                self.caustic_rings.pop(0)

        canvas = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        _draw_bg_stars(canvas, self.bg_stars, tint_bgr=pri_c)

        # 1. Ambient Refractive Caustic Nebula + Bass Gravity Lens Warp + Kick Shock-Rings
        lens_warp = 1.0 + (0.14 * bass + 0.16 * bp) / (self.rr_b * self.rr_b + 0.35)
        rr_w = self.rr_b / lens_warp
        caust = np.exp(-(((rr_w - (0.72 + 0.14 * math.sin(t * 0.6) + bass * 0.08)) / 0.32) ** 2))
        wave_c = 0.5 + 0.5 * np.sin(self.nx_b * 3.2 - self.ny_b * 2.6 + t * 0.7 + np.cos(rr_w * 3.8 - t * 0.5))

        ring_map = np.zeros_like(self.rr_b)
        alive_r = []
        for rng_item in self.caustic_rings:
            age = rng_item[0] + 1.0 / 24.0
            amp = rng_item[1]
            if age < 1.25:
                alive_r.append([age, amp])
                front = 0.22 + age * 1.35
                ring_map += np.exp(-(((self.rr_b - front) / 0.085) ** 2)) * np.exp(-age * 1.55) * amp
        self.caustic_rings = alive_r

        bg_glow = (
            (caust * wave_c)[..., None] * c_sec.reshape(1, 1, 3) * (0.28 + bass * 0.22 + bp * 0.16)
            + (caust * (1.0 - wave_c) * 0.36)[..., None] * c_pri.reshape(1, 1, 3) * (0.18 + other * 0.18)
            + ring_map[..., None] * (c_acc * 0.55 + c_hot * 0.45).reshape(1, 1, 3) * 0.85
        )
        hdr = canvas.astype(np.float32) + cv2.resize(cv2.GaussianBlur(bg_glow, (0, 0), 5.2), (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        # 2. Sculpted 3D Refractive Glass Torus-Knot Surface (2, 3) with harmonic fluting
        u_1d = self.U[:, 0]
        R_maj = 1.02 + bass * 0.16 + bp * 0.10 + k_hit * 0.06
        r_mod = 0.44 + other * 0.12 + 0.06 * math.sin(t * 0.45 + z1)
        (cx, cy, cz), (fnx, fny, fnz), (fbx, fby, fbz) = self._eval_torus_knot_frame(u_1d, p=2, q=3, R=R_maj, r_mod=r_mod, t=t)

        tube_base = 0.28 + bass * 0.07 + bp * 0.04 + vocals * 0.04
        flute = 1.0 + (0.14 + other * 0.10 + chord_change * 0.06) * np.cos(self.V * 3.0 + self.U * 2.0 - self.flute_phase)
        if k_hit > 0.30:
            flute = flute * (1.0 + k_hit * 0.08 * np.sin(self.U * 6.0 - t * 8.0))
        tube_r = tube_base * flute

        sx3 = cx[:, None] + tube_r * (self.cos_v * fnx[:, None] + self.sin_v * fbx[:, None])
        sy3 = cy[:, None] + tube_r * (self.cos_v * fny[:, None] + self.sin_v * fby[:, None])
        sz3 = cz[:, None] + tube_r * (self.cos_v * fnz[:, None] + self.sin_v * fbz[:, None])

        ax = 0.42 + math.sin(t * 0.28 + z2 * 0.6) * 0.38 + (float(vocal_f0) - 0.5) * 0.28
        ay = t * (0.28 + other * 0.20) + z1 * 0.7
        az = math.cos(t * 0.22 + z3 * 0.5) * 0.26

        mx, my, mz = SynapticOrigamiWorld._rot_3d(sx3, sy3, sz3, ax, ay, az)

        sw, sh = max(320, int(self.w * 0.75) & ~1), max(320, int(self.h * 0.75) & ~1)
        depth = mz + 5.15
        inv_d = 1.0 / np.maximum(depth, 0.75)
        scale = min(sw, sh) * (1.28 if sh > sw else 1.24)
        px_m = sw * 0.5 + mx * inv_d * scale
        py_m = sh * 0.5 - my * inv_d * scale

        dux, duy, duz = np.gradient(mx, axis=0), np.gradient(my, axis=0), np.gradient(mz, axis=0)
        dvx, dvy, dvz = np.gradient(mx, axis=1), np.gradient(my, axis=1), np.gradient(mz, axis=1)
        nx_v = duy * dvz - duz * dvy
        ny_v = duz * dvx - dux * dvz
        nz_v = dux * dvy - duy * dvx
        n_len = np.sqrt(nx_v * nx_v + ny_v * ny_v + nz_v * nz_v) + 1e-6
        nx_v /= n_len
        ny_v /= n_len
        nz_v /= n_len

        q_nz = np.abs(0.25 * (nz_v[:-1, :-1] + nz_v[:-1, 1:] + nz_v[1:, :-1] + nz_v[1:, 1:]))
        q_nx = 0.25 * (nx_v[:-1, :-1] + nx_v[:-1, 1:] + nx_v[1:, :-1] + nx_v[1:, 1:])
        q_ny = 0.25 * (ny_v[:-1, :-1] + ny_v[:-1, 1:] + ny_v[1:, :-1] + ny_v[1:, 1:])
        q_u = 0.25 * (self.U[:-1, :-1] + self.U[:-1, 1:] + self.U[1:, :-1] + self.U[1:, 1:])
        q_d = 0.25 * (depth[:-1, :-1] + depth[:-1, 1:] + depth[1:, :-1] + depth[1:, 1:])

        fresnel = np.power(np.clip(1.0 - q_nz, 0.0, 1.0), 2.40)
        ndotl = np.clip(np.abs(q_nx * (-0.48) + q_ny * 0.56 + q_nz * 0.67), 0.0, 1.0)
        spec = np.power(ndotl, 16.0)
        disp_ph = 0.5 + 0.5 * np.sin(q_u * 2.0 + fresnel * 4.8 + self.disp_shift + z2 * 1.6)

        p00 = np.stack([px_m[:-1, :-1], py_m[:-1, :-1]], axis=-1)
        p01 = np.stack([px_m[:-1, 1:], py_m[:-1, 1:]], axis=-1)
        p11 = np.stack([px_m[1:, 1:], py_m[1:, 1:]], axis=-1)
        p10 = np.stack([px_m[1:, :-1], py_m[1:, :-1]], axis=-1)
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
        glow_mul = 0.76 + vocals * 0.22 + sn_hit * 0.26 + other * 0.16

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
                    + c_hot * (spm * (0.52 + other * 0.25) + (fv ** 2.6) * 0.38)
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
                surf_spec += lay_sp.astype(np.float32) * (0.45 + sn_hit * 0.35)

        # Diamond cross-glint flares on peak crystal facets during snare hits or bright guitar transients
        glint_drive = max(sn_hit, other * 0.55)
        if glint_drive > 0.35:
            top_idx = np.argsort(-s_o)[:6]
            gl_len = int(min(sw, sh) * (0.028 + glint_drive * 0.042))
            g_col = (int(min(255, c_hot[0])), int(min(255, c_hot[1])), int(min(255, c_hot[2])))
            for gi in top_idx:
                if s_o[gi] < 0.35:
                    break
                ctr = np.mean(quads_o[gi], axis=0)
                gx_i, gy_i = int(round(ctr[0])), int(round(ctr[1]))
                if gl_len < gx_i < sw - gl_len and gl_len < gy_i < sh - gl_len:
                    cv2.line(surf_spec, (gx_i - gl_len, gy_i), (gx_i + gl_len, gy_i), g_col, 1, cv2.LINE_AA)
                    cv2.line(surf_spec, (gx_i, gy_i - gl_len // 2), (gx_i, gy_i + gl_len // 2), g_col, 1, cv2.LINE_AA)

        # Flowing luminous vocal light-veil ribbons threading gently around the prism
        _draw_vocal_aurora_ribbons(
            surf_spec, t=t, vocals=vocals, vocal_attack=va, vocal_f0=vocal_f0,
            pri_c=c_pri, acc_c=c_acc, n_ribbons=2, phase_offset=1.7,
        )

        glass_s = cv2.GaussianBlur(surf_body, (5, 5), 1.35) + cv2.GaussianBlur(surf_spec, (0, 0), 2.5)
        halo_s = cv2.GaussianBlur(surf_body, (0, 0), 9.5) * 0.46
        hdr += cv2.resize(glass_s + halo_s, (self.w, self.h), interpolation=cv2.INTER_LINEAR)

        # 3. Delicate Caustic Stardust Orbiting the Blown-Glass Prism (sparkling to HI-HATS)
        (dcx, dcy, dcz), (dnx, dny, dnz), (dbx, dby, dbz) = self._eval_torus_knot_frame(self.du, p=2, q=3, R=R_maj, r_mod=r_mod, t=t)
        dr = (tube_base * (1.18 + k_hit * 0.14)) * self.dr_mul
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
        m1 = m_d & (np.sin(self.du * 2.0 + t + self.disp_shift) >= 0.0)
        m2 = m_d & (~m1)
        np.add.at(d_map1, (iy_d[m1], ix_d[m1]), 1.2)
        np.add.at(d_map2, (iy_d[m2], ix_d[m2]), 1.2)

        s1 = np.clip(np.log1p(cv2.GaussianBlur(d_map1, (3, 3), 0) * 2.4) / 2.2, 0.0, 1.0)
        s2 = np.clip(np.log1p(cv2.GaussianBlur(d_map2, (3, 3), 0) * 2.4) / 2.2, 0.0, 1.0)
        sp_g = 0.48 + hihat_shimmer * 0.52 + vocals * 0.22 + sn_hit * 0.20
        hdr += (
            s1[..., None] * (c_pri * 0.65 + c_hot * 0.40).reshape(1, 1, 3)
            + s2[..., None] * (c_acc * 0.65 + c_hot * 0.40).reshape(1, 1, 3)
        ) * sp_g

        hdr_n = hdr / 255.0
        hdr_n = hdr_n / (1.0 + np.maximum(hdr_n - 0.62, 0.0) * 1.18)
        out = np.clip(hdr_n * 255.0, 0, 255).astype(np.uint8)
        if skip_finish:
            return out
        return _add_subtle_bloom(out, threshold=0.44, strength=0.42 + k_hit * 0.18 + sn_hit * 0.16)


AUTEUR_WORLDS_V34 = {
    "SYNAPTIC_ORIGAMI": SynapticOrigamiWorld,
    "PRISMATIC_CRYSTAL_CAUSTICS": PrismaticCrystalCausticsWorld,
}
