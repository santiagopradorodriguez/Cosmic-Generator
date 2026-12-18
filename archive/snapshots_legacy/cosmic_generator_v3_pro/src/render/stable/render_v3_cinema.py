# (C) Rebeldía Cósmica | Creado por Santiago Prado
# Cosmic Generator V3.0 Pro — Motor Cinematográfico Unificado (Física 3D Phong + Moiré + 2.5D + ACES Filmic)

import argparse
import json
import os
import sys
import cv2
import numpy as np
from tqdm import tqdm

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from core.cinema_postfx import ART_PRESETS, CinemaPostFX, ColormapLUTCache
from core.config import CHICA_LUNAR_PRESET, NOTE_PALETTE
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
    """Carga un preset desde archivo JSON o devuelve CHICA_LUNAR_PRESET / preset de arte."""
    if preset_path_or_name and os.path.exists(preset_path_or_name):
        with open(preset_path_or_name, "r", encoding="utf-8") as f:
            return json.load(f)
    if preset_path_or_name in ART_PRESETS:
        cfg = dict(CHICA_LUNAR_PRESET)
        cfg["art_preset"] = preset_path_or_name
        cfg["posterize_fps"] = ART_PRESETS[preset_path_or_name].get("posterize_fps", 12)
        cfg["grain"] = ART_PRESETS[preset_path_or_name].get("grain", 0.06)
        return cfg
    return dict(CHICA_LUNAR_PRESET)


class PhysicsMultiverseV3:
    """Encapsula todos los buffers de simulación física con homeostasis y relieve 3D."""

    def __init__(self, width: int, height: int, sim_scale: int = 2, seed: int = 42):
        self.w = int(width)
        self.h = int(height)
        self.sw = max(160, self.w // sim_scale)
        self.sh = max(90, self.h // sim_scale)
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

        # 7. Clifford Flame Fractal (REAL)
        self.clifford_grid = np.zeros((self.sh, self.sw), dtype=np.float32)
        self.clifford_x = 0.1
        self.clifford_y = 0.1

        # 8. IFS Sacred Geometry
        self.ifs_grid = np.zeros((self.sh, self.sw), dtype=np.float32)

        # 9. CPPN, Alien, Relativity, Swarms
        self.cppn = CPPNEngine(max(120, self.w // 4), max(68, self.h // 4), hidden_size=24, num_layers=4, seed=seed)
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
    ) -> np.ndarray:
        dt_dyn = 1.0 / (1.0 + kick * 1.4)
        scalar_field = None
        frame_bgr = None

        if engine == "MOIRE_TUNNEL":
            frame_bgr = cinema_fx.render_moire_tunnel(t, kick, harm, beat_phase, act_idx=act_idx)

        elif engine == "GS":
            f = 0.052 + harm * 0.012
            k = 0.062 - kick * 0.004
            if np.mean(self.V) < 0.01 or np.mean(self.V) > 0.92:
                self._seed_gs()
            for _ in range(6):
                simulacion_gray_scott(self.U, self.V, self.U_next, self.V_next, 0.16, 0.08, f, k, 1.0 * dt_dyn)
                self.U, self.U_next = self.U_next, self.U
                self.V, self.V_next = self.V_next, self.V
            scalar_field = self.V / (np.max(self.V) + 1e-6)

        elif engine == "WAVE":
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

        elif engine == "KS":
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

        elif engine == "GPE":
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

        elif engine == "CH":
            if np.max(self.ch_u) - np.min(self.ch_u) < 0.15:
                self.ch_u += np.random.uniform(-0.8, 0.8, self.ch_u.shape).astype(np.float32)
            for _ in range(8):
                simulacion_cahn_hilliard(self.ch_u, self.ch_next, 0.001 * dt_dyn, 1.0, 1.0 + kick)
                self.ch_u, self.ch_next = self.ch_next, self.ch_u
            scalar_field = np.clip((self.ch_u + 1.0) * 0.5, 0.0, 1.0)

        elif engine == "OK":
            simulacion_ohta_kawasaki(self.ch_u, self.ch_next, 0.05 * dt_dyn, 0.6 + harm * 0.4, 0.12 + kick * 0.06)
            self.ch_u, self.ch_next = self.ch_next, self.ch_u
            scalar_field = np.clip((self.ch_u + 1.0) * 0.5, 0.0, 1.0)

        elif engine == "KDV":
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

        elif engine == "CLIFFORD":
            # Atractor Caótico de Clifford REAL (Flame Fractal)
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

        elif engine == "ifs":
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

        elif engine == "CPPN":
            scalar_field = self.cppn.generate_frame(t, harm + kick)

        elif engine == "ALIEN":
            frame_bgr = cv2.resize(self.alien.procesar(harm, kick, cymbals), (self.w, self.h), interpolation=cv2.INTER_CUBIC)

        elif engine == "RELATIVITY":
            # Fondo de moiré oscuro + agujero negro gravitacional de Schwarzschild/Kerr
            frame_bgr = cinema_fx.render_moire_tunnel(t * 0.7, kick, harm, beat_phase, act_idx=act_idx)
            frame_bgr = (frame_bgr.astype(np.float32) * 0.45).astype(np.uint8)
            self.relativity.render(frame_bgr, kick, harm, accent_bgr)

        else:
            frame_bgr = cinema_fx.render_moire_tunnel(t, kick, harm, beat_phase, act_idx=act_idx)

        # Colorear campos escalares con LUT BGR (sin bug RGB/BGR) + Relieve 3D Phong
        if frame_bgr is None and scalar_field is not None:
            colored_small = self.lut.apply(scalar_field, cmap_name, gamma=1.12)
            frame_bgr = cv2.resize(colored_small, (self.w, self.h), interpolation=cv2.INTER_CUBIC)
            if engine in ("GS", "WAVE", "KS", "CH", "OK", "KDV", "GPE", "CPPN") and relief_strength > 0.01:
                frame_bgr = CinemaPostFX.shade_heightfield_3d(
                    scalar_field, frame_bgr, light_angle=t * 0.45 + 0.7, strength=relief_strength
                )

        # Caleidoscopio simétrico limpio opcional
        if kaleido and frame_bgr is not None:
            hh, ww = frame_bgr.shape[:2]
            hh -= hh % 2
            ww -= ww % 2
            seed_q = frame_bgr[: hh // 2, : ww // 2]
            top = np.hstack((seed_q, cv2.flip(seed_q, 1)))
            frame_bgr = np.vstack((top, cv2.flip(top, 0)))

        # Boids sutiles en picos altos de platos/energía
        if cymbals > 0.55:
            boids_layer = np.zeros((self.h, self.w, 3), dtype=np.uint8)
            self.boids.update(boids_layer, kick, cymbals, color_bgr_override=accent_bgr)
            frame_bgr = cv2.addWeighted(frame_bgr, 1.0, boids_layer, 0.35, 0)

        return frame_bgr


def _get_timeline_entry(t_sec: float, preset_cfg: dict, total_dur: float) -> dict:
    timeline = preset_cfg.get("timeline")
    if timeline:
        for item in timeline:
            if item["start"] <= t_sec < item["end"]:
                return item
        return timeline[-1]
    # Fallback genérico 3 actos por porcentaje
    p = t_sec / max(total_dur, 1.0)
    act = 0 if p < 0.30 else (1 if p < 0.65 else 2)
    engines = ["MOIRE_TUNNEL", "CLIFFORD", "RELATIVITY"]
    cmaps = ["magma", "winter", "inferno"]
    return {"act": act, "engine": engines[act], "cmap": cmaps[act], "kaleido": act == 2, "label": f"Acto {act + 1}"}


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
        "rms_perc": sub_kick,
        "rms_harm": mid_vocal,
        "sub_kick": sub_kick,
        "mid_vocal": mid_vocal,
        "air_high": air_high,
        "beat_phase": beat_phase,
        "beat_impulses": (beat_phase < 0.08).astype(np.float32),
        "cymbals": air_high,
        "dom_note": np.zeros(n, dtype=int),
        "tempo": bpm,
    }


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
) -> np.ndarray:
    """Renderiza un solo frame maestro en <1 segundo para previsualizar estilo y personajes."""
    cfg = preset_cfg or load_preset_config("chica_lunar_3_actos")
    art_name = cfg.get("art_preset", "chica_lunar_3_actos")
    art = ART_PRESETS.get(art_name, ART_PRESETS["chica_lunar_3_actos"])

    fx = CinemaPostFX(width, height)
    mv = PhysicsMultiverseV3(width, height, sim_scale=2, seed=seed)
    stage = Stage25D(width, height)
    if sprites_dir:
        stage.load_directory(sprites_dir)

    entry = _get_timeline_entry(time_sec, cfg, 255.0)
    act_idx = int(entry["act"]) % len(art["acts"])
    act_cfg = art["acts"][act_idx]

    # Calentar física brevemente si es simulación iterativa
    kick, harm, vocal, beat_phase = 0.65, 0.58, 0.52, 0.25
    steps = 12 if entry["engine"] in ("GS", "WAVE", "KS", "CH", "OK", "KDV", "CLIFFORD") else 1
    rel_val = relief_3d if relief_3d is not None else float(act_cfg.get("relief", 0.60))
    frame = None
    for s in range(steps):
        frame = mv.render_engine(
            engine=entry["engine"],
            cmap_name=entry["cmap"],
            t=time_sec + s * 0.04,
            frame_idx=s,
            kick=kick,
            harm=harm,
            cymbals=0.4,
            beat_phase=beat_phase,
            act_idx=int(entry["act"]),
            cinema_fx=fx,
            relief_strength=rel_val,
            kaleido=bool(entry.get("kaleido", False)),
            accent_bgr=act_cfg.get("accent", (240, 120, 255)),
        )

    if enable_symbols:
        frame = fx.render_tangent_lines_and_eclipse(frame, time_sec, int(entry["act"]), kick, harm, vocal, beat_phase)
    if stage.has_any_sprite():
        frame = stage.render_act(frame, int(entry["act"]), time_sec, kick, harm, vocal, progress=time_sec / 255.0)

    g_val = grain if grain is not None else float(cfg.get("grain", art.get("grain", 0.06)))
    return fx.master_grade(frame, time_sec, kick, harm, beat_phase, act_cfg, grain=g_val, moire_scale=moire_scale)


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
    use_stems: bool = False,
    stem_folder: str = None,
    use_lyrics: bool = False,
    lyrics_pos: str = "Abajo",
    crf: int = 16,
    progress_callback=None,
) -> bool:
    """
    Pipeline maestro V3.0 Pro en 1 sola pasada FFmpeg (H.264 CRF 16 + AAC 320k).
    """
    cfg = preset_cfg or load_preset_config("chica_lunar_3_actos")
    art_name = cfg.get("art_preset", "chica_lunar_3_actos")
    art = ART_PRESETS.get(art_name, ART_PRESETS["chica_lunar_3_actos"])

    W = int(width or cfg.get("width", 1920))
    H = int(height or cfg.get("height", 1080))
    FPS_OUT = int(fps or cfg.get("fps", 24))
    POST_FPS = int(posterize_fps if posterize_fps is not None else cfg.get("posterize_fps", art.get("posterize_fps", 12)))
    GRAIN = float(grain if grain is not None else cfg.get("grain", art.get("grain", 0.07)))
    CROSSFADE = int(cfg.get("crossfade_frames", 10))

    # 1. Análisis de Audio
    if ruta_audio and os.path.exists(ruta_audio):
        if use_stems and stem_folder and os.path.exists(stem_folder):
            from audio.audio_analyzer import analizar_stems
            audio_data = analizar_stems(stem_folder, FPS_OUT, duracion=None)
        else:
            from audio.audio_analyzer import analizar_audio
            audio_data = analizar_audio(ruta_audio, FPS_OUT, duracion=None)
        if not audio_data:
            return False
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

    # 2. Inicializar motores V3
    sim_scale = 2 if W <= 1280 else 3
    fx = CinemaPostFX(W, H)
    mv = PhysicsMultiverseV3(W, H, sim_scale=sim_scale, seed=seed)
    stage = Stage25D(W, H)
    loaded_sprites = stage.load_directory(sprites_dir) if sprites_dir else []
    if loaded_sprites:
        print(f"[Stage25D] Sprites cargados: {loaded_sprites}")

    lyrics_engine = None
    if use_lyrics and ruta_audio and os.path.exists(ruta_audio):
        try:
            from audio.motor_lyrics import LyricsEngine
            lyrics_engine = LyricsEngine(ruta_audio, max_duration=duracion, position=lyrics_pos, is_reel=(H > W))
        except Exception as e:
            print(f"[Lyrics] Aviso: {e}")

    # 3. Renderizado Single-Pass con FFmpegPipeWriter
    hold_step = max(1, int(round(FPS_OUT / POST_FPS))) if (POST_FPS > 0 and POST_FPS < FPS_OUT) else 1
    render_dur = (end_frame - start_frame) / float(FPS_OUT)

    prev_engine = None
    prev_act = None
    transition_buf = None
    trans_countdown = 0
    cached_frame = None

    print(f"=== Cosmic Generator V3.0 Pro | {W}x{H} @ {FPS_OUT}fps (cadencia {POST_FPS or FPS_OUT}fps) | Preset: {art_name} ===")
    print(f"    Tramo: {start_sec:.1f}s -> {start_sec + render_dur:.1f}s ({end_frame - start_frame} frames) -> {output_path}")

    with FFmpegPipeWriter(
        output_path=output_path,
        width=W,
        height=H,
        fps=FPS_OUT,
        audio_path=ruta_audio if (ruta_audio and os.path.exists(ruta_audio)) else None,
        audio_start_sec=start_sec,
        duration_sec=render_dur,
        crf=crf,
        preset="medium",
    ) as writer:
        span = end_frame - start_frame
        for step_idx, i in enumerate(tqdm(range(start_frame, end_frame), desc="Render V3 Cinema Pro")):
            if progress_callback and step_idx % 2 == 0:
                progress_callback(step_idx, span)

            t_sec = i / float(FPS_OUT)
            progress = i / float(max(total_song_frames, 1))

            # Cadencia indie 12fps: reutilizar frame en pasos intermedios para look animación 2D real
            if hold_step > 1 and (step_idx % hold_step != 0) and cached_frame is not None:
                writer.write(cached_frame)
                continue

            kick = float(audio_data["sub_kick"][i]) if i < len(audio_data["sub_kick"]) else 0.0
            harm = float(audio_data["rms_harm"][i]) if i < len(audio_data["rms_harm"]) else 0.0
            vocal = float(audio_data["mid_vocal"][i]) if i < len(audio_data["mid_vocal"]) else harm
            cymbals = float(audio_data["air_high"][i]) if i < len(audio_data["air_high"]) else 0.0
            beat_phase = float(audio_data["beat_phase"][i]) if i < len(audio_data["beat_phase"]) else 0.0

            entry = _get_timeline_entry(t_sec, cfg, total_song_dur)
            act_num = int(entry["act"])
            act_cfg = art["acts"][act_num % len(art["acts"])]
            engine = entry["engine"]
            cmap_name = entry["cmap"]

            # Detectar cambio de motor o de acto
            if prev_engine is not None and (engine != prev_engine or act_num != prev_act):
                if act_num != prev_act:
                    # Cambio de Acto cromático (ej. 1:11 o 2:38): flash limpio de corte duro
                    trans_countdown = 0
                    fx.feedback_buf *= 0.0
                elif cached_frame is not None and CROSSFADE > 0:
                    transition_buf = cached_frame.copy()
                    trans_countdown = CROSSFADE

            rel_val = relief_3d if relief_3d is not None else float(act_cfg.get("relief", 0.60))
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
                accent_bgr=act_cfg.get("accent", (240, 120, 255)),
            )

            # Feedback HDR sutil (solo en física, antes de los personajes para que los sprites queden nítidos)
            frame = fx.smooth_hdr_feedback(frame, decay=0.28 + harm * 0.18, zoom=1.004 + kick * 0.008)

            # Capa simbólica de Chica Lunar (Orbe / Líneas Tangentes / Eclipse + Hipercubo)
            if enable_symbols:
                frame = fx.render_tangent_lines_and_eclipse(frame, t_sec, act_num, kick, harm, vocal, beat_phase)

            # Capa 2.5D de Personajes Propios
            if stage.has_any_sprite():
                frame = stage.render_act(frame, act_num, t_sec, kick, harm, vocal, progress=progress)

            # Mastering cinematográfico ACES Filmic + Moiré + Halación + Grano 16mm + Optical CA
            frame = fx.master_grade(
                frame,
                t=t_sec,
                kick=kick,
                harm=harm,
                beat_phase=beat_phase,
                act_cfg=act_cfg,
                grain=GRAIN,
                moire_scale=moire_scale,
            )

            # Crossfade suave entre motores dentro del mismo acto
            if trans_countdown > 0 and transition_buf is not None:
                alpha_new = 1.0 - (trans_countdown / float(CROSSFADE))
                frame = cv2.addWeighted(transition_buf, 1.0 - alpha_new, frame, alpha_new, 0)
                trans_countdown -= 1

            # Letras sincronizadas opcionales encima del master
            if lyrics_engine is not None:
                frame = lyrics_engine.draw(frame, t_sec, kick=kick, energy=harm, scale_mod=1.0 + harm * 0.18)

            cached_frame = frame
            prev_engine = engine
            prev_act = act_num
            writer.write(frame)

    if progress_callback:
        progress_callback(1, 1)
    print(f"OK -> Videoclip V3.0 Pro finalizado: {output_path}")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cosmic Generator V3.0 Pro — Motor Cinematográfico")
    parser.add_argument("audio", nargs="?", default=None, help="Ruta al archivo de audio (.flac/.wav/.mp3)")
    parser.add_argument("--output", default="RENDERS/Chica_Lunar_V3_Pro.mp4", help="Ruta del video final MP4")
    parser.add_argument("--preset", default="presets_json/chica_lunar_official.json", help="Ruta JSON o nombre de ART_PRESET")
    parser.add_argument("--sprites-dir", default="assets/chica_lunar", help="Carpeta con PNGs recortados de personajes")
    parser.add_argument("--width", type=int, default=None)
    parser.add_argument("--height", type=int, default=None)
    parser.add_argument("--fps", type=int, default=None)
    parser.add_argument("--posterize-fps", type=int, default=None, help="Cadencia indie 2D (ej. 12; usar 0 para fluido)")
    parser.add_argument("--start-sec", type=float, default=0.0, help="Segundo inicial (ideal para pruebas de transición)")
    parser.add_argument("--duration", type=float, default=None, help="Duración en segundos (vacío = canción completa)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--relief", type=float, default=None, help="Fuerza del relieve 3D Phong (0.0 a 1.0)")
    parser.add_argument("--moire-scale", type=float, default=1.0, help="Multiplicador de ondas moiré")
    parser.add_argument("--grain", type=float, default=None, help="Cantidad de grano 16mm")
    parser.add_argument("--no-symbols", action="store_true", help="Desactivar eclipse/líneas tangentes procedimentales")
    parser.add_argument("--stems", action="store_true", help="Usar stems Demucs si existen")
    parser.add_argument("--stem-folder", default=None)
    parser.add_argument("--lyrics", action="store_true")
    parser.add_argument("--crf", type=int, default=16)
    parser.add_argument("--preview-time", type=float, default=None, help="Renderiza solo 1 frame PNG en este segundo y sale")
    parser.add_argument("--preview-out", default="temp/preview_v3.png", help="Ruta PNG para --preview-time")
    args = parser.parse_args()

    cfg = load_preset_config(args.preset)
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
        )
        cv2.imwrite(args.preview_out, img)
        print(f"OK -> Preview 1-frame guardado en: {args.preview_out}")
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
            stem_folder=args.stem_folder,
            use_lyrics=args.lyrics,
            crf=args.crf,
        )
