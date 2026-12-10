# INSTRUCCIONES AGENTE 2 — MÓDULO 2: MOTOR VISUAL (22 MOTORES), MULTI-STEM Y CÁMARA 3D

- **Modelo recomendado:** **Hydrogen — Razonamiento `MEDIUM`**
- **Por qué `MEDIUM`:** Involucra homografía 3D (`cinema_camera.py`), shaders PDE/Fresnel (`pde_art_shaders.py`, `auteur_worlds.py`, `coupled_worlds.py`), compositor óptico multi-stem (`multistem_compositor.py`) y programación dinámica Viterbi (`synesthetic_ai_brain.py`).

## 1. Propiedad Estricta de Archivos (NO tocar fuera de aquí)
**SOLO** podés editar archivos dentro de:
- `src/core/` (**EXCEPTO** `src/core/neural_manifold.py`, que pertenece al Módulo 1)
- `src/optics_lab/`
- `src/render/`
- `src/ai/`
- `src/utils/`
- `assets/`
- `tests/test_mod2_visual_engine.py`

**PROHIBIDO** tocar `src/audio/`, `src/core/neural_manifold.py`, `src/pipeline/`, `api/` o `web/`.

## 2. Contrato de Interfaces (NO romper firmas públicas)
Los Módulos 3 y 4 dependen de estas firmas exactas:
1. `core.synesthetic_ai_brain.ALL_20_ENGINES` (lista de los 22 motores activos) y `compose_v3_synesthetic_plan(audio_data, fps, duration, allowed_engines=None, lyrics_segments=None, use_ai_director=False, save_plan_path=None, seed=None) -> dict` (debe incluir `bpm`, `bar_count`, `duration`, `seed`, `auto_color`, `sections`, `timeline`, `events`, `audit`).
2. `core.multistem_compositor`: `pick_hybrid_overlay_engine`, `split_stems_for_layers`, `split_palette_for_layers`, `composite_multistem_layers`.
3. `core.cinema_camera.CinemaCamera(width, height, intensity)` con `.step_and_apply(..., section_role=...)` y `.on_scene_cut(hard=...)`.
4. `core.auteur_fx`: `compute_4act_palette`, `seed_engine_from_prev_frame`, `apply_analog_cel_70s`, `apply_shared_rack_focus`, `compute_time_dilation`.
5. `core.auteur_worlds.AUTEUR_WORLDS_V34` (`SYNAPTIC_ORIGAMI`, `PRISMATIC_CRYSTAL_CAUSTICS`).
6. `core.palette_engine`: `COMMERCIAL_PRESETS`, `LockedPaletteEngine`, `extract_palette_from_cover`.

## 3. Tareas Concretas de Este Módulo (Máximo ROI)
1. **Acabado Analógico 16mm real en `apply_analog_cel_70s` (`src/core/auteur_fx.py`):**
   - Sumar **gate weave sutil** (micro-oscilación orgánica de proyector `±1.2 px` en `x/y` sin exponer bordes negros, usando `BORDER_REFLECT_101`) y **halation cálida** suave en bordes de alto brillo para que `--art-mode analog_cel` tenga look de película 16mm real.
2. **Protección total de legibilidad en `Act III` y `GS`:**
   - Asegurar en `src/core/synesthetic_ai_brain.py` y `src/core/auteur_fx.py` que `act_3_singularity` nunca se dispare en estribillos ni lave de claro/beige el fondo debajo de voces activas.
3. **Verificación de calidad visual de los 22 motores (16:9 y 9:16):**
   - Confirmar que **0 pares prohibidos** puedan salir del compositor multi-stem (`LIGHT_GATE_TUNNEL` y `MOIRE_TUNNEL` nunca con `QUANTUM_ORBITALS` ni `PRISMATIC_CRYSTAL`; `KS` Kuramoto-Sivashinsky siempre 100% puro).
   - Confirmar **0 bordes negros** en `CinemaCamera` (margen `>= 11 px`) y **0 gotas cuadradas** en `coupled_worlds.py`.
4. **Tests obligatorios:**
   - Correr `tests/test_mod2_visual_engine.py` y verificar que pase 100% sin errores.

## 4. Comando de Verificación Obligatorio (debe devolver exit code 0)
```bash
python tests/test_mod2_visual_engine.py
```
