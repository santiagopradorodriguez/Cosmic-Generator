#!/bin/bash
set -e
PYTHON="../venv/bin/python"
AUDIO="master chica lunar nuevo.flac"
OUT="RENDERS/Chica_Lunar_V12_1_PREVIEW_0s_210s.mp4"

$PYTHON src/utils/concat_v12_clean.py \
    --audio "$AUDIO" \
    --output "$OUT" \
    RENDERS/v12_seg01.mp4 RENDERS/v12_seg02.mp4 RENDERS/v12_seg03.mp4 RENDERS/v12_seg04.mp4 \
    RENDERS/v12_seg05.mp4 RENDERS/v12_seg06.mp4 RENDERS/v12_seg07.mp4 RENDERS/v12_seg08.mp4 \
    RENDERS/v12_seg09.mp4 RENDERS/v12_seg10.mp4 RENDERS/v12_seg11.mp4 RENDERS/v12_seg12.mp4 \
    RENDERS/v12_seg13.mp4 RENDERS/v12_seg14.mp4 RENDERS/v12_seg15.mp4 RENDERS/v12_seg16.mp4 \
    RENDERS/v12_seg17.mp4 RENDERS/v12_seg18.mp4 RENDERS/v12_seg19.mp4 RENDERS/v12_seg20.mp4 \
    RENDERS/v12_seg21.mp4

ls -lh "$OUT"
gdrive mutate upload "$OUT" --parent 18qEZuCs76BubVI6CmeiVFiYh53XHMpF6
