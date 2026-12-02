# Cosmic Generator

**Audio-Reactive Mathematical & Synesthetic Visual Engine**

Cosmic Generator is a modular visual synthesis engine driven by non-linear dynamics, physics-inspired simulations, and AI-assisted audio analysis. It analyzes audio inputs and multi-stem features to generate synchronized, high-resolution visual outputs for music production and audiovisual projects.

## Core Capabilities

- **Multi-Stem Audio Analysis (`src/audio/`):** Separates and analyzes acoustic stems so visual layers respond independently to drums, bass, vocals, and harmonic instruments.
- **Forced Lyrics Alignment & Kinetic Typography:** Calculates syllable- and word-level timing from user-provided lyrics for synchronized on-screen text rendering.
- **Synesthetic Palette & Event Direction (`src/core/`, `src/ai/`):** Extracts tonal and emotional characteristics from the audio track (chromesthesia) to drive color palettes, transitions, and event-based visual direction.
- **Modular Visual Engines (`src/core/`, `src/optics_lab/`, `src/render/`):** Supports multiple rendering pipelines, including fluid dynamics, cellular automata, 3D Lorenz attractors, IFS fractals, CPPN neural networks, PDE shaders, 2.5D stage compositing, and optical simulations.
- **HDR Post-Processing:** Includes luma tone mapping, beat-synchronized bloom and flare modulation, and cinematic post-processing filters to maintain dynamic range and prevent over-saturation.
- **Interactive Web Interface (`app.py`, `src/ui/`):** Built with Streamlit for uploading audio tracks, configuring visual engines and presets, aligning lyrics, and monitoring render progress.

## Repository Structure

- `app.py`: Main Streamlit web application entry point.
- `src/audio/`: Stem management, lyric alignment, and audio feature extraction.
- `src/core/`: Mathematical visual engines, synesthetic direction, camera, and post-processing modules.
- `src/optics_lab/`: Optical simulation and coupled-world visual modules.
- `src/render/`: Stable and experimental rendering pipelines.
- `src/ui/`: Streamlit UI components and layout helpers.
- `src/utils/`: Media, sprite, and concatenation utilities.
- `presets/` & `presets_json/`: Visual presets and configuration schemas.

## Installation and Usage

1. Clone the repository:
   ```bash
   git clone https://github.com/santiagopradorodriguez/Cosmic-Generator.git
   cd Cosmic-Generator
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Launch the web application:
   ```bash
   streamlit run app.py
   ```
4. Use the sidebar in the web interface to upload an audio file (such as `.wav` or `.flac`), select a rendering mode or preset, and start the render.

## Author

- **Santiago Prado** - Physics Student and Composer
