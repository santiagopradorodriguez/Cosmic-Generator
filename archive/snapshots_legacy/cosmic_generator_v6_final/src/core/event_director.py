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
    # Optics Lab v6.2 (mundos acoplados con optica fisica real)
    "OPTICS_OIL_SLICK":     {"family": "optics_lab", "energy": (0.15, 0.85), "optics": ["native"], "weight": 1.6},
    "OPTICS_CAUSTICS":      {"family": "optics_lab", "energy": (0.40, 1.00), "optics": ["native"], "weight": 1.6},
    "OPTICS_QUANTUM_KERR":  {"family": "optics_lab", "energy": (0.00, 0.60), "optics": ["native"], "weight": 1.4},
    # Ecosistemas acoplados V6
    "COUPLED_OIL_SLICK":    {"family": "coupled", "energy": (0.20, 0.90), "optics": ["thin_film"], "weight": 1.1},
    "COUPLED_CAUSTICS":     {"family": "coupled", "energy": (0.30, 1.00), "optics": ["caustics"], "weight": 1.1},
    # Reaccion-difusion y fluidos (seleccion visualmente limpia)
    "KS":    {"family": "fire",     "energy": (0.45, 1.00), "optics": ["curated", "standard", "thin_film"], "weight": 1.0},
    "LENIA": {"family": "life",     "energy": (0.10, 0.70), "optics": ["curated", "thin_film"], "weight": 1.0},
    "WAVE":  {"family": "wave",     "energy": (0.00, 0.65), "optics": ["caustics", "thin_film", "curated"], "weight": 1.1},
    "LBM":   {"family": "fluid",    "energy": (0.20, 0.85), "optics": ["standard", "thin_film"], "weight": 0.9},
    # Caos, fractales y geometria
    "CLIFFORD":     {"family": "chaos",    "energy": (0.30, 1.00), "optics": ["standard"], "weight": 1.0},
    "CHAOS":        {"family": "chaos",    "energy": (0.40, 1.00), "optics": ["standard"], "weight": 0.9},
    "IFS":          {"family": "fractal",  "energy": (0.20, 0.90), "optics": ["standard"], "weight": 1.0},
    "CPPN":         {"family": "neural",   "energy": (0.20, 0.90), "optics": ["curated", "thin_film"], "weight": 0.9},
    "MOIRE_TUNNEL": {"family": "tunnel",   "energy": (0.50, 1.00), "optics": ["standard"], "weight": 0.8},
    "RELATIVITY":   {"family": "blackhole", "energy": (0.65, 1.00), "optics": ["standard"], "weight": 0.5, "max_uses": 1},
}

DEFAULT_PALETTES = [
    "obsidian_magenta", "electric_cobalt", "liquid_oil_70s", "amber_phosphor",
    "acid_emerald", "crimson_eclipse", "rust_turquoise_zine", "mercury_monochrome",
]
OPTICS_LAB_PALETTES = ["chica_lunar_oil", "acid_liquid_60s", "quantum_obsidian", "solar_amber"]
CMAPS = ["magma", "inferno", "twilight", "plasma", "viridis", "ocean", "cool", "hot"]
TRANSITIONS = ["cross_dissolve", "palette_morph", "glitch_warp", "beat_flash", "cross_dissolve", "palette_morph"]

# Fenomenos superpuestos: estilo de dibujo en CinemaPostFX y reglas de aparicion
OVERLAY_RULES = {
    "eclipse":       {"style_act": 0, "max": 3, "dur": (4.0, 7.0), "min_gap_same": 45.0, "energy_pref": "high_bass"},
    "tangent_lines": {"style_act": 1, "max": 3, "dur": (5.0, 8.0), "min_gap_same": 35.0, "energy_pref": "vocal"},
    "eclipse_ring":  {"style_act": 2, "max": 2, "dur": (4.0, 6.0), "min_gap_same": 60.0, "energy_pref": "high"},
    "tesseract":     {"style_act": 2, "max": 2, "dur": (4.0, 6.0), "min_gap_same": 60.0, "energy_pref": "climax"},
    "sprite":        {"style_act": -1, "max": 3, "dur": (6.0, 9.0), "min_gap_same": 50.0, "energy_pref": "vocal"},
}

DEFAULT_KEYWORD_TRIGGERS = {
    "tangente": "tangent_lines",
    "tangentes": "tangent_lines",
    "lunar": "sprite",
    "curve": "eclipse_ring",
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
                min_len: float = 7.0, max_len: float = 16.0, anchor_times=None) -> list:
    """Corta la cancion en escenas en los picos de novedad de energia, alineados al compas."""
    e = _smooth(curves["energy"], 2)
    sec = len(e)
    novelty = np.zeros(sec, dtype=np.float32)
    w = 4
    for i in range(w, sec - w):
        novelty[i] = abs(float(e[i:i + w].mean()) - float(e[i - w:i].mean()))
    if anchor_times:
        for at in anchor_times:
            ai = int(round(at))
            if 0 <= ai < sec:
                novelty[ai] += 0.25

    bar = 4.0 * 60.0 / max(60.0, min(200.0, bpm or 120.0))
    cuts = [0.0]
    t = 0.0
    while t < duration - min_len:
        lo_t, hi_t = t + min_len, min(t + max_len, duration)
        if hi_t >= duration - min_len * 0.6:
            break
        cand = np.arange(int(np.ceil(lo_t)), int(np.floor(hi_t)) + 1)
        cand = cand[cand < sec]
        if len(cand) == 0:
            break
        scores = novelty[cand] + np.array([rng.random() * 0.02 for _ in cand])
        best = float(cand[int(np.argmax(scores))])
        best = round(best / bar) * bar  # alinear a compas
        best = min(max(best, lo_t), hi_t)
        cuts.append(round(best, 3))
        t = best
    cuts.append(round(duration, 3))
    return cuts


def _pick_engine(energy: float, history: list, use_count: dict, rng: random.Random,
                 allowed: list) -> str:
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
        cands.append((eng, info["weight"] * fit * rarity))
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
    sprite_appearances: int = 3,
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
    for idx in range(len(cuts) - 1):
        s0, s1 = cuts[idx], cuts[idx + 1]
        e_mean = float(curves["energy"][int(s0):max(int(s0) + 1, int(s1))].mean())
        eng = _pick_engine(e_mean, history, use_count, rng, allowed)
        history.append(eng)
        use_count[eng] = use_count.get(eng, 0) + 1
        info = ENGINE_CATALOG[eng]
        optics = rng.choice(info["optics"])
        if info["family"] == "optics_lab":
            palette = lab_pal_cycle[idx % len(lab_pal_cycle)]
        else:
            palette = pal_cycle[idx % len(pal_cycle)]
        act = 0 if e_mean < 0.38 else (1 if e_mean < 0.68 else 2)
        trans = rng.choice([t for t in TRANSITIONS if t != last_trans])
        last_trans = trans
        timeline.append({
            "start": round(s0, 3),
            "end": round(s1, 3),
            "engine": eng,
            "family": info["family"],
            "optics_mode": "standard" if optics == "native" else optics,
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
    min_gap_any = 6.0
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
        if t1 - t0 < 2.5 or not _free(t0, t1, kind):
            return False
        events.append({
            "type": kind,
            "start": round(t0, 3),
            "end": round(t1, 3),
            "fade": 0.9,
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

    order = ["sprite", "tesseract", "eclipse", "eclipse_ring", "tangent_lines"]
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
        "name": f"{song_title or 'Cancion'} - Event Director V6.2 (seed {seed})",
        "version": "6.2",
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
