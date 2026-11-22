# (C) Rebeldía Cósmica | Cosmic Generator V5.0 Pro
# Alineación Real al Stem Vocal (faster-whisper / stable-ts / whisper / DSP Vocal-Energy)
# + Subdivisión Silábica + Kinetic Typography Profesional (Gradientes, Doble Trazo, Partículas y Órbita Espacial)

import json
import math
import os
import re
import textwrap
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

LYRICS_STYLES = {
    "cinema_editorial": "V6 Pro: Editorial Cinematografico (Minimalista, Tracking Amplio, Nitido)",
    "kinetic_word_pop": "V5 Pro: Palabra x Palabra Pop + Gradiente + Partículas",
    "syllable_pulse": "V5 Pro: Pulso Silábico Luminoso + Doble Trazo",
    "spatial_orbit_3d": "V5 Pro: Composición Espacial 2.5D/3D Integrada",
    "liquid_acid_v5": "V5 Pro: Ácido Líquido (Bajo) + Doble Trazo Neón",
    "neon_glow": "Neón + Halación Cinematográfica",
    "glitch_rgb": "Glitch / RGB Split en Picos Vocales",
    "typewriter_progressive": "Escritura Progresiva + Cursor",
    "elastic_bounce": "Rebote Elástico (Squash & Stretch)",
}


def corregir_ortografia_whisper(texto: str) -> str:
    texto = texto.replace("s??", "sé").replace("q??", "qué").replace("a??", "ahí")
    texto = re.sub(r"\?+", "?", texto)
    texto = re.sub(r" +", " ", texto)
    return texto.strip()


def _resolve_expressive_font(font_size: int, style: str = "kinetic_word_pop") -> ImageFont.FreeTypeFont:
    """Selecciona tipografías expresivas (bold/display/condensed) según plataforma y estilo."""
    display_candidates = [
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/ariblk.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "impact.ttf",
        "ariblk.ttf",
        "arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/System/Library/Fonts/Supplemental/Impact.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    if style in ("spatial_orbit_3d", "syllable_pulse"):
        display_candidates = [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ] + display_candidates

    for path in display_candidates:
        try:
            return ImageFont.truetype(path, max(12, int(font_size)))
        except Exception:
            continue
    return ImageFont.load_default()


def split_word_syllables(word: str) -> list:
    """
    Divide una palabra en sílabas fonéticas (optimizado para español e inglés)
    para animaciones sílaba por sílaba sincronizadas a la voz.
    """
    clean = word.strip()
    if len(clean) <= 3:
        return [clean] if clean else []

    vowels = "aeiouáéíóúüAEIOUÁÉÍÓÚÜ"
    # Heurística vocálica rápida para español: corta tras núcleo vocálico + consonante intermedia
    syllables = []
    cur = ""
    i = 0
    n = len(clean)
    while i < n:
        ch = clean[i]
        cur += ch
        if ch in vowels:
            # Absorber diptongo débil (i/u)
            if i + 1 < n and clean[i + 1] in "iuíúIU" and ch not in "iuíúIU":
                i += 1
                cur += clean[i]
            # Mirar cuántas consonantes siguen antes de la próxima vocal
            j = i + 1
            while j < n and clean[j] not in vowels and clean[j].isalpha():
                j += 1
            if j < n and clean[j] in vowels:
                n_cons = j - (i + 1)
                if n_cons == 1:
                    syllables.append(cur)
                    cur = ""
                elif n_cons >= 2:
                    pair = clean[i + 1:i + 3].lower()
                    inseparable = ("bl", "br", "cl", "cr", "dr", "fl", "fr", "gl", "gr", "pl", "pr", "tr", "ch", "ll", "rr")
                    if n_cons == 2 and pair in inseparable:
                        syllables.append(cur)
                        cur = ""
                    else:
                        i += 1
                        cur += clean[i]
                        syllables.append(cur)
                        cur = ""
        i += 1
    if cur:
        if syllables and not any(c in vowels for c in cur):
            syllables[-1] += cur
        else:
            syllables.append(cur)
    return syllables or [clean]


def attach_syllables_to_words(words: list) -> list:
    """Agrega timestamps proporcionales por sílaba a cada palabra alineada."""
    for w in words:
        txt = w.get("text", "").strip()
        if not txt:
            w["syllables"] = []
            continue
        syls = split_word_syllables(txt)
        st = float(w["start"])
        en = max(st + 0.08, float(w["end"]))
        weights = [max(1, len(s)) for s in syls]
        tot_w = float(sum(weights))
        cur_t = st
        out_s = []
        for s_txt, wt in zip(syls, weights):
            s_dur = (en - st) * (wt / tot_w)
            out_s.append({"text": s_txt, "start": round(cur_t, 3), "end": round(cur_t + s_dur, 3)})
            cur_t += s_dur
        w["syllables"] = out_s
    return words


def export_enhanced_lrc(segments: list, output_lrc_path: str) -> str:
    """Exporta un archivo .lrc mejorado con timestamps palabra por palabra `<mm:ss.xx>`."""
    def fmt_ts(sec: float) -> str:
        sec = max(0.0, float(sec))
        m = int(sec // 60)
        s = sec - m * 60
        return f"{m:02d}:{s:05.2f}"

    lines = ["[ti:Aligned Lyrics V5]", "[by:Cosmic Generator V5.0 Pro]"]
    for seg in segments:
        st_tag = f"[{fmt_ts(seg['start'])}]"
        words = seg.get("words") or []
        if words:
            body = " ".join(f"<{fmt_ts(w['start'])}>{w['text']}" for w in words)
        else:
            body = seg.get("text", "").strip()
        lines.append(f"{st_tag}{body}")

    os.makedirs(os.path.dirname(os.path.abspath(output_lrc_path)), exist_ok=True)
    with open(output_lrc_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return output_lrc_path


def parse_lrc_text(lrc_content: str, default_line_dur: float = 3.5) -> list:
    line_re = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\](.*)")
    word_re = re.compile(r"<(\d+):(\d+(?:\.\d+)?)>([^<]*)")

    raw_entries = []
    for raw_line in lrc_content.splitlines():
        m = line_re.match(raw_line.strip())
        if not m:
            continue
        start_s = int(m.group(1)) * 60.0 + float(m.group(2))
        body = m.group(3).strip()
        if not body:
            continue

        w_matches = list(word_re.finditer(body))
        words = []
        if w_matches:
            clean_parts = []
            for wm in w_matches:
                wt = int(wm.group(1)) * 60.0 + float(wm.group(2))
                wtxt = wm.group(3).strip()
                if wtxt:
                    clean_parts.append(wtxt)
                    words.append({"text": wtxt, "start": wt, "end": wt + 0.45})
            for idx in range(len(words) - 1):
                words[idx]["end"] = max(words[idx]["start"] + 0.08, words[idx + 1]["start"])
            text_clean = " ".join(clean_parts)
        else:
            text_clean = re.sub(r"<\d+:\d+(?:\.\d+)?>", "", body).strip()

        raw_entries.append({"start": start_s, "end": start_s + default_line_dur, "text": text_clean, "words": words})

    raw_entries.sort(key=lambda x: x["start"])
    for idx in range(len(raw_entries) - 1):
        nxt = raw_entries[idx + 1]["start"]
        raw_entries[idx]["end"] = max(raw_entries[idx]["start"] + 0.4, min(nxt - 0.05, raw_entries[idx]["start"] + 5.5))
    return raw_entries


def parse_srt_text(srt_content: str) -> list:
    blocks = re.split(r"\r?\n\r?\n", srt_content.strip())
    ts_re = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
    segments = []

    def to_sec(h, m, s, ms):
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        m = None
        text_start = 1
        for i, ln in enumerate(lines[:2]):
            mm = ts_re.search(ln)
            if mm:
                m = mm
                text_start = i + 1
                break
        if not m:
            continue
        st = to_sec(*m.groups()[:4])
        en = to_sec(*m.groups()[4:])
        txt = " ".join(lines[text_start:]).strip()
        if txt:
            segments.append({"start": st, "end": max(st + 0.3, en), "text": txt, "words": []})
    segments.sort(key=lambda x: x["start"])
    return segments


def _group_words_into_segments(words: list, max_words: int = 5, max_dur: float = 3.2, pause_gap: float = 0.55) -> list:
    if not words:
        return []
    attach_syllables_to_words(words)
    segments = []
    cur = []
    for idx, w in enumerate(words):
        cur.append(w)
        dur = float(w["end"]) - float(cur[0]["start"])
        gap = (float(words[idx + 1]["start"]) - float(w["end"])) if idx + 1 < len(words) else 999.0
        if len(cur) >= max_words or dur >= max_dur or gap >= pause_gap:
            segments.append({
                "start": float(cur[0]["start"]),
                "end": float(cur[-1]["end"]),
                "text": " ".join(x["text"] for x in cur),
                "words": list(cur),
            })
            cur = []
    if cur:
        segments.append({
            "start": float(cur[0]["start"]),
            "end": float(cur[-1]["end"]),
            "text": " ".join(x["text"] for x in cur),
            "words": list(cur),
        })
    return segments


def _dsp_vocal_energy_align(audio_path: str, reference_text: str) -> list:
    """
    Alineador fallback por actividad vocal real (RMS + detección de frases cantadas).
    Si Whisper / faster-whisper no está instalado, detecta los intervalos activos de voz
    en el stem vocal y distribuye las líneas y palabras exactamente sobre las zonas donde se canta.
    """
    import librosa

    y, sr = librosa.load(audio_path, sr=16000, mono=True)
    dur_total = float(len(y)) / float(sr)
    hop = 512
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)

    thresh = float(np.percentile(rms, 62)) * 0.65
    active = rms > max(thresh, 1e-4)

    # Extraer islas de canto
    regions = []
    in_reg = False
    reg_s = 0.0
    for idx, flag in enumerate(active):
        t = float(times[idx])
        if flag and not in_reg:
            in_reg = True
            reg_s = t
        elif not flag and in_reg:
            in_reg = False
            if t - reg_s >= 0.45:
                regions.append([reg_s, t])
    if in_reg and dur_total - reg_s >= 0.45:
        regions.append([reg_s, dur_total])

    # Unir islas muy cercanas (<0.8s)
    merged = []
    for r in regions:
        if merged and (r[0] - merged[-1][1]) < 0.8:
            merged[-1][1] = r[1]
        else:
            merged.append(r)

    if not merged:
        merged = [[0.5, max(2.0, dur_total - 0.5)]]

    # Limpiar líneas de referencia (quitar etiquetas LRC si las tiene)
    raw_lines = []
    for ln in reference_text.splitlines():
        ln = re.sub(r"\[\d+:\d+(?:\.\d+)?\]", "", ln)
        ln = re.sub(r"\[[a-zA-Z]+:[^\]]*\]", "", ln)
        ln = re.sub(r"<\d+:\d+(?:\.\d+)?>", "", ln).strip()
        if ln:
            raw_lines.append(ln)

    if not raw_lines:
        return []

    # Mapear líneas proporcionalmente al tiempo activo de canto acumulado
    active_total = sum(r[1] - r[0] for r in merged)
    char_counts = [max(4, len(ln)) for ln in raw_lines]
    tot_chars = float(sum(char_counts))

    def active_time_to_real(at: float) -> float:
        acc = 0.0
        for r0, r1 in merged:
            span = r1 - r0
            if acc + span >= at:
                return r0 + (at - acc)
            acc += span
        return merged[-1][1]

    segments = []
    acc_c = 0.0
    for ln, cc in zip(raw_lines, char_counts):
        at0 = (acc_c / tot_chars) * active_total
        at1 = ((acc_c + cc) / tot_chars) * active_total
        acc_c += cc
        st = active_time_to_real(at0)
        en = max(st + 0.5, active_time_to_real(at1))
        toks = ln.split()
        step = (en - st) / max(len(toks), 1)
        words = [
            {"text": tok, "start": round(st + i * step, 3), "end": round(st + (i + 1) * step, 3)}
            for i, tok in enumerate(toks)
        ]
        attach_syllables_to_words(words)
        segments.append({"start": round(st, 3), "end": round(en, 3), "text": ln, "words": words})
    return segments



def _normalize_token(tok: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", tok.lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)


def _fuse_reference_with_transcribed_words(ref_lines: list, trans_words: list, audio_path: str) -> list:
    """
    Recuperacion robusta V6 para cuando stable-ts falla segmentos iniciales (ej. 8/30 failed to align):
    Usa difflib.SequenceMatcher entre las palabras oficiales y las palabras transcritas por Whisper
    para anclar cada palabra oficial a un timestamp real; cualquier bloque sin match se interpola
    contra las islas activas de voz en `vocals.wav`.
    """
    from difflib import SequenceMatcher

    ref_flat = []
    line_spans = []
    for l_idx, ln in enumerate(ref_lines):
        toks = [t for t in ln.split() if t.strip()]
        if not toks:
            continue
        start_i = len(ref_flat)
        for t in toks:
            ref_flat.append({"raw": t, "norm": _normalize_token(t), "line_idx": l_idx, "start": None, "end": None})
        line_spans.append((l_idx, ln, start_i, len(ref_flat)))

    if not ref_flat:
        return []

    trans_norms = [_normalize_token(w["text"]) for w in trans_words]
    ref_norms = [r["norm"] for r in ref_flat]

    if trans_words:
        sm = SequenceMatcher(None, ref_norms, trans_norms, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                for k in range(i2 - i1):
                    ref_flat[i1 + k]["start"] = float(trans_words[j1 + k]["start"])
                    ref_flat[i1 + k]["end"] = float(trans_words[j1 + k]["end"])
            elif tag == "replace" and (j2 > j1) and (i2 > i1):
                t0 = float(trans_words[j1]["start"])
                t1 = float(trans_words[j2 - 1]["end"])
                span = max(0.15, t1 - t0)
                step = span / float(i2 - i1)
                for k in range(i2 - i1):
                    ref_flat[i1 + k]["start"] = t0 + k * step
                    ref_flat[i1 + k]["end"] = t0 + (k + 1) * step

    # Detectar primera y ultima isla vocal real para anclar extremos no matcheados (fix primeros versos!)
    vocal_first_s, vocal_last_s = 1.0, 200.0
    if audio_path and os.path.exists(audio_path):
        try:
            import librosa
            y, sr = librosa.load(audio_path, sr=16000, mono=True)
            rms = librosa.feature.rms(y=y, hop_length=512)[0]
            times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=512)
            thr = max(float(np.percentile(rms, 60)) * 0.55, 1e-4)
            act_idx = np.where(rms > thr)[0]
            if len(act_idx) > 0:
                vocal_first_s = float(times[act_idx[0]])
                vocal_last_s = float(times[act_idx[-1]])
        except Exception:
            pass

    # Interpolar cualquier hueco (incluyendo versos iniciales o finales sin match)
    n_ref = len(ref_flat)
    anchored = [i for i, r in enumerate(ref_flat) if r["start"] is not None]

    if not anchored:
        return _dsp_vocal_energy_align(audio_path, "\n".join(ref_lines))

    # Rellenar inicio antes del primer ancla
    first_a = anchored[0]
    if first_a > 0:
        t_end = float(ref_flat[first_a]["start"])
        t_start = min(vocal_first_s, max(0.2, t_end - first_a * 0.42))
        if t_end - t_start < 0.25 * first_a:
            t_start = max(0.1, t_end - 0.35 * first_a)
        step = max(0.08, (t_end - t_start) / float(first_a))
        for k in range(first_a):
            ref_flat[k]["start"] = t_start + k * step
            ref_flat[k]["end"] = t_start + (k + 1) * step

    # Rellenar huecos intermedios
    for a_i in range(len(anchored) - 1):
        i_left, i_right = anchored[a_i], anchored[a_i + 1]
        if i_right - i_left > 1:
            t0 = float(ref_flat[i_left]["end"])
            t1 = max(t0 + 0.15, float(ref_flat[i_right]["start"]))
            gap_n = i_right - i_left - 1
            step = (t1 - t0) / float(gap_n)
            for k in range(gap_n):
                ref_flat[i_left + 1 + k]["start"] = t0 + k * step
                ref_flat[i_left + 1 + k]["end"] = t0 + (k + 1) * step

    # Rellenar cola despues del ultimo ancla
    last_a = anchored[-1]
    if last_a < n_ref - 1:
        rem = n_ref - 1 - last_a
        t0 = float(ref_flat[last_a]["end"])
        t1 = max(t0 + rem * 0.35, vocal_last_s)
        step = (t1 - t0) / float(rem)
        for k in range(rem):
            ref_flat[last_a + 1 + k]["start"] = t0 + k * step
            ref_flat[last_a + 1 + k]["end"] = t0 + (k + 1) * step

    # Reconstruir segmentos por linea oficial
    out_segments = []
    for _, ln_txt, s_i, e_i in line_spans:
        w_slice = [
            {"text": ref_flat[k]["raw"], "start": round(float(ref_flat[k]["start"]), 3), "end": round(max(float(ref_flat[k]["start"]) + 0.08, float(ref_flat[k]["end"])), 3)}
            for k in range(s_i, e_i)
        ]
        attach_syllables_to_words(w_slice)
        out_segments.append({
            "start": w_slice[0]["start"],
            "end": w_slice[-1]["end"],
            "text": ln_txt,
            "words": w_slice,
        })
    return out_segments


def align_lyrics_to_audio(
    audio_path: str,
    vocals_stem_path: str = None,
    reference_lyrics_text: str = None,
    model_size: str = "small",
    language: str = "es",
    output_json_path: str = None,
    output_lrc_path: str = None,
) -> dict:
    """
    Alineador Vocal Profesional V5.0:
    1. Usa el stem vocal aislado (`vocals.wav`) si existe -> precisión drásticamente superior.
    2. Prioriza `stable_whisper` (con forced alignment si hay letra original), luego `faster-whisper`
       (`word_timestamps=True` int8 en CPU), luego `openai-whisper`, y finalmente alineador vocal DSP.
    3. Subdivide cada palabra en sílabas con timestamps y exporta JSON + LRC extendido.
    """
    target_audio = vocals_stem_path if (vocals_stem_path and os.path.exists(vocals_stem_path)) else audio_path
    if not target_audio or not os.path.exists(target_audio):
        return {"ok": False, "method": "none", "segments": [], "message": "Audio no encontrado."}

    base = os.path.splitext(audio_path or target_audio)[0]
    json_out = output_json_path or (base + "_aligned_v5.json")
    lrc_out = output_lrc_path or (base + "_aligned_v5.lrc")

    segments = []
    method = "none"

    # Limpiar texto de referencia si viene en LRC
    clean_ref = None
    if reference_lyrics_text:
        cleaned_lines = []
        for ln in reference_lyrics_text.splitlines():
            ln = re.sub(r"\[[^\]]+\]", "", ln)
            ln = re.sub(r"<[^>]+>", "", ln).strip()
            if ln:
                cleaned_lines.append(ln)
        clean_ref = "\n".join(cleaned_lines).strip()

    # Backend 1: stable_whisper con recuperacion automatica V6 de segmentos fallidos (fix 8/30 failed!)
    if not segments:
        try:
            import stable_whisper
            import torch
            import librosa

            device = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"[LyricsAlign V6] Ejecutando stable-ts ({model_size}, {device}) sobre {os.path.basename(target_audio)}...")
            arr, _ = librosa.load(target_audio, sr=16000, mono=True)
            # Recortar intro instrumental silenciosa antes de align() para evitar desfasaje de primeros versos
            rms_v = librosa.feature.rms(y=arr, hop_length=512)[0]
            rms_t = librosa.frames_to_time(np.arange(len(rms_v)), sr=16000, hop_length=512)
            thr_v = max(float(np.percentile(rms_v, 95)) * 0.14, 1e-4)
            act_v = np.where(rms_v > thr_v)[0]
            intro_offset = max(0.0, float(rms_t[act_v[0]]) - 0.6) if len(act_v) > 0 else 0.0
            arr_trim = arr[int(intro_offset * 16000):] if intro_offset > 1.0 else arr
            if intro_offset > 1.0:
                print(f"[LyricsAlign V6] Intro instrumental detectada ({intro_offset:.2f}s) -> recortando antes de align().")
            model = stable_whisper.load_model(model_size, device=device)
            if clean_ref:
                ref_lines = [ln.strip() for ln in clean_ref.splitlines() if ln.strip()]
                res = model.align(arr_trim, clean_ref, language=language)
                aligned_words = []
                valid_count = 0
                for s in res.to_dict().get("segments", []):
                    for w in s.get("words", []) or []:
                        wt = corregir_ortografia_whisper(w.get("word", w.get("text", "")))
                        if wt:
                            st_w, en_w = float(w["start"]) + intro_offset, float(w["end"]) + intro_offset
                            if en_w - st_w >= 0.03:
                                valid_count += 1
                                aligned_words.append({"text": wt, "start": st_w, "end": en_w})
                expected_words = sum(len(ln.split()) for ln in ref_lines)
                coverage = valid_count / max(expected_words, 1)
                if coverage >= 0.88:
                    segments = _fuse_reference_with_transcribed_words(ref_lines, aligned_words, target_audio)
                    method = "stable_whisper_forced_align_verified"
                else:
                    print(f"[LyricsAlign V6] align() cubrio solo {int(coverage*100)}% -> ejecutando recuperacion hibrida transcribe() + fuzzy DTW...")
                    res_tr = model.transcribe(arr, language=language, vad=False, word_timestamps=True)
                    tr_words = []
                    for s in res_tr.to_dict().get("segments", []):
                        for w in s.get("words", []) or []:
                            wt = corregir_ortografia_whisper(w.get("word", w.get("text", "")))
                            if wt:
                                tr_words.append({"text": wt, "start": float(w["start"]), "end": float(w["end"])})
                    # Combinar anclas buenas de align + transcribe
                    combined_anchors = sorted(tr_words if len(tr_words) >= len(aligned_words) else aligned_words, key=lambda x: x["start"])
                    segments = _fuse_reference_with_transcribed_words(ref_lines, combined_anchors, target_audio)
                    method = "stable_whisper_hybrid_recovery_v6"
            else:
                res = model.transcribe(arr, language=language, vad=False, word_timestamps=True)
                method = "stable_whisper_transcribe"
                raw_words = []
                for s in res.to_dict().get("segments", []):
                    for w in s.get("words", []) or []:
                        wt = corregir_ortografia_whisper(w.get("word", w.get("text", "")))
                        if wt:
                            raw_words.append({"text": wt, "start": float(w["start"]), "end": float(w["end"])})
                segments = _group_words_into_segments(raw_words)
        except Exception as e1:
            print(f"[LyricsAlign V6] stable-ts no disponible/omitido ({e1})")

    # Backend 2: faster-whisper (ultra rápido en CPU con int8 + word_timestamps=True)
    if not segments:
        try:
            from faster_whisper import WhisperModel
            import torch

            use_cuda = torch.cuda.is_available()
            compute_type = "float16" if use_cuda else "int8"
            dev = "cuda" if use_cuda else "cpu"
            print(f"[LyricsAlign V5] Ejecutando faster-whisper ({model_size}, {dev}/{compute_type}) sobre {os.path.basename(target_audio)}...")
            model = WhisperModel(model_size, device=dev, compute_type=compute_type)
            segs_gen, _ = model.transcribe(
                target_audio,
                language=language,
                word_timestamps=True,
                vad_filter=True,
                initial_prompt=(clean_ref[:220] if clean_ref else None),
            )
            raw_words = []
            for s in segs_gen:
                if getattr(s, "words", None):
                    for w in s.words:
                        wt = corregir_ortografia_whisper(w.word)
                        if wt:
                            raw_words.append({"text": wt, "start": float(w.start), "end": float(w.end)})
                else:
                    txt = corregir_ortografia_whisper(s.text)
                    if txt:
                        raw_words.append({"text": txt, "start": float(s.start), "end": float(s.end)})
            ref_lines = [ln.strip() for ln in clean_ref.splitlines() if ln.strip()] if clean_ref else []
            segments = _fuse_reference_with_transcribed_words(ref_lines, raw_words, target_audio) if ref_lines else _group_words_into_segments(raw_words)
            method = "faster_whisper_fused_v6" if ref_lines else "faster_whisper_word_timestamps"
        except Exception as e2:
            print(f"[LyricsAlign V5] faster-whisper no disponible/omitido ({e2})")

    # Backend 3: openai-whisper estándar
    if not segments:
        try:
            import whisper
            import torch

            dev = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"[LyricsAlign V5] Ejecutando openai-whisper ({model_size}, {dev})...")
            model = whisper.load_model(model_size, device=dev)
            res = model.transcribe(target_audio, language=language, word_timestamps=True)
            raw_words = []
            for s in res.get("segments", []):
                for w in s.get("words", []) or []:
                    wt = corregir_ortografia_whisper(w.get("word", ""))
                    if wt:
                        raw_words.append({"text": wt, "start": float(w["start"]), "end": float(w["end"])})
            segments = _group_words_into_segments(raw_words)
            method = "openai_whisper"
        except Exception as e3:
            print(f"[LyricsAlign V5] openai-whisper no disponible/omitido ({e3})")

    # Backend 4: Fallback DSP Vocal Energy Alignment (si hay texto de referencia)
    if not segments and clean_ref:
        try:
            segments = _dsp_vocal_energy_align(target_audio, clean_ref)
            method = "dsp_vocal_energy_align"
        except Exception as e4:
            print(f"[LyricsAlign V5] Fallback DSP vocal falló: {e4}")

    if not segments:
        return {"ok": False, "method": method, "segments": [], "message": "No se pudieron alinear letras. Instalá faster-whisper o stable-ts."}

    payload = {
        "version": "5.0",
        "method": method,
        "source_audio": os.path.basename(target_audio),
        "segments": segments,
    }
    os.makedirs(os.path.dirname(os.path.abspath(json_out)), exist_ok=True)
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    export_enhanced_lrc(segments, lrc_out)

    print(f"[LyricsAlign V5] OK ({method}) -> {len(segments)} frases guardadas en {json_out} y {lrc_out}")
    return {
        "ok": True,
        "method": method,
        "segments": segments,
        "json_path": json_out,
        "lrc_path": lrc_out,
        "message": f"Alineadas {len(segments)} frases con {method}.",
    }


def transcribir_audio_para_edicion(audio_path, model_size="small", max_duration=0, vocals_stem_path=None):
    """Compatibilidad con la UI legacy y nueva V5."""
    res = align_lyrics_to_audio(audio_path, vocals_stem_path=vocals_stem_path, model_size=model_size)
    if res.get("ok"):
        return "\n".join(s["text"] for s in res["segments"])
    return res.get("message", "Error al transcribir.")


def _make_vertical_gradient_rgba(size_wh: tuple, top_rgb: tuple, bot_rgb: tuple) -> Image.Image:
    w, h = size_wh
    t = np.linspace(0.0, 1.0, max(h, 1), dtype=np.float32)[:, None, None]
    c0 = np.array(top_rgb, dtype=np.float32).reshape(1, 1, 3)
    c1 = np.array(bot_rgb, dtype=np.float32).reshape(1, 1, 3)
    grad = np.clip(c0 * (1.0 - t) + c1 * t, 0, 255).astype(np.uint8)
    grad = np.repeat(grad, max(w, 1), axis=1)
    alpha = np.full((max(h, 1), max(w, 1), 1), 255, dtype=np.uint8)
    return Image.fromarray(np.concatenate([grad, alpha], axis=2), mode="RGBA")


class LyricsEngine:
    """
    Motor de Kinetic Typography V5.0 Pro.
    - Alineación automática real sobre stem vocal si `auto_align=True`.
    - Renderizado palabra por palabra y sílaba por sílaba con doble trazo, relleno degradado,
      partículas cinéticas, deformación líquida al bajo y composición espacial 2.5D.
    """

    def __init__(
        self,
        audio_path=None,
        max_duration=None,
        position="Abajo",
        progress_callback=None,
        is_reel=False,
        lyrics_path=None,
        vocals_stem_path=None,
        style="kinetic_word_pop",
        font_scale=1.0,
        supersample=2,
        auto_transcribe=False,
        auto_align=False,
    ):
        self.audio_path = os.path.abspath(audio_path) if audio_path else None
        self.lyrics_path = os.path.abspath(lyrics_path) if lyrics_path else None
        self.vocals_stem_path = os.path.abspath(vocals_stem_path) if vocals_stem_path else None
        self.max_duration = max_duration
        self.position = position
        self.progress_callback = progress_callback
        self.is_reel = bool(is_reel)
        self.style = style if style in LYRICS_STYLES else "kinetic_word_pop"
        self.font_scale = float(font_scale)
        self.supersample = max(1, min(2, int(supersample)))

        self.data = {"segments": []}
        self.segments = []
        self.words = []
        self.smoothed_drums = 0.0
        self.smoothed_bass = 0.0
        self.smoothed_vocal = 0.0
        self._particles = []  # [x, y, vx, vy, life, max_life, r, g, b]
        self._last_word_key = None

        self._load_or_align(auto_transcribe=auto_transcribe, auto_align=auto_align)

    def _load_or_align(self, auto_transcribe: bool, auto_align: bool) -> None:
        # 1. Revisar si ya existe una alineación cacheada V5 para este audio
        if self.audio_path:
            base = os.path.splitext(self.audio_path)[0]
            cached_v5 = base + "_aligned_v5.json"
            if os.path.exists(cached_v5) and not (self.lyrics_path and self.lyrics_path != cached_v5 and not auto_align):
                self.load_from_file(cached_v5)
                return

        # 2. Si el usuario pidió alineación automática real contra la voz
        if auto_align and (self.vocals_stem_path or self.audio_path):
            ref_txt = None
            if self.lyrics_path and os.path.exists(self.lyrics_path):
                with open(self.lyrics_path, "r", encoding="utf-8", errors="replace") as f:
                    ref_txt = f.read()
            res = align_lyrics_to_audio(
                audio_path=self.audio_path or self.vocals_stem_path,
                vocals_stem_path=self.vocals_stem_path,
                reference_lyrics_text=ref_txt,
            )
            if res.get("ok") and res.get("segments"):
                self.segments = res["segments"]
                self.data = {"segments": self.segments}
                self._build_word_index()
                return

        # 3. Cargar archivo explícito (.lrc / .srt / .json / .txt)
        if self.lyrics_path and os.path.exists(self.lyrics_path):
            self.load_from_file(self.lyrics_path)
            return

        # 4. Buscar archivos hermanos junto al audio
        if self.audio_path:
            base = os.path.splitext(self.audio_path)[0]
            for ext in ("_aligned_v5.json", ".lrc", ".srt", ".json"):
                cand = base + ext
                if os.path.exists(cand):
                    self.load_from_file(cand)
                    return

            if auto_transcribe and os.path.exists(self.audio_path):
                res = align_lyrics_to_audio(self.audio_path, vocals_stem_path=self.vocals_stem_path)
                if res.get("ok"):
                    self.segments = res["segments"]
                    self.data = {"segments": self.segments}
                    self._build_word_index()

    def load_from_file(self, filepath: str) -> None:
        ext = os.path.splitext(filepath)[1].lower()
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()

        if ext == ".lrc":
            self.segments = parse_lrc_text(raw)
        elif ext == ".srt":
            self.segments = parse_srt_text(raw)
        elif ext == ".json":
            data = json.loads(raw)
            self.data = data
            self.segments = self._normalize_json_segments(data)
        else:
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            self.segments = [
                {"start": i * 3.5, "end": (i + 1) * 3.5 - 0.1, "text": ln, "words": []}
                for i, ln in enumerate(lines)
            ]

        self.data = {"segments": self.segments}
        self._build_word_index()
        print(f"[LyricsEngine V5] Cargadas {len(self.segments)} líneas ({len(self.words)} palabras) desde {os.path.basename(filepath)}.")

    def _normalize_json_segments(self, data: dict) -> list:
        out = []
        blacklist = ("https:", "http:", "www.", "subscribe", "subtitles by")
        for seg in data.get("segments", []):
            txt = seg.get("text", "").strip()
            if not txt or any(b in txt.lower() for b in blacklist):
                continue
            words = []
            for w in seg.get("words", []) or []:
                wt = w.get("word", w.get("text", "")).strip()
                if wt:
                    words.append({
                        "text": wt,
                        "start": float(w["start"]),
                        "end": float(w["end"]),
                        "syllables": w.get("syllables") or [],
                    })
            out.append({
                "start": float(seg["start"]),
                "end": max(float(seg["start"]) + 0.3, float(seg["end"])),
                "text": txt,
                "words": words,
            })
        return out

    def _build_word_index(self) -> None:
        self.words = []
        for seg in self.segments:
            if seg.get("words"):
                attach_syllables_to_words(seg["words"])
                self.words.extend(seg["words"])
            else:
                tokens = seg["text"].split()
                if not tokens:
                    continue
                dur = max(0.25, seg["end"] - seg["start"])
                step = dur / len(tokens)
                w_list = [
                    {"text": tok, "start": seg["start"] + idx * step, "end": seg["start"] + (idx + 1) * step}
                    for idx, tok in enumerate(tokens)
                ]
                attach_syllables_to_words(w_list)
                seg["words"] = w_list
                self.words.extend(w_list)

    def get_active_segment(self, time_sec: float):
        for seg in self.segments:
            if seg["start"] <= time_sec <= seg["end"]:
                return seg
        return None

    def get_current_word_data(self, time_sec: float):
        for w in self.words:
            if w["start"] <= time_sec <= w["end"]:
                return w
        return self.get_active_segment(time_sec)

    def get_current_word(self, time_sec: float):
        w = self.get_current_word_data(time_sec)
        return w["text"] if w else None

    def _spawn_word_sparks(self, cx: float, cy: float, color_rgb: tuple, count: int = 12):
        rng = np.random.RandomState(int((cx + cy) * 10) % 99999)
        for _ in range(count):
            ang = rng.uniform(0, math.tau)
            spd = rng.uniform(2.0, 9.5)
            life = rng.uniform(8.0, 18.0)
            self._particles.append([cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 1.5, life, life, color_rgb[0], color_rgb[1], color_rgb[2]])
        self._particles = self._particles[-80:]

    def _update_draw_particles(self, draw: ImageDraw.ImageDraw, ss: int):
        alive = []
        for p in self._particles:
            p[0] += p[2] * ss
            p[1] += p[3] * ss
            p[2] *= 0.92
            p[3] *= 0.92
            p[4] -= 1.0
            if p[4] > 0:
                frac = p[4] / max(p[5], 1.0)
                rad = max(1, int((2.5 + 3.0 * frac) * ss))
                col = (int(p[6]), int(p[7]), int(p[8]), int(230 * frac))
                draw.ellipse((p[0] - rad, p[1] - rad, p[0] + rad, p[1] + rad), fill=col)
                alive.append(p)
        self._particles = alive

    def _draw_styled_word(
        self,
        base_rgba: Image.Image,
        glow_rgba: Image.Image,
        x: int,
        y: int,
        text: str,
        font: ImageFont.FreeTypeFont,
        top_rgb: tuple,
        bot_rgb: tuple,
        outer_stroke_rgb: tuple,
        alpha_u8: int,
        ss: int,
        is_active: bool = False,
    ) -> None:
        """Dibuja una palabra con doble trazo + relleno con degradado vertical + halo neón."""
        d_glow = ImageDraw.Draw(glow_rgba)
        # 1. Halo exterior neón (más intenso en la palabra activa)
        glow_a = int(alpha_u8 * (0.85 if is_active else 0.42))
        d_glow.text((x + 3 * ss, y + 4 * ss), text, font=font, fill=(0, 0, 0, int(alpha_u8 * 0.85)))
        d_glow.text((x, y), text, font=font, fill=(outer_stroke_rgb[0], outer_stroke_rgb[1], outer_stroke_rgb[2], glow_a))

        # 2. Doble trazo (trazo externo acento + trazo interno oscuro)
        d_base = ImageDraw.Draw(base_rgba)
        d_base.text(
            (x, y), text, font=font,
            fill=(outer_stroke_rgb[0], outer_stroke_rgb[1], outer_stroke_rgb[2], alpha_u8),
            stroke_width=max(2, int((4 if is_active else 2) * ss)),
            stroke_fill=(outer_stroke_rgb[0], outer_stroke_rgb[1], outer_stroke_rgb[2], int(alpha_u8 * 0.90)),
        )
        d_base.text(
            (x, y), text, font=font,
            fill=(15, 10, 26, alpha_u8),
            stroke_width=max(1, int(2 * ss)),
            stroke_fill=(10, 6, 20, alpha_u8),
        )

        # 3. Relleno con degradado vertical sobre máscara de la palabra
        bbox = d_base.textbbox((x, y), text, font=font)
        w_box = max(2, bbox[2] - bbox[0] + 6)
        h_box = max(2, bbox[3] - bbox[1] + 6)
        mask_img = Image.new("L", (w_box, h_box), 0)
        d_m = ImageDraw.Draw(mask_img)
        d_m.text((x - bbox[0] + 2, y - bbox[1] + 2), text, font=font, fill=alpha_u8)

        grad = _make_vertical_gradient_rgba((w_box, h_box), top_rgb, bot_rgb)
        grad.putalpha(mask_img)
        base_rgba.alpha_composite(grad, dest=(max(0, bbox[0] - 2), max(0, bbox[1] - 2)))

    def draw(
        self,
        frame: np.ndarray,
        time: float,
        kick: float = 0.0,
        snare: float = 0.0,
        energy: float = 0.0,
        vocal: float = None,
        bass: float = None,
        other: float = None,
        scale_mod: float = 1.0,
        style: str = None,
        act_tint_bgr=None,
    ) -> np.ndarray:
        seg = self.get_active_segment(time)
        if not seg:
            return frame

        active_style = style or self.style
        v_val = float(vocal if vocal is not None else energy)
        b_val = float(bass if bass is not None else kick * 0.7)
        o_val = float(other if other is not None else energy)

        self.smoothed_drums = self.smoothed_drums * 0.65 + float(kick) * 0.35
        self.smoothed_bass = self.smoothed_bass * 0.75 + b_val * 0.25
        self.smoothed_vocal = self.smoothed_vocal * 0.70 + v_val * 0.30

        h, w = frame.shape[:2]
        dur = max(0.15, seg["end"] - seg["start"])
        elapsed = max(0.0, time - seg["start"])
        remain = max(0.0, seg["end"] - time)
        progress = min(1.0, elapsed / dur)

        fade_in = min(1.0, elapsed / min(0.18, dur * 0.30))
        fade_out = min(1.0, remain / min(0.18, dur * 0.28))
        alpha_env = float(np.clip(fade_in * fade_out, 0.0, 1.0))
        if alpha_env <= 0.01:
            return frame

        # Paleta BGR -> RGB del acto actual
        if act_tint_bgr is not None:
            ar, ag, ab = int(act_tint_bgr[2]), int(act_tint_bgr[1]), int(act_tint_bgr[0])
        else:
            ar, ag, ab = 245, 70, 235
        hi_top = (255, 255, 255)
        hi_bot = (min(255, ar + 55), min(255, ag + 75), min(255, ab + 55))
        idle_top = (235, 235, 245)
        idle_bot = (175, 175, 205)

        # Banda espacial dedicada (en spatial_orbit_3d se mueve dinámicamente en el encuadre)
        ss = self.supersample
        is_spatial = (active_style == "spatial_orbit_3d")
        band_h = int(h * (0.50 if (is_spatial or self.position == "Centro" or self.is_reel) else 0.36))
        band_h = max(140, min(h, band_h))

        if is_spatial:
            # Posición espacial orgánica que orbita suavemente evitando tapar el centro exacto
            orbit_y = int(h * (0.28 + 0.36 * (0.5 + 0.5 * math.sin(seg["start"] * 0.7))))
            band_y0 = max(0, min(h - band_h, orbit_y - band_h // 4))
        elif self.position == "Centro" or self.is_reel:
            band_y0 = (h - band_h) // 2
        elif self.position == "Arriba":
            band_y0 = int(h * 0.04)
        else:
            band_y0 = h - band_h - int(h * 0.03)
        band_y0 = max(0, min(h - band_h, band_y0))

        rw, rh = w * ss, band_h * ss
        img_rgba = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
        glow_rgba = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
        d_measure = ImageDraw.Draw(img_rgba)

        base_fs = int(h * (0.062 if not self.is_reel else 0.050) * self.font_scale * ss)
        if active_style == "elastic_bounce":
            spring = 1.0 + 0.30 * math.exp(-elapsed * 8.5) * math.cos(elapsed * 22.0)
            font_size = max(18, int(base_fs * spring * (1.0 + self.smoothed_drums * 0.22) * scale_mod))
        else:
            font_size = max(18, int(base_fs * (1.0 + self.smoothed_drums * 0.08 + self.smoothed_vocal * 0.08) * scale_mod))

        font = _resolve_expressive_font(font_size, active_style)
        font_active = _resolve_expressive_font(int(font_size * 1.14), active_style)

        words = seg.get("words") or []
        alpha_u8 = int(255 * alpha_env)

        # --------------------------------------------------------------
        # MODO PALABRA POR PALABRA / SÍLABA POR SÍLABA (V5 FLAGSHIP)
        # --------------------------------------------------------------
        if active_style == "cinema_editorial":
            # Estilo V6 Editorial Cinematografico: limpio, tracking amplio, sin exceso neon, slide-up sutil
            full_upper = "  ".join(seg["text"].strip().upper().split())
            ed_font = _resolve_expressive_font(int(font_size * 0.78), "spatial_orbit_3d")
            max_ch = max(18, int((rw * 0.80) / max(font_size * 0.48, 1)))
            ed_lines = textwrap.wrap(full_upper, width=max_ch) or [full_upper]
            lh_ed = int(font_size * 1.15)
            slide_up = int((1.0 - fade_in) * 14 * ss)
            sy_ed = (rh - len(ed_lines) * lh_ed) // 2 + slide_up
            d_ed_g = ImageDraw.Draw(glow_rgba)
            d_ed_c = ImageDraw.Draw(img_rgba)
            for idx_e, eline in enumerate(ed_lines):
                bb = d_ed_c.textbbox((0, 0), eline, font=ed_font)
                tw = bb[2] - bb[0]
                tx = (rw - tw) // 2
                ty = sy_ed + idx_e * lh_ed
                d_ed_g.text((tx, ty + 3 * ss), eline, font=ed_font, fill=(0, 0, 0, int(alpha_u8 * 0.90)))
                d_ed_g.text((tx, ty), eline, font=ed_font, fill=(ar, ag, ab, int(alpha_u8 * 0.35)))
                d_ed_c.text((tx, ty), eline, font=ed_font, fill=(248, 248, 252, alpha_u8))
                # Linea editorial fina reactiva a la voz debajo del texto
                if idx_e == len(ed_lines) - 1:
                    bar_w = int(tw * (0.25 + 0.75 * progress))
                    bx0 = (rw - bar_w) // 2
                    by = ty + int(font_size * 0.95)
                    d_ed_c.rectangle((bx0, by, bx0 + bar_w, by + max(2, ss)), fill=(ar, ag, ab, int(alpha_u8 * 0.85)))
        elif words and active_style in ("kinetic_word_pop", "syllable_pulse", "spatial_orbit_3d", "liquid_acid_v5"):
            # Agrupar palabras en líneas que quepan en el 84% del ancho
            max_line_w = int(rw * 0.84)
            space_w = int(font_size * 0.34)
            wrapped_lines = []
            cur_line = []
            cur_w = 0
            for w_obj in words:
                bb = d_measure.textbbox((0, 0), w_obj["text"], font=font)
                ww = bb[2] - bb[0]
                if cur_line and cur_w + space_w + ww > max_line_w:
                    wrapped_lines.append(cur_line)
                    cur_line = [w_obj]
                    cur_w = ww
                else:
                    cur_line.append(w_obj)
                    cur_w += (space_w if len(cur_line) > 1 else 0) + ww
            if cur_line:
                wrapped_lines.append(cur_line)

            line_h = int(font_size * 1.32)
            total_h = len(wrapped_lines) * line_h
            drift_x = int(math.sin(time * 1.5 + o_val * 2.0) * 24 * ss) if is_spatial else 0
            drift_y = int(math.cos(time * 2.1) * 14 * ss) if is_spatial else 0
            start_y = (rh - total_h) // 2 + drift_y

            for l_idx, line_words in enumerate(wrapped_lines):
                # Medir ancho total de línea
                widths = []
                for w_obj in line_words:
                    bb = d_measure.textbbox((0, 0), w_obj["text"], font=font)
                    widths.append(bb[2] - bb[0])
                line_w = sum(widths) + space_w * max(0, len(line_words) - 1)
                cur_x = (rw - line_w) // 2 + drift_x
                cur_y = start_y + l_idx * line_h

                for w_obj, ww in zip(line_words, widths):
                    w_start, w_end = float(w_obj["start"]), float(w_obj["end"])
                    # En kinetic_word_pop las palabras entran exactamente al ser cantadas
                    if active_style == "kinetic_word_pop" and time < w_start - 0.04:
                        cur_x += ww + space_w
                        continue

                    is_active = (w_start <= time <= w_end + 0.08)
                    w_elapsed = max(0.0, time - w_start)
                    w_alpha = int(alpha_u8 * min(1.0, w_elapsed / 0.10)) if time >= w_start else int(alpha_u8 * 0.45)

                    if is_active:
                        w_key = (seg["start"], w_obj["text"], w_start)
                        if w_key != self._last_word_key:
                            self._last_word_key = w_key
                            self._spawn_word_sparks(cur_x + ww * 0.5, cur_y + font_size * 0.5, (ar, ag, ab), count=14)

                    if active_style == "syllable_pulse" and is_active and w_obj.get("syllables"):
                        sx = cur_x
                        for syl in w_obj["syllables"]:
                            syl_active = (syl["start"] <= time <= syl["end"] + 0.05)
                            s_font = font_active if syl_active else font
                            s_bb = d_measure.textbbox((0, 0), syl["text"], font=s_font)
                            sw = s_bb[2] - s_bb[0]
                            pop_y = -int(6 * ss * (0.5 + self.smoothed_vocal)) if syl_active else 0
                            self._draw_styled_word(
                                img_rgba, glow_rgba, sx, cur_y + pop_y, syl["text"], s_font,
                                top_rgb=hi_top if syl_active else idle_top,
                                bot_rgb=hi_bot if syl_active else idle_bot,
                                outer_stroke_rgb=(ar, ag, ab),
                                alpha_u8=w_alpha, ss=ss, is_active=syl_active,
                            )
                            sx += sw
                    else:
                        use_f = font_active if is_active else font
                        pop_offset = -int(math.exp(-w_elapsed * 9.0) * 16 * ss) if is_active else 0
                        self._draw_styled_word(
                            img_rgba, glow_rgba, cur_x, cur_y + pop_offset, w_obj["text"], use_f,
                            top_rgb=hi_top if is_active else idle_top,
                            bot_rgb=hi_bot if is_active else idle_bot,
                            outer_stroke_rgb=(ar, ag, ab),
                            alpha_u8=w_alpha, ss=ss, is_active=is_active,
                        )

                    cur_x += ww + space_w

            # Partículas vocales flotantes
            self._update_draw_particles(ImageDraw.Draw(glow_rgba), ss)

        else:
            # Estilos clásicos mejorados con doble trazo y degradado
            full_text = seg["text"].strip()
            if active_style == "typewriter_progressive":
                n_ch = max(1, int(math.ceil(len(full_text) * min(1.0, progress * 1.25))))
                cursor = "_" if int(time * 8) % 2 == 0 and n_ch < len(full_text) else ""
                display_text = full_text[:n_ch] + cursor
            else:
                display_text = full_text

            max_chars = max(14, int((rw * 0.84) / max(font_size * 0.56, 1)))
            lines = textwrap.wrap(display_text, width=max_chars) or [display_text]
            line_h = int(font_size * 1.26)
            start_y = (rh - len(lines) * line_h) // 2

            rgb_shift = int(max(3, (4 + self.smoothed_vocal * 16 + self.smoothed_drums * 10) * ss))
            d_core = ImageDraw.Draw(img_rgba)

            for idx_l, line in enumerate(lines):
                bbox = d_core.textbbox((0, 0), line, font=font)
                tw = bbox[2] - bbox[0]
                tx = (rw - tw) // 2
                ty = start_y + idx_l * line_h

                if active_style == "glitch_rgb":
                    d_core.text((tx - rgb_shift, ty + ss), line, font=font, fill=(0, 245, 255, int(225 * alpha_env)))
                    d_core.text((tx + rgb_shift, ty - ss), line, font=font, fill=(255, 35, 195, int(225 * alpha_env)))

                self._draw_styled_word(
                    img_rgba, glow_rgba, tx, ty, line, font,
                    top_rgb=hi_top, bot_rgb=hi_bot,
                    outer_stroke_rgb=(ar, ag, ab),
                    alpha_u8=alpha_u8, ss=ss, is_active=True,
                )

        # Halación óptica sobre capa de glow
        blur_rad = max(2.0, (4.8 + self.smoothed_vocal * 5.2) * ss)
        glow_blurred = glow_rgba.filter(ImageFilter.GaussianBlur(radius=blur_rad))
        combined = Image.alpha_composite(glow_blurred, img_rgba)

        if ss > 1:
            combined = combined.resize((w, band_h), resample=Image.LANCZOS)
        patch_rgba = np.array(combined)

        # Deformación líquida al bajo (`liquid_acid_v5`) o perspectiva espacial (`spatial_orbit_3d`)
        if active_style == "liquid_acid_v5":
            yy, xx = np.mgrid[0:band_h, 0:w].astype(np.float32)
            amp = 2.5 + self.smoothed_bass * 11.0 + self.smoothed_drums * 5.0
            mx = xx + np.sin(yy * 0.055 + time * 6.0) * amp
            my = yy + np.cos(xx * 0.024 + time * 4.5) * (amp * 0.45)
            patch_rgba = cv2.remap(patch_rgba, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        elif active_style == "spatial_orbit_3d":
            tilt = float(np.sin(time * 0.9) * 0.055)
            src_pts = np.float32([[0, 0], [w, 0], [w, band_h], [0, band_h]])
            dy = int(band_h * abs(tilt))
            if tilt >= 0:
                dst_pts = np.float32([[0, dy], [w, 0], [w, band_h], [0, band_h - dy]])
            else:
                dst_pts = np.float32([[0, 0], [w, dy], [w, band_h - dy], [0, band_h]])
            H_mat = cv2.getPerspectiveTransform(src_pts, dst_pts)
            patch_rgba = cv2.warpPerspective(patch_rgba, H_mat, (w, band_h), borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        elif active_style == "glitch_rgb" and (self.smoothed_vocal > 0.35 or self.smoothed_drums > 0.5):
            rng = np.random.RandomState(int(time * 24) + 7)
            for _ in range(5):
                sy0 = rng.randint(0, max(1, band_h - 10))
                sh_slice = rng.randint(3, max(4, band_h // 10))
                shift_x = rng.randint(-int(w * 0.03), int(w * 0.03))
                patch_rgba[sy0:sy0 + sh_slice] = np.roll(patch_rgba[sy0:sy0 + sh_slice], shift_x, axis=1)

        # Composición alfa sobre BGR
        patch_bgr = patch_rgba[:, :, :3][:, :, ::-1].astype(np.float32)
        alpha = patch_rgba[:, :, 3:4].astype(np.float32) / 255.0
        roi = frame[band_y0:band_y0 + band_h, :].astype(np.float32)
        frame[band_y0:band_y0 + band_h, :] = np.clip(patch_bgr * alpha + roi * (1.0 - alpha), 0, 255).astype(np.uint8)
        return frame
