# (C) Rebeldía Cósmica | Cosmic Generator V5.0 Pro
# Analizador Musical Multi-Stem (drums, bass, vocals, other) + Envolventes Attack/Release + Fase de Beat

import os
import librosa
import numpy as np


def envelope_follower(signal: np.ndarray, attack: float = 0.55, release: float = 0.12) -> np.ndarray:
    """Suavizador analógico tipo compresor/VCA (ataque rápido, release elástico)."""
    out = np.zeros_like(signal, dtype=np.float32)
    val = 0.0
    for i in range(len(signal)):
        x = float(signal[i])
        if x > val:
            val += (x - val) * attack
        else:
            val += (x - val) * release
        out[i] = val
    return out



def expand_dynamic_range(signal: np.ndarray, gamma: float = 1.45) -> np.ndarray:
    """Expands compressed stem envelopes so quiet verses sit low (0.05-0.20) and drops hit 0.95-1.0."""
    s = np.asarray(signal, dtype=np.float32)
    if len(s) == 0:
        return s
    lo = float(np.percentile(s, 8))
    hi = float(np.percentile(s, 98.5))
    if hi - lo < 1e-5:
        return np.clip(s, 0.0, 1.0)
    norm = np.clip((s - lo) / (hi - lo), 0.0, 1.0)
    return np.power(norm, gamma).astype(np.float32)


def extract_transients(signal: np.ndarray, decay: float = 0.72, gain: float = 2.8) -> np.ndarray:
    """Extracts crisp positive onset transients (kick/snare/vocal attacks) with fast exponential decay."""
    s = np.asarray(signal, dtype=np.float32)
    out = np.zeros_like(s, dtype=np.float32)
    val = 0.0
    for i in range(1, len(s)):
        diff = max(0.0, float(s[i]) - float(s[i - 1])) * gain
        val = max(diff, val * decay)
        out[i] = min(1.0, val)
    return out


def compute_chord_changes(chroma: np.ndarray, total_frames: int) -> np.ndarray:
    """Detects harmonic / chord transitions from chroma flux for optical phase shifts."""
    if chroma is None or chroma.shape[1] < 2:
        return np.zeros(total_frames, dtype=np.float32)
    c_norm = chroma / (np.linalg.norm(chroma, axis=0, keepdims=True) + 1e-6)
    flux = np.zeros(c_norm.shape[1], dtype=np.float32)
    flux[1:] = np.linalg.norm(c_norm[:, 1:] - c_norm[:, :-1], axis=0)
    flux = np.resize(flux, total_frames).astype(np.float32)
    p95 = float(np.percentile(flux, 95)) + 1e-6
    flux = np.clip(flux / p95, 0.0, 1.0)
    return envelope_follower(np.power(flux, 1.5), attack=0.65, release=0.16)


def compute_beat_phase(beat_frames: np.ndarray, total_frames: int) -> tuple:
    phase = np.zeros(total_frames, dtype=np.float32)
    impulses = np.zeros(total_frames, dtype=np.float32)
    if len(beat_frames) < 2:
        return phase, impulses

    bf = np.clip(beat_frames.astype(int), 0, total_frames - 1)
    for idx in range(len(bf) - 1):
        f0, f1 = int(bf[idx]), int(bf[idx + 1])
        impulses[f0] = 1.0
        if f1 > f0:
            phase[f0:f1] = np.linspace(0.0, 1.0, f1 - f0, endpoint=False, dtype=np.float32)
    impulses[int(bf[-1])] = 1.0
    return phase, impulses


def _extract_frequency_bands(y: np.ndarray, sr: int, hop_length: int, total_frames: int) -> dict:
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop_length))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)

    def _band(f_lo, f_hi, attack, release):
        idx = np.where((freqs >= f_lo) & (freqs < f_hi))[0]
        if len(idx) == 0:
            return np.zeros(total_frames, dtype=np.float32)
        raw = np.mean(S[idx, :], axis=0)
        p98 = float(np.percentile(raw, 98)) + 1e-6
        norm = np.clip(raw / p98, 0.0, 1.0)
        norm = np.resize(norm, total_frames).astype(np.float32)
        return envelope_follower(norm, attack=attack, release=release)

    return {
        "sub_kick": _band(20.0, 130.0, attack=0.72, release=0.18),
        "bass_band": _band(40.0, 220.0, attack=0.50, release=0.14),
        "mid_vocal": _band(280.0, 3200.0, attack=0.35, release=0.14),
        "other_band": _band(1400.0, 6500.0, attack=0.32, release=0.12),
        "air_high": _band(6000.0, sr * 0.49, attack=0.55, release=0.20),
    }


def analizar_audio(ruta_audio, fps, duracion=None):
    print(f"--- 1. Deconstruyendo Audio (Motor V5.0): {ruta_audio} ---")

    try:
        y, sr = librosa.load(ruta_audio, duration=duracion)
    except FileNotFoundError:
        print("Error: Archivo no encontrado.")
        return None

    y_harmonic, y_percussive = librosa.effects.hpss(y)
    hop_length = max(1, int(sr / fps))
    total_frames = max(1, int(len(y) / hop_length))

    rms_perc_raw = librosa.feature.rms(y=y_percussive, hop_length=hop_length)[0]
    rms_perc_raw = rms_perc_raw / (np.percentile(rms_perc_raw, 98) + 1e-6)
    rms_perc = envelope_follower(np.clip(np.resize(rms_perc_raw, total_frames), 0.0, 1.0), attack=0.72, release=0.18)

    rms_harm_raw = librosa.feature.rms(y=y_harmonic, hop_length=hop_length)[0]
    rms_harm_raw = rms_harm_raw / (np.percentile(rms_harm_raw, 98) + 1e-6)
    rms_harm = envelope_follower(np.clip(np.resize(rms_harm_raw, total_frames), 0.0, 1.0), attack=0.30, release=0.10)

    cent = librosa.feature.spectral_centroid(y=y, sr=sr, hop_length=hop_length)[0]
    cent = np.log1p(cent)
    cent = (cent - np.min(cent)) / (np.max(cent) - np.min(cent) + 1e-6)
    cent = np.resize(cent, total_frames).astype(np.float32)

    chroma = librosa.feature.chroma_stft(y=y_harmonic, sr=sr, hop_length=hop_length)
    dom_note = np.resize(np.argmax(chroma, axis=0), total_frames)
    global_note = int(np.argmax(np.sum(chroma, axis=1)))

    contrast = librosa.feature.spectral_contrast(y=y, sr=sr, hop_length=hop_length)
    contrast_mean = np.mean(contrast, axis=0)
    contrast_mean = (contrast_mean - np.min(contrast_mean)) / (np.max(contrast_mean) - np.min(contrast_mean) + 1e-6)
    contrast_mean = np.resize(contrast_mean, total_frames).astype(np.float32)

    bands = _extract_frequency_bands(y, sr, hop_length, total_frames)
    cymbals = bands["air_high"]

    tempo_array, beat_frames = librosa.beat.beat_track(y=y_percussive, sr=sr, hop_length=hop_length)
    tempo = float(np.atleast_1d(tempo_array)[0])
    beat_phase, beat_impulses = compute_beat_phase(beat_frames, total_frames)

    rms_global = librosa.feature.rms(y=y, hop_length=hop_length)[0]
    rms_global = rms_global / (np.max(rms_global) + 1e-6)
    umbral_estribillo = np.percentile(rms_global, 80)

    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop_length)
    peaks = librosa.util.peak_pick(onset_env, pre_max=20, post_max=20, pre_avg=20, post_avg=20, delta=1.5, wait=30)

    quantized_cuts = []
    if len(beat_frames) > 0:
        for peak in peaks:
            idx = np.searchsorted(beat_frames, peak)
            if idx == 0:
                quantized_cuts.append(beat_frames[0])
            elif idx == len(beat_frames):
                quantized_cuts.append(beat_frames[-1])
            else:
                left, right = beat_frames[idx - 1], beat_frames[idx]
                quantized_cuts.append(left if (peak - left) < (right - peak) else right)

    base_cuts = []
    if len(beat_frames) > 0:
        base_cuts.append(beat_frames[0])
        current_beat_idx = 0
        while current_beat_idx < len(beat_frames):
            frame_idx = beat_frames[current_beat_idx]
            energia_actual = rms_global[frame_idx] if frame_idx < len(rms_global) else 0
            salto = (4 if tempo < 120 else 8) if energia_actual > umbral_estribillo else 16
            next_beat_idx = current_beat_idx + salto
            if next_beat_idx < len(beat_frames):
                base_cuts.append(beat_frames[next_beat_idx])
            current_beat_idx = next_beat_idx

    all_cuts = sorted(list(set(base_cuts + quantized_cuts)))
    final_cuts = []
    min_frames_between_cuts = max(15, int(fps * 1.5))
    for cut in all_cuts:
        if len(final_cuts) == 0 or (cut - final_cuts[-1]) > min_frames_between_cuts:
            final_cuts.append(cut)

    cut_frames = np.array(final_cuts, dtype=int)
    if len(cut_frames) == 0 or cut_frames[0] != 0:
        cut_frames = np.insert(cut_frames, 0, 0)
    if cut_frames[-1] < total_frames:
        cut_frames = np.append(cut_frames, total_frames)

    cut_energies = []
    for c_idx in range(len(cut_frames) - 1):
        start_f, end_f = int(cut_frames[c_idx]), int(cut_frames[c_idx + 1])
        avg_rms = float(np.mean(rms_global[start_f:end_f])) if end_f > start_f else 0.0
        cut_energies.append(avg_rms)

    if len(cut_energies) > 0 and np.max(cut_energies) > 0:
        cut_energies = np.array(cut_energies) / np.max(cut_energies)
    else:
        cut_energies = np.zeros(max(1, len(cut_frames) - 1))

    # Curvas unificadas V9 con expansion dinamica real + transientes secos
    drums_raw = np.clip(rms_perc * 0.6 + bands["sub_kick"] * 0.4, 0.0, 1.0).astype(np.float32)
    drums_curve = expand_dynamic_range(drums_raw, gamma=1.40)
    bass_curve = expand_dynamic_range(bands["bass_band"], gamma=1.45)
    vocals_curve = expand_dynamic_range(bands["mid_vocal"], gamma=1.35)
    other_curve = expand_dynamic_range(np.clip(bands["other_band"] * 0.65 + rms_harm * 0.35, 0.0, 1.0), gamma=1.35)
    drums_hit = extract_transients(drums_raw, decay=0.70, gain=3.2)
    bass_punch = extract_transients(bands["bass_band"], decay=0.76, gain=2.6)
    vocal_attack = extract_transients(bands["mid_vocal"], decay=0.74, gain=2.5)
    chord_change = compute_chord_changes(chroma, total_frames)

    return {
        "y": y,
        "sr": sr,
        "total_frames": total_frames,
        "duration_sec": float(total_frames) / float(fps),
        "stem_mode": "spectral_4band",
        "drums": drums_curve,
        "bass": bass_curve,
        "vocals": vocals_curve,
        "other": other_curve,
        "drums_hit": drums_hit,
        "bass_punch": bass_punch,
        "vocal_attack": vocal_attack,
        "chord_change": chord_change,
        "drums_hit": drums_hit,
        "bass_punch": bass_punch,
        "vocal_attack": vocal_attack,
        "chord_change": chord_change,
        "rms_perc": drums_curve,
        "rms_harm": other_curve,
        "sub_kick": drums_curve,
        "mid_vocal": vocals_curve,
        "air_high": cymbals,
        "beat_phase": beat_phase,
        "beat_impulses": beat_impulses,
        "cent": cent,
        "dom_note": dom_note,
        "contrast_mean": contrast_mean,
        "cymbals": cymbals,
        "global_note": global_note,
        "tempo": tempo,
        "cut_frames": cut_frames,
        "cut_energies": cut_energies,
    }


def analizar_stems(stem_folder, fps, duracion=None):
    print(f"--- 1. Analizando 4 Stems Reales (Motor V5.0) en: {stem_folder} ---")

    stems_data = {}
    archivos = {
        "drums": "drums.wav",
        "bass": "bass.wav",
        "vocals": "vocals.wav",
        "other": "other.wav",
    }

    try:
        y_bass, sr = librosa.load(os.path.join(stem_folder, archivos["bass"]), duration=duracion)
    except FileNotFoundError:
        print("Error: No se encontraron los archivos de stems.")
        return None

    hop_length = max(1, int(sr / fps))
    total_frames = max(1, int(len(y_bass) / hop_length))

    def extraer_rms(y_s, hop, atk=0.45, rel=0.14):
        rms = librosa.feature.rms(y=y_s, hop_length=hop)[0]
        rms = np.clip(rms / (np.percentile(rms, 98) + 1e-6), 0.0, 1.0)
        return envelope_follower(np.resize(rms, total_frames).astype(np.float32), attack=atk, release=rel)

    def extraer_onsets(y_s, sr_s, hop):
        onset_env = librosa.onset.onset_strength(y=y_s, sr=sr_s, hop_length=hop)
        onset_env = np.clip(onset_env / (np.percentile(onset_env, 98) + 1e-6), 0.0, 1.0)
        return envelope_follower(np.resize(onset_env, total_frames).astype(np.float32), attack=0.78, release=0.20)

    def extraer_centroide(y_s, sr_s, hop):
        cent = librosa.feature.spectral_centroid(y=y_s, sr=sr_s, hop_length=hop)[0]
        cent = np.log1p(cent)
        cent = (cent - np.min(cent)) / (np.max(cent) - np.min(cent) + 1e-6)
        return np.resize(cent, total_frames).astype(np.float32)

    stems_data["bass_rms"] = extraer_rms(y_bass, hop_length, atk=0.52, rel=0.14)
    y_drums, _ = librosa.load(os.path.join(stem_folder, archivos["drums"]), sr=sr, duration=duracion)
    stems_data["drums_onsets"] = extraer_onsets(y_drums, sr, hop_length)
    stems_data["drums_rms"] = extraer_rms(y_drums, hop_length, atk=0.78, rel=0.18)

    y_vocals, _ = librosa.load(os.path.join(stem_folder, archivos["vocals"]), sr=sr, duration=duracion)
    stems_data["vocals_rms"] = extraer_rms(y_vocals, hop_length, atk=0.38, rel=0.12)

    y_other, _ = librosa.load(os.path.join(stem_folder, archivos["other"]), sr=sr, duration=duracion)
    stems_data["other_rms"] = extraer_rms(y_other, hop_length, atk=0.30, rel=0.12)
    stems_data["other_cent"] = extraer_centroide(y_other, sr, hop_length)

    y_mix = y_bass + y_drums + y_vocals + y_other
    y_mix = y_mix / (np.max(np.abs(y_mix)) + 1e-6)

    chroma_mix = librosa.feature.chroma_stft(y=y_other + y_vocals, sr=sr, hop_length=hop_length)
    dom_note = np.resize(np.argmax(chroma_mix, axis=0), total_frames)
    global_note = int(np.argmax(np.sum(chroma_mix, axis=1)))

    tempo_array, beat_frames = librosa.beat.beat_track(y=y_drums, sr=sr, hop_length=hop_length)
    tempo = float(np.atleast_1d(tempo_array)[0])
    beat_phase, beat_impulses = compute_beat_phase(beat_frames, total_frames)

    rms_global = librosa.feature.rms(y=y_mix, hop_length=hop_length)[0]
    rms_global = rms_global / (np.max(rms_global) + 1e-6)
    umbral_estribillo = np.percentile(rms_global, 80)

    onset_env = librosa.onset.onset_strength(y=y_mix, sr=sr, hop_length=hop_length)
    peaks = librosa.util.peak_pick(onset_env, pre_max=20, post_max=20, pre_avg=20, post_avg=20, delta=1.5, wait=30)

    quantized_cuts = []
    if len(beat_frames) > 0:
        for peak in peaks:
            idx = np.searchsorted(beat_frames, peak)
            if idx == 0:
                quantized_cuts.append(beat_frames[0])
            elif idx == len(beat_frames):
                quantized_cuts.append(beat_frames[-1])
            else:
                left, right = beat_frames[idx - 1], beat_frames[idx]
                quantized_cuts.append(left if (peak - left) < (right - peak) else right)

    base_cuts = []
    if len(beat_frames) > 0:
        base_cuts.append(beat_frames[0])
        current_beat_idx = 0
        while current_beat_idx < len(beat_frames):
            frame_idx = beat_frames[current_beat_idx]
            energia_actual = rms_global[frame_idx] if frame_idx < len(rms_global) else 0
            salto = (4 if tempo < 120 else 8) if energia_actual > umbral_estribillo else 16
            next_beat_idx = current_beat_idx + salto
            if next_beat_idx < len(beat_frames):
                base_cuts.append(beat_frames[next_beat_idx])
            current_beat_idx = next_beat_idx

    all_cuts = sorted(list(set(base_cuts + quantized_cuts)))
    final_cuts = []
    min_frames_between_cuts = max(15, int(fps * 1.5))
    for cut in all_cuts:
        if len(final_cuts) == 0 or (cut - final_cuts[-1]) > min_frames_between_cuts:
            final_cuts.append(cut)

    cut_frames = np.array(final_cuts, dtype=int)
    if len(cut_frames) == 0 or cut_frames[0] != 0:
        cut_frames = np.insert(cut_frames, 0, 0)
    if cut_frames[-1] < total_frames:
        cut_frames = np.append(cut_frames, total_frames)

    cut_energies = []
    for c_idx in range(len(cut_frames) - 1):
        start_f, end_f = int(cut_frames[c_idx]), int(cut_frames[c_idx + 1])
        avg_rms = float(np.mean(rms_global[start_f:end_f])) if end_f > start_f else 0.0
        cut_energies.append(avg_rms)

    if len(cut_energies) > 0 and np.max(cut_energies) > 0:
        cut_energies = np.array(cut_energies) / np.max(cut_energies)
    else:
        cut_energies = np.zeros(max(1, len(cut_frames) - 1))

    # Curvas maestras 4-stems V9 con expansion dinamica real + transientes secos
    drums_raw = np.clip(stems_data["drums_onsets"] * 0.65 + stems_data["drums_rms"] * 0.35, 0.0, 1.0).astype(np.float32)
    drums_curve = expand_dynamic_range(drums_raw, gamma=1.40)
    bass_curve = expand_dynamic_range(stems_data["bass_rms"], gamma=1.45)
    vocals_curve = expand_dynamic_range(stems_data["vocals_rms"], gamma=1.35)
    other_curve = expand_dynamic_range(np.clip(stems_data["other_rms"] * 0.70 + stems_data["other_cent"] * 0.30, 0.0, 1.0), gamma=1.35)
    drums_hit = extract_transients(stems_data["drums_onsets"], decay=0.68, gain=3.4)
    bass_punch = extract_transients(stems_data["bass_rms"], decay=0.76, gain=2.6)
    vocal_attack = extract_transients(stems_data["vocals_rms"], decay=0.74, gain=2.5)
    chord_change = compute_chord_changes(chroma_mix, total_frames)

    # V3.2 Neural/DSP Sub-Band Percussion (Kick/Snare/Hi-Hat) + Vocal Pitch f0 + Optional 6-stem (guitar/piano) + PCA Manifold
    from core.neural_manifold import separate_drum_subbands, extract_vocal_f0_norm, enrich_audio_data_with_ml
    sub_drums = separate_drum_subbands(y_drums, sr, hop_length, total_frames)
    vocal_f0 = extract_vocal_f0_norm(y_vocals, sr, hop_length, total_frames)

    guitar_curve = None
    piano_curve = None
    stem_mode_lbl = "demucs_4stems"
    g_path = os.path.join(stem_folder, "guitar.wav")
    p_path = os.path.join(stem_folder, "piano.wav")
    if os.path.exists(g_path) and os.path.exists(p_path):
        y_guit, _ = librosa.load(g_path, sr=sr, duration=duracion)
        y_pian, _ = librosa.load(p_path, sr=sr, duration=duracion)
        guitar_curve = expand_dynamic_range(extraer_rms(y_guit, hop_length, atk=0.35, rel=0.14), gamma=1.35)
        piano_curve = expand_dynamic_range(extraer_rms(y_pian, hop_length, atk=0.32, rel=0.12), gamma=1.35)
        stem_mode_lbl = "demucs_6stems"

    res_dict = {
        "y": y_mix,
        "sr": sr,
        "total_frames": total_frames,
        "duration_sec": float(total_frames) / float(fps),
        "stem_mode": stem_mode_lbl,
        "stem_folder": stem_folder,
        "vocals_wav": os.path.join(stem_folder, archivos["vocals"]),
        "drums": drums_curve,
        "bass": bass_curve,
        "vocals": vocals_curve,
        "other": other_curve,
        "drums_hit": drums_hit,
        "bass_punch": bass_punch,
        "vocal_attack": vocal_attack,
        "chord_change": chord_change,
        "rms_perc": drums_curve,
        "rms_harm": other_curve,
        "sub_kick": drums_curve,
        "mid_vocal": vocals_curve,
        "air_high": stems_data["other_cent"],
        "beat_phase": beat_phase,
        "beat_impulses": beat_impulses,
        "cent": stems_data["other_cent"],
        "dom_note": dom_note,
        "contrast_mean": bass_curve,
        "cymbals": stems_data["other_cent"],
        "stems": stems_data,
        "global_note": global_note,
        "tempo": tempo,
        "cut_frames": cut_frames,
        "cut_energies": cut_energies,
        "kick_env": sub_drums["kick_env"],
        "kick_hit": sub_drums["kick_hit"],
        "snare_env": sub_drums["snare_env"],
        "snare_hit": sub_drums["snare_hit"],
        "hihat_shimmer": sub_drums["hihat_shimmer"],
        "vocal_f0": vocal_f0,
        "guitar": guitar_curve,
        "piano": piano_curve,
    }
    return enrich_audio_data_with_ml(res_dict, fps=fps)


def _audio_cache_path(key_source: str, fps: int, duracion, tag: str) -> str:
    import hashlib
    stat_sig = ""
    if key_source and os.path.exists(key_source):
        if os.path.isdir(key_source):
            for fn in sorted(os.listdir(key_source)):
                fp = os.path.join(key_source, fn)
                if os.path.isfile(fp):
                    st = os.stat(fp)
                    stat_sig += f"{fn}:{st.st_size}:{int(st.st_mtime)};"
        else:
            st = os.stat(key_source)
            stat_sig = f"{os.path.basename(key_source)}:{st.st_size}:{int(st.st_mtime)}"
    h = hashlib.md5(f"{tag}|{fps}|{duracion}|{stat_sig}".encode("utf-8")).hexdigest()[:16]
    cdir = os.path.join("STEMS", ".cache")
    os.makedirs(cdir, exist_ok=True)
    return os.path.join(cdir, f"audio_curves_{h}.npz")


def _load_audio_cache(cpath: str):
    if not os.path.exists(cpath):
        return None
    try:
        z = np.load(cpath, allow_pickle=True)
        out = {}
        for k in z.files:
            val = z[k]
            if k == "__meta_json__":
                import json as _json
                out.update(_json.loads(str(val.item())))
            else:
                out[k] = val
        return out
    except Exception:
        return None


def _save_audio_cache(cpath: str, data: dict):
    try:
        import json as _json
        arrays = {}
        meta = {}
        for k, v in data.items():
            if k == "stems":
                continue
            if isinstance(v, np.ndarray):
                arrays[k] = v
            elif isinstance(v, (int, float, str, bool)):
                meta[k] = v
        arrays["__meta_json__"] = np.array(_json.dumps(meta))
        np.savez_compressed(cpath, **arrays)
    except Exception:
        pass


def analizar_audio_v5(ruta_audio: str, fps: int, duracion=None, auto_stems: bool = True, stems_root: str = "STEMS", stem_folder: str = None):
    """
    Punto de entrada unificado V5/V2:
    Usa cache instantaneo .npz en STEMS/.cache/ para evitar re-analizar librosa en previews,
    Reels, Canvas o renders por bloques.
    """
    cpath = _audio_cache_path(stem_folder or ruta_audio, fps, duracion, "v11_ml_stems" if auto_stems else "v11_ml_mix")
    cached = _load_audio_cache(cpath)
    if cached is not None:
        print(f"[AudioCache] Curvas cargadas al instante desde {cpath}")
        return cached

    if stem_folder and os.path.isdir(stem_folder):
        data = analizar_stems(stem_folder, fps, duracion=duracion)
        if data:
            _save_audio_cache(cpath, data)
            return data

    if auto_stems and ruta_audio and os.path.exists(ruta_audio):
        from audio.stems_manager import ensure_stems
        res = ensure_stems(ruta_audio, stems_root=stems_root, allow_dsp_fallback=True)
        if res.get("ok") and res.get("folder"):
            data = analizar_stems(res["folder"], fps, duracion=duracion)
            if data:
                data["stem_method"] = res.get("method", "cache")
                _save_audio_cache(cpath, data)
                return data

    data = analizar_audio(ruta_audio, fps, duracion=duracion)
    if data:
        _save_audio_cache(cpath, data)
    return data
