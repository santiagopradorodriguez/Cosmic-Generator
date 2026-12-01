#!/bin/bash
set -e
PYTHON="../venv/bin/python"
SCRIPT="src/render/stable/render_v12_cyberpunk.py"
AUDIO="master chica lunar nuevo.flac"
COMMON="--event-direct --auto-stems --lyrics-file presets_json/chica_lunar_aligned_v63.json --lyrics-style cyberpunk_modular_neon --lyrics-pos Centro --lyrics-font cyber_modular_block --camera-mode auto --camera-intensity 1.15 --space-containment 0.55 --ca-strength 0.0 --crf 18 --width 1920 --height 1080 --fps 24 --posterize-fps 0 --no-audio"

$PYTHON $SCRIPT "$AUDIO" $COMMON --start-sec "$1" --duration "$2" --output "RENDERS/$3"
