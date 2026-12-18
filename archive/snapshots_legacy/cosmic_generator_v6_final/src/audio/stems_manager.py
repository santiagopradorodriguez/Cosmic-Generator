# (C) Rebeldía Cósmica | Cosmic Generator V5.0 Pro
# Gestor Automático de Stems (Demucs htdemucs con caché en STEMS/htdemucs/<track>/ + Emulador DSP 4-Bandas)

import os
import subprocess
import sys
import tempfile
import numpy as np
from scipy.signal import butter, sosfiltfilt


STEM_NAMES = ("drums", "bass", "vocals", "other")


def get_stem_folder(audio_path: str, stems_root: str = "STEMS", model: str = "htdemucs") -> str:
    base = os.path.splitext(os.path.basename(audio_path))[0]
    return os.path.join(os.path.abspath(stems_root), model, base)


def stems_exist(stem_folder: str) -> bool:
    if not stem_folder or not os.path.isdir(stem_folder):
        return False
    return all(os.path.exists(os.path.join(stem_folder, f"{name}.wav")) for name in STEM_NAMES)


def get_stem_paths(stem_folder: str) -> dict:
    return {name: os.path.join(stem_folder, f"{name}.wav") for name in STEM_NAMES}


def _dsp_fallback_separate(audio_path: str, stem_folder: str) -> dict:
    """
    Fallback DSP profesional si Demucs no está instalado o falla:
    Genera 4 archivos WAV reales en caché (`drums`, `bass`, `vocals`, `other`)
    usando HPSS + filtros Butterworth de fase cero para no bloquear nunca el pipeline V5.
    """
    import librosa
    import soundfile as sf

    print(f"[StemsManager V5] Demucs no disponible; generando separación DSP 4-bandas en: {stem_folder}")
    os.makedirs(stem_folder, exist_ok=True)
    y, sr = librosa.load(audio_path, sr=None, mono=True)
    nyq = 0.5 * sr

    # 1. Separación Percusiva / Armónica
    y_harm, y_perc = librosa.effects.hpss(y)

    # 2. Bass (20 - 170 Hz)
    sos_bass = butter(4, min(170.0 / nyq, 0.95), btype="low", output="sos")
    y_bass = sosfiltfilt(sos_bass, y_harm).astype(np.float32)

    # 3. Vocals aproximado (Armónico 260 - 3400 Hz)
    lo_v = max(0.001, min(260.0 / nyq, 0.90))
    hi_v = max(lo_v + 0.01, min(3400.0 / nyq, 0.96))
    sos_voc = butter(4, [lo_v, hi_v], btype="band", output="sos")
    y_vocals = sosfiltfilt(sos_voc, y_harm).astype(np.float32)

    # 4. Drums (Percusivo completo)
    y_drums = y_perc.astype(np.float32)

    # 5. Other (Residual armónico: sintes, guitarras altas, pads)
    y_other = np.clip(y_harm - y_bass - y_vocals * 0.65, -1.0, 1.0).astype(np.float32)

    stems = {"drums": y_drums, "bass": y_bass, "vocals": y_vocals, "other": y_other}
    paths = {}
    for name, sig in stems.items():
        peak = float(np.max(np.abs(sig)))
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
