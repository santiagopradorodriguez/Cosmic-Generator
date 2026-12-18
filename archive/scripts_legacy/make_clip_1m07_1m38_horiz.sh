#!/bin/bash
set -e
PYTHON="../venv/bin/python"
FFMPEG="$($PYTHON -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())")"

INPUT="RENDERS/Chica_Lunar_V12_1_PREVIEW_0s_210s.mp4"
OUT="RENDERS/Chica_Lunar_V12_1_CLIP_1m07_1m38_HORIZONTAL.mp4"

"$FFMPEG" -y -ss 67 -t 31 -i "$INPUT" -c copy "$OUT"
ls -lh "$OUT"
gdrive mutate upload "$OUT" --parent 18qEZuCs76BubVI6CmeiVFiYh53XHMpF6
