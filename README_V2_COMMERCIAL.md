# Cosmic-Generator V2 Commercial Studio

Motor audiovisual reactivo al audio orientado a produccion comercial de visualizers 16:9, lyric videos editoriales, Reels 9:16 nativos y Spotify Canvas en loop perfecto de 8 segundos (en menos de 30 minutos por cliente), manteniendo 100% intactos los archivos y presets de V1-V12.1.

## Novedades Clave de V2 Commercial

1. **Tipografia Editorial V2 (`src/audio/lyrics_v2.py`):**
   - Fuentes limpias modernas (`editorial_clean`, `editorial_light`, `editorial_serif`, `classic_serif`) con tracking amplio.
   - **DP Balanced Line Wrapping** sobre anchos reales en pixeles: elimina palabras huerfanas (`A MENOS QUE EL / ESPACIO SE CURVE`, `CAMINANDO EN LINEA RECTA / ME ENCONTRARAS`) y evita cortar conectores al final de linea.
   - Animacion suave por frase (fade + micro-lift vertical + sutil foco) y validador automatico de JSON/LRC.
   - Archivo corregido `presets_json/chica_lunar_v2_clean.json` (corrige `ca lunar` -> `chica lunar` y unifica `¿Y a dónde estás?`).
2. **Sistema de Paletas Bloqueadas (`src/core/palette_engine.py`):**
   - 4 presets comerciales cerrados (`lunar_physics`, `obsidian_minimal`, `kinetic_pulse`, `analog_prog`) + extractor K-Means automatico desde la portada del single (`extract_from_cover: true`).
   - Retira fluidos arcoiris sobresaturados del flujo comercial y unifica todos los motores fisicos (`SPACETIME_FABRIC`, `CHLADNI_CYMATICS`, `QUANTUM_ORBITALS`, `CURL_SPIRITS`, `CLIFFORD`, `IFS`) bajo la misma paleta con evolucion por seccion.
3. **Dosificacion de Efectos y Transiciones Organicas (`src/core/v2_director.py`, `cinema_postfx.py`):**
   - Elimina shockwaves espontaneos repetitivos; los reserva solo para entradas estructurales reales (estribillos/climax).
   - 3 transiciones organicas nuevas: `additive_crossfade`, `camera_zoom_drift` y `particle_dissolve`.
   - Acabado cinematografico sin negro plano `#000000`: atmosfera profunda tenida por la paleta, banco precomputado de film grain (4-6%), vineta suave y bloom ACES controlado.
4. **Exportacion Multi-Formato 1-Comando (`cosmic_v2.py`) y Aceleracion x3:**
   - Cache instantaneo `.npz` de curvas de audio/stems en `STEMS/.cache/`.
   - `SpacetimeFabricWorld` vectorizado por niveles de curvatura con `cv2.polylines`.
   - Rasterizacion cacheada de letras + blur C++ OpenCV + banco precomputado de 24 texturas de grano.
   - Soporta `--target preview` (720p con marca de agua), `master_16x9`, `visualizer_16x9` (`--no-lyrics`), `reel_9x16` (1080x1920 nativo), `spotify_canvas` (8s loop ciclico sin corte) y `all`.

## Como correr un proyecto de cliente nuevo en 2 minutos

```bash
# 1. Crear configuracion del cliente extrayendo paleta desde su portada
python cosmic_v2.py --init-client "Nombre Banda" "Nombre Tema" "tema.wav"   --cover "portada.png" --preset lunar_physics --chorus-start 58

# 2. Generar preview 720p con marca de agua para aprobacion y cobro del 50% restante
python cosmic_v2.py projects/nombre_banda_nombre_tema_v2.json --target preview

# 3. Exportar pack comercial completo (16:9 + Reel 9:16 + Spotify Canvas 8s)
python cosmic_v2.py projects/nombre_banda_nombre_tema_v2.json --target all
```

## Novedades de V2.3 (Coreografia de 4 Stems + Optica Cinematografica)

- **Coreografia dedicada por 4 stems (`drums`, `bass`, `vocals`, `other`):**
  - `DRUMS`: empuje de camara *spring-damper*, velocidad del tunel y *god rays* radiales.
  - `BASS`: masa gravitacional de `SPACETIME_FABRIC`, anillo de fotones del eclipse y oleaje del piso de agua/obsidiana.
  - `VOCALS`: proximidad y aura de las dos lineas tangentes + *vocal spotlight* sobre el degradado inferior.
  - `OTHER` + `chord_change`: mutacion de modos Chladni/Orbitales y densidad de cubos *wireframe* en `MIRROR_FEEDBACK_CHAMBER`.
  - **Modo Suspension Pre-Drop (`vocals` alto + `drums` bajo):** dolly-in lento y concentracion del nucleo octogonal antes de explotar en `light_portal`.
- **Capa continua `ForegroundParallaxDust`:** polvo desenfocado en primer plano unificando todas las escenas + destello anamorfico sutil solo en picos/drops.
- **Degradado inferior de cine (*bottom cinema scrim*):** lectura impecable de las letras editoriales en tercio inferior incluso sobre trazos blancos brillantes.

## Novedades de V2.5 (Reincorporacion de Motores Clasicos PDE + 9:16 Isotropico)

- **Reincorporados al catalogo automatico (`ENGINE_CATALOG` en `event_director.py`, `v2_director.py` y presets comerciales):**
  - **`GS` (Gray-Scott):** Reaccion-difusion de Turing acelerada con kernel C++/OpenCV (`cv2.filter2D`), siembra organica en anillo + 240 pasos de pre-calentamiento para mostrar corales y laberintos de Turing desde el primer fotograma, modulados por `bass`, `other` y `drums_hit`.
  - **`KS` (Kuramoto-Sivashinsky):** Integrador pseudo-espectral real ETD1 (`NucleoEspectral` con FFT2 y dealiasing Orszag 2/3), cero inestabilidad CFL y turbulencia celular caotica dirigida por bateria y guitarras.
  - **`LENIA` (Vida Artificial Continua):** Siembra multi-celula organica en 7 nucleos (sin bloques cuadrados), modulada por voz y graves.
  - **`MOIRE_TUNNEL`:** Tunel optico 3D (`u=theta, v=1/r`) reescrito para respetar estrictamente la paleta bloqueada (cero arcoiris sucio) a 4x mayor velocidad.
- **Colorizacion directa en paleta bloqueada + Relieve 3D Phong:** `LockedPaletteEngine.colorize_scalar_field` mapea `GS`, `KS`, `LENIA` y `WAVE` directo a la paleta del proyecto antes de `CinemaPostFX.shade_heightfield_3d`, conservando brillos especulares 3D nitidos.
- **Grillas isotropicas en 9:16 nativo:** `PhysicsMultiverseV4` ahora preserva la relacion de aspecto real (`384x216` en 16:9 y `216x384` en 9:16; `256x144` / `144x256` en `KS` y `LENIA`) eliminando el estiramiento vertical en Reels y Spotify Canvas.
