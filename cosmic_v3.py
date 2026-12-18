#!/usr/bin/env python3
"""
(C) Rebeldia Cosmica | Cosmic-Generator V4.0 Modular Studio / V3.8.3 Sync-Lock CLI
100% Song-Invariant Synesthetic Audiovisual Music Video Engine.
"""
from __future__ import annotations

import argparse
import os
import random
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from audio.lyric_synesthetic_brain import LyricSynestheticBrain
from audio.lyrics_v2 import validate_and_load_lyrics
from audio.word_aligner_v35 import ensure_precision_word_timestamps
from core.neural_manifold import enrich_audio_data_with_ml
from core.palette_engine import COMMERCIAL_PRESETS, LockedPaletteEngine
from core.synesthetic_ai_brain import ALL_20_ENGINES, compose_v3_synesthetic_plan
from pipeline.chunk_renderer import render_target_modular
from pipeline.config_presets import (
    AUDIO_EXTS,
    build_default_project_cfg,
    discover_best_vocals_wav,
    load_project_config,
    pick_auto_preview_window,
    resolve_palette_and_postfx,
    slugify,
)
from pipeline.frame_engine import render_frame_v3 as _render_frame_v3
from pipeline.frame_engine import render_single_engine_layer as _render_single_engine_layer
from pipeline.frame_engine import scene_for_time as _scene_for_time
from render.stable.render_v3_cinema import _synth_audio_data


def _pick_auto_preview_window(plan: dict, duration: float, default_dur: float = 28.0) -> tuple:
    return pick_auto_preview_window(plan, duration, default_dur)


def render_v3_target(
    cfg: dict,
    target_name: str,
    audio_data: dict,
    plan: dict,
    pal_engine: LockedPaletteEngine,
    lyrics_engine,
    audio_path: str,
    overrides: dict = None,
    workers: int = 1,
) -> str:
    ov = dict(overrides or {})
    proj = cfg.get("project", {})
    lrc_path = proj.get("lyrics_path") or ""
    lrc_mode = ov.get("lyrics_mode") or "kinetic"
    pal_cfg = {
        "base_bg": pal_engine.base_bg,
        "primary": pal_engine.primary,
        "secondary": pal_engine.secondary,
        "accent": pal_engine.accent,
        "text_color": pal_engine.text_color,
        "section_evolution": pal_engine.evolution,
    }
    res = render_target_modular(
        cfg=cfg,
        target_name=target_name,
        audio_data=audio_data,
        plan=plan,
        pal_cfg=pal_cfg,
        lyrics_path=lrc_path if lyrics_engine is not None else None,
        lyrics_mode=lrc_mode,
        audio_path=audio_path,
        overrides=ov,
        workers=workers,
        show_tqdm=True,
    )
    return res["out_path"]


def main():
    ap = argparse.ArgumentParser(description="Cosmic-Generator V4.0 Modular / V3.8.3 Sync-Lock CLI")
    ap.add_argument("input", help="Cualquier archivo de audio (.wav/.flac/.mp3) O un project.json")
    ap.add_argument("--target", choices=["preview", "master_16x9", "visualizer_16x9", "reel_9x16", "reel_preview", "reel_pack", "spotify_canvas", "all"], default="preview")
    ap.add_argument("--preview", action="store_true", help="Atajo para --target preview")
    ap.add_argument("--audit-only", action="store_true", help="Corre el Cerebro Sinestesico, guarda director_plan.json y muestra auditoria sin renderizar")
    ap.add_argument("--ai-director", action="store_true", help="Activa co-director semantico hibrido opcional (Gemini/Ollama)")
    ap.add_argument("--preset", choices=["auto"] + list(COMMERCIAL_PRESETS.keys()), default=None, help="Paleta: 'auto' o preset fijo")
    ap.add_argument("--lyrics", default=None, help="Ruta opcional a letras .json o .lrc")
    ap.add_argument("--vocals-wav", default=None, help="Ruta explicita a stem vocal limpio de estudio (ej. STEMS/04_Voces.wav)")
    ap.add_argument("--realign-lyrics", action="store_true", help="Fuerza alineacion palabra-por-palabra CTC 20 ms sobre stem vocal")
    ap.add_argument("--lyrics-mode", choices=["kinetic", "editorial"], default=None, help="Tipografia cinetica V3 (default) o editorial V2")
    ap.add_argument("--outro-card", action="store_true", help="Agrega Outro Branding Card de 3s al final del video")
    ap.add_argument("--art-mode", choices=["auto", "cinema_hdr", "analog_cel"], default="auto")
    ap.add_argument("--neon", choices=["low", "medium", "high", "ultra"], default="high")
    ap.add_argument("--workers", type=int, default=1, help="Cantidad de procesos paralelos por chunks alineados a escenas (ej. --workers 4)")
    ap.add_argument("--no-lyrics", action="store_true")
    ap.add_argument("--no-hybrids", action="store_true", help="Desactiva la superposicion multi-stem de 2 capas")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--cover", default=None, help="Portada opcional para extraer paleta")
    ap.add_argument("--artist", default=None)
    ap.add_argument("--seed", type=int, default=None, help="Semilla aleatoria opcional (aleatoria por defecto)")
    ap.add_argument("--start-sec", type=float, default=None)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--width", type=int, default=None)
    ap.add_argument("--height", type=int, default=None)
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--output", default=None)

    args = ap.parse_args()
    inp = args.input
    run_seed = int(args.seed) if args.seed is not None else random.randint(10000, 999999)

    if inp.lower().endswith(AUDIO_EXTS):
        cfg = build_default_project_cfg(
            audio_path=inp,
            artist=args.artist or "",
            lyrics_path=args.lyrics or "",
            vocals_wav=args.vocals_wav or "",
            cover_art_path=args.cover or "",
            preset=args.preset or "auto",
            seed=run_seed,
            neon=args.neon,
            art_mode=args.art_mode,
        )
    else:
        cfg = load_project_config(inp)
        if args.lyrics:
            cfg.setdefault("project", {})["lyrics_path"] = args.lyrics
        if args.vocals_wav:
            cfg.setdefault("project", {})["vocals_wav"] = args.vocals_wav
        if args.cover:
            cfg.setdefault("project", {})["cover_art_path"] = args.cover
            cfg.setdefault("palette", {})["extract_from_cover"] = True
            cfg["palette"]["mode"] = "cover_auto"

    proj = cfg.setdefault("project", {})
    proj["seed"] = run_seed
    audio_path = proj.get("audio_path", "")
    cover_path = proj.get("cover_art_path", "")
    lyrics_path = proj.get("lyrics_path", "")
    slug = slugify(proj.get("title", "project"))
    out_dir = proj.get("output_dir", os.path.join("RENDERS", f"{slug}_v4"))
    os.makedirs(out_dir, exist_ok=True)

    print(f"[Seed Aleatorio V4.0] seed={run_seed} (usa --seed {run_seed} para reproducir esta corrida)")

    fps_ref = int(args.fps or 24)
    if audio_path and os.path.exists(audio_path):
        from audio.audio_analyzer import analizar_audio_v5
        audio_data = analizar_audio_v5(audio_path, fps=fps_ref, auto_stems=True)
        duration = float(audio_data.get("total_frames", 228 * fps_ref)) / float(fps_ref)
    else:
        print("[Aviso] Audio no encontrado en ruta; usando curvas sinteticas de demostracion (228s).")
        duration = 228.0
        audio_data = enrich_audio_data_with_ml(_synth_audio_data(duration, fps_ref), fps=fps_ref)

    if lyrics_path and os.path.exists(lyrics_path) and not args.no_lyrics:
        vocals_wav = discover_best_vocals_wav(
            explicit_vocals=args.vocals_wav,
            proj_meta=proj,
            audio_data=audio_data,
            audio_path=audio_path,
        )
        print(f"[WordAligner V4.0] Stem vocal elegido: {vocals_wav or '(ninguno)'}")
        lyrics_path, align_rep = ensure_precision_word_timestamps(
            lyrics_path, vocals_wav, cache_dir=out_dir, force_realign=bool(args.realign_lyrics)
        )
        proj["lyrics_path"] = lyrics_path
        print(f"[WordAligner V4.0] Letras activas: {lyrics_path} | {align_rep}")

    raw_lrc_segs, _ = validate_and_load_lyrics(lyrics_path) if (lyrics_path and os.path.exists(lyrics_path)) else ([], [])

    allowed = cfg.get("direction", {}).get("allowed_engines") or list(ALL_20_ENGINES)
    plan_path = os.path.join(out_dir, "director_plan.json")
    plan = compose_v3_synesthetic_plan(
        audio_data=audio_data,
        fps=fps_ref,
        duration=duration,
        allowed_engines=allowed,
        lyrics_segments=raw_lrc_segs,
        use_ai_director=bool(args.ai_director),
        save_plan_path=plan_path,
        seed=run_seed,
    )

    aud = plan["audit"]
    print(f"\n=== [Cerebro Sinestesico V4.0] Plan guardado en: {plan_path} ===")
    print(f"  Modo semantico: {plan['semantic_mode']} | BPM={plan['bpm']} | Compases={plan['bar_count']} | Secciones SSM={len(plan['sections'])}")
    print(f"  Auditoria: PASSED={aud['passed']} | Escenas={aud['total_scenes']} | Motores unicos={aud['unique_engines_used']}/22 | Entropia={aud['shannon_entropy']}")
    print(f"  Beat-Lock Error: media={aud['beat_lock_mean_err_ms']}ms, max={aud['beat_lock_max_err_ms']}ms | Repeticiones seguidas={aud['consecutive_repeats']}")

    pal_cfg, postfx_cfg = resolve_palette_and_postfx(
        cfg, plan, preset_choice=args.preset, cover_path=cover_path, neon=args.neon,
    )
    cfg["postfx"] = postfx_cfg

    lrc_mode = str(args.lyrics_mode or "kinetic").lower()
    if lyrics_path and os.path.exists(lyrics_path) and not args.no_lyrics and lrc_mode != "editorial":
        lbrain = LyricSynestheticBrain(
            lyrics_path=lyrics_path, audio_data=audio_data, fps=fps_ref,
            visual_plan=plan, save_plan_path=os.path.join(out_dir, "lyric_director_plan.json"),
        )
        la = lbrain.audit
        print(f"  Auditoria Letras: PASSED={la.get('passed')} | Frases={la.get('total_phrases')} | Hooks={la.get('hook_phrases')}")

    if args.audit_only:
        print("\n[Audit-Only] Plan completo verificado. Listo para renderizar.")
        return

    req_target = "preview" if args.preview else args.target
    if req_target == "reel_pack":
        from pipeline.config_presets import pick_best_reel_hooks
        hooks = pick_best_reel_hooks(plan, float(plan.get("duration", 180.0)), clip_duration=20.0, count=3)
        out_dir = cfg.get("project", {}).get("output_dir", "RENDERS")
        slug = "".join(c if c.isalnum() else "_" for c in cfg.get("project", {}).get("title", "project")).strip("_").lower()
        for hi, hk in enumerate(hooks, 1):
            render_target_modular(
                cfg=cfg,
                target_name="reel_9x16",
                audio_data=audio_data,
                plan=plan,
                pal_cfg=pal_cfg,
                lyrics_path=active_lyrics,
                lyrics_mode=lyrics_mode,
                audio_path=audio_path,
                overrides={
                    "width": args.width,
                    "height": args.height,
                    "fps": args.fps,
                    "start_sec": float(hk["start"]),
                    "duration": float(hk["duration"]),
                    "no_lyrics": args.no_lyrics,
                    "no_audio": args.no_audio,
                    "output": os.path.join(out_dir, f"{slug}_reel_hook{hi}.mp4"),
                    "art_mode": args.art_mode,
                    "enable_hybrids": (not args.no_hybrids),
                    "seed": run_seed,
                    "outro_card": bool(args.outro_card or cfg.get("exports", {}).get("reel_9x16", {}).get("outro_card", False)),
                },
                workers=args.workers,
            )
        return

    targets = ["preview", "master_16x9", "reel_9x16", "spotify_canvas"] if req_target == "all" else [req_target]
    overrides = {
        "width": args.width,
        "height": args.height,
        "fps": args.fps,
        "start_sec": args.start_sec,
        "duration": args.duration,
        "no_lyrics": args.no_lyrics,
        "no_audio": args.no_audio,
        "output": args.output if len(targets) == 1 else None,
        "art_mode": args.art_mode,
        "enable_hybrids": (not args.no_hybrids),
        "seed": run_seed,
        "outro_card": bool(args.outro_card),
    }

    for tgt in targets:
        render_target_modular(
            cfg=cfg,
            target_name=tgt,
            audio_data=audio_data,
            plan=plan,
            pal_cfg=pal_cfg,
            lyrics_path=lyrics_path if not args.no_lyrics else None,
            lyrics_mode=lrc_mode,
            audio_path=audio_path,
            overrides=overrides,
            workers=max(1, int(args.workers)),
            show_tqdm=True,
        )


if __name__ == "__main__":
    main()
