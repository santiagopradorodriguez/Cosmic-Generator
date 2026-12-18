import sys
import threading
sys.path.append('src')
from render.stable.render_projectm import render_projectm_engine

def run_test():
    print("Iniciando en hilo secundario...")
    render_projectm_engine("fake_audio.wav", "test_output_thread.mp4", fps=30)
    print("Completado en hilo secundario.")

t = threading.Thread(target=run_test)
t.start()
t.join()
