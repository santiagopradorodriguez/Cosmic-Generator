# (C) Rebeldia Cosmica | Cosmic Generator V6.0 Final
# Cerebro Sinestesico Autonomo: analiza cualquier cancion y compone 3 propuestas visuales

import numpy as np

SYNESTHETIC_ARCHETYPES = [
    {
        "id": "oil_slick_psychedelia",
        "title": "Liquid Oil-Slick Psychedelia",
        "summary": "Proyeccion liquida analogica: fluidos LBM advectan patrones quimicos Gray-Scott con interferencia optica Thin-Film y ondas Moire.",
        "art_preset": "liquid_oil_cinema",
        "palette": "liquid_oil_70s",
        "optics_mode": "thin_film",
        "low_engine": "WAVE",
        "mid_engine": "COUPLED_OIL_SLICK",
        "high_engine": "MOIRE_TUNNEL",
        "climax_engine": "COUPLED_OIL_SLICK",
        "lyrics_style": "liquid_acid_v5",
        "posterize_fps": 12,
        "grain": 0.06,
    },
    {
        "id": "caustic_chaos_prism",
        "title": "Refractive Caustics & Strange Attractors",
        "summary": "Ondas fisicas refractan por Ley de Snell filamentos fractales de Clifford y atractores 3D de Aizawa con causticas prismaticas.",
        "art_preset": "acid_moire_gizzard",
        "palette": "electric_cobalt",
        "optics_mode": "caustics",
        "low_engine": "COUPLED_CAUSTICS",
        "mid_engine": "CLIFFORD",
        "high_engine": "COUPLED_CAUSTICS",
        "climax_engine": "CHAOS",
        "lyrics_style": "kinetic_word_pop",
        "posterize_fps": 12,
        "grain": 0.05,
    },
    {
        "id": "quantum_kerr_cosmos",
        "title": "Quantum Condensate & Gravitational Lens",
        "summary": "Funcion de onda compleja Gross-Pitaevskii con Domain Coloring de fase cuantica curvada por lente gravitacional de Kerr en el climax.",
        "art_preset": "chica_lunar_3_actos",
        "palette": "obsidian_magenta",
        "optics_mode": "quantum_phase",
        "low_engine": "LENIA",
        "mid_engine": "COUPLED_QUANTUM_KERR",
        "high_engine": "RELATIVITY",
        "climax_engine": "KS",
        "lyrics_style": "spatial_orbit_3d",
        "posterize_fps": 0,
        "grain": 0.06,
    },
    {
        "id": "underground_analog_acid",
        "title": "Underground Vinyl & Chaotic Bifurcation",
        "summary": "Estetica acida de tinta y alto contraste: separacion de fases Cahn-Hilliard, turbulencia Kuramoto-Sivashinsky y fractales IFS.",
        "art_preset": "rebeldia_underground",
        "palette": "rust_turquoise_zine",
        "optics_mode": "thin_film",
        "low_engine": "CH",
        "mid_engine": "IFS",
        "high_engine": "KS",
        "climax_engine": "COUPLED_CAUSTICS",
        "lyrics_style": "syllable_pulse",
        "posterize_fps": 12,
        "grain": 0.09,
    },
]


def _classify_song_profile(audio_data: dict) -> dict:
    dur = float(audio_data.get("duration_sec", 180.0))
    bpm = float(audio_data.get("tempo", 120.0))
    drums = np.asarray(audio_data.get("drums", audio_data.get("rms_perc", np.zeros(10))), dtype=np.float32)
    bass = np.asarray(audio_data.get("bass", drums), dtype=np.float32)
    vocals = np.asarray(audio_data.get("vocals", audio_data.get("mid_vocal", np.zeros(10))), dtype=np.float32)
    other = np.asarray(audio_data.get("other", audio_data.get("rms_harm", np.zeros(10))), dtype=np.float32)
    cent = np.asarray(audio_data.get("cent", np.full(10, 0.5)), dtype=np.float32)

    return {
        "duration_sec": round(dur, 2),
        "bpm": round(bpm, 1),
        "mean_drums": round(float(np.mean(drums)), 3),
        "mean_bass": round(float(np.mean(bass)), 3),
        "mean_vocals": round(float(np.mean(vocals)), 3),
        "mean_other": round(float(np.mean(other)), 3),
        "brightness": round(float(np.mean(cent)), 3),
        "dynamic_range": round(float(np.percentile(drums + bass, 95) - np.percentile(drums + bass, 15)), 3),
    }


def _segment_song_into_acts(audio_data: dict, fps: int = 24) -> list:
    total_frames = int(audio_data.get("total_frames", max(24, int(180 * fps))))
    dur_sec = float(audio_data.get("duration_sec", total_frames / float(fps)))

    drums = np.asarray(audio_data.get("drums", np.zeros(total_frames)), dtype=np.float32)
    bass = np.asarray(audio_data.get("bass", drums), dtype=np.float32)
    vocals = np.asarray(audio_data.get("vocals", np.zeros(total_frames)), dtype=np.float32)
    other = np.asarray(audio_data.get("other", np.zeros(total_frames)), dtype=np.float32)

    n = min(len(drums), len(bass), len(vocals), len(other), total_frames)
    if n < fps * 4:
        return [{"start": 0.0, "end": max(1.0, dur_sec), "level": "mid", "act": 0, "role": "Full Track", "has_vocals": True}]

    energy = (0.35 * drums[:n] + 0.25 * bass[:n] + 0.20 * vocals[:n] + 0.20 * other[:n])

    target_sections = int(np.clip(round(dur_sec / 22.0), 4, 12))
    raw_cuts = audio_data.get("cut_frames")
    boundaries_sec = [0.0]

    if raw_cuts is not None and len(raw_cuts) >= 4:
        min_gap = max(8.0, dur_sec / (target_sections * 1.4))
        for cf in raw_cuts:
            ts = float(cf) / float(fps)
            if ts - boundaries_sec[-1] >= min_gap and (dur_sec - ts) >= 6.0:
                boundaries_sec.append(round(ts, 2))
    if len(boundaries_sec) < 4:
        boundaries_sec = [round(float(x), 2) for x in np.linspace(0.0, dur_sec, target_sections + 1)[:-1]]
    boundaries_sec.append(round(dur_sec, 2))

    sec_energies = []
    sec_vocals = []
    for i in range(len(boundaries_sec) - 1):
        f0 = int(boundaries_sec[i] * fps)
        f1 = min(n, max(f0 + 1, int(boundaries_sec[i + 1] * fps)))
        sec_energies.append(float(np.mean(energy[f0:f1])))
        sec_vocals.append(float(np.mean(vocals[f0:f1])))

    p35 = float(np.percentile(sec_energies, 35))
    p75 = float(np.percentile(sec_energies, 75))
    climax_idx = int(np.argmax(sec_energies))

    sections = []
    n_sec = len(sec_energies)
    for i in range(n_sec):
        st, en = boundaries_sec[i], boundaries_sec[i + 1]
        e_val = sec_energies[i]
        v_val = sec_vocals[i]
        prog = st / max(dur_sec, 1.0)
        act = 0 if prog < 0.30 else (1 if prog < 0.66 else 2)

        if i == 0 and e_val <= p75:
            level, role = "low", "Intro"
        elif i == n_sec - 1 and e_val <= p75:
            level, role = "low", "Outro"
        elif i == climax_idx:
            level, role = "climax", "Climax"
        elif e_val >= p75:
            level, role = "high", "Chorus / Drop"
        elif e_val <= p35:
            level, role = "low", "Bridge / Breakdown"
        else:
            level, role = "mid", "Verse / Groove"

        sections.append({
            "start": st,
            "end": en,
            "act": act,
            "level": level,
            "role": role,
            "energy": round(e_val, 3),
            "has_vocals": v_val > 0.22,
        })
    return sections


def compose_synesthetic_score(
    audio_data: dict,
    song_title: str = "Untitled Track",
    archetype_id: str = None,
    fps: int = 24,
) -> dict:
    profile = _classify_song_profile(audio_data)
    sections = _segment_song_into_acts(audio_data, fps=fps)

    chosen = None
    if archetype_id:
        for arch in SYNESTHETIC_ARCHETYPES:
            if arch["id"] == archetype_id:
                chosen = arch
                break
    if chosen is None:
        if profile["bpm"] >= 122 and profile["brightness"] >= 0.45:
            chosen = SYNESTHETIC_ARCHETYPES[1]
        elif profile["mean_bass"] >= 0.42:
            chosen = SYNESTHETIC_ARCHETYPES[0]
        elif profile["mean_other"] >= 0.45:
            chosen = SYNESTHETIC_ARCHETYPES[2]
        else:
            chosen = SYNESTHETIC_ARCHETYPES[3]

    pal_to_cmap = {
        "liquid_oil_70s": "magma",
        "electric_cobalt": "ocean",
        "obsidian_magenta": "plasma",
        "rust_turquoise_zine": "twilight",
        "amber_phosphor": "inferno",
        "mercury_monochrome": "bone",
        "acid_emerald": "viridis",
        "crimson_eclipse": "inferno",
    }
    base_cmap = pal_to_cmap.get(chosen["palette"], "magma")

    timeline = []
    prev_act = -1
    for idx, sec in enumerate(sections):
        lvl = sec["level"]
        if lvl == "low":
            eng = chosen["low_engine"]
            tr = "cross_dissolve" if idx > 0 else "cut"
            kaleido = False
        elif lvl == "mid":
            eng = chosen["mid_engine"]
            tr = "palette_morph"
            kaleido = False
        elif lvl == "high":
            eng = chosen["high_engine"]
            tr = "beat_flash" if sec["act"] != prev_act else "glitch_warp"
            kaleido = (sec["act"] >= 1)
        else:
            eng = chosen["climax_engine"]
            tr = "beat_flash"
            kaleido = True

        timeline.append({
            "start": sec["start"],
            "end": sec["end"],
            "act": sec["act"],
            "engine": eng,
            "cmap": base_cmap,
            "palette": chosen["palette"],
            "optics_mode": chosen["optics_mode"],
            "kaleido": kaleido,
            "transition": tr,
            "show_tesseract": (lvl == "climax"),
            "label": f"{sec['role']} (E={sec['energy']:.2f})",
        })
        prev_act = sec["act"]

    dur = profile["duration_sec"]
    return {
        "name": f"{song_title} - {chosen['title']}",
        "archetype_id": chosen["id"],
        "archetype_summary": chosen["summary"],
        "song_profile": profile,
        "art_preset": chosen["art_preset"],
        "palette": chosen["palette"],
        "optics_mode": chosen["optics_mode"],
        "fps": int(fps),
        "posterize_fps": int(chosen["posterize_fps"]),
        "width": 1920,
        "height": 1080,
        "crf": 16,
        "relief_3d_strength": 0.65,
        "grain": float(chosen["grain"]),
        "moire_scale": 0.85,
        "enable_procedural_symbols": False,
        "enable_climax_tesseract": True,
        "enable_stage_25d": True,
        "crossfade_frames": 14,
        "lyrics_style": chosen["lyrics_style"],
        "lyrics_pos": "Abajo",
        "lyrics_above_master": False,
        "auto_stems": True,
        "act_boundaries_sec": [0.0, round(dur * 0.30, 1), round(dur * 0.66, 1)],
        "timeline": timeline,
    }


def generate_three_proposals(audio_data: dict, song_title: str = "Untitled Track", fps: int = 24) -> list:
    primary = compose_synesthetic_score(audio_data, song_title=song_title, archetype_id=None, fps=fps)
    used_id = primary["archetype_id"]
    proposals = [primary]
    for arch in SYNESTHETIC_ARCHETYPES:
        if arch["id"] != used_id and len(proposals) < 3:
            proposals.append(compose_synesthetic_score(audio_data, song_title=song_title, archetype_id=arch["id"], fps=fps))
    return proposals
