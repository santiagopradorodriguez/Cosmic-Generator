import ctypes
import os
import sys
import numpy as np

# ==============================================================================
# Proyecto: NANDU LSD - Sistema de Adquisición EMG y Deep Learning
# Autores: Lucas Braunstein y Santiago Prado
# Institución: Laboratorio de Sistemas Dinámicos (LSD) - FCEyN, UBA
# Descripción: Wrapper Ctypes de libprojectM (Headless + PCM).
# ==============================================================================

# =================================================================
# 1. Definición de la librería y funciones de la API C de libprojectM
# =================================================================
try:
    if sys.platform == "darwin":
        _libprojectm = ctypes.CDLL(os.path.join(os.path.dirname(__file__), "..", "..", "libprojectM.dylib"))
    elif sys.platform == "win32":
        _libprojectm = ctypes.CDLL(os.path.join(os.path.dirname(__file__), "..", "..", "projectM.dll"))
    else:
        local_so = os.path.join(os.path.dirname(__file__), "..", "..", "libprojectM_build", "install", "lib", "libprojectM-4.so")
        if os.path.exists(local_so):
            _libprojectm = ctypes.CDLL(local_so)
        else:
            _libprojectm = ctypes.CDLL("libprojectM-4.so")
except OSError as e:
    print(f"Advertencia: No se pudo cargar libprojectM: {e}")
    _libprojectm = None

if _libprojectm:
    # Handle C
    _libprojectm.projectm_create.restype = ctypes.c_void_p
    _libprojectm.projectm_destroy.argtypes = [ctypes.c_void_p]

    # Configuracion de ventana y render
    _libprojectm.projectm_set_window_size.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t]
    _libprojectm.projectm_opengl_render_frame.argtypes = [ctypes.c_void_p]

    # Presets
    _libprojectm.projectm_load_preset_file.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_bool]

    # Audio (Float)
    _libprojectm.projectm_pcm_add_float.argtypes = [
        ctypes.c_void_p, 
        ctypes.POINTER(ctypes.c_float), 
        ctypes.c_size_t, 
        ctypes.c_int
    ]

class LibProjectM:
    """
    Wrapper directo de C++ para instanciar ProjectM.
    Se debe usar en conjunto con ProjectMHeadlessContext (moderngl EGL)
    antes de invocar render_frame.
    """
    def __init__(self, width=1280, height=720):
        if not _libprojectm:
            raise RuntimeError("libprojectM no está disponible en el sistema. (Requiere libprojectM.so.4 o libprojectM.so)")
        
        # Crear la instancia C++
        self.handle = _libprojectm.projectm_create()
        self.width = width
        self.height = height
        
        # Configurar tamaño en el motor
        _libprojectm.projectm_set_window_size(self.handle, self.width, self.height)

    def load_preset(self, preset_path: str, smooth_transition: bool = True):
        """
        Carga un preset .milk
        """
        if not os.path.exists(preset_path):
            raise FileNotFoundError(f"El preset no existe: {preset_path}")
        
        path_bytes = preset_path.encode('utf-8')
        _libprojectm.projectm_load_preset_file(self.handle, path_bytes, smooth_transition)

    def add_audio_pcm(self, pcm_data: np.ndarray):
        """
        Pasa audio PCM al motor.
        pcm_data: array numpy float32 entre -1.0 y 1.0. 
                  Forma: (muestras, canales) o (muestras,)
        """
        if pcm_data.dtype != np.float32:
            pcm_data = pcm_data.astype(np.float32)

        if pcm_data.ndim == 1:
            channels = 1
            sample_count = len(pcm_data)
        else:
            sample_count, channels = pcm_data.shape

        # Memory buffer contiguo (importante para puntero a C)
        pcm_data = np.ascontiguousarray(pcm_data)
        c_float_p = pcm_data.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        
        # Enviar audio a la cola de libprojectM
        _libprojectm.projectm_pcm_add_float(self.handle, c_float_p, sample_count, channels)

    def render_frame(self):
        """
        Renderiza el cuadro usando el contexto OpenGL actual.
        Asegúrate de haber hecho context.make_current() en moderngl/EGL 
        antes de llamar a esto.
        """
        _libprojectm.projectm_opengl_render_frame(self.handle)

    def destroy(self):
        if hasattr(self, 'handle') and self.handle and _libprojectm:
            _libprojectm.projectm_destroy(self.handle)
            self.handle = None

    def __del__(self):
        self.destroy()

# Script de prueba combinando EGL y Ctypes
if __name__ == '__main__':
    # Esto requiere importar la clase del archivo que hizo el frontend-expert
    try:
        sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
        from render.stable.projectm_headless import ProjectMHeadlessContext
    except ImportError:
        ProjectMHeadlessContext = None
        print("No se encontró projectm_headless.py en el path.")
        sys.exit(1)

    print("Iniciando prueba C++ libprojectM + EGL Headless...")
    
    # 1. Iniciar Contexto OpenGL EGL (del frontend-expert)
    gl_context = ProjectMHeadlessContext(1280, 720)
    gl_context.initialize()
    gl_context.make_current()

    # 2. Inicializar Motor ProjectM C++
    pm = LibProjectM(1280, 720)
    
    # pm.load_preset("ruta/a/tu/preset.milk")
    
    # 3. Ciclo de render de prueba
    for i in range(5):
        # Audio Falso Aleatorio
        fake_audio = np.random.uniform(-1.0, 1.0, 512).astype(np.float32)
        pm.add_audio_pcm(fake_audio)
        
        # Render
        gl_context.make_current()
        pm.render_frame()
        
        # Leer pixeles
        frame = gl_context.read_pixels()
        print(f"Frame {i} renderizado con exito! Shape: {frame.shape}, MaxVal: {frame.max()}")
    
    # Limpieza
    pm.destroy()
    gl_context.release()
    print("Prueba completada correctamente.")
