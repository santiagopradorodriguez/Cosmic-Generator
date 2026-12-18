# Cosmic Generator V12.0 Cyberpunk Cinema - Artistic Typography & Zero-Lag Playback

Built directly from real review of the V11 full preview (`Chica_Lunar_V11_PREVIEW_0s_190s.mp4`):

## 1. Zero-Lag Video & Audio Pipeline (`src/core/video_utils.py`, `src/utils/concat_v12_clean.py`)
- **H.264 VBV Rate Control**: Switches from uncapped CRF 16 (which spiked to 60-90 Mbps and stalled players on particle scenes & transitions) to studio-compliant `-crf 18 -maxrate 14M -bufsize 28M -profile:v high -level:v 4.1 -g 48 -bf 2 -movflags +faststart`.
- **Zero Audio Stutter on Chunked Renders**: Supports `--no-audio` on segment renders + `src/utils/concat_v12_clean.py` to concatenate silent video chunks and mux the master `.flac` audio ONCE continuously from `0.000` (eliminating AAC priming-delay clicks/stutters).
- **Live Moving Transitions + Clean Text Layering**: Outgoing `transition_buf` stays in motion during 6-8 frame transitions (no frozen frame stutter), caches the clean scene before lyrics, and draws lyrics AFTER `TransitionEngine.blend()` so text never smears across cuts.

## 2. Artistic Cyberpunk & Sci-Fi Typography (`src/audio/motor_lyrics.py` + 4 New Fonts)
Four new bundled artistic fonts (`Cyber_Speed_Italic.ttf`, `Cyber_Terminal_Bold.ttf`, `Cyber_Oblique_Mono.ttf`, `Retro_AvantGarde.otf`) and 4 artistic styles:
- `cyberpunk_hud` (Default): Electric bicromatic gradient + internal CRT scanlines + brief cipher-glitch glyph reveal on entry + 1px futuristic HUD corner brackets + live telemetry + segmented vocal bar.
- `cyberpunk_neon_hollow`: Hollow glowing neon wireframes that fill with solid chrome light on each sung word + beat-driven offset neon echo.
- `kinetic_editorial_split`: Asymmetric editorial hierarchy with wide-tracked connectors and 1.48x speed-italic accent focal words flanked by diagonal slashes.
- `retro_chrome_70s`: 1970s metallic chrome horizon gradient inside letters + crisp horizontal anamorphic streak.

## 3. Higher Artistic Cohesion (`src/core/event_director.py`, `cinema_postfx.py`, `phenomena_fx.py`)
- Curated elite engine pool (removed flatter `WAVE`, `LENIA`, `MOIRE_TUNNEL` from automatic rotation).
- Cohesive 3-act color palettes, new `cyber_slice` neon scanline transition, and crisp horizontal `anamorphic_flare` on intense chorus drum hits.

## Important Notice About STEMS
This lightweight ZIP excludes `STEMS/*.wav`. Preserve your existing local `STEMS/` cache when updating.
