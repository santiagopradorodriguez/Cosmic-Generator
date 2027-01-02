# (C) Cosmic Generator V5.0 Pro
# Gestor Automatico de Stems (Demucs htdemucs con cache en STEMS/htdemucs/<track>/ + Emulador DSP 4-Bandas)

import os
import subprocess
import sys
import tempfile
import numpy as np
from scipy.signal import butter, sosfiltfilt


STEM_NAMES = ("drums", "bass", "vocals", "other")
OPTIONAL_6STEM_NAMES = ("guitar", "piano")


def get_stem_folder(audio_path: str, stems_root: str = "STEMS", model: str = "htdemucs") -> str:
    base = os.path.splitext(os.path.basename(audio_path))[0]
    return os.path.join(os.path.abspath(stems_root), model, base)


def stems_exist(stem_folder: str) -> bool:
    if not stem_folder or not os.path.isdir(stem_folder):
        return False
    return all(os.path.exists(os.path.join(stem_folder, f"{name}.wav")) for name in STEM_NAMES)


def get_stem_paths(stem_folder: str) -> dict:
    return {name: os.path.join(stem_folder, f"{name}.wav") for name in STEM_NAMES}


def get_available_stems(stem_folder: str) -> dict:
    """Returns all available stem WAV paths in `stem_folder` (4-stem core + optional 6-stem guitar/piano)."""
    if not stem_folder or not os.path.isdir(stem_folder):
        return {}
    out = {}
    for name in STEM_NAMES + OPTIONAL_6STEM_NAMES:
        p = os.path.join(stem_folder, f"{name}.wav")
        if os.path.exists(p):
            out[name] = p
    return out


def _soft_center_vocal_mask(y_mid_harm: np.ndarray, y_side_harm: np.ndarray, sr: int) -> np.ndarray:
    """
    Uses Mid/Side spectral masking in the vocal formant band (220-3800 Hz) to isolate
    center-panned vocals from wide-panned guitars/synths/pads in stereo mixes.
    Falls back cleanly when stereo side energy is negligible.
    """
    import librosa

    n_fft = 2048
    hop = 512
    S_mid = librosa.stft(y_mid_harm, n_fft=n_fft, hop_length=hop)
    S_side = librosa.stft(y_side_harm, n_fft=n_fft, hop_length=hop)
    mag_m = np.abs(S_mid)
    mag_s = np.abs(S_side)

    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)[:, None]
    # Smooth vocal formant band weight (200..3800 Hz)
    lo_w = np.clip((freqs - 180.0) / 100.0, 0.0, 1.0)
    hi_w = np.clip((4000.0 - freqs) / 600.0, 0.0, 1.0)
    band_w = (lo_w * hi_w).astype(np.float32)

    # Center dominance ratio: high where Mid energy dominates Side energy
    center_ratio = (mag_m * mag_m) / (mag_m * mag_m + (mag_s * 1.35) ** 2 + 1e-8)
    mask = np.clip(band_w * np.power(center_ratio, 1.25), 0.0, 1.0).astype(np.float32)
    y_voc = librosa.istft(S_mid * mask, hop_length=hop, length=len(y_mid_harm))
    return y_voc.astype(np.float32)


def _dsp_fallback_separate(audio_path: str, stem_folder: str) -> dict:
    """
    Fallback DSP profesional si Demucs no esta instalado o falla:
    Genera 4 archivos WAV reales en cache (`drums`, `bass`, `vocals`, `other`)
    usando HPSS con margenes optimizados + Mid/Side vocal isolation (en estereo)
    + filtros Butterworth de fase cero para no bloquear nunca el pipeline V5.
    """
    import librosa
    import soundfile as sf

    print(f"[StemsManager V5] Demucs no disponible; generando separacion DSP 4-bandas en: {stem_folder}")
    os.makedirs(stem_folder, exist_ok=True)
    y_raw, sr = librosa.load(audio_path, sr=None, mono=False)
    nyq = 0.5 * sr

    is_stereo = (y_raw.ndim == 2 and y_raw.shape[0] >= 2)
    if is_stereo:
        y_l = y_raw[0].astype(np.float32)
        y_r = y_raw[1].astype(np.float32)
        y_mono = (0.5 * (y_l + y_r)).astype(np.float32)
        y_side = (0.5 * (y_l - y_r)).astype(np.float32)
    else:
        y_mono = y_raw.astype(np.float32) if y_raw.ndim == 1 else y_raw[0].astype(np.float32)
        y_side = None

    # 1. Separacion Percusiva / Armonica con margenes diferenciados para menos sangrado
    y_harm, y_perc = librosa.effects.hpss(y_mono, margin=(1.35, 2.0))

    # 2. Bass (armonico 20 - 175 Hz, fase cero)
    sos_bass = butter(4, min(175.0 / nyq, 0.95), btype="low", output="sos")
    y_bass = sosfiltfilt(sos_bass, y_harm).astype(np.float32)

    # 3. Vocals (Mid/Side center-harmonic isolation en estereo; bandpass 240-3500 Hz en mono)
    y_harm_hi = (y_harm - y_bass).astype(np.float32)
    if is_stereo and y_side is not None and float(np.sqrt(np.mean(y_side * y_side))) > 1e-4:
        y_side_harm, _ = librosa.effects.hpss(y_side, margin=(1.2, 1.8))
        y_vocals = _soft_center_vocal_mask(y_harm_hi, y_side_harm, sr)
    else:
        lo_v = max(0.001, min(240.0 / nyq, 0.90))
        hi_v = max(lo_v + 0.01, min(3500.0 / nyq, 0.96))
        sos_voc = butter(4, [lo_v, hi_v], btype="band", output="sos")
        y_vocals = sosfiltfilt(sos_voc, y_harm_hi).astype(np.float32)

    # 4. Drums (Percusivo completo: kick/snare/hats limpios)
    y_drums = y_perc.astype(np.float32)

    # 5. Other (Residual armonico: guitarras, sintes, pads, pianos)
    y_other = np.clip(y_harm_hi - y_vocals * 0.80, -1.0, 1.0).astype(np.float32)

    stems = {"drums": y_drums, "bass": y_bass, "vocals": y_vocals, "other": y_other}
    paths = {}
    for name, sig in stems.items():
        sig = np.nan_to_num(sig, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
        peak = float(np.max(np.abs(sig))) if len(sig) else 0.0
        if peak > 1.0:
            sig = sig / peak
        out_p = os.path.join(stem_folder, f"{name}.wav")
        sf.write(out_p, sig, sr, subtype="PCM_16")
        paths[name] = out_p
    return paths


def ensure_stems(
    audio_path: str,
    stems_root: str = "STEMS",
    model: str = "htdemucs",
    force: bool = False,
    allow_dsp_fallback: bool = True,
    progress_callback=None,
) -> dict:
    """
    Asegura que existan los 4 stems (`drums`, `bass`, `vocals`, `other`) para `audio_path`.
    - Si ya están cacheados en `STEMS/htdemucs/<track>/`, los devuelve instantáneamente.
    - Si no existen, ejecuta Demucs (`src/utils/run_demucs.py`, compatible con Windows/Linux).
    - Si Demucs no está instalado y `allow_dsp_fallback=True`, usa separación DSP 4-bandas.

    Retorna dict:
        {"ok": bool, "method": "cache"|"demucs"|"dsp_fallback"|"none", "folder": str, "paths": dict, "log": str}
    """
    if not audio_path or not os.path.exists(audio_path):
        return {"ok": False, "method": "none", "folder": "", "paths": {}, "log": "Archivo de audio inexistente."}

    stem_folder = get_stem_folder(audio_path, stems_root=stems_root, model=model)
    if not force and stems_exist(stem_folder):
        print(f"[StemsManager V5] Caché de 4 stems encontrada: {stem_folder}")
        if progress_callback:
            progress_callback(1.0, "Stems cargados desde caché.")
        return {"ok": True, "method": "cache", "folder": stem_folder, "paths": get_stem_paths(stem_folder), "log": "Cache hit"}

    os.makedirs(stems_root, exist_ok=True)
    log_lines = []

    # Intentar Demucs vía wrapper parcheado `src/utils/run_demucs.py`
    has_demucs = False
    try:
        import demucs  # noqa: F401
        has_demucs = True
    except ImportError:
        has_demucs = False

    if has_demucs:
        wrapper = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "utils", "run_demucs.py"))
        base_name = os.path.splitext(os.path.basename(audio_path))[0]
        tmp_wav_dir = tempfile.mkdtemp(prefix="cosmic_demucs_")
        tmp_wav = os.path.join(tmp_wav_dir, f"{base_name}.wav")
        try:
            import librosa
            import soundfile as sf

            if progress_callback:
                progress_callback(0.05, "Preparando WAV estéreo para Demucs...")
            y, sr = librosa.load(audio_path, sr=None, mono=False)
            if y.ndim == 1:
                y_st = np.stack([y, y], axis=1)
            else:
                y_st = y.T
            sf.write(tmp_wav, y_st, sr, subtype="PCM_16")

            cmd = [sys.executable, wrapper, "-n", model, "-o", os.path.abspath(stems_root), tmp_wav]
            print(f"[StemsManager V5] Ejecutando Demucs ({model}) sobre {os.path.basename(audio_path)}...")
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1, errors="replace",
            )
            for line in proc.stdout:
                log_lines.append(line)
                if "%|" in line and progress_callback:
                    try:
                        pct = float(line.split("%|")[0].strip().split()[-1]) / 100.0
                        progress_callback(min(0.98, max(0.08, pct)), f"Separando stems con Demucs: {int(pct * 100)}%")
                    except Exception:
                        pass
            proc.wait()
            if proc.returncode == 0 and stems_exist(stem_folder):
                if progress_callback:
                    progress_callback(1.0, "Demucs completado (4 stems listos).")
                return {
                    "ok": True,
                    "method": "demucs",
                    "folder": stem_folder,
                    "paths": get_stem_paths(stem_folder),
                    "log": "".join(log_lines[-60:]),
                }
        except Exception as exc:
            log_lines.append(f"Error Demucs: {exc}\n")
        finally:
            try:
                import shutil
                shutil.rmtree(tmp_wav_dir, ignore_errors=True)
            except Exception:
                pass

    # Fallback DSP 4-bandas si Demucs no está instalado o falló
    if allow_dsp_fallback:
        try:
            if progress_callback:
                progress_callback(0.45, "Separando 4 stems vía DSP multi-banda (fallback rápido)...")
            paths = _dsp_fallback_separate(audio_path, stem_folder)
            if progress_callback:
                progress_callback(1.0, "4 stems DSP generados y cacheados.")
            return {
                "ok": True,
                "method": "dsp_fallback",
                "folder": stem_folder,
                "paths": paths,
                "log": "".join(log_lines[-40:]) + "\nUsado fallback DSP 4-bandas (instala 'demucs' para separación neuronal).",
            }
        except Exception as exc:
            log_lines.append(f"Error fallback DSP: {exc}\n")

    return {"ok": False, "method": "none", "folder": stem_folder, "paths": {}, "log": "".join(log_lines[-40:])}
