#!/usr/bin/env python3
# (C) Rebeldia Cosmica | Cosmic-Generator V3 Sinestesica
# 100% Song-Invariant Audiovisual Physics Generator powered by the 4-Layer Synesthetic AI Brain:
#   - Works directly on ANY audio file (zero config needed!):
#       python cosmic_v3.py "any_song.wav" --target preview
#   - Or with any project.json (optional overrides):
#       python cosmic_v3.py projects/chica_lunar_v3_auto.json --target preview
#   - Exact Beat-Lock & Phrase-Lock cuts via Self-Similarity Matrix + Global Viterbi DP over 20 engines
#   - Dedicated non-plastic high-art optical shaders (GS isolines, KS dark plasma, Lenia bio, Sharp Moire)
#   - Artistic Kinetic Typography V3 driven by real `vocals` stem energy (Hero words, 4 layouts, spatial echo)
#   - Multi-format native exporter: preview (720p), master_16x9, visualizer_16x9, reel_9x16, spotify_canvas, all

import argparse
import json
import os
import sys
import time
import cv2
import numpy as np

try:
    from tqdm import tqdm
except ImportError:
    def tqdm(it, **kw):
        return it

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from core.astrophysics_worlds import ASTROPHYSICS_ENGINES
from core.cinema_camera import CinemaCamera, pick_camera_mode_for_scene
from core.cinema_postfx import CinemaPostFX, TransitionEngine
from core.cinema_worlds_v22 import CINEMA_WORLDS_V22, ForegroundParallaxDust
from core.auteur_worlds import AUTEUR_WORLDS_V34
from core.auteur_fx import (
    compute_4act_palette,
    seed_engine_from_prev_frame,
    apply_analog_cel_70s,
    apply_shared_rack_focus,
    compute_time_dilation,
)
from core.event_director import event_alpha
from core.palette_engine import COMMERCIAL_PRESETS, LockedPaletteEngine
from core.synesthetic_ai_brain import ALL_20_ENGINES, compose_v3_synesthetic_plan
from core.neural_manifold import enrich_audio_data_with_ml
from core.video_utils import FFmpegPipeWriter
from audio.lyrics_v2 import EditorialLyricsV2, validate_and_load_lyrics
from audio.lyrics_kinetic_v3 import KineticLyricsV3
from audio.lyric_synesthetic_brain import LyricSynestheticBrain
from audio.word_aligner_v35 import ensure_precision_word_timestamps
from cosmic_v2 import draw_discreet_watermark, load_project_config
from render.stable.render_v3_cinema import PhysicsMultiverseV4, _synth_audio_data


AUDIO_EXTS = (".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aac")


def _auto_build_cfg_from_audio(audio_path: str, args) -> dict:
    """Zero-config scaffolding when the user passes ANY raw audio file directly."""
    base_title = os.path.splitext(os.path.basename(audio_path))[0]
    slug = "".join(c if c.isalnum() else "_" for c in base_title).strip("_").lower() or "track"
    return {
        "schema_version": "3.0",
        "preset": args.preset or "auto",
        "project": {
            "artist": args.artist or "Cosmic Studio",
            "title": base_title,
            "audio_path": audio_path,
            "cover_art_path": args.cover or "",
            "lyrics_path": args.lyrics or "",
            "output_dir": os.path.join("RENDERS", f"{slug}_v3"),
            "seed": int(args.seed),
        },
        "palette": {
            "mode": "cover_auto" if (args.cover and os.path.exists(args.cover)) else (
                "auto_synesthetic" if (not args.preset or args.preset == "auto") else "locked"
            ),
            "extract_from_cover": bool(args.cover and os.path.exists(args.cover)),
        },
        "typography": {
            "enabled": bool(args.lyrics),
            "mode": args.lyrics_mode or "kinetic",
            "primary_font": "geometric_bold",
            "hero_font": "editorial_italic",
            "light_font": "editorial_clean",
            "case": "upper",
            "tracking": 0.13,
            "max_lines": 2,
        },
        "direction": {
            "autonomous": True,
            "allowed_engines": list(ALL_20_ENGINES),
        },
        "postfx": {
            "film_grain": 0.032,
            "vignette": 0.28,
            "bloom_strength": 0.52,
            "atmosphere_glow": 0.14,
            "chromatic_aberration": 0.14,
            "neon_vibrancy": 1.32,
        },
        "exports": {},
    }


def _scene_for_time(t_sec: float, timeline: list) -> dict:
    for sc in timeline:
        if float(sc["start"]) <= t_sec < float(sc["end"]):
            return sc
    return timeline[-1]


def _pick_auto_preview_window(plan: dict, duration: float, default_dur: float = 28.0) -> tuple:
    """
    100% Song-Invariant preview window selector:
    Finds the song's first discovered Chorus drop (structural_hit) and frames 8s of pre-drop buildup
    + 20s of the chorus explosion so any song's preview immediately showcases its dynamic arc!
    """
    secs = plan.get("sections") or []
    drops = [s for s in secs if s.get("structural_hit") and s["start"] >= 8.0]
    if drops:
        drop_t = float(drops[0]["start"])
        st = max(0.0, drop_t - 8.0)
        return round(st, 2), min(default_dur, max(8.0, duration - st))
    choruses = [s for s in secs if s.get("role") == "chorus" and s["start"] >= 6.0]
    if choruses:
        st = max(0.0, float(choruses[0]["start"]) - 6.0)
        return round(st, 2), min(default_dur, max(8.0, duration - st))
    st = min(max(0.0, duration * 0.22), max(0.0, duration - default_dur))
    return round(st, 2), min(default_dur, max(8.0, duration - st))


def _render_frame_v3(
    mv: PhysicsMultiverseV4,
    fx: CinemaPostFX,
    camera: CinemaCamera,
    pal_engine: LockedPaletteEngine,
    entry: dict,
    events: list,
    t_sec: float,
    fps: int,
    stems: dict,
    postfx_cfg: dict,
    cam_intensity: float = 0.92,
    fg_dust=None,
    sim_t: float = None,
    time_dilation: dict = None,
    art_mode: str = "cinema_hdr",
    rack_focus_amt: float = 0.0,
) -> tuple:
    """Renders one V3 Sinestesica frame with exact beat reactivity, dedicated non-plastic shaders & leitmotiv escalation."""
    engine = str(entry.get("engine", "SPACETIME_FABRIC")).upper()
    section_role = str(entry.get("section_role", entry.get("section", "verse")))
    escalation = float(entry.get("escalation", 1.0))

    drums = float(stems.get("drums", 0.35))
    bass = float(stems.get("bass", 0.45))
    vocal = float(stems.get("vocals", 0.35))
    other = float(stems.get("other", 0.40))
    tension = float(stems.get("tension", entry.get("tension", 0.45)))
    drums_hit = float(stems.get("drums_hit", 0.0))
    bass_punch = float(stems.get("bass_punch", 0.0))
    vocal_attack = float(stems.get("vocal_attack", 0.0))
    chord_change = float(stems.get("chord_change", 0.0))
    dom_note = int(stems.get("dom_note", 0))
    beat_phase = float(stems.get("beat_phase", 0.0))
    kick_hit = float(stems.get("kick_hit", drums_hit))
    snare_hit = float(stems.get("snare_hit", drums_hit * 0.65))
    hihat_shimmer = float(stems.get("hihat_shimmer", other))
    vocal_f0 = float(stems.get("vocal_f0", 0.5))
    latent_z = (
        float(stems.get("latent_z1", 0.0)),
        float(stems.get("latent_z2", 0.0)),
        float(stems.get("latent_z3", 0.0)),
    )

    energy = float(np.clip((0.35 * drums + 0.30 * bass + 0.15 * vocal + 0.20 * other) * escalation, 0.0, 1.0))
    # Pre-drop suspension detector: sustained vocals/other while drums pull back
    suspension = float(np.clip((vocal * 0.65 + other * 0.35 - drums * 0.95) * 1.45, 0.0, 1.0))

    base_sec_pal = pal_engine.section_palette(section_role, energy=energy)
    color_act = str(entry.get("color_act", "act_2_eruption"))
    sec_pal = compute_4act_palette(base_sec_pal, act_name=color_act, act_blend=1.0, energy=energy)
    acc_bgr = sec_pal["accent"]

    # Dilated physical simulation time (slow-motion contraction before drops -> 150% surge on drop!)
    td = time_dilation or {"time_scale": 1.0, "anticipation": 0.0, "release_surge": 0.0}
    t_phys = float(t_sec if sim_t is None else sim_t)
    dt_eff = (1.0 / float(fps)) * float(td["time_scale"])
    ant_lvl = float(td["anticipation"])
    eff_suspension = max(suspension, ant_lvl * 0.85)

    # 1. Core physics engine render (all 20 engines supported with dedicated high-art non-plastic shaders!)
    all_native = {**ASTROPHYSICS_ENGINES, **CINEMA_WORLDS_V22, **AUTEUR_WORLDS_V34}
    if engine in all_native:
        world = mv._astro_worlds.get(engine)
        if world is None:
            world = all_native[engine](mv.w, mv.h, seed=mv._seed)
            mv._astro_worlds[engine] = world
        kwargs = dict(
            t=t_phys, drums=drums, bass=bass, vocals=vocal, other=other, tension=tension,
            drums_hit=drums_hit, accent_bgr=acc_bgr, palette_bgr=sec_pal, skip_finish=False,
        )
        if engine in ("SPACETIME_FABRIC", "CHLADNI_CYMATICS", "QUANTUM_ORBITALS", "SYNAPTIC_ORIGAMI", "PRISMATIC_CRYSTAL_CAUSTICS",
                      "LIGHT_GATE_TUNNEL", "MIRROR_FEEDBACK_CHAMBER", "EVENT_HORIZON_REFLECTION"):
            kwargs["bass_punch"] = bass_punch
            kwargs["chord_change"] = chord_change
        if engine in ("LIGHT_GATE_TUNNEL", "MIRROR_FEEDBACK_CHAMBER", "EVENT_HORIZON_REFLECTION"):
            kwargs["suspension"] = suspension
        if engine == "CHLADNI_CYMATICS":
            kwargs["dom_note"] = dom_note
        if engine == "CURL_SPIRITS":
            kwargs["vocal_attack"] = vocal_attack
        if engine in ("SPACETIME_FABRIC", "QUANTUM_ORBITALS", "SYNAPTIC_ORIGAMI", "PRISMATIC_CRYSTAL_CAUSTICS"):
            kwargs["kick_hit"] = kick_hit
            kwargs["snare_hit"] = snare_hit
            kwargs["hihat_shimmer"] = hihat_shimmer
            kwargs["vocal_f0"] = vocal_f0
            kwargs["latent_z"] = latent_z
        frame = world.step_and_render(**kwargs)
        fx.feedback_buf = frame.astype(np.float32)
    else:
        act_i = 2 if escalation > 1.12 else (1 if section_role == "chorus" else 0)
        f_idx_est = max(0, int(round(t_sec * fps)))
        frame = mv.render_engine(
            engine=engine,
            cmap_name="magma",
            t=t_phys,
            frame_idx=f_idx_est,
            kick=drums,
            harm=other,
            cymbals=other,
            beat_phase=beat_phase,
            act_idx=act_i,
            cinema_fx=fx,
            relief_strength=0.45,
            kaleido=False,
            accent_bgr=acc_bgr,
            palette_key="obsidian_magenta",
            optics_mode="curated",
            stems=stems,
            locked_palette_engine=pal_engine,
            sec_pal=sec_pal,
        )
        # Subtle trail continuity only for chaos/fractal point clouds; crisp shaders stay clean!
        if engine in ("CLIFFORD", "CHAOS", "IFS"):
            frame = fx.smooth_hdr_feedback(frame, decay=0.22 + other * 0.10, zoom=1.003)
        elif engine in ("GS", "KS", "LENIA", "WAVE"):
            frame = fx.smooth_hdr_feedback(frame, decay=0.06, zoom=1.001)
        else:
            fx.feedback_buf = frame.astype(np.float32)

    # 2. Spring-damper camera with Leitmotiv Escalation & Pre-Drop Suspension
    s_start = float(entry.get("start", 0.0))
    s_end = float(entry.get("end", s_start + 6.0))
    phrase_half = 1 if (t_sec >= 0.5 * (s_start + s_end) and (s_end - s_start) >= 5.0) else 0
    cam_mode = pick_camera_mode_for_scene(engine, tension, kaleido=False, phrase_half=phrase_half)
    if cam_intensity > 0.01:
        # Keep SPACETIME_FABRIC horizon open & anti-aliased (avoid double-zooming its fine 3D lattice!)
        orig_int = camera.intensity
        if engine == "SPACETIME_FABRIC":
            camera.intensity = min(orig_int, 0.42)
        frame = camera.step_and_apply(
            frame, t=t_phys, dt=dt_eff,
            drums=max(drums, drums_hit * 0.80), bass=bass, vocals=vocal, other=other,
            tension=tension, mode=cam_mode, suspension=eff_suspension,
            kick_hit=kick_hit, snare_hit=snare_hit, latent_z=latent_z,
        )
        camera.intensity = orig_int

    # 3. Structural-only phenomena (discovered drops + climax 4D tesseract)
    if events:
        ev, ev_a = event_alpha(events, t_sec, kinds={"shockwave_burst", "tesseract"})
        if ev is not None and ev_a > 0.01:
            ev_dur = max(0.2, float(ev["end"]) - float(ev["start"]))
            ev_prog = float(np.clip((t_sec - float(ev["start"])) / ev_dur, 0.0, 1.0))
            eff_str = float(ev_a) * (0.58 if ev["type"] == "shockwave_burst" else 0.78)
            frame = fx.render_tangent_lines_and_eclipse(
                frame, t_sec, int(ev.get("style_act", 1)), drums, other, vocal, beat_phase,
                show_tesseract=(ev["type"] == "tesseract"),
                phenomenon_type=ev["type"],
                accent_bgr=acc_bgr,
                strength=eff_str,
                event_progress=ev_prog,
            )

    # 4. Crisp beat-locked micro-pulse on strong drum hits (makes the rhythm physically palpable!)
    if drums_hit > 0.58 and suspension < 0.25:
        pulse_g = 1.0 + (drums_hit - 0.52) * 0.24
        frame = np.clip(frame.astype(np.float32) * pulse_g, 0, 255).astype(np.uint8)

    # 5. Cinematic Post-FX + Foreground Parallax Dust + Neon Vibrancy
    act_cfg = {
        "tint": None,
        "tint_mix": 0.0,
        "accent": acc_bgr,
        "contrast": 1.14,
        "bloom": float(postfx_cfg.get("bloom_strength", 0.52)) * min(1.18, escalation),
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
        grain=float(postfx_cfg.get("film_grain", 0.032)),
        fisheye_kick=0.0,
        moire_scale=0.0,
        preserve_optical_color=True,
        ca_strength=float(postfx_cfg.get("chromatic_aberration", 0.14)),
        bloom_scale=0.38,
        atmosphere_glow=float(postfx_cfg.get("atmosphere_glow", 0.14)) * (sec_pal["atmosphere"] / 0.14),
        base_bg_bgr=sec_pal["base_bg"],
        secondary_bgr=sec_pal["secondary"],
    )
    # V3.2 Controlled Palette-Locked Liquid Psychedelia (guitars/other + latent_z3 + snare dispersion!)
    psych_lvl = float(entry.get("psychedelia", 0.38)) * float(postfx_cfg.get("psychedelia_gain", 1.0))
    if psych_lvl > 0.05 and suspension < 0.45:
        frame = fx.apply_psychedelic_liquid_layer(
            frame, t=t_sec, other=other, snare_hit=snare_hit, kick_hit=kick_hit,
            latent_z=latent_z, palette_bgr=sec_pal, strength=psych_lvl,
        )

    if fg_dust is not None:
        frame = fg_dust.step_and_composite(
            frame, t=t_sec, dt=1.0 / float(fps), drums=drums, vocals=vocal,
            hihat_shimmer=hihat_shimmer, palette_bgr=sec_pal,
        )

    neon_vib = float(postfx_cfg.get("neon_vibrancy", 1.32)) * (0.96 + 0.08 * min(1.3, escalation))
    if abs(neon_vib - 1.0) >= 0.03:
        frame = pal_engine.apply_neon_vibrancy(frame, vibrancy=neon_vib, sec_pal=sec_pal)
    if max(kick_hit, snare_hit) > 0.60 and suspension < 0.25:
        frame = fx.apply_anamorphic_streak(frame, strength=min(0.65, (max(kick_hit, snare_hit) - 0.52) * 1.35), accent_bgr=acc_bgr)

    # Pre-Drop Slow-Motion Anticipation Vignette (tightens subtly before drop -> releases wide on drop!)
    if ant_lvl > 0.10:
        vig_t = np.clip(1.0 - (0.36 * ant_lvl) * (fx.r ** 1.8), 0.35, 1.0)[..., None].astype(np.float32)
        frame = np.clip(frame.astype(np.float32) * vig_t, 0, 255).astype(np.uint8)

    # Optional 70s Analog Cel / Moebius Gouache & Ink Aesthetic (`--art-mode analog_cel` or auto on warm songs)
    if art_mode == "analog_cel":
        frame = apply_analog_cel_70s(frame, strength=0.82, ink_weight=0.62, t=t_phys)

    # Shared Optical Rack-Focus (gently pulls bokeh onto 3D background while intimate lyrics speak!)
    if rack_focus_amt > 0.03:
        frame = apply_shared_rack_focus(frame, focus_pull=rack_focus_amt)

    return frame, sec_pal


def render_v3_target(
    cfg: dict,
    target_name: str,
    audio_data: dict,
    plan: dict,
    pal_engine: LockedPaletteEngine,
    lyrics_engine,
    audio_path: str,
    overrides: dict = None,
) -> str:
    overrides = overrides or {}
    exports = cfg.get("exports", {})
    auto_prev_st, auto_prev_dur = _pick_auto_preview_window(plan, float(plan["duration"]), 28.0)

    # Pick auto chorus start for Reels & Spotify Canvas purely from discovered structure!
    choruses = [s for s in plan.get("sections", []) if s.get("role") == "chorus"]
    auto_chorus_st = float(choruses[0]["start"]) if choruses else max(0.0, float(plan["duration"]) * 0.28)

    default_specs = {
        "master_16x9":     {"width": 1920, "height": 1080, "fps": 24, "lyrics": True,  "crf": 18, "maxrate": "14M", "audio": True},
        "visualizer_16x9": {"width": 1920, "height": 1080, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "14M", "audio": True},
        "reel_9x16":       {"width": 1080, "height": 1920, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "12M", "audio": True,  "start": auto_chorus_st, "duration": 15.0},
        "spotify_canvas":  {"width": 1080, "height": 1920, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "10M", "audio": False, "start": auto_chorus_st + 2.0, "duration": 8.0, "loop_crossfade": 1.2},
        "preview":         {"width": 1280, "height": 720,  "fps": 24, "lyrics": True,  "crf": 20, "maxrate": "8M",  "audio": True,  "start": auto_prev_st, "duration": auto_prev_dur, "watermark": "PREVIEW - COSMIC GENERATOR V3"},
    }
    spec = {**default_specs.get(target_name, default_specs["master_16x9"]), **exports.get(target_name, {})}

    W = int(overrides.get("width") or spec["width"])
    H = int(overrides.get("height") or spec["height"])
    FPS = int(overrides.get("fps") or spec["fps"])
    CRF = int(overrides.get("crf") or spec.get("crf", 18))
    MAXRATE = str(spec.get("maxrate", "14M"))
    use_lyrics = bool(spec.get("lyrics", True)) and (not overrides.get("no_lyrics", False)) and (lyrics_engine is not None)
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
    slug = "".join(c if c.isalnum() else "_" for c in str(proj_meta.get("title", "project"))).strip("_").lower() or "project"
    out_dir = proj_meta.get("output_dir", os.path.join("RENDERS", f"{slug}_v3"))
    os.makedirs(out_dir, exist_ok=True)
    out_path = overrides.get("output") or os.path.join(out_dir, f"{slug}_V3_{target_name}.mp4")

    seed = int(proj_meta.get("seed", 42))
    postfx_cfg = cfg.get("postfx", {})
    timeline = plan["timeline"]
    events = plan["events"] if not is_canvas_loop else []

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
            "kick_hit": _g("kick_hit", _g("drums_hit", 0.0)),
            "snare_hit": _g("snare_hit", _g("drums_hit", 0.0) * 0.6),
            "hihat_shimmer": _g("hihat_shimmer", _g("other", 0.4)),
            "vocal_f0": _g("vocal_f0", 0.5),
            "latent_z1": _g("latent_z1", 0.0),
            "latent_z2": _g("latent_z2", 0.0),
            "latent_z3": _g("latent_z3", 0.0),
        }

    print(f"\n=== [Cosmic V3 Sinestesica] Target={target_name} | {W}x{H} @ {FPS}fps | {start_sec:.2f}s..{start_sec+dur_sec:.2f}s | lyrics={use_lyrics} ===")
    t0_wall = time.time()

    prev_engine = None
    transition_buf = None
    trans_mode = "metamorphic_morph"
    trans_total = 12
    trans_left = 0
    cached_clean = None
    sim_t = float(start_sec)
    smooth_rack = 0.0
    resolved_art_mode = str(overrides.get("art_mode") or cfg.get("art_mode") or "auto").lower()
    if resolved_art_mode == "auto":
        resolved_art_mode = str(plan.get("art_mode_hint", "cinema_hdr"))
    print(f"  [Auteur V3.4] art_mode={resolved_art_mode} | 4-Act Color Arc=ON | Metamorphic Match-Cut=ON | Rack-Focus=ON | Time Dilation=ON")
    head_buf, tail_buf, canvas_frames = [], [], []

    writer = None
    if not is_canvas_loop:
        writer = FFmpegPipeWriter(
            out_path, W, H, fps=FPS,
            audio_path=audio_path if use_audio else None,
            audio_start_sec=start_sec, duration_sec=dur_sec,
            crf=CRF, maxrate=MAXRATE, bufsize=f"{int(MAXRATE.rstrip('M'))*2}M",
        )

    try:
        for k in tqdm(range(n_total), desc=f"V3 {target_name}", unit="fr"):
            f_idx = start_frame_idx + k
            t_sec = f_idx / float(FPS)
            entry = _scene_for_time(t_sec, timeline)
            eng = str(entry["engine"]).upper()

            if prev_engine is not None and eng != prev_engine:
                is_hard = (str(entry.get("transition", "")) == "light_portal")
                camera.on_scene_cut(hard=is_hard)
                fx.feedback_buf[:] = 0.0
                if hasattr(fx, '_psych_buf'): fx._psych_buf[:] = 0.0
                # Metamorphic Match-Cut Physics Seeding: next simulation blooms out of previous scene's silhouette!
                if cached_clean is not None:
                    seed_engine_from_prev_frame(mv, eng, cached_clean)
                if cached_clean is not None and not is_canvas_loop:
                    transition_buf = cached_clean.copy()
                    trans_mode = str(entry.get("transition", "metamorphic_morph"))
                    trans_total = 14 if trans_mode in ("light_portal", "metamorphic_morph") else 10
                    trans_left = trans_total

            stems = _stems_at(f_idx)
            # Pre-drop physical time dilation clock
            susp_now = float(np.clip((stems["vocals"] * 0.65 + stems["other"] * 0.35 - stems["drums"] * 0.95) * 1.45, 0.0, 1.0))
            td_now = compute_time_dilation(t_sec, timeline, suspension=susp_now)
            sim_t += (1.0 / float(FPS)) * float(td_now["time_scale"])

            # Shared Optical Rack-Focus tracking (smoothly pulls bokeh onto 3D bg when editorial lyrics speak!)
            tgt_rack = lyrics_engine.compute_rack_focus_demand(t_sec) if (use_lyrics and isinstance(lyrics_engine, KineticLyricsV3)) else 0.0
            smooth_rack += (tgt_rack - smooth_rack) * 0.22

            # Optional poetic 12fps cel hold on calm analog_cel passages (keeps full 24fps on drops/choruses!)
            hold_12fps = (resolved_art_mode == "analog_cel" and entry.get("energy") == "low" and trans_left == 0 and (k % 2 == 1) and cached_clean is not None)
            if hold_12fps:
                frame = cached_clean.copy()
                sec_pal = compute_4act_palette(pal_engine.section_palette(entry.get("section_role", "verse"), energy=0.35), act_name=entry.get("color_act", "act_1_genesis"))
            else:
                frame, sec_pal = _render_frame_v3(
                    mv, fx, camera, pal_engine, entry, events,
                    t_sec, FPS, stems, postfx_cfg, fg_dust=fg_dust,
                    sim_t=sim_t, time_dilation=td_now, art_mode=resolved_art_mode, rack_focus_amt=smooth_rack,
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

        if is_canvas_loop:
            final_head = []
            for j in range(len(head_buf)):
                if j < len(tail_buf):
                    alpha = (j + 1) / float(len(head_buf) + 1)
                    s = alpha * alpha * (3.0 - 2.0 * alpha)
                    final_head.append(cv2.addWeighted(tail_buf[j], 1.0 - s, head_buf[j], s, 0))
                else:
                    final_head.append(head_buf[j])
            with FFmpegPipeWriter(out_path, W, H, fps=FPS, audio_path=None, crf=CRF, maxrate=MAXRATE, bufsize="20M") as cw:
                for fr in (final_head + canvas_frames):
                    cw.write(fr)
    finally:
        if writer is not None:
            writer.release()

    el = max(0.01, time.time() - t0_wall)
    print(f"[OK] Exportado {out_path} ({n_main} frames en {el:.1f}s -> {n_main/el:.2f} fps)")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Cosmic-Generator V3 Sinestesica — 100% Song-Invariant Synesthetic Music Video Engine")
    ap.add_argument("input", help="Cualquier archivo de audio (.wav/.flac/.mp3) O un project.json")
    ap.add_argument("--target", choices=["preview", "master_16x9", "visualizer_16x9", "reel_9x16", "spotify_canvas", "all"], default="preview")
    ap.add_argument("--preview", action="store_true", help="Atajo para --target preview")
    ap.add_argument("--audit-only", action="store_true", help="Corre el Cerebro Sinestesico V3, guarda director_plan.json y muestra auditoria sin renderizar")
    ap.add_argument("--ai-director", action="store_true", help="Activa co-director semantico hibrido opcional (Gemini/Ollama con fallback 100% local)")
    ap.add_argument("--preset", choices=["auto"] + list(COMMERCIAL_PRESETS.keys()), default=None, help="Paleta: 'auto' (sinestesia desde el audio) o preset fijo")
    ap.add_argument("--lyrics", default=None, help="Ruta opcional a letras .json o .lrc")
    ap.add_argument("--realign-lyrics", action="store_true", help="Fuerza alineacion palabra-por-palabra V3.5 (CTC MMS_FA / Whisper / DP acustico 10ms) sobre vocals.wav")
    ap.add_argument("--lyrics-mode", choices=["kinetic", "editorial"], default=None, help="Tipografia cinetica V3 (default) o editorial V2")
    ap.add_argument("--art-mode", choices=["auto", "cinema_hdr", "analog_cel"], default="auto", help="Estetica visual: auto (segun audio), cinema_hdr o analog_cel (Moebius/70s gouache & tinta)")
    ap.add_argument("--neon", choices=["low", "medium", "high", "ultra"], default="high", help="Nivel de intensidad neon (default: high; opciones: low, medium, high, ultra)")
    ap.add_argument("--no-lyrics", action="store_true")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--cover", default=None, help="Portada opcional para extraer paleta")
    ap.add_argument("--artist", default=None)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--start-sec", type=float, default=None)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--width", type=int, default=None)
    ap.add_argument("--height", type=int, default=None)
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--output", default=None)

    args = ap.parse_args()
    inp = args.input

    if inp.lower().endswith(AUDIO_EXTS):
        cfg = _auto_build_cfg_from_audio(inp, args)
    else:
        cfg = load_project_config(inp)
        if args.lyrics:
            cfg.setdefault("project", {})["lyrics_path"] = args.lyrics
        if args.cover:
            cfg.setdefault("project", {})["cover_art_path"] = args.cover
            cfg.setdefault("palette", {})["extract_from_cover"] = True
            cfg["palette"]["mode"] = "cover_auto"

    proj = cfg.setdefault("project", {})
    audio_path = proj.get("audio_path", "")
    cover_path = proj.get("cover_art_path", "")
    lyrics_path = proj.get("lyrics_path", "")
    slug = "".join(c if c.isalnum() else "_" for c in str(proj.get("title", "project"))).strip("_").lower() or "project"
    out_dir = proj.get("output_dir", os.path.join("RENDERS", f"{slug}_v3"))
    os.makedirs(out_dir, exist_ok=True)

    # 1. Analyze audio (4-stem Demucs + instant .npz cache!)
    fps_ref = int(args.fps or 24)
    if audio_path and os.path.exists(audio_path):
        from audio.audio_analyzer import analizar_audio_v5
        audio_data = analizar_audio_v5(audio_path, fps=fps_ref, auto_stems=True)
        duration = float(audio_data.get("total_frames", 228 * fps_ref)) / float(fps_ref)
    else:
        print("[Aviso] Audio no encontrado en ruta; usando curvas sinteticas de demostracion (228s).")
        audio_data = _synth_audio_data(228.0, fps_ref)
        duration = 228.0
    audio_data = enrich_audio_data_with_ml(audio_data, fps=fps_ref)
    if audio_data.get("explained_variance"):
        print(f"[NeuralManifold V3.2] PCA 3D latente calculado (varianza explicada={audio_data['explained_variance']})")

    # 2. Auto-detect fake/linear word timestamps & run V3.5 Precision Word-Level Forced Alignment on `vocals.wav`!
    if lyrics_path and os.path.exists(lyrics_path) and not args.no_lyrics:
        vocals_wav = audio_data.get("vocals_wav") or ""
        if (not vocals_wav or not os.path.exists(vocals_wav)) and audio_path:
            stem_base = os.path.splitext(os.path.basename(audio_path))[0]
            for cand_v in [
                os.path.join("STEMS", "htdemucs_6s", stem_base, "vocals.wav"),
                os.path.join("STEMS", "htdemucs", stem_base, "vocals.wav"),
                os.path.join("STEMS", stem_base, "vocals.wav"),
            ]:
                if os.path.exists(cand_v):
                    vocals_wav = cand_v
                    break
            if (not vocals_wav or not os.path.exists(vocals_wav)) and os.path.isdir("STEMS"):
                for r_s, _, fs_s in os.walk("STEMS"):
                    if "vocals.wav" in fs_s:
                        vocals_wav = os.path.join(r_s, "vocals.wav")
                        break
        lyrics_path, align_rep = ensure_precision_word_timestamps(
            lyrics_path, vocals_wav, cache_dir=out_dir, force_realign=bool(args.realign_lyrics)
        )
        print(f"[WordAligner V3.5] {align_rep}")

    raw_lrc_segs, lrc_warns = validate_and_load_lyrics(lyrics_path) if (lyrics_path and os.path.exists(lyrics_path)) else ([], [])
    for wm in lrc_warns:
        print(f"  [Lyrics WARNING] {wm}")

    # 3. Run 4-Layer Superintelligent Synesthetic Brain (100% Autonomous, Zero Manual Timestamps!)
    allowed_eng = cfg.get("direction", {}).get("allowed_engines") or list(ALL_20_ENGINES)
    plan_path = os.path.join(out_dir, "director_plan.json")
    plan = compose_v3_synesthetic_plan(
        audio_data=audio_data,
        fps=fps_ref,
        duration=duration,
        allowed_engines=allowed_eng,
        lyrics_segments=raw_lrc_segs,
        use_ai_director=bool(args.ai_director),
        save_plan_path=plan_path,
    )

    aud = plan["audit"]
    print(f"\n=== [Cerebro Sinestesico V3] Plan guardado en: {plan_path} ===")
    print(f"  Modo semantico: {plan['semantic_mode']} | BPM={plan['bpm']} | Compases={plan['bar_count']} | Secciones SSM={len(plan['sections'])}")
    print(f"  Auditoria: PASSED={aud['passed']} | Escenas={aud['total_scenes']} | Motores unicos={aud['unique_engines_used']}/22 | Entropia={aud['shannon_entropy']}")
    print(f"  Beat-Lock Error: media={aud['beat_lock_mean_err_ms']}ms, max={aud['beat_lock_max_err_ms']}ms | Repeticiones seguidas={aud['consecutive_repeats']} | Leitmotivs={aud['leitmotiv_recurrences']}")
    print(f"  Paleta sinestesica detectada: {plan['auto_color']['name']} ({plan['auto_color']['acoustic_dna']})")

    # 3b. Run EXCLUSIVE Lyric Synesthetic & Kinesthetic Brain (`lyric_director_plan.json`)!
    lyric_brain = None
    lyric_plan_path = os.path.join(out_dir, "lyric_director_plan.json")
    if lyrics_path and os.path.exists(lyrics_path) and not args.no_lyrics:
        lyric_brain = LyricSynestheticBrain(
            lyrics_path=lyrics_path,
            audio_data=audio_data,
            fps=fps_ref,
            visual_plan=plan,
            save_plan_path=lyric_plan_path,
        )
        la = lyric_brain.audit
        print(f"\n=== [Cerebro Sinestesico de Letras V3.1] Plan guardado en: {lyric_plan_path} ===")
        print(f"  ADN Vocal: {lyric_brain.song_vocal_dna}")
        print(f"  Auditoria Letras: PASSED={la.get('passed')} | Frases={la.get('total_phrases')} | Solapamientos={la.get('overlaps')} | Ecos={la.get('echo_phrases')} | Hooks={la.get('hook_phrases')}")
        print(f"  Arquetipos usados: {la.get('archetype_counts')} | Movimientos: {la.get('unique_motions_used')}")

    if args.audit_only:
        print("\n--- Secciones Descubiertas (SSM) ---")
        for s in plan["sections"]:
            print(f"  [{s['cluster']}] {s['name']:10s} {s['start']:6.2f}..{s['end']:6.2f}s | arousal={s['arousal']:.2f} | drop={s['structural_hit']} | returning={s['returning_from']}")
        print("\n--- Primeras 12 Escenas (Viterbi DP) ---")
        for sc in plan["timeline"][:12]:
            print(f"  {sc['start']:6.2f}..{sc['end']:6.2f}s | {sc['engine']:24s} | {sc['shader']:16s} | {sc['transition']:18s}")
        if lyric_brain is not None:
            print("\n--- Primeras 10 Frases (Cerebro Cinestesico de Letras) ---")
            for ph in lyric_brain.phrases[:10]:
                print(f"  {ph['start']:6.2f}..{ph['end']:6.2f}s | {ph['archetype']:22s} | {ph['motion']:20s} | heroes={ph['hero_words']} | {ph['text']!r}")
        return

    # 4. Resolve Palette: explicit preset > cover_auto > autonomous synesthetic color DNA!
    preset_choice = args.preset or cfg.get("preset", "auto")
    pal_cfg = dict(cfg.get("palette", {}))
    postfx_cfg = dict(cfg.get("postfx", {}))

    if preset_choice in COMMERCIAL_PRESETS:
        p_def = COMMERCIAL_PRESETS[preset_choice]
        pal_cfg = {**p_def["palette"], **pal_cfg}
        postfx_cfg = {**p_def["postfx"], **postfx_cfg}
    elif pal_cfg.get("mode", "auto_synesthetic") == "auto_synesthetic" and not pal_cfg.get("extract_from_cover"):
        pal_cfg = dict(plan["auto_color"]["palette"])
        postfx_cfg = {**postfx_cfg, **plan["auto_color"]["postfx_hints"]}
    _neon_map = {
        "low":    {"neon_vibrancy": 1.06, "bloom_strength": 0.36, "chromatic_aberration": 0.04},
        "medium": {"neon_vibrancy": 1.24, "bloom_strength": 0.48, "chromatic_aberration": 0.10},
        "high":   {"neon_vibrancy": 1.42, "bloom_strength": 0.58, "chromatic_aberration": 0.16},
        "ultra":  {"neon_vibrancy": 1.58, "bloom_strength": 0.68, "chromatic_aberration": 0.22},
    }
    neon_lvl = str(getattr(args, "neon", "high") or "high").lower()
    postfx_cfg.update(_neon_map.get(neon_lvl, _neon_map["high"]))
    print(f"  [Neon Profile] --neon {neon_lvl} -> vibrancy={postfx_cfg['neon_vibrancy']}, bloom={postfx_cfg['bloom_strength']}, ca={postfx_cfg['chromatic_aberration']}")
    cfg["postfx"] = postfx_cfg

    pal_engine = LockedPaletteEngine(pal_cfg, cover_art_path=cover_path)

    # 5. Build Kinetic Typography V3 (or Editorial V2 if requested)
    typo = cfg.get("typography", {})
    lrc_mode = args.lyrics_mode or typo.get("mode", "kinetic")
    lyrics_engine = None
    if typo.get("enabled", True) and lyrics_path and os.path.exists(lyrics_path) and not args.no_lyrics:
        if lrc_mode == "editorial":
            lyrics_engine = EditorialLyricsV2(
                lyrics_path=lyrics_path,
                style=typo.get("style", "editorial_drift"),
                font_key=typo.get("font", "geometric_bold"),
                tracking=float(typo.get("tracking", 0.13)),
                position="lower_third",
                text_color_bgr=pal_engine.text_color,
                accent_color_bgr=pal_engine.accent,
            )
        else:
            lyrics_engine = KineticLyricsV3(
                lyric_brain=lyric_brain,
                max_lines=int(typo.get("max_lines", 2)),
                text_color_bgr=pal_engine.text_color,
                primary_color_bgr=pal_engine.primary,
                secondary_color_bgr=pal_engine.secondary,
                accent_color_bgr=pal_engine.accent,
            )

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
        "art_mode": args.art_mode,
    }
    for tgt in targets:
        render_v3_target(cfg, tgt, audio_data, plan, pal_engine, lyrics_engine, audio_path, overrides=overrides)


if __name__ == "__main__":
    main()
