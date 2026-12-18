# Cosmic-Generator V3 Sinestesica (Cerebro IA 4 Capas + Tipografia Cinetica + 20 Motores)

Version 100% invariante a cualquier cancion: escucha los 4 stems del audio, descubre la forma musical real, sincroniza cada corte al golpe 1 del compas, elige la secuencia optima global sobre los 20 motores fisicos mediante Viterbi DP y dirige una tipografia cinetica artistica guiada por la voz — sin borrar ningun archivo, motor ni preset de V1-V2.5.

## Arquitectura de 4 Capas (`src/core/synesthetic_ai_brain.py`)

1. **Capa 1 — Percepcion Musical MIR:** Grilla exacta de beats y compases (`downbeats`), vector perceptual 6D por compas (`arousal`, `tension`, `temperature`, `valence`, `intimacy`, `anticipation`), Matriz de Autosimilitud (SSM) y curva de novedad de Foote (2000) para descubrir estructura real (`Intro`, `A`, `B`, `C`, `B'`, `Outro`) sin timestamps manuales.
2. **Capa 2 — Solver Global Viterbi DP sobre 20 Motores:** Maximiza afinidad sinestesica 6D, contraste entre familias visuales, respiracion 60/40 de densidad (`sparse <-> dense`), cero repeticiones consecutivas y **memoria de leitmotiv** (escalada visual cuando reaparece el estribillo `B'`).
3. **Capa 3 — Sinestesia Cromatica + Shaders de Alto Arte (`src/core/pde_art_shaders.py`):**
   - Genera paleta coherente viva desde el ADN acustico de cualquier tema (`mode: auto_synesthetic`) o respeta portada/preset.
   - Elimina el look plastico/gelatinoso de los PDEs:
     - `GS` (Gray-Scott): **Isolineas Topograficas Bioluminiscentes**
     - `KS` (Kuramoto-Sivashinsky): **Filamentos de Plasma Oscuro de Alto Contraste**
     - `LENIA`: **Microscopia de Fluorescencia Translucida**
     - `MOIRE_TUNNEL`: **Interferencia Optica Nitida**
     - `OPTICS_*`: armonizados a la paleta activa del tema.
4. **Capa 4 — Co-Director Semantico Hibrido Opcional (`--ai-director`) + Auto-Auditoria:**
   - Lee opcionalmente el sentido de la letra via Gemini/Ollama (con fallback 100% local sin fallas).
   - Audita antes de renderizar el error de Beat-Lock (ms), entropia de motores, contraste verso/estribillo y guarda `director_plan.json`.

## Tipografia Cinetica Artistica V3 (`src/audio/lyrics_kinetic_v3.py`)

- Entrada palabra por palabra con resorte amortiguado sobre timestamps reales.
- **Jerarquia Hero automatica** calculada desde la energia real del stem `vocals` y duracion de nota (escala 1.32x, contraste serif italica, glow neon y respiracion continua de tracking).
- **4 layouts espaciales rotativos** (`monumental_center`, `asymmetric_left`, `asymmetric_right`, `diagonal_kinetic`) + deteccion automatica de **ecos espaciales (`spatial_echo`)** en coros Call & Response, acoplados al movimiento de la camara y con zero palabras huerfanas.

## Uso Rapido (Cualquier Cancion o Chica Lunar)

```bash
# Modo 0-config con cualquier audio:
python cosmic_v3.py "mi_cancion.wav" --target preview

# Auditar el cerebro en 2 segundos (genera director_plan.json sin renderizar):
python cosmic_v3.py projects/chica_lunar_v3_auto.json --audit-only

# Preview 28s automatico centrado en el primer drop detectado por el cerebro:
python cosmic_v3.py projects/chica_lunar_v3_auto.json --target preview

# Pack completo (16:9 + Reel 9:16 + Spotify Canvas 8s loop):
python cosmic_v3.py projects/chica_lunar_v3_auto.json --target all
```

## Novedades de V3.1 (Cerebro Exclusivo Cinestesico para la Letra + Calidad HD + Spacetime Puro)

- **Cerebro Exclusivo para la Letra (`src/audio/lyric_synesthetic_brain.py` -> `lyric_director_plan.json`):**
  - Analiza cada frase en un espacio perceptual 5D (`vocal_energy`, `vocal_cadence`, `backing_intensity`, `hold_sustain`, `rhetorical_weight`) 100% invariante a cualquier cancion e idioma.
  - Detecta estribillos/ganchos recurrentes (matriz de similitud de frases), ecos Call & Response y palabras Hero segun energia real del stem `vocals` y duracion sostenida.
  - Decide dinamicamente **frase por frase** el arquetipo visual (`editorial_formula` estilo La Formula/La Sesion, `sobremesa_gradient`, `cyber_neon_glow`, `frosted_editorial_plate`, `electric_perimeter_arc` perimetral y `retro_prism_shadow`) y la coreografia cinestesica (`rack_focus_emerge`, `stacked_poster_build`, `breath_expand`, `kinetic_punch_slide`).
  - **Conciencia real de espacio negativo (CV):** analiza luminancia y densidad del frame real al iniciar cada frase para ubicar el bloque en la zona mas limpia sin colisionar ni vibrar.
  - **Cero lineas tachando las letras**, cero solapamientos de frases (`overlaps == 0`), supersampling 1.5x y arcos electricos enmascarados estrictamente al perimetro exterior de los glifos.
- **Nitidez HD sin pixelado:** `CLIFFORD`, `CHAOS` e `IFS` pasan a buffers nativos HD (`1280x720`), `MOIRE_TUNNEL` a resolucion nativa anti-aliased y los shaders PDE (`GS`, `KS`, `LENIA`) suavizan el campo antes de calcular isolineas/gradientes.
- **`SPACETIME_FABRIC` 100% invariante:** eliminadas definitivamente las lineas tangentes hardcodeadas; malla gravitacional pura con anillos de contorno relativisticos.

## Novedades de V3.2 (Stems Quirurgicos + Manifold Latente ML + Orbitales Fresnel + Camara 3D + Psicodelia Liquida)

- **Sub-separacion fisica de stems + Manifold Latente ML (`src/core/neural_manifold.py`):**
  - Separa `drums` en **Bombo (`kick_hit` <125 Hz)**, **Caja (`snare_hit` 165-2800 Hz)** y **Platillos (`hihat_shimmer` >5 kHz)**, extrae la curva continua de afinacion vocal **`vocal_f0`**, soporta **6 stems (`htdemucs_6s`)** y proyecta toda la cancion a una **trayectoria latente PCA 3D (`latent_z1..z3`)** que guia los parametros fisicos sin ruido. Incluye hooks opcionales para **`LAION-CLAP`** y **`taste_profile.json`**.
- **`QUANTUM_ORBITALS` Volumetrico Fresnel:** Reemplaza el wireframe punteado por superficies 3D de vidrio/plasma translucido con normales de superficie, efecto Fresnel, iridiscencia de fase y morphing cuantico continuo.
- **`SPACETIME_FABRIC` con Ondas Viajeras al Bombo:** Cada `kick_hit` lanza ondas gravitacionales circulares reales que recorren la malla, con niebla de profundidad, nodos luminosos a los hi-hats y nucleo de pozo pulsante (cero lineas tangentes).
- **Camara 3D real (`cv2.warpPerspective`) + Psicodelia Liquida Controlada:** Inclinacion 3D pitch/yaw, whip-zoom en drops, recoil de caja y capa `apply_psychedelic_liquid_layer` bloqueada a la paleta del tema.
- **Letras Cineticas Vivas V3.2:** Micro-escala y elevacion activa palabra por palabra, seguimiento melodico `vocal_f0`, cascada ritmica de ecos en colas largas y pulso al beat.

## Novedades de V3.3 (Correcciones Quirurgicas Visuales + Exact Drop Snapper)

- **`SPACETIME_FABRIC` V3.3:** Encuadre amplio que siempre muestra el horizonte curvo y cielo estrellado (sin doble zoom efecto mosquitero), sombreado translucido propio sobre las caras del pozo gravitacional, eliminando la bola rosa pegada y los aros sueltos.
- **`GS` (Gray-Scott) V3.3 — Coral Liquido Bioluminiscente:** Eliminado el efecto "diana/tiro al blanco" y el frame 1 vacio violeta; siembra organica de pantalla completa + 320 pasos de pre-calentamiento + shader liquido suave con rim tipo Fresnel.
- **`CURL_SPIRITS` V3.3 — Velos de Seda Aurora Volumetricos:** Reemplaza los trazos finos ("fideos") por 12 velos anchos translucidos con bordes Fresnel luminosos a juego con `QUANTUM_ORBITALS`.
- **Detector de Drops Sin Retraso (0-bar lag):** `discover_structure_ssm` prioriza saltos bruscos de `arousal` + `drums` para clavar el `light_portal` en el compas exacto de entrada del estribillo.
- **Tipografia & Marca de Agua:** Espaciado dinamico ampliado alrededor de palabras Hero (cero colisiones `SOLOQUIERO`/`ELFINAL`), saltos de linea tras puntuacion y prohibicion de preposiciones colgadas (`sin`, `con`, `por`), y eliminacion de la marca de agua duplicada superior.

## Novedades de V3.4 Auteur Edition (Las 6 Ideas Artisticas Completas — 22 Motores)

1. **Dos nuevos mundos Fresnel de vidrio soplado (`src/core/auteur_worlds.py` -> 22 motores activos):**
   - `SYNAPTIC_ORIGAMI`: Origami geometrico 3D plegable en cambios de acorde + filamentos neuronales sinapticos con pulsos al bombo/caja.
   - `PRISMATIC_CRYSTAL_CAUSTICS`: Cluster de cristales de cuarzo 3D translucidos con rayos causticos refractados y destellos de diamante a los hi-hats.
2. **Dramaturgia Cromatica en 4 Actos (`compute_4act_palette` en `auteur_fx.py`):** Evolucion dramatica automatica sobre la estructura SSM descubierta (`act_1_genesis` contenido -> `act_2_eruption` electrico -> `act_3_singularity` contraste extremo en puente -> `act_4_apotheosis` climax espectral -> retorno circular en outro).
3. **Transiciones Match-Cut Metamorficas (`seed_engine_from_prev_frame` + `metamorphic_morph`):** Usa la silueta luminosa del ultimo frame de la Escena N como condicion inicial fisica real de la Escena N+1 (`GS`, `LENIA`, `CHLADNI`, `KS`, `WAVE`) y funde la silueta en movimiento continuo.
4. **Shader Analog Cel / Tinta 70s (`--art-mode analog_cel` o `auto`):** Estetica Moebius / Rene Laloux con planos suaves gouache, contornos de tinta fina y cadencia poetica a 12 fps en pasajes calmos.
5. **Rack-Focus Optico Compartido (`apply_shared_rack_focus`):** Desenfoca suavemente el fondo 3D con bokeh optico cuando entran frases editoriales intimas y devuelve foco 100% a la fisica cuando la voz descansa.
6. **Contraccion Temporal Pre-Drop (`compute_time_dilation`):** Desacelera la simulacion fisica a `0.28x` (camara lenta real) los ultimos 1.8 s antes de un drop y dispara un salto a `1.55x` exactamente en el compas 1 del estribillo.

## Novedades de V3.5 (Sincronizacion Palabra por Palabra de Alta Precision 10-20ms)

- **Deteccion automatica de timestamps lineales/interpolados (`src/audio/word_aligner_v35.py`):** Detecta matematicamente si el JSON/LRC tiene tiempos falsos proporcionales a la cantidad de letras (como `chica_lunar_v2_clean.json`) y dispara alineacion forzada real sobre `vocals.wav` automaticamente con cache en disco.
- **Cascada de alineacion en 4 niveles (100% invariante a cualquier cancion e idioma):**
  1. **Nivel 1 (20 ms Gold Standard):** `torchaudio.pipelines.MMS_FA` (CTC Forced Alignment de Meta para 1.100+ idiomas, ideal para vocales sostenidas cantadas).
  2. **Nivel 2:** `stable_whisper` forced alignment sobre `vocals.wav`.
  3. **Nivel 3 (siempre disponible, 10 ms sin descargas):** Alineador acustico Viterbi DP sobre flujo espectral consonantico + valles RMS de `vocals.wav` (permite estirar vocales largas sostenidas como *"Aqui..."* mientras clava palabras rapidas en su ataque exacto).
  4. **Nivel 4:** Micro-ajuste acustico de ataques (`±70 ms`) sobre los onsets reales de `vocals.wav`.
- **Entrada instantanea en render (`lyrics_kinetic_v3.py`):** Duracion de entrada proporcional a la palabra (`65–150 ms` clavada en `w_st`) y proteccion de visibilidad de la ultima palabra antes del corte de frase.
