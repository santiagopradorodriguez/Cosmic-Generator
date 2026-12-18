import sys
import threading
import traceback
sys.path.append('src')
from render.stable.render_projectm import render_projectm_engine

def run_test():
    print("Iniciando render de prueba del usuario...")
    try:
        render_projectm_engine("testeo/master sol que se va.wav", "testeo/output_projectm.mp4", fps=30, duracion=10)
        print("Render completado sin errores.")
    except Exception as e:
        print("ERROR FATAL:")
        traceback.print_exc()

t = threading.Thread(target=run_test)
t.start()
t.join()
