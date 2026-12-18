"""Google Colab GPU Bridge for Cosmic-Generator V5.

Prepares Colab job manifests, prints the direct Colab launch URL, and
optionally uploads audio/project assets to Google Drive via `gdrive` CLI.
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
            "audio_file": os.path.basename(audio_path),
            "cover_art_path": "assets/branding/rebeldia_cosmica_logo_clean.png",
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
        manifest["project"]["lyrics_file"] = os.path.basename(lyrics_path)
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
