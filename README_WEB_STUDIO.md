# Cosmic-Generator V4.0 — Web Studio Modular (Fase 1)

Arquitectura modular conectada directamente a tu motor fisico **V3.8.3 Sync-Lock** (22 motores Fresnel/PDE, compositor Multi-Stem de doble capa, camara 3D cero-bordes y alineacion CTC 20 ms).

## Estructura Modular

- `src/pipeline/` — **Motor desacoplado** (compartido por CLI y Web API):
  - `config_presets.py`: perfiles de exportacion (`preview`, `master_16x9`, `reel_9x16`, `spotify_canvas`, `all`), perfiles de neon, resolucion de paletas y deteccion prioritaria de stems vocales limpios (`STEMS/04_Voces.wav`).
  - `frame_engine.py`: composicion completa por frame (Multi-Stem base/overlay, 4-Act Color Arc, Camara 3D cero-bordes, Analog Cel 70s, Rack-Focus).
  - `chunk_renderer.py`: **render paralelo por chunks alineados a cortes de escena** (`multiprocessing` + `ffmpeg -f concat` + muxing AAC 320k) con progreso en vivo.
  - `studio_service.py`: gestor de workspaces en disco (`STUDIO_PROJECTS/<id>/`), analisis, re-roll instantaneo de semilla y edicion Sync-Lock.
- `api/` — **Backend FastAPI**:
  - `schemas.py`, `job_manager.py` (cola + SSE `/api/jobs/{id}/events`), `server.py`.
- `web/` — **Frontend Modular Comercial (Dark-Glass)**:
  - `index.html`, `styles.css`, `js/api.js`, `js/sync_editor.js`, `js/timeline_view.js`, `js/app.js`.

## Inicio Rapido

```bash
# 1. Instalar dependencias del Web Studio (una sola vez):
pip install -r requirements_studio.txt

# 2. Levantar el Web Studio en http://127.0.0.1:8000 :
python run_studio.py
```

## Uso CLI con Render Paralelo (`--workers`)

```bash
python cosmic_v3.py projects/chica_lunar_v3_auto.json --target preview --realign-lyrics --vocals-wav "STEMS/04_Voces.wav" --workers 4
```
