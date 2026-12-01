# (C) Rebeldia Cosmica | Cosmic Generator V6.2
"""
Event Director V6.2 - Programador de fenomenos visuales para canciones completas.

Problema que resuelve:
    En versiones anteriores el eclipse / agujero negro, el hipercubo y las imagenes 2.5D
    se dibujaban en TODOS los fotogramas, tapando a los motores fisicos.

Que hace:
    1. Divide la cancion en escenas (7-16 s) cortando en cambios reales de energia,
       alineados a la grilla de compases.
    2. Asigna a cada escena un motor fisico distinto (20 motores V6 + 3 mundos Optics Lab),
       sin repetir motor en las ultimas escenas ni familia consecutiva, con paleta y modo
       optico propios, segun la energia de la seccion.
    3. Programa fenomenos superpuestos (eclipse, lineas tangentes, anillo de eclipse,
       hipercubo, imagen del personaje) en momentos pseudoaleatorios (semilla fija),
       mutuamente excluyentes, con separacion minima y cantidad maxima por tipo.
    4. Opcionalmente engancha fenomenos a palabras clave de la letra
       (ej. "tangentes" -> lineas tangentes, "lunar" -> personaje).

La salida es un dict compatible con `preset_cfg` de `render_v3_cinema` (claves
`timeline` y `events`) y se puede guardar como JSON para revisarlo o editarlo a mano.
"""

import json
import random
import unicodedata

import numpy as np


# ------------------------------------------------------------------------------
# Catalogo de motores: familia, rango de energia preferido, modos opticos validos
# ------------------------------------------------------------------------------
ENGINE_CATALOG = {
    # V2.5 Expanded Elite Engine Pool: Astrophysics + Cinema Worlds + Classic PDEs (GS, KS, LENIA, MOIRE_TUNNEL)
    "SPACETIME_FABRIC":         {"family": "spacetime",     "scale": "ethereal", "energy": (0.10, 0.95), "optics": ["native"], "weight": 2.2},
    "CHLADNI_CYMATICS":         {"family": "cymatics",      "scale": "micro",    "energy": (0.00, 0.92), "optics": ["native"], "weight": 2.2},
    "QUANTUM_ORBITALS":         {"family": "quantum_3d",    "scale": "micro",    "energy": (0.05, 0.92), "optics": ["native"], "weight": 2.0},
    "SYNAPTIC_ORIGAMI":         {"family": "origami_3d",    "scale": "ethereal", "energy": (0.20, 0.96), "optics": ["native"], "weight": 2.1},
    "PRISMATIC_CRYSTAL_CAUSTICS":{"family": "crystal_3d",   "scale": "micro",    "energy": (0.15, 0.95), "optics": ["native"], "weight": 2.1},
    "CURL_SPIRITS":             {"family": "spirits",       "scale": "ethereal", "energy": (0.10, 0.92), "optics": ["native"], "weight": 1.9},
    "LIGHT_GATE_TUNNEL":        {"family": "cinema_tunnel", "scale": "cosmo",    "energy": (0.42, 1.00), "optics": ["native"], "weight": 2.0},
    "MIRROR_FEEDBACK_CHAMBER":  {"family": "mirror_sym",    "scale": "ethereal", "energy": (0.12, 0.88), "optics": ["native"], "weight": 1.8},
    "EVENT_HORIZON_REFLECTION": {"family": "horizon_3d",    "scale": "cosmo",    "energy": (0.00, 0.78), "optics": ["native"], "weight": 1.8},
    # Classic Reaction-Diffusion, Spectral Chaos, Artificial Life & Optical Interference (reincorporated V2.5!)
    "GS":                       {"family": "reaction_diff", "scale": "micro",    "energy": (0.12, 0.90), "optics": ["curated"], "weight": 2.1},
    "KS":                       {"family": "spectral_pde",  "scale": "cosmo",    "energy": (0.35, 1.00), "optics": ["curated"], "weight": 2.1},
    "LENIA":                    {"family": "alife_pde",     "scale": "micro",    "energy": (0.05, 0.82), "optics": ["curated"], "weight": 1.8},
    "MOIRE_TUNNEL":             {"family": "optical_tunnel","scale": "cosmo",    "energy": (0.38, 1.00), "optics": ["native"],  "weight": 1.9},
    "WAVE":                     {"family": "wave_pde",      "scale": "ethereal", "energy": (0.10, 0.75), "optics": ["curated"], "weight": 0.9},
    "DEEP_SPACE_WARP":          {"family": "space_vec",     "scale": "cosmo",    "energy": (0.20, 0.96), "optics": ["native"], "weight": 1.5},
    "CONSTELLATION_WEB":        {"family": "space_vec",     "scale": "micro",    "energy": (0.00, 0.72), "optics": ["native"], "weight": 1.4},
    "OPTICS_OIL_SLICK":         {"family": "optics_lab",    "scale": "ethereal", "energy": (0.20, 0.92), "optics": ["native"], "weight": 1.4},
    "OPTICS_CAUSTICS":          {"family": "optics_lab",    "scale": "cosmo",    "energy": (0.35, 1.00), "optics": ["native"], "weight": 1.4},
    "OPTICS_QUANTUM_KERR":      {"family": "optics_lab",    "scale": "cosmo",    "energy": (0.25, 0.88), "optics": ["native"], "weight": 1.1},
    "CLIFFORD":                 {"family": "chaos",         "scale": "cosmo",    "energy": (0.35, 1.00), "optics": ["curated", "thin_film"], "weight": 1.5},
    "CHAOS":                    {"family": "chaos",         "scale": "cosmo",    "energy": (0.40, 1.00), "optics": ["curated"], "weight": 1.3},
    "IFS":                      {"family": "fractal",       "scale": "cosmo",    "energy": (0.25, 0.95), "optics": ["curated"], "weight": 1.5},
}

SPACE_MODES_LOW = ["abyss_void", "constellation_reactive", "pulsar_rings"]
SPACE_MODES_HIGH = ["abyss_void", "pulsar_rings", "kepler_orbits", "constellation_reactive"]

DEFAULT_PALETTES = [
    "obsidian_magenta", "electric_cobalt", "liquid_oil_70s", "amber_phosphor",
    "acid_emerald", "crimson_eclipse", "rust_turquoise_zine", "mercury_monochrome",
]
OPTICS_LAB_PALETTES = ["chica_lunar_oil", "acid_liquid_60s", "quantum_obsidian", "solar_amber"]
CMAPS = ["magma", "inferno", "twilight", "plasma", "viridis", "ocean", "cool", "hot"]
TRANSITIONS_CALM = ["liquid_dissolve", "palette_morph", "cross_dissolve"]
TRANSITIONS_DROP = ["cyber_slice", "zoom_whip", "luma_burn", "beat_flash"]
TRANSITIONS = TRANSITIONS_CALM + TRANSITIONS_DROP

# Fenomenos superpuestos V11: 100% luz/plasma/geometria espontanea (CERO circulos negros gigantes!)
OVERLAY_RULES = {
    "shockwave_burst": {"style_act": 1, "max": 8, "dur": (1.6, 2.8), "min_gap_same": 12.0, "energy_pref": "high_bass"},
    "tangent_lines":   {"style_act": 1, "max": 5, "dur": (3.2, 5.2), "min_gap_same": 22.0, "energy_pref": "vocal"},
    "eclipse_ring":    {"style_act": 2, "max": 4, "dur": (2.8, 4.6), "min_gap_same": 28.0, "energy_pref": "high"},
    "tesseract":       {"style_act": 2, "max": 3, "dur": (3.0, 4.8), "min_gap_same": 35.0, "energy_pref": "climax"},
    "sprite":          {"style_act": -1, "max": 0, "dur": (4.0, 6.0), "min_gap_same": 45.0, "energy_pref": "vocal"},
}

DEFAULT_KEYWORD_TRIGGERS = {
    "tangente": "tangent_lines",
    "tangentes": "tangent_lines",
    "curve": "eclipse_ring",
    "espacio": "shockwave_burst",
    "lunar": "eclipse_ring",
}


def _norm(tok: str) -> str:
    s = unicodedata.normalize("NFD", str(tok).lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return "".join(ch for ch in s if ch.isalnum())


def _smooth(x: np.ndarray, win: int) -> np.ndarray:
    win = max(1, int(win))
    if win <= 1 or len(x) < win:
        return x.astype(np.float32)
    k = np.ones(win, dtype=np.float32) / float(win)
    return np.convolve(x, k, mode="same").astype(np.float32)


def _arr(audio_data: dict, key: str, n: int, fallback=None) -> np.ndarray:
    v = audio_data.get(key)
    if v is None and fallback is not None:
        v = audio_data.get(fallback)
    if v is None:
        return np.zeros(n, dtype=np.float32)
    v = np.asarray(v, dtype=np.float32)
    if len(v) < n:
        v = np.pad(v, (0, n - len(v)), mode="edge")
    return v[:n]


def compute_song_curves(audio_data: dict, fps: int) -> dict:
    """Curvas por segundo: energia global, graves, voz, percusion y tension macro."""
    n = int(audio_data.get("total_frames", len(audio_data.get("drums", []))))
    drums = _arr(audio_data, "drums", n, "sub_kick")
    bass = _arr(audio_data, "bass", n, "bass_band")
    vocals = _arr(audio_data, "vocals", n, "mid_vocal")
    other = _arr(audio_data, "other", n, "rms_harm")

    sec = max(1, int(np.ceil(n / float(fps))))

    def per_sec(a):
        pad = sec * fps - len(a)
        a2 = np.pad(a, (0, max(0, pad)), mode="edge")[: sec * fps]
        return a2.reshape(sec, fps).mean(axis=1)

    d, b, v, o = per_sec(drums), per_sec(bass), per_sec(vocals), per_sec(other)
    energy = 0.32 * d + 0.28 * b + 0.18 * v + 0.22 * o
    lo, hi = float(np.percentile(energy, 5)), float(np.percentile(energy, 97))
    energy = np.clip((energy - lo) / (hi - lo + 1e-6), 0.0, 1.0)
    tension = _smooth(energy, 4)

    def nrm(a):
        lo_, hi_ = float(np.percentile(a, 5)), float(np.percentile(a, 97))
        return np.clip((a - lo_) / (hi_ - lo_ + 1e-6), 0.0, 1.0)

    # Tension por fotograma para los mundos Optics Lab
    rms_all = 0.32 * drums + 0.28 * bass + 0.18 * vocals + 0.22 * other
    t_frames = _smooth(rms_all, int(fps * 3.5))
    lo_f, hi_f = float(np.percentile(t_frames, 8)), float(np.percentile(t_frames, 96))
    tension_frames = np.clip((t_frames - lo_f) / (hi_f - lo_f + 1e-6), 0.0, 1.0).astype(np.float32)

    return {
        "seconds": sec,
        "energy": energy.astype(np.float32),
        "tension": tension.astype(np.float32),
        "bass": nrm(b).astype(np.float32),
        "vocals": nrm(v).astype(np.float32),
        "drums": nrm(d).astype(np.float32),
        "tension_frames": tension_frames,
    }


def _scene_cuts(curves: dict, duration: float, bpm: float, rng: random.Random,
                min_len: float = 4.5, max_len: float = 9.5, anchor_times=None) -> list:
    """
    V11 Dynamic Musical Cuts:
    - High energy / choruses / drops -> brisk 4.2s - 6.8s scenes (2-4 bars)
    - Mid energy / verses            -> dynamic 5.8s - 8.8s scenes
    - Calm intros / outros           -> breathing 7.0s - 10.5s scenes
    Snaps every cut to the musical bar grid and energy novelty peaks.
    """
    e = _smooth(curves["energy"], 2)
    sec = len(e)
    novelty = np.zeros(sec, dtype=np.float32)
    w = 3
    for i in range(w, sec - w):
        novelty[i] = abs(float(e[i:i + w].mean()) - float(e[i - w:i].mean()))
    if anchor_times:
        for at in anchor_times:
            ai = int(round(at))
            if 0 <= ai < sec:
                novelty[ai] += 0.22

    bar = 4.0 * 60.0 / max(60.0, min(200.0, bpm or 120.0))
    cuts = [0.0]
    t = 0.0
    while t < duration - min_len:
        cur_i = min(sec - 1, max(0, int(t)))
        loc_e = float(e[cur_i])
        if loc_e > 0.62:
            dyn_min, dyn_max = max(3.8, min_len * 0.90), max(6.2, max_len * 0.72)
        elif loc_e > 0.35:
            dyn_min, dyn_max = min_len * 1.15, max_len * 0.92
        else:
            dyn_min, dyn_max = min_len * 1.35, max_len * 1.12

        lo_t, hi_t = t + dyn_min, min(t + dyn_max, duration)
        if hi_t >= duration - min_len * 0.65:
            break
        cand = np.arange(int(np.ceil(lo_t)), int(np.floor(hi_t)) + 1)
        cand = cand[cand < sec]
        if len(cand) == 0:
            break
        scores = novelty[cand] + np.array([rng.random() * 0.03 for _ in cand])
        best = float(cand[int(np.argmax(scores))])
        # Snap to nearest 2-beat half-bar so cuts hit hard on rhythm
        half_bar = bar * 0.5
        best = round(best / half_bar) * half_bar
        best = min(max(best, lo_t), hi_t)
        cuts.append(round(best, 3))
        t = best
    cuts.append(round(duration, 3))
    return cuts


def _pick_engine(energy: float, history: list, use_count: dict, rng: random.Random,
                 allowed: list, progress: float = 0.5) -> str:
    target_scale = "micro" if progress < 0.28 else ("ethereal" if progress < 0.62 else "cosmo")
    last_fams = [ENGINE_CATALOG[h]["family"] for h in history[-1:]]
    recent = set(history[-5:])
    cands = []
    for eng in allowed:
        info = ENGINE_CATALOG[eng]
        if eng in recent or info["family"] in last_fams:
            continue
        if use_count.get(eng, 0) >= info.get("max_uses", 99):
            continue
        lo, hi = info["energy"]
        fit = 1.0 if lo <= energy <= hi else max(0.05, 1.0 - min(abs(energy - lo), abs(energy - hi)) * 3.0)
        rarity = 1.0 / (1.0 + use_count.get(eng, 0) * 1.5)
        scale_boost = 1.24 if info.get("scale") == target_scale else 0.95
        cands.append((eng, info["weight"] * fit * rarity * scale_boost))
    if not cands:
        cands = [(e, 1.0) for e in allowed if e not in history[-2:]] or [(allowed[0], 1.0)]
    total = sum(w for _, w in cands)
    r = rng.random() * total
    acc = 0.0
    for eng, w in cands:
        acc += w
        if r <= acc:
            return eng
    return cands[-1][0]


def build_event_schedule(
    audio_data: dict,
    fps: int = 24,
    seed: int = 7,
    lyrics_segments: list = None,
    sprite_appearances: int = 0,
    engines: list = None,
    overlay_counts: dict = None,
    keyword_triggers: dict = None,
    art_preset: str = "liquid_oil_cinema",
    song_title: str = "",
) -> dict:
    """Genera el plan completo (escenas + fenomenos) para una cancion."""
    rng = random.Random(seed)
    curves = compute_song_curves(audio_data, fps)
    duration = float(audio_data.get("total_frames", curves["seconds"] * fps)) / float(fps)
    bpm = float(audio_data.get("tempo", 120.0) or 120.0)
    allowed = [e for e in (engines or list(ENGINE_CATALOG.keys())) if e in ENGINE_CATALOG]

    anchor_times = [float(s["start"]) for s in (lyrics_segments or []) if "start" in s]
    cuts = _scene_cuts(curves, duration, bpm, rng, anchor_times=anchor_times)

    # 1. Escenas base
    timeline = []
    history, use_count = [], {}
    pal_cycle = DEFAULT_PALETTES[:]
    rng.shuffle(pal_cycle)
    lab_pal_cycle = OPTICS_LAB_PALETTES[:]
    rng.shuffle(lab_pal_cycle)
    last_trans = None
    last_space_mode = None
    for idx in range(len(cuts) - 1):
        s0, s1 = cuts[idx], cuts[idx + 1]
        e_mean = float(curves["energy"][int(s0):max(int(s0) + 1, int(s1))].mean())
        prog_s = s0 / max(duration, 1.0)
        eng = _pick_engine(e_mean, history, use_count, rng, allowed, progress=prog_s)
        history.append(eng)
        use_count[eng] = use_count.get(eng, 0) + 1
        info = ENGINE_CATALOG[eng]
        optics = rng.choice(info["optics"])
        act = 0 if e_mean < 0.38 else (1 if e_mean < 0.68 else 2)
        # V12 Cohesive 3-Act Art Direction palettes (Verses: cool cyan/cobalt -> Choruses: cyber magenta -> Climax: amber/crimson)
        if info["family"] == "optics_lab":
            act_lab_pals = {0: ["chica_lunar_oil", "quantum_obsidian"], 1: ["acid_liquid_60s", "chica_lunar_oil"], 2: ["solar_amber", "quantum_obsidian"]}
            palette = act_lab_pals[act][idx % 2]
        else:
            act_std_pals = {0: ["electric_cobalt", "mercury_monochrome"], 1: ["obsidian_magenta", "liquid_oil_70s"], 2: ["crimson_eclipse", "amber_phosphor"]}
            palette = act_std_pals[act][idx % 2]
        prev_e = timeline[-1]["energy"] if timeline else e_mean
        tr_pool = TRANSITIONS_DROP if (e_mean - prev_e > 0.16 or e_mean > 0.72) else TRANSITIONS_CALM
        trans = rng.choice([t for t in tr_pool if t != last_trans] or tr_pool)
        last_trans = trans
        sm_pool = SPACE_MODES_HIGH if e_mean >= 0.45 else SPACE_MODES_LOW
        space_mode = rng.choice([m for m in sm_pool if m != last_space_mode] or sm_pool)
        last_space_mode = space_mode
        timeline.append({
            "start": round(s0, 3),
            "end": round(s1, 3),
            "engine": eng,
            "family": info["family"],
            "optics_mode": "native" if optics == "native" else optics,
            "space_mode": space_mode,
            "palette": palette,
            "cmap": rng.choice(CMAPS),
            "transition": "cut" if idx == 0 else trans,
            "act": act,
            "energy": round(e_mean, 3),
            "kaleido": bool(info["family"] in ("fractal", "neural") and rng.random() < 0.35),
            "label": f"Escena {idx + 1:02d} | {eng} | E={e_mean:.2f}",
        })

    # 2. Fenomenos superpuestos (mutuamente excluyentes)
    counts = {k: v["max"] for k, v in OVERLAY_RULES.items()}
    counts["sprite"] = int(sprite_appearances)
    if overlay_counts:
        counts.update({k: int(v) for k, v in overlay_counts.items() if k in OVERLAY_RULES})

    events = []
    min_gap_any = 3.2
    blackhole_spans = [(s["start"], s["end"]) for s in timeline if s["engine"] == "RELATIVITY"]

    def _free(t0, t1, kind):
        for ev in events:
            if t0 < ev["end"] + min_gap_any and t1 > ev["start"] - min_gap_any:
                return False
            if ev["type"] == kind and abs(t0 - ev["start"]) < OVERLAY_RULES[kind]["min_gap_same"]:
                return False
        if kind in ("eclipse", "eclipse_ring", "tesseract"):
            for b0, b1 in blackhole_spans:
                if t0 < b1 + 2 and t1 > b0 - 2:
                    return False
        return 0.0 <= t0 and t1 <= duration - 1.0

    def _add(kind, t0, reason):
        dur = rng.uniform(*OVERLAY_RULES[kind]["dur"])
        t0 = max(1.0, float(t0))
        t1 = min(duration - 1.0, t0 + dur)
        if t1 - t0 < 1.2 or not _free(t0, t1, kind):
            return False
        events.append({
            "type": kind,
            "start": round(t0, 3),
            "end": round(t1, 3),
            "fade": 0.45,
            "style_act": OVERLAY_RULES[kind]["style_act"],
            "reason": reason,
        })
        return True

    # 2a. Disparadores por palabras clave de la letra
    triggers = DEFAULT_KEYWORD_TRIGGERS if keyword_triggers is None else keyword_triggers
    if lyrics_segments and triggers:
        hits = []
        for seg in lyrics_segments:
            toks = {_norm(w) for w in str(seg.get("text", "")).split()}
            for kw, kind in triggers.items():
                if _norm(kw) in toks:
                    hits.append((float(seg["start"]), kind, f"letra: '{seg.get('text', '')[:40]}'"))
        rng.shuffle(hits)
        hits.sort(key=lambda h: rng.random())
        for t0, kind, reason in hits:
            placed = sum(1 for ev in events if ev["type"] == kind)
            if placed < counts.get(kind, 0):
                _add(kind, t0 - 0.4, reason)

    # 2b. Relleno pseudoaleatorio ponderado por energia
    def _weights(pref):
        e, b, v = curves["energy"], curves["bass"], curves["vocals"]
        if pref == "high_bass":
            w = 0.25 + b * 0.75
        elif pref == "vocal":
            w = 0.25 + v * 0.75
        elif pref == "climax":
            w = np.where(e > np.percentile(e, 75), 1.0, 0.03)
        elif pref == "high":
            w = 0.15 + e * 0.85
        else:
            w = np.ones_like(e)
        return np.asarray(w, dtype=np.float64) + 1e-6

    order = ["shockwave_burst", "tangent_lines", "eclipse_ring", "tesseract"]
    for kind in order:
        need = counts.get(kind, 0) - sum(1 for ev in events if ev["type"] == kind)
        w = _weights(OVERLAY_RULES[kind]["energy_pref"])
        tries = 0
        while need > 0 and tries < 400:
            tries += 1
            t0 = float(rng.choices(range(len(w)), weights=w, k=1)[0]) + rng.random()
            if _add(kind, t0, "programado (aleatorio ponderado por energia)"):
                need -= 1

    events.sort(key=lambda ev: ev["start"])

    return {
        "name": f"{song_title or 'Cancion'} - Event Director V12.0 Cyberpunk Cinema (seed {seed})",
        "version": "12.0", "crossfade_frames": 7, "posterize_fps": 0, "camera_mode": "auto", "enable_stage_25d": False, "deep_space_layer": True, "space_containment": 0.60, "ca_strength": 0.0, "grain": 0.025, "lyrics_pos": "Centro", "lyrics_style": "cyberpunk_modular_neon", "lyrics_font": "cyber_modular_block", "lyrics_above_master": True,
        "seed": seed,
        "art_preset": art_preset,
        "optics_mode": "standard",
        "palette": DEFAULT_PALETTES[0],
        "show_tesseract": False,
        "duration_sec": round(duration, 3),
        "bpm": round(bpm, 1),
        "timeline": timeline,
        "events": events,
    }


def event_alpha(events: list, t: float, kinds=None) -> tuple:
    """Devuelve (evento_activo, alpha 0..1 con fundido) para el tiempo t."""
    for ev in events or []:
        if kinds is not None and ev["type"] not in kinds:
            continue
        s, e = float(ev["start"]), float(ev["end"])
        if s <= t < e:
            f = max(0.05, float(ev.get("fade", 0.9)))
            a = min(1.0, (t - s) / f, (e - t) / f)
            return ev, float(max(0.0, min(1.0, a)))
    return None, 0.0


def summarize_schedule(sched: dict) -> str:
    lines = [f"{sched['name']} | {sched['duration_sec']:.1f}s | BPM {sched['bpm']}"]
    lines.append(f"Escenas: {len(sched['timeline'])}")
    for s in sched["timeline"]:
        lines.append(f"  {s['start']:7.2f}-{s['end']:7.2f}  {s['engine']:22s} {s['optics_mode']:13s} {s['palette']:20s} {s['transition']}")
    lines.append(f"Fenomenos: {len(sched['events'])}")
    for ev in sched["events"]:
        lines.append(f"  {ev['start']:7.2f}-{ev['end']:7.2f}  {ev['type']:14s} {ev['reason']}")
    return "\n".join(lines)


def save_schedule(sched: dict, path: str) -> str:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sched, f, indent=2, ensure_ascii=False)
    return path
