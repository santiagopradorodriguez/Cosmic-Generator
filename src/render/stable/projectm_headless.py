# ==============================================================================
# Proyecto: NANDU LSD - Sistema de Adquisición EMG y Deep Learning
# Autores: Lucas Braunstein y Santiago Prado
# Institución: Laboratorio de Sistemas Dinámicos (LSD) - FCEyN, UBA
# Descripción: Inicializacion Headless (EGL) para libprojectM
# ==============================================================================

import os
os.environ["PYOPENGL_PLATFORM"] = "egl"
import moderngl
import numpy as np

class ProjectMHeadlessContext:
    """
    Inicializa un contexto EGL headless de forma segura para usar con libprojectM.
    Evita conflictos con la arquitectura multi-hilo de Streamlit.
    """
    def __init__(self, width=1280, height=720):
        self.width = width
        self.height = height
        self.ctx = None
        self.fbo = None
        self.color_renderbuffer = None
        self.depth_renderbuffer = None
        
        # Forzar el uso de EGL a nivel de variables de entorno para PyOpenGL/moderngl
        pass
        
    def initialize(self):
        """
        Crea el contexto OpenGL headless.
        Debe llamarse dentro del hilo donde libprojectM hara el render.
        """
        if self.ctx is not None:
            return
            
        try:
            # moderngl auto-detectara EGL en Linux sin display gracias a backend='egl'
            self.ctx = moderngl.create_context(standalone=True, backend='egl')
            
            # Crear un Framebuffer (FBO) para que libprojectM dibuje en el
            self.color_renderbuffer = self.ctx.renderbuffer((self.width, self.height))
            self.depth_renderbuffer = self.ctx.depth_renderbuffer((self.width, self.height))
            
            self.fbo = self.ctx.framebuffer(
                color_attachments=[self.color_renderbuffer],
                depth_attachment=self.depth_renderbuffer
            )
            
            self.fbo.use()
            self.fbo.clear(0.0, 0.0, 0.0, 1.0)
            print("[ProjectMHeadless] Contexto EGL inicializado correctamente con moderngl.")
            
        except Exception as e:
            print(f"[ProjectMHeadless] Error al crear contexto EGL: {e}")
            raise e

    def make_current(self):
        """
        Hace que el framebuffer off-screen sea el activo.
        Llamar a esto antes de invocar el render de libprojectM.
        """
        if self.fbo:
            self.fbo.use()

    def read_pixels(self):
        """
        Lee los pixeles del FBO a CPU y los devuelve como numpy array RGB.
        """
        if not self.fbo:
            raise RuntimeError("Contexto no inicializado.")
            
        raw_data = self.fbo.read(components=3, dtype='f1')
        
        # Convertimos de bytes a numpy array
        image = np.frombuffer(raw_data, dtype=np.uint8).reshape((self.height, self.width, 3))
        
        # Invertir verticalmente (OpenGL lee desde la esquina inferior izquierda)
        image = np.flipud(image)
        return image
        
    def release(self):
        """
        Libera recursos y contexto.
        """
        if self.fbo:
            self.fbo.release()
            self.fbo = None
        if self.color_renderbuffer:
            self.color_renderbuffer.release()
            self.color_renderbuffer = None
        if self.depth_renderbuffer:
            self.depth_renderbuffer.release()
            self.depth_renderbuffer = None
        if self.ctx:
            self.ctx.release()
            self.ctx = None
