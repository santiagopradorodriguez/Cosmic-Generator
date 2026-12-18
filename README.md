# Cosmic Generator V5.2

**Audio-Reactive Synesthetic Visual Engine, LLM Director & Vertical Reel 9:16 Studio**

- **Live Website (GitHub Pages):** https://santiagopradorodriguez.github.io/Cosmic-Generator/
- **Google Colab GPU Notebook:** https://colab.research.google.com/github/santiagopradorodriguez/Cosmic-Generator/blob/main/colab/cosmic_v5_reel_colab.ipynb

Cosmic Generator is a modular visual synthesis engine driven by non-linear physical dynamics, optical shaders, multi-stem audio analysis, and AI-assisted direction. It produces synchronized horizontal masters (`16:9`) and vertical Reels (`9:16`) with safe-zone kinetic typography and GPU rendering support via Google Colab.

## Core Capabilities

- **22 Physical & Optical Visual Engines (`src/core/`, `src/optics_lab/`, `src/render/`):** Reaction-diffusion (Gray-Scott, Kuramoto-Sivashinsky, Lenia), Chladni cymatics, wave PDEs, fluid/oil-slick caustics, spacetime fabric, 3D zero-border camera homography, and 16mm Analog Cel post-processing.
- **LLM Director V5 (`src/ai/llm_director_v5.py`):** Structured audiovisual direction powered by `gemini-4-helium` (with prioritized cascade to `gemini-4-neon`, `gemini-4-hydrogen`, `gemma-4-31b-it`, and offline MIR fallback) to select engines, overlays, and the top 3 representative Reel hooks.
- **Native Vertical Reel 9:16 (`src/audio/lyrics_kinetic_v3.py`, `src/pipeline/frame_engine.py`):** Renders natively at `1080x1920` with Instagram Reels / TikTok / Shorts safe-zone typography auto-fit, plus a 2-beat studio outro (EP cover card followed by a pure black animated brand sting).
- **Multi-Stem & 20 ms Sync-Lock (`src/audio/`):** Automatic stem separation (`Demucs htdemucs` with 4-band DSP fallback), `faster-whisper` (`large-v3-turbo` / `medium`) transcription, and CTC 20 ms forced alignment over official reference lyrics.
- **Web Studio & Dynamic Colab Notebook Generator (`api/`, `web/`, `colab/`, `docs/`):** Local FastAPI + Zero-CDN Web Studio and interactive GitHub Pages configurator that exports customized `.ipynb` notebooks for one-click GPU rendering in Google Colab.

## Repository Structure

```text
Cosmic-Generator/
├── api/                       # FastAPI REST + SSE backend (including .ipynb export)
├── assets/                    # Local fonts, clean branding assets & EP cover art
├── colab/                     # Google Colab GPU notebook template
├── docs/                      # GitHub Pages website (index.html, styles.css, app.js, assets/)
├── presets_json/              # Aligned lyrics JSONs and synesthetic presets
├── projects/                  # Track project manifests (EP Te va a llevar a Marte, Chica Lunar)
├── src/
│   ├── ai/                    # LLM Director V5 (Gemini 4 Helium / google-genai)
│   ├── audio/                 # Stems manager, Whisper/CTC 20 ms alignment, kinetic lyrics
│   ├── core/                  # 22 visual engines, synesthetic brain, palettes, 3D camera, postfx
│   ├── optics_lab/            # Optical simulation and coupled worlds
│   ├── pipeline/              # Frame engine, parallel chunk renderer, Colab bridge, studio service
│   └── render/                # Rendering pipelines
├── tests/                     # Automated QA suites (Modules 1-4 + V5.2)
├── web/                       # Local Dark-Pro Web Studio frontend (Zero-CDN)
├── archive/                   # Preserved legacy scripts, docs, tests and snapshots
├── cosmic_v3.py               # Main CLI entry point
├── run_studio.py              # Local Web Studio launcher
└── ensamblar_y_verificar.py   # Global syntax & module QA verifier
```

## Quick Start

### 1. Local Installation & Verification
```bash
git clone https://github.com/santiagopradorodriguez/Cosmic-Generator.git
cd Cosmic-Generator
pip install -r requirements.txt -r requirements_studio.txt
python ensamblar_y_verificar.py
python tests/test_v5_reel_director_web.py
```

### 2. Launch Local Web Studio
```bash
python run_studio.py
```

### 3. CLI Reel 9:16 Render (with LLM Director V5)
```bash
export GEMINI_API_KEY="your_google_ai_studio_key"
python cosmic_v3.py projects/sol_soledad_reel_v5.json --target reel_9x16 --ai-director --outro-card --workers 4
```

### 4. GPU Render in Google Colab
Use the interactive configurator on https://santiagopradorodriguez.github.io/Cosmic-Generator/#colab or the **Generar Cuaderno Colab GPU (.ipynb)** button in the local Web Studio to export a pre-configured notebook with `Demucs` + `Whisper large-v3-turbo` + `gemini-4-helium`.

## Author

- **Santiago Prado** - Physics Student and Composer
