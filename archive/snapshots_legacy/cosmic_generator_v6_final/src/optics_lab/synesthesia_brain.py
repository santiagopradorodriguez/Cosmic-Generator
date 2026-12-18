# (C) Rebeldía Cósmica | Cosmic Optics Lab
# Cerebro Sinestésico Autónomo:
# Escucha cualquier canción, extrae 4 bandas/stems (drums, bass, vocals, other) + curva de tensión macro,
# y decide automáticamente el Mundo Físico Acoplado, la paleta óptica y la trayectoria de bifurcación.

import os
import numpy as np


def envelope_follower(sig: np.ndarray, attack: float = 0.6, release: float = 0.14) -> np.ndarray:
    out = np.zeros_like(sig, dtype=np.float32)
    val = 0.0
    for i in range(len(sig)):
        x = float(sig[i])
        val += (x - val) * (attack if x > val else release)
        out[i] = val
    return out


def synthesize_demo_score(duration_sec: float = 15.0, fps: int = 24) -> dict:
    """Envolventes sintéticas musicales (con build-up y drop a la mitad) para pruebas sin archivo de audio."""
    n = max(1, int(duration_sec * fps))
    t = np.linspace(0.0, duration_sec, n, dtype=np.float32)
    bpm = 127.0
    beat_phase = ((t * bpm / 60.0) % 1.0).astype(np.float32)
    # Tensión sube suavemente y rompe en drop a la mitad del clip
    tension = np.clip(0.18 + 0.35 * (t / max(duration_sec, 1.0)) + 0.45 * (t > duration_sec * 0.45), 0.0, 1.0).astype(np.float32)
    drums = (np.power(np.maximum(0.0, 1.0 - beat_phase * 3.8), 1.6) * (0.45 + 0.55 * tension)).astype(np.float32)
    bass = np.clip(0.25 + 0.55 * tension + 0.20 * np.sin(t * 2.1) ** 2, 0.0, 1.0).astype(np.float32)
    vocals = np.clip(0.20 + 0.65 * (np.sin(t * 0.85) ** 2) * (0.5 + 0.5 * tension), 0.0, 1.0).astype(np.float32)
    other = np.clip(0.30 + 0.50 * (np.cos(t * 0.55) ** 2), 0.0, 1.0).astype(np.float32)
    return {
        "total_frames": n,
        "duration_sec": float(duration_sec),
        "bpm": bpm,
        "drums": drums,
        "bass": bass,
        "vocals": vocals,
        "other": other,
        "tension": tension,
        "recommended_world": "oil_slick_lbm_gs",
        "recommended_palette": "chica_lunar_oil",
        "reason": "Modo sintético de laboratorio",
    }


def analyze_song_synesthesia(audio_path: str, fps: int = 24, stem_folder: str = None) -> dict:
    """
    Analiza la canción completa y construye la partitura sinestésica:
    - Si existen stems Demucs (`drums.wav`, `bass.wav`, `vocals.wav`, `other.wav`), los usa directo.
    - Si no, separa 4 bandas espectrales + HPSS con envolventes analógicas.
    - Calcula `tension` macro-estructural (media móvil lenta de 4 segundos) para navegar bifurcaciones.
    - Elige automáticamente el Mundo Físico Acoplado + Paleta Óptica ideal para esa canción.
    """
    if not audio_path or not os.path.exists(audio_path):
        return synthesize_demo_score(15.0, fps)

    import librosa

    y, sr = librosa.load(audio_path, sr=22050, mono=True)
    hop = max(1, int(sr / fps))
    total_frames = max(1, int(len(y) / hop))

    def _rms_env(sig, atk, rel):
        r = librosa.feature.rms(y=sig, hop_length=hop)[0]
        p98 = float(np.percentile(r, 98)) + 1e-6
        r = np.clip(np.resize(r / p98, total_frames), 0.0, 1.0).astype(np.float32)
        return envelope_follower(r, attack=atk, release=rel)

    # 1. Usar stems Demucs si existen en caché
    used_stems = False
    if stem_folder is None:
        base = os.path.splitext(os.path.basename(audio_path))[0]
        cand = os.path.join("STEMS", "htdemucs", base)
        if os.path.isdir(cand):
            stem_folder = cand

    if stem_folder and all(os.path.exists(os.path.join(stem_folder, f"{s}.wav")) for s in ("drums", "bass", "vocals", "other")):
        y_dr, _ = librosa.load(os.path.join(stem_folder, "drums.wav"), sr=sr, mono=True)
        y_ba, _ = librosa.load(os.path.join(stem_folder, "bass.wav"), sr=sr, mono=True)
        y_vo, _ = librosa.load(os.path.join(stem_folder, "vocals.wav"), sr=sr, mono=True)
        y_ot, _ = librosa.load(os.path.join(stem_folder, "other.wav"), sr=sr, mono=True)

        on_dr = librosa.onset.onset_strength(y=y_dr, sr=sr, hop_length=hop)
        on_dr = np.clip(np.resize(on_dr / (np.percentile(on_dr, 98) + 1e-6), total_frames), 0.0, 1.0).astype(np.float32)
        drums = np.clip(envelope_follower(on_dr, 0.78, 0.18) * 0.65 + _rms_env(y_dr, 0.72, 0.18) * 0.35, 0.0, 1.0)
        bass = _rms_env(y_ba, 0.50, 0.14)
        vocals = _rms_env(y_vo, 0.38, 0.12)
        other = _rms_env(y_ot, 0.30, 0.12)
        used_stems = True
    else:
        y_harm, y_perc = librosa.effects.hpss(y)
        S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
        freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)

        def _band(f0, f1, atk, rel):
            idx = np.where((freqs >= f0) & (freqs < f1))[0]
            raw = np.mean(S[idx, :], axis=0) if len(idx) else np.zeros(total_frames)
            norm = np.clip(np.resize(raw / (np.percentile(raw, 98) + 1e-6), total_frames), 0.0, 1.0).astype(np.float32)
            return envelope_follower(norm, attack=atk, release=rel)

        drums = np.clip(_rms_env(y_perc, 0.75, 0.18) * 0.6 + _band(25, 130, 0.72, 0.18) * 0.4, 0.0, 1.0)
        bass = _band(35, 220, 0.50, 0.14)
        vocals = _band(280, 3200, 0.38, 0.12)
        other = np.clip(_band(1500, 7500, 0.30, 0.12) * 0.6 + _rms_env(y_harm, 0.28, 0.10) * 0.4, 0.0, 1.0)

    # 2. Curva macro de tensión (ventana suave de ~3.5 segundos para navegar diagramas de fase)
    rms_all = _rms_env(y, 0.25, 0.08)
    win = max(5, int(fps * 3.5))
    kernel = np.ones(win, dtype=np.float32) / float(win)
    tension = np.convolve(rms_all, kernel, mode="same")
    t_lo, t_hi = float(np.percentile(tension, 8)), float(np.percentile(tension, 96))
    tension = np.clip((tension - t_lo) / (t_hi - t_lo + 1e-6), 0.0, 1.0).astype(np.float32)

    # 3. Huella acústica global -> Elección autónoma de Mundo Acoplado y Paleta
    tempo_arr, _ = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop)
    bpm = float(np.atleast_1d(tempo_arr)[0])
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr, hop_length=hop)))
    perc_ratio = float(np.mean(drums) / (np.mean(other) + 1e-4))

    if perc_ratio > 1.15 and bpm >= 118:
        world = "caustics_wave_clifford"
        palette = "acid_liquid_60s" if centroid > 2200 else "chica_lunar_oil"
        reason = f"Alta pegada rítmica ({bpm:.0f} BPM) -> Cáusticas Refractivas + Clifford"
    elif centroid < 1950 or bpm < 105:
        world = "quantum_kerr_gpe"
        palette = "quantum_obsidian"
        reason = f"Atmósfera profunda/espacial ({bpm:.0f} BPM, centroide {centroid:.0f} Hz) -> Óptica Cuántica GPE + Lente Kerr"
    else:
        world = "oil_slick_lbm_gs"
        palette = "chica_lunar_oil"
        reason = f"Balance groove/armonía ({bpm:.0f} BPM) -> Proyección Líquida Thin-Film (LBM + Gray-Scott)"

    return {
        "total_frames": total_frames,
        "duration_sec": float(total_frames) / float(fps),
        "bpm": round(bpm, 1),
        "used_demucs_stems": used_stems,
        "drums": drums,
        "bass": bass,
        "vocals": vocals,
        "other": other,
        "tension": tension,
        "recommended_world": world,
        "recommended_palette": palette,
        "reason": reason,
    }
