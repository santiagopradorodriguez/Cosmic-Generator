from src.render.stable.render_projectm import render_projectm_engine
import numpy as np
import scipy.io.wavfile as wav

# Create a 2-second fake audio file
sample_rate = 44100
t = np.linspace(0, 2, sample_rate * 2)
audio = np.sin(2 * np.pi * 440 * t)
wav.write("fake_audio.wav", sample_rate, audio.astype(np.float32))

print("Testing full pipeline...")
render_projectm_engine("fake_audio.wav", "test_output.mp4", fps=30)
