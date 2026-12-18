# Cosmic Generator V7.0 Cinema - Synesthetic Physics & Optical Animation Engine

Production upgrade over V6.2 focused specifically on animation fluidity, optical color fidelity, camera motion physics, and shader-grade procedural overlays.

## What Changed in V7.0 Cinema
1. **2nd-Order Spring-Damper Virtual Camera (`src/core/cinema_camera.py`)**
   - Adds smooth dolly push-ins, orbital sway, harmonic Dutch tilt, and elastic drum-transient zoom punches across all 23 physics/optical engines.
   - Six choreography modes (`auto`, `drift_float`, `slow_push_in`, `orbital_sway`, `elastic_punch`, `tunnel_dive`, `static`) exposed in both CLI (`--camera-mode`, `--camera-intensity`) and Streamlit Step 5.
2. **Elimination of Double Mastering & Color Washing on Optical Engines**
   - `src/optics_lab/coupled_worlds.py` supports `skip_finish=True` so `OPTICS_OIL_SLICK`, `OPTICS_CAUSTICS`, and `OPTICS_QUANTUM_KERR` run ACES Filmic, bloom, halation, and vignette exactly once.
   - `CinemaPostFX.master_grade()` adds `preserve_optical_color=True` so curated palettes and thin-film interference are never overwritten by flat monochrome act tints or Canny edges.
3. **Automatic Engine Pre-Warming (`_ensure_engine_warmed`)**
   - Iterative simulations (`GS`, `LBM`, `LENIA`, `KS`, `CHAOS`, `COUPLED_OIL_SLICK`, and all `OPTICS_*` worlds) automatically pre-evolve on first entry, eliminating cold-start pop-in frames on scene cuts.
4. **Shader-Grade Optical Phenomena (`src/core/phenomena_fx.py`)**
   - Replaces flat OpenCV circles/ellipses/cubes with:
     - **True 4D Tesseract** (16 vertices, 32 edges, `XW`/`YZ`/`ZW` 4D plane rotations, stereographic projection, depth-sorted luminance, vertex energy flares).
     - **Gravitational Eclipse** (Schwarzschild/Kerr deflection lensing + turbulent multi-harmonic plasma corona + Doppler beaming).
     - **Harmonic Plasma Tangent Ribbons** (4 silky glowing plasma strands curving magnetically toward a convergence flare).
     - **Volumetric Chromatic Corona Ring** (radial R/G/B dispersion ring + rotating plasma rays).
5. **Three New Cinema Transitions (`src/core/cinema_postfx.py` + `src/core/event_director.py`)**
   - `liquid_dissolve`: Multi-octave fluid melt frontier with luminous rim.
   - `zoom_whip`: Velocity-ramped whip zoom with directional radial blur.
   - `luma_burn`: Analog 16mm film exposure burn dissolve.
   - `EventDirector` matches transitions to musical energy jumps (`zoom_whip`/`luma_burn` on drops, `liquid_dissolve`/`palette_morph` on calm transitions).
6. **Fluid Native Motion & Cleaner Secondary Engines**
   - Native 24/30/60 fps fluid motion by default (`posterize_fps=0`, 12 fps remains optional).
   - 3D perspective Moire tunnel (`v = 1/r`, depth fog, iridescent palette harmonization).
   - Vectorized 12,000-particle `CLIFFORD` Flame Fractal (~10x faster), dual-radius bokeh `CHAOS` (Aizawa 3D), percentile auto-exposure across scalar fields, and removal of intrusive raw Boids dot overlays.

## Quick Commands
- Launch Studio UI:
  ```bash
  streamlit run app.py
  ```
- Render 15s V7 Cinema Pilot with Event Director + Stems + Aligned Lyrics:
  ```bash
  python src/render/stable/render_v7_cinema.py "master chica lunar nuevo.flac" --event-direct --auto-stems --lyrics-file presets_json/chica_lunar_aligned_v63.json --lyrics-style cinema_editorial --camera-mode auto --camera-intensity 1.0 --start-sec 65 --duration 15 --width 1280 --height 720 --fps 24 --posterize-fps 0 --output RENDERS/pilot_v7_cinema.mp4
  ```
- Full 1080p Master Render:
  ```bash
  python src/render/stable/render_v7_cinema.py "master chica lunar nuevo.flac" --event-direct --auto-stems --lyrics-file presets_json/chica_lunar_aligned_v63.json --lyrics-style cinema_editorial --camera-mode auto --width 1920 --height 1080 --fps 24 --posterize-fps 0 --crf 16 --output RENDERS/master_v7_1080p.mp4
  ```
