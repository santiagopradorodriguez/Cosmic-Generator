"""
(C) Rebeldia Cosmica | Creado por Santiago Prado
Cosmic Generator V12.0 Cyberpunk Cinema - Synesthetic Physics & Audiovisual Production Studio
"""
import glob
import json
import os
import sys
import threading
import time
import cv2
import numpy as np
import pandas as pd
import streamlit as st

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "src")))

from audio.audio_analyzer import analizar_audio_v5
from audio.motor_lyrics import LYRICS_FONTS, LYRICS_STYLES, align_lyrics_to_audio, transcribir_audio_para_edicion
from audio.stems_manager import ensure_stems, get_stem_folder, stems_exist
from core.blender_bridge import (
    detect_hardware_profile,
    export_blender_scene_script,
    find_blender_executable,
    run_blender_headless,
)
from core.cinema_camera import CAMERA_MODES
from core.cinema_postfx import ART_PRESETS
from core.config import (
    ALL_V4_TRANSITIONS,
    ALL_V6_ENGINES,
    ALL_V7_CAMERA_MODES,
    BLENDER_HARDWARE_PROFILES,
    DEFAULT_UNIVERSAL_PRESET,
    ENGINE_DESCRIPTIONS,
)
from core.physics_optics import CURATED_PALETTES
from core.stage_25d import auto_cutout_rgba, make_checkerboard_preview
from core.synesthetic_brain import generate_three_proposals
from core.video_utils import unir_video_con_musica
from render.stable.render_standard import generar_animacion_god_mode
from render.stable.render_v3_cinema import (
    generar_video_cinema_v6,
    generar_video_cinema_v7,
    generar_video_cinema_v8,
    generar_video_cinema_v9,
    generar_video_cinema_v10,
    generar_video_cinema_v11,
    generar_video_cinema_v12,
    load_preset_config,
    render_preview_burst,
    render_preview_frame,
)


class StreamlitLogRedirector:
    """Thread-safe stdout/stderr redirector for Streamlit logs."""

    def __init__(self, st_empty_element):
        self.st_empty_element = st_empty_element
        self.text = ""
        self.terminal = sys.stdout
        self.last_update = 0
        self._lock = threading.Lock()

    def write(self, msg):
        if not self._lock.acquire(blocking=False):
            self.terminal.write(msg)
            return
        try:
            self.text += msg
            if len(self.text) > 10000:
                self.text = self.text[-10000:]
            self.terminal.write(msg)
            if not getattr(self.st_empty_element, "_is_rendered", True):
                return
            now = time.time()
            if now - self.last_update > 0.5:
                self.st_empty_element.code(self.text[-2500:], language="bash")
                self.last_update = now
        finally:
            self._lock.release()

    def flush(self):
        self.terminal.flush()

    def isatty(self):
        return False

    @property
    def encoding(self):
        return getattr(self.terminal, "encoding", "utf-8")


st.set_page_config(
    page_title="Cosmic Generator V12 Cyberpunk Studio",
    page_icon="logo.jpg" if os.path.exists("logo.jpg") else None,
    layout="wide",
    initial_sidebar_state="expanded",
)


def _load_css(path: str):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


_load_css("src/ui/style.css")

# Estado persistente generico (sin hardcodeo de ninguna cancion)
os.makedirs("temp", exist_ok=True)
os.makedirs("RENDERS", exist_ok=True)
os.makedirs("presets_json", exist_ok=True)
os.makedirs("assets/media_deck", exist_ok=True)

if "v6_preset_cfg" not in st.session_state:
    st.session_state.v6_preset_cfg = dict(DEFAULT_UNIVERSAL_PRESET)
if "v6_audio_path" not in st.session_state:
    st.session_state.v6_audio_path = ""
if "v6_audio_data" not in st.session_state:
    st.session_state.v6_audio_data = None
if "v6_stem_status" not in st.session_state:
    st.session_state.v6_stem_status = None
if "v6_lyrics_path" not in st.session_state:
    st.session_state.v6_lyrics_path = ""
if "v6_proposals" not in st.session_state:
    st.session_state.v6_proposals = []
if "v6_last_render" not in st.session_state:
    st.session_state.v6_last_render = ""
if "v6_media_dir" not in st.session_state:
    st.session_state.v6_media_dir = os.path.join("assets", "media_deck")
if "v6_sprite_settings" not in st.session_state:
    st.session_state.v6_sprite_settings = {
        "global_sprite_scale": 1.0,
        "glow_strength": 0.55,
        "parallax_strength": 1.0,
        "cycle_sec": 14.0,
        "soft_feather": True,
        "blend_screen": False,
    }


def _render_timeline_strip(timeline: list) -> str:
    if not timeline:
        return ""
    total_dur = max(1.0, max(float(x.get("end", 1.0)) for x in timeline))
    blocks = []
    for seg in timeline:
        st_s = float(seg.get("start", 0.0))
        en_s = float(seg.get("end", st_s + 5.0))
        pct = max(3.5, ((en_s - st_s) / total_dur) * 100.0)
        act = int(seg.get("act", 0)) % 3
        eng = str(seg.get("engine", "COUPLED_OIL_SLICK"))
        tr = str(seg.get("transition", "cross_dissolve"))
        lbl = str(seg.get("label", ""))[:26]
        blocks.append(
            f'<div class="daw-clip daw-act-{act}" style="width:{pct:.2f}%;" '
            f'title="{st_s:.0f}s-{en_s:.0f}s | Act {act+1} | {eng} | {tr} | {lbl}">'
            f'<b>{eng}</b><span style="opacity:0.82;font-size:0.60rem;">{int(st_s//60)}:{int(st_s%60):02d} | {tr}</span></div>'
        )
    return f'<div class="daw-timeline-wrap"><div class="daw-track">{"".join(blocks)}</div></div>'


def _count_deck_images(folder: str) -> list:
    if not folder or not os.path.isdir(folder):
        return []
    return [
        os.path.join(folder, f)
        for f in sorted(os.listdir(folder))
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    ]


# ==============================================================================
# NAVEGACION LATERAL (ESTRUCTURA COMERCIAL LIMPIA, CERO EMOJIS)
# ==============================================================================
with st.sidebar:
    if os.path.exists("Gemini_Generated_Image_g87n7hg87n7hg87n.png"):
        st.image("Gemini_Generated_Image_g87n7hg87n7hg87n.png", width=155)
    st.markdown("### COSMIC STUDIO V12")
    st.caption("Synesthetic Physics Video Engine")
    st.markdown("---")

    section = st.radio(
        "Workspace",
        [
            "Production Studio (V12)",
            "Classic & Experimental Engines",
            "Physics Lab (Deterministic)",
            "Director IA (Montage)",
            "System & Presets",
        ],
    )

    st.markdown("---")
    hw_sidebar = detect_hardware_profile()
    bl_exe_sidebar = find_blender_executable()
    st.caption(f"Hardware: {hw_sidebar['gpu_name']}")
    st.caption(f"Blender: {'Detected' if bl_exe_sidebar else 'Script Export Only'}")
    st.caption("Version: 6.0 Final")


# ==============================================================================
# SECCION 1: PRODUCTION STUDIO V6 (FLUJO GUIADO EN 5 PASOS PARA CUALQUIER CANCION)
# ==============================================================================
if section == "Production Studio (V12)":
    cfg = st.session_state.v6_preset_cfg
    deck_imgs = _count_deck_images(st.session_state.v6_media_dir)
    audio_name = os.path.basename(st.session_state.v6_audio_path) if st.session_state.v6_audio_path else "No track loaded"
    stems_ok = bool(st.session_state.v6_stem_status and st.session_state.v6_stem_status.get("ok"))
    lyrics_name = os.path.basename(st.session_state.v6_lyrics_path) if st.session_state.v6_lyrics_path else "Off"

    st.markdown(
        f"""
        <div class="studio-header">
            <div>
                <p class="studio-title">COSMIC GENERATOR V12 CYBERPUNK</p>
                <p class="studio-sub">Synesthetic Audio-to-Physics Production Suite | 20 Physical & Optical Engines | Dynamic Media Deck | Blender 5.x Bridge</p>
            </div>
            <div class="status-ribbon">
                <span class="status-pill {'ok' if st.session_state.v6_audio_path else 'warn'}">TRACK: {audio_name}</span>
                <span class="status-pill {'ok' if stems_ok else 'warn'}">4-STEMS: {'READY' if stems_ok else 'PENDING'}</span>
                <span class="status-pill {'ok' if st.session_state.v6_lyrics_path else 'warn'}">LYRICS: {lyrics_name}</span>
                <span class="status-pill {'ok' if len(deck_imgs) > 0 else 'warn'}">MEDIA DECK: {len(deck_imgs)}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    step1, step2, step3, step4, step5 = st.tabs([
        "1. Audio & Stems",
        "2. Lyrics & Sync",
        "3. Visual Direction & Media",
        "4. Fast Preview",
        "5. Master Render & Blender 3D",
    ])

    # ------------------------------------------------------------------
    # STEP 1: AUDIO & 4-STEM ENGINE
    # ------------------------------------------------------------------
    with step1:
        st.subheader("Step 1: Load Track & Separate 4 Stems")
        st.caption("Upload any song (.flac, .wav, .mp3). The engine isolates Drums, Bass, Vocals, and Other so every instrument drives a dedicated physical layer.")

        c_a1, c_a2 = st.columns([1.4, 1.0])
        with c_a1:
            up_audio = st.file_uploader("Master Audio File (.flac, .wav, .mp3)", type=["flac", "wav", "mp3"], key="v6_audio_up")
            if up_audio is not None:
                saved_p = os.path.join("temp", up_audio.name)
                if saved_p != st.session_state.v6_audio_path:
                    with open(saved_p, "wb") as f:
                        f.write(up_audio.getbuffer())
                    st.session_state.v6_audio_path = saved_p
                    st.session_state.v6_audio_data = None
                    st.session_state.v6_proposals = []
                    sf_check = get_stem_folder(saved_p)
                    if stems_exist(sf_check):
                        st.session_state.v6_stem_status = {"ok": True, "method": "cache", "folder": sf_check}
                    else:
                        st.session_state.v6_stem_status = None

            if st.session_state.v6_audio_path and os.path.exists(st.session_state.v6_audio_path):
                st.audio(st.session_state.v6_audio_path)

        with c_a2:
            st.markdown("**Automatic 4-Stem Separation (Demucs / DSP Fallback)**")
            force_sep = st.checkbox("Force re-separation (ignore cache)", value=False)
            if st.button("Analyze Track & Separate 4 Stems", type="primary", use_container_width=True):
                if not st.session_state.v6_audio_path:
                    st.error("Upload an audio file first.")
                else:
                    p_st = st.progress(0)
                    msg_st = st.empty()

                    def _st_cb(frac, text):
                        p_st.progress(int(min(100, frac * 100)))
                        msg_st.text(text)

                    res_st = ensure_stems(st.session_state.v6_audio_path, force=force_sep, allow_dsp_fallback=True, progress_callback=_st_cb)
                    st.session_state.v6_stem_status = res_st
                    if res_st.get("ok"):
                        with st.spinner("Extracting multi-stem curves, BPM and song structure..."):
                            ad = analizar_audio_v5(st.session_state.v6_audio_path, fps=24, auto_stems=True, stem_folder=res_st.get("folder"))
                            st.session_state.v6_audio_data = ad
                        st.success(f"4 Stems ready ({res_st['method']}) | Folder: {res_st['folder']}")
                    else:
                        st.error("Stem separation failed. Check audio file and dependencies.")

        st.markdown(
            """
            <div class="stem-grid">
                <div class="stem-card">
                    <div class="stem-tag">DRUMS</div>
                    <div class="stem-desc">Camera punch, fisheye pulse, chromatic aberration, beat flash transitions, and 2.5D squash/stretch.</div>
                </div>
                <div class="stem-card">
                    <div class="stem-tag">BASS</div>
                    <div class="stem-desc">Fluid advection velocity, liquid floor ripples, Moire frequency, and Eclipse 3D displacement.</div>
                </div>
                <div class="stem-card">
                    <div class="stem-tag">VOCALS</div>
                    <div class="stem-desc">Exact word/syllable kinetic typography triggers, character wave deformation, and ghost echo trails.</div>
                </div>
                <div class="stem-card">
                    <div class="stem-tag">OTHER (SYNTHS / GUITARS)</div>
                    <div class="stem-desc">Optical thin-film phase shift, color modulation, 3D Tesseract rotation, and particle swarm velocity.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------------
    # STEP 2: LYRICS & HYBRID VOCAL ALIGNMENT V6
    # ------------------------------------------------------------------
    with step2:
        st.subheader("Step 2: Lyrics & Hybrid Vocal Alignment")
        st.caption("Aligns official lyrics word-by-word and syllable-by-syllable against the isolated vocals stem, with automatic hybrid recovery so initial verses are never dropped.")

        l_c1, l_c2 = st.columns([1.25, 1.0])
        with l_c1:
            up_lyr = st.file_uploader("Upload Lyrics File (.lrc, .srt, .json, .txt) - Optional", type=["lrc", "srt", "json", "txt"], key="v6_lyr_up")
            if up_lyr is not None:
                lp = os.path.join("temp", up_lyr.name)
                with open(lp, "wb") as f:
                    f.write(up_lyr.getbuffer())
                st.session_state.v6_lyrics_path = lp
                st.success(f"Loaded lyrics file: {up_lyr.name}")

            cur_text = ""
            if st.session_state.v6_lyrics_path and os.path.exists(st.session_state.v6_lyrics_path):
                with open(st.session_state.v6_lyrics_path, "r", encoding="utf-8", errors="replace") as lf:
                    cur_text = lf.read()

            lyrics_editor_val = st.text_area(
                "Paste plain lyrics (for automatic alignment) or edit LRC/SRT timestamps:",
                value=cur_text,
                height=240,
            )

            lb1, lb2, lb3 = st.columns(3)
            with lb1:
                if st.button("Save Text / Timestamps", use_container_width=True):
                    save_p = os.path.join("temp", "session_lyrics.lrc" if "[" in lyrics_editor_val else "session_lyrics.txt")
                    with open(save_p, "w", encoding="utf-8") as lf:
                        lf.write(lyrics_editor_val.strip() + "\n")
                    st.session_state.v6_lyrics_path = save_p
                    st.success(f"Saved to {save_p}")
            with lb2:
                align_model = st.selectbox("Whisper Model", ["tiny", "base", "small", "medium"], index=2, label_visibility="collapsed")
            with lb3:
                if st.button("Align to Vocals Stem (V6)", type="primary", use_container_width=True):
                    if not st.session_state.v6_audio_path:
                        st.error("Load an audio track in Step 1 first.")
                    else:
                        with st.spinner("Running Hybrid Vocal Alignment (stable-ts + DTW recovery on vocals.wav)..."):
                            st_res = ensure_stems(st.session_state.v6_audio_path, allow_dsp_fallback=True)
                            voc_wav = st_res.get("paths", {}).get("vocals")
                            al_res = align_lyrics_to_audio(
                                audio_path=st.session_state.v6_audio_path,
                                vocals_stem_path=voc_wav,
                                reference_lyrics_text=lyrics_editor_val.strip() or None,
                                model_size=align_model,
                            )
                            if al_res.get("ok"):
                                st.session_state.v6_lyrics_path = al_res["json_path"]
                                st.success(f"Aligned {len(al_res['segments'])} lines via {al_res['method']} (LRC exported to {al_res['lrc_path']})")
                                st.rerun()
                            else:
                                st.error(al_res.get("message", "Alignment failed."))

        with l_c2:
            cfg["use_lyrics_v6"] = st.checkbox("Enable Lyrics Overlay in Preview & Render", value=bool(st.session_state.v6_lyrics_path))
            st_keys = list(LYRICS_STYLES.keys())
            cur_idx = st_keys.index(cfg.get("lyrics_style", "cyberpunk_modular_neon")) if cfg.get("lyrics_style") in st_keys else 0
            cfg["lyrics_style"] = st.selectbox(
                "Artistic Typography Style (V12 Cyberpunk / Sci-Fi)",
                st_keys,
                index=cur_idx,
                format_func=lambda k: f"{k} - {LYRICS_STYLES[k]}",
            )
            fn_keys = list(LYRICS_FONTS.keys())
            cur_fn_idx = fn_keys.index(cfg.get("lyrics_font", "cyber_modular_block")) if cfg.get("lyrics_font") in fn_keys else 0
            cfg["lyrics_font"] = st.selectbox(
                "Studio Font Family (Bundled HD)",
                fn_keys,
                index=cur_fn_idx,
                format_func=lambda k: LYRICS_FONTS[k][0],
            )
            pos_opts = ["Centro", "Abajo", "Arriba"]
            cur_pos_idx = pos_opts.index(cfg.get("lyrics_pos", "Centro")) if cfg.get("lyrics_pos") in pos_opts else 0
            cfg["lyrics_pos"] = st.radio("Vertical Placement (Centro recommended)", pos_opts, index=cur_pos_idx, horizontal=True)
            cfg["lyrics_above_master"] = st.checkbox(
                "Render Lyrics Above Post-FX (Recommended: razor-sharp dark outline, zero blur/aberration)",
                value=bool(cfg.get("lyrics_above_master", True)),
            )
            if st.button("Clear Lyrics", use_container_width=True):
                st.session_state.v6_lyrics_path = ""
                cfg["use_lyrics_v6"] = False
                st.rerun()

    # ------------------------------------------------------------------
    # STEP 3: SYNESTHETIC AUTO-DIRECTOR, OPTICAL PHYSICS & MEDIA DECK
    # ------------------------------------------------------------------
    with step3:
        st.subheader("Step 3: Synesthetic Direction, Coupled Optics & Media Deck")

        sub_auto, sub_deck, sub_tl, sub_cat = st.tabs([
            "Synesthetic Auto-Director",
            "Dynamic Media Deck (Multi-Image 2.5D)",
            "Timeline & Optical Parameters",
            "Engine Catalog (29 Modes)",
        ])

        # 3A: AUTO-DIRECTOR SINESTESICO
        with sub_auto:
            st.caption("Let the engine listen to your track and automatically propose 3 distinct coupled physics + real-optics directions, or generate a V6.2 Event Director schedule with varied engines and non-overlapping phenomena.")
            ad_c1, ad_c2 = st.columns([1.4, 1.0])
            with ad_c1:
                if st.button("Generate V12 Cyberpunk Cinema Schedule (Optics Lab + Non-Overlapping Phenomena)", type="primary", use_container_width=True):
                    if not st.session_state.v6_audio_path:
                        st.error("Upload an audio track in Step 1 first.")
                    else:
                        with st.spinner("Scheduling scenes, Optics Lab worlds, and non-overlapping phenomena..."):
                            from core.event_director import build_event_schedule
                            ad = st.session_state.v6_audio_data
                            if ad is None:
                                ad = analizar_audio_v5(st.session_state.v6_audio_path, fps=24, auto_stems=True)
                                st.session_state.v6_audio_data = ad
                            lsegs = None
                            if st.session_state.v6_lyrics_path and os.path.exists(st.session_state.v6_lyrics_path):
                                try:
                                    from audio.motor_lyrics import LyricsEngine
                                    lsegs = LyricsEngine(lyrics_path=st.session_state.v6_lyrics_path).segments
                                except Exception:
                                    lsegs = None
                            title = os.path.splitext(os.path.basename(st.session_state.v6_audio_path))[0]
                            st.session_state.v6_preset_cfg = build_event_schedule(
                                ad, fps=24, seed=7, lyrics_segments=lsegs, song_title=title
                            )
                        st.success("Generated V6.2 Event Director schedule.")
                        st.rerun()
                if st.button("Generate 3 Synesthetic Visual Proposals for This Track", use_container_width=True):
                    if not st.session_state.v6_audio_path:
                        st.error("Upload an audio track in Step 1 first.")
                    else:
                        with st.spinner("Analyzing macro-structure, harmonic brightness and energy curve..."):
                            ad = st.session_state.v6_audio_data
                            if ad is None:
                                ad = analizar_audio_v5(st.session_state.v6_audio_path, fps=24, auto_stems=True)
                                st.session_state.v6_audio_data = ad
                            title = os.path.splitext(os.path.basename(st.session_state.v6_audio_path))[0]
                            st.session_state.v6_proposals = generate_three_proposals(ad, song_title=title, fps=24)
                        st.success("Generated 3 tailored synesthetic scores.")
            with ad_c2:
                avail_presets = sorted(glob.glob(os.path.join("presets_json", "*.json")))
                if avail_presets:
                    chosen_p = st.selectbox("Or Load Saved / Sample Preset JSON", avail_presets, format_func=os.path.basename)
                    if st.button("Load Selected JSON Preset", use_container_width=True):
                        st.session_state.v6_preset_cfg = load_preset_config(chosen_p)
                        st.success(f"Loaded preset: {os.path.basename(chosen_p)}")
                        st.rerun()

            if st.session_state.v6_proposals:
                p_cols = st.columns(3)
                for p_idx, prop in enumerate(st.session_state.v6_proposals):
                    with p_cols[p_idx]:
                        st.markdown(
                            f'<div class="proposal-card">'
                            f'<h4>Option {p_idx+1}: {prop["name"].split(" - ")[-1]}</h4>'
                            f'<p>{prop["archetype_summary"]}</p>'
                            f'<p style="margin-top:8px;color:#67E8F9;font-family:JetBrains Mono,monospace;font-size:0.72rem;">'
                            f'Optics: {prop["optics_mode"]} | Palette: {prop["palette"]} | Sections: {len(prop["timeline"])}</p>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if st.button(f"Apply Proposal {p_idx+1}", key=f"apply_prop_{p_idx}", use_container_width=True):
                            st.session_state.v6_preset_cfg = prop
                            st.success(f"Applied: {prop['name']}")
                            st.rerun()

        # 3B: DYNAMIC MEDIA DECK (UNLIMITED IMAGES)
        with sub_deck:
            st.caption("Upload any number of illustrations or artwork layers (2, 5, 15...). The Dynamic Media Deck sequences them across acts with liquid rubber-hose warping, soft feathered edges or transparent cutouts, mirror echoes, and vocal trails.")

            md_top1, md_top2 = st.columns([1.2, 1.0])
            with md_top1:
                deck_folders = [os.path.join("assets", "media_deck")]
                for sub_d in sorted(os.listdir("assets")) if os.path.isdir("assets") else []:
                    full_sub = os.path.join("assets", sub_d)
                    if os.path.isdir(full_sub) and sub_d != "fonts" and full_sub not in deck_folders:
                        deck_folders.append(full_sub)
                sel_folder = st.selectbox("Active Media Folder", deck_folders, index=deck_folders.index(st.session_state.v6_media_dir) if st.session_state.v6_media_dir in deck_folders else 0)
                st.session_state.v6_media_dir = sel_folder
            with md_top2:
                cfg["enable_stage_25d"] = st.checkbox("Enable Dynamic 2.5D Media Deck (Unchecked = Pure Physics + Deep Space)", value=bool(cfg.get("enable_stage_25d", False)))

            multi_ups = st.file_uploader(
                "Add Images to Active Deck (.png, .jpg, .jpeg, .webp - multiple allowed)",
                type=["png", "jpg", "jpeg", "webp"],
                accept_multiple_files=True,
                key="v6_deck_uploader",
            )
            if multi_ups:
                for mf in multi_ups:
                    raw = np.frombuffer(mf.getbuffer(), dtype=np.uint8)
                    dec = cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)
                    if dec is not None:
                        base_name = os.path.splitext(mf.name)[0]
                        out_png = os.path.join(st.session_state.v6_media_dir, f"{base_name}.png")
                        if dec.ndim == 2:
                            dec = cv2.cvtColor(dec, cv2.COLOR_GRAY2BGRA)
                        elif dec.shape[2] == 3:
                            dec = auto_cutout_rgba(dec)
                        cv2.imwrite(out_png, dec)
                st.success(f"Added {len(multi_ups)} image(s) to {st.session_state.v6_media_dir}.")
                st.rerun()

            ss_cfg = st.session_state.v6_sprite_settings
            s_c1, s_c2, s_c3, s_c4 = st.columns(4)
            with s_c1:
                ss_cfg["global_sprite_scale"] = st.slider("Scale", 0.3, 2.0, float(ss_cfg.get("global_sprite_scale", 1.0)), 0.05)
            with s_c2:
                ss_cfg["cycle_sec"] = st.slider("Cycle Interval (s)", 4.0, 30.0, float(ss_cfg.get("cycle_sec", 14.0)), 1.0)
            with s_c3:
                ss_cfg["glow_strength"] = st.slider("Rim Glow", 0.0, 1.5, float(ss_cfg.get("glow_strength", 0.55)), 0.05)
            with s_c4:
                ss_cfg["soft_feather"] = st.checkbox("Soft Feathered Edges", value=bool(ss_cfg.get("soft_feather", True)))
                ss_cfg["blend_screen"] = st.checkbox("Additive / Screen Blend", value=bool(ss_cfg.get("blend_screen", False)))

            current_imgs = _count_deck_images(st.session_state.v6_media_dir)
            if current_imgs:
                st.markdown(f"**Active Deck Layers ({len(current_imgs)}):**")
                g_cols = st.columns(min(4, len(current_imgs)))
                for idx_img, img_p in enumerate(current_imgs[:12]):
                    with g_cols[idx_img % len(g_cols)]:
                        im = cv2.imread(img_p, cv2.IMREAD_UNCHANGED)
                        if im is not None:
                            prev = make_checkerboard_preview(im, max_size=220)
                            st.image(cv2.cvtColor(prev, cv2.COLOR_BGR2RGB), caption=os.path.basename(img_p), use_container_width=True)
            else:
                st.info("No images in the active deck. Upload artwork above or disable Stage 2.5D for pure physics rendering.")

        # 3C: TIMELINE & OPTICAL PARAMETERS
        with sub_tl:
            st.caption("Configure the optical physics mode, curated color palette, ACES post-FX preset, and the multi-act engine timeline.")
            op1, op2, op3, op4 = st.columns(4)
            with op1:
                optics_choices = ["thin_film", "caustics", "curated", "quantum_phase", "standard"]
                cur_op = cfg.get("optics_mode", "thin_film")
                cfg["optics_mode"] = st.selectbox("Optical Physics Mode", optics_choices, index=optics_choices.index(cur_op) if cur_op in optics_choices else 0)
            with op2:
                pal_choices = list(CURATED_PALETTES.keys())
                cur_pal = cfg.get("palette", pal_choices[0])
                cfg["palette"] = st.selectbox("Curated Palette", pal_choices, index=pal_choices.index(cur_pal) if cur_pal in pal_choices else 0)
            with op3:
                art_choices = list(ART_PRESETS.keys())
                cur_art = cfg.get("art_preset", art_choices[0])
                cfg["art_preset"] = st.selectbox("Post-FX & Film Preset", art_choices, index=art_choices.index(cur_art) if cur_art in art_choices else 0)
            with op4:
                cfg["show_tesseract"] = st.checkbox("Show Tesseract / Hypercube", value=bool(cfg.get("show_tesseract", False)), help="Off by default so the hypercube never covers the physics engines continuously.")

            tl_list = cfg.get("timeline", DEFAULT_UNIVERSAL_PRESET["timeline"])
            st.markdown(_render_timeline_strip(tl_list), unsafe_allow_html=True)

            df_tl = pd.DataFrame(tl_list)
            edited_df = st.data_editor(
                df_tl,
                num_rows="dynamic",
                use_container_width=True,
                column_config={
                    "engine": st.column_config.SelectboxColumn("Engine", options=ALL_V6_ENGINES, required=True),
                    "transition": st.column_config.SelectboxColumn("Transition", options=ALL_V4_TRANSITIONS, required=True),
                    "act": st.column_config.NumberColumn("Act (0-2)", min_value=0, max_value=2, step=1),
                },
                key="v6_tl_editor",
            )
            if st.button("Apply Timeline Edits", use_container_width=False):
                cfg["timeline"] = edited_df.to_dict(orient="records")
                st.success("Timeline updated.")
                st.rerun()

        # 3D: ENGINE CATALOG (20 MODES)
        with sub_cat:
            st.caption("Complete catalog of all 20 physics, optical, and mathematical engines available in Cosmic Generator V6.")
            cat_rows = [
                {"Engine": eng, "Description": ENGINE_DESCRIPTIONS.get(eng, "Mathematical & physical simulation engine.")}
                for eng in ALL_V6_ENGINES
            ]
            st.dataframe(pd.DataFrame(cat_rows), use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # STEP 4: FAST PREVIEW (1-FRAME <1s & 3s AUDIO-SYNC BURST)
    # ------------------------------------------------------------------
    with step4:
        st.subheader("Step 4: Fast Visual Preview")
        st.caption("Validate optical physics, palette, media deck, and kinetic lyrics in under 1 second before committing to a full render.")

        p_c1, p_c2, p_c3, p_c4 = st.columns(4)
        with p_c1:
            prev_time = st.number_input("Preview Timestamp (sec)", min_value=0.0, max_value=900.0, value=30.0, step=1.0)
        with p_c2:
            prev_res = st.selectbox("Preview Resolution", ["854x480 (Fast)", "1280x720 (HD)"], index=0)
            pw, ph = (1280, 720) if "1280" in prev_res else (854, 480)
        with p_c3:
            prev_symbols = st.checkbox("Optical Vectors & Eclipse", value=True)
        with p_c4:
            burst_dur = st.slider("Burst Duration (sec)", 2.0, 6.0, 3.0, 0.5)

        b_col1, b_col2 = st.columns(2)
        with b_col1:
            if st.button("Render 1-Frame Instant Preview", type="primary", use_container_width=True):
                with st.spinner("Simulating physics frame..."):
                    sp_dir = st.session_state.v6_media_dir if cfg.get("enable_stage_25d", False) else None
                    lyr_p = st.session_state.v6_lyrics_path if cfg.get("use_lyrics_v6", True) and st.session_state.v6_lyrics_path else None
                    frame_bgr = render_preview_frame(
                        time_sec=float(prev_time),
                        preset_cfg=cfg,
                        sprites_dir=sp_dir,
                        width=pw,
                        height=ph,
                        enable_symbols=prev_symbols,
                        lyrics_path=lyr_p,
                        lyrics_style=cfg.get("lyrics_style", "cyberpunk_modular_neon"),
                        lyrics_pos=cfg.get("lyrics_pos", "Centro"),
                        lyrics_font=cfg.get("lyrics_font", "cyber_modular_block"),
                        lyrics_above_master=bool(cfg.get("lyrics_above_master", True)),
                        sprite_settings=st.session_state.v6_sprite_settings,
                        deep_space_layer=bool(cfg.get("deep_space_layer", True)),
                        space_containment=float(cfg.get("space_containment", 0.60)),
                        ca_strength=float(cfg.get("ca_strength", 0.0)),
                    )
                    out_png = os.path.join("temp", "v6_preview_frame.png")
                    cv2.imwrite(out_png, frame_bgr)
                    st.image(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB), caption=f"Frame @ {prev_time:.1f}s ({pw}x{ph})", use_container_width=True)

        with b_col2:
            if st.button("Render Audio-Synced Burst (MP4)", use_container_width=True):
                if not st.session_state.v6_audio_path:
                    st.error("Upload an audio track in Step 1 first.")
                else:
                    with st.spinner(f"Rendering {burst_dur:.1f}s preview burst..."):
                        sp_dir = st.session_state.v6_media_dir if cfg.get("enable_stage_25d", False) else None
                        lyr_p = st.session_state.v6_lyrics_path if cfg.get("use_lyrics_v6", True) and st.session_state.v6_lyrics_path else None
                        burst_out = os.path.join("temp", "v6_preview_burst.mp4")
                        ok = render_preview_burst(
                            ruta_audio=st.session_state.v6_audio_path,
                            output_path=burst_out,
                            start_sec=float(prev_time),
                            duration_sec=float(burst_dur),
                            preset_cfg=cfg,
                            sprites_dir=sp_dir,
                            width=pw,
                            height=ph,
                            fps=24,
                            lyrics_path=lyr_p,
                            lyrics_style=cfg.get("lyrics_style", "cyberpunk_modular_neon"),
                            lyrics_pos=cfg.get("lyrics_pos", "Centro"),
                            lyrics_font=cfg.get("lyrics_font", "cyber_modular_block"),
                            lyrics_above_master=bool(cfg.get("lyrics_above_master", True)),
                            enable_symbols=prev_symbols,
                            sprite_settings=st.session_state.v6_sprite_settings,
                            camera_mode="auto",
                            camera_intensity=0.8,
                            posterize_fps=0,
                            deep_space_layer=bool(cfg.get("deep_space_layer", True)),
                            space_containment=float(cfg.get("space_containment", 0.60)),
                            ca_strength=float(cfg.get("ca_strength", 0.0)),
                        )
                        if ok and os.path.exists(burst_out):
                            st.video(burst_out)
                        else:
                            st.error("Burst render failed. Check console output.")

    # ------------------------------------------------------------------
    # STEP 5: MASTER RENDER & BLENDER 5.x 3D PIPELINE
    # ------------------------------------------------------------------
    with step5:
        st.subheader("Step 5: Master Video Render & Blender 3D")
        r_c1, r_c2, r_c3, r_c4 = st.columns(4)
        with r_c1:
            res_opt = st.selectbox("Master Resolution", ["1280x720 (HD)", "1920x1080 (Full HD)", "1080x1920 (Vertical 9:16)"], index=1)
            if "1920x1080" in res_opt:
                rw, rh = 1920, 1080
            elif "1080x1920" in res_opt:
                rw, rh = 1080, 1920
            else:
                rw, rh = 1280, 720
        with r_c2:
            r_fps = st.selectbox("FPS", [24, 30, 60], index=0)
        with r_c3:
            r_start = st.number_input("Start Time (sec)", min_value=0.0, value=0.0, step=1.0)
        with r_c4:
            r_dur = st.number_input("Duration (sec, 0 = Full Song)", min_value=0.0, value=0.0, step=5.0)

        cam_c1, cam_c2, cam_c3 = st.columns(3)
        with cam_c1:
            r_cam_mode = st.selectbox(
                "Virtual Camera Choreography",
                ALL_V7_CAMERA_MODES,
                index=0,
                format_func=lambda k: CAMERA_MODES.get(k, k),
            )
        with cam_c2:
            r_cam_int = st.slider("Camera Motion Intensity", 0.0, 1.8, 1.1, 0.1)
        with cam_c3:
            r_cadence = st.selectbox("Motion Cadence", ["Fluid Native (24/30/60 fps)", "Indie 2D Posterize (12 fps)"], index=0)
            r_post_fps = 12 if "12 fps" in r_cadence else 0

        ds_c1, ds_c2, ds_c3 = st.columns(3)
        with ds_c1:
            cfg["deep_space_layer"] = st.checkbox(
                "Native 1080p Deep Space Layer (Warp Stars + Orbits + Constellations)",
                value=bool(cfg.get("deep_space_layer", True)),
            )
        with ds_c2:
            cfg["space_containment"] = st.slider(
                "Deep Space Black Containment (0 = Full Screen, 0.65 = Floating Cosmic Portal)",
                0.0, 1.0, float(cfg.get("space_containment", 0.60)), 0.05,
            )
        with ds_c3:
            cfg["ca_strength"] = st.slider(
                "Chromatic Aberration (0.0 = Maximum HD Sharpness)",
                0.0, 3.0, float(cfg.get("ca_strength", 0.0)), 0.25,
            )

        out_title = os.path.splitext(os.path.basename(st.session_state.v6_audio_path))[0] if st.session_state.v6_audio_path else "cosmic_v7"
        default_out = os.path.join("RENDERS", f"{out_title}_V12_CYBERPUNK.mp4")
        out_path_input = st.text_input("Output Video Path", value=default_out)

        if st.button("Start Master V12 Cyberpunk Render", type="primary", use_container_width=True):
            if not st.session_state.v6_audio_path:
                st.error("Upload an audio track in Step 1 first.")
            else:
                log_box = st.empty()
                redirector = StreamlitLogRedirector(log_box)
                old_stdout = sys.stdout
                sys.stdout = redirector
                try:
                    sp_dir = st.session_state.v6_media_dir if cfg.get("enable_stage_25d", False) else None
                    lyr_p = st.session_state.v6_lyrics_path if cfg.get("use_lyrics_v6", True) and st.session_state.v6_lyrics_path else None
                    ok = generar_video_cinema_v12(
                        ruta_audio=st.session_state.v6_audio_path,
                        output_path=out_path_input,
                        preset_cfg=cfg,
                        sprites_dir=sp_dir,
                        width=rw,
                        height=rh,
                        fps=int(r_fps),
                        posterize_fps=int(r_post_fps),
                        start_sec=float(r_start),
                        duracion=float(r_dur) if r_dur > 0 else None,
                        enable_symbols=True,
                        use_stems=True,
                        auto_stems=True,
                        use_lyrics=bool(lyr_p),
                        lyrics_path=lyr_p,
                        lyrics_style=cfg.get("lyrics_style", "cyberpunk_modular_neon"),
                        lyrics_pos=cfg.get("lyrics_pos", "Centro"),
                        lyrics_font=cfg.get("lyrics_font", "cyber_modular_block"),
                        lyrics_above_master=bool(cfg.get("lyrics_above_master", True)),
                        sprite_settings=st.session_state.v6_sprite_settings,
                        camera_mode=r_cam_mode,
                        camera_intensity=float(r_cam_int),
                        deep_space_layer=bool(cfg.get("deep_space_layer", True)),
                        space_containment=float(cfg.get("space_containment", 0.60)),
                        ca_strength=float(cfg.get("ca_strength", 0.0)),
                    )
                    if ok and os.path.exists(out_path_input):
                        st.session_state.v6_last_render = out_path_input
                        st.success(f"Master render completed: {out_path_input}")
                    else:
                        st.error("Render did not finish. Review logs above.")
                finally:
                    sys.stdout = old_stdout

        if st.session_state.v6_last_render and os.path.exists(st.session_state.v6_last_render):
            st.video(st.session_state.v6_last_render)

        st.markdown("---")
        st.markdown("### Blender 5.3+ 3D Scene Pipeline")
        bl_c1, bl_c2, bl_c3 = st.columns(3)
        with bl_c1:
            bl_prof = st.selectbox("Hardware Profile", list(BLENDER_HARDWARE_PROFILES.keys()), index=0)
        with bl_c2:
            bl_script = st.text_input("Export Script Path", value=os.path.join("temp", f"{out_title}_blender_v6.py"))
        with bl_c3:
            bl_vid = st.text_input("Blender Video Output", value=os.path.join("RENDERS", f"{out_title}_BLENDER_V6.mp4"))

        bc1, bc2 = st.columns(2)
        with bc1:
            if st.button("Export Blender 5.x Scene Script (.py)", use_container_width=True):
                ad = st.session_state.v6_audio_data
                if ad is None and st.session_state.v6_audio_path:
                    ad = analizar_audio_v5(st.session_state.v6_audio_path, fps=24, auto_stems=True)
                    st.session_state.v6_audio_data = ad
                export_blender_scene_script(
                    output_script_path=bl_script,
                    audio_path=st.session_state.v6_audio_path,
                    bg_video_path=st.session_state.v6_last_render,
                    sprites_dir=st.session_state.v6_media_dir,
                    audio_data=ad,
                    fps=24,
                    width=1280 if bl_prof == "INTEGRATED_FAST" else 1920,
                    height=720 if bl_prof == "INTEGRATED_FAST" else 1080,
                    render_engine="CYCLES" if bl_prof == "CYCLES_CPU_OIDN" else "EEVEE",
                    hardware_profile=bl_prof,
                )
                st.success(f"Exported Blender script: {bl_script}")
        with bc2:
            if st.button("Run Blender Headless Render", use_container_width=True):
                if not os.path.exists(bl_script):
                    st.error("Export the Blender script first.")
                else:
                    with st.spinner("Running Blender 5.x headless render..."):
                        ok_bl, logs_bl = run_blender_headless(
                            script_path=bl_script,
                            render_animation=True,
                            output_video_path=bl_vid,
                        )
                        if ok_bl and os.path.exists(bl_vid):
                            st.success(f"Blender render complete: {bl_vid}")
                            st.video(bl_vid)
                        else:
                            st.error("Blender headless render failed.")
                            st.code(logs_bl[-2000:], language="bash")

# ==============================================================================
# SECCION 2: CLASSIC & EXPERIMENTAL ENGINES (SINGLE-ENGINE GOD MODE)
# ==============================================================================
elif section == "Classic & Experimental Engines":
    st.title("Classic & Experimental Engines")
    st.caption("Direct single-engine or classic mix rendering via the God Mode pipeline.")

    c_audio = st.file_uploader("Upload Audio (.wav, .mp3, .flac)", type=["wav", "mp3", "flac"], key="classic_audio")
    classic_modes = [
        "Mix (Todos los Motores)",
        "Gray-Scott Puro",
        "Kuramoto-Sivashinsky (Fuego)",
        "Gross-Pitaevskii (Cuántica)",
        "Ecuación de Ondas (Líquido)",
        "Allen-Cahn / Ohta-Kawasaki (Burbujas)",
        "Cahn-Hilliard Clásico (Aceite y Agua)",
        "KdV (Tsunamis)",
        "Caos 3D (Atractores de Lorenz)",
        "Geometría Sagrada (Fractales IFS)",
        "Red Neuronal Rápida (CPPN)",
        "Entidades Alienígenas (Pareidolia)",
        "Relatividad General (Agujeros Negros)",
    ]
    c_mode = st.selectbox("Visual Mode", classic_modes)
    cc1, cc2, cc3 = st.columns(3)
    with cc1:
        c_fps = st.number_input("FPS", min_value=15, max_value=60, value=24, key="classic_fps")
    with cc2:
        c_dur = st.number_input("Duration (sec, 0 = Full)", min_value=0, max_value=900, value=15, key="classic_dur")
    with cc3:
        c_res = st.selectbox("Resolution", ["1280x720", "1920x1080", "1080x1920"], key="classic_res")
    cw, ch = map(int, c_res.split("x"))

    if st.button("Render Classic Engine Video", type="primary"):
        if c_audio is None:
            st.error("Upload an audio file first.")
        else:
            tmp_a = os.path.join("temp", c_audio.name)
            with open(tmp_a, "wb") as f:
                f.write(c_audio.getbuffer())
            out_vid = os.path.join("RENDERS", f"CLASSIC_{os.path.splitext(c_audio.name)[0]}.mp4")
            with st.spinner("Rendering classic engine..."):
                generar_animacion_god_mode(
                    ruta_audio=tmp_a,
                    output_path=out_vid,
                    modo=c_mode,
                    fps=int(c_fps),
                    duracion=int(c_dur) if c_dur > 0 else None,
                    width=cw,
                    height=ch,
                )
            if os.path.exists(out_vid):
                st.success(f"Completed: {out_vid}")
                st.video(out_vid)

# ==============================================================================
# SECCION 3: PHYSICS LAB (DETERMINISTIC PDE INSPECTOR)
# ==============================================================================
elif section == "Physics Lab (Deterministic)":
    st.title("Physics Lab (Deterministic)")
    st.caption("Inspect single-frame deterministic responses across the 20 V6 physical and optical engines.")

    pl1, pl2, pl3 = st.columns(3)
    with pl1:
        lab_eng = st.selectbox("Engine", ALL_V6_ENGINES, key="lab_eng")
    with pl2:
        lab_opt = st.selectbox("Optics Mode", ["thin_film", "caustics", "curated", "quantum_phase", "standard"], key="lab_opt")
    with pl3:
        lab_pal = st.selectbox("Palette", list(CURATED_PALETTES.keys()), key="lab_pal")
    lab_t = st.slider("Simulation Time (sec)", 0.0, 120.0, 12.0, 0.5)

    if st.button("Simulate Physics Frame", type="primary"):
        lab_cfg = dict(DEFAULT_UNIVERSAL_PRESET)
        lab_cfg["optics_mode"] = lab_opt
        lab_cfg["palette"] = lab_pal
        lab_cfg["timeline"] = [{"start": 0.0, "end": 999.0, "engine": lab_eng, "transition": "cross_dissolve", "act": 1, "label": lab_eng}]
        fr = render_preview_frame(time_sec=float(lab_t), preset_cfg=lab_cfg, width=960, height=540, enable_symbols=False)
        st.image(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB), caption=f"{lab_eng} | {lab_opt} | {lab_pal}", use_container_width=True)

# ==============================================================================
# SECCION 4: DIRECTOR IA (MONTAGE)
# ==============================================================================
elif section == "Director IA (Montage)":
    st.title("Director IA (Neural Montage)")
    st.caption("Automatically assemble and synchronize existing rendered clips to an audio track.")
    ia_audio = st.file_uploader("Upload Audio (.wav, .mp3, .flac)", type=["wav", "mp3", "flac"], key="ia_audio_v6")
    ia_clips = st.text_input("Source Clips Directory (Optional, defaults to RENDERS)", value="RENDERS")
    ia_dur = st.number_input("Test Duration (sec, 0 = Full)", min_value=0, max_value=900, value=0)

    if st.button("Start Neural Montage", type="primary"):
        if ia_audio is None:
            st.error("Upload an audio file first.")
        else:
            tmp_ia = os.path.join("temp", ia_audio.name)
            with open(tmp_ia, "wb") as f:
                f.write(ia_audio.getbuffer())
            from ai.director_ai import generar_montaje_ia
            out_ia = os.path.join("RENDERS", f"IA_DIRECTOR_{os.path.splitext(ia_audio.name)[0]}.mp4")
            with st.spinner("Running Director IA montage..."):
                res_ia = generar_montaje_ia(
                    audio_path=tmp_ia,
                    duration_arg=int(ia_dur) if ia_dur > 0 else None,
                    clips_dir_arg=ia_clips.strip() or None,
                    output_filename=out_ia,
                )
            if res_ia and os.path.exists(res_ia):
                st.success(f"Montage complete: {res_ia}")
                st.video(res_ia)
            else:
                st.error("Director IA could not complete the montage. Ensure rendered clips exist in the source folder.")

# ==============================================================================
# SECCION 5: SYSTEM & PRESETS
# ==============================================================================
elif section == "System & Presets":
    st.title("System & Presets")
    hw = detect_hardware_profile()
    st.json(hw)
    st.markdown("### Saved Presets (`presets_json/`)")
    for p_file in sorted(glob.glob(os.path.join("presets_json", "*.json"))):
        st.text(p_file)
