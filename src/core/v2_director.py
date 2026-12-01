# (C) Rebeldia Cosmica | Cosmic-Generator V2.4 Commercial
# Rich Multi-Engine Choreography Director:
#   - Rotates across up to 10 distinct engines so the viewer never sees "the same 3 scenes"
#   - Enforces zero consecutive duplicate engines AND no repeat within the last 3 scenes
#   - 5.4s - 6.6s dynamic scene pacing
#   - Organic transitions + structural-only light_portal / shockwaves

import math
import numpy as np

ORGANIC_TRANSITIONS = ["additive_crossfade", "camera_zoom_drift", "particle_dissolve"]

FULL_ROSTER_10 = [
    "LIGHT_GATE_TUNNEL",
    "SPACETIME_FABRIC",
    "GS",
    "KS",
    "MOIRE_TUNNEL",
    "LENIA",
    "QUANTUM_ORBITALS",
    "CHLADNI_CYMATICS",
    "MIRROR_FEEDBACK_CHAMBER",
    "EVENT_HORIZON_REFLECTION",
    "CLIFFORD",
    "IFS",
    "CURL_SPIRITS",
    "DEEP_SPACE_WARP",
]


def _detect_auto_sections(audio_data: dict, fps: int, duration: float, allowed_engines: list) -> list:
    n = int(audio_data.get("total_frames", max(1, int(duration * fps))))
    drums = np.asarray(audio_data.get("drums", np.zeros(n)), dtype=np.float32)[:n]
    bass = np.asarray(audio_data.get("bass", np.zeros(n)), dtype=np.float32)[:n]
    other = np.asarray(audio_data.get("other", np.zeros(n)), dtype=np.float32)[:n]
    energy = 0.40 * drums + 0.35 * bass + 0.25 * other
    sec = max(1, int(math.ceil(duration)))
    pad = sec * fps - len(energy)
    e_s = np.pad(energy, (0, max(0, pad)), mode="edge")[:sec * fps].reshape(sec, fps).mean(axis=1)
    lo, hi = float(np.percentile(e_s, 10)), float(np.percentile(e_s, 95))
    e_n = np.clip((e_s - lo) / (hi - lo + 1e-6), 0.0, 1.0)

    fracs = [0.0, 0.10, 0.28, 0.48, 0.62, 0.82, 1.0]
    names = ["intro", "verse_1", "chorus_1", "bridge", "chorus_2", "outro"]
    cuts = [0.0]
    for f in fracs[1:-1]:
        center = int(round(f * sec))
        a, b = max(4, center - 8), min(sec - 4, center + 8)
        best_i = center
        best_jump = -1.0
        for i in range(a, b):
            j = abs(float(e_n[i:min(sec, i + 3)].mean()) - float(e_n[max(0, i - 3):i].mean()))
            if j > best_jump:
                best_jump = j
                best_i = i
        cuts.append(float(best_i))
    cuts.append(float(duration))

    sections = []
    for idx, nm in enumerate(names):
        s0, s1 = cuts[idx], cuts[idx + 1]
        if s1 - s0 < 2.0:
            continue
        is_ch = "chorus" in nm
        sections.append({
            "name": nm,
            "start": round(s0, 2),
            "end": round(s1, 2),
            "engines": list(allowed_engines),
            "energy": "high" if is_ch else ("low" if nm in ("intro", "outro") else "mid"),
            "structural_hit": is_ch,
        })
    return sections


def build_v2_timeline_and_events(
    project_cfg: dict,
    audio_data: dict,
    fps: int,
    duration: float,
    lyrics_segments: list = None,
) -> dict:
    dir_cfg = project_cfg.get("direction", {})
    allowed = list(dir_cfg.get("allowed_engines") or FULL_ROSTER_10)
    if len(allowed) < 6:
        for extra in FULL_ROSTER_10:
            if extra not in allowed:
                allowed.append(extra)

    sections = dir_cfg.get("sections") or _detect_auto_sections(audio_data, fps, duration, allowed)
    tr_cfg = dir_cfg.get("transitions", {})
    organic_pool = list(tr_cfg.get("default") or ORGANIC_TRANSITIONS)
    struct_ts = [float(x) for x in tr_cfg.get("structural_timestamps", [])]
    bpm = float(audio_data.get("tempo", 120.0) or 120.0)

    timeline = []
    events = []
    recent = []
    global_cursor = 0
    tr_counter = 0

    for sec in sections:
        s0 = max(0.0, float(sec["start"]))
        s1 = min(float(duration), float(sec["end"]))
        if s1 - s0 < 1.5:
            continue
        sec_name = str(sec.get("name", "verse"))
        sec_energy = str(sec.get("energy", "mid"))
        sec_engs = [e for e in (sec.get("engines") or allowed) if e in allowed] or allowed
        pool = list(dict.fromkeys(sec_engs + allowed))

        if sec.get("structural_hit", False) and s0 > 2.0:
            if not any(abs(s0 - e["start"]) < 6.0 for e in events if e["type"] == "shockwave_burst"):
                events.append({
                    "type": "shockwave_burst",
                    "start": round(s0, 3),
                    "end": round(min(duration, s0 + 0.90), 3),
                    "fade": 0.14,
                    "style_act": 1,
                    "reason": f"structural_section:{sec_name}",
                })

        target_scene_s = 5.6 if sec_energy == "high" else 6.4
        n_sub = max(1, int(round((s1 - s0) / target_scene_s)))
        step = (s1 - s0) / float(n_sub)

        for k in range(n_sub):
            a = s0 + k * step
            b = s1 if k == n_sub - 1 else (s0 + (k + 1) * step)

            picked = None
            # Honor the section's curated engine sequence first, falling back to full allowed pool if needed
            sec_len = len(sec_engs)
            ordered_cands = [sec_engs[(k + o) % sec_len] for o in range(sec_len)] + [
                e for e in allowed if e not in sec_engs
            ]
            for cand in ordered_cands:
                if cand not in recent[-3:]:
                    picked = cand
                    break
            if picked is None:
                for cand in allowed:
                    if cand != (recent[-1] if recent else None):
                        picked = cand
                        break
            picked = picked or pool[0]
            recent.append(picked)

            trans = "cut" if (not timeline) else ("light_portal" if (k == 0 and sec.get("structural_hit", False)) else organic_pool[tr_counter % len(organic_pool)])
            tr_counter += 1

            timeline.append({
                "start": round(a, 3),
                "end": round(b, 3),
                "section": sec_name,
                "energy": sec_energy,
                "engine": picked,
                "transition": trans,
                "space_mode": "constellation_reactive" if sec_energy == "low" else "abyss_void",
                "kaleido": False,
            })

    if lyrics_segments and "SPACETIME_FABRIC" in allowed:
        for seg in lyrics_segments:
            txt_l = str(seg.get("text", "")).lower()
            if "tangente" in txt_l:
                t_mid = 0.5 * (float(seg["start"]) + float(seg["end"]))
                for idx_sc, sc in enumerate(timeline):
                    if sc["start"] <= t_mid <= sc["end"]:
                        prev_e = timeline[idx_sc - 1]["engine"] if idx_sc > 0 else None
                        next_e = timeline[idx_sc + 1]["engine"] if idx_sc + 1 < len(timeline) else None
                        if "SPACETIME_FABRIC" not in (prev_e, next_e):
                            sc["engine"] = "SPACETIME_FABRIC"
                        break
                break

    for i in range(1, len(timeline)):
        if timeline[i]["engine"] == timeline[i - 1]["engine"]:
            nxt_e = timeline[i + 1]["engine"] if i + 1 < len(timeline) else None
            for cand in allowed:
                if cand != timeline[i - 1]["engine"] and cand != nxt_e:
                    timeline[i]["engine"] = cand
                    break

    for st in struct_ts:
        if 2.0 <= st <= duration - 2.0:
            if not any(abs(st - e["start"]) < 5.0 for e in events if e["type"] == "shockwave_burst"):
                events.append({
                    "type": "shockwave_burst",
                    "start": round(st, 3),
                    "end": round(min(duration, st + 0.90), 3),
                    "fade": 0.14,
                    "style_act": 1,
                    "reason": "structural_config_timestamp",
                })

    ch2 = [s for s in sections if "chorus_2" in str(s.get("name", "")).lower()]
    if ch2:
        c_mid = 0.5 * (float(ch2[0]["start"]) + float(ch2[0]["end"]))
        events.append({
            "type": "tesseract",
            "start": round(c_mid - 2.2, 3),
            "end": round(c_mid + 2.4, 3),
            "fade": 0.6,
            "style_act": 2,
            "reason": "climax_signature_4d",
        })

    events.sort(key=lambda e: e["start"])
    return {
        "version": "2.5-commercial",
        "bpm": round(bpm, 2),
        "duration": round(duration, 2),
        "timeline": timeline,
        "events": events,
    }
