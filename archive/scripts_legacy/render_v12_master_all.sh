#!/bin/bash
set -e

DIR="/home/antigravity/santiagopradorodriguez/Cosmic-Generator/cosmic_generator_v12_1_cyberpunk"
cd "$DIR"

PYTHON="../venv/bin/python"
SCRIPT="src/render/stable/render_v12_cyberpunk.py"
AUDIO="master chica lunar nuevo.flac"
COMMON="--event-direct --auto-stems --lyrics-file presets_json/chica_lunar_aligned_v63.json --lyrics-style cyberpunk_modular_neon --lyrics-pos Centro --lyrics-font cyber_modular_block --camera-mode auto --camera-intensity 1.15 --space-containment 0.55 --ca-strength 0.0 --crf 18 --width 1920 --height 1080 --fps 24 --posterize-fps 0 --no-audio"

mkdir -p RENDERS

render_chunk() {
    local start=$1
    local dur=$2
    local out=$3
    if [ ! -f "RENDERS/$out" ]; then
        echo "=== [$(date +'%T')] Rendering $out ($start s, $dur s) ==="
        $PYTHON $SCRIPT "$AUDIO" $COMMON --start-sec "$start" --duration "$dur" --output "RENDERS/$out"
    else
        echo "=== [$(date +'%T')] Skipping $out (already exists) ==="
    fi
}

# 23 chunks of 10s (last chunk 8s for total 228.0s)
render_chunk 0 10 v12_seg01.mp4
render_chunk 10 10 v12_seg02.mp4
render_chunk 20 10 v12_seg03.mp4
render_chunk 30 10 v12_seg04.mp4
render_chunk 40 10 v12_seg05.mp4
render_chunk 50 10 v12_seg06.mp4
render_chunk 60 10 v12_seg07.mp4
render_chunk 70 10 v12_seg08.mp4
render_chunk 80 10 v12_seg09.mp4
render_chunk 90 10 v12_seg10.mp4
render_chunk 100 10 v12_seg11.mp4
render_chunk 110 10 v12_seg12.mp4
render_chunk 120 10 v12_seg13.mp4
render_chunk 130 10 v12_seg14.mp4
render_chunk 140 10 v12_seg15.mp4
render_chunk 150 10 v12_seg16.mp4
render_chunk 160 10 v12_seg17.mp4
render_chunk 170 10 v12_seg18.mp4
render_chunk 180 10 v12_seg19.mp4
render_chunk 190 10 v12_seg20.mp4
render_chunk 200 10 v12_seg21.mp4
render_chunk 210 10 v12_seg22.mp4
render_chunk 220 8 v12_seg23.mp4

echo "=== [$(date +'%T')] All 23 video chunks rendered. Concatenating with master audio... ==="
$PYTHON src/utils/concat_v12_clean.py \
    --audio "$AUDIO" \
    --output RENDERS/Chica_Lunar_V12_1_MASTER_1080p.mp4 \
    RENDERS/v12_seg01.mp4 RENDERS/v12_seg02.mp4 RENDERS/v12_seg03.mp4 RENDERS/v12_seg04.mp4 \
    RENDERS/v12_seg05.mp4 RENDERS/v12_seg06.mp4 RENDERS/v12_seg07.mp4 RENDERS/v12_seg08.mp4 \
    RENDERS/v12_seg09.mp4 RENDERS/v12_seg10.mp4 RENDERS/v12_seg11.mp4 RENDERS/v12_seg12.mp4 \
    RENDERS/v12_seg13.mp4 RENDERS/v12_seg14.mp4 RENDERS/v12_seg15.mp4 RENDERS/v12_seg16.mp4 \
    RENDERS/v12_seg17.mp4 RENDERS/v12_seg18.mp4 RENDERS/v12_seg19.mp4 RENDERS/v12_seg20.mp4 \
    RENDERS/v12_seg21.mp4 RENDERS/v12_seg22.mp4 RENDERS/v12_seg23.mp4

ls -lh RENDERS/Chica_Lunar_V12_1_MASTER_1080p.mp4

echo "=== [$(date +'%T')] Uploading Master to Google Drive... ==="
gdrive mutate upload RENDERS/Chica_Lunar_V12_1_MASTER_1080p.mp4 --parent 18qEZuCs76BubVI6CmeiVFiYh53XHMpF6
echo "=== [$(date +'%T')] MASTER V12.1 CYBERPUNK COMPLETED AND UPLOADED ==="
