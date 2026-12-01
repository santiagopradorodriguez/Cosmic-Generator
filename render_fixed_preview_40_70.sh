#!/bin/bash
set -e
PYTHON="../venv/bin/python"
SCRIPT="src/render/stable/render_v12_cyberpunk.py"
AUDIO="master chica lunar nuevo.flac"
COMMON="--event-direct --auto-stems --lyrics-file presets_json/chica_lunar_aligned_v63.json --lyrics-style cyberpunk_modular_neon --lyrics-pos Centro --lyrics-font cyber_modular_block --camera-mode auto --camera-intensity 1.15 --space-containment 0.55 --ca-strength 0.0 --crf 18 --width 1920 --height 1080 --fps 24 --posterize-fps 0 --no-audio"

echo "=== Rendering 40s to 50s (v12_seg05) with final lyrics ==="
$PYTHON $SCRIPT "$AUDIO" $COMMON --start-sec 40 --duration 10 --output RENDERS/v12_seg05.mp4

echo "=== Rendering 50s to 60s (v12_seg06) with final lyrics ==="
$PYTHON $SCRIPT "$AUDIO" $COMMON --start-sec 50 --duration 10 --output RENDERS/v12_seg06.mp4

echo "=== Rendering 60s to 70s (v12_seg07) with final lyrics ==="
$PYTHON $SCRIPT "$AUDIO" $COMMON --start-sec 60 --duration 10 --output RENDERS/v12_seg07.mp4

OUT="RENDERS/Chica_Lunar_V12_1_PREVIEW_40s_70s_TEST_LETRAS.mp4"
$PYTHON src/utils/concat_v12_clean.py \
    --audio "$AUDIO" \
    --audio-start 40.0 \
    --output "$OUT" \
    RENDERS/v12_seg05.mp4 RENDERS/v12_seg06.mp4 RENDERS/v12_seg07.mp4

ls -lh "$OUT"
gdrive mutate upload "$OUT" --parent 18qEZuCs76BubVI6CmeiVFiYh53XHMpF6
echo "=== UPLOAD COMPLETED ==="
