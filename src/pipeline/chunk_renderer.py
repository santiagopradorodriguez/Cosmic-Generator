"""Motor de renderizado secuencial y PARALELO por bloques alineados a escenas (multiprocessing + FFmpeg concat)."""
from __future__ import annotations

import multiprocessing as mp
import os
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Callable

import cv2
import numpy as np

from audio.lyric_synesthetic_brain import LyricSynestheticBrain
from audio.lyrics_kinetic_v3 import KineticLyricsV3
from audio.lyrics_v2 import EditorialLyricsV2
from core.auteur_fx import (
    compute_4act_palette,
    compute_time_dilation,
    seed_engine_from_prev_frame,
)
from core.cinema_camera import CinemaCamera
from core.cinema_postfx import CinemaPostFX, TransitionEngine
from core.cinema_worlds_v22 import ForegroundParallaxDust
from core.palette_engine import LockedPaletteEngine
from core.video_utils import FFmpegPipeWriter, get_ffmpeg_executable
from pipeline.config_presets import resolve_target_spec, slugify
from pipeline.frame_engine import (
    draw_black_eye_sting_frame,
    draw_discreet_watermark,
    draw_outro_card_overlay,
    render_frame_v3,
    scene_for_time,
    stems_at_frame,
)
from render.stable.render_v3_cinema import PhysicsMultiverseV4

try:
    from tqdm import tqdm
except ImportError:
    def tqdm(it, **kw):
        return it



class _OpenCVWriterFallback:
    """Fallback de video sin audio (solo si ffmpeg/imageio-ffmpeg no esta instalado en el host)."""
    def __init__(self, output_path: str, width: int, height: int, fps: float = 24.0):
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self._vw = cv2.VideoWriter(output_path, fourcc, float(fps), (int(width), int(height)))
        if not self._vw.isOpened():
            raise RuntimeError(f"OpenCV VideoWriter no pudo abrir {output_path}")

    def write(self, frame_bgr: np.ndarray) -> None:
        self._vw.write(frame_bgr)

    def release(self) -> None:
        self._vw.release()


def _has_ffmpeg() -> bool:
    try:
        get_ffmpeg_executable()
        return True
    except Exception:
        return False


def build_lyrics_engine(
    lyrics_path: str | None,
    lyrics_mode: str,
    cfg: dict,
    pal_engine: LockedPaletteEngine,
    audio_data: dict,
    fps: int,
    plan: dict,
    lyric_plan_path: str | None = None,
):
    if not lyrics_path or not os.path.exists(lyrics_path):
        return None
    if lyrics_mode == "editorial":
        ty = cfg.get("typography", {})
        return EditorialLyricsV2(
            lyrics_path=lyrics_path,
            style=ty.get("style", "editorial_drift"),
            font_key=ty.get("font", "editorial_clean"),
            tracking=float(ty.get("tracking", 0.14)),
            case=ty.get("case", "upper"),
            position=ty.get("position", "center_lower"),
            text_color_bgr=pal_engine.text_color,
            accent_color_bgr=pal_engine.accent,
        )
    lbrain = LyricSynestheticBrain(
        lyrics_path=lyrics_path,
        audio_data=audio_data,
        fps=fps,
        visual_plan=plan,
        save_plan_path=lyric_plan_path,
    )
    return KineticLyricsV3(
        lyric_brain=lbrain,
        text_color_bgr=pal_engine.text_color,
        primary_color_bgr=pal_engine.primary,
        secondary_color_bgr=pal_engine.secondary,
        accent_color_bgr=pal_engine.accent,
    )


def plan_scene_aligned_chunks(
    start_frame: int,
    n_frames: int,
    fps: int,
    timeline: list,
    n_workers: int,
) -> list[tuple[int, int]]:
    """Divide `[start_frame, start_frame + n_frames)` en `n_workers` rangos `(f_start, count)`
    preferentemente anclados a cortes reales de escena en `timeline`."""
    if n_workers <= 1 or n_frames < 48:
        return [(start_frame, n_frames)]

    end_frame = start_frame + n_frames
    scene_cuts = sorted({
        int(round(float(sc["start"]) * fps))
        for sc in (timeline or [])
        if start_frame + 24 <= int(round(float(sc["start"]) * fps)) <= end_frame - 24
    })

    boundaries = [start_frame]
    for w_i in range(1, n_workers):
        ideal = int(round(start_frame + (n_frames * w_i) / float(n_workers)))
        tol = max(24, int(round((n_frames / float(n_workers)) * 0.35)))
        cands = [c for c in scene_cuts if abs(c - ideal) <= tol and c > boundaries[-1] + 16 and c < end_frame - 16]
        pick = min(cands, key=lambda c: abs(c - ideal)) if cands else ideal
        if pick > boundaries[-1] + 12 and pick < end_frame - 12:
            boundaries.append(pick)
    boundaries.append(end_frame)

    chunks = []
    for i in range(len(boundaries) - 1):
        cnt = boundaries[i + 1] - boundaries[i]
        if cnt > 0:
            chunks.append((boundaries[i], cnt))
    return chunks or [(start_frame, n_frames)]


def _render_frame_range_internal(
    out_video_path: str,
    start_frame_idx: int,
    n_frames: int,
    W: int,
    H: int,
    FPS: int,
    CRF: int,
    MAXRATE: str,
    seed: int,
    cfg: dict,
    audio_data: dict,
    plan: dict,
    pal_cfg: dict,
    cover_art_path: str | None,
    lyrics_path: str | None,
    lyrics_mode: str,
    use_lyrics: bool,
    audio_path: str | None,
    audio_start_sec: float,
    dur_sec: float,
    watermark: str | None,
    art_mode: str,
    enable_hybrids: bool,
    is_canvas_loop: bool = False,
    loop_xf_frames: int = 0,
    show_tqdm: bool = False,
    tqdm_desc: str = "V4 Render",
    progress_cb: Callable[[int, int, str], None] | None = None,
    progress_file: str | None = None,
    outro_card: bool = False,
    outro_start_sec: float = 0.0,
    outro_title: str = "",
    outro_artist: str = "",
    outro_tagline: str = "",
    fade_out_sec: float = 0.0,
    fade_out_start_sec: float = 0.0,
    preroll_frames: int = 0,
) -> dict:
    pal_engine = LockedPaletteEngine(pal_cfg, cover_art_path=cover_art_path)
    lyrics_engine = (
        build_lyrics_engine(lyrics_path, lyrics_mode, cfg, pal_engine, audio_data, FPS, plan)
        if use_lyrics else None
    )

    mv = PhysicsMultiverseV4(W, H, sim_scale=2, seed=seed)
    fx = CinemaPostFX(W, H)
    camera = CinemaCamera(W, H, intensity=0.88 if not is_canvas_loop else 0.65)
    fg_dust = ForegroundParallaxDust(W, H, seed=seed + 35, n_particles=44)

    postfx_cfg = cfg.get("postfx", {})
    timeline = plan["timeline"]
    events = plan.get("events", []) if not is_canvas_loop else []

    n_total = n_frames + (loop_xf_frames if is_canvas_loop else 0)
    eff_preroll = max(0, int(preroll_frames or 0)) if not is_canvas_loop else 0
    bpm_val = float(plan.get("bpm") or audio_data.get("bpm") or 120.0)
    bpm_val = float(np.clip(bpm_val, 60.0, 200.0))
    beat_frames = max(4, int(round((60.0 / bpm_val) * float(FPS))))
    prev_engine = None
    transition_buf = None
    trans_mode = "metamorphic_morph"
    trans_total = max(8, min(18, beat_frames))
    trans_left = 0
    cached_clean = None
    sim_t = float(max(0, start_frame_idx - eff_preroll)) / float(FPS)
    smooth_rack = 0.0
    head_buf, tail_buf, canvas_frames = [], [], []

    writer = None
    if not is_canvas_loop:
        if _has_ffmpeg():
            writer = FFmpegPipeWriter(
                out_video_path, W, H, fps=FPS,
                audio_path=audio_path,
                audio_start_sec=audio_start_sec,
                duration_sec=dur_sec,
                crf=CRF, maxrate=MAXRATE,
                bufsize=f"{int(MAXRATE.rstrip('M')) * 2}M",
                audio_fade_out_sec=fade_out_sec,
            )
        else:
            writer = _OpenCVWriterFallback(out_video_path, W, H, fps=FPS)

    t0_wall = time.time()
    iter_range = range(-eff_preroll, n_total)
    iterator = tqdm(iter_range, desc=tqdm_desc, unit="fr") if show_tqdm else iter_range

    try:
        for k in iterator:
            f_idx = max(0, start_frame_idx + k)
            t_sec = f_idx / float(FPS)
            # Beat-centered transition lookahead: peak of flash/morph lands right ON the musical downbeat!
            cur_entry = scene_for_time(t_sec, timeline)
            lead_frames = max(3, min(8, beat_frames // 2))
            ahead_entry = scene_for_time(t_sec + (lead_frames / float(FPS)), timeline) if not is_canvas_loop else cur_entry
            entry = ahead_entry if (prev_engine is not None and str(ahead_entry["engine"]).upper() != prev_engine) else cur_entry
            eng = str(entry["engine"]).upper()

            if prev_engine is not None and eng != prev_engine:
                is_hard = (str(entry.get("transition", "")) == "light_portal")
                camera.on_scene_cut(hard=is_hard)
                fx.feedback_buf[:] = 0.0
                if hasattr(fx, "_psych_buf"):
                    fx._psych_buf[:] = 0.0
                if cached_clean is not None:
                    seed_engine_from_prev_frame(mv, eng, cached_clean)
                if cached_clean is not None and not is_canvas_loop:
                    transition_buf = cached_clean.copy()
                    trans_mode = str(entry.get("transition", "metamorphic_morph"))
                    if trans_mode in ("beat_flash", "glitch_warp", "cyber_slice"):
                        trans_total = max(6, min(12, int(round(beat_frames * 0.5))))
                    else:
                        trans_total = max(8, min(18, int(round(beat_frames * 1.0))))
                    trans_left = trans_total

            stems = stems_at_frame(audio_data, f_idx)
            susp_now = float(np.clip((stems["vocals"] * 0.65 + stems["other"] * 0.35 - stems["drums"] * 0.95) * 1.45, 0.0, 1.0))
            td_now = compute_time_dilation(t_sec, timeline, suspension=susp_now)
            sim_t += (1.0 / float(FPS)) * float(td_now["time_scale"])

            tgt_rack = (
                lyrics_engine.compute_rack_focus_demand(t_sec)
                if (use_lyrics and isinstance(lyrics_engine, KineticLyricsV3)) else 0.0
            )
            smooth_rack += (tgt_rack - smooth_rack) * 0.22

            hold_12fps = (
                art_mode == "analog_cel"
                and entry.get("energy") == "low"
                and trans_left == 0
                and (k % 2 == 1)
                and cached_clean is not None
            )
            if hold_12fps:
                frame = cached_clean.copy()
                sec_pal = compute_4act_palette(
                    pal_engine.section_palette(entry.get("section_role", "verse"), energy=0.35),
                    act_name=entry.get("color_act", "act_1_genesis"),
                )
            else:
                frame, sec_pal = render_frame_v3(
                    mv, fx, camera, pal_engine, entry, events,
                    t_sec, FPS, stems, postfx_cfg, fg_dust=fg_dust,
                    sim_t=sim_t, time_dilation=td_now, art_mode=art_mode,
                    rack_focus_amt=smooth_rack, enable_hybrids=enable_hybrids,
                )
            cached_clean = frame

            if trans_left > 0 and transition_buf is not None:
                p_tr = 1.0 - (trans_left / float(max(trans_total, 1)))
                frame = TransitionEngine.blend(
                    transition_buf, frame, p_tr, mode=trans_mode,
                    kick=max(float(stems["drums"]), float(stems.get("drums_hit", 0.0))),
                    accent_bgr=sec_pal["accent"],
                )
                trans_left -= 1

            if use_lyrics and lyrics_engine is not None:
                if isinstance(lyrics_engine, KineticLyricsV3):
                    frame = lyrics_engine.draw(
                        frame, t_sec,
                        vocal=stems["vocals"],
                        vocal_attack=stems["vocal_attack"],
                        drums_hit=stems["drums_hit"],
                        snare_hit=stems["snare_hit"],
                        other=stems["other"],
                        vocal_f0=stems["vocal_f0"],
                        beat_phase=stems["beat_phase"],
                        accent_bgr=sec_pal["accent"],
                        primary_bgr=sec_pal["primary"],
                        secondary_bgr=sec_pal["secondary"],
                        cam_pan=(camera.pan_x, camera.pan_y),
                    )
                else:
                    frame = lyrics_engine.draw(frame, t_sec, vocal=stems["vocals"], accent_bgr=sec_pal["accent"])

            if watermark:
                frame = draw_discreet_watermark(frame, watermark)

            if outro_card and not is_canvas_loop and t_sec >= outro_start_sec:
                dt_o = float(t_sec - outro_start_sec)
                if H > W:
                    # 2-Beat Vertical Reel Outro (4.2s total):
                    # Beat 1 [0.0s .. 1.8s]: EP Cover Card -> fades cleanly to black
                    # Beat 2 [1.8s .. 4.2s]: Pure #000000 black screen + animated Rebeldia Cosmica eye watermark sting
                    if dt_o < 1.8:
                        in_a = min(1.0, max(0.0, dt_o / 0.45))
                        card_fr = draw_outro_card_overlay(
                            frame,
                            title=outro_title,
                            artist=outro_artist,
                            cover_path=cover_art_path,
                            alpha=in_a,
                            tagline=outro_tagline,
                        )
                        if dt_o > 1.40:
                            fade_blk = min(1.0, max(0.0, (dt_o - 1.40) / 0.40))
                            frame = np.clip(card_fr.astype(np.float32) * (1.0 - fade_blk), 0, 255).astype(np.uint8)
                        else:
                            frame = card_fr
                    else:
                        frame = draw_black_eye_sting_frame(
                            W, H,
                            sting_t=dt_o - 1.8,
                            sting_duration=2.4,
                        )
                else:
                    outro_alpha = min(1.0, max(0.0, dt_o / 0.6))
                    frame = draw_outro_card_overlay(
                        frame,
                        title=outro_title,
                        artist=outro_artist,
                        cover_path=cover_art_path,
                        alpha=outro_alpha,
                        tagline=outro_tagline,
                    )

            if fade_out_sec > 0.0 and not is_canvas_loop and not (outro_card and H > W) and t_sec >= fade_out_start_sec:
                fd_prog = min(1.0, max(0.0, (float(t_sec) - float(fade_out_start_sec)) / max(0.05, float(fade_out_sec))))
                fd_gain = 1.0 - (fd_prog * fd_prog * (3.0 - 2.0 * fd_prog))
                frame = np.clip(frame.astype(np.float32) * fd_gain, 0, 255).astype(np.uint8)

            prev_engine = eng

            if k < 0:
                continue

            if is_canvas_loop:
                if k < loop_xf_frames:
                    head_buf.append(frame)
                elif k < n_frames:
                    canvas_frames.append(frame)
                else:
                    tail_buf.append(frame)
            else:
                writer.write(frame)

            done = k + 1
            if progress_cb is not None and (done % 4 == 0 or done == n_total):
                progress_cb(done, n_total, f"Renderizando frame {done}/{n_total} ({eng})")
            if progress_file is not None and (done % 4 == 0 or done == n_total):
                try:
                    with open(progress_file, "w", encoding="utf-8") as pf:
                        pf.write(str(done))
                except Exception:
                    pass

        if is_canvas_loop:
            final_head = []
            for j in range(len(head_buf)):
                if j < len(tail_buf):
                    alpha = (j + 1) / float(len(head_buf) + 1)
                    s = alpha * alpha * (3.0 - 2.0 * alpha)
                    final_head.append(cv2.addWeighted(tail_buf[j], 1.0 - s, head_buf[j], s, 0))
                else:
                    final_head.append(head_buf[j])
            with FFmpegPipeWriter(out_video_path, W, H, fps=FPS, audio_path=None, crf=CRF, maxrate=MAXRATE, bufsize="20M") as cw:
                for fr in (final_head + canvas_frames):
                    cw.write(fr)
    finally:
        if writer is not None:
            writer.release()

    return {"out_path": out_video_path, "frames": n_frames, "elapsed_s": round(time.time() - t0_wall, 2)}


def _worker_render_chunk(payload: dict) -> dict:
    return _render_frame_range_internal(**payload)


def _concat_chunks_and_mux_audio(
    chunk_paths: list[str],
    out_path: str,
    audio_path: str | None,
    audio_start_sec: float,
    dur_sec: float,
    fps: float = 24.0,
    audio_fade_out_sec: float = 0.0,
) -> None:
    if not _has_ffmpeg():
        # OpenCV frame-level concat fallback when ffmpeg is absent (no audio mux)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        vw = None
        try:
            for cp in chunk_paths:
                cap = cv2.VideoCapture(cp)
                while True:
                    ok, fr = cap.read()
                    if not ok:
                        break
                    if vw is None:
                        h, w = fr.shape[:2]
                        vw = _OpenCVWriterFallback(out_path, w, h, fps=fps)
                    vw.write(fr)
                cap.release()
        finally:
            if vw is not None:
                vw.release()
        return
    ffmpeg_exe = get_ffmpeg_executable()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    list_file = os.path.join(os.path.dirname(chunk_paths[0]), "concat_list.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for cp in chunk_paths:
            safe_p = os.path.abspath(cp).replace("'", "'\\''")
            f.write(f"file '{safe_p}'\n")

    cmd = [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", list_file]
    has_audio = bool(audio_path and os.path.exists(audio_path))
    if has_audio:
        if audio_start_sec > 0.0:
            cmd.extend(["-ss", f"{audio_start_sec:.3f}"])
        if dur_sec > 0.0:
            cmd.extend(["-t", f"{dur_sec:.3f}"])
        cmd.extend(["-i", audio_path])

    cmd.extend(["-c:v", "copy", "-movflags", "+faststart"])
    if has_audio:
        fade_out = float(audio_fade_out_sec or 0.0)
        if fade_out > 0.0 and dur_sec > 0.0:
            eff_fade = min(fade_out, float(dur_sec))
            fade_st = max(0.0, float(dur_sec) - eff_fade)
            cmd.extend(["-af", f"afade=t=out:st={fade_st:.3f}:d={eff_fade:.3f}"])
        cmd.extend(["-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "320k", "-ar", "44100", "-shortest"])
    cmd.append(out_path)

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg concat/mux fallo: {res.stderr[-500:]}")


def render_target_modular(
    cfg: dict,
    target_name: str,
    audio_data: dict,
    plan: dict,
    pal_cfg: dict,
    lyrics_path: str | None,
    lyrics_mode: str,
    audio_path: str | None,
    overrides: dict | None = None,
    workers: int = 1,
    show_tqdm: bool = True,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> dict:
    overrides = overrides or {}
    spec = resolve_target_spec(cfg, target_name, plan)

    W = int(overrides.get("width") or spec["width"])
    H = int(overrides.get("height") or spec["height"])
    FPS = int(overrides.get("fps") or spec["fps"])
    CRF = int(overrides.get("crf") or spec.get("crf", 18))
    MAXRATE = str(spec.get("maxrate", "14M"))
    use_lyrics = bool(spec.get("lyrics", True)) and (not overrides.get("no_lyrics", False)) and bool(lyrics_path and os.path.exists(lyrics_path))
    use_audio = bool(spec.get("audio", True)) and (not overrides.get("no_audio", False)) and bool(audio_path and os.path.exists(audio_path))
    watermark = overrides.get("watermark") if overrides.get("watermark") is not None else spec.get("watermark")

    total_song_dur = float(plan["duration"])
    start_sec = float(overrides["start_sec"]) if overrides.get("start_sec") is not None else float(spec.get("start", 0.0))
    req_dur = float(overrides["duration"]) if overrides.get("duration") is not None else spec.get("duration")
    dur_sec = float(req_dur) if req_dur is not None else max(1.0, total_song_dur - start_sec)

    is_canvas_loop = (target_name == "spotify_canvas")
    loop_xf_s = float(spec.get("loop_crossfade", 1.2)) if is_canvas_loop else 0.0
    loop_xf_frames = int(round(loop_xf_s * FPS)) if is_canvas_loop else 0

    proj_meta = cfg.get("project", {})
    slug = slugify(proj_meta.get("title", "project"))
    out_dir = proj_meta.get("output_dir", os.path.join("RENDERS", f"{slug}_v4"))
    os.makedirs(out_dir, exist_ok=True)
    out_path = overrides.get("output") or os.path.join(out_dir, f"{slug}_V4_{target_name}.mp4")

    seed = int(overrides["seed"]) if overrides.get("seed") is not None else int(proj_meta.get("seed", 42))
    cover_art_path = proj_meta.get("cover_art_path") or None
    resolved_art_mode = str(overrides.get("art_mode") or cfg.get("art_mode") or "auto").lower()
    if resolved_art_mode == "auto":
        resolved_art_mode = str(plan.get("art_mode_hint", "cinema_hdr"))
    en_hyb = bool(overrides.get("enable_hybrids", True))
    outro_card = bool(overrides.get("outro_card", False))
    outro_dur = 4.2 if (H > W and dur_sec >= 8.0) else 3.0
    outro_start_sec = max(start_sec, (start_sec + dur_sec) - outro_dur)
    outro_title = str(proj_meta.get("title", "") or "")
    outro_artist = str(proj_meta.get("artist", "") or "")
    outro_tagline = str(overrides.get("outro_tagline") or proj_meta.get("outro_tagline") or "")
    req_fade = overrides.get("fade_out_sec") if overrides.get("fade_out_sec") is not None else spec.get("fade_out_sec", 0.0)
    fade_out_sec = max(0.0, float(req_fade or 0.0)) if not is_canvas_loop else 0.0
    fade_out_start_sec = max(start_sec, (start_sec + dur_sec) - fade_out_sec)

    n_main = max(1, int(round(dur_sec * FPS)))
    start_frame_idx = int(round(start_sec * FPS))

    light_audio = {
        k: v for k, v in audio_data.items()
        if k != "stems" and isinstance(v, (np.ndarray, int, float, str, bool))
    }

    eff_workers = max(1, min(int(workers or 1), max(1, (os.cpu_count() or 2))))
    if is_canvas_loop or n_main < 48:
        eff_workers = 1

    print(
        f"\n=== [Cosmic V4 Studio] Target={target_name} | {W}x{H} @ {FPS}fps | "
        f"{start_sec:.2f}s..{start_sec+dur_sec:.2f}s | workers={eff_workers} | hybrids={en_hyb} | art={resolved_art_mode} ==="
    )
    t0_wall = time.time()

    if eff_workers == 1:
        _render_frame_range_internal(
            out_video_path=out_path,
            start_frame_idx=start_frame_idx,
            n_frames=n_main,
            W=W, H=H, FPS=FPS, CRF=CRF, MAXRATE=MAXRATE,
            seed=seed, cfg=cfg, audio_data=light_audio, plan=plan, pal_cfg=pal_cfg,
            cover_art_path=cover_art_path,
            lyrics_path=lyrics_path, lyrics_mode=lyrics_mode, use_lyrics=use_lyrics,
            audio_path=audio_path if use_audio else None,
            audio_start_sec=start_sec, dur_sec=dur_sec,
            watermark=watermark, art_mode=resolved_art_mode, enable_hybrids=en_hyb,
            is_canvas_loop=is_canvas_loop, loop_xf_frames=loop_xf_frames,
            show_tqdm=show_tqdm, tqdm_desc=f"V4 {target_name}",
            progress_cb=progress_cb,
            outro_card=outro_card,
            outro_start_sec=outro_start_sec,
            outro_title=outro_title,
            outro_artist=outro_artist,
            outro_tagline=outro_tagline,
            fade_out_sec=fade_out_sec,
            fade_out_start_sec=fade_out_start_sec,
        )
    else:
        chunks = plan_scene_aligned_chunks(start_frame_idx, n_main, FPS, plan["timeline"], eff_workers)
        tmp_dir = tempfile.mkdtemp(prefix=f"cosmic_chunks_{target_name}_")
        chunk_paths = [os.path.join(tmp_dir, f"chunk_{i:02d}.mp4") for i in range(len(chunks))]
        prog_files = [os.path.join(tmp_dir, f"prog_{i:02d}.txt") for i in range(len(chunks))]

        bpm_p = float(np.clip(float(plan.get("bpm") or audio_data.get("bpm") or 120.0), 60.0, 200.0))
        chunk_preroll = max(12, int(round((60.0 / bpm_p) * float(FPS))))
        payloads = []
        for i, ((cf_start, cf_cnt), cp, pf) in enumerate(zip(chunks, chunk_paths, prog_files)):
            payloads.append(dict(
                out_video_path=cp,
                start_frame_idx=cf_start,
                n_frames=cf_cnt,
                W=W, H=H, FPS=FPS, CRF=CRF, MAXRATE=MAXRATE,
                seed=seed, cfg=cfg, audio_data=light_audio, plan=plan, pal_cfg=pal_cfg,
                cover_art_path=cover_art_path,
                lyrics_path=lyrics_path, lyrics_mode=lyrics_mode, use_lyrics=use_lyrics,
                audio_path=None, audio_start_sec=0.0, dur_sec=cf_cnt / float(FPS),
                watermark=watermark, art_mode=resolved_art_mode, enable_hybrids=en_hyb,
                is_canvas_loop=False, loop_xf_frames=0,
                show_tqdm=False, tqdm_desc=f"chunk_{i}",
                progress_cb=None, progress_file=pf,
                outro_card=outro_card,
                outro_start_sec=outro_start_sec,
                outro_title=outro_title,
                outro_artist=outro_artist,
                outro_tagline=outro_tagline,
                fade_out_sec=fade_out_sec,
                fade_out_start_sec=fade_out_start_sec,
                preroll_frames=(min(cf_start, chunk_preroll) if i > 0 else 0),
            ))

        try:
            ctx = mp.get_context("spawn")
            with ProcessPoolExecutor(max_workers=len(chunks), mp_context=ctx) as ex:
                futs = [ex.submit(_worker_render_chunk, p) for p in payloads]
                last_done = -1
                while not all(f.done() for f in futs):
                    done_sum = 0
                    for pf in prog_files:
                        if os.path.exists(pf):
                            try:
                                with open(pf, "r", encoding="utf-8") as fp:
                                    done_sum += int(fp.read().strip() or 0)
                            except Exception:
                                pass
                    if done_sum != last_done:
                        last_done = done_sum
                        if progress_cb is not None:
                            progress_cb(min(done_sum, n_main), n_main, f"Render paralelo ({len(chunks)} workers): {min(done_sum, n_main)}/{n_main} frames")
                    time.sleep(0.25)
                for f in as_completed(futs):
                    f.result()

            if progress_cb is not None:
                progress_cb(n_main, n_main, "Uniendo chunks y muxando audio 320k con FFmpeg...")
            _concat_chunks_and_mux_audio(
                chunk_paths, out_path,
                audio_path=audio_path if use_audio else None,
                audio_start_sec=start_sec, dur_sec=dur_sec,
                audio_fade_out_sec=fade_out_sec,
            )
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    el = max(0.01, time.time() - t0_wall)
    eff_fps = round(n_main / el, 2)
    print(f"[OK] Exportado {out_path} ({n_main} frames en {el:.1f}s -> {eff_fps:.2f} fps, workers={eff_workers})")
    return {
        "target": target_name,
        "out_path": out_path,
        "width": W,
        "height": H,
        "fps": FPS,
        "frames": n_main,
        "start_sec": round(start_sec, 3),
        "duration_sec": round(dur_sec, 3),
        "workers": eff_workers,
        "elapsed_s": round(el, 2),
        "render_fps": eff_fps,
        "seed": seed,
        "art_mode": resolved_art_mode,
        "enable_hybrids": en_hyb,
    }
