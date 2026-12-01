# Feedback y Requisitos para la Última Versión (V6 Final — Producto Comercial)

## Críticas tras probar V5.0 Pro (Engine, Blender y Web App)

### 1. Rediseño Total de la Interfaz Web (`app.py`, `src/ui/style.css`)
- **Problema actual:** La página web no se entiende, los modos están confusos y **está hardcodeada para "Chica Lunar"**.
- **Requisito obligatorio:** Convertirla en un **producto comercial genérico para CUALQUIER canción** (es un modelo de negocio).
  - **CERO EMOJIS** en toda la interfaz, botones, títulos, logs, código y documentación. Estética 100% profesional.
  - **Organización clara y amena al consumidor:** Flujo guiado paso a paso (1. Subir audio -> 2. Separar Stems / Sincronizar Letras -> 3. Elegir Modo/Estilo Visual o Timeline -> 4. Preview rápido -> 5. Renderizar / Exportar).
  - **Explicación clara de cada modo:** Que cualquier usuario entienda qué hace cada motor/modo visual, cómo se asignan los stems (`drums`, `bass`, `vocals`, `other`) y cómo lograr un video profesional sin adivinar parámetros técnicos.

### 2. Blender (`src/core/blender_bridge.py`)
- **Problema actual:** Todavía se ve **muy básico / primitivo** (`Chica_Lunar_BLENDER_V5_pilot.mp4`).
- **Requisito:** Elevar el nivel artístico y técnico en Blender 5.3+ (geometría, iluminación, materiales procedurales, cámara cinematográfica real) manteniendo los fixes ya validados (`nt.nodes.new`, `ShaderNodeValue` en Geometry Nodes, `media_type="VIDEO"`, compositor y `sequence_editor.strips`) y el perfil `INTEGRATED_FAST` para hardware sin GPU dedicada.

### 3. Lyrics Profesionales
- La sincronización con `stable-ts` sobre `vocals.wav` ya funciona bien, pero:
  - **Bug detectado:** Los primeros versos/segmentos al comienzo de la canción fallaron al alinearse (`8/30 segments failed to align`), haciendo que la letra recién aparezca sincronizada hacia la mitad de la canción. Hay que corregir el alineador para que sincronice **desde el primer segundo vocal** (ej. usando transcripción directa de Whisper si `align()` falla segmentos, o un fallback DTW/energía vocal).
  - Visualmente las letras deben **profesionalizarse mucho más** (tipografía cinematográfica, composición integrada con la escena, animaciones ricas por palabra/frase).

### 4. Símbolos / Hipercubo y Sprites 2.5D
- **Bug/Exceso visual detectado:** El **hipercubo/tesseract** aparece casi en todo el video de forma fija. Debe aparecer solo en momentos clave (ej. clímax / Acto 3 o cuando el usuario lo active), no tapando todo el tiempo los demás motores.
- **Sprites:** Depender de solo 2 imágenes fijas se vuelve repetitivo en 4 minutos. Implementar variación/estados dinámicos o potenciar el motor procedural puro para que no se sienta estático.

### 5. Arquitectura Profesional y Modular
- Reorganizar la estructura del repositorio de forma limpia, modular y escalable (idealmente compatible con ejecución por CLI/skills de agentes y como SaaS/app local para usuarios finales).
