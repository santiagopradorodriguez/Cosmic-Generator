#!/bin/bash
set -e
PYTHON="../venv/bin/python"
AUDIO="master chica lunar nuevo.flac"
OUT="RENDERS/Chica_Lunar_V12_1_PREVIEW_40s_65s_VERIFICACION_LETRAS.mp4"

$PYTHON src/utils/concat_v12_clean.py \
    --audio "$AUDIO" \
    --audio-start 40.0 \
    --output "$OUT" \
    RENDERS/v12_seg05.mp4 RENDERS/v12_seg06.mp4 RENDERS/v12_seg07.mp4

ls -lh "$OUT"
gdrive mutate upload "$OUT" --parent 18qEZuCs76BubVI6CmeiVFiYh53XHMpF6
