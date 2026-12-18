#!/usr/bin/env python3
# (C) Rebeldia Cosmica | Cosmic-Generator V2 Commercial Studio
# Single-command multi-format exporter for paying clients & Rebeldia Cosmica releases:
#   - 16:9 Master (1920x1080, editorial balanced lyrics or --no-lyrics visualizer)
#   - 9:16 Native Vertical Reel/TikTok (1080x1920, true vertical framing, no blur-crop)
#   - Spotify Canvas (1080x1920, 8.0s seamless cyclic loop, no text, no audio)
#   - --preview (fast 720p client-approval render with discreet watermark)

import argparse
import json
import math
import os
import sys
import time
import cv2
import numpy as np
try:
    from tqdm import tqdm
except ImportError:
    def tqdm(it, **kw): return it

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from core.astrophysics_worlds import ASTROPHYSICS_ENGINES
from core.cinema_worlds_v22 import CINEMA_WORLDS_V22, ForegroundParallaxDust
from core.cinema_camera import CinemaCamera, pick_camera_mode_for_scene
from core.cinema_postfx import CinemaPostFX, TransitionEngine
from core.event_director import event_alpha
from core.palette_engine import COMMERCIAL_PRESETS, LockedPaletteEngine, extract_palette_from_cover
from core.v2_director import build_v2_timeline_and_events
from core.video_utils import FFmpegPipeWriter
from audio.lyrics_v2 import EditorialLyricsV2, resolve_font
from render.stable.render_v3_cinema import PhysicsMultiverseV4, _synth_audio_data


def load_project_config(path: str) -> dict:
    if not os.path.exists(path):
        raise FileNotFoundError(f"No se encontro el archivo de proyecto: {path}")
    if path.lower().endswith((".yaml", ".yml")):
        try:
            import yaml
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        except ImportError as exc:
            raise RuntimeError("PyYAML no esta instalado. Usa formato JSON o instala pyyaml.") from exc
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_project_cfg(raw_cfg: dict, preset_override: str = None) -> dict:
    """Merges commercial preset defaults with project overrides."""
    cfg = json.loads(json.dumps(raw_cfg or {}))
    p_name = preset_override or cfg.get("preset") or "lunar_physics"
    base_preset = COMMERCIAL_PRESETS.get(p_name, COMMERCIAL_PRESETS["lunar_physics"])

    cfg.setdefault("project", {})
    cfg["palette"] = {**base_preset["palette"], **cfg.get("palette", {})}
    cfg["typography"] = {**base_preset["typography"], **cfg.get("typography", {})}
    cfg.setdefault("direction", {})
    cfg["direction"].setdefault("allowed_engines", list(base_preset["allowed_engines"]))
    cfg["postfx"] = {**base_preset["postfx"], **cfg.get("postfx", {})}
    cfg.setdefault("exports", {})
    return cfg


def draw_discreet_watermark(frame_bgr: np.ndarray, text: str) -> np.ndarray:
    """Renders a clean, non-obtrusive editorial preview watermark for client approval."""
    if not text:
        return frame_bgr
    from PIL import Image, ImageDraw
    h, w = frame_bgr.shape[:2]
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    fs_corner = max(13, int(min(w, h) * 0.018))
    f_corner = resolve_font("editorial_light", fs_corner)
    label = str(text).strip().upper()

    # Crisp discreet corner badge bottom-right (opacity ~55%)
    bb = draw.textbbox((0, 0), label, font=f_corner)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(w * 0.026), int(h * 0.028)
    x0, y0 = w - tw - pad_x, h - th - pad_y
    draw.rectangle((x0 - 12, y0 - 6, x0 + tw + 12, y0 + th + 8), fill=(8, 8, 14, 105))
    draw.text((x0, y0), label, font=f_corner, fill=(235, 235, 242, 165))

    ov_np = np.array(overlay, dtype=np.float32)
    a = ov_np[:, :, 3:4] / 255.0
    rgb = ov_np[:, :, :3][:, :, ::-1]
    out = frame_bgr.astype(np.float32) * (1.0 - a) + rgb * a
    return np.clip(out, 0, 255).astype(np.uint8)


def _scene_for_time(t_sec: float, timeline: list) -> dict:
    for sc in timeline:
        if float(sc["start"]) <= t_sec < float(sc["end"]):
            return sc
    return timeline[-1]


def _render_frame_v2(
    mv: PhysicsMultiverseV4,
    fx: CinemaPostFX,
    camera: CinemaCamera,
    pal_engine: LockedPaletteEngine,
    lyrics_v2,
    entry: dict,
    events: list,
    t_sec: float,
    fps: int,
    stems: dict,
    postfx_cfg: dict,
    cam_intensity: float = 0.95,
    enable_lyrics: bool = True,
    watermark_text: str = None,
    fg_dust=None,
) -> tuple:
    """Renders one clean V2 commercial frame (before scene transitions) + returns section palette."""
    engine = str(entry.get("engine", "SPACETIME_FABRIC")).upper()
    section = str(entry.get("section", "verse"))
    drums = float(stems.get("drums", 0.35))
    bass = float(stems.get("bass", 0.45))
    vocal = float(stems.get("vocals", 0.35))
    other = float(stems.get("other", 0.40))
    tension = float(stems.get("tension", 0.45))
    drums_hit = float(stems.get("drums_hit", 0.0))
    bass_punch = float(stems.get("bass_punch", 0.0))
    vocal_attack = float(stems.get("vocal_attack", 0.0))
    chord_change = float(stems.get("chord_change", 0.0))
    dom_note = int(stems.get("dom_note", 0))
    beat_phase = float(stems.get("beat_phase", 0.0))
    energy = float(np.clip(0.35 * drums + 0.30 * bass + 0.15 * vocal + 0.20 * other, 0.0, 1.0))
    # Pre-drop suspension detector: sustained vocals/pads while drums drop out
    suspension = float(np.clip((vocal * 0.65 + other * 0.35 - drums * 0.95) * 1.45, 0.0, 1.0))

    sec_pal = pal_engine.section_palette(section, energy=energy)
    acc_bgr = sec_pal["accent"]

    # 1. Core physics engine render (strictly locked palette!)
    all_native = {**ASTROPHYSICS_ENGINES, **CINEMA_WORLDS_V22}
    if engine in all_native:
        world = mv._astro_worlds.get(engine)
        if world is None:
            world = all_native[engine](mv.w, mv.h, seed=mv._seed)
            mv._astro_worlds[engine] = world
        kwargs = dict(
            t=t_sec, drums=drums, bass=bass, vocals=vocal, other=other, tension=tension,
            drums_hit=drums_hit, accent_bgr=acc_bgr, palette_bgr=sec_pal, skip_finish=False,
        )
        if engine in ("SPACETIME_FABRIC", "CHLADNI_CYMATICS", "QUANTUM_ORBITALS", "LIGHT_GATE_TUNNEL", "MIRROR_FEEDBACK_CHAMBER", "EVENT_HORIZON_REFLECTION"):
            kwargs["bass_punch"] = bass_punch
            kwargs["chord_change"] = chord_change
        if engine in ("LIGHT_GATE_TUNNEL", "MIRROR_FEEDBACK_CHAMBER", "EVENT_HORIZON_REFLECTION"):
            kwargs["suspension"] = suspension
        if engine == "CHLADNI_CYMATICS":
            kwargs["dom_note"] = dom_note
        if engine == "CURL_SPIRITS":
            kwargs["vocal_attack"] = vocal_attack
        frame = world.step_and_render(**kwargs)
        is_native = True
    else:
        act_i = 2 if section in ("chorus_2", "outro") else (1 if "chorus" in section else 0)
        f_idx_est = max(0, int(round(t_sec * fps)))
        rel_str = 0.68 if engine in ("GS", "KS", "LENIA", "WAVE") else 0.56
        frame = mv.render_engine(
            engine=engine,
            cmap_name="magma",
            t=t_sec,
            frame_idx=f_idx_est,
            kick=drums,
            harm=other,
            cymbals=other,
            beat_phase=beat_phase,
            act_idx=act_i,
            cinema_fx=fx,
            relief_strength=rel_str,
            kaleido=False,
            accent_bgr=acc_bgr,
            palette_key="obsidian_magenta",
            optics_mode="curated",
            stems=stems,
            locked_palette_engine=pal_engine,
            sec_pal=sec_pal,
        )
        is_native = engine in ("DEEP_SPACE_WARP", "CONSTELLATION_WEB", "MOIRE_TUNNEL")
        is_pde = engine in ("GS", "KS", "LENIA", "WAVE")
        # Direct locked-palette colorization + 3D Phong relief already ran inside render_engine!
        if is_pde:
            # Keep crisp 3D specular relief on GS/KS/LENIA with whisper-light trail continuity
            frame = fx.smooth_hdr_feedback(frame, decay=0.08 + other * 0.04, zoom=1.001)
        elif not is_native:
            frame = fx.smooth_hdr_feedback(frame, decay=0.22 + other * 0.10, zoom=1.003)
        else:
            fx.feedback_buf = frame.astype(np.float32)

    # 2. Smooth organic camera motion
    s_start = float(entry.get("start", 0.0))
    s_end = float(entry.get("end", s_start + 8.0))
    phrase_half = 1 if (t_sec >= 0.5 * (s_start + s_end) and (s_end - s_start) >= 6.0) else 0
    cam_mode = pick_camera_mode_for_scene(engine, tension, kaleido=False, phrase_half=phrase_half)
    if cam_intensity > 0.01:
        frame = camera.step_and_apply(
            frame, t=t_sec, dt=1.0 / float(fps),
            drums=max(drums, drums_hit * 0.75), bass=bass, vocals=vocal, other=other,
            tension=tension, mode=cam_mode, suspension=suspension,
        )

    # 3. Structural-only phenomena (NO spontaneous 2.8s shockwave spam!)
    if events:
        ev, ev_a = event_alpha(events, t_sec, kinds={"shockwave_burst", "tesseract"})
        if ev is not None and ev_a > 0.01:
            ev_dur = max(0.2, float(ev["end"]) - float(ev["start"]))
            ev_prog = float(np.clip((t_sec - float(ev["start"])) / ev_dur, 0.0, 1.0))
            # Refined, controlled shockwave (strength 0.58 instead of harsh over-saturated blast)
            eff_str = float(ev_a) * (0.58 if ev["type"] == "shockwave_burst" else 0.78)
            frame = fx.render_tangent_lines_and_eclipse(
                frame, t_sec, int(ev.get("style_act", 1)), drums, other, vocal, beat_phase,
                show_tesseract=(ev["type"] == "tesseract"),
                phenomenon_type=ev["type"],
                accent_bgr=acc_bgr,
                strength=eff_str,
                event_progress=ev_prog,
            )

    # 4. Cinematic Post-FX: subtle tinted atmosphere (no flat #000000) + precomputed 4-6% film grain + ACES bloom
    act_cfg = {
        "tint": None,
        "tint_mix": 0.0,
        "accent": acc_bgr,
        "contrast": 1.14,
        "bloom": float(postfx_cfg.get("bloom_strength", 0.40)),
        "halation": 0.22,
        "moire": 0.0,
        "eclipse_mode": False,
    }
    frame = fx.master_grade(
        frame,
        t=t_sec,
        kick=drums,
        harm=other,
        beat_phase=beat_phase,
        act_cfg=act_cfg,
        grain=float(postfx_cfg.get("film_grain", 0.048)),
        fisheye_kick=0.0,
        moire_scale=0.0,
        preserve_optical_color=True,
        ca_strength=float(postfx_cfg.get("chromatic_aberration", 0.0)),
        bloom_scale=0.36,
        atmosphere_glow=float(postfx_cfg.get("atmosphere_glow", 0.18)) * (sec_pal["atmosphere"] / 0.18),
        base_bg_bgr=sec_pal["base_bg"],
        secondary_bgr=sec_pal["secondary"],
    )
    if fg_dust is not None:
        frame = fg_dust.step_and_composite(frame, t=t_sec, dt=1.0 / float(fps), drums=drums, vocals=vocal, palette_bgr=sec_pal)
    neon_vib = float(postfx_cfg.get("neon_vibrancy", 1.32))
    if abs(neon_vib - 1.0) >= 0.03:
        frame = pal_engine.apply_neon_vibrancy(frame, vibrancy=neon_vib, sec_pal=sec_pal)
    if drums_hit > 0.62 and suspension < 0.25:
        frame = fx.apply_anamorphic_streak(frame, strength=min(0.65, (drums_hit - 0.55) * 1.3), accent_bgr=acc_bgr)
    return frame, sec_pal


def render_v2_target(
    cfg: dict,
    target_name: str,
    audio_data: dict,
    schedule: dict,
    pal_engine: LockedPaletteEngine,
    lyrics_v2,
    audio_path: str,
    overrides: dict = None,
) -> str:
    """Renders one target export (master_16x9, visualizer_16x9, reel_9x16, spotify_canvas, preview)."""
    overrides = overrides or {}
    exports = cfg.get("exports", {})
    default_specs = {
        "master_16x9":     {"width": 1920, "height": 1080, "fps": 24, "lyrics": True,  "crf": 18, "maxrate": "14M", "audio": True},
        "visualizer_16x9": {"width": 1920, "height": 1080, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "14M", "audio": True},
        "reel_9x16":       {"width": 1080, "height": 1920, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "12M", "audio": True, "start": 56.4, "duration": 15.0},
        "spotify_canvas":  {"width": 1080, "height": 1920, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "10M", "audio": False, "start": 58.4, "duration": 8.0, "loop_crossfade": 1.2},
        "preview":         {"width": 1280, "height": 720,  "fps": 24, "lyrics": True,  "crf": 20, "maxrate": "8M",  "audio": True, "start": 48.0, "duration": 26.0, "watermark": "PREVIEW - COSMIC GENERATOR V2"},
    }
    spec = {**default_specs.get(target_name, default_specs["master_16x9"]), **exports.get(target_name, {})}

    W = int(overrides.get("width") or spec["width"])
    H = int(overrides.get("height") or spec["height"])
    FPS = int(overrides.get("fps") or spec["fps"])
    CRF = int(overrides.get("crf") or spec.get("crf", 18))
    MAXRATE = str(spec.get("maxrate", "14M"))
    use_lyrics = bool(spec.get("lyrics", True)) and (not overrides.get("no_lyrics", False)) and (lyrics_v2 is not None)
    use_audio = bool(spec.get("audio", True)) and (not overrides.get("no_audio", False)) and bool(audio_path and os.path.exists(audio_path))
    watermark = overrides.get("watermark") if overrides.get("watermark") is not None else spec.get("watermark")

    total_song_dur = float(schedule["duration"])
    start_sec = float(overrides["start_sec"]) if overrides.get("start_sec") is not None else float(spec.get("start", 0.0))
    req_dur = float(overrides["duration"]) if overrides.get("duration") is not None else spec.get("duration")
    dur_sec = float(req_dur) if req_dur is not None else max(1.0, total_song_dur - start_sec)

    is_canvas_loop = (target_name == "spotify_canvas")
    loop_xf_s = float(spec.get("loop_crossfade", 1.2)) if is_canvas_loop else 0.0
    loop_xf_frames = int(round(loop_xf_s * FPS)) if is_canvas_loop else 0

    proj_meta = cfg.get("project", {})
    slug = "".join(c if c.isalnum() else "_" for c in str(proj_meta.get("title", "project"))).strip("_").lower() or "project"
    out_dir = proj_meta.get("output_dir", os.path.join("RENDERS", f"{slug}_v2"))
    os.makedirs(out_dir, exist_ok=True)
    out_path = overrides.get("output") or os.path.join(out_dir, f"{slug}_V2_{target_name}.mp4")

    seed = int(proj_meta.get("seed", 42))
    postfx_cfg = cfg.get("postfx", {})
    timeline = schedule["timeline"]
    events = schedule["events"] if not is_canvas_loop else []

    mv = PhysicsMultiverseV4(W, H, sim_scale=2, seed=seed)
    fx = CinemaPostFX(W, H)
    camera = CinemaCamera(W, H, intensity=0.88 if not is_canvas_loop else 0.65)
    fg_dust = ForegroundParallaxDust(W, H, seed=seed + 35, n_particles=44)

    n_main = max(1, int(round(dur_sec * FPS)))
    n_total = n_main + loop_xf_frames
    start_frame_idx = int(round(start_sec * FPS))

    def _stems_at(f_idx: int) -> dict:
        n_a = int(audio_data.get("total_frames", 1))
        ii = max(0, min(n_a - 1, f_idx))
        def _g(k, d=0.0):
            arr = audio_data.get(k)
            return float(arr[ii]) if (arr is not None and ii < len(arr)) else d
        return {
            "drums": _g("drums", 0.35),
            "bass": _g("bass", 0.45),
            "vocals": _g("vocals", 0.35),
            "other": _g("other", 0.40),
            "tension": _g("tension", 0.45),
            "drums_hit": _g("drums_hit", 0.0),
            "bass_punch": _g("bass_punch", 0.0),
            "vocal_attack": _g("vocal_attack", 0.0),
            "chord_change": _g("chord_change", 0.0),
            "dom_note": int(_g("dom_note", 0)),
            "beat_phase": _g("beat_phase", 0.0),
        }

    print(f"\n=== [Cosmic V2 Commercial] Target={target_name} | {W}x{H} @ {FPS}fps | {start_sec:.1f}s..{start_sec+dur_sec:.1f}s | lyrics={use_lyrics} ===")
    t0_wall = time.time()

    prev_engine = None
    transition_buf = None
    trans_mode = "additive_crossfade"
    trans_total = 10
    trans_left = 0
    cached_clean = None

    # For Spotify Canvas loop we hold the 192 frames in RAM (~1.1 GB max at 1080x1920? Better: store only head/tail loop frames!)
    head_buf = []
    tail_buf = []

    if not is_canvas_loop:
        writer = FFmpegPipeWriter(
            out_path, W, H, fps=FPS,
            audio_path=audio_path if use_audio else None,
            audio_start_sec=start_sec, duration_sec=dur_sec,
            crf=CRF, maxrate=MAXRATE, bufsize=f"{int(MAXRATE.rstrip('M'))*2}M",
        )
    else:
        writer = None
        canvas_frames = []

    try:
        for k in tqdm(range(n_total), desc=f"V2 {target_name}", unit="fr"):
            f_idx = start_frame_idx + k
            t_sec = f_idx / float(FPS)
            entry = _scene_for_time(t_sec, timeline)
            eng = str(entry["engine"]).upper()

            if prev_engine is not None and eng != prev_engine:
                is_hard = (str(entry.get("transition", "")) == "light_portal")
                camera.on_scene_cut(hard=is_hard)
                fx.feedback_buf[:] = 0.0
                if cached_clean is not None and not is_canvas_loop:
                    transition_buf = cached_clean.copy()
                    trans_mode = str(entry.get("transition", "additive_crossfade"))
                    trans_total = 14 if trans_mode in ("light_portal", "additive_crossfade", "camera_zoom_drift", "particle_dissolve") else 8
                    trans_left = trans_total

            stems = _stems_at(f_idx)
            frame, sec_pal = _render_frame_v2(
                mv, fx, camera, pal_engine, lyrics_v2, entry, events,
                t_sec, FPS, stems, postfx_cfg, enable_lyrics=use_lyrics, fg_dust=fg_dust,
            )
            cached_clean = frame

            if trans_left > 0 and transition_buf is not None:
                p_tr = 1.0 - (trans_left / float(max(trans_total, 1)))
                frame = TransitionEngine.blend(
                    transition_buf, frame, p_tr, mode=trans_mode,
                    kick=stems["drums"], accent_bgr=sec_pal["accent"],
                )
                trans_left -= 1

            if use_lyrics:
                frame = lyrics_v2.draw(frame, t_sec, vocal=stems["vocals"], accent_bgr=sec_pal["accent"])

            if watermark:
                frame = draw_discreet_watermark(frame, watermark)

            prev_engine = eng

            if is_canvas_loop:
                if k < loop_xf_frames:
                    head_buf.append(frame)
                elif k < n_main:
                    canvas_frames.append(frame)
                else:
                    tail_buf.append(frame)
            else:
                writer.write(frame)

        # Seamless cyclic loop stitching for Spotify Canvas (exact 8.0s loop!)
        if is_canvas_loop:
            final_head = []
            for j in range(len(head_buf)):
                if j < len(tail_buf):
                    alpha = (j + 1) / float(len(head_buf) + 1)
                    s = alpha * alpha * (3.0 - 2.0 * alpha)
                    blended = cv2.addWeighted(tail_buf[j], 1.0 - s, head_buf[j], s, 0)
                    final_head.append(blended)
                else:
                    final_head.append(head_buf[j])
            all_canvas = final_head + canvas_frames
            with FFmpegPipeWriter(out_path, W, H, fps=FPS, audio_path=None, crf=CRF, maxrate=MAXRATE, bufsize="20M") as cw:
                for fr in all_canvas:
                    cw.write(fr)
    finally:
        if writer is not None:
            writer.release()

    el = max(0.01, time.time() - t0_wall)
    print(f"[OK] Exportado {out_path} ({n_main} frames en {el:.1f}s -> {n_main/el:.2f} fps)")
    return out_path


def init_client_project(args):
    """Scaffolds a ready-to-render client project.json in 10 seconds."""
    preset_key = args.preset if args.preset in COMMERCIAL_PRESETS else "lunar_physics"
    p_def = COMMERCIAL_PRESETS[preset_key]
    pal = dict(p_def["palette"])
    extract_flag = False
    if args.cover and os.path.exists(args.cover):
        pal = extract_palette_from_cover(args.cover)
        extract_flag = True
        print(f"[PaletteExtractor] Paleta extraida de portada {args.cover}: {pal}")

    slug = "".join(c if c.isalnum() else "_" for c in f"{args.init_client[0]}_{args.init_client[1]}").strip("_").lower()
    cfg = {
        "schema_version": "2.0",
        "preset": preset_key,
        "project": {
            "artist": args.init_client[0],
            "title": args.init_client[1],
            "audio_path": args.init_client[2],
            "cover_art_path": args.cover or "",
            "lyrics_path": args.lyrics or "",
            "output_dir": f"RENDERS/{slug}_v2",
            "seed": 42,
        },
        "palette": {
            "mode": "cover_auto" if extract_flag else "locked",
            "extract_from_cover": extract_flag,
            **pal,
        },
        "typography": {
            "enabled": bool(args.lyrics),
            **p_def["typography"],
            "max_lines": 2,
            "balanced_wrap": True,
        },
        "direction": {
            "allowed_engines": list(p_def["allowed_engines"]),
            "transitions": {
                "default": ["additive_crossfade", "camera_zoom_drift", "particle_dissolve"],
                "structural_only": ["shockwave_burst"],
                "structural_timestamps": [],
            },
        },
        "postfx": dict(p_def["postfx"]),
        "exports": {
            "master_16x9":     {"width": 1920, "height": 1080, "fps": 24, "lyrics": bool(args.lyrics), "crf": 18, "maxrate": "14M"},
            "visualizer_16x9": {"width": 1920, "height": 1080, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "14M"},
            "reel_9x16":       {"width": 1080, "height": 1920, "fps": 24, "start": args.chorus_start, "duration": 15.0, "lyrics": False},
            "spotify_canvas":  {"width": 1080, "height": 1920, "fps": 24, "start": args.chorus_start + 2.0, "duration": 8.0, "loop_crossfade": 1.2, "lyrics": False},
            "preview":         {"width": 1280, "height": 720,  "fps": 24, "start": max(0.0, args.chorus_start - 8.0), "duration": 22.0, "watermark": f"PREVIEW - {args.init_client[0].upper()}"},
        },
    }
    out_json = args.out or os.path.join("projects", f"{slug}_v2.json")
    os.makedirs(os.path.dirname(os.path.abspath(out_json)), exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    print(f"[OK] Proyecto de cliente creado en: {out_json}")
    print(f"Siguiente paso: python cosmic_v2.py {out_json} --target preview")


def main():
    ap = argparse.ArgumentParser(description="Cosmic-Generator V2 Commercial Studio — Multi-Format Visualizer & Lyric Engine")
    ap.add_argument("config", nargs="?", default=None, help="Ruta a project.json (o .yaml)")
    ap.add_argument("--target", choices=["preview", "master_16x9", "visualizer_16x9", "reel_9x16", "spotify_canvas", "all"], default="preview")
    ap.add_argument("--preview", action="store_true", help="Atajo para --target preview (720p con marca de agua)")
    ap.add_argument("--no-lyrics", action="store_true", help="Desactivar letras (visualizer puro)")
    ap.add_argument("--no-audio", action="store_true", help="Exportar video sin audio")
    ap.add_argument("--preset", choices=list(COMMERCIAL_PRESETS.keys()), default=None)
    ap.add_argument("--font", default=None, help="Override de fuente editorial (editorial_clean, editorial_light, editorial_serif, classic_serif)")
    ap.add_argument("--style", default=None, help="Override de estilo tipografico (editorial_drift, editorial_serif, minimal_lower_third)")
    ap.add_argument("--start-sec", type=float, default=None)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--width", type=int, default=None)
    ap.add_argument("--height", type=int, default=None)
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--output", default=None)
    # Client scaffolding wizard
    ap.add_argument("--init-client", nargs=3, metavar=("ARTIST", "TITLE", "AUDIO_PATH"), default=None,
                    help="Genera un project.json comercial listo para usar")
    ap.add_argument("--cover", default=None, help="Portada del single para extraer paleta automatica")
    ap.add_argument("--lyrics", default=None, help="Ruta a archivo .json o .lrc de letras")
    ap.add_argument("--chorus-start", type=float, default=55.0, help="Segundo de inicio del estribillo (para Reels/Canvas)")
    ap.add_argument("--out", default=None, help="Ruta de salida para --init-client")

    args = ap.parse_args()
    if args.init_client:
        init_client_project(args)
        return

    if not args.config:
        ap.error("Debes pasar la ruta a un project.json (ej. projects/chica_lunar_v2.json) o usar --init-client.")

    raw_cfg = load_project_config(args.config)
    cfg = resolve_project_cfg(raw_cfg, preset_override=args.preset)
    proj = cfg["project"]
    audio_path = proj.get("audio_path", "")
    cover_path = proj.get("cover_art_path", "")
    lyrics_path = proj.get("lyrics_path", "")

    pal_engine = LockedPaletteEngine(cfg["palette"], cover_art_path=cover_path)

    typo = cfg["typography"]
    lyrics_v2 = None
    if typo.get("enabled", True) and lyrics_path and os.path.exists(lyrics_path) and not args.no_lyrics:
        lyrics_v2 = EditorialLyricsV2(
            lyrics_path=lyrics_path,
            style=args.style or typo.get("style", "editorial_drift"),
            font_key=args.font or typo.get("font", "editorial_clean"),
            tracking=float(typo.get("tracking", 0.14)),
            case=str(typo.get("case", "upper")),
            position=str(typo.get("position", "center_lower")),
            max_lines=int(typo.get("max_lines", 2)),
            text_color_bgr=pal_engine.text_color,
            accent_color_bgr=pal_engine.accent,
        )
        print(f"[LyricsV2] {len(lyrics_v2.segments)} frases cargadas ({lyrics_v2.style} / {lyrics_v2.font_key})")
        for w_msg in lyrics_v2.warnings:
            print(f"  [LyricsV2 WARNING] {w_msg}")

    fps_ref = int(args.fps or 24)
    if audio_path and os.path.exists(audio_path):
        from audio.audio_analyzer import analizar_audio_v5
        audio_data = analizar_audio_v5(audio_path, fps=fps_ref, auto_stems=True)
        duration = float(audio_data.get("total_frames", 228 * fps_ref)) / float(fps_ref)
    else:
        print("[Aviso] Audio no encontrado en ruta; usando curvas sinteticas de demostracion (228s).")
        audio_data = _synth_audio_data(228.0, fps_ref)
        duration = 228.0

    schedule = build_v2_timeline_and_events(
        cfg, audio_data, fps=fps_ref, duration=duration,
        lyrics_segments=(lyrics_v2.segments if lyrics_v2 else None),
    )
    print(f"[DirectorV2] {len(schedule['timeline'])} escenas curadas | {len(schedule['events'])} eventos estructurales (BPM={schedule['bpm']})")

    target = "preview" if args.preview else args.target
    targets = ["master_16x9", "reel_9x16", "spotify_canvas"] if target == "all" else [target]
    overrides = {
        "no_lyrics": args.no_lyrics,
        "no_audio": args.no_audio,
        "start_sec": args.start_sec,
        "duration": args.duration,
        "width": args.width,
        "height": args.height,
        "fps": args.fps,
        "output": args.output if len(targets) == 1 else None,
    }
    for tgt in targets:
        render_v2_target(cfg, tgt, audio_data, schedule, pal_engine, lyrics_v2, audio_path, overrides=overrides)


if __name__ == "__main__":
    main()
