#!/bin/bash
set -e
PYTHON="../venv/bin/python"
FFMPEG="$($PYTHON -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())")"

INPUT="RENDERS/Chica_Lunar_V12_1_PREVIEW_0s_210s.mp4"
OUT="RENDERS/Chica_Lunar_V12_1_STORY_VERTICAL_9x16.mp4"

# 25s fragment (55s to 80s: chorus + drop + cyberpunk typography)
# Background: 9:16 blurred & darkened cosmic fill; Foreground: 1:1 center crop (1080x1080) so zero lyrics get clipped
"$FFMPEG" -y -ss 55 -t 25 -i "$INPUT" \
  -filter_complex "[0:v]split=2[bg][fg];[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:5,eq=brightness=-0.12[bg_blur];[fg]crop=1080:1080:(iw-1080)/2:0[fg_sq];[bg_blur][fg_sq]overlay=(W-w)/2:(H-h)/2[v]" \
  -map "[v]" -map 0:a \
  -c:v libx264 -profile:v high -level:v 4.1 -crf 18 -maxrate 10M -bufsize 20M -pix_fmt yuv420p -movflags +faststart \
  -c:a aac -b:a 256k \
  "$OUT"

ls -lh "$OUT"
gdrive mutate upload "$OUT" --parent 18qEZuCs76BubVI6CmeiVFiYh53XHMpF6
