# (C) Cosmic Generator V5.2 Pro
# Analizador Musical Multi-Stem (drums, bass, vocals, other) + Sub-Bandas de Instrumentos + Anticipacion/Groove

import math
import os
import librosa
import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from scipy.signal import butter, sosfiltfilt


def _fit_frames(arr: np.ndarray, total_frames: int, default: float = 0.0) -> np.ndarray:
    """Safely aligns any 1D array to `total_frames` via edge-padding/slicing (zero wraparound artifacts)."""
    n = max(1, int(total_frames))
    if arr is None:
        return np.full(n, float(default), dtype=np.float32)
    a = np.nan_to_num(np.asarray(arr, dtype=np.float32).ravel(), nan=default, posinf=1.0, neginf=0.0)
    if len(a) == 0:
        return np.full(n, float(default), dtype=np.float32)
    if len(a) < n:
        return np.pad(a, (0, n - len(a)), mode="edge").astype(np.float32)
    return a[:n].astype(np.float32)


def envelope_follower(signal: np.ndarray, attack: float = 0.55, release: float = 0.12) -> np.ndarray:
    """Suavizador analogico tipo compresor/VCA (ataque rapido, release elastico)."""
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
    flux = _fit_frames(flux, total_frames, 0.0)
    p95 = float(np.percentile(flux, 95)) + 1e-6
    flux = np.clip(flux / p95, 0.0, 1.0)
    return envelope_follower(np.power(flux, 1.5), attack=0.65, release=0.16)


def compute_beat_phase(beat_frames: np.ndarray, total_frames: int) -> tuple:
    """Computes continuous beat phase in [0..1) and beat impulses, cleanly extrapolating lead-in and tail."""
    phase = np.zeros(total_frames, dtype=np.float32)
    impulses = np.zeros(total_frames, dtype=np.float32)
    if beat_frames is None or len(beat_frames) < 2:
        return phase, impulses

    bf = np.unique(np.clip(np.asarray(beat_frames, dtype=int), 0, total_frames - 1))
    if len(bf) < 2:
        return phase, impulses

    diffs = np.diff(bf)
    med_ibi = max(1.0, float(np.median(diffs)))

    # Extrapolate smooth phase before first detected beat
    first_b = int(bf[0])
    if first_b > 0:
        idx_pre = np.arange(0, first_b, dtype=np.float32)
        phase[:first_b] = np.mod((idx_pre - float(first_b)) / med_ibi, 1.0).astype(np.float32)

    for idx in range(len(bf) - 1):
        f0, f1 = int(bf[idx]), int(bf[idx + 1])
        impulses[f0] = 1.0
        if f1 > f0:
            phase[f0:f1] = np.linspace(0.0, 1.0, f1 - f0, endpoint=False, dtype=np.float32)

    last_b = int(bf[-1])
    impulses[last_b] = 1.0
    if last_b < total_frames - 1:
        idx_post = np.arange(last_b, total_frames, dtype=np.float32)
        phase[last_b:] = np.mod((idx_post - float(last_b)) / med_ibi, 1.0).astype(np.float32)

    return phase, impulses


def compute_bar_phase_and_downbeats(
    beat_frames: np.ndarray,
    accent_curve: np.ndarray,
    total_frames: int,
) -> tuple:
    """
    Aligns a 4-beat musical bar phase (`bar_phase` in [0..1)) and `downbeat_impulses`
    to the periodic downbeat phase (0..3) with strongest kick+bass accent.
    """
    bar_phase = np.zeros(total_frames, dtype=np.float32)
    downbeats = np.zeros(total_frames, dtype=np.float32)
    if beat_frames is None or len(beat_frames) < 4:
        return bar_phase, downbeats

    bf = np.unique(np.clip(np.asarray(beat_frames, dtype=int), 0, total_frames - 1))
    if len(bf) < 4:
        return bar_phase, downbeats

    acc = _fit_frames(accent_curve, total_frames, 0.0)
    phase_scores = []
    for ph in range(4):
        cand = bf[ph::4]
        if len(cand) == 0:
            phase_scores.append(-1.0)
            continue
        vals = [float(np.max(acc[max(0, int(c) - 1):min(total_frames, int(c) + 2)])) for c in cand]
        phase_scores.append(float(np.mean(vals)))
    best_ph = int(np.argmax(phase_scores))
    db = bf[best_ph::4]
    if len(db) == 0:
        return bar_phase, downbeats

    med_bar = max(4.0, float(np.median(np.diff(db))) if len(db) >= 2 else float(np.median(np.diff(bf)) * 4.0))
    first_d = int(db[0])
    if first_d > 0:
        idx_pre = np.arange(0, first_d, dtype=np.float32)
        bar_phase[:first_d] = np.mod((idx_pre - float(first_d)) / med_bar, 1.0).astype(np.float32)

    for idx in range(len(db) - 1):
        f0, f1 = int(db[idx]), int(db[idx + 1])
        downbeats[f0] = 1.0
        if f1 > f0:
            bar_phase[f0:f1] = np.linspace(0.0, 1.0, f1 - f0, endpoint=False, dtype=np.float32)

    last_d = int(db[-1])
    downbeats[last_d] = 1.0
    if last_d < total_frames - 1:
        idx_post = np.arange(last_d, total_frames, dtype=np.float32)
        bar_phase[last_d:] = np.mod((idx_post - float(last_d)) / med_bar, 1.0).astype(np.float32)

    return bar_phase, downbeats


def _frame_rms_fast(y: np.ndarray, hop_length: int, total_frames: int) -> np.ndarray:
    """Fast vectorized per-frame RMS normalized by 98.5th percentile."""
    if y is None or len(y) == 0 or total_frames <= 0:
        return np.zeros(max(1, total_frames), dtype=np.float32)
    win = max(hop_length * 2, 256)
    y_f = np.nan_to_num(np.asarray(y, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
    cs = np.concatenate([[0.0], np.cumsum(y_f.astype(np.float64) ** 2)])
    n_y = len(y_f)
    starts = np.clip(np.arange(total_frames) * hop_length, 0, max(0, n_y - 1))
    ends = np.clip(starts + win, 1, n_y)
    rms = np.sqrt(np.maximum(0.0, (cs[ends] - cs[starts]) / np.maximum(1.0, ends - starts))).astype(np.float32)
    p98 = float(np.percentile(rms, 98.5)) + 1e-6
    return np.clip(rms / p98, 0.0, 1.0).astype(np.float32)


def extract_bass_subbands(y_bass: np.ndarray, sr: int, hop_length: int, total_frames: int) -> dict:
    """
    Separates bass into physical low-end sub-channels:
      - sub_bass (20-85 Hz): deep sub pressure & gravity well envelope
      - sub_bass_punch (20-85 Hz): crisp low-end attack transient
      - mid_bass_groove (85-280 Hz): melodic bassline & rhythmic groove pocket
    """
    z = np.zeros(max(1, total_frames), dtype=np.float32)
    if y_bass is None or len(y_bass) < 64 or sr <= 0:
        return {"sub_bass": z.copy(), "sub_bass_punch": z.copy(), "mid_bass_groove": z.copy()}

    nyq = 0.5 * float(sr)
    yf = np.asarray(y_bass, dtype=np.float32)

    sub_hi = min(0.92, max(0.002, 85.0 / nyq))
    sos_sub = butter(4, sub_hi, btype="low", output="sos")
    y_sub = sosfiltfilt(sos_sub, yf)

    mid_lo = min(0.85, max(0.003, 85.0 / nyq))
    mid_hi = max(mid_lo + 0.01, min(0.95, 280.0 / nyq))
    sos_mid = butter(4, [mid_lo, mid_hi], btype="band", output="sos")
    y_mid = sosfiltfilt(sos_mid, yf)

    sub_raw = _frame_rms_fast(y_sub, hop_length, total_frames)
    mid_raw = _frame_rms_fast(y_mid, hop_length, total_frames)

    sub_bass = expand_dynamic_range(envelope_follower(sub_raw, attack=0.62, release=0.16), gamma=1.35)
    sub_bass_punch = extract_transients(sub_raw, decay=0.72, gain=3.0)
    mid_bass_groove = expand_dynamic_range(envelope_follower(mid_raw, attack=0.45, release=0.13), gamma=1.30)

    return {
        "sub_bass": sub_bass.astype(np.float32),
        "sub_bass_punch": sub_bass_punch.astype(np.float32),
        "mid_bass_groove": mid_bass_groove.astype(np.float32),
    }


def extract_percussion_subbands(y_drums: np.ndarray, sr: int, hop_length: int, total_frames: int) -> dict:
    """
    Separates drum/percussive signal into orthogonal kick / snare / hi-hat / cymbal crash channels.
    Builds on `separate_drum_subbands` and adds kick-gated snare crispness, `hihat_hit`, and `cymbal_crash`.
    """
    from core.neural_manifold import separate_drum_subbands

    base = separate_drum_subbands(y_drums, sr, hop_length, total_frames)
    z = np.zeros(max(1, total_frames), dtype=np.float32)
    if y_drums is None or len(y_drums) < 64 or sr <= 0:
        return {**base, "hihat_hit": z.copy(), "cymbal_crash": z.copy()}

    nyq = 0.5 * float(sr)
    yf = np.asarray(y_drums, dtype=np.float32)

    # Crisp hi-hat transient band (> 5500 Hz)
    hh_cut = min(0.92, max(0.25, 5500.0 / nyq))
    sos_hh = butter(4, hh_cut, btype="high", output="sos")
    y_hh = sosfiltfilt(sos_hh, yf)
    hh_raw = _frame_rms_fast(y_hh, hop_length, total_frames)
    hihat_hit = extract_transients(hh_raw, decay=0.52, gain=3.8)

    # Wide-band crash cymbal wash (> 4200 Hz, slow sustained decay)
    cr_cut = min(0.90, max(0.20, 4200.0 / nyq))
    sos_cr = butter(4, cr_cut, btype="high", output="sos")
    y_cr = sosfiltfilt(sos_cr, yf)
    cr_raw = _frame_rms_fast(y_cr, hop_length, total_frames)
    cr_surge = np.clip(cr_raw - uniform_filter1d(cr_raw, size=max(3, int(round(sr / max(1, hop_length) * 0.6)))), 0.0, 1.0)
    p98_cr = float(np.percentile(cr_surge, 98.5)) + 1e-6
    cr_norm = np.clip(cr_surge / max(0.15, p98_cr), 0.0, 1.0).astype(np.float32)
    cymbal_crash = envelope_follower(np.power(cr_norm, 1.25), attack=0.78, release=0.055)

    # Subtle kick-bleed de-coupling on snare_hit so pure bass-drum hits do not trigger false snare flashes
    kick_h = _fit_frames(base["kick_hit"], total_frames, 0.0)
    snare_h = _fit_frames(base["snare_hit"], total_frames, 0.0)
    snare_clean = np.clip(snare_h - np.maximum(0.0, kick_h - snare_h * 0.85) * 0.42, 0.0, 1.0).astype(np.float32)

    return {
        "kick_env": _fit_frames(base["kick_env"], total_frames, 0.0),
        "kick_hit": kick_h,
        "snare_env": _fit_frames(base["snare_env"], total_frames, 0.0),
        "snare_hit": snare_clean,
        "hihat_shimmer": _fit_frames(base["hihat_shimmer"], total_frames, 0.0),
        "hihat_hit": hihat_hit.astype(np.float32),
        "cymbal_crash": cymbal_crash.astype(np.float32),
    }


def extract_harmonic_guitar_synth_features(
    y_other: np.ndarray,
    sr: int,
    hop_length: int,
    total_frames: int,
    chroma: np.ndarray = None,
) -> dict:
    """
    Extracts guitar/synth harmonic flux, spectral rolloff (85%), and melodic brightness
    from the harmonic/other stem.
    """
    z = np.zeros(max(1, total_frames), dtype=np.float32)
    if y_other is None or len(y_other) < 64 or sr <= 0:
        return {
            "harmonic_flux": z.copy(),
            "spectral_rolloff": np.full(max(1, total_frames), 0.5, dtype=np.float32),
            "melodic_brightness": np.full(max(1, total_frames), 0.5, dtype=np.float32),
        }

    yf = np.asarray(y_other, dtype=np.float32)
    S = np.abs(librosa.stft(yf, n_fft=2048, hop_length=hop_length))

    # Positive log-magnitude spectral flux (guitar strums, synth arpeggios, riff attacks)
    log_S = np.log1p(S * 12.0)
    spec_diff = np.maximum(0.0, np.diff(log_S, axis=1, prepend=log_S[:, :1]))
    s_flux = np.mean(spec_diff, axis=0)
    s_flux = _fit_frames(s_flux, total_frames, 0.0)
    p96 = float(np.percentile(s_flux, 96)) + 1e-6
    s_flux = np.clip(s_flux / p96, 0.0, 1.0)

    # Combine with chroma flux if available
    if chroma is not None and chroma.shape[1] >= 2:
        c_flux = compute_chord_changes(chroma, total_frames)
        h_flux_raw = np.clip(0.62 * s_flux + 0.38 * c_flux, 0.0, 1.0)
    else:
        h_flux_raw = s_flux
    harmonic_flux = envelope_follower(np.power(h_flux_raw, 1.25).astype(np.float32), attack=0.60, release=0.14)

    # Spectral centroid & 85% spectral rolloff
    cent_o = librosa.feature.spectral_centroid(S=S, sr=sr)[0]
    cent_log = np.log1p(np.maximum(0.0, cent_o))
    cent_n = (cent_log - float(np.min(cent_log))) / (float(np.max(cent_log) - np.min(cent_log)) + 1e-6)
    cent_n = _fit_frames(cent_n, total_frames, 0.5)

    roll_o = librosa.feature.spectral_rolloff(S=S, sr=sr, roll_percent=0.85)[0]
    roll_log = np.log1p(np.maximum(0.0, roll_o))
    roll_n = (roll_log - float(np.min(roll_log))) / (float(np.max(roll_log) - np.min(roll_log)) + 1e-6)
    roll_n = _fit_frames(roll_n, total_frames, 0.5)

    melodic_brightness = envelope_follower(
        np.clip(0.55 * cent_n + 0.45 * roll_n, 0.0, 1.0).astype(np.float32),
        attack=0.38, release=0.14,
    )

    return {
        "harmonic_flux": harmonic_flux.astype(np.float32),
        "spectral_rolloff": roll_n.astype(np.float32),
        "melodic_brightness": melodic_brightness.astype(np.float32),
    }


def extract_vocal_musical_features(
    y_vocals: np.ndarray,
    sr: int,
    hop_length: int,
    total_frames: int,
    fps: int,
) -> dict:
    """
    Extracts rich vocal performance curves:
      - vocal_f0: smooth normalized melodic pitch contour [0..1]
      - vocal_presence: smooth voiced vocal activity probability [0..1]
      - vocal_vibrato: expressive pitch modulation / vibrato energy [0..1]
      - vocal_f0_stability: pitch steadiness on sustained held notes [0..1]
      - vocal_phrase_energy: phrase-scale (~0.8s) smoothed vocal energy arc [0..1]
    """
    from core.neural_manifold import extract_vocal_f0_norm

    n = max(1, int(total_frames))
    z = np.zeros(n, dtype=np.float32)
    if y_vocals is None or len(y_vocals) < 64 or sr <= 0:
        return {
            "vocal_f0": np.full(n, 0.5, dtype=np.float32),
            "vocal_presence": z.copy(),
            "vocal_vibrato": z.copy(),
            "vocal_f0_stability": z.copy(),
            "vocal_phrase_energy": z.copy(),
        }

    yf = np.asarray(y_vocals, dtype=np.float32)
    vocal_f0 = _fit_frames(extract_vocal_f0_norm(yf, sr, hop_length, n), n, 0.5)

    # Vocal formant band RMS (250 - 3400 Hz) for crisp vocal presence gating
    nyq = 0.5 * float(sr)
    lo_v = max(0.002, min(0.85, 250.0 / nyq))
    hi_v = max(lo_v + 0.02, min(0.95, 3400.0 / nyq))
    sos_v = butter(4, [lo_v, hi_v], btype="band", output="sos")
    y_vband = sosfiltfilt(sos_v, yf)
    v_rms = _frame_rms_fast(y_vband, hop_length, n)

    # Smooth adaptive presence gate (soft threshold above noise floor; true silence sits near 0.0)
    noise_floor = float(np.percentile(v_rms, 15))
    thresh = max(0.12, noise_floor + 0.11)
    raw_pres = 1.0 / (1.0 + np.exp(-((v_rms - thresh) * 24.0)))
    raw_pres = np.where(v_rms < 0.015, 0.0, raw_pres)
    vocal_presence = gaussian_filter1d(raw_pres.astype(np.float32), sigma=max(1.0, fps * 0.08))
    vocal_presence = np.clip(vocal_presence, 0.0, 1.0).astype(np.float32)

    # Expressive vibrato & pitch stability from local f0 dynamics (using raw unsmoothed-like variation)
    win_vib = max(3, int(round(fps * 0.35)))
    df0 = np.abs(np.diff(vocal_f0, prepend=vocal_f0[0])) * float(fps)
    local_mod = uniform_filter1d(df0, size=win_vib)
    p95_m = float(np.percentile(local_mod, 95)) + 1e-5
    vib_raw = np.clip(local_mod / max(0.25, p95_m), 0.0, 1.0) * vocal_presence
    vocal_vibrato = gaussian_filter1d(vib_raw.astype(np.float32), sigma=max(1.0, fps * 0.10))
    vocal_vibrato = np.clip(vocal_vibrato, 0.0, 1.0).astype(np.float32)

    # Stability is high when singer is active (vocal_presence high) and pitch variance is low (held note)
    f0_mean_loc = uniform_filter1d(vocal_f0, size=win_vib)
    f0_var_loc = uniform_filter1d((vocal_f0 - f0_mean_loc) ** 2, size=win_vib)
    f0_std_loc = np.sqrt(np.maximum(0.0, f0_var_loc))
    stab_raw = np.exp(-f0_std_loc * 9.5) * vocal_presence
    vocal_f0_stability = np.clip(gaussian_filter1d(stab_raw.astype(np.float32), sigma=max(1.0, fps * 0.08)), 0.0, 1.0).astype(np.float32)

    # Phrase-scale energy arc (~0.8s smooth envelope)
    phrase_raw = gaussian_filter1d(v_rms.astype(np.float32), sigma=max(2.0, fps * 0.42))
    vocal_phrase_energy = expand_dynamic_range(phrase_raw, gamma=1.15)

    return {
        "vocal_f0": vocal_f0.astype(np.float32),
        "vocal_presence": vocal_presence.astype(np.float32),
        "vocal_vibrato": vocal_vibrato.astype(np.float32),
        "vocal_f0_stability": vocal_f0_stability.astype(np.float32),
        "vocal_phrase_energy": vocal_phrase_energy.astype(np.float32),
    }


def extract_anticipation_and_groove(
    drums: np.ndarray,
    drums_hit: np.ndarray,
    kick_hit: np.ndarray,
    snare_hit: np.ndarray,
    sub_bass: np.ndarray,
    vocals: np.ndarray,
    other: np.ndarray,
    harmonic_flux: np.ndarray,
    melodic_brightness: np.ndarray,
    chord_change: np.ndarray,
    beat_phase: np.ndarray,
    fps: int,
) -> dict:
    """
    Computes musical anticipation/buildup, drop impact, composite harmonic tension,
    groove density, and off-beat swing/syncopation feel in [0..1].
    """
    n = len(drums)
    if n <= 1:
        z = np.zeros(max(1, n), dtype=np.float32)
        return {
            "buildup_tension": z.copy(),
            "drop_impact": z.copy(),
            "tension": z.copy(),
            "groove_density": z.copy(),
            "groove_swing": z.copy(),
        }

    # 1. Groove density: rolling ~1.0s rhythmic transient activity
    w_1s = max(3, int(round(fps * 1.0)))
    w_2s = max(5, int(round(fps * 2.0)))
    w_fast = max(2, int(round(fps * 0.35)))
    onset_comb = np.clip(0.42 * kick_hit + 0.38 * snare_hit + 0.20 * drums_hit, 0.0, 1.0)
    gd_raw = uniform_filter1d(onset_comb.astype(np.float32), size=w_1s)
    p96_gd = float(np.percentile(gd_raw, 96)) + 1e-6
    groove_density = np.clip(gd_raw / max(0.12, p96_gd), 0.0, 1.0).astype(np.float32)

    # 2. Groove swing / syncopation: off-beat onset energy relative to on-beat onset energy
    # Off-beat window peaks around beat_phase in [0.35..0.78] (swing eighth / syncopation pocket)
    off_mask = np.clip(np.sin(beat_phase * math.pi) ** 2, 0.0, 1.0).astype(np.float32)
    on_mask = np.clip(np.cos(beat_phase * math.pi) ** 2, 0.0, 1.0).astype(np.float32)
    off_e = uniform_filter1d((onset_comb * off_mask).astype(np.float32), size=w_2s)
    on_e = uniform_filter1d((onset_comb * on_mask).astype(np.float32), size=w_2s)
    swing_ratio = off_e / (off_e + on_e + 0.05)
    # Center around straight 0.5 -> map expressive syncopation into [0..1]
    groove_swing = np.clip((swing_ratio - 0.18) / 0.62, 0.0, 1.0)
    groove_swing = gaussian_filter1d(groove_swing.astype(np.float32), sigma=max(1.5, fps * 0.35))
    groove_swing = np.clip(groove_swing, 0.0, 1.0).astype(np.float32)

    # 3. Buildup / anticipation detector:
    #    (a) rising short-vs-long spectral/harmonic energy & brightness slope
    #    (b) snare-roll / percussion acceleration
    #    (c) low-end dropout suspension (high melodic/snare while sub-bass/kick pull back)
    full_e = np.clip(0.32 * drums + 0.28 * sub_bass + 0.24 * other + 0.16 * vocals, 0.0, 1.0)
    e_short = uniform_filter1d(full_e.astype(np.float32), size=w_fast)
    e_long = uniform_filter1d(full_e.astype(np.float32), size=w_2s)
    # Causal-leaning rise: compare current short energy to lagged trailing energy
    lag = max(2, int(round(fps * 0.85)))
    e_lag = np.concatenate([np.full(lag, e_long[0], dtype=np.float32), e_long[:-lag]])
    rise_slope = np.clip((e_short - e_lag) * 2.8, 0.0, 1.0)

    snare_roll_short = uniform_filter1d(snare_hit.astype(np.float32), size=w_fast)
    snare_roll_long = uniform_filter1d(snare_hit.astype(np.float32), size=w_2s)
    snare_roll_lag = np.concatenate([np.full(lag, snare_roll_long[0], dtype=np.float32), snare_roll_long[:-lag]])
    snare_accel = np.clip((snare_roll_short - snare_roll_lag) * 3.2 + snare_roll_short * 0.45, 0.0, 1.0)

    bri_short = uniform_filter1d(melodic_brightness.astype(np.float32), size=w_fast)
    bri_lag = np.concatenate([np.full(lag, bri_short[0], dtype=np.float32), bri_short[:-lag]])
    bri_rise = np.clip((bri_short - bri_lag) * 2.5, 0.0, 1.0)

    suspension = np.clip((0.55 * other + 0.45 * vocals) - 0.85 * sub_bass + 0.15, 0.0, 1.0)
    buildup_raw = np.clip(
        0.34 * rise_slope
        + 0.28 * snare_accel
        + 0.18 * bri_rise
        + 0.20 * suspension * (0.4 + 0.6 * harmonic_flux),
        0.0, 1.0,
    )
    buildup_tension = envelope_follower(buildup_raw.astype(np.float32), attack=0.35, release=0.08)
    p98_bt = float(np.percentile(buildup_tension, 98.5)) + 1e-6
    if p98_bt > 0.18:
        buildup_tension = np.clip(buildup_tension / max(0.45, p98_bt), 0.0, 1.0).astype(np.float32)

    # 4. Drop impact: fires when a buildup or low-end lull resolves into a heavy kick + sub-bass surge
    pre_lag = max(2, int(round(fps * 0.45)))
    prev_buildup = np.concatenate([np.zeros(pre_lag, dtype=np.float32), buildup_tension[:-pre_lag]])
    prev_sub = np.concatenate([np.full(pre_lag, sub_bass[0], dtype=np.float32), uniform_filter1d(sub_bass, size=w_1s)[:-pre_lag]])
    sub_surge = np.clip((sub_bass - prev_sub) * 2.6, 0.0, 1.0)
    drop_trig = np.clip(
        (0.45 * kick_hit + 0.35 * sub_surge + 0.20 * drums_hit) * (0.35 + 0.95 * np.maximum(prev_buildup, sub_surge)),
        0.0, 1.0,
    )
    drop_impact = envelope_follower(np.power(drop_trig, 1.25).astype(np.float32), attack=0.88, release=0.09)

    # 5. Composite musical tension (fills the existing `tension` channel in stems_at_frame!)
    tension_raw = np.clip(
        0.30 * chord_change
        + 0.28 * harmonic_flux
        + 0.26 * buildup_tension
        + 0.16 * np.clip(melodic_brightness * 0.6 + groove_density * 0.4, 0.0, 1.0),
        0.0, 1.0,
    )
    tension = envelope_follower(tension_raw.astype(np.float32), attack=0.45, release=0.12)

    return {
        "buildup_tension": buildup_tension.astype(np.float32),
        "drop_impact": drop_impact.astype(np.float32),
        "tension": tension.astype(np.float32),
        "groove_density": groove_density.astype(np.float32),
        "groove_swing": groove_swing.astype(np.float32),
    }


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
        norm = _fit_frames(norm, total_frames, 0.0)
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

    # V5.2 Rich Multi-Instrument Sub-Bands, Vocal Contour, Harmonic Flux & Buildup/Groove
    sub_drums = extract_percussion_subbands(y_percussive, sr, hop_length, total_frames)
    sub_bass_f = extract_bass_subbands(y_harmonic, sr, hop_length, total_frames)
    harm_f = extract_harmonic_guitar_synth_features(y_harmonic, sr, hop_length, total_frames, chroma=chroma)
    voc_f = extract_vocal_musical_features(y_harmonic, sr, hop_length, total_frames, fps=fps)
    accent_bar = np.clip(0.45 * sub_drums["kick_hit"] + 0.30 * sub_bass_f["sub_bass_punch"] + 0.25 * drums_hit, 0.0, 1.0)
    bar_phase, downbeat_impulses = compute_bar_phase_and_downbeats(beat_frames, accent_bar, total_frames)
    groove_f = extract_anticipation_and_groove(
        drums=drums_curve,
        drums_hit=drums_hit,
        kick_hit=sub_drums["kick_hit"],
        snare_hit=sub_drums["snare_hit"],
        sub_bass=sub_bass_f["sub_bass"],
        vocals=vocals_curve,
        other=other_curve,
        harmonic_flux=harm_f["harmonic_flux"],
        melodic_brightness=harm_f["melodic_brightness"],
        chord_change=chord_change,
        beat_phase=beat_phase,
        fps=fps,
    )

    from core.neural_manifold import enrich_audio_data_with_ml

    res_dict = {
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
        "rms_perc": drums_curve,
        "rms_harm": other_curve,
        "sub_kick": drums_curve,
        "mid_vocal": vocals_curve,
        "air_high": cymbals,
        "beat_phase": beat_phase,
        "beat_impulses": beat_impulses,
        "bar_phase": bar_phase,
        "downbeat_impulses": downbeat_impulses,
        "cent": cent,
        "dom_note": dom_note,
        "contrast_mean": contrast_mean,
        "cymbals": cymbals,
        "global_note": global_note,
        "tempo": tempo,
        "cut_frames": cut_frames,
        "cut_energies": cut_energies,
        # Percussion & bass sub-bands
        "sub_bass": sub_bass_f["sub_bass"],
        "sub_bass_punch": sub_bass_f["sub_bass_punch"],
        "mid_bass_groove": sub_bass_f["mid_bass_groove"],
        "kick_env": sub_drums["kick_env"],
        "kick_hit": sub_drums["kick_hit"],
        "snare_env": sub_drums["snare_env"],
        "snare_hit": sub_drums["snare_hit"],
        "hihat_shimmer": sub_drums["hihat_shimmer"],
        "hihat_hit": sub_drums["hihat_hit"],
        "cymbal_crash": sub_drums["cymbal_crash"],
        # Guitar/synth harmony & brightness
        "harmonic_flux": harm_f["harmonic_flux"],
        "spectral_rolloff": harm_f["spectral_rolloff"],
        "melodic_brightness": harm_f["melodic_brightness"],
        # Vocal contour & phrase energy
        "vocal_f0": voc_f["vocal_f0"],
        "vocal_presence": voc_f["vocal_presence"],
        "vocal_vibrato": voc_f["vocal_vibrato"],
        "vocal_f0_stability": voc_f["vocal_f0_stability"],
        "vocal_phrase_energy": voc_f["vocal_phrase_energy"],
        # Anticipation, tension & groove
        "tension": groove_f["tension"],
        "buildup_tension": groove_f["buildup_tension"],
        "drop_impact": groove_f["drop_impact"],
        "groove_density": groove_f["groove_density"],
        "groove_swing": groove_f["groove_swing"],
    }
    return enrich_audio_data_with_ml(res_dict, fps=fps)


def analizar_stems(stem_folder, fps, duracion=None):
    print(f"--- 1. Analizando 4 Stems Reales (Motor V5.2) en: {stem_folder} ---")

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
        return envelope_follower(_fit_frames(rms, total_frames, 0.0), attack=atk, release=rel)

    def extraer_onsets(y_s, sr_s, hop):
        onset_env = librosa.onset.onset_strength(y=y_s, sr=sr_s, hop_length=hop)
        onset_env = np.clip(onset_env / (np.percentile(onset_env, 98) + 1e-6), 0.0, 1.0)
        return envelope_follower(_fit_frames(onset_env, total_frames, 0.0), attack=0.78, release=0.20)

    def extraer_centroide(y_s, sr_s, hop):
        cent = librosa.feature.spectral_centroid(y=y_s, sr=sr_s, hop_length=hop)[0]
        cent = np.log1p(cent)
        cent = (cent - np.min(cent)) / (np.max(cent) - np.min(cent) + 1e-6)
        return _fit_frames(cent, total_frames, 0.5)

    stems_data["bass_rms"] = extraer_rms(y_bass, hop_length, atk=0.52, rel=0.14)
    y_drums, _ = librosa.load(os.path.join(stem_folder, archivos["drums"]), sr=sr, duration=duracion)
    stems_data["drums_onsets"] = extraer_onsets(y_drums, sr, hop_length)
    stems_data["drums_rms"] = extraer_rms(y_drums, hop_length, atk=0.78, rel=0.18)

    y_vocals, _ = librosa.load(os.path.join(stem_folder, archivos["vocals"]), sr=sr, duration=duracion)
    stems_data["vocals_rms"] = extraer_rms(y_vocals, hop_length, atk=0.38, rel=0.12)

    y_other, _ = librosa.load(os.path.join(stem_folder, archivos["other"]), sr=sr, duration=duracion)
    stems_data["other_rms"] = extraer_rms(y_other, hop_length, atk=0.30, rel=0.12)
    stems_data["other_cent"] = extraer_centroide(y_other, sr, hop_length)

    min_len = min(len(y_bass), len(y_drums), len(y_vocals), len(y_other))
    y_mix = y_bass[:min_len] + y_drums[:min_len] + y_vocals[:min_len] + y_other[:min_len]
    y_mix = y_mix / (np.max(np.abs(y_mix)) + 1e-6)

    chroma_mix = librosa.feature.chroma_stft(y=y_other[:min_len] + y_vocals[:min_len], sr=sr, hop_length=hop_length)
    dom_note = _fit_frames(np.argmax(chroma_mix, axis=0), total_frames, 0.0).astype(int)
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

    # V5.2 Neural/DSP Sub-Band Percussion + Bass Sub-Bands + Guitar/Synth Flux + Vocal Contour + Buildup/Groove
    from core.neural_manifold import enrich_audio_data_with_ml
    sub_drums = extract_percussion_subbands(y_drums, sr, hop_length, total_frames)
    sub_bass_f = extract_bass_subbands(y_bass, sr, hop_length, total_frames)
    harm_f = extract_harmonic_guitar_synth_features(y_other, sr, hop_length, total_frames, chroma=chroma_mix)
    voc_f = extract_vocal_musical_features(y_vocals, sr, hop_length, total_frames, fps=fps)

    accent_bar = np.clip(0.45 * sub_drums["kick_hit"] + 0.30 * sub_bass_f["sub_bass_punch"] + 0.25 * drums_hit, 0.0, 1.0)
    bar_phase, downbeat_impulses = compute_bar_phase_and_downbeats(beat_frames, accent_bar, total_frames)
    groove_f = extract_anticipation_and_groove(
        drums=drums_curve,
        drums_hit=drums_hit,
        kick_hit=sub_drums["kick_hit"],
        snare_hit=sub_drums["snare_hit"],
        sub_bass=sub_bass_f["sub_bass"],
        vocals=vocals_curve,
        other=other_curve,
        harmonic_flux=harm_f["harmonic_flux"],
        melodic_brightness=harm_f["melodic_brightness"],
        chord_change=chord_change,
        beat_phase=beat_phase,
        fps=fps,
    )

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
        "bar_phase": bar_phase,
        "downbeat_impulses": downbeat_impulses,
        "cent": stems_data["other_cent"],
        "dom_note": dom_note,
        "contrast_mean": bass_curve,
        "cymbals": sub_drums["hihat_shimmer"],
        "stems": stems_data,
        "global_note": global_note,
        "tempo": tempo,
        "cut_frames": cut_frames,
        "cut_energies": cut_energies,
        # Percussion & bass sub-bands
        "sub_bass": sub_bass_f["sub_bass"],
        "sub_bass_punch": sub_bass_f["sub_bass_punch"],
        "mid_bass_groove": sub_bass_f["mid_bass_groove"],
        "kick_env": sub_drums["kick_env"],
        "kick_hit": sub_drums["kick_hit"],
        "snare_env": sub_drums["snare_env"],
        "snare_hit": sub_drums["snare_hit"],
        "hihat_shimmer": sub_drums["hihat_shimmer"],
        "hihat_hit": sub_drums["hihat_hit"],
        "cymbal_crash": sub_drums["cymbal_crash"],
        # Guitar/synth harmony & brightness
        "harmonic_flux": harm_f["harmonic_flux"],
        "spectral_rolloff": harm_f["spectral_rolloff"],
        "melodic_brightness": harm_f["melodic_brightness"],
        # Vocal contour & phrase energy
        "vocal_f0": voc_f["vocal_f0"],
        "vocal_presence": voc_f["vocal_presence"],
        "vocal_vibrato": voc_f["vocal_vibrato"],
        "vocal_f0_stability": voc_f["vocal_f0_stability"],
        "vocal_phrase_energy": voc_f["vocal_phrase_energy"],
        # Anticipation, tension & groove
        "tension": groove_f["tension"],
        "buildup_tension": groove_f["buildup_tension"],
        "drop_impact": groove_f["drop_impact"],
        "groove_density": groove_f["groove_density"],
        "groove_swing": groove_f["groove_swing"],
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
    cpath = _audio_cache_path(stem_folder or ruta_audio, fps, duracion, "v12_syn_stems" if auto_stems else "v12_syn_mix")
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
