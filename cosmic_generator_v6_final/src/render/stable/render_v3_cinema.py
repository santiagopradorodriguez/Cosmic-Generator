# (C) Rebeldía Cósmica | Creado por Santiago Prado
# Cosmic Generator V4.0 Ultra Pro — Motor Cinematográfico Unificado
# Soporta los 17 motores (Lenia, LBM, Chaos Aizawa, IFS, ProjectM, GS, KS, Wave, GPE, CH, OK, KdV,
# Clifford, Moiré Tunnel, CPPN, Alien, Relativity) + Transiciones Reales + Stage 2.5D + Letras Cinéticas + ACES Filmic

import argparse
import inspect
import json
import os
import sys
import time
import cv2
import numpy as np
from scipy.signal import fftconvolve
from tqdm import tqdm

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from core.cinema_postfx import (
    ART_PRESETS,
    CinemaPostFX,
    ColormapLUTCache,
    TransitionEngine,
    lerp_act_config,
)
from core.config import CHICA_LUNAR_PRESET, DEFAULT_UNIVERSAL_PRESET
from core.physics_optics import (
    advect_field_by_velocity,
    apply_curated_palette,
    apply_kerr_optical_lens,
    quantum_phase_coloring,
    snell_caustics_refract,
    thin_film_iridescence,
)
from core.libprojectm_wrapper import ProjectMWrapper
from core.nucleo_neural import CPPNEngine
from core.nucleo_visual import (
    simulacion_cahn_hilliard,
    simulacion_clifford_flame,
    simulacion_gpe,
    simulacion_gray_scott,
    simulacion_ifs,
    simulacion_kdv,
    simulacion_ks,
    simulacion_ohta_kawasaki,
    simulacion_ondas,
)
from core.rostros_alienigenas import AlienGenerator
from core.stage_25d import Stage25D
from core.video_utils import FFmpegPipeWriter
from core.visual_entities import BoidsSwarm, LorenzSwarm, MotorRelatividad


def load_preset_config(preset_path_or_name: str = None) -> dict:
    if preset_path_or_name and os.path.exists(preset_path_or_name):
        with open(preset_path_or_name, "r", encoding="utf-8") as f:
            return json.load(f)
    if preset_path_or_name in ART_PRESETS:
        cfg = dict(CHICA_LUNAR_PRESET)
        cfg["art_preset"] = preset_path_or_name
        cfg["posterize_fps"] = ART_PRESETS[preset_path_or_name].get("posterize_fps", 12)
        cfg["grain"] = ART_PRESETS[preset_path_or_name].get("grain", 0.06)
        return cfg
    return dict(DEFAULT_UNIVERSAL_PRESET)


def _make_lenia_kernel(r: int = 11) -> np.ndarray:
    x = np.linspace(-1.0, 1.0, 2 * r + 1, dtype=np.float32)
    xx, yy = np.meshgrid(x, x)
    d = np.sqrt(xx * xx + yy * yy)
    k = np.exp(-((d - 0.5) ** 2) / 0.022).astype(np.float32)
    return k / (np.sum(k) + 1e-6)


class PhysicsMultiverseV4:
    """
    Motor unificado V4.0 que alberga TODOS los motores de Cosmic Generator
    para correr bajo el mismo pipeline cinematográfico (ACES Filmic + Relieve 3D + Transiciones).
    """

    def __init__(self, width: int, height: int, sim_scale: int = 2, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.sw = max(160, min(640, self.w // sim_scale))
        self.sh = max(90, min(360, self.h // sim_scale))
        np.random.seed(seed)

        # 1. Gray-Scott
        self.U = np.ones((self.sh, self.sw), dtype=np.float32)
        self.V = np.zeros((self.sh, self.sw), dtype=np.float32)
        self.U_next = np.zeros_like(self.U)
        self.V_next = np.zeros_like(self.V)
        self._seed_gs()

        # 2. Wave Equation
        self.wave_u = np.zeros((self.sh, self.sw), dtype=np.float32)
        self.wave_prev = np.zeros_like(self.wave_u)
        self.wave_next = np.zeros_like(self.wave_u)
        self.wave_u[self.sh // 2 - 4:self.sh // 2 + 4, self.sw // 2 - 4:self.sw // 2 + 4] = 2.0

        # 3. Kuramoto-Sivashinsky
        self.ks_u = np.random.normal(0.0, 0.15, (self.sh, self.sw)).astype(np.float32)
        self.ks_next = np.zeros_like(self.ks_u)

        # 4. Gross-Pitaevskii
        self.gpe_r = (np.exp(-(np.linspace(-2, 2, self.sw) ** 2)) * np.ones((self.sh, 1))).astype(np.float32)
        self.gpe_i = np.zeros_like(self.gpe_r)
        self.gpe_r_n = np.zeros_like(self.gpe_r)
        self.gpe_i_n = np.zeros_like(self.gpe_r)
        self.gpe_V = np.zeros((self.sh, self.sw), dtype=np.float32)

        # 5. Cahn-Hilliard / Ohta-Kawasaki
        self.ch_u = np.random.uniform(-1.0, 1.0, (self.sh, self.sw)).astype(np.float32)
        self.ch_next = np.zeros_like(self.ch_u)

        # 6. KdV
        self.kdv_u = np.zeros((self.sh, self.sw), dtype=np.float32)
        self.kdv_next = np.zeros_like(self.kdv_u)

        # 7. Clifford Flame Fractal
        self.clifford_grid = np.zeros((self.sh, self.sw), dtype=np.float32)
        self.clifford_x = 0.1
        self.clifford_y = 0.1

        # 8. IFS Sacred Geometry
        self.ifs_grid = np.zeros((self.sh, self.sw), dtype=np.float32)

        # 9. Lenia (Vida Artificial Continua)
        self.lenia_h, self.lenia_w = min(240, self.sh), min(426, self.sw)
        self.lenia_grid = np.zeros((self.lenia_h, self.lenia_w), dtype=np.float32)
        cy, cx = self.lenia_h // 2, self.lenia_w // 2
        self.lenia_grid[max(0, cy - 32):min(self.lenia_h, cy + 32), max(0, cx - 32):min(self.lenia_w, cx + 32)] = np.random.rand(
            min(self.lenia_h, cy + 32) - max(0, cy - 32),
            min(self.lenia_w, cx + 32) - max(0, cx - 32),
        ).astype(np.float32)
        self.lenia_kernel = _make_lenia_kernel(11)

        # 10. LBM Navier-Stokes D2Q9 (Vectorizado NumPy ultra-rápido, funciona con o sin Numba)
        self.lbm_nx, self.lbm_ny = 200, 112
        self.lbm_w = np.array([4/9, 1/9, 1/9, 1/9, 1/9, 1/36, 1/36, 1/36, 1/36], dtype=np.float32)
        self.lbm_cx = np.array([0, 1, 0, -1, 0, 1, -1, -1, 1], dtype=np.int32)
        self.lbm_cy = np.array([0, 0, 1, 0, -1, 1, 1, -1, -1], dtype=np.int32)
        self.lbm_F = np.ones((9, self.lbm_ny, self.lbm_nx), dtype=np.float32) + 0.01 * np.random.randn(9, self.lbm_ny, self.lbm_nx).astype(np.float32)
        for k in range(9):
            self.lbm_F[k] *= self.lbm_w[k]

        # 11. Chaos 3D (Atractor de Aizawa RK4 vectorizado)
        self.chaos_xyz = np.random.randn(6000, 3).astype(np.float32) * 0.25
        self.chaos_trail = np.zeros((self.sh, self.sw), dtype=np.float32)

        # 12. ProjectM Hybrid Shader
        self.projectm = ProjectMWrapper(self.sw, self.sh)

        # 13. CPPN, Alien, Relativity, Swarms
        self.cppn = CPPNEngine(max(120, self.sw // 2), max(68, self.sh // 2), hidden_size=24, num_layers=4, seed=seed)
        self.alien = AlienGenerator(self.sw, self.sh)
        self.relativity = MotorRelatividad(self.w, self.h)
        self.lorenz = LorenzSwarm(self.w, self.h, num_attractors=8)
        self.boids = BoidsSwarm(self.w, self.h, num_boids=160)
        self.lut = ColormapLUTCache()

    def _seed_gs(self):
        for _ in range(10):
            ry = np.random.randint(10, max(11, self.sh - 10))
            rx = np.random.randint(10, max(11, self.sw - 10))
            sz = np.random.randint(6, 18)
            self.V[max(0, ry - sz):min(self.sh, ry + sz), max(0, rx - sz):min(self.sw, rx + sz)] = np.random.uniform(0.45, 0.75)

    def _step_lbm_vectorized(self, t: float, kick: float, harm: float) -> np.ndarray:
        """Un paso D2Q9 BGK + Streaming completamente vectorizado en NumPy."""
        F = self.lbm_F
        nx, ny = self.lbm_nx, self.lbm_ny
        # Inyección Lissajous audio-reactiva
        cx = int(nx // 2 + np.sin(t * 1.4) * (nx * 0.30))
        cy = int(ny // 2 + np.cos(t * 0.95) * (ny * 0.28))
        r = 7
        y0, y1 = max(0, cy - r), min(ny, cy + r)
        x0, x1 = max(0, cx - r), min(nx, cx + r)
        amp = 0.015 + kick * 0.045 + harm * 0.02
        F[1, y0:y1, x0:x1] += amp * np.cos(t * 2.5)
        F[3, y0:y1, x0:x1] -= amp * np.cos(t * 2.5)
        F[2, y0:y1, x0:x1] += amp * np.sin(t * 2.1)
        F[4, y0:y1, x0:x1] -= amp * np.sin(t * 2.1)

        omega = 1.0 / 0.85
        for _ in range(3):
            rho = np.sum(F, axis=0)
            rho_safe = np.maximum(rho, 1e-4)
            ux = (F[1] - F[3] + F[5] - F[6] - F[7] + F[8]) / rho_safe
            uy = (F[2] - F[4] + F[5] + F[6] - F[7] - F[8]) / rho_safe
            u2 = np.clip(ux * ux + uy * uy, 0.0, 0.25)

            for i in range(9):
                cu = self.lbm_cx[i] * ux + self.lbm_cy[i] * uy
                feq = self.lbm_w[i] * rho * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * u2)
                F[i] += omega * (feq - F[i])
                if self.lbm_cx[i] != 0:
                    F[i] = np.roll(F[i], int(self.lbm_cx[i]), axis=1)
                if self.lbm_cy[i] != 0:
                    F[i] = np.roll(F[i], int(self.lbm_cy[i]), axis=0)

        if np.any(np.isnan(F)) or np.max(np.abs(F)) > 8.0:
            F[:] = 1.0
            for k in range(9):
                F[k] *= self.lbm_w[k]

        rho = np.sum(F, axis=0)
        ux = (F[1] - F[3] + F[5] - F[6] - F[7] + F[8]) / np.maximum(rho, 1e-4)
        uy = (F[2] - F[4] + F[5] + F[6] - F[7] - F[8]) / np.maximum(rho, 1e-4)
        dy_ux, dx_ux = np.gradient(ux)
        dy_uy, dx_uy = np.gradient(uy)
        curl = np.abs(dx_uy - dy_ux)
        speed = np.sqrt(ux * ux + uy * uy)
        self.lbm_ux = ux.astype(np.float32)
        self.lbm_uy = uy.astype(np.float32)
        vis = np.clip(curl * 4.5 + speed * 5.0 + np.abs(rho - 1.0) * 1.5, 0.0, 1.0)
        return vis.astype(np.float32)

    def _step_chaos_aizawa(self, t: float, kick: float, harm: float) -> np.ndarray:
        """Integración vectorizada del Atractor de Aizawa 3D + proyección con trails."""
        xyz = self.chaos_xyz
        a = 0.95 + kick * 0.14
        b, c = 0.7, 0.6
        d = 3.5 + harm * 0.65
        e, f = 0.25, 0.1
        dt = 0.015

        def derivs(p):
            x, y, z = p[:, 0], p[:, 1], p[:, 2]
            dx = (z - b) * x - d * y
            dy = d * x + (z - b) * y
            dz = c + a * z - (z ** 3) / 3.0 - (x * x + y * y) * (1.0 + e * z) + f * z * (x ** 3)
            return np.column_stack((dx, dy, dz))

        k1 = derivs(xyz)
        k2 = derivs(xyz + 0.5 * dt * k1)
        xyz += dt * k2

        bad = (np.abs(xyz[:, 0]) > 15) | (np.abs(xyz[:, 1]) > 15) | (np.abs(xyz[:, 2]) > 15) | np.isnan(xyz).any(axis=1)
        if np.any(bad):
            xyz[bad] = np.random.randn(int(np.sum(bad)), 3).astype(np.float32) * 0.2

        th = t * 0.55
        rot = np.array([[np.cos(th), 0, np.sin(th)], [0, 1, 0], [-np.sin(th), 0, np.cos(th)]], dtype=np.float32)
        pr = xyz @ rot.T
        fov = self.sh * 0.78
        denom = np.maximum(pr[:, 2] + 3.6, 0.4)
        px = ((pr[:, 0] * fov) / denom + self.sw * 0.5).astype(np.int32)
        py = ((pr[:, 1] * fov) / denom + self.sh * 0.5).astype(np.int32)
        valid = (px >= 0) & (px < self.sw) & (py >= 0) & (py < self.sh)

        self.chaos_trail *= 0.86
        np.add.at(self.chaos_trail, (py[valid], px[valid]), 1.4)
        blurred = cv2.GaussianBlur(self.chaos_trail, (3, 3), 0)
        log_t = np.log1p(blurred)
        return (log_t / (np.max(log_t) + 1e-6)).astype(np.float32)

    def render_engine(
        self,
        engine: str,
        cmap_name: str,
        t: float,
        frame_idx: int,
        kick: float,
        harm: float,
        cymbals: float,
        beat_phase: float,
        act_idx: int,
        cinema_fx: CinemaPostFX,
        relief_strength: float = 0.60,
        kaleido: bool = False,
        accent_bgr=(240, 120, 255),
        palette_key: str = None,
        optics_mode: str = "standard",
        stems: dict = None,
    ) -> np.ndarray:
        eng = str(engine).upper()
        dt_dyn = 1.0 / (1.0 + kick * 1.4)
        scalar_field = None
        frame_bgr = None

        # Optics Lab v6.2: mundos acoplados con optica fisica real (renderizan el frame completo)
        if eng in OPTICS_LAB_ENGINES:
            return self.render_optics_lab(eng, t, kick, harm, cymbals, palette_key, stems)

        if eng == "COUPLED_OIL_SLICK":
            # ECOSISTEMA ACOPLADO V6: LBM advecta fisicamente Gray-Scott + Interferencia Thin-Film (Oil-Slick 70s)
            lbm_vis = self._step_lbm_vectorized(t, kick, harm)
            self.V = advect_field_by_velocity(self.V, self.lbm_ux, self.lbm_uy, strength=1.8 + kick * 2.5)
            self.U = advect_field_by_velocity(self.U, self.lbm_ux, self.lbm_uy, strength=1.2 + harm * 1.5)
            # Trayectoria de bifurcacion en el plano (f, k) guiada por musica
            f = 0.036 + harm * 0.022 + 0.008 * np.sin(t * 0.35)
            k = 0.064 - kick * 0.009
            if np.mean(self.V) < 0.015 or np.mean(self.V) > 0.90:
                self._seed_gs()
            for _ in range(5):
                simulacion_gray_scott(self.U, self.V, self.U_next, self.V_next, 0.16, 0.08, f, k, 1.0 * dt_dyn)
                self.U, self.U_next = self.U_next, self.U
                self.V, self.V_next = self.V_next, self.V
            gs_n = self.V / (np.max(self.V) + 1e-6)
            lbm_r = cv2.resize(lbm_vis, (self.sw, self.sh), interpolation=cv2.INTER_LINEAR)
            combined_h = np.clip(gs_n * 0.72 + lbm_r * 0.45, 0.0, 1.0)
            oil_sm = thin_film_iridescence(
                combined_h,
                phase_shift=t * 0.85 + cymbals * 1.6,
                film_scale=2.2 + harm * 1.4,
                palette_key=palette_key or "liquid_oil_70s",
            )
            frame_bgr = cv2.resize(oil_sm, (self.w, self.h), interpolation=cv2.INTER_CUBIC)
            if relief_strength > 0.05:
                frame_bgr = CinemaPostFX.shade_heightfield_3d(combined_h, frame_bgr, light_angle=t * 0.5, strength=relief_strength * 0.85)

        elif eng == "COUPLED_CAUSTICS":
            # ECOSISTEMA ACOPLADO V6: Ondas 2D generan causticas Snell refractando un fractal de Clifford
            if kick > 0.25 or (frame_idx % 5 == 0):
                ry = np.random.randint(4, max(5, self.sh - 4))
                rx = np.random.randint(4, max(5, self.sw - 4))
                self.wave_u[ry - 2:ry + 2, rx - 2:rx + 2] += np.random.uniform(-2.0, 2.0) * (0.7 + kick * 1.8)
            if np.max(np.abs(self.wave_u)) > 24.0:
                self.wave_u *= 0.5
                self.wave_prev *= 0.5
            for _ in range(2):
                simulacion_ondas(self.wave_u, self.wave_prev, self.wave_next, 0.992, 0.24 * dt_dyn)
                self.wave_prev, self.wave_u, self.wave_next = self.wave_u, self.wave_next, self.wave_prev
            wave_h = np.clip(0.5 + np.tanh(self.wave_u * 0.7) * 0.5, 0.0, 1.0)

            a = -1.55 + np.sin(t * 0.30) * 0.28 + kick * 0.16
            b = 1.62 + np.cos(t * 0.24) * 0.24 - harm * 0.14
            c = 1.05 + np.sin(t * 0.19) * 0.32
            d = 0.72 + np.cos(t * 0.29) * 0.28
            self.clifford_grid *= 0.74
            self.clifford_x, self.clifford_y = simulacion_clifford_flame(
                self.clifford_grid, 45000 + int(kick * 55000), a, b, c, d, self.clifford_x, self.clifford_y
            )
            log_c = np.log1p(self.clifford_grid)
            cliff_n = log_c / (np.max(log_c) + 1e-6)
            cliff_col = apply_curated_palette(cliff_n, palette_key or "electric_cobalt", gamma=0.92)
            cliff_hd = cv2.resize(cliff_col, (self.w, self.h), interpolation=cv2.INTER_CUBIC)
            frame_bgr = snell_caustics_refract(
                wave_h, cliff_hd,
                refract_strength=22.0 + harm * 32.0 + kick * 18.0,
                caustic_gain=0.75 + kick * 0.45,
                accent_bgr=accent_bgr,
            )

        elif eng == "COUPLED_QUANTUM_KERR":
            # ECOSISTEMA ACOPLADO V6: Condensado Cuantico GPE (Domain Coloring de fase) + Lente Gravitacional de Kerr
            xs = np.linspace(-1.2, 1.2, self.sw, dtype=np.float32)
            ys = np.linspace(-1.2, 1.2, self.sh, dtype=np.float32)
            xx, yy = np.meshgrid(xs, ys)
            self.gpe_V[:] = (0.14 + kick * 0.18) * (xx * xx + yy * yy) + 0.08 * np.sin(xx * 5.0 + t) * np.cos(yy * 5.0 - t)
            for _ in range(6):
                simulacion_gpe(self.gpe_r, self.gpe_i, self.gpe_r_n, self.gpe_i_n, self.gpe_V, -2.2 - harm * 1.5, 0.0025 * dt_dyn)
                self.gpe_r, self.gpe_r_n = self.gpe_r_n, self.gpe_r
                self.gpe_i, self.gpe_i_n = self.gpe_i_n, self.gpe_i
            if np.any(np.isnan(self.gpe_r)) or np.max(np.abs(self.gpe_r)) > 1e4:
                self.gpe_r[:] = np.exp(-(xx * xx + yy * yy) * 1.8)
                self.gpe_i[:] = 0.0
            frame_bgr = quantum_phase_coloring(self.gpe_r, self.gpe_i, self.w, self.h, phase_offset=t * 0.65 + cymbals * 1.4)
            frame_bgr = apply_kerr_optical_lens(
                frame_bgr,
                rs_ratio=0.10 + kick * 0.06,
                spin=0.10 + harm * 0.28,
                ring_bgr=accent_bgr,
            )

        elif eng == "MOIRE_TUNNEL":
            frame_bgr = cinema_fx.render_moire_tunnel(t, kick, harm, beat_phase, act_idx=act_idx)

        elif eng == "GS":
            f = 0.052 + harm * 0.012
            k = 0.062 - kick * 0.004
            if np.mean(self.V) < 0.01 or np.mean(self.V) > 0.92:
                self._seed_gs()
            for _ in range(6):
                simulacion_gray_scott(self.U, self.V, self.U_next, self.V_next, 0.16, 0.08, f, k, 1.0 * dt_dyn)
                self.U, self.U_next = self.U_next, self.U
                self.V, self.V_next = self.V_next, self.V
            scalar_field = self.V / (np.max(self.V) + 1e-6)

        elif eng == "WAVE":
            if kick > 0.30 or (frame_idx % 8 == 0):
                ry = np.random.randint(4, max(5, self.sh - 4))
                rx = np.random.randint(4, max(5, self.sw - 4))
                self.wave_u[ry - 2:ry + 2, rx - 2:rx + 2] += np.random.uniform(-1.5, 1.5) * (0.6 + kick * 1.5)
            if np.max(np.abs(self.wave_u)) > 25.0:
                self.wave_u *= 0.5
                self.wave_prev *= 0.5
            for _ in range(2):
                simulacion_ondas(self.wave_u, self.wave_prev, self.wave_next, 0.992, 0.22 * dt_dyn)
                self.wave_prev, self.wave_u, self.wave_next = self.wave_u, self.wave_next, self.wave_prev
            scalar_field = np.clip(0.5 + np.tanh(self.wave_u * 0.65) * 0.5, 0.0, 1.0)

        elif eng == "KS":
            if kick > 0.45:
                self.ks_u += np.random.normal(0.0, 0.35 * kick, self.ks_u.shape).astype(np.float32)
            if np.max(np.abs(self.ks_u)) > 1e3 or np.any(np.isnan(self.ks_u)):
                self.ks_u = np.random.normal(0.0, 0.15, self.ks_u.shape).astype(np.float32)
            for _ in range(3):
                simulacion_ks(self.ks_u, self.ks_next, 0.03 * dt_dyn)
                self.ks_u, self.ks_next = self.ks_next, self.ks_u
            ks_b = cv2.GaussianBlur(np.nan_to_num(self.ks_u), (5, 5), 0)
            mn, mx = float(np.min(ks_b)), float(np.max(ks_b))
            scalar_field = (ks_b - mn) / (mx - mn + 1e-6)

        elif eng == "GPE":
            self.gpe_V[:] = 0.1 * (1.0 + kick) * (np.linspace(-1.0, 1.0, self.sw, dtype=np.float32) ** 2)
            for _ in range(6):
                simulacion_gpe(self.gpe_r, self.gpe_i, self.gpe_r_n, self.gpe_i_n, self.gpe_V, -2.0, 0.002 * dt_dyn)
                self.gpe_r, self.gpe_r_n = self.gpe_r_n, self.gpe_r
                self.gpe_i, self.gpe_i_n = self.gpe_i_n, self.gpe_i
            if np.any(np.isnan(self.gpe_r)) or np.max(np.abs(self.gpe_r)) > 1e4:
                self.gpe_r[:] = np.exp(-(np.linspace(-2, 2, self.sw) ** 2)).reshape(1, -1)
                self.gpe_i[:] = 0.0
            dens = self.gpe_r ** 2 + self.gpe_i ** 2
            scalar_field = np.power((dens - np.min(dens)) / (np.max(dens) - np.min(dens) + 1e-8), 1.2)

        elif eng == "CH":
            if np.max(self.ch_u) - np.min(self.ch_u) < 0.15:
                self.ch_u += np.random.uniform(-0.8, 0.8, self.ch_u.shape).astype(np.float32)
            for _ in range(8):
                simulacion_cahn_hilliard(self.ch_u, self.ch_next, 0.001 * dt_dyn, 1.0, 1.0 + kick)
                self.ch_u, self.ch_next = self.ch_next, self.ch_u
            scalar_field = np.clip((self.ch_u + 1.0) * 0.5, 0.0, 1.0)

        elif eng == "OK":
            simulacion_ohta_kawasaki(self.ch_u, self.ch_next, 0.05 * dt_dyn, 0.6 + harm * 0.4, 0.12 + kick * 0.06)
            self.ch_u, self.ch_next = self.ch_next, self.ch_u
            scalar_field = np.clip((self.ch_u + 1.0) * 0.5, 0.0, 1.0)

        elif eng == "KDV":
            if kick > 0.45:
                ry = np.random.randint(3, max(4, self.sh - 3))
                rx = np.random.randint(3, max(4, self.sw - 3))
                self.kdv_u[ry - 2:ry + 2, rx - 2:rx + 2] += np.random.uniform(-2.0, 2.0)
            if np.max(np.abs(self.kdv_u)) > 20.0:
                self.kdv_u *= 0.5
            for _ in range(3):
                simulacion_kdv(self.kdv_u, self.kdv_next, 0.05 * dt_dyn, 0.6, 0.2)
                self.kdv_u, self.kdv_next = self.kdv_next, self.kdv_u
            kb = cv2.GaussianBlur(np.nan_to_num(self.kdv_u), (3, 3), 0)
            scalar_field = (kb - np.min(kb)) / (np.max(kb) - np.min(kb) + 1e-6)

        elif eng == "CLIFFORD":
            a = -1.45 + np.sin(t * 0.35) * 0.25 + kick * 0.15
            b = 1.60 + np.cos(t * 0.28) * 0.20 - harm * 0.12
            c = 1.0 + np.sin(t * 0.21) * 0.35
            d = 0.7 + np.cos(t * 0.33) * 0.30
            self.clifford_grid *= 0.72
            iters = 45000 + int(kick * 55000)
            self.clifford_x, self.clifford_y = simulacion_clifford_flame(
                self.clifford_grid, iters, a, b, c, d, self.clifford_x, self.clifford_y
            )
            log_d = np.log1p(self.clifford_grid)
            scalar_field = log_d / (np.max(log_d) + 1e-6)

        elif eng == "LENIA":
            pot = fftconvolve(self.lenia_grid, self.lenia_kernel, mode="same")
            mu = 0.15 + kick * 0.018
            sigma = 0.018 + harm * 0.007
            growth = 2.0 * np.exp(-((pot - mu) ** 2) / (2.0 * sigma * sigma)) - 1.0
            self.lenia_grid = np.clip(self.lenia_grid + 0.12 * growth, 0.0, 1.0).astype(np.float32)
            if frame_idx % 2 == 0:
                self.lenia_grid = np.roll(self.lenia_grid, 1, axis=1)
            mean_act = float(np.mean(self.lenia_grid))
            if mean_act < 0.04 or mean_act > 0.88:
                ry = np.random.randint(20, max(21, self.lenia_h - 20))
                rx = np.random.randint(20, max(21, self.lenia_w - 20))
                self.lenia_grid[ry - 18:ry + 18, rx - 18:rx + 18] = np.random.rand(36, 36).astype(np.float32)
            scalar_field = self.lenia_grid

        elif eng == "LBM":
            scalar_field = self._step_lbm_vectorized(t, kick, harm)

        elif eng == "CHAOS":
            scalar_field = self._step_chaos_aizawa(t, kick, harm)

        elif eng == "IFS":
            num_v = 5 + int(np.clip(harm * 4, 0, 4))
            ang0 = t * 0.12
            s = float(np.clip(0.36 - harm * 0.08, 0.15, 0.47))
            tm = np.zeros((num_v, 6), dtype=np.float32)
            pr = np.ones(num_v, dtype=np.float32) / num_v
            for v in range(num_v):
                ang = ang0 + 2.0 * np.pi * v / num_v
                tm[v] = [s, 0.0, 0.0, s, (1.0 - s) * 4.0 * np.cos(ang), (1.0 - s) * 4.0 * np.sin(ang)]
            self.ifs_grid *= 0.65
            simulacion_ifs(self.ifs_grid, 35000 + int(kick * 45000), tm, pr, cx=self.sw / 6.0, cy=self.sh / 6.0)
            log_i = np.log1p(self.ifs_grid)
            scalar_field = log_i / (np.max(log_i) + 1e-6)

        elif eng == "PROJECTM":
            pm_rgb = self.projectm.generate_frame(max(0.25, kick), max(0.25, harm), max(0.2, cymbals), kick > 0.65)
            frame_bgr = cv2.resize(cv2.cvtColor(pm_rgb, cv2.COLOR_RGB2BGR), (self.w, self.h), interpolation=cv2.INTER_CUBIC)

        elif eng == "CPPN":
            scalar_field = self.cppn.generate_frame(t, harm + kick)

        elif eng == "ALIEN":
            frame_bgr = cv2.resize(self.alien.procesar(harm, kick, cymbals), (self.w, self.h), interpolation=cv2.INTER_CUBIC)

        elif eng == "RELATIVITY":
            frame_bgr = cinema_fx.render_moire_tunnel(t * 0.7, kick, harm, beat_phase, act_idx=act_idx)
            frame_bgr = (frame_bgr.astype(np.float32) * 0.45).astype(np.uint8)
            self.relativity.render(frame_bgr, kick, harm, accent_bgr)

        else:
            frame_bgr = cinema_fx.render_moire_tunnel(t, kick, harm, beat_phase, act_idx=act_idx)

        if frame_bgr is None and scalar_field is not None:
            om = str(optics_mode or "standard").lower()
            if om == "thin_film":
                colored_small = thin_film_iridescence(
                    scalar_field,
                    phase_shift=t * 0.65 + cymbals * 1.2,
                    film_scale=2.3 + harm * 1.2,
                    palette_key=palette_key or "liquid_oil_70s",
                )
            elif palette_key and om in ("curated", "caustics", "quantum_phase"):
                colored_small = apply_curated_palette(scalar_field, palette_key, gamma=1.08)
            else:
                colored_small = self.lut.apply(scalar_field, cmap_name, gamma=1.12)

            frame_bgr = cv2.resize(colored_small, (self.w, self.h), interpolation=cv2.INTER_CUBIC)
            if om == "caustics":
                frame_bgr = snell_caustics_refract(
                    scalar_field, frame_bgr,
                    refract_strength=18.0 + harm * 22.0,
                    caustic_gain=0.65 + kick * 0.4,
                    accent_bgr=accent_bgr,
                )
            elif eng in ("GS", "WAVE", "KS", "CH", "OK", "KDV", "GPE", "CPPN", "LENIA", "LBM") and relief_strength > 0.01:
                frame_bgr = CinemaPostFX.shade_heightfield_3d(
                    scalar_field, frame_bgr, light_angle=t * 0.45 + 0.7, strength=relief_strength
                )

        if kaleido and frame_bgr is not None:
            hh, ww = frame_bgr.shape[:2]
            hh -= hh % 2
            ww -= ww % 2
            seed_q = frame_bgr[: hh // 2, : ww // 2]
            top = np.hstack((seed_q, cv2.flip(seed_q, 1)))
            frame_bgr = np.vstack((top, cv2.flip(top, 0)))

        if cymbals > 0.55:
            boids_layer = np.zeros((self.h, self.w, 3), dtype=np.uint8)
            self.boids.update(boids_layer, kick, cymbals, color_bgr_override=accent_bgr)
            frame_bgr = cv2.addWeighted(frame_bgr, 1.0, boids_layer, 0.35, 0)

        return frame_bgr

    def render_optics_lab(self, eng: str, t: float, kick: float, harm: float, cymbals: float,
                          palette_key: str = None, stems: dict = None) -> np.ndarray:
        """Integra Cosmic Optics Lab v6.2 (src/optics_lab) como motores OPTICS_* del pipeline."""
        from optics_lab.coupled_worlds import create_world
        from optics_lab.optics_engine import OPTICAL_PALETTES

        world_key = OPTICS_LAB_ENGINES[eng]
        if not hasattr(self, "_lab_worlds"):
            self._lab_worlds = {}
        pal = palette_key if palette_key in OPTICAL_PALETTES else None
        cache_key = (world_key, pal)
        world = self._lab_worlds.get(cache_key)
        if world is None:
            world = create_world(world_key, self.w, self.h, seed=int(np.random.randint(0, 10_000)), palette=pal)
            self._lab_worlds[cache_key] = world
        st = stems or {}
        return world.step_and_render(
            t=t,
            drums=float(st.get("drums", kick)),
            bass=float(st.get("bass", harm)),
            vocals=float(st.get("vocals", 0.3)),
            other=float(st.get("other", cymbals)),
            tension=float(st.get("tension", harm)),
        )


# Motores Optics Lab v6.2 -> clave de mundo en optics_lab.coupled_worlds.WORLDS_REGISTRY
OPTICS_LAB_ENGINES = {
    "OPTICS_OIL_SLICK": "oil_slick_lbm_gs",
    "OPTICS_CAUSTICS": "caustics_wave_clifford",
    "OPTICS_QUANTUM_KERR": "quantum_kerr_gpe",
}


# Alias de compatibilidad hacia atrás con V3
PhysicsMultiverseV3 = PhysicsMultiverseV4


def _get_timeline_entry(t_sec: float, preset_cfg: dict, total_dur: float) -> dict:
    timeline = preset_cfg.get("timeline")
    if timeline:
        for item in timeline:
            if float(item["start"]) <= t_sec < float(item["end"]):
                return item
        return timeline[-1]
    p = t_sec / max(total_dur, 1.0)
    act = 0 if p < 0.30 else (1 if p < 0.65 else 2)
    engines = ["MOIRE_TUNNEL", "CLIFFORD", "RELATIVITY"]
    cmaps = ["magma", "winter", "inferno"]
    return {
        "act": act, "engine": engines[act], "cmap": cmaps[act],
        "kaleido": act == 2, "transition": "cross_dissolve", "label": f"Acto {act + 1}",
    }


def _synth_audio_data(duration_sec: float, fps: int) -> dict:
    n = max(1, int(duration_sec * fps))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    bpm = 127.0
    beat_phase = ((t * bpm / 60.0) % 1.0).astype(np.float32)
    sub_kick = np.power(np.maximum(0.0, 1.0 - beat_phase * 3.5), 1.5).astype(np.float32)
    mid_vocal = (0.35 + 0.45 * np.sin(t * 0.9) ** 2).astype(np.float32)
    air_high = (0.2 + 0.5 * np.sin(t * 2.4) ** 4).astype(np.float32)
    return {
        "total_frames": n,
        "duration_sec": duration_sec,
        "drums": sub_kick,
        "bass": np.clip(sub_kick * 0.7 + mid_vocal * 0.3, 0.0, 1.0).astype(np.float32),
        "vocals": mid_vocal,
        "other": air_high,
        "rms_perc": sub_kick,
        "rms_harm": air_high,
        "sub_kick": sub_kick,
        "mid_vocal": mid_vocal,
        "air_high": air_high,
        "beat_phase": beat_phase,
        "beat_impulses": (beat_phase < 0.08).astype(np.float32),
        "cymbals": air_high,
        "dom_note": np.zeros(n, dtype=int),
        "tempo": bpm,
    }


def _invoke_progress_cb(cb, cur: int, tot: int, metrics: dict = None):
    if cb is None:
        return
    try:
        n_params = len(inspect.signature(cb).parameters)
    except Exception:
        n_params = 2
    if n_params >= 3:
        cb(cur, tot, metrics or {})
    else:
        cb(cur, tot)


def render_preview_frame(
    time_sec: float,
    preset_cfg: dict = None,
    sprites_dir: str = None,
    width: int = 1280,
    height: int = 720,
    seed: int = 42,
    relief_3d: float = None,
    moire_scale: float = 1.0,
    grain: float = None,
    enable_symbols: bool = True,
    lyrics_path: str = None,
    lyrics_style: str = "neon_glow",
    lyrics_pos: str = "Abajo",
    lyrics_above_master: bool = False,
    sprite_settings: dict = None,
) -> np.ndarray:
    """Renderiza un solo frame maestro en <1s con física, sprites 2.5D, letras cinéticas y ACES Filmic."""
    cfg = preset_cfg or load_preset_config("chica_lunar_3_actos")
    art_name = cfg.get("art_preset", "chica_lunar_3_actos")
    art = ART_PRESETS.get(art_name, ART_PRESETS["chica_lunar_3_actos"])

    fx = CinemaPostFX(width, height)
    mv = PhysicsMultiverseV4(width, height, sim_scale=2, seed=seed)
    stage = Stage25D(width, height, sprite_settings=sprite_settings)
    if sprites_dir:
        stage.load_directory(sprites_dir)

    lyrics_engine = None
    if lyrics_path and os.path.exists(lyrics_path):
        from audio.motor_lyrics import LyricsEngine
        lyrics_engine = LyricsEngine(
            lyrics_path=lyrics_path, position=lyrics_pos, style=lyrics_style,
            is_reel=(height > width), auto_transcribe=False,
        )

    entry = _get_timeline_entry(time_sec, cfg, 255.0)
    act_num = int(entry["act"])
    act_cfg = art["acts"][act_num % len(art["acts"])]

    kick, harm, vocal, beat_phase = 0.65, 0.58, 0.55, 0.25
    eng_u = str(entry["engine"]).upper()
    steps = 10 if eng_u in ("GS", "WAVE", "KS", "CH", "OK", "KDV", "CLIFFORD", "LENIA", "LBM", "CHAOS") else 1
    rel_val = relief_3d if relief_3d is not None else float(act_cfg.get("relief", 0.62))
    frame = None
    for s in range(steps):
        frame = mv.render_engine(
            engine=eng_u,
            cmap_name=entry["cmap"],
            t=time_sec + s * 0.04,
            frame_idx=s,
            kick=kick,
            harm=harm,
            cymbals=0.42,
            beat_phase=beat_phase,
            act_idx=act_num,
            cinema_fx=fx,
            relief_strength=rel_val,
            kaleido=bool(entry.get("kaleido", False)),
            accent_bgr=act_cfg.get("accent", (240, 120, 255)),
            palette_key=entry.get("palette", cfg.get("palette")),
            optics_mode=entry.get("optics_mode", cfg.get("optics_mode", "standard")),
        )

    if enable_symbols:
        show_tess = bool(entry.get("show_tesseract", False) and cfg.get("enable_climax_tesseract", True))
        frame = fx.render_tangent_lines_and_eclipse(frame, time_sec, act_num, kick, harm, vocal, beat_phase, show_tesseract=show_tess)
    if stage.has_any_sprite():
        frame = stage.render_act(frame, act_num, time_sec, kick, harm, vocal, progress=time_sec / 255.0, act_cfg=act_cfg, instant=True)

    # Letras integradas ANTES del mastering ACES/grano para look cinematográfico 16mm
    if lyrics_engine is not None and not lyrics_above_master:
        frame = lyrics_engine.draw(frame, time_sec, kick=kick, vocal=vocal, energy=harm, style=lyrics_style, act_tint_bgr=act_cfg.get("accent"))

    g_val = grain if grain is not None else float(cfg.get("grain", art.get("grain", 0.06)))
    frame = fx.master_grade(frame, time_sec, kick, harm, beat_phase, act_cfg, grain=g_val, moire_scale=moire_scale)

    if lyrics_engine is not None and lyrics_above_master:
        frame = lyrics_engine.draw(frame, time_sec, kick=kick, vocal=vocal, energy=harm, style=lyrics_style, act_tint_bgr=act_cfg.get("accent"))

    return frame


def render_preview_burst(
    ruta_audio: str,
    output_path: str,
    start_sec: float = 69.0,
    duration_sec: float = 3.0,
    preset_cfg: dict = None,
    sprites_dir: str = None,
    width: int = 854,
    height: int = 480,
    fps: int = 24,
    lyrics_path: str = None,
    lyrics_style: str = "neon_glow",
    lyrics_pos: str = "Abajo",
    lyrics_above_master: bool = False,
    relief_3d: float = None,
    moire_scale: float = 1.0,
    grain: float = None,
    enable_symbols: bool = True,
    sprite_settings: dict = None,
    seed: int = 42,
) -> bool:
    """Genera una ráfaga rápida de 2–4s en MP4 con audio real para validar ritmo, transiciones, sprites y letras."""
    return generar_video_cinema_v3(
        ruta_audio=ruta_audio,
        output_path=output_path,
        preset_cfg=preset_cfg,
        sprites_dir=sprites_dir,
        width=width,
        height=height,
        fps=fps,
        posterize_fps=12,
        start_sec=start_sec,
        duracion=duration_sec,
        seed=seed,
        relief_3d=relief_3d,
        moire_scale=moire_scale,
        grain=grain,
        enable_symbols=enable_symbols,
        use_lyrics=bool(lyrics_path),
        lyrics_path=lyrics_path,
        lyrics_style=lyrics_style,
        lyrics_pos=lyrics_pos,
        lyrics_above_master=lyrics_above_master,
        sprite_settings=sprite_settings,
        crf=20,
    )


def generar_video_cinema_v3(
    ruta_audio: str,
    output_path: str,
    preset_cfg: dict = None,
    sprites_dir: str = None,
    width: int = None,
    height: int = None,
    fps: int = None,
    posterize_fps: int = None,
    start_sec: float = 0.0,
    duracion: float = None,
    seed: int = 42,
    relief_3d: float = None,
    moire_scale: float = 1.0,
    grain: float = None,
    enable_symbols: bool = True,
    use_stems: bool = True,
    auto_stems: bool = True,
    stem_folder: str = None,
    use_lyrics: bool = False,
    auto_align_lyrics: bool = False,
    lyrics_path: str = None,
    lyrics_style: str = "kinetic_word_pop",
    lyrics_pos: str = "Abajo",
    lyrics_above_master: bool = False,
    sprite_settings: dict = None,
    crf: int = 16,
    progress_callback=None,
    mux_audio: bool = True,
    engine_warmup: int = 0,
) -> bool:
    """
    Pipeline maestro V4.0 Ultra Pro en 1 sola pasada FFmpeg (libx264 CRF configurable + AAC 320k).
    Soporta 720p, 1080p, 4K UHD (3840x2160) y Vertical 9:16.
    """
    cfg = preset_cfg or load_preset_config("chica_lunar_3_actos")
    art_name = cfg.get("art_preset", "chica_lunar_3_actos")
    art = ART_PRESETS.get(art_name, ART_PRESETS["chica_lunar_3_actos"])

    W = int(width or cfg.get("width", 1920))
    H = int(height or cfg.get("height", 1080))
    FPS_OUT = int(fps or cfg.get("fps", 24))
    POST_FPS = int(posterize_fps if posterize_fps is not None else cfg.get("posterize_fps", art.get("posterize_fps", 12)))
    GRAIN = float(grain if grain is not None else cfg.get("grain", art.get("grain", 0.07)))
    CROSSFADE = int(cfg.get("crossfade_frames", 14))

    # 1. Análisis de Audio V5 con Separación Automática en 4 Stems (Demucs + Caché)
    if ruta_audio and os.path.exists(ruta_audio):
        from audio.audio_analyzer import analizar_audio_v5
        audio_data = analizar_audio_v5(
            ruta_audio,
            FPS_OUT,
            duracion=None,
            auto_stems=bool(use_stems or auto_stems),
            stem_folder=stem_folder,
        )
        if not audio_data:
            return False
        print(f"[Audio V5] Modo={audio_data.get('stem_mode', 'spectral')} | BPM={audio_data.get('tempo', 0):.1f}")
    else:
        audio_data = _synth_audio_data(duracion or 15.0, FPS_OUT)

    total_song_frames = int(audio_data["total_frames"])
    total_song_dur = float(total_song_frames) / float(FPS_OUT)

    start_frame = max(0, int(start_sec * FPS_OUT))
    if duracion is not None and duracion > 0:
        end_frame = min(total_song_frames, start_frame + int(duracion * FPS_OUT))
    else:
        end_frame = total_song_frames

    if end_frame <= start_frame:
        print("Error: rango de tiempo inválido.")
        return False

    # 2. Inicializar motores V4
    sim_scale = 2 if W <= 1280 else (3 if W <= 1920 else 6)
    fx = CinemaPostFX(W, H)
    mv = PhysicsMultiverseV4(W, H, sim_scale=sim_scale, seed=seed)
    stage = Stage25D(W, H, sprite_settings=sprite_settings)
    loaded_sprites = stage.load_directory(sprites_dir) if sprites_dir else []
    if loaded_sprites:
        print(f"[Stage25D V4] Sprites cargados: {loaded_sprites}")

    lyrics_engine = None
    if use_lyrics or auto_align_lyrics or (lyrics_path and os.path.exists(lyrics_path)):
        try:
            from audio.motor_lyrics import LyricsEngine
            vocals_wav = audio_data.get("vocals_wav")
            lyrics_engine = LyricsEngine(
                audio_path=ruta_audio,
                lyrics_path=lyrics_path,
                vocals_stem_path=vocals_wav,
                max_duration=duracion,
                position=lyrics_pos,
                style=lyrics_style,
                is_reel=(H > W),
                auto_transcribe=bool(use_lyrics and not lyrics_path),
                auto_align=bool(auto_align_lyrics),
            )
            if not lyrics_engine.segments:
                lyrics_engine = None
        except Exception as e:
            print(f"[Lyrics V5] Aviso: {e}")

    # 3. Renderizado Single-Pass con Transiciones Reales y Telemetría
    hold_step = max(1, int(round(FPS_OUT / POST_FPS))) if (POST_FPS > 0 and POST_FPS < FPS_OUT) else 1
    render_dur = (end_frame - start_frame) / float(FPS_OUT)

    # V6.2 Event Director: si el preset trae "events", los fenomenos superpuestos
    # (eclipse, lineas tangentes, hipercubo, imagen del personaje) solo aparecen en sus ventanas.
    sched_events = cfg.get("events")
    event_driven = sched_events is not None
    tension_frames = None
    try:
        from core.event_director import compute_song_curves, event_alpha
        tension_frames = compute_song_curves(audio_data, FPS_OUT)["tension_frames"]
    except Exception as e_ev:
        print(f"[EventDirector] Aviso: {e_ev}")
        event_alpha = None
    if event_driven:
        print(f"[EventDirector V6.2] {len(cfg.get('timeline', []))} escenas | {len(sched_events)} fenomenos programados")

    prev_engine = None
    prev_act = None
    prev_act_cfg = None
    transition_buf = None
    trans_total = 0
    trans_left = 0
    trans_mode = "cross_dissolve"
    cached_frame = None

    print(f"=== Cosmic Generator V4.0 Ultra Pro | {W}x{H} @ {FPS_OUT}fps (cadencia {POST_FPS or FPS_OUT}fps) | Preset: {art_name} ===")
    print(f"    Tramo: {start_sec:.1f}s -> {start_sec + render_dur:.1f}s ({end_frame - start_frame} frames) | CRF={crf} -> {output_path}")

    t_wall_start = time.time()
    span = end_frame - start_frame

    with FFmpegPipeWriter(
        output_path=output_path,
        width=W,
        height=H,
        fps=FPS_OUT,
        audio_path=ruta_audio if (mux_audio and ruta_audio and os.path.exists(ruta_audio)) else None,
        audio_start_sec=start_sec,
        duration_sec=render_dur,
        crf=crf,
        preset="medium",
    ) as writer:
        for step_idx, i in enumerate(tqdm(range(start_frame, end_frame), desc="Render V4 Ultra Pro")):
            t_sec = i / float(FPS_OUT)
            progress = i / float(max(total_song_frames, 1))

            if hold_step > 1 and (step_idx % hold_step != 0) and cached_frame is not None:
                writer.write(cached_frame)
                continue

            # Routing V5 Multi-Instrumento:
            # drums -> impactos, fisheye, aberración, squash & stretch
            # bass  -> deformación líquida, Moiré, pulso del Eclipse
            # vocals -> letras cinéticas, halación y ecos fantasmales
            # other -> modulación cromática, Tesseract y partículas/boids
            drums = float(audio_data["drums"][i]) if ("drums" in audio_data and i < len(audio_data["drums"])) else (float(audio_data["sub_kick"][i]) if i < len(audio_data["sub_kick"]) else 0.0)
            bass = float(audio_data["bass"][i]) if ("bass" in audio_data and i < len(audio_data["bass"])) else drums * 0.7
            vocal = float(audio_data["vocals"][i]) if ("vocals" in audio_data and i < len(audio_data["vocals"])) else (float(audio_data["mid_vocal"][i]) if i < len(audio_data["mid_vocal"]) else 0.0)
            other = float(audio_data["other"][i]) if ("other" in audio_data and i < len(audio_data["other"])) else (float(audio_data["rms_harm"][i]) if i < len(audio_data["rms_harm"]) else 0.0)
            kick = drums
            harm = max(bass * 0.55 + other * 0.45, 0.0)
            cymbals = max(other, float(audio_data["air_high"][i]) if i < len(audio_data["air_high"]) else 0.0)
            beat_phase = float(audio_data["beat_phase"][i]) if i < len(audio_data["beat_phase"]) else 0.0

            entry = _get_timeline_entry(t_sec, cfg, total_song_dur)
            act_num = int(entry.get("act", 0))
            target_act_cfg = art["acts"][act_num % len(art["acts"])]
            engine = str(entry["engine"]).upper()
            cmap_name = entry.get("cmap", "magma")
            requested_trans = str(entry.get("transition", "cross_dissolve"))
            tension_val = float(tension_frames[i]) if (tension_frames is not None and i < len(tension_frames)) else harm

            # Disparar transición real al cambiar de motor o acto
            if prev_engine is not None and (engine != prev_engine or act_num != prev_act):
                if requested_trans == "cut":
                    trans_left = 0
                    fx.feedback_buf *= 0.0
                elif cached_frame is not None:
                    transition_buf = cached_frame.copy()
                    trans_mode = requested_trans
                    trans_total = max(4, CROSSFADE if trans_mode != "beat_flash" else max(6, CROSSFADE // 2))
                    trans_left = trans_total
                    if act_num != prev_act:
                        fx.feedback_buf *= 0.25

            # Morphing suave de paleta si la transición es palette_morph
            if trans_left > 0 and trans_mode == "palette_morph" and prev_act_cfg is not None:
                p_morph = 1.0 - (trans_left / float(max(trans_total, 1)))
                active_act_cfg = lerp_act_config(prev_act_cfg, target_act_cfg, p_morph)
            else:
                active_act_cfg = target_act_cfg

            rel_val = relief_3d if relief_3d is not None else float(active_act_cfg.get("relief", 0.62))
            frame = mv.render_engine(
                engine=engine,
                cmap_name=cmap_name,
                t=t_sec,
                frame_idx=i,
                kick=kick,
                harm=harm,
                cymbals=cymbals,
                beat_phase=beat_phase,
                act_idx=act_num,
                cinema_fx=fx,
                relief_strength=rel_val,
                kaleido=bool(entry.get("kaleido", False)),
                accent_bgr=active_act_cfg.get("accent", (240, 120, 255)),
                palette_key=entry.get("palette", cfg.get("palette")),
                optics_mode=entry.get("optics_mode", cfg.get("optics_mode", "standard")),
                stems={"drums": drums, "bass": bass, "vocals": vocal, "other": other, "tension": tension_val},
            )

            is_optics_lab = engine in OPTICS_LAB_ENGINES
            if is_optics_lab:
                frame = fx.smooth_hdr_feedback(frame, decay=0.10 + harm * 0.06, zoom=1.002 + kick * 0.004)
            else:
                frame = fx.smooth_hdr_feedback(frame, decay=0.26 + harm * 0.16, zoom=1.004 + kick * 0.008)

            if enable_symbols:
                if event_driven and event_alpha is not None:
                    sym_ev, sym_a = event_alpha(sched_events, t_sec, kinds={"eclipse", "tangent_lines", "eclipse_ring", "tesseract"})
                    if sym_ev is not None and sym_a > 0.01:
                        sym_act = int(sym_ev.get("style_act", act_num))
                        show_tess = sym_ev["type"] == "tesseract"
                        sym_frame = fx.render_tangent_lines_and_eclipse(
                            frame, t_sec, sym_act, kick, harm, vocal, beat_phase, show_tesseract=show_tess
                        )
                        frame = cv2.addWeighted(frame, 1.0 - sym_a, sym_frame, sym_a, 0)
                else:
                    show_tess = bool(entry.get("show_tesseract", False) and cfg.get("enable_climax_tesseract", True))
                    frame = fx.render_tangent_lines_and_eclipse(frame, t_sec, act_num, kick, harm, vocal, beat_phase, show_tesseract=show_tess)

            if stage.has_any_sprite():
                if event_driven and event_alpha is not None:
                    sp_ev, sp_a = event_alpha(sched_events, t_sec, kinds={"sprite"})
                    if sp_ev is not None and sp_a > 0.01:
                        sp_frame = stage.render_act(
                            frame, act_num, t_sec, kick, harm, vocal,
                            progress=progress, act_cfg=active_act_cfg,
                        )
                        frame = cv2.addWeighted(frame, 1.0 - sp_a, sp_frame, sp_a, 0)
                else:
                    frame = stage.render_act(
                        frame, act_num, t_sec, kick, harm, vocal,
                        progress=progress, act_cfg=active_act_cfg,
                    )

            # Letras cinéticas ANTES del mastering (se funden orgánicamente con ACES + halación + grano 16mm)
            if lyrics_engine is not None and not lyrics_above_master:
                frame = lyrics_engine.draw(
                    frame, t_sec, kick=drums, bass=bass, vocal=vocal, other=other, energy=harm,
                    scale_mod=1.0 + vocal * 0.12, style=lyrics_style,
                    act_tint_bgr=active_act_cfg.get("accent"),
                )

            frame = fx.master_grade(
                frame,
                t=t_sec,
                kick=kick,
                harm=harm,
                beat_phase=beat_phase,
                act_cfg=active_act_cfg,
                grain=GRAIN * (0.45 if is_optics_lab else 1.0),
                moire_scale=0.0 if is_optics_lab else moire_scale,
            )

            # Letras cinéticas DESPUÉS del mastering (si el usuario las quiere ultra limpias encima de todo)
            if lyrics_engine is not None and lyrics_above_master:
                frame = lyrics_engine.draw(
                    frame, t_sec, kick=drums, bass=bass, vocal=vocal, other=other, energy=harm,
                    scale_mod=1.0 + vocal * 0.12, style=lyrics_style,
                    act_tint_bgr=active_act_cfg.get("accent"),
                )

            # Aplicar transición real entre escenas/actos
            if trans_left > 0 and transition_buf is not None:
                p_tr = 1.0 - (trans_left / float(max(trans_total, 1)))
                frame = TransitionEngine.blend(
                    transition_buf, frame, p_tr,
                    mode=trans_mode, kick=kick,
                    accent_bgr=active_act_cfg.get("accent", (240, 120, 255)),
                )
                trans_left -= 1

            cached_frame = frame
            prev_engine = engine
            prev_act = act_num
            prev_act_cfg = target_act_cfg
            writer.write(frame)

            # Telemetría en tiempo real para monitor Streamlit sin saturar la UI
            if progress_callback and (step_idx % max(2, hold_step * 2) == 0 or step_idx == span - 1):
                elapsed_w = max(1e-3, time.time() - t_wall_start)
                rfps = (step_idx + 1) / elapsed_w
                eta_s = max(0.0, (span - step_idx - 1) / max(rfps, 1e-3))
                thumb_rgb = None
                if step_idx % max(12, FPS_OUT) == 0:
                    th = cv2.resize(frame, (480, max(120, int(480 * H / max(W, 1)))), interpolation=cv2.INTER_AREA)
                    thumb_rgb = cv2.cvtColor(th, cv2.COLOR_BGR2RGB)
                _invoke_progress_cb(progress_callback, step_idx + 1, span, {
                    "fps": rfps,
                    "eta_sec": eta_s,
                    "engine": engine,
                    "act": act_num + 1,
                    "time_sec": t_sec,
                    "preview_rgb": thumb_rgb,
                })

    _invoke_progress_cb(progress_callback, span, span, {"fps": span / max(1e-3, time.time() - t_wall_start), "eta_sec": 0.0, "done": True})
    print(f"OK -> Videoclip V4.0 Ultra Pro finalizado: {output_path}")
    return True


generar_video_cinema_v4 = generar_video_cinema_v3
generar_video_cinema_v5 = generar_video_cinema_v3
generar_video_cinema_v6 = generar_video_cinema_v3


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cosmic Generator V4.0 Ultra Pro — Motor Cinematográfico Unificado")
    parser.add_argument("audio", nargs="?", default=None, help="Ruta al archivo de audio (.flac/.wav/.mp3)")
    parser.add_argument("--output", default="RENDERS/Chica_Lunar_V4_UltraPro.mp4", help="Ruta del video final MP4")
    parser.add_argument("--preset", default="presets_json/universal_synesthetic_v6.json", help="Ruta JSON o nombre de ART_PRESET")
    parser.add_argument("--auto-direct", action="store_true", help="Activa el Cerebro Sinestesico V6 para componer la partitura automaticamente desde el audio")
    parser.add_argument("--event-direct", action="store_true", help="Activa Event Director V6.2 (escenas variadas + fenomenos programados sin solapamiento + Optics Lab)")
    parser.add_argument("--sprites-dir", default="assets/chica_lunar", help="Carpeta con PNGs recortados de personajes")
    parser.add_argument("--width", type=int, default=None)
    parser.add_argument("--height", type=int, default=None)
    parser.add_argument("--fps", type=int, default=None)
    parser.add_argument("--posterize-fps", type=int, default=None, help="Cadencia indie 2D (ej. 12; 0=fluido)")
    parser.add_argument("--start-sec", type=float, default=0.0)
    parser.add_argument("--duration", type=float, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--relief", type=float, default=None)
    parser.add_argument("--moire-scale", type=float, default=1.0)
    parser.add_argument("--grain", type=float, default=None)
    parser.add_argument("--no-symbols", action="store_true")
    parser.add_argument("--stems", action="store_true")
    parser.add_argument("--auto-stems", action="store_true", help="Separa y cachea automáticamente 4 stems Demucs/DSP")
    parser.add_argument("--auto-align-lyrics", action="store_true", help="Alinea automáticamente las letras al stem vocal con Whisper/DSP")
    parser.add_argument("--stem-folder", default=None)
    parser.add_argument("--lyrics", action="store_true")
    parser.add_argument("--lyrics-file", default=None, help="Archivo .lrc / .srt / .json / .txt de letras")
    parser.add_argument("--lyrics-style", default="kinetic_word_pop", help="kinetic_word_pop|syllable_pulse|spatial_orbit_3d|liquid_acid_v5|neon_glow|glitch_rgb|typewriter_progressive|elastic_bounce")
    parser.add_argument("--lyrics-pos", default="Abajo", help="Abajo|Centro|Arriba")
    parser.add_argument("--lyrics-above-master", action="store_true")
    parser.add_argument("--crf", type=int, default=16)
    parser.add_argument("--preview-time", type=float, default=None, help="Renderiza solo 1 frame PNG en este segundo")
    parser.add_argument("--preview-out", default="temp/preview_v4.png")
    parser.add_argument("--burst-sec", type=float, default=None, help="Renderiza ráfaga rápida de N segundos desde --start-sec")
    args = parser.parse_args()

    cfg = load_preset_config(args.preset)
    if args.event_direct and args.audio and os.path.exists(args.audio):
        from audio.audio_analyzer import analizar_audio_v5
        from core.event_director import build_event_schedule, summarize_schedule
        _ad = analizar_audio_v5(args.audio, args.fps or 24, auto_stems=True)
        if _ad:
            _lsegs = None
            if args.lyrics_file and os.path.exists(args.lyrics_file):
                try:
                    from audio.motor_lyrics import LyricsEngine
                    _lsegs = LyricsEngine(lyrics_path=args.lyrics_file).segments
                except Exception:
                    _lsegs = None
            cfg = build_event_schedule(
                _ad, fps=args.fps or 24, seed=args.seed, lyrics_segments=_lsegs,
                song_title=os.path.splitext(os.path.basename(args.audio))[0],
            )
            print(summarize_schedule(cfg))
    elif args.auto_direct and args.audio and os.path.exists(args.audio):
        from audio.audio_analyzer import analizar_audio_v5
        from core.synesthetic_brain import compose_synesthetic_score
        _ad = analizar_audio_v5(args.audio, args.fps or 24, auto_stems=True)
        if _ad:
            cfg = compose_synesthetic_score(_ad, song_title=os.path.splitext(os.path.basename(args.audio))[0], fps=args.fps or 24)
            print(f"[AutoDirector V6] Ecosistema elegido: {cfg['name']} ({len(cfg['timeline'])} secciones)")
    if args.preview_time is not None:
        os.makedirs(os.path.dirname(os.path.abspath(args.preview_out)), exist_ok=True)
        img = render_preview_frame(
            time_sec=args.preview_time,
            preset_cfg=cfg,
            sprites_dir=args.sprites_dir,
            width=args.width or 1280,
            height=args.height or 720,
            seed=args.seed,
            relief_3d=args.relief,
            moire_scale=args.moire_scale,
            grain=args.grain,
            enable_symbols=not args.no_symbols,
            lyrics_path=args.lyrics_file,
            lyrics_style=args.lyrics_style,
            lyrics_pos=args.lyrics_pos,
            lyrics_above_master=args.lyrics_above_master,
        )
        cv2.imwrite(args.preview_out, img)
        print(f"OK -> Preview V4 1-frame guardado en: {args.preview_out}")
    elif args.burst_sec is not None:
        render_preview_burst(
            ruta_audio=args.audio,
            output_path=args.output,
            start_sec=args.start_sec,
            duration_sec=args.burst_sec,
            preset_cfg=cfg,
            sprites_dir=args.sprites_dir,
            width=args.width or 854,
            height=args.height or 480,
            fps=args.fps or 24,
            lyrics_path=args.lyrics_file,
            lyrics_style=args.lyrics_style,
            lyrics_pos=args.lyrics_pos,
            lyrics_above_master=args.lyrics_above_master,
            relief_3d=args.relief,
            moire_scale=args.moire_scale,
            grain=args.grain,
            enable_symbols=not args.no_symbols,
            seed=args.seed,
        )
    else:
        generar_video_cinema_v3(
            ruta_audio=args.audio,
            output_path=args.output,
            preset_cfg=cfg,
            sprites_dir=args.sprites_dir,
            width=args.width,
            height=args.height,
            fps=args.fps,
            posterize_fps=args.posterize_fps,
            start_sec=args.start_sec,
            duracion=args.duration,
            seed=args.seed,
            relief_3d=args.relief,
            moire_scale=args.moire_scale,
            grain=args.grain,
            enable_symbols=not args.no_symbols,
            use_stems=args.stems,
            auto_stems=args.auto_stems,
            auto_align_lyrics=args.auto_align_lyrics,
            stem_folder=args.stem_folder,
            use_lyrics=args.lyrics,
            lyrics_path=args.lyrics_file,
            lyrics_style=args.lyrics_style,
            lyrics_pos=args.lyrics_pos,
            lyrics_above_master=args.lyrics_above_master,
            crf=args.crf,
        )
