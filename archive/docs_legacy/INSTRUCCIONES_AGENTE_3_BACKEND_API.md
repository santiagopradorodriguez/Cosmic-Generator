# INSTRUCCIONES AGENTE 3 — MÓDULO 3: BACKEND FASTAPI, PIPELINE Y RENDER PARALELO

- **Modelo recomendado:** **Hydrogen — Razonamiento `LOW`**
- **Por qué `LOW`:** Toda la arquitectura (`src/pipeline/*` y `api/*`), las firmas y los esquemas Pydantic ya están implementados y probados. Son tareas de endpoints REST, cableado de opciones y validaciones deterministas donde `LOW` vuela sin sobrediseñar.

## 1. Propiedad Estricta de Archivos (NO tocar fuera de aquí)
**SOLO** podés editar archivos dentro de:
- `src/pipeline/` (`config_presets.py`, `frame_engine.py`, `chunk_renderer.py`, `studio_service.py`)
- `api/` (`schemas.py`, `job_manager.py`, `server.py`)
- `projects/`
- `cosmic_v3.py`, `run_studio.py`, `requirements_studio.txt`
- `tests/test_mod3_backend_api.py`

**PROHIBIDO** tocar `src/audio/`, `src/core/`, `src/render/` o `web/`.

## 2. Contrato REST / SSE con el Módulo 4 (Frontend Web)
NO cambies ni rompas ninguna de estas rutas ya consumidas por `web/js/api.js`:
- `GET  /api/health`
- `GET  /api/catalog`
- `GET  /api/projects` | `POST /api/projects` | `POST /api/projects/demo-chica-lunar`
- `GET  /api/projects/{id}`
- `POST /api/projects/{id}/analyze` -> devuelve `{job_id, status, ...}`
- `POST /api/projects/{id}/reroll` -> devuelve proyecto actualizado
- `PATCH /api/projects/{id}/lyrics` -> guarda `{segments: [...]}`
- `PATCH /api/projects/{id}/scenes/{idx}` -> cambia `engine`, `overlay_engine`, `color_act`
- `POST /api/projects/{id}/scenes/{idx}/snapshot` -> devuelve `image/png` real
- `POST /api/projects/{id}/render` -> devuelve `{job_id, status, ...}`
- `GET  /api/jobs/{job_id}` y `GET /api/jobs/{job_id}/events` (SSE `text/event-stream`)
- `GET  /api/projects/{id}/media/{kind}` (`audio`, `vocals`, `cover`, `render?filename=...`)
- Estáticos: `/static` -> `web/` y `/fonts` -> `assets/fonts/`

## 3. Tareas Concretas de Este Módulo (Máximo ROI)
1. **Outro Branding Card opcional (3 segundos al final del Master/Reel):**
   - En `src/pipeline/frame_engine.py` agregar un helper limpio `draw_outro_card_overlay(frame_bgr, title, artist, cover_path=None, alpha=1.0)` y exponer el flag booleano opcional `outro_card: bool = False` en `RenderRequest` (`api/schemas.py`) y `render_target_modular` (`chunk_renderer.py`) para los últimos `3.0 s` del video.
2. **Endpoint de exportación de JSON / Preset del proyecto (`GET /api/projects/{id}/export-config`):**
   - Agregar endpoint GET en `api/server.py` que devuelva el `project_meta.json` + `director_plan.json` descargable para respaldo o uso CLI.
3. **Validación segura de subida de archivos:**
   - Validar extensiones permitidas en `POST /api/projects` (audio `.wav/.flac/.mp3/.ogg/.m4a`, letras `.lrc/.json/.txt`, imágenes `.png/.jpg/.jpeg/.webp`) devolviendo HTTP `400` claro si llega un archivo inválido.
4. **Tests obligatorios:**
   - Correr `tests/test_mod3_backend_api.py` y `python cosmic_v3.py projects/chica_lunar_v3_auto.json --audit-only`.

## 4. Comando de Verificación Obligatorio (debe devolver exit code 0)
```bash
python tests/test_mod3_backend_api.py
```
