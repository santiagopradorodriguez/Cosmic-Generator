"""LLM Director V5 for Cosmic-Generator.

Uses the current `google-genai` SDK (`client.interactions.create`) with
`gemini-4-neon` (default) and `gemini-4-hydrogen` fallback.
Degrades gracefully to `None` when no API key is configured or offline so
`synesthetic_ai_brain.py` can fall back to deterministic MIR heuristics.
"""
from __future__ import annotations

import json
import os
import re
import time
from typing import Any

DEFAULT_PRIMARY_MODEL = "gemini-4-helium"
DEFAULT_FALLBACK_MODEL = "gemini-4-hydrogen"
DEFAULT_MODEL_CASCADE = (
    "gemini-4-helium",
    "gemini-4-neon",
    "gemini-4-hydrogen",
    "gemma-4-31b-it",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
)
RETRY_ON_503_MODELS = {"gemini-4-helium", "gemini-4-hydrogen", "gemma-4-31b-it"}

FORBIDDEN_HYBRID_PAIRS = {
    ("LIGHT_GATE_TUNNEL", "QUANTUM_ORBITALS"),
    ("LIGHT_GATE_TUNNEL", "PRISMATIC_CRYSTAL"),
    ("MOIRE_TUNNEL", "QUANTUM_ORBITALS"),
    ("MOIRE_TUNNEL", "PRISMATIC_CRYSTAL"),
    ("QUANTUM_ORBITALS", "LIGHT_GATE_TUNNEL"),
    ("PRISMATIC_CRYSTAL", "LIGHT_GATE_TUNNEL"),
    ("QUANTUM_ORBITALS", "MOIRE_TUNNEL"),
    ("PRISMATIC_CRYSTAL", "MOIRE_TUNNEL"),
}


def _load_dotenv_if_present() -> None:
    """Loads key=value pairs from project root .env without overriding existing env vars."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env_path = os.path.join(root, ".env")
    if not os.path.isfile(env_path):
        return
    try:
        with open(env_path, "r", encoding="utf-8") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception:
        pass


def get_gemini_api_key() -> str | None:
    _load_dotenv_if_present()
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if key and key.strip():
        return key.strip()
    return None


def _extract_json_object(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        obj = json.loads(cleaned)
        return obj if isinstance(obj, dict) else None
    except Exception:
        pass
    m = re.search(r"\{.*\}", cleaned, flags=re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def validate_llm_direction_payload(
    raw: dict[str, Any] | None,
    allowed_engines: list[str],
    valid_section_ids: set[int],
    duration: float,
) -> dict[str, Any] | None:
    """Strictly sanitizes and validates structured LLM Director output."""
    if not isinstance(raw, dict):
        return None
    allowed_set = {str(e).upper() for e in allowed_engines}
    dur = max(1.0, float(duration or 180.0))

    art_mode = str(raw.get("art_mode", "cinema_hdr")).lower()
    if art_mode not in ("cinema_hdr", "analog_cel"):
        art_mode = "cinema_hdr"

    neon_level = str(raw.get("neon_level", "high")).lower()
    if neon_level not in ("low", "medium", "high", "ultra"):
        neon_level = "high"

    sec_dir_clean: dict[int, dict[str, Any]] = {}
    raw_sec_dir = raw.get("section_direction") or {}
    if isinstance(raw_sec_dir, dict):
        for k, val in raw_sec_dir.items():
            try:
                sid = int(k)
            except Exception:
                continue
            if sid not in valid_section_ids or not isinstance(val, dict):
                continue
            pri = str(val.get("primary_engine", "")).upper()
            if pri not in allowed_set:
                continue
            ov_raw = val.get("overlay_engine")
            ov = str(ov_raw).upper() if ov_raw else ""
            if pri == "KS" or ov not in allowed_set or ov == pri or (pri, ov) in FORBIDDEN_HYBRID_PAIRS:
                ov = None
            cam_i = val.get("camera_intensity", 0.75)
            try:
                cam_i = max(0.2, min(1.0, float(cam_i)))
            except Exception:
                cam_i = 0.75
            sec_dir_clean[sid] = {
                "primary_engine": pri,
                "overlay_engine": ov,
                "camera_intensity": round(cam_i, 2),
                "mood": str(val.get("mood", ""))[:80],
            }

    hooks_clean: list[dict[str, Any]] = []
    for hk in (raw.get("reel_hooks") or []):
        if not isinstance(hk, dict):
            continue
        try:
            st = float(hk.get("start", 0.0))
            en = float(hk.get("end", st + 20.0))
        except Exception:
            continue
        st = max(0.0, min(dur - 8.0, st))
        en = max(st + 8.0, min(dur, en))
        if (en - st) > 35.0:
            en = st + 30.0
        hooks_clean.append({
            "start": round(st, 2),
            "end": round(en, 2),
            "duration": round(en - st, 2),
            "label": str(hk.get("label") or f"Hook {len(hooks_clean) + 1}")[:60],
            "reason": str(hk.get("reason") or "LLM Director V5")[:160],
        })
        if len(hooks_clean) >= 3:
            break

    if not sec_dir_clean and not hooks_clean:
        return None

    return {
        "concept": str(raw.get("concept") or "")[:240],
        "art_mode": art_mode,
        "neon_level": neon_level,
        "section_direction": sec_dir_clean,
        "reel_hooks": hooks_clean,
    }


def _build_director_prompt(
    sections: list[dict[str, Any]],
    lyrics_segments: list[dict[str, Any]],
    allowed_engines: list[str],
    acoustic_dna: dict[str, Any] | None,
    duration: float,
    title: str,
    artist: str,
    format_hint: str,
) -> str:
    sec_payload = []
    for s in sections:
        s0, s1 = float(s.get("start", 0.0)), float(s.get("end", 0.0))
        txts = [
            str(seg.get("text", "")).strip()
            for seg in (lyrics_segments or [])
            if s0 - 0.5 <= 0.5 * (float(seg.get("start", 0.0)) + float(seg.get("end", 0.0))) <= s1 + 0.5
        ]
        sec_payload.append({
            "id": int(s["id"]),
            "role": s.get("role", "verse"),
            "start": round(s0, 2),
            "end": round(s1, 2),
            "arousal": round(float(s.get("arousal", 0.5)), 3),
            "lyrics": " / ".join(txts)[:420],
        })

    return (
        "You are an expert audiovisual director for music videos and vertical 9:16 Reels.\n"
        f"Track: '{title or 'Untitled'}' by '{artist or 'Unknown'}' | Duration: {duration:.1f}s | Format: {format_hint}.\n"
        f"Acoustic DNA: {json.dumps(acoustic_dna or {}, ensure_ascii=False)}\n"
        f"Allowed physics engines (use ONLY these exact names): {', '.join(allowed_engines)}\n"
        "Constraints:\n"
        "- Never pair LIGHT_GATE_TUNNEL or MOIRE_TUNNEL with QUANTUM_ORBITALS or PRISMATIC_CRYSTAL.\n"
        "- KS must always have overlay_engine=null.\n"
        "- Select up to 3 non-overlapping reel_hooks (each 15-24 seconds) picking the MOST REPRESENTATIVE vocal/chorus/climax moments where the lyrics and energy define the song's identity.\n"
        "- Choose distinct, synesthetic engines tailored specifically to the song's mood and lyrical imagery (avoid generic repetition).\n"
        "- Reply ONLY with a single valid JSON object matching this schema:\n"
        "{\n"
        '  "concept": "short visual thesis",\n'
        '  "art_mode": "cinema_hdr" | "analog_cel",\n'
        '  "neon_level": "low" | "medium" | "high" | "ultra",\n'
        '  "section_direction": {\n'
        '    "<section_id>": {"primary_engine": "ENGINE", "overlay_engine": "ENGINE" | null, "camera_intensity": 0.75, "mood": "short mood"}\n'
        "  },\n"
        '  "reel_hooks": [\n'
        '    {"start": 0.0, "end": 20.0, "label": "Hook label", "reason": "Why it works for Reels"}\n'
        "  ]\n"
        "}\n\n"
        f"Sections:\n{json.dumps(sec_payload, ensure_ascii=False)}"
    )


def direct_song_with_llm(
    sections: list[dict[str, Any]],
    lyrics_segments: list[dict[str, Any]] | None,
    allowed_engines: list[str],
    acoustic_dna: dict[str, Any] | None = None,
    duration: float = 180.0,
    title: str = "",
    artist: str = "",
    format_hint: str = "reel_9x16",
) -> dict[str, Any] | None:
    """Calls Gemini 4 Neon (fallback Gemini 4 Hydrogen) via google-genai Interactions API.
    Returns validated direction dict or None when unavailable."""
    api_key = get_gemini_api_key()
    if not api_key or not sections:
        return None

    try:
        from google import genai
    except ImportError:
        return None

    preferred = os.environ.get("COSMIC_DIRECTOR_MODEL", "").strip()
    models_to_try: list[str] = []
    if preferred:
        models_to_try.append(preferred)
    for m in DEFAULT_MODEL_CASCADE:
        if m not in models_to_try:
            models_to_try.append(m)

    prompt = _build_director_prompt(
        sections=sections,
        lyrics_segments=lyrics_segments or [],
        allowed_engines=allowed_engines,
        acoustic_dna=acoustic_dna,
        duration=duration,
        title=title,
        artist=artist,
        format_hint=format_hint,
    )
    valid_ids = {int(s["id"]) for s in sections if "id" in s}

    client = genai.Client(api_key=api_key)
    for model_name in models_to_try:
        max_attempts = 2 if model_name in RETRY_ON_503_MODELS else 1
        for attempt in range(max_attempts):
            try:
                interaction = client.interactions.create(
                    model=model_name,
                    input=prompt,
                    timeout=35.0,
                )
                out_txt = getattr(interaction, "output_text", None) or ""
                parsed = _extract_json_object(out_txt)
                clean = validate_llm_direction_payload(parsed, allowed_engines, valid_ids, duration)
                if clean is not None:
                    clean["model"] = model_name
                    return clean
                break
            except Exception as exc:
                msg = str(exc).lower()
                if "429" in msg or "rate limit" in msg or "too_many_requests" in msg:
                    break
                if ("503" in msg or "service_unavailable" in msg or "high demand" in msg) and attempt + 1 < max_attempts:
                    time.sleep(2.0)
                    continue
                break

    return None
