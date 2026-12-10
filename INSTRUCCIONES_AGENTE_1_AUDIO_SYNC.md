# INSTRUCCIONES AGENTE 1 — MÓDULO 1: AUDIO, STEMS Y SYNC-LOCK 20 ms

- **Modelo recomendado:** **Hydrogen — Razonamiento `MEDIUM`**
- **Por qué `MEDIUM`:** Trabaja sobre alineación fonética CTC Viterbi a 20 ms, normalización del español, fronteras acústicas de frases y validación de superposición tipográfica. En `LOW` pueden filtrarse bugs de off-by-one o frases recortadas.

## 1. Propiedad Estricta de Archivos (NO tocar fuera de aquí)
**SOLO** podés editar archivos dentro de:
- `src/audio/` (`word_aligner_v35.py`, `audio_analyzer.py`, `lyric_synesthetic_brain.py`, `lyrics_kinetic_v3.py`, `lyrics_v2.py`, `stems_manager.py`, etc.)
- `src/core/neural_manifold.py`
- `presets_json/`
- `tests/test_mod1_audio_sync.py`

**PROHIBIDO** tocar `src/core/*` (excepto `neural_manifold.py`), `src/pipeline/`, `api/` o `web/`.

## 2. Contrato de Interfaces (NO romper firmas públicas)
Los Módulos 2 y 3 importan exactamente estas funciones/clases — mantené sus firmas y tipos de retorno 100% compatibles:
1. `audio.word_aligner_v35.ensure_precision_word_timestamps(lyrics_path, vocals_wav, cache_dir=None, force_realign=False, language="es") -> tuple[str, dict]`
2. `audio.word_aligner_v35.repair_ctc_segments_cohesion(segments, max_orphan_gap_s=2.2, split_silence_gap_s=3.5) -> tuple[list, dict]`
3. `audio.lyrics_v2.validate_and_load_lyrics(path) -> tuple[list, list]`
4. `audio.lyric_synesthetic_brain.LyricSynestheticBrain(lyrics_path, audio_data, fps, visual_plan=None, save_plan_path=None)`
5. `audio.lyrics_kinetic_v3.KineticLyricsV3(...)` con métodos `.draw(...)` y `.compute_rack_focus_demand(t) -> float`
6. `core.neural_manifold.enrich_audio_data_with_ml(audio_data, fps=24) -> dict`

## 3. Tareas Concretas de Este Módulo (Máximo ROI)
1. **Proteger el remate final de letras (fix del `"Chica lunar"` en `03:25`):**
   - Verificá en `src/audio/word_aligner_v35.py` y `src/audio/lyric_synesthetic_brain.py` que la última frase de cualquier canción (incluso si dura `< 1.5 s` o llega tras un silencio largo de `> 4 s`) **nunca** sea descartada, recortada ni colapsada por `hard_end` o `_run_anchored_ctc_over_emissions`.
2. **Divisor automático de frases largas repetidas (100% invariante a cualquier canción):**
   - En `repair_ctc_segments_cohesion()` (`word_aligner_v35.py`), agregá un paso opcional que parta automáticamente frases de `>= 6` palabras con coma interna y pausa acústica `>= 0.25 s` (ej. `"Solo espero encontrar, solo espero encontrar"`) en dos frases simétricas.
3. **Verificación de texto limpio y monotonicidad estricta:**
   - Garantizá que `presets_json/chica_lunar_v2_clean.json` tenga `"¿Y ya dónde estás?"` en todos los estribillos, `0` inversiones (`w[k].start >= w[k-1].end`), y que `detect_linear_fake_timestamps` detecte correctamente JSONs interpolados.
4. **Tests obligatorios:**
   - Extendé `tests/test_mod1_audio_sync.py` si agregás helpers nuevos y asegurate de que pase en verde antes de entregar.

## 4. Comando de Verificación Obligatorio (debe devolver exit code 0)
```bash
python tests/test_mod1_audio_sync.py
```
