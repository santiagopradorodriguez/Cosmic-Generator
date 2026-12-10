"""Perfiles de exportacion, resolucion de paleta/neon y descubrimiento de stems vocales limpios."""
from __future__ import annotations

import json
import os

from core.palette_engine import COMMERCIAL_PRESETS, extract_palette_from_cover
from core.synesthetic_ai_brain import ALL_20_ENGINES

AUDIO_EXTS = (".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aac")

NEON_PROFILES = {
    "low":    {"neon_vibrancy": 1.06, "bloom_strength": 0.36, "chromatic_aberration": 0.04},
    "medium": {"neon_vibrancy": 1.24, "bloom_strength": 0.48, "chromatic_aberration": 0.10},
    "high":   {"neon_vibrancy": 1.42, "bloom_strength": 0.58, "chromatic_aberration": 0.16},
    "ultra":  {"neon_vibrancy": 1.58, "bloom_strength": 0.68, "chromatic_aberration": 0.22},
}

ART_MODES = ("auto", "cinema_hdr", "analog_cel")
RENDER_TARGETS = ("preview", "master_16x9", "visualizer_16x9", "reel_9x16", "spotify_canvas", "all")


def slugify(text: str, default: str = "project") -> str:
    s = "".join(c if c.isalnum() else "_" for c in str(text or default)).strip("_").lower()
    return s or default


def load_project_config(path: str) -> dict:
    """Carga un archivo de configuracion de proyecto (.json o .yaml)."""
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


def resolve_palette_and_postfx(
    cfg: dict,
    plan: dict,
    preset_choice: str | None = None,
    cover_path: str | None = None,
    neon: str = "high",
) -> tuple[dict, dict]:
    """Resuelve la paleta bloqueada (preset explicito > portada > ADN sinestesico auto) y el perfil de PostFX/Neon."""
    p_choice = str(preset_choice or cfg.get("preset") or "auto").lower()
    pal_cfg = dict(cfg.get("palette", {}))
    postfx_cfg = dict(cfg.get("postfx", {}))
    has_cover = bool(cover_path and os.path.exists(cover_path))

    if p_choice in COMMERCIAL_PRESETS:
        p_def = COMMERCIAL_PRESETS[p_choice]
        pal_cfg = {**p_def["palette"], **pal_cfg}
        postfx_cfg = {**p_def["postfx"], **postfx_cfg}
    elif has_cover and (pal_cfg.get("extract_from_cover") or pal_cfg.get("mode") == "cover_auto"):
        pal_cfg = {**extract_palette_from_cover(cover_path), **pal_cfg}
    else:
        auto_c = plan.get("auto_color") or {}
        if auto_c.get("palette"):
            pal_cfg = dict(auto_c["palette"])
        if auto_c.get("postfx_hints"):
            postfx_cfg = {**postfx_cfg, **auto_c["postfx_hints"]}

    neon_lvl = str(neon or "high").lower()
    postfx_cfg.update(NEON_PROFILES.get(neon_lvl, NEON_PROFILES["high"]))
    return pal_cfg, postfx_cfg


def pick_auto_preview_window(plan: dict, duration: float, default_dur: float = 28.0) -> tuple[float, float]:
    """100% Song-Invariant preview window: 8s pre-drop buildup + 20s first chorus drop."""
    secs = plan.get("sections") or []
    drops = [s for s in secs if s.get("structural_hit") and float(s["start"]) >= 8.0]
    if drops:
        st = max(0.0, float(drops[0]["start"]) - 8.0)
        return round(st, 2), min(default_dur, max(8.0, duration - st))
    choruses = [s for s in secs if s.get("role") == "chorus" and float(s["start"]) >= 6.0]
    if choruses:
        st = max(0.0, float(choruses[0]["start"]) - 6.0)
        return round(st, 2), min(default_dur, max(8.0, duration - st))
    st = min(max(0.0, duration * 0.22), max(0.0, duration - default_dur))
    return round(st, 2), min(default_dur, max(8.0, duration - st))


def resolve_target_spec(cfg: dict, target_name: str, plan: dict) -> dict:
    """Devuelve las especificaciones efectivas (resolucion, fps, ventana, audio, watermark) del target."""
    dur = float(plan.get("duration", 180.0))
    auto_prev_st, auto_prev_dur = pick_auto_preview_window(plan, dur, 28.0)
    choruses = [s for s in plan.get("sections", []) if s.get("role") == "chorus"]
    auto_chorus_st = float(choruses[0]["start"]) if choruses else max(0.0, dur * 0.28)

    default_specs = {
        "master_16x9":     {"width": 1920, "height": 1080, "fps": 24, "lyrics": True,  "crf": 18, "maxrate": "14M", "audio": True},
        "visualizer_16x9": {"width": 1920, "height": 1080, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "14M", "audio": True},
        "reel_9x16":       {"width": 1080, "height": 1920, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "12M", "audio": True,  "start": auto_chorus_st, "duration": 15.0},
        "spotify_canvas":  {"width": 1080, "height": 1920, "fps": 24, "lyrics": False, "crf": 18, "maxrate": "10M", "audio": False, "start": auto_chorus_st + 2.0, "duration": 8.0, "loop_crossfade": 1.2},
        "preview":         {"width": 1280, "height": 720,  "fps": 24, "lyrics": True,  "crf": 20, "maxrate": "8M",  "audio": True,  "start": auto_prev_st, "duration": auto_prev_dur, "watermark": "PREVIEW - COSMIC GENERATOR V4"},
    }
    exports = cfg.get("exports", {})
    return {**default_specs.get(target_name, default_specs["master_16x9"]), **exports.get(target_name, {})}


def discover_best_vocals_wav(
    explicit_vocals: str | None = None,
    proj_meta: dict | None = None,
    audio_data: dict | None = None,
    audio_path: str | None = None,
    stems_root: str = "STEMS",
) -> str:
    """Prioriza stems vocales limpios de estudio (ej. STEMS/04_Voces.wav) antes del vocals.wav de Demucs."""
    for cand in (explicit_vocals, (proj_meta or {}).get("vocals_wav")):
        if cand and os.path.exists(cand):
            return str(cand)

    if stems_root and os.path.isdir(stems_root):
        for fn_s in sorted(os.listdir(stems_root)):
            low_s = fn_s.lower()
            if low_s.endswith((".wav", ".flac")) and any(k in low_s for k in ("voce", "voz", "vocal", "lead")):
                cand_studio = os.path.join(stems_root, fn_s)
                if os.path.isfile(cand_studio):
                    return cand_studio

    ad_voc = (audio_data or {}).get("vocals_wav") or ""
    if ad_voc and os.path.exists(ad_voc):
        return str(ad_voc)

    if audio_path:
        stem_base = os.path.splitext(os.path.basename(audio_path))[0]
        for cand_v in [
            os.path.join(stems_root, "htdemucs_6s", stem_base, "vocals.wav"),
            os.path.join(stems_root, "htdemucs", stem_base, "vocals.wav"),
            os.path.join(stems_root, stem_base, "vocals.wav"),
        ]:
            if os.path.exists(cand_v):
                return cand_v

    if stems_root and os.path.isdir(stems_root):
        for r_s, _, fs_s in os.walk(stems_root):
            if "vocals.wav" in fs_s:
                return os.path.join(r_s, "vocals.wav")
    return ""


def build_default_project_cfg(
    audio_path: str,
    title: str | None = None,
    artist: str = "",
    lyrics_path: str = "",
    vocals_wav: str = "",
    cover_art_path: str = "",
    output_dir: str | None = None,
    preset: str = "auto",
    seed: int = 42,
    neon: str = "high",
    art_mode: str = "auto",
) -> dict:
    """Construye un diccionario de configuracion de proyecto estandarizado (CLI y Web API)."""
    base_name = os.path.splitext(os.path.basename(audio_path or "project"))[0]
    proj_title = title or base_name
    slug = slugify(proj_title)
    out_d = output_dir or os.path.join("RENDERS", f"{slug}_v4")
    pal_mode = "cover_auto" if (cover_art_path and os.path.exists(cover_art_path)) else ("auto_synesthetic" if preset == "auto" else "preset")
    neon_cfg = NEON_PROFILES.get(str(neon).lower(), NEON_PROFILES["high"])

    return {
        "project": {
            "title": proj_title,
            "artist": artist,
            "audio_path": audio_path,
            "vocals_wav": vocals_wav,
            "lyrics_path": lyrics_path,
            "cover_art_path": cover_art_path,
            "output_dir": out_d,
            "seed": int(seed),
            "auto_stems": True,
        },
        "preset": preset,
        "art_mode": art_mode,
        "palette": {
            "mode": pal_mode,
            "preset": "cyber_neon" if preset == "auto" else preset,
            "extract_from_cover": bool(cover_art_path and os.path.exists(cover_art_path)),
        },
        "typography": {
            "style": "editorial_drift",
            "font": "editorial_clean",
            "tracking": 0.14,
            "case": "upper",
            "position": "center_lower",
        },
        "direction": {
            "allowed_engines": list(ALL_20_ENGINES),
        },
        "postfx": {
            "film_grain": 0.032,
            "vignette": 0.28,
            "bloom_strength": neon_cfg["bloom_strength"],
            "atmosphere_glow": 0.15,
            "chromatic_aberration": neon_cfg["chromatic_aberration"],
            "neon_vibrancy": neon_cfg["neon_vibrancy"],
        },
        "exports": {},
    }
