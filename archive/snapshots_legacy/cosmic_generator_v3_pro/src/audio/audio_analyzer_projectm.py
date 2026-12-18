# =====================================================================
# Proyecto: Generador de videos musicales de Rebeldia Cósmica
# Autor: Santiago Prado (Estudiante de Física y Compositor)
# Descripción: Analizador de audio con detección de beats exponencial inspirada en ProjectM.
# =====================================================================

import librosa
import numpy as np

def analizar_audio_projectm(ruta_audio, fps, duracion=None):
    """
    Nuevo modo de análisis de audio inspirado en la lógica de MilkDrop/ProjectM.
    Calcula umbrales de energía de decaimiento exponencial para Bass, Mid y Treble.
    """
    print(f"--- [ProjectM Mode] Analizando Audio: {ruta_audio} ---")
    
    try:
        y, sr = librosa.load(ruta_audio, duration=duracion)
    except FileNotFoundError:
        print("Error: Archivo no encontrado.")
        return None
        
    hop_length = int(sr / fps)
    total_frames = int(len(y) / hop_length)
    
    # 1. Separación espectral de bandas (Bass: <250Hz, Mid: 250Hz-2000Hz, Treble: >2000Hz)
    S = np.abs(librosa.stft(y, hop_length=hop_length))
    freqs = librosa.fft_frequencies(sr=sr)
    
    idx_bass = np.where(freqs < 250)[0]
    idx_mid = np.where((freqs >= 250) & (freqs < 2000))[0]
    idx_treble = np.where(freqs >= 2000)[0]
    
    def calculate_band_energy(indices):
        if len(indices) == 0:
            return np.zeros(S.shape[1])
        energy = np.mean(S[indices, :], axis=0)
        # Normalizar
        energy = energy / (np.max(energy) + 1e-6)
        return np.resize(energy, total_frames)
        
    bass_energy = calculate_band_energy(idx_bass)
    mid_energy = calculate_band_energy(idx_mid)
    treble_energy = calculate_band_energy(idx_treble)
    
    # 2. Detección de Beats Exponencial (ProjectM logic)
    projectm_beats = []
    projectm_onset_env = np.zeros(total_frames)
    
    long_term_energy = 0.0
    short_term_energy = 0.0
    threshold = 1.5
    decay_rate = 0.99
    
    for i in range(total_frames):
        val = bass_energy[i]
        
        # Promedios móviles exponenciales
        short_term_energy = 0.2 * val + 0.8 * short_term_energy
        long_term_energy = 0.01 * val + 0.99 * long_term_energy
        
        # Detección
        if short_term_energy > threshold * long_term_energy and i > 10:
            projectm_beats.append(i)
            threshold = 2.0  # Spike para evitar falso positivo doble
            projectm_onset_env[i] = 1.0
        
        # Decaimiento del umbral
        threshold = max(1.1, threshold * decay_rate)
        
    # Extraer Tonalidad Reina (Global Note) para el modo Chroma
    y_harmonic, _ = librosa.effects.hpss(y)
    chroma = librosa.feature.chroma_stft(y=y_harmonic, sr=sr, hop_length=hop_length)
    dom_note = np.argmax(chroma, axis=0)
    dom_note = np.resize(dom_note, total_frames)
    global_chroma = np.sum(chroma, axis=1)
    global_note = int(np.argmax(global_chroma))
    
    # Calcular tempo global
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop_length)
    
    cut_frames = np.array(projectm_beats)
    if len(cut_frames) == 0 or cut_frames[0] != 0:
        cut_frames = np.insert(cut_frames, 0, 0)
    if cut_frames[-1] < total_frames:
        cut_frames = np.append(cut_frames, total_frames)
        
    return {
        'y': y, 'sr': sr, 'total_frames': total_frames,
        'rms_perc': bass_energy, 
        'rms_harm': mid_energy,
        'cent': treble_energy, 
        'dom_note': dom_note,
        'contrast_mean': mid_energy, 
        'cymbals': treble_energy,
        'global_note': global_note,
        'tempo': tempo, 
        'cut_frames': cut_frames,
        'projectm_onset_env': projectm_onset_env,
        'bass': bass_energy,
        'mid': mid_energy,
        'treble': treble_energy
    }
