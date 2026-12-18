# Cosmic Generator V9.0 Dynamic Deep Space - Musical Transients & Breathing Cosmos

Upgrade over V8.0 focused on musical responsiveness and eliminating scene monotony:
1. **Transient & Dynamic Range Engine (`src/audio/audio_analyzer.py`)**:
   - Expands stem dynamic range (`expand_dynamic_range`) so quiet verses stay calm while drops hit full intensity.
   - Extracts frame-accurate onset transients (`drums_hit`, `bass_punch`, `vocal_attack`) and harmonic `chord_change` flux.
2. **Breathing Spatial Containment & 4 Distinct Framing Modes (`src/core/deep_space_layer.py`)**:
   - The spatial containment portal breathes dynamically with `bass + tension + drums_hit` (closing to intimate black space in verses and opening wide in choruses).
   - Alternates per scene across 4 distinct vector modes (`abyss_void`, `constellation_reactive`, `pulsar_rings`, `kepler_orbits`) instead of repeating the same 4 orbits every scene.
3. **8-Bar Internal Scene Evolution (`src/core/cinema_camera.py` + `src/core/event_director.py`)**:
   - Camera choreography evolves between the first and second half of every scene, and now also drives `DEEP_SPACE_WARP` and `CONSTELLATION_WEB`.
4. **Direct Stem & Transient Coupling (`src/optics_lab/coupled_worlds.py`)**:
   - `drums_hit` injects fluid vortices and wave pulses; `chord_change` shifts thin-film interference phase and Clifford attractor geometry; `bass_punch` pulses the Kerr event horizon.

## Important Note About STEMS
This lightweight package excludes `STEMS/*.wav`. Keep your existing local `STEMS/` cache intact.
