"""Motor modular de composicion por frame (V4.0 / V3.8.3 Sync-Lock)."""
from __future__ import annotations

import numpy as np

from core.astrophysics_worlds import ASTROPHYSICS_ENGINES
from core.auteur_fx import (
    apply_analog_cel_70s,
    apply_shared_rack_focus,
    compute_4act_palette,
)
from core.auteur_worlds import AUTEUR_WORLDS_V34
from core.cinema_camera import CinemaCamera, pick_camera_mode_for_scene
from core.cinema_postfx import CinemaPostFX
from core.cinema_worlds_v22 import CINEMA_WORLDS_V22
from core.event_director import event_alpha
from core.multistem_compositor import (
    composite_multistem_layers,
    split_palette_for_layers,
    split_stems_for_layers,
)
from core.palette_engine import LockedPaletteEngine
from render.stable.render_v3_cinema import PhysicsMultiverseV4


def scene_for_time(t_sec: float, timeline: list) -> dict:
    for sc in timeline:
        if float(sc["start"]) <= t_sec < float(sc["end"]):
            return sc
    return timeline[-1]


def stems_at_frame(audio_data: dict, f_idx: int) -> dict:
    n_a = int(audio_data.get("total_frames", 1))
    ii = max(0, min(n_a - 1, int(f_idx)))

    def _g(k: str, d: float = 0.0) -> float:
        arr = audio_data.get(k)
        return float(arr[ii]) if (arr is not None and ii < len(arr)) else d

    dr_hit = _g("drums_hit", 0.0)
    return {
        "drums": _g("drums", 0.35),
        "bass": _g("bass", 0.45),
        "vocals": _g("vocals", 0.35),
        "other": _g("other", 0.40),
        "tension": _g("tension", 0.45),
        "drums_hit": dr_hit,
        "bass_punch": _g("bass_punch", 0.0),
        "vocal_attack": _g("vocal_attack", 0.0),
        "chord_change": _g("chord_change", 0.0),
        "dom_note": int(_g("dom_note", 0)),
        "beat_phase": _g("beat_phase", 0.0),
        "kick_hit": _g("kick_hit", dr_hit),
        "snare_hit": _g("snare_hit", dr_hit * 0.6),
        "hihat_shimmer": _g("hihat_shimmer", _g("other", 0.4)),
        "vocal_f0": _g("vocal_f0", 0.5),
        "latent_z1": _g("latent_z1", 0.0),
        "latent_z2": _g("latent_z2", 0.0),
        "latent_z3": _g("latent_z3", 0.0),
    }


def draw_discreet_watermark(frame_bgr: np.ndarray, text: str) -> np.ndarray:
    """Dibuja una marca de agua editorial discreta en esquina inferior derecha."""
    if not text:
        return frame_bgr
    from PIL import Image, ImageDraw
    from audio.lyrics_v2 import resolve_font

    h, w = frame_bgr.shape[:2]
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    fs_corner = max(13, int(min(w, h) * 0.018))
    f_corner = resolve_font("editorial_light", fs_corner)
    label = str(text).strip().upper()

    bb = draw.textbbox((0, 0), label, font=f_corner)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = int(w * 0.026), int(h * 0.028)
    x0, y0 = w - tw - pad_x, h - th - pad_y
    draw.rectangle((x0 - 12, y0 - 6, x0 + tw + 12, y0 + th + 8), fill=(8, 8, 14, 110))
    draw.text((x0, y0), label, font=f_corner, fill=(235, 235, 242, 175))

    ov_np = np.array(overlay, dtype=np.float32)
    alpha = ov_np[:, :, 3:4] / 255.0
    ov_bgr = ov_np[:, :, [2, 1, 0]]
    out = frame_bgr.astype(np.float32) * (1.0 - alpha) + ov_bgr * alpha
    return np.clip(out, 0, 255).astype(np.uint8)


def draw_outro_card_overlay(
    frame_bgr: np.ndarray,
    title: str,
    artist: str,
    cover_path: str | None = None,
    alpha: float = 1.0,
    tagline: str = "",
) -> np.ndarray:
    """Dibuja una tarjeta de cierre (outro branding card) centrada sobre el frame."""
    import os
    from PIL import Image, ImageDraw
    from audio.lyrics_v2 import resolve_font

    a = float(np.clip(alpha, 0.0, 1.0))
    if a <= 0.0:
        return frame_bgr

    h, w = frame_bgr.shape[:2]
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    is_portrait = h > w
    # Fondo oscuro sutil para legibilidad
    draw.rectangle((0, 0, w, h), fill=(4, 7, 5, int(round(198 * a))))

    if not (cover_path and os.path.exists(cover_path)):
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        default_logo = os.path.join(repo_root, "assets", "branding", "rebeldia_cosmica_logo_clean.png")
        if os.path.exists(default_logo):
            cover_path = default_logo

    has_cover = bool(cover_path and os.path.exists(cover_path))
    if is_portrait:
        cover_sz = int(min(w * 0.48, h * 0.24)) if has_cover else 0
        safe_left, safe_right = int(w * 0.08), int(w * 0.88)
        safe_top, safe_bottom = int(h * 0.18), int(h * 0.74)
        card_cx = (safe_left + safe_right) // 2
        max_text_w = int((safe_right - safe_left) * 0.94)
    else:
        cover_sz = int(min(w, h) * 0.30) if has_cover else 0
        safe_left, safe_right = 0, w
        safe_top, safe_bottom = 20, h - 20
        card_cx = w // 2
        max_text_w = int(w * 0.82)

    title_str = (str(title).strip() if title else "") or "COSMIC STUDIO"
    artist_str = str(artist).strip() if artist else ""
    tagline_str = str(tagline).strip() if tagline else ""

    fs_title = max(22, int(min(w, h) * (0.068 if is_portrait else 0.052)))
    fs_artist = max(15, int(min(w, h) * (0.038 if is_portrait else 0.030)))
    f_title = resolve_font("editorial_bold", fs_title)
    while fs_title > 16:
        tb = draw.textbbox((0, 0), title_str, font=f_title)
        if (tb[2] - tb[0]) <= max_text_w:
            break
        fs_title -= 2
        f_title = resolve_font("editorial_bold", fs_title)
    tb = draw.textbbox((0, 0), title_str, font=f_title)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]

    f_artist = resolve_font("editorial_light", fs_artist)
    aw, ah = 0, 0
    if artist_str:
        while fs_artist > 13:
            ab = draw.textbbox((0, 0), artist_str, font=f_artist)
            if (ab[2] - ab[0]) <= max_text_w:
                break
            fs_artist -= 1
            f_artist = resolve_font("editorial_light", fs_artist)
        ab = draw.textbbox((0, 0), artist_str, font=f_artist)
        aw, ah = ab[2] - ab[0], ab[3] - ab[1]

    fs_tag = max(14, int(min(w, h) * (0.032 if is_portrait else 0.024)))
    f_tag = resolve_font("editorial_bold", fs_tag)
    tagw, tagh = 0, 0
    if tagline_str:
        while fs_tag > 12:
            tgb = draw.textbbox((0, 0), tagline_str, font=f_tag)
            if (tgb[2] - tgb[0]) <= max_text_w:
                break
            fs_tag -= 1
            f_tag = resolve_font("editorial_bold", fs_tag)
        tgb = draw.textbbox((0, 0), tagline_str, font=f_tag)
        tagw, tagh = tgb[2] - tgb[0], tgb[3] - tgb[1]

    gap_cover = int(min(w, h) * 0.042) if has_cover else 0
    gap_text = int(min(w, h) * 0.022) if artist_str else 0
    gap_tag = int(min(w, h) * 0.026) if tagline_str else 0
    total_h = cover_sz + gap_cover + th + gap_text + ah + gap_tag + tagh
    cur_y = max(safe_top, min(safe_bottom - total_h, (safe_top + safe_bottom - total_h) // 2))

    if has_cover:
        try:
            raw_cov = Image.open(cover_path).convert("RGBA")
            rw, rh = raw_cov.size
            if is_portrait:
                max_cw = int(w * 0.72)
                max_ch = int(h * 0.28)
            else:
                max_cw = int(w * 0.36)
                max_ch = int(h * 0.42)
            scale_c = min(max_cw / float(max(1, rw)), max_ch / float(max(1, rh)))
            cw_px = max(32, int(round(rw * scale_c)))
            ch_px = max(32, int(round(rh * scale_c)))
            cov = raw_cov.resize((cw_px, ch_px), Image.Resampling.LANCZOS)
            if a < 1.0:
                r, g, b, ca = cov.split()
                ca = ca.point(lambda p: int(round(p * a)))
                cov = Image.merge("RGBA", (r, g, b, ca))
            total_h = ch_px + gap_cover + th + gap_text + ah + gap_tag + tagh
            cur_y = max(safe_top, min(safe_bottom - total_h, (safe_top + safe_bottom - total_h) // 2))
            cx = card_cx - cw_px // 2
            overlay.paste(cov, (cx, cur_y), cov)
            draw.rectangle(
                (cx - 2, cur_y - 2, cx + cw_px + 2, cur_y + ch_px + 2),
                outline=(240, 235, 225, int(round(135 * a))),
                width=2,
            )
            cur_y += ch_px + gap_cover
        except Exception:
            pass

    tx = card_cx - tw // 2
    draw.text((tx, cur_y), title_str, font=f_title, fill=(248, 248, 250, int(round(255 * a))))
    cur_y += th + gap_text

    if artist_str:
        ax = card_cx - aw // 2
        draw.text((ax, cur_y), artist_str, font=f_artist, fill=(215, 218, 226, int(round(225 * a))))
        cur_y += ah + gap_tag

    if tagline_str:
        tgx = card_cx - tagw // 2
        draw.text((tgx, cur_y), tagline_str, font=f_tag, fill=(110, 245, 255, int(round(250 * a))))

    ov_np = np.array(overlay, dtype=np.float32)
    ov_a = ov_np[:, :, 3:4] / 255.0
    ov_bgr = ov_np[:, :, [2, 1, 0]]
    out = frame_bgr.astype(np.float32) * (1.0 - ov_a) + ov_bgr * ov_a
    return np.clip(out, 0, 255).astype(np.uint8)


_EYE_STING_CACHE: dict[tuple[str, int, int], list[np.ndarray]] = {}


def draw_black_eye_sting_frame(
    width: int,
    height: int,
    sting_t: float,
    sting_duration: float = 2.4,
    video_path: str | None = None,
    fallback_logo_path: str | None = None,
) -> np.ndarray:
    """Renders a pure black (#000000) studio end-slate with the animated rotating-hypercube
    Rebeldia Cosmica eye watermark (no borders, smooth fade-in and fade-out)."""
    import os
    import cv2

    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    vid_p = video_path or os.path.join(repo_root, "assets", "branding", "rebeldia_cosmica_eye_sting.mp4")
    logo_p = fallback_logo_path or os.path.join(repo_root, "assets", "branding", "rebeldia_cosmica_logo_clean.png")

    t_clamped = max(0.0, float(sting_t))
    dur = max(0.5, float(sting_duration))
    fade_in = min(1.0, t_clamped / 0.45)
    fade_out = min(1.0, max(0.0, (dur - t_clamped) / 0.35))
    env = float(np.clip(min(fade_in, fade_out), 0.0, 1.0))

    canvas = np.zeros((height, width, 3), dtype=np.uint8)
    if env <= 0.005:
        return canvas

    frame_raw = None
    if vid_p and os.path.isfile(vid_p):
        key = (vid_p, width, height)
        frames = _EYE_STING_CACHE.get(key)
        if frames is None:
            frames = []
            cap = cv2.VideoCapture(vid_p)
            while True:
                ok, fr = cap.read()
                if not ok:
                    break
                fh, fw = fr.shape[:2]
                # Fit cleanly onto pure black canvas preserving aspect ratio
                sc = min(width / float(fw), height / float(fh))
                nw, nh = max(2, int(round(fw * sc))), max(2, int(round(fh * sc)))
                resized = cv2.resize(fr, (nw, nh), interpolation=cv2.INTER_AREA)
                blk = np.zeros((height, width, 3), dtype=np.uint8)
                ox, oy = (width - nw) // 2, (height - nh) // 2
                blk[oy:oy + nh, ox:ox + nw] = resized
                # Clamp near-black compression noise strictly to pure #000000
                blk[blk.max(axis=2) < 10] = 0
                frames.append(blk)
            cap.release()
            if frames:
                _EYE_STING_CACHE[key] = frames
        if frames:
            idx = int(round(t_clamped * 24.0)) % len(frames)
            frame_raw = frames[idx]

    if frame_raw is None and logo_p and os.path.isfile(logo_p):
        im = cv2.imread(logo_p)
        if im is not None:
            sz = int(min(width, height) * 0.62)
            rs = cv2.resize(im, (sz, sz), interpolation=cv2.INTER_AREA)
            blk = np.zeros((height, width, 3), dtype=np.uint8)
            ox, oy = (width - sz) // 2, (height - sz) // 2
            blk[oy:oy + sz, ox:ox + sz] = rs
            frame_raw = blk

    if frame_raw is None:
        return canvas

    return np.clip(frame_raw.astype(np.float32) * env, 0, 255).astype(np.uint8)


def render_single_engine_layer(
    mv: PhysicsMultiverseV4,
    fx: CinemaPostFX,
    pal_engine: LockedPaletteEngine,
    engine: str,
    section_role: str,
    escalation: float,
    t_phys: float,
    fps: int,
    stems: dict,
    sec_pal: dict,
    suspension: float = 0.0,
    is_overlay: bool = False,
) -> np.ndarray:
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
    kick_hit = float(stems.get("kick_hit", drums_hit))
    snare_hit = float(stems.get("snare_hit", drums_hit * 0.65))
    hihat_shimmer = float(stems.get("hihat_shimmer", other))
    vocal_f0 = float(stems.get("vocal_f0", 0.5))
    latent_z = (
        float(stems.get("latent_z1", 0.0)),
        float(stems.get("latent_z2", 0.0)),
        float(stems.get("latent_z3", 0.0)),
    )
    acc_bgr = sec_pal["accent"]

    all_native = {**ASTROPHYSICS_ENGINES, **CINEMA_WORLDS_V22, **AUTEUR_WORLDS_V34}
    if engine in all_native:
        w_key = f"{engine}__OV" if is_overlay else engine
        world = mv._astro_worlds.get(w_key)
        if world is None:
            world = all_native[engine](mv.w, mv.h, seed=mv._seed + (137 if is_overlay else 0))
            mv._astro_worlds[w_key] = world
        kwargs = dict(
            t=t_phys, drums=drums, bass=bass, vocals=vocal, other=other, tension=tension,
            drums_hit=drums_hit, accent_bgr=acc_bgr, palette_bgr=sec_pal, skip_finish=False,
        )
        if engine in (
            "SPACETIME_FABRIC", "CHLADNI_CYMATICS", "QUANTUM_ORBITALS",
            "SYNAPTIC_ORIGAMI", "PRISMATIC_CRYSTAL_CAUSTICS",
            "LIGHT_GATE_TUNNEL", "MIRROR_FEEDBACK_CHAMBER", "EVENT_HORIZON_REFLECTION",
        ):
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
        return world.step_and_render(**kwargs)

    act_i = 2 if escalation > 1.12 else (1 if section_role == "chorus" else 0)
    f_idx_est = max(0, int(round(t_phys * fps)))
    return mv.render_engine(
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


def render_frame_v3(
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
    sim_t: float | None = None,
    time_dilation: dict | None = None,
    art_mode: str = "cinema_hdr",
    rack_focus_amt: float = 0.0,
    enable_hybrids: bool = True,
) -> tuple[np.ndarray, dict]:
    engine = str(entry.get("engine", "SPACETIME_FABRIC")).upper()
    section_role = str(entry.get("section_role", entry.get("section", "verse")))
    escalation = float(entry.get("escalation", 1.0))

    drums = float(stems.get("drums", 0.35))
    bass = float(stems.get("bass", 0.45))
    vocal = float(stems.get("vocals", 0.35))
    other = float(stems.get("other", 0.40))
    tension = float(stems.get("tension", entry.get("tension", 0.45)))
    drums_hit = float(stems.get("drums_hit", 0.0))
    beat_phase = float(stems.get("beat_phase", 0.0))
    kick_hit = float(stems.get("kick_hit", drums_hit))
    snare_hit = float(stems.get("snare_hit", drums_hit * 0.65))
    latent_z = (
        float(stems.get("latent_z1", 0.0)),
        float(stems.get("latent_z2", 0.0)),
        float(stems.get("latent_z3", 0.0)),
    )

    energy = float(np.clip((0.35 * drums + 0.30 * bass + 0.15 * vocal + 0.20 * other) * escalation, 0.0, 1.0))
    suspension = float(np.clip((vocal * 0.65 + other * 0.35 - drums * 0.95) * 1.45, 0.0, 1.0))

    base_sec_pal = pal_engine.section_palette(section_role, energy=energy)
    color_act = str(entry.get("color_act", "act_2_eruption"))
    sec_pal = compute_4act_palette(base_sec_pal, act_name=color_act, act_blend=1.0, energy=energy)

    td = time_dilation or {"time_scale": 1.0, "anticipation": 0.0, "release_surge": 0.0}
    t_phys = float(t_sec if sim_t is None else sim_t)
    dt_eff = (1.0 / float(fps)) * float(td["time_scale"])
    ant_lvl = float(td["anticipation"])
    eff_suspension = max(suspension, ant_lvl * 0.85)

    ov_engine = str(entry.get("overlay_engine") or "").upper() if enable_hybrids else ""
    ov_strength = float(entry.get("overlay_strength", 0.0)) if ov_engine else 0.0

    if ov_engine and ov_engine != engine and ov_strength > 0.05:
        stems_base, stems_ov = split_stems_for_layers(stems)
        pal_base, pal_ov = split_palette_for_layers(sec_pal)
        base_frame = render_single_engine_layer(
            mv, fx, pal_engine, engine, section_role, escalation, t_phys, fps,
            stems_base, pal_base, suspension=eff_suspension, is_overlay=False,
        )
        ov_frame = render_single_engine_layer(
            mv, fx, pal_engine, ov_engine, section_role, escalation, t_phys, fps,
            stems_ov, pal_ov, suspension=eff_suspension, is_overlay=True,
        )
        frame = composite_multistem_layers(
            base_frame, ov_frame,
            vocals=vocal, other=other, drums=drums, bass=bass,
            overlay_strength=ov_strength,
        )
        fx.feedback_buf = frame.astype(np.float32)
    else:
        frame = render_single_engine_layer(
            mv, fx, pal_engine, engine, section_role, escalation, t_phys, fps,
            stems, sec_pal, suspension=eff_suspension, is_overlay=False,
        )
        if engine in ("CLIFFORD", "CHAOS", "IFS"):
            frame = fx.smooth_hdr_feedback(frame, decay=0.20 + other * 0.10, zoom=1.002)
        elif engine in ("GS", "KS", "LENIA", "WAVE"):
            frame = fx.smooth_hdr_feedback(frame, decay=0.06, zoom=1.001)
        else:
            fx.feedback_buf = frame.astype(np.float32)

    s_start = float(entry.get("start", 0.0))
    s_end = float(entry.get("end", s_start + 6.0))
    phrase_half = 1 if (t_sec >= 0.5 * (s_start + s_end) and (s_end - s_start) >= 5.0) else 0
    cam_mode = pick_camera_mode_for_scene(engine, tension, kaleido=False, phrase_half=phrase_half)
    if cam_intensity > 0.01:
        orig_int = camera.intensity
        if engine == "SPACETIME_FABRIC":
            camera.intensity = min(orig_int, 0.42)
        frame = camera.step_and_apply(
            frame, t=t_phys, dt=dt_eff,
            drums=max(drums, drums_hit * 0.80), bass=bass, vocals=vocal, other=other,
            tension=tension, mode=cam_mode, suspension=eff_suspension,
            kick_hit=kick_hit, snare_hit=snare_hit, latent_z=latent_z,
            section_role=section_role,
        )
        camera.intensity = orig_int

    if events:
        ev, ev_a = event_alpha(events, t_sec, kinds={"shockwave_burst", "tesseract"})
        if ev is not None and ev_a > 0.01:
            ev_dur = max(0.2, float(ev["end"]) - float(ev["start"]))
            ev_prog = float(np.clip((t_sec - float(ev["start"])) / ev_dur, 0.0, 1.0))
            eff_str = float(ev_a) * (0.58 if ev["type"] == "shockwave_burst" else 0.78)
            frame = fx.render_tangent_lines_and_eclipse(
                frame, t_sec, int(ev.get("style_act", 1)), drums, other, vocal, beat_phase,
                show_tesseract=(ev["type"] == "tesseract"),
                accent_bgr=sec_pal["accent"],
                strength=eff_str,
                phenomenon_type=str(ev["type"]),
                event_progress=ev_prog,
            )

    acc_bgr = sec_pal["accent"]
    hihat_shimmer = float(stems.get("hihat_shimmer", other))

    # 4. Crisp beat-locked micro-pulse on strong drum hits
    if drums_hit > 0.58 and suspension < 0.25:
        pulse_g = 1.0 + (drums_hit - 0.52) * 0.24
        frame = np.clip(frame.astype(np.float32) * pulse_g, 0, 255).astype(np.uint8)

    # 5. Cinematic Master Grade + Controlled Liquid Psychedelia + Foreground Parallax Dust + Neon Vibrancy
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

    neon_vib = float(postfx_cfg.get("neon_vibrancy", 1.42)) * (0.96 + 0.08 * min(1.3, escalation))
    if abs(neon_vib - 1.0) >= 0.03:
        frame = pal_engine.apply_neon_vibrancy(frame, vibrancy=neon_vib, sec_pal=sec_pal)
    if max(kick_hit, snare_hit) > 0.60 and suspension < 0.25:
        frame = fx.apply_anamorphic_streak(
            frame, strength=min(0.65, (max(kick_hit, snare_hit) - 0.52) * 1.35), accent_bgr=acc_bgr
        )

    # 6. Pre-Drop Slow-Motion Anticipation Vignette + Optional 70s Analog Cel + Shared Rack-Focus
    if ant_lvl > 0.10:
        vig_t = np.clip(1.0 - (0.36 * ant_lvl) * (fx.r ** 1.8), 0.35, 1.0)[..., None].astype(np.float32)
        frame = np.clip(frame.astype(np.float32) * vig_t, 0, 255).astype(np.uint8)

    if art_mode == "analog_cel":
        frame = apply_analog_cel_70s(frame, strength=0.82, ink_weight=0.62, t=t_phys)

    if rack_focus_amt > 0.03:
        frame = apply_shared_rack_focus(frame, focus_pull=rack_focus_amt)

    return frame, sec_pal
