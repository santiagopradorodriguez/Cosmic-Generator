# Cosmic Generator V5.0 Pro — Edición Cinematográfica Blender 5.x + Stems + Kinetic Typography

## Novedades Principales de V5.0 Pro
1. **Blender 5.x / 4.x Cinematográfico (`src/core/blender_bridge.py`)**:
   - **Geometry Nodes reales**: Túnel Fractal 3D deformado por Ruido 4D + `bass`/`drums` y Anillos Orgánicos Tangentes en GN.
   - **Shaders Procedurales Avanzados**: Eclipse 3D Obsidiana (Voronoi Distance-to-Edge + Fresnel + 4D Noise), Tesseract y Túnel con Wave + Fresnel bioluminiscente, y Mundo Nebulosa 4D + Estrellas Voronoi.
   - **Cámara Cinematográfica**: Depth of Field real (`use_dof = True`) con foco dinámico por Acto, curvas `BEZIER` suavizadas + modificador F-Curve `NOISE` orgánico y cambios dramáticos de ángulo.
   - **Personajes 2.5D Orgánicos**: Mallas subdivididas `16x16` con deformación `WAVE` (`vocals`) + `SIMPLE_DEFORM` (`other`) + Rim-Lights `SPOT` dedicados por personaje + fondo curvo envolvente.
   - **Perfil "Sin GPU Dedicada" (`INTEGRATED_FAST`)**: Auto-detección de hardware, 10 samples EEVEE Next, nebulosa procedural sin volumétricos pesados (3x–4x más rápido en GPU integrada/CPU), manteniendo todos los fixes de **Blender 5.3** (`media_type="VIDEO"`, `compositing_node_group` y `sequence_editor.strips`).
2. **Lyrics Profesionales Sincronizadas al Stem Vocal (`src/audio/motor_lyrics.py`)**:
   - Alineación automática palabra por palabra y **subdivisión silábica** sobre `vocals.wav` (`stable-ts` / `faster-whisper` / `whisper` / DSP vocal fallback).
   - **8 Estilos de Kinetic Typography** con doble trazo, relleno degradado vertical, partículas vocales, deformación líquida al bajo y composición espacial 2.5D/3D (`kinetic_word_pop`, `syllable_pulse`, `spatial_orbit_3d`, `liquid_acid_v5`, etc.).
3. **Separación Automática en 4 Stems (`src/audio/stems_manager.py` + `src/audio/audio_analyzer.py`)**:
   - Caché automática en `STEMS/htdemucs/<track>/` (`drums`, `bass`, `vocals`, `other`) con fallback DSP 4-bandas.
   - Routing multi-instrumento real tanto en `render_v5_pro.py` como en las curvas JSON exportadas a Blender 5.x.

## Comandos Rápidos
- **Interfaz Estudio V5:** `streamlit run app.py`
- **Render V5 con Auto-Stems + Auto-Align Lyrics:**
  ```bash
  python src/render/stable/render_v5_pro.py "master chica lunar nuevo.flac" --auto-stems --auto-align-lyrics --lyrics-file presets_json/chica_lunar_lyrics.lrc --lyrics-style kinetic_word_pop --output RENDERS/Chica_Lunar_V5.mp4
  ```
- **Render Headless en Blender 5.3+ (Perfil Sin GPU Dedicada):**
  ```bash
  blender -b --python blender_export/blender_chica_lunar_v5.py -- --save-blend blender_export/chica_lunar_v5.blend --render-out RENDERS/Chica_Lunar_BLENDER_V5.mp4 --render-anim
  ```
