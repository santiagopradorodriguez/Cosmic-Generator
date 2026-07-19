# ==============================================================================
# Proyecto: NANDU LSD - Sistema de Adquisición EMG y Deep Learning
# Autores: Lucas Braunstein y Santiago Prado
# Institución: Laboratorio de Sistemas Dinámicos (LSD) - FCEyN, UBA
# Descripción: Motor de render principal que utiliza el wrapper ProjectM nativo para generar visualizaciones reactivas al audio reales y exportarlas con OpenCV.
# ==============================================================================

import cv2
import numpy as np
import librosa
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from render.stable.projectm_headless import ProjectMHeadlessContext
from core.libprojectm_c_api import LibProjectM

def render_projectm_engine(ruta_audio, nombre_salida, fps=30, duracion=None, width=1280, height=720):
    """
    Renderiza un video visualizer usando el verdadero motor C++ de libprojectM (MilkDrop).
    """
    print("--- Cargando motor nativo C++ libprojectM ---")
    
    # 1. Iniciar Contexto OpenGL EGL
    gl_context = ProjectMHeadlessContext(width, height)
    gl_context.initialize()
    gl_context.make_current()

    # 2. Inicializar Motor ProjectM C++
    pm = LibProjectM(width, height)
    
    # 2.5 Cargar un preset aleatorio de la carpeta presets
    import os
    import random
    
    presets_dir = os.path.join(os.getcwd(), "presets")
    if os.path.exists(presets_dir):
        all_presets = []
        for root, dirs, files in os.walk(presets_dir):
            for file in files:
                if file.endswith(".milk"):
                    all_presets.append(os.path.join(root, file))
        
        if all_presets:
            chosen_preset = random.choice(all_presets)
            print(f"Cargando preset aleatorio: {chosen_preset}")
            pm.load_preset(chosen_preset)
        else:
            print("Advertencia: No se encontraron archivos .milk en la carpeta presets.")
    else:
        print("Advertencia: La carpeta 'presets' no existe.")
    
    # 3. Cargar el audio
    print(f"Cargando audio: {ruta_audio}")
    y, sr = librosa.load(ruta_audio, sr=44100, mono=True)
    
    if duracion is not None:
        y = y[:int(duracion * sr)]
        
    total_frames = int((len(y) / sr) * fps)
    samples_per_frame = sr // fps

    # 4. Preparar Salida de Video
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(nombre_salida, fourcc, fps, (width, height))
    
    print(f"--- Renderizando Motor ProjectM: {total_frames} frames ---")
    
    for i in range(total_frames):
        start_idx = i * samples_per_frame
        end_idx = start_idx + samples_per_frame
        
        chunk = y[start_idx:end_idx]
        
        # Si el chunk es más pequeño (final de la canción), rellenamos con ceros
        if len(chunk) < samples_per_frame:
            chunk = np.pad(chunk, (0, samples_per_frame - len(chunk)))
            
        # Pasar audio al motor C++
        pm.add_audio_pcm(chunk)
        
        # Renderizar en OpenGL
        gl_context.make_current()
        pm.render_frame()
        
        # Extraer pixeles
        frame = gl_context.read_pixels()
        
        # Convertir RGB (OpenGL) a BGR (OpenCV)
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        out.write(frame_bgr)
        
        if i % 100 == 0:
            print(f"Renderizando ProjectM... {i}/{total_frames} ({(i/total_frames)*100:.1f}%)")
            
    out.release()
    pm.destroy()
    gl_context.release()
    print(f"✅ Renderizado ProjectM Finalizado: {nombre_salida}")
    return True

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Renderiza ProjectM desde CLI")
    parser.add_argument("--audio", required=True, help="Ruta del audio de entrada")
    parser.add_argument("--output", required=True, help="Ruta del video de salida")
    parser.add_argument("--fps", type=int, default=30, help="FPS del video")
    parser.add_argument("--duracion", type=float, default=None, help="Duración en segundos")
    parser.add_argument("--width", type=int, default=1280, help="Ancho del video")
    parser.add_argument("--height", type=int, default=720, help="Alto del video")
    
    args = parser.parse_args()
    
    try:
        success = render_projectm_engine(args.audio, args.output, args.fps, args.duracion, args.width, args.height)
        if success:
            sys.exit(0)
        else:
            sys.exit(1)
    except Exception as e:
        print(f"Error fatal en subprocess ProjectM: {e}")
        sys.exit(1)
