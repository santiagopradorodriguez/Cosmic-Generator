# Guía de Ensamblaje — Cosmic-Generator V4.0.1 en 4 Módulos (Agentes Hydrogen)

## Mapa de Módulos y Nivel de Razonamiento

| Módulo / ZIP | Responsabilidad | Modelo / Razonamiento |
| :--- | :--- | :--- |
| `MODULO_1_AUDIO_Y_SYNC.zip` | Audio, Stems, Manifold PCA, Letras y CTC 20 ms | **Hydrogen — `MEDIUM`** |
| `MODULO_2_MOTOR_VISUAL_Y_DIRECCION.zip` | 22 Motores Físicos, Multi-Stem, Cámara 3D, Cerebro y Assets | **Hydrogen — `MEDIUM`** |
| `MODULO_3_BACKEND_API_Y_RENDER.zip` | Pipeline desacoplado, Render paralelo (`--workers`) y FastAPI | **Hydrogen — `LOW`** |
| `MODULO_4_WEB_FRONTEND_Y_ENSAMBLAJE.zip` | Web Studio Dark-Pro (Zero-CDN) + Verificador maestro | **Hydrogen — `LOW`** |

## Cómo trabajar y ensamblar sin enredarte

1. Creá una única carpeta limpia, por ejemplo `cosmic_studio/`, y **descomprimí los 4 ZIPs adentro de esa misma carpeta** *(no hay ningún archivo repetido entre los 4 ZIPs, así que no pisa nada)*.
2. Copiá tu carpeta local `STEMS/` (con `04_Voces.wav`) y `master chica lunar nuevo.flac` a esa misma raíz `cosmic_studio/`.
3. Podés abrir **4 agentes Hydrogen en paralelo (o uno por uno)** y darle a cada uno su archivo `INSTRUCCIONES_AGENTE_X_*.md`. Cada agente tiene prohibido tocar archivos de los otros 3 módulos.
4. Cuando terminen los agentes, corré el ensamblador maestro:
```bash
python ensamblar_y_verificar.py
```
5. Si todo da `[ENSAMBLAJE 100% FUNCIONAL]`, levantás la web comercial:
```bash
pip install -r requirements_studio.txt
python run_studio.py
```
