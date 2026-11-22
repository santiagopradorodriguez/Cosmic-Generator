# Cosmic Generator V3.0 Pro — Edición Rebeldía Cósmica

Upgrade integral de arquitectura visual, física y de mastering sobre Cosmic Generator V2.

## Novedades Clave V3.0 Pro
1. **Motor Cinematográfico (`src/render/stable/render_v3_cinema.py`)**:
   - **Relieve 3D Blinn-Phong + Fresnel** sobre simulaciones escalares (`GS`, `WAVE`, `KS`, `GPE`, `CH`, `OK`, `KDV`, `CPPN`): la física deja de verse como mapa de calor plano y luce como líquido metálico/tinta bioluminiscente.
   - **Nuevo motor nativo `MOIRE_TUNNEL`** a resolución completa (ondas ópticas hipnóticas estilo *If Not Now, Then When?*).
   - **Atractor de `CLIFFORD` real en Numba** (Flame Fractal de alta nitidez).
   - **Símbolos procedimentales de *"Chica Lunar"***: Orbe Negro (Acto 1), Líneas Tangentes curvándose por gravedad (Acto 2) y Eclipse Lunar Negro + Hipercubo 3D rotando (Acto 3).
   - **Mastering ACES Filmic (`src/core/cinema_postfx.py`)**: halación 16mm, bloom piramidal sin quemado a blanco, aberración cromática radial óptica, grano de luminancia y cadencia opcional a **12 fps** (estética animación 2D indie).
   - **1 sola pasada FFmpeg (`FFmpegPipeWriter`)**: H.264 `CRF 16` + audio `AAC 320k`, eliminando la doble compresión destructiva en `mp4v`.
2. **Escenario 2.5D de Personajes (`src/core/stage_25d.py`)**:
   - Cargá tus propias ilustraciones en `assets/chica_lunar/` (`protagonist.png`, `lunar_girl.png`, `eclipse.png`) y animálas con *squash & stretch*, ondulación *rubber-hose* y ecos de delay vocal sin que muten jamás.
3. **Analizador Musical V3 (`src/audio/audio_analyzer.py`)**:
   - Envolventes analógicas Attack/Release separadas por banda (`sub_kick`, `mid_vocal`, `air_high`) + fase continua de beat (`beat_phase`).
4. **Puente a Blender 4.x (`src/core/blender_bridge.py`)**:
   - Genera `blender_export/blender_chica_lunar_scene.py` con tus envolventes de audio, personajes 2.5D en profundidad Z real, fondo físico y audio FLAC en el Sequencer.
5. **7 Bugs Críticos de V2 Corregidos**:
   - Inversión RGB->BGR en todos los colormaps.
   - Damping roto en `WAVE` (`0.1` -> `0.992`).
   - `CLIFFORD` que no iteraba sus ecuaciones.
   - Sopa de 12 efectos simultáneos + blur VHS destructivo.
   - Marca de agua forzada (`es_freemium = False`).
   - Crash de `app.py` al faltar `logo.jpg` / PNG y checkbox `e12` de ProjectM desconectado.
   - Limpieza de archivos duplicados/vacíos en `src/utils/`.

## Uso Rápido
- **Con tu Agente:** pegale directamente el archivo `INSTRUCCIONES_AGENTE_V3.txt`.
- **Interfaz Web (Streamlit):**
  ```bash
  streamlit run app.py
  ```
  Abrí la pestaña **"Estudio Cinema V3 (Chica Lunar Pro)"** para sacar previews de 1 frame, cargar tus personajes, renderizar en 1080p o exportar a Blender.
- **Línea de comandos directa (Preset Chica Lunar):**
  ```bash
  python src/render/stable/render_v3_cinema.py "master chica lunar nuevo.flac" --preset presets_json/chica_lunar_official.json --output RENDERS/Chica_Lunar_V3.mp4
  ```
