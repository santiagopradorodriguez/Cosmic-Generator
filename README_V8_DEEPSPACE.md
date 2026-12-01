# Cosmic Generator V8.0 Deep Space Cinema - Sharp Physics & Monumental Lyrics

Built from real visual review of V7 full renders and cinema references (Steven Wilson - *The Overview: Perspective* / *Objects: Meanwhile*).

## Important Note About STEMS Folder
This distribution package intentionally **excludes `STEMS/*.wav`** (~80 MB of Demucs audio files) to keep the archive lightweight.
- When merging/updating your local workspace, **KEEP your existing local `STEMS/` folder** (do NOT overwrite or delete `STEMS/htdemucs/`).
- If you run on a fresh song without cached stems, pass `--auto-stems` and `stems_manager.py` will automatically separate and cache the 4 stems (`drums`, `bass`, `vocals`, `other`).

## What Changed in V8.0 Deep Space Cinema
1. **Native 1080p Vector Deep Space Layer (`src/core/deep_space_layer.py`)**
   - Razor-sharp native-resolution astrophysics over true `#000000` space: 3D perspective starfield with beat-driven warp streaks, 1px constellation webs (`Objects: Meanwhile` style), and precision Keplerian orbital rings.
   - Two new native-resolution engines (`DEEP_SPACE_WARP`, `CONSTELLATION_WEB`) + **Spatial Aperture Containment** (`space_containment=0.60`) framing PDE simulations inside deep black space.
2. **Elimination of Blur, Glare & Edge Ghosting**
   - Chromatic aberration set to `0.0` by default (optional slider `0.0-3.0`), fisheye kick warp set to `0.0`, tighter HDR bloom threshold (`0.72`), recalibrated `OPTICS_OIL_SLICK` exposure (no milky blowout), and fine grain (`0.025`).
   - `EventDirector V8`: Longer majestic scenes (`14-26s`), sharp engine pool, and **Sprites 2.5D OFF by default** (`enable_stage_25d=False`).
3. **Imposing Centered Lyrics V8 (`src/audio/motor_lyrics.py` + `assets/fonts/`)**
   - Rendered **ABOVE post-FX & camera** by default (`lyrics_above_master=True`) for razor-sharp edges and zero chromatic aberration.
   - Centered by default (`Centro`, selectable `Centro`/`Abajo`/`Arriba`) with **6 bundled studio fonts** in `assets/fonts/`.
   - 3-layer anti-glare contrast: adaptive invisible radial dimmer + crisp architectural dark outline + clean drop shadow.
   - 3 new progressive styles: `letter_reveal` (default), `word_mask_rise`, `monumental_split`.

## Quick Commands
```bash
streamlit run app.py
```
```bash
python src/render/stable/render_v8_deepspace.py "master chica lunar nuevo.flac"   --event-direct --auto-stems   --lyrics-file presets_json/chica_lunar_aligned_v63.json   --lyrics-style letter_reveal --lyrics-pos Centro --lyrics-font monumental_display   --camera-mode auto --camera-intensity 0.8   --space-containment 0.60 --ca-strength 0.0   --start-sec 52 --duration 15   --width 1920 --height 1080 --fps 24 --posterize-fps 0 --crf 16   --output RENDERS/Chica_Lunar_V8_PILOT_1080p.mp4
```
