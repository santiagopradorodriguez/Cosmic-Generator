"""Google Colab GPU Bridge & Dynamic Notebook Generator for Cosmic-Generator V5.2.

Generates ready-to-run nbformat v4 Jupyter notebooks (.ipynb) customized with
Storyboarder / Web Studio parameters, Demucs GPU stem separation, Whisper high
(large-v3-turbo / medium) + CTC 20ms forced alignment over official reference lyrics,
and Gemini 4 Helium Director V5.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from typing import Any

COLAB_NOTEBOOK_URL = (
    "https://colab.research.google.com/github/santiagopradorodriguez/"
    "Cosmic-Generator/blob/main/colab/cosmic_v5_reel_colab.ipynb"
)
DRIVE_FOLDER_NAME = "CosmicGenerator_V5"


def _lines(text: str) -> list[str]:
    parts = text.splitlines(keepends=True)
    return parts if parts else [""]


def build_colab_notebook_dict(
    title: str,
    artist: str = "",
    preset: str = "auto",
    target: str = "reel_9x16",
    art_mode: str = "auto",
    neon: str = "high",
    outro_card: bool = True,
    use_ai_director: bool = True,
    director_model: str = "gemini-4-helium",
    whisper_model: str = "large-v3-turbo",
    official_lyrics: str = "",
    lyrics_segments: list[dict[str, Any]] | None = None,
    audio_filename: str = "",
    cover_art_path: str = "",
    start_sec: float | None = None,
    duration: float | None = None,
    seed: int | None = None,
    enable_hybrids: bool = True,
    no_lyrics: bool = False,
) -> dict[str, Any]:
    """Builds a self-contained universal nbformat v4 Google Colab Free GPU notebook dict."""
    safe_audio = audio_filename or "my_track.wav"
    cfg_payload = {
        "schema_version": "5.2",
        "preset": preset,
        "art_mode": art_mode,
        "project": {
            "title": title,
            "artist": artist,
            "audio_path": f"/content/{safe_audio}",
            "cover_art_path": cover_art_path,
            "output_dir": "RENDERS",
            "seed": seed if seed is not None else 108,
        },
        "render_options": {
            "target": target,
            "neon": neon,
            "outro_card": bool(outro_card),
            "use_ai_director": bool(use_ai_director),
            "director_model": director_model,
            "whisper_model": whisper_model,
            "enable_hybrids": bool(enable_hybrids),
            "no_lyrics": bool(no_lyrics),
            "start_sec": start_sec,
            "duration": duration,
        },
    }

    md_cell = (
        f"# Cosmic Generator V5.2 — {title} ({artist})\n\n"
        "Cuaderno generado automaticamente desde **Cosmic Generator Studio / Storyboarder** para correr en **GPU de Google Colab**.\n\n"
        f"- **Formato:** `{target}` | **Paleta:** `{preset}` | **Estetica:** `{art_mode}` | **Neon:** `{neon}`\n"
        f"- **Director IA:** `{director_model}` | **Whisper GPU:** `{whisper_model}` + Forced Alignment CTC 20ms sobre letra oficial\n"
        "- **Cierre:** Portada oficial del EP -> Pantalla negra pura con ojo animado de Rebeldia Cosmica\n\n"
        "### Auth sin popups (Colab Secrets, barra izquierda):\n"
        "- `GEMINI_API_KEY`: clave de Google AI Studio para activar `gemini-4-helium`.\n"
        "- `RCLONE_CONF`: configuracion de `rclone` para descargar el audio y subir el MP4 a Drive sin `drive.mount()`."
    )

    cell1 = (
        "# 1. Verificar GPU, sincronizar repo e instalar stack completo (Demucs + Whisper High + CTC + Gemini 4 Helium)\n"
        "!nvidia-smi || echo 'CPU runtime active'\n"
        "!apt-get -qq update && apt-get -qq install -y ffmpeg rclone >/dev/null\n"
        "import os\n"
        "REPO_DIR = '/content/Cosmic-Generator'\n"
        "if not os.path.isdir(REPO_DIR):\n"
        "    !git clone https://github.com/santiagopradorodriguez/Cosmic-Generator.git {REPO_DIR}\n"
        "else:\n"
        "    !git -C {REPO_DIR} pull --ff-only origin main\n"
        "%cd /content/Cosmic-Generator\n"
        "!pip install -q google-genai opencv-python-headless scipy librosa soundfile pillow pydantic fastapi gdown matplotlib tqdm demucs faster-whisper stable-ts\n"
    )

    cell2 = (
        "# 2. Credenciales sin popups desde Colab Secrets (GEMINI_API_KEY + RCLONE_CONF)\n"
        "import base64, os, pathlib\n\n"
        "def _get_secret(name: str):\n"
        "    try:\n"
        "        from google.colab import userdata\n"
        "        return userdata.get(name)\n"
        "    except Exception:\n"
        "        return os.environ.get(name)\n\n"
        "gemini_key = _get_secret('GEMINI_API_KEY')\n"
        "if gemini_key:\n"
        "    os.environ['GEMINI_API_KEY'] = gemini_key.strip()\n"
        f"    os.environ['COSMIC_DIRECTOR_MODEL'] = {json.dumps(director_model)}\n"
        "    print('[OK] GEMINI_API_KEY cargada -> Director IA V5 activo')\n"
        "else:\n"
        "    print('[INFO] GEMINI_API_KEY no configurada -> fallback MIR local')\n\n"
        "USE_RCLONE = False\n"
        "rclone_raw = _get_secret('RCLONE_CONF')\n"
        "if rclone_raw:\n"
        "    cfg_txt = rclone_raw.strip()\n"
        "    if '[gdrive]' not in cfg_txt and '[drive]' not in cfg_txt:\n"
        "        try:\n"
        "            cfg_txt = base64.b64decode(cfg_txt).decode('utf-8')\n"
        "        except Exception:\n"
        "            pass\n"
        "    p = pathlib.Path.home() / '.config' / 'rclone' / 'rclone.conf'\n"
        "    p.parent.mkdir(parents=True, exist_ok=True)\n"
        "    p.write_text(cfg_txt, encoding='utf-8')\n"
        "    USE_RCLONE = True\n"
        "    print('[OK] rclone configurado -> sincronizacion automatica con Google Drive')\n"
    )

    cell3 = (
        "# 3. Parametros del Storyboarder + Demucs GPU + Forced Alignment (Letra Oficial) / Whisper Large-v3-Turbo\n"
        "import json, os, subprocess, sys, torch\n"
        "import numpy as np, soundfile as sf, librosa\n"
        "sys.path.insert(0, 'src')\n"
        "from audio.stems_manager import ensure_stems\n"
        "from audio.word_aligner_v35 import ensure_precision_word_timestamps, repair_ctc_segments_cohesion\n\n"
        f"JOB_CONFIG = {json.dumps(cfg_payload, indent=2, ensure_ascii=False)}\n"
        f"OFFICIAL_LYRICS_TEXT = {json.dumps(official_lyrics or '', ensure_ascii=False)}\n"
        f"PRE_SYNCED_SEGMENTS = {json.dumps(lyrics_segments or [], ensure_ascii=False)}\n\n"
        "AUDIO_LOCAL = JOB_CONFIG['project']['audio_path']\n"
        "AUDIO_BASENAME = os.path.basename(AUDIO_LOCAL)\n"
        "if USE_RCLONE and not os.path.exists(AUDIO_LOCAL):\n"
        "    subprocess.run(['rclone', 'copy', f'gdrive:CosmicGenerator_V5/{AUDIO_BASENAME}', '/content/', '--progress'], check=False)\n"
        "elif _get_secret('DRIVE_AUDIO_FILE_ID') and not os.path.exists(AUDIO_LOCAL):\n"
        "    import gdown\n"
        "    gdown.download(id=_get_secret('DRIVE_AUDIO_FILE_ID'), output=AUDIO_LOCAL, quiet=False)\n"
        "if not os.path.exists(AUDIO_LOCAL):\n"
        "    from google.colab import files\n"
        "    print('Subi tu archivo de audio (.mp3, .wav o .flac) y opcionalmente tu portada (.jpg/.png):')\n"
        "    uploaded = files.upload()\n"
        "    for fn in uploaded:\n"
        "        fl = fn.lower()\n"
        "        if fl.endswith(('.wav', '.flac', '.mp3', '.ogg', '.m4a')):\n"
        "            AUDIO_LOCAL = os.path.abspath(fn)\n"
        "            JOB_CONFIG['project']['audio_path'] = AUDIO_LOCAL\n"
        "        elif fl.endswith(('.jpg', '.jpeg', '.png', '.webp')):\n"
        "            JOB_CONFIG['project']['cover_art_path'] = os.path.abspath(fn)\n"
        "assert os.path.exists(AUDIO_LOCAL), 'Falta subir un archivo de audio (.mp3/.wav/.flac)'\n\n"
        "# Separacion neuronal real con Demucs en GPU\n"
        "st = ensure_stems(AUDIO_LOCAL, stems_root='STEMS', model='htdemucs', force=False)\n"
        "voc_wav = st['paths'].get('vocals', AUDIO_LOCAL)\n"
        "print('[Stems]', st['method'], voc_wav)\n\n"
        "# Letras: Forced Alignment CTC 20ms si hay letra oficial, o Whisper High GPU\n"
        "lrc_path = None\n"
        "if PRE_SYNCED_SEGMENTS:\n"
        "    lrc_path = '/content/storyboard_lyrics.json'\n"
        "    json.dump({'segments': PRE_SYNCED_SEGMENTS}, open(lrc_path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)\n"
        "    lrc_path, info_a = ensure_precision_word_timestamps(lrc_path, voc_wav, force_realign=True, language='es')\n"
        "    print('[Sync-Lock 20ms]', info_a)\n"
        "elif OFFICIAL_LYRICS_TEXT.strip():\n"
        "    raw_txt = '/content/official_lyrics.txt'\n"
        "    open(raw_txt, 'w', encoding='utf-8').write(OFFICIAL_LYRICS_TEXT.strip() + '\\n')\n"
        "    # Construye segmentos base desde la letra oficial y alinea palabra-por-palabra con CTC/Whisper forced align\n"
        "    from audio.motor_lyrics import align_lyrics_to_audio\n"
        "    aligned, method = align_lyrics_to_audio(voc_wav, reference_text=OFFICIAL_LYRICS_TEXT, language='es', model_size=JOB_CONFIG['render_options']['whisper_model'])\n"
        "    rep, fixes = repair_ctc_segments_cohesion(aligned)\n"
        "    lrc_path = '/content/official_aligned_lyrics.json'\n"
        "    json.dump({'source': method, 'segments': rep}, open(lrc_path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)\n"
        "    print(f'[Forced Alignment Oficial] method={method} | segments={len(rep)} | fixes={fixes}')\n"
        "elif not JOB_CONFIG['render_options']['no_lyrics']:\n"
        "    from faster_whisper import WhisperModel\n"
        "    use_cuda = torch.cuda.is_available()\n"
        "    wm_name = JOB_CONFIG['render_options']['whisper_model'] if use_cuda else 'medium'\n"
        "    wm = WhisperModel(wm_name, device='cuda' if use_cuda else 'cpu', compute_type='float16' if use_cuda else 'int8')\n"
        "    y, sr = sf.read(voc_wav, dtype='float32', always_2d=True)\n"
        "    y16 = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=16000).astype(np.float32) if sr != 16000 else y.mean(axis=1)\n"
        "    segs_g, _ = wm.transcribe(y16, language='es', word_timestamps=True, vad_filter=False, beam_size=5)\n"
        "    raw_s = [{'start': round(float(s.start), 3), 'end': round(float(s.end), 3), 'text': s.text.strip(), 'words': [{'text': w.word.strip(), 'start': round(float(w.start), 3), 'end': round(float(w.end), 3)} for w in (s.words or []) if w.word.strip()]} for s in segs_g if s.text.strip() and s.words]\n"
        "    rep, fixes = repair_ctc_segments_cohesion(raw_s)\n"
        "    lrc_path = '/content/whisper_high_lyrics.json'\n"
        "    json.dump({'source': f'faster_whisper_{wm_name}', 'segments': rep}, open(lrc_path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)\n"
        "    print(f'[Whisper {wm_name}] segments={len(rep)} | fixes={fixes}')\n\n"
        "if lrc_path:\n"
        "    JOB_CONFIG['project']['lyrics_path'] = lrc_path\n"
        "json.dump(JOB_CONFIG, open('/content/colab_job.json', 'w', encoding='utf-8'), indent=2, ensure_ascii=False)\n\n"
        "opts = JOB_CONFIG['render_options']\n"
        "cmd = ['python', 'cosmic_v3.py', '/content/colab_job.json', '--target', opts['target'], '--preset', JOB_CONFIG['preset'], '--art-mode', JOB_CONFIG['art_mode'], '--neon', opts['neon'], '--workers', str(min(4, os.cpu_count() or 2))]\n"
        "if opts.get('use_ai_director'): cmd.append('--ai-director')\n"
        "if opts.get('outro_card'): cmd.append('--outro-card')\n"
        "if opts.get('no_lyrics'): cmd.append('--no-lyrics')\n"
        "if not opts.get('enable_hybrids', True): cmd.append('--no-hybrids')\n"
        "if opts.get('start_sec') is not None: cmd.extend(['--start-sec', str(opts['start_sec'])])\n"
        "if opts.get('duration') is not None: cmd.extend(['--duration', str(opts['duration'])])\n"
        "if JOB_CONFIG['project'].get('seed') is not None: cmd.extend(['--seed', str(JOB_CONFIG['project']['seed'])])\n"
        "print('Executing:', ' '.join(cmd))\n"
        "subprocess.run(cmd, check=True)\n"
    )

    cell4 = (
        "# 4. Subir render final a Google Drive (sin popups) y previsualizar en el cuaderno\n"
        "import base64, glob, os\n"
        "from IPython.display import HTML, display\n\n"
        "mp4s = sorted(glob.glob('RENDERS/**/*.mp4', recursive=True), key=os.path.getmtime, reverse=True)\n"
        "print('Rendered MP4s:', mp4s)\n"
        "if USE_RCLONE and mp4s:\n"
        "    !rclone copy RENDERS/ gdrive:CosmicGenerator_V5/renders/ --progress\n"
        "    print('[OK] Subido a gdrive:CosmicGenerator_V5/renders/')\n"
        "if mp4s and os.path.getsize(mp4s[0]) < 35 * 1024 * 1024:\n"
        "    data_url = 'data:video/mp4;base64,' + base64.b64encode(open(mp4s[0], 'rb').read()).decode()\n"
        "    display(HTML(f'<video controls width=\"360\" src=\"{data_url}\"></video>'))\n"
    )

    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
            "accelerator": "GPU",
        },
        "cells": [
            {"cell_type": "markdown", "metadata": {}, "source": _lines(md_cell)},
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": _lines(cell1)},
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": _lines(cell2)},
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": _lines(cell3)},
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": _lines(cell4)},
        ],
    }


def prepare_colab_job(
    title: str,
    artist: str,
    audio_path: str,
    output_json: str,
    target: str = "reel_9x16",
    lyrics_path: str | None = None,
    outro_card: bool = True,
    art_mode: str = "auto",
) -> dict[str, Any]:
    """Writes a Colab-ready project manifest JSON and returns its dict."""
    manifest = {
        "project": {
            "title": title,
            "artist": artist,
            "audio_path": os.path.basename(audio_path),
            "cover_art_path": "assets/ep_marte/portada_ep_te_va_a_llevar_a_marte.jpg",
            "output_dir": "RENDERS",
        },
        "preset": "auto",
        "art_mode": art_mode,
        "colab": {
            "notebook_url": COLAB_NOTEBOOK_URL,
            "drive_folder": DRIVE_FOLDER_NAME,
            "target": target,
        },
        "exports": {
            "reel_9x16": {
                "width": 1080,
                "height": 1920,
                "fps": 24,
                "lyrics": True,
                "outro_card": bool(outro_card),
            }
        },
    }
    if lyrics_path:
        manifest["project"]["lyrics_path"] = os.path.basename(lyrics_path)
    os.makedirs(os.path.dirname(os.path.abspath(output_json)), exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return manifest


def upload_to_drive_if_available(local_path: str, parent_folder_id: str | None = None) -> dict[str, Any]:
    """Uploads a local file via the `gdrive` CLI when installed and authenticated."""
    if not os.path.isfile(local_path):
        return {"ok": False, "error": f"File not found: {local_path}"}
    gdrive_bin = shutil.which("gdrive")
    if not gdrive_bin:
        return {"ok": False, "error": "gdrive CLI not found in PATH"}
    cmd = [gdrive_bin, "mutate", "upload", local_path]
    if parent_folder_id:
        cmd.extend(["--parent", parent_folder_id])
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return {
        "ok": res.returncode == 0,
        "stdout": res.stdout.strip(),
        "stderr": res.stderr.strip(),
        "colab_url": COLAB_NOTEBOOK_URL,
    }


def get_colab_launch_info() -> dict[str, str]:
    return {
        "notebook_url": COLAB_NOTEBOOK_URL,
        "drive_folder": DRIVE_FOLDER_NAME,
        "zero_auth_tip": (
            "Generate an rclone Drive token once on your PC with `rclone authorize \"drive\"` "
            "and store your rclone.conf in Colab Secrets under `RCLONE_CONF`."
        ),
    }
