# INSTRUCCIONES AGENTE 4 — MÓDULO 4: WEB FRONTEND COMERCIAL (ZERO-CDN) Y ENSAMBLAJE

- **Modelo recomendado:** **Hydrogen — Razonamiento `LOW`**
- **Por qué `LOW`:** Trabajo puramente de interfaz HTML/CSS/JS modular sobre un contrato API fijo y ya funcionando. En `LOW` es rápido, limpio y respeta la estructura sin inventar librerías externas.

## 1. Propiedad Estricta de Archivos (NO tocar fuera de aquí)
**SOLO** podés editar archivos dentro de:
- `web/` (`index.html`, `styles.css`, `js/api.js`, `js/app.js`, `js/sync_editor.js`, `js/timeline_view.js`)
- `tests/test_mod4_web_frontend.py`

**REGLA CRÍTICA DE DISEÑO (BLOQUEANTE):**
- **PROHIBIDO usar cualquier CDN externo (`https://cdn.tailwindcss.com`, `https://fonts.googleapis.com`, etc.).**
- Todo el CSS debe estar 100% en `/static/styles.css` y las fuentes en `/fonts/*.ttf` para que la web se vea impecable incluso sin internet o dentro de navegadores embebidos de IDE.

## 2. Tareas Concretas de Este Módulo (Máximo ROI)
1. **Vista Comercial "Planes & Precios" integrada en modal limpio (sin ensuciar la cabina):**
   - Agregar un botón discreto en la barra superior (`💎 Planes`) que abra un modal oscuro *glass* con la escalera comercial de 3 niveles:
     - **Free Preview ($0):** Preview 28s en 720p + Editor Sync-Lock 20ms + 2 Re-rolls.
     - **Single Release Pack ($49 — Destacado):** Master 1080p 16:9 + Reel 9:16 + Spotify Canvas 8s sin marca de agua + Modo Analog Cel 70s.
     - **Studio / Sello Pro ($179/mes):** 6 Release Packs/mes + Stems limpios de estudio + Marca blanca.
2. **Atajos de teclado pro en el Editor Sync-Lock 20ms (`web/js/sync_editor.js`):**
   - Cuando hay una palabra seleccionada (y no se está escribiendo dentro del `<input>`):
     - `Space`: Play / Pause del audio.
     - `ArrowLeft` / `ArrowRight`: correr la palabra seleccionada `-20 ms` / `+20 ms`.
     - `KeyS` (con `Ctrl/Cmd`): guardar cambios en disco (`PATCH /lyrics`).
3. **Toggle de Outro Card & Botón "Exportar Config JSON" en la pestaña 3 (`Director & Export`):**
   - Conectar el checkbox `Outro Card (3s final)` al payload de `POST /render` (`outro_card: true/false`) y un botón para descargar `GET /api/projects/{id}/export-config` (si el endpoint está presente en el Módulo 3).
4. **Verificación final de ensamblaje completo:**
   - Correr primero `python tests/test_mod4_web_frontend.py` y, cuando los 4 módulos estén juntos en la misma carpeta, correr `python ensamblar_y_verificar.py`.

## 3. Comando de Verificación Obligatorio (debe devolver exit code 0)
```bash
python tests/test_mod4_web_frontend.py
python ensamblar_y_verificar.py
```
