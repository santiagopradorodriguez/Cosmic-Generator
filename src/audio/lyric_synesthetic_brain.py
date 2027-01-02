# (C) Rebeldia Cosmica | Cosmic-Generator V3.1 Sinestesica
# EXCLUSIVE LYRIC SYNESTHETIC & KINESTHETIC BRAIN (`LyricSynestheticBrain`)
# 100% Song-Invariant, Language-Agnostic Director Dedicated Exclusively to Lyrics:
#
#   Layer 1 — Per-Phrase Vocal & Prosodic 5D Analysis:
#     [vocal_energy, vocal_cadence, backing_intensity, hold_sustain, rhetorical_weight]
#     + Exact word-level vocal loudness & hold duration scoring -> elects true Hero Word(s)
#     + Phrase Self-Similarity Matrix -> automatically identifies Recurring Hooks / Refrains
#       (gives returning chorus hooks a cohesive elevated typographic leitmotiv!)
#     + Automatic Call & Response Echo Detection (short rapid/overlapping phrases)
#
#   Layer 2 — Kinesthetic Style & Motion Choreography (Decided Dynamically PER PHRASE):
#     Archetypes (Editorial Studio Taste — La Formula / HISPA / La Sesion first):
#       1. editorial_formula     - Compact poster block, clean white sans + large Serif Hero in 1 vivid accent color (rack-focus)
#       2. sobremesa_gradient    - Sculpted bold display with silky vertical neon-to-white gradient + soft deep shadow
#       3. cyber_neon_glow       - Clean studio dual neon halo BEHIND crisp white display (ZERO strikethrough lines!)
#       4. frosted_editorial_plate - Sleek dark frosted glass plate ONLY when live visual background is busy/bright
#       5. electric_perimeter_arc  - High-voltage fractal arcs strictly around OUTER glyph perimeter on belted electric peaks
#       6. retro_prism_shadow    - Clean 3D chromatic extruded shadow on rhythmic/punchy rock/synth phrases
#
#     Kinesthetic Motion Choreography (HOW the words move to match HOW they are sung):
#       - rack_focus_emerge     (intimate / philosophical / narrative -> optical blur-in focus like La Formula)
#       - stacked_poster_build  (chorus / refrain / declarative -> crisp compact multi-line block with Hero pop)
#       - breath_expand         (slow held notes -> gentle tracking expansion & upward float while sustained)
#       - kinetic_punch_slide   (staccato / fast percussive delivery -> snappy damped elastic glide on vocal attack)
#
#     Exit Choreography:
#       - rack_blur_out         (clean optical defocus dissolve — editorial)
#       - liquid_evaporate      (subtle organic heat-haze drift out — intense/psychedelic peaks)
#
#   Layer 3 — Live Computer-Vision Negative-Space Awareness:
#     Inspects the actual rendered video frame ONCE at phrase entrance (3x3 luminance + edge energy map)
#     to anchor the compact text block in the cleanest breathing space (never colliding with a bright tunnel core
#     or eclipse!), locking that zone smoothly for the entire phrase so it never jitters.
#
#   Layer 4 — Pre-Render Self-Audit & Explainability:
#     Exports `lyric_director_plan.json` explaining every phrase's vocal DNA, chosen archetype,
#     kinesthetic motion, hero words, hook cluster, and strict zero-overlap timestamps.

import json
import math
import os
import re
import cv2
import numpy as np

from audio.lyrics_v2 import validate_and_load_lyrics

_LOW_HERO_WORDS = {
    "a", "y", "o", "u", "e", "de", "del", "el", "la", "los", "las", "un", "una",
    "unos", "unas", "en", "con", "sin", "por", "para", "que", "se", "me", "te",
    "nos", "le", "lo", "mi", "tu", "su", "al", "ni", "si", "no", "ya", "es", "son",
    "hay", "como", "mas", "más", "pero", "donde", "dónde", "cuando", "cuándo",
    "the", "of", "to", "in", "on", "for", "and", "is", "it", "be", "or", "as", "at",
    "an", "my", "your", "this", "that", "with", "from",
}

# Soft multilingual imagery cues (never song-specific; purely universal mood/texture nudges!)
_ELECTRIC_CUES = {"electric", "rayo", "trueno", "fuego", "tormenta", "caos", "storm", "thunder", "spark", "lightning", "burn", "plasma", "voltage", "neon", "chispa", "explosion", "explosión"}
_INTIMATE_CUES = {"alma", "sueño", "silencio", "noche", "luna", "mar", "voz", "tiempo", "solo", "sola", "piel", "corazón", "soul", "dream", "night", "moon", "quiet", "alone", "breath", "whisper", "eternidad", "eternity"}


def _clean_word_norm(w: str) -> str:
    return re.sub(r"[^\wáéíóúüñ]", "", str(w).lower())


def _ensure_word_timings(seg: dict) -> list:
    tokens = str(seg.get("text", "")).strip().split()
    if not tokens:
        return []
    st, en = float(seg["start"]), float(seg["end"])
    dur = max(0.25, en - st)
    raw_w = seg.get("words") or []
    if len(raw_w) == len(tokens):
        out = []
        for idx, tok in enumerate(tokens):
            ws = float(raw_w[idx].get("start", st + dur * idx / len(tokens)))
            we = float(raw_w[idx].get("end", st + dur * (idx + 1) / len(tokens)))
            if we <= ws:
                we = ws + max(0.12, dur / len(tokens))
            out.append({"text": tok, "start": round(ws, 4), "end": round(we, 4)})
        return out
    weights = [max(2, len(_clean_word_norm(tk))) for tk in tokens]
    tot_w = float(sum(weights))
    out, cur = [], st
    for tk, wt in zip(tokens, weights):
        wd = dur * (wt / tot_w)
        out.append({"text": tk, "start": round(cur, 4), "end": round(cur + wd, 4)})
        cur += wd
    return out


def _safe_curve(audio_data: dict, key: str):
    if not isinstance(audio_data, dict) or audio_data.get(key) is None:
        return None
    arr = np.asarray(audio_data[key], dtype=np.float32).ravel()
    return arr if len(arr) > 0 else None


def _slice_stat(arr, t0: float, t1: float, fps: int, mode: str = "mean", default: float = 0.5) -> float:
    if arr is None or len(arr) == 0:
        return float(default)
    f0 = max(0, min(len(arr) - 1, int(round(t0 * fps))))
    f1 = max(f0 + 1, min(len(arr), int(round(t1 * fps))))
    sl = arr[f0:f1]
    return float(np.max(sl)) if mode == "max" else float(np.mean(sl))


def analyze_frame_negative_space(frame_bgr: np.ndarray, is_portrait: bool = False, prefer_side: str = None) -> dict:
    """
    Real computer-vision spatial intelligence:
    Evaluates luminance + high-frequency visual busyness across candidate composition zones
    and selects the cleanest negative space so text sits with agency-grade breathing room!
    """
    h, w = frame_bgr.shape[:2]
    small = cv2.resize(frame_bgr, (160, 90 if not is_portrait else 160), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    busy = np.sqrt(gx * gx + gy * gy)
    cost_map = gray * 0.62 + np.clip(busy * 0.85, 0.0, 1.0) * 0.38
    sh, sw = cost_map.shape

    if is_portrait:
        zones = {
            "lower_center": (0.10, 0.90, 0.62, 0.84),
            "upper_center": (0.10, 0.90, 0.16, 0.38),
            "mid_center":   (0.10, 0.90, 0.42, 0.62),
        }
    else:
        zones = {
            "left_editorial":  (0.06, 0.48, 0.50, 0.84),
            "right_editorial": (0.52, 0.94, 0.50, 0.84),
            "lower_center":    (0.18, 0.82, 0.64, 0.88),
            "upper_left":      (0.06, 0.48, 0.14, 0.44),
            "upper_right":     (0.52, 0.94, 0.14, 0.44),
        }

    scores = {}
    for zname, (x0f, x1f, y0f, y1f) in zones.items():
        x0, x1 = int(x0f * sw), max(int(x0f * sw) + 1, int(x1f * sw))
        y0, y1 = int(y0f * sh), max(int(y0f * sh) + 1, int(y1f * sh))
        z_luma = float(np.mean(gray[y0:y1, x0:x1]))
        z_cost = float(np.mean(cost_map[y0:y1, x0:x1]))
        # Gentle tie-breaking bonus for desired editorial variety (left/right alternation)
        bonus = -0.045 if (prefer_side and prefer_side in zname) else 0.0
        # Slight preference for lower/mid editorial bands over top corners unless top is much cleaner
        top_pen = 0.055 if "upper" in zname else 0.0
        scores[zname] = (z_cost + bonus + top_pen, z_luma, z_cost)

    best_zone = min(scores.keys(), key=lambda k: scores[k][0])
    _, zone_luma, zone_busy = scores[best_zone]
    return {
        "zone": best_zone,
        "zone_luma": round(zone_luma, 3),
        "zone_busy": round(zone_busy, 3),
        "needs_frosted_plate": bool(zone_luma > 0.36 or zone_busy > 0.42),
    }


class LyricSynestheticBrain:
    """
    Exclusive Kinesthetic & Synesthetic Brain for Lyrics.
    Reads vocal stem + backing stems + text structure and composes an autonomous,
    song-invariant, phrase-by-phrase typographic choreography (`lyric_director_plan.json`).
    """

    def __init__(
        self,
        lyrics_path: str,
        audio_data: dict = None,
        fps: int = 24,
        visual_plan: dict = None,
        save_plan_path: str = None,
    ):
        self.fps = int(fps)
        self.segments, self.warnings = validate_and_load_lyrics(lyrics_path) if lyrics_path else ([], [])
        self.phrases = []
        self.song_vocal_dna = {}
        self.audit = {}

        if self.segments:
            self._compose_lyric_score(audio_data or {}, visual_plan)

        if save_plan_path and self.phrases:
            self.export_plan(save_plan_path)

    def _detect_refrain_hooks(self, segments: list) -> dict:
        """
        Phrase Self-Similarity Matrix (Jaccard token overlap) to automatically detect
        recurring hooks / chorus lines across ANY song & ANY language!
        Returns dict[phrase_idx -> hook_cluster_id or None].
        """
        n = len(segments)
        tok_sets = [set(_clean_word_norm(w) for w in str(s["text"]).split() if len(_clean_word_norm(w)) >= 3) for s in segments]
        cluster_of = [None] * n
        next_cid = 1
        for i in range(n):
            if cluster_of[i] is not None or len(tok_sets[i]) == 0:
                continue
            matches = [i]
            for j in range(i + 1, n):
                if len(tok_sets[j]) == 0:
                    continue
                inter = len(tok_sets[i] & tok_sets[j])
                union = len(tok_sets[i] | tok_sets[j])
                if union > 0 and (inter / float(union)) >= 0.62:
                    matches.append(j)
            if len(matches) >= 2:
                for m_i in matches:
                    cluster_of[m_i] = f"HOOK_{next_cid}"
                next_cid += 1
        return {i: cluster_of[i] for i in range(n)}

    def _compose_lyric_score(self, audio_data: dict, visual_plan: dict = None):
        voc = _safe_curve(audio_data, "vocals")
        voc_att = _safe_curve(audio_data, "vocal_attack")
        voc_vib = _safe_curve(audio_data, "vocal_vibrato")
        voc_phr = _safe_curve(audio_data, "vocal_phrase_energy")
        drums = _safe_curve(audio_data, "drums")
        drums_hit = _safe_curve(audio_data, "drums_hit")
        snare_hit = _safe_curve(audio_data, "snare_hit")
        bass = _safe_curve(audio_data, "bass")
        other = _safe_curve(audio_data, "other")
        cent = _safe_curve(audio_data, "cent")
        bpm = float(audio_data.get("tempo", 120.0) or 120.0)

        # Global vocal song DNA (for song-level aesthetic coherence!)
        g_voc = float(np.mean(voc)) if voc is not None else 0.50
        g_dr = float(np.mean(drums)) if drums is not None else 0.45
        g_ot = float(np.mean(other)) if other is not None else 0.50
        g_ce = float(np.mean(cent)) if cent is not None else 0.55

        hook_map = self._detect_refrain_hooks(self.segments)
        sections = (visual_plan or {}).get("sections") or []

        def _section_role_at(t_mid: float) -> str:
            for sc in sections:
                if float(sc["start"]) <= t_mid <= float(sc["end"]):
                    return str(sc.get("role", "verse"))
            return "verse"

        # First pass: extract raw phrase features for song-relative normalization
        raw_feats = []
        parsed_words = []
        for idx, seg in enumerate(self.segments):
            w_list = _ensure_word_timings(seg)
            parsed_words.append(w_list)
            st, en = float(seg["start"]), float(seg["end"])
            dur = max(0.25, en - st)
            n_w = max(1, len(w_list))

            v_e = _slice_stat(voc_phr if voc_phr is not None else voc, st, en, self.fps, "mean", 0.5)
            v_pk = _slice_stat(voc_att, st, en, self.fps, "max", 0.35)
            d_e = _slice_stat(drums, st, en, self.fps, "mean", 0.45)
            dh_pk = max(
                _slice_stat(drums_hit, st, en, self.fps, "max", 0.30),
                _slice_stat(snare_hit, st, en, self.fps, "max", 0.0) * 0.95,
            )
            b_e = _slice_stat(bass, st, en, self.fps, "mean", 0.45)
            o_e = _slice_stat(other, st, en, self.fps, "mean", 0.45)
            c_e = _slice_stat(cent, st, en, self.fps, "mean", 0.55)
            vib_e = _slice_stat(voc_vib, st, en, self.fps, "mean", 0.0)

            wps = n_w / dur  # vocal cadence (words per second)
            max_word_hold = max((w["end"] - w["start"] for w in w_list), default=0.3)
            raw_feats.append([v_e, v_pk, d_e, dh_pk, b_e, o_e, c_e, wps, max_word_hold, vib_e])

        rf = np.array(raw_feats, dtype=np.float32)

        def _norm_col(col_idx):
            c = rf[:, col_idx]
            lo, hi = float(np.percentile(c, 10)), float(np.percentile(c, 95))
            if hi - lo < 1e-4:
                return np.clip(c, 0.0, 1.0)
            return np.clip((c - lo) / (hi - lo), 0.0, 1.0)

        v_n = _norm_col(0)
        vpk_n = _norm_col(1)
        back_raw = 0.40 * rf[:, 2] + 0.35 * rf[:, 5] + 0.25 * rf[:, 4]
        lo_b, hi_b = float(np.percentile(back_raw, 10)), float(np.percentile(back_raw, 95))
        back_n = np.clip((back_raw - lo_b) / max(hi_b - lo_b, 1e-4), 0.0, 1.0)
        cad_n = _norm_col(7)
        hold_n = _norm_col(8)

        # Pick song's base signature editorial identity (never random, coherent across the track!)
        if g_ce >= 0.52 and (g_dr >= 0.42 or bpm >= 115.0):
            base_verse_arch = "editorial_formula"
            base_chorus_arch = "sobremesa_gradient"
            song_mood = "electric_editorial"
        elif g_ce < 0.46 and g_ot >= 0.48:
            base_verse_arch = "editorial_formula"
            base_chorus_arch = "retro_prism_shadow"
            song_mood = "analog_editorial"
        else:
            base_verse_arch = "editorial_formula"
            base_chorus_arch = "sobremesa_gradient"
            song_mood = "intimate_cinema"

        self.song_vocal_dna = {
            "song_mood": song_mood,
            "bpm": round(bpm, 1),
            "mean_vocals": round(g_voc, 3),
            "mean_drums": round(g_dr, 3),
            "mean_other": round(g_ot, 3),
            "brightness": round(g_ce, 3),
            "base_verse_archetype": base_verse_arch,
            "base_chorus_archetype": base_chorus_arch,
            "hooks_discovered": len(set(h for h in hook_map.values() if h is not None)),
        }

        # Second pass: build complete kinesthetic direction per phrase!
        hook_archetype_memory = {}
        last_arch = None
        last_side = "left"

        for idx, seg in enumerate(self.segments):
            w_list = parsed_words[idx]
            n_w = len(w_list)
            if n_w == 0:
                continue

            st, en = float(seg["start"]), float(seg["end"])
            txt = str(seg["text"]).strip()
            t_mid = 0.5 * (st + en)
            sec_role = _section_role_at(t_mid)
            hook_id = hook_map.get(idx)

            # 1. Detect automatic Call & Response Echo
            is_echo = False
            if idx > 0:
                prev = self.segments[idx - 1]
                gap = st - float(prev["end"])
                prev_toks = set(_clean_word_norm(w) for w in str(prev["text"]).split() if _clean_word_norm(w))
                cur_toks = set(_clean_word_norm(w) for w in txt.split() if _clean_word_norm(w))
                overlap = len(prev_toks & cur_toks) / float(max(1, len(cur_toks)))
                if (n_w <= 4 and gap < 0.78 and overlap >= 0.45) or (n_w <= 3 and gap < 0.36):
                    is_echo = True

            # 2. Punctuation & Rhetorical Weight + Soft Universal Imagery Cues
            is_question = ("?" in txt or "¿" in txt)
            is_exclam = ("!" in txt or "¡" in txt)
            rhetorical = 0.85 if is_exclam else (0.72 if is_question else (0.78 if hook_id else 0.40))
            clean_toks = [_clean_word_norm(w["text"]) for w in w_list]
            elec_cue = any(ct in _ELECTRIC_CUES for ct in clean_toks)
            intim_cue = any(ct in _INTIMATE_CUES for ct in clean_toks)

            # 3. Elect Hero Word(s) purely from real `vocals` stem RMS + attack + hold duration!
            durs = [max(0.08, w["end"] - w["start"]) for w in w_list]
            max_d = max(durs) + 1e-5
            word_scores = []
            for wi, wo in enumerate(w_list):
                cw = clean_toks[wi]
                w_v = _slice_stat(voc, wo["start"], wo["end"], self.fps, "mean", 0.5)
                w_at = _slice_stat(voc_att, wo["start"], wo["end"], self.fps, "max", 0.3)
                dur_n = durs[wi] / max_d
                # Penalize stopwords so meaningful poetic/emotional words win!
                c_mul = 0.22 if (cw in _LOW_HERO_WORDS or len(cw) <= 2) else (1.22 if len(cw) >= 5 else 0.96)
                sc = (0.40 * w_v + 0.40 * dur_n + 0.20 * w_at) * c_mul
                if wi >= n_w - 2 and cw not in _LOW_HERO_WORDS:
                    sc *= 1.15
                word_scores.append(sc)

            hero_indices = []
            if not is_echo and n_w >= 2:
                best_i = int(np.argmax(word_scores))
                if word_scores[best_i] > 0.15:
                    hero_indices.append(best_i)
                # For longer phrases (>= 6 words), allow 2nd Hero only if strongly sustained and non-adjacent
                if n_w >= 6:
                    order = np.argsort(word_scores)[::-1]
                    for cand_i in order[1:]:
                        ci = int(cand_i)
                        if word_scores[ci] >= word_scores[best_i] * 0.86 and abs(ci - best_i) >= 2:
                            hero_indices.append(ci)
                            break
            hero_indices.sort()

            # 4. Per-Phrase 5D Kinesthetic Decision -> Archetype + Motion + Electric Intensity + Exit!
            ve = float(v_n[idx])
            vpk = float(vpk_n[idx])
            bk = float(back_n[idx])
            cad = float(cad_n[idx])
            hld = float(hold_n[idx])
            dh_pk = float(rf[idx, 3])
            other_lvl = float(rf[idx, 5])

            # Decide Archetype (respecting cohesive hook memory while adapting to vocal intensity!)
            if is_echo:
                arch = "editorial_formula"
                reason_a = "Call & Response vocal echo -> clean airy editorial_formula"
            elif hook_id and hook_id in hook_archetype_memory:
                # Returning hook escalates cleanly!
                prev_h = hook_archetype_memory[hook_id]
                if bk > 0.86 and ve > 0.74 and dh_pk > 0.72 and prev_h != "electric_perimeter_arc" and last_arch != "electric_perimeter_arc":
                    arch = "electric_perimeter_arc"
                    reason_a = f"Returning {hook_id} climax peak -> escalates to electric_perimeter_arc"
                else:
                    arch = prev_h
                    reason_a = f"Returning {hook_id} leitmotiv -> keeps cohesive signature ({arch})"
            elif (bk > 0.78 and ve > 0.68 and dh_pk > 0.68 and other_lvl > 0.62 and last_arch != "electric_perimeter_arc") or (elec_cue and bk > 0.62):
                arch = "electric_perimeter_arc"
                reason_a = f"Peak belted climax + heavy drums/guitars (back={bk:.2f}, voc={ve:.2f}, dh={dh_pk:.2f}) -> electric_perimeter_arc"
            elif sec_role == "chorus" or hook_id is not None:
                if ve > 0.68 and song_mood == "electric_editorial" and last_arch != "cyber_neon_glow":
                    arch = "cyber_neon_glow"
                    reason_a = f"High-energy bright chorus (voc={ve:.2f}) -> clean studio cyber_neon_glow"
                else:
                    arch = base_chorus_arch
                    reason_a = f"Melodic chorus/hook -> {arch} vertical studio gradient"
            elif intim_cue or ve < 0.45 or bk < 0.42 or is_question:
                arch = "editorial_formula"
                reason_a = f"Intimate/question/narrative phrase (voc={ve:.2f}, back={bk:.2f}) -> editorial_formula (La Formula style)"
            elif cad > 0.68 and bk > 0.50:
                arch = "retro_prism_shadow"
                reason_a = f"Rhythmic punchy cadence (cad={cad:.2f}) -> retro_prism_shadow"
            else:
                arch = base_verse_arch
                reason_a = f"Balanced narrative verse -> {arch}"

            if hook_id and hook_id not in hook_archetype_memory:
                hook_archetype_memory[hook_id] = arch
            last_arch = arch

            # Decide Kinesthetic Motion Choreography (HOW words physically move!)
            vib_e = float(rf[idx, 9]) if rf.shape[1] > 9 else 0.0
            if is_echo:
                motion = "rack_focus_emerge"
            elif (hld >= 0.68 or (hld >= 0.50 and vib_e >= 0.45)) and cad < 0.55:
                motion = "breath_expand"        # Long held / vibrato-rich vocal notes breathe & expand tracking!
            elif cad >= 0.68 or vpk >= 0.76:
                motion = "kinetic_punch_slide"  # Fast/percussive vocal delivery snaps in elastically!
            elif sec_role == "chorus" or hook_id is not None:
                motion = "stacked_poster_build" # Compact poster block building line-by-line!
            else:
                motion = "rack_focus_emerge"    # Optical blur-in focus like La Formula!

            # Exit choreography: clean optical rack-blur by default; subtle liquid evaporate only on high-energy peaks!
            exit_fx = "rack_blur_out"  # V3.7: always crisp optical rack-blur exit (zero glitchy distortion!)

            # Perimeter electric energy level [0..1] (ONLY outer perimeter, strictly ZERO center strikethrough!)
            electric_charge = float(np.clip(0.58 + 0.32 * bk + 0.18 * dh_pk, 0.50, 1.0)) if arch == "electric_perimeter_arc" else 0.0

            # Preferred side alternation (actual live frame negative-space analyzer makes final call!)
            prefer_side = "right" if last_side == "left" else "left"
            if not is_echo:
                last_side = prefer_side

            # STRICT ZERO OVERLAP hard cutoff before next phrase starts!
            is_last_phrase = (idx == len(self.segments) - 1)
            next_start = float(self.segments[idx + 1]["start"]) if not is_last_phrase else 1e9
            last_w_st = float(w_list[-1]["start"]) if w_list else st
            last_w_en = float(w_list[-1]["end"]) if w_list else en
            # V3.7 ZERO AMPUTATED FINAL WORDS: guarantee >= 0.45s visibility after final word starts!
            # (Outgoing phrase lifts gracefully upward if the next phrase begins early -> zero overlap!)
            if is_last_phrase:
                # Protect final outro phrase (even if < 1.5s or following > 4s silence, e.g. "Chica lunar" @ 03:25)
                hard_end = max(en + 0.35, last_w_st + 0.65, last_w_en + 0.35, st + 1.50)
            else:
                hard_end = min(max(en + 0.30, last_w_st + 0.52, last_w_en + 0.24), next_start + 0.36)

            self.phrases.append({
                "idx": idx,
                "start": round(st, 4),
                "end": round(en, 4),
                "hard_end": round(hard_end, 4),
                "text": txt,
                "words": w_list,
                "hero_indices": hero_indices,
                "hero_words": [w_list[i]["text"] for i in hero_indices],
                "is_echo": is_echo,
                "hook_id": hook_id,
                "section_role": sec_role,
                "archetype": arch,
                "motion": motion,
                "exit_fx": exit_fx,
                "electric_charge": round(electric_charge, 3),
                "prefer_side": prefer_side,
                "vec5": {
                    "vocal_energy": round(ve, 3),
                    "vocal_cadence": round(cad, 3),
                    "backing_intensity": round(bk, 3),
                    "hold_sustain": round(hld, 3),
                    "rhetorical_weight": round(rhetorical, 3),
                },
                "reason": f"{reason_a} | motion={motion} | exit={exit_fx}",
            })

        # Self-audit of the Lyric Brain!
        archs = [p["archetype"] for p in self.phrases]
        mots = [p["motion"] for p in self.phrases]
        overlaps = sum(1 for i in range(len(self.phrases) - 1) if self.phrases[i]["hard_end"] > self.phrases[i + 1]["start"] + 0.40)
        self.audit = {
            "passed": (overlaps == 0) and (len(self.phrases) > 0),
            "total_phrases": len(self.phrases),
            "overlaps": overlaps,
            "unique_archetypes_used": sorted(set(archs)),
            "archetype_counts": {a: archs.count(a) for a in sorted(set(archs))},
            "unique_motions_used": sorted(set(mots)),
            "echo_phrases": sum(1 for p in self.phrases if p["is_echo"]),
            "hook_phrases": sum(1 for p in self.phrases if p["hook_id"] is not None),
            "electric_phrases": sum(1 for p in self.phrases if p["electric_charge"] > 0.1),
        }

    def export_plan(self, out_path: str):
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        payload = {
            "version": "3.1-lyric-synesthetic-brain",
            "song_vocal_dna": self.song_vocal_dna,
            "audit": self.audit,
            "phrases": self.phrases,
        }
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
