# Arquitectura del Sistema: Cosmic Generator

## Mapa Mental Arquitectónico

```mermaid
graph TD
    %% Componentes Principales
    subgraph UI ["Interfaz de Usuario (app.py / lanzador.py)"]
        GUI[Tkinter / Streamlit UI]
        Director[Director IA / Prompt]
        Generador[Configuración de Render]
    end

    subgraph API ["API Externa (src/api_ai.py)"]
        FastAPI[FastAPI Server :8000]
        LLM[Motor LLM / Ollama]
    end

    subgraph Audio ["Procesamiento de Audio (src/audio)"]
        Analyzer[audio_analyzer.py]
        Stems[Demucs / Separación de Stems]
        Extractor[Extracción de Características]
    end

    subgraph Render ["Motor de Render (src/render/stable)"]
        GodMode[generar_animacion_god_mode]
        Physics[Motores Físicos Numpy/Numba]
        
        subgraph MainLoop ["Main Loop"]
            FrameSim[Simulación de Físicas por Frame]
            Queue[render_queue]
            Consumer[consumer_thread: Cámara y FX]
        end
    end

    %% Relaciones y Flujos de Datos
    Director -- "1. Prompt (Hilo Async)" --> FastAPI
    FastAPI -- "2. analyze_scene" --> LLM
    LLM -- "3. JSON (Engines, Colors, Objects)" --> FastAPI
    FastAPI -- "4. Actualiza GUI" --> GUI

    GUI -- "5. Selección de Audio / Config" --> Generador
    Generador -- "6. Extrae Stems (drums, bass, etc)" --> Stems
    Stems -- "7. Pistas separadas" --> Analyzer
    Analyzer -- "8. Dict audio_data (rms_perc, rms_harm, etc)" --> Extractor
    Extractor -- "9. Arrays precomputados" --> GodMode

    GodMode -- "10. Inicia Render" --> FrameSim
    FrameSim -- "11. Usa audio_data[frame]" --> Physics
    Physics -- "12. Frame generado" --> Queue
    Queue -- "13. Upscale, Post-FX, Encoding" --> Consumer
    Consumer -- "14. Video Final (temp.mp4)" --> Generador
```

## Acoplamiento de Stems y API sin Romper el Main Loop

El diseño arquitectónico de **Cosmic Generator** permite una integración profunda de Inteligencia Artificial (API) y análisis avanzado de audio (Stems) manteniendo el *Main Loop* del motor físico fluido y eficiente. Esto se logra mediante los siguientes patrones:

### 1. Desacoplamiento Asíncrono de la API
El "Director IA" (FastAPI) corre en un proceso independiente lanzado mediante `subprocess.Popen` (ver `lanzador.py::start_ai_server`). 
- Cuando el usuario ingresa un prompt (voz o texto), la aplicación realiza un `requests.post` en un hilo secundario (`threading.Thread`).
- El hilo principal de la UI nunca se bloquea.
- Una vez que la IA responde, se actualiza la configuración de forma reactiva (`_update_gui_from_ai`), configurando motores y colores que luego serán consumidos por el render.

### 2. Precomputación de Stems
La separación de pistas (Stems) y el análisis de señales no suceden durante el *Main Loop*.
- Antes de comenzar a renderizar, `analizar_stems` (en `audio_analyzer.py`) procesa las pistas de batería, bajo, voces y melodía de forma independiente.
- Retorna un diccionario (`audio_data`) con arrays precomputados de longitud igual al número total de frames (`total_frames`).
- **Beneficio en el Main Loop:** Dentro del bucle de física (`generar_animacion_god_mode`), el sistema solo realiza búsquedas de índice O(1) (ej. `kick = audio_data['drums_rms'][i]`) en lugar de analizar FFTs en tiempo real. Esto mantiene la simulación increíblemente rápida.

### 3. Híbrido GIL-Free en el Main Loop
El cuello de botella de renderizado (simular físicas en numpy/numba y grabar video) está separado por una cola `render_queue`.
- **Productor (Hilo Principal):** Evalúa el `audio_data` actual y avanza los motores de física (Gray-Scott, Fluidos, etc). Agrega el resultado a `render_queue`.
- **Consumidor (consumer_thread):** Toma los frames generados, aplica el comportamiento de cámara virtual, efectos post-procesamiento (FX) y hace el encoding mediante OpenCV.
- Este patrón Productor-Consumidor asegura que la integración masiva de señales (Stems + Directrices de la API) no trabe la escritura de video.
