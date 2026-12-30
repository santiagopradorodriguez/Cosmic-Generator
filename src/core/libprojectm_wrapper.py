# ==============================================================================
# Proyecto: NANDU LSD - Sistema de Adquisición EMG y Deep Learning
# Autores: Lucas Braunstein y Santiago Prado
# Institución: Laboratorio de Sistemas Dinámicos (LSD) - FCEyN, UBA
# Descripción: Wrapper híbrido basado en NumPy para emular la matemática de deformación per-pixel de presets estilo MilkDrop/ProjectM.
# ==============================================================================

import numpy as np

class ProjectMWrapper:
    """
    Emula la matemática de per-pixel equations de MilkDrop/ProjectM.
    Al estar en Streamlit, usamos una aproximación basada en NumPy (híbrido) 
    para asegurar portabilidad, aplicando warp, zoom y rotación a una grilla.
    """
    def __init__(self, width=1280, height=720):
        self.width = width
        self.height = height
        
        # Grid normalizada isotrópica (sin estiramiento en 9:16 ni 16:9)
        min_s = max(float(min(width, height)), 1.0)
        x = np.linspace(-width / min_s, width / min_s, width)
        y = np.linspace(-height / min_s, height / min_s, height)
        self.xx, self.yy = np.meshgrid(x, y)
        self.rad = np.sqrt(self.xx**2 + self.yy**2)
        self.ang = np.arctan2(self.yy, self.xx)
        
        # Estado interno
        self.time = 0.0
        
    def generate_frame(self, bass, mid, treble, beat_detected):
        """
        Genera un campo de desplazamiento/color basado en ecuaciones típicas 
        de MilkDrop controladas por las bandas de audio.
        """
        self.time += 0.05
        
        # Efecto Zoom basado en Bass
        zoom = 1.0 + (bass * 0.2)
        if beat_detected:
            zoom += 0.3
            
        # Efecto Rotación basado en Mid
        rot = self.time * 0.1 + (mid * 0.5)
        
        # Warp (Deformación de ondas) basado en Treble
        warp_intensity = treble * 0.5
        x_warp = self.xx * np.cos(rot) - self.yy * np.sin(rot) + np.sin(self.rad * 10 - self.time) * warp_intensity
        y_warp = self.xx * np.sin(rot) + self.yy * np.cos(rot) + np.cos(self.rad * 10 - self.time) * warp_intensity
        
        # Colores (Shader simple)
        r = (np.sin(x_warp * zoom + self.time) * 0.5 + 0.5) * bass
        g = (np.sin(y_warp * zoom - self.time) * 0.5 + 0.5) * mid
        b = (np.cos(self.rad * zoom + self.time) * 0.5 + 0.5) * treble
        
        frame = np.stack([r, g, b], axis=-1)
        
        # Normalizar a 0-255 uint8
        frame = np.clip(frame * 255.0, 0, 255).astype(np.uint8)
        return frame
