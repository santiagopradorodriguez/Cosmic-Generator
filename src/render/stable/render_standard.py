"""
(C) Rebeldía Cósmica | Creado por Santiago Prado
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import cv2
import imageio_ffmpeg
from tqdm import tqdm
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))) # Añadir src al path

# Importar nuestros módulos
from core.efectos_visuales import CamaraVirtual, MotorFX, DirectorIA
from core.config import WIDTH, HEIGHT, FPS, ACTOS, ACTOS_LOW_ENERGY, ACTOS_MID_ENERGY, ACTOS_HIGH_ENERGY, NOTE_PALETTE
from audio.audio_analyzer import analizar_audio
from core.video_utils import unir_video_con_musica
from core.visual_entities import EspirituProcedural, SuperformaProcedural, LorenzSwarm, GeneradorHojas, BoidsSwarm, MotorRelatividad
from core.rostros_alienigenas import AlienGenerator

from core.nucleo_visual import (
    simulacion_gray_scott,
    simulacion_ks,
    simulacion_gpe,
    simulacion_ondas,
    simulacion_ohta_kawasaki,
    simulacion_cahn_hilliard,
    simulacion_kdv,
    simulacion_ifs,
    update_particles
)
from core.nucleo_neural import CPPNEngine

# Configuración FFmpeg
plt.rcParams['animation.ffmpeg_path'] = imageio_ffmpeg.get_ffmpeg_exe()

def generar_animacion_god_mode(
    ruta_audio, 
    nombre_salida_temp, 
    fps=30, 
    duracion=None, 
    seed=None, 
    allowed_engines=None, 
    use_spirits=True, 
    use_kaleido=True, 
    use_flash=True, 
    use_chroma=False, 
    use_lyrics=False, 
    lyrics_pos="Abajo", 
    use_stems=False, 
    stem_folder=None, 
    use_superposition=False,
    global_cmap=None, 
    progress_callback=None,
    hq_mode=False,
    is_reel=False
):
    """
    Función principal encargada de renderizar la animación visual reactiva al audio utilizando múltiples motores físicos.

    Esta función orquesta la simulación y composición de diversas capas visuales, integrando
    análisis de audio con sistemas dinámicos (Gray-Scott, Kuramoto-Sivashinsky, GPE, etc.), 
    efectos de post-procesamiento y geometría generativa.

    Parámetros:
    -----------
    ruta_audio : str
        Ruta absoluta o relativa al archivo de audio que se utilizará como fuente de reactividad.
    nombre_salida_temp : str
        Nombre o ruta del archivo de video temporal (sin audio) donde se guardarán los fotogramas generados (ej. 'temp.mp4').
    fps : int, opcional
        Fotogramas por segundo del video de salida. Valor por defecto: 30.
    duracion : float, opcional
        Duración máxima del render en segundos. Si es None, se renderiza la totalidad del audio. Valor por defecto: None.
    seed : int, opcional
        Semilla para el generador de números aleatorios (numpy.random) para garantizar reproducibilidad. Valor por defecto: None.
    allowed_engines : list de str, opcional
        Lista de identificadores de los motores físicos o de efectos permitidos para esta sesión (ej. ['GS', 'KS', 'lorenz']). Si es None, se usan todos.
    use_spirits : bool, opcional
        Activa o desactiva la capa de entidades visuales procedimentales (Espíritus/Metaballs). Valor por defecto: True.
    use_kaleido : bool, opcional
        Habilita el efecto de caleidoscopio dinámico (geometría de mandala). Valor por defecto: True.
    use_flash : bool, opcional
        Controla si se permiten flashes intensos en la animación mediante uso masivo de bloom y saturación, útil desactivar por fotosensibilidad. Valor por defecto: True.
    use_chroma : bool, opcional
        Activa la cromestesia: teñir o influenciar los colores del fondo usando una paleta asignada a la nota predominante. Valor por defecto: False.
    use_lyrics : bool, opcional
        Determina si se superpondrán letras sincronizadas sobre el video, extraídas vía Stable-TS u otro motor. Valor por defecto: False.
    lyrics_pos : str, opcional
        Posición de la letra en pantalla ("Abajo" o "Centro"). Valor por defecto: "Abajo".
    use_stems : bool, opcional
        Si es True, intentará leer las pistas separadas por IA para modular independientemente cada parámetro físico.
    stem_folder : str, opcional
        Ruta a la carpeta que contiene los archivos drums.wav, bass.wav, etc. si use_stems es True.
    global_cmap : str, opcional
        Nombre de un colormap de matplotlib (ej. 'viridis', 'magma') que forzará una paleta global, ignorando las de la escena. Valor por defecto: None.
    progress_callback : callable, opcional
        Función de retroalimentación invocada en cada fotograma. Su firma debe ser `progress_callback(frame_actual, total_frames)`. Valor por defecto: None.

    Retorna:
    --------
    bool
        Devuelve True si la generación y escritura del video se completó con éxito. False si hubo algún error crítico o falla en el análisis.
    """
    # 1. Análisis de Audio o Generación Sintética para Laboratorio
    if ruta_audio is None:
        print("Modo Laboratorio: Generando ruido estocástico y osciladores sintéticos...")
        t_frames = int(duracion * fps) if duracion else 300
        t_array = np.linspace(0, t_frames / fps * np.pi * 0.5, t_frames) # Oscilador a 0.5 Hz
        
        audio_data = {
            'total_frames': t_frames,
            'rms_harm': (np.sin(t_array) + 1.0) * 0.5, # Oscila entre 0 y 1
            'rms_perc': np.random.rand(t_frames) * 0.3, # Ruido leve para inestabilidad
            'contrast_mean': np.linspace(0.4, 0.6, t_frames),
            'cymbals': np.zeros(t_frames),
            'spectral_centroid': np.linspace(0.4, 0.6, t_frames),
            'chroma': np.zeros((12, t_frames)),
            'main_note_names': ['C'] * t_frames,
            'dom_note': np.zeros(t_frames, dtype=int)
        }
        use_lyrics = False
    else:
        if use_stems and stem_folder and os.path.exists(stem_folder):
            from audio.audio_analyzer import analizar_stems
            audio_data = analizar_stems(stem_folder, fps, duracion)
            if not audio_data:
                print("Fallback: Error al cargar stems, volviendo a análisis mono-pista...")
                from audio.audio_analyzer import analizar_audio
                audio_data = analizar_audio(ruta_audio, fps, duracion)
        else:
            from audio.audio_analyzer import analizar_audio
            audio_data = analizar_audio(ruta_audio, fps, duracion)
            
    if not audio_data:
        return False
        
    # --- SINERGIA CROMÁTICA GLOBAL ---
    # Si la Cromestesia está activada y no se forzó un mapa manualmente, 
    # la Tonalidad Reina dictará la paleta de toda la canción.
    if use_chroma and 'global_note' in audio_data and global_cmap is None:
        from core.config import GLOBAL_MOOD_PALETTES
        global_note = audio_data['global_note']
        global_cmap = GLOBAL_MOOD_PALETTES.get(global_note, 'viridis')
        print(f"[CROMESTESIA GLOBAL] Tonalidad Reina detectada: {global_note}. Forzando Paleta Sinestésica: {global_cmap}")
    
    total_frames = audio_data['total_frames']

    if seed is not None:
        print(f"Usando Seed: {seed}")
        np.random.seed(seed)

    # 1.5 Motor de Letras (Lyrics)
    lyrics_engine = None
    if use_lyrics:
        try:
            from audio.motor_lyrics import LyricsEngine
            print(f"--- 1.5. Extrayendo/Alineando Letras ---")
            lyrics_engine = LyricsEngine(ruta_audio, max_duration=duracion, position=lyrics_pos, progress_callback=progress_callback, is_reel=is_reel)
        except Exception as e:
            print(f"Advertencia: Error cargando LyricsEngine: {e}")

    print(f"--- 2. Inicializando Motor de Física (Numba Accelerated) ---")

    # Reel Mode Resolution Override
    if is_reel:
        WIDTH, HEIGHT = 1080, 1920
    else:
        from core.config import WIDTH as C_WIDTH, HEIGHT as C_HEIGHT
        WIDTH, HEIGHT = C_WIDTH, C_HEIGHT
        
    W, H = WIDTH, HEIGHT
    aspect_ratio = WIDTH / HEIGHT
   
    # --- INICIALIZACIÓN DE BUFFERS FÍSICOS ---
    # Resolución reducida para la simulación (se escala después)
    # En modo HQ usamos resolución completa (gs_scale=1), de lo contrario reducimos por rendimiento
    gs_scale = 1 if hq_mode else 3
    gs_w, gs_h = WIDTH // gs_scale, HEIGHT // gs_scale
    
    # 1. Gray-Scott (Turing)
    U = np.ones((gs_h, gs_w), dtype=np.float32)
    V = np.zeros((gs_h, gs_w), dtype=np.float32)
    U_next = np.zeros_like(U); V_next = np.zeros_like(V)
    
    # Sembrar perturbación inicial ALEATORIA (Varios puntos al azar)
    num_seeds = np.random.randint(5, 15)
    for _ in range(num_seeds):
        ry, rx = np.random.randint(0, gs_h), np.random.randint(0, gs_w)
        size = np.random.randint(5, 25)
        V[max(0, ry-size):min(gs_h, ry+size), max(0, rx-size):min(gs_w, rx+size)] = np.random.uniform(0.4, 0.6)
   
    Da, Db = 0.16, 0.08
   
    # 2. Kuramoto-Sivashinsky (Caos)
    ks_u = np.zeros((gs_h, gs_w), dtype=np.float32)
    ks_u_next = np.zeros_like(ks_u)
    # Ruido inicial
    ks_u += np.random.normal(0, 0.1, (gs_h, gs_w))
    
    # 3. Gross-Pitaevskii (Cuántica)
    gpe_psi_r = np.exp(-(np.linspace(-2, 2, gs_w)**2)) * np.ones((gs_h, 1)) # Solitón inicial
    gpe_psi_r = gpe_psi_r.astype(np.float32)
    gpe_psi_i = np.zeros_like(gpe_psi_r)
    gpe_psi_r_next = np.zeros_like(gpe_psi_r)
    gpe_psi_i_next = np.zeros_like(gpe_psi_i)
    gpe_V = np.zeros((gs_h, gs_w), dtype=np.float32) # Potencial
    
    # 4. Ondas (Wave Equation) - NUEVO
    wave_u = np.zeros((gs_h, gs_w), dtype=np.float32)
    wave_u_prev = np.zeros((gs_h, gs_w), dtype=np.float32)
    wave_u_next = np.zeros((gs_h, gs_w), dtype=np.float32)
    
    # 5. Cahn-Hilliard (Aceite/Agua) - NUEVO
    ch_u = np.random.uniform(-1, 1, (gs_h, gs_w)).astype(np.float32)
    ch_u_next = np.zeros_like(ch_u)
    
    # 6. Partículas de Flujo - NUEVO
    num_particles = 5000
    p_pos = np.random.rand(num_particles, 2) * [gs_w, gs_h]
    p_vel = np.zeros((num_particles, 2), dtype=np.float32)
    
    # === ESTADO INICIAL (CPPN) ===
    cppn_engine = CPPNEngine(WIDTH // 4, HEIGHT // 4, hidden_size=24, num_layers=4, seed=seed)
    p_pos = p_pos.astype(np.float32)
    p_vel = p_vel.astype(np.float32)
    
    # 7. KdV (Solitones) - NUEVO
    kdv_u = np.zeros((gs_h, gs_w), dtype=np.float32)
    kdv_u_next = np.zeros_like(kdv_u)
    
    # 8. Caos 3D y Fractales IFS - NUEVO
    lorenz_u = np.zeros((gs_h, gs_w), dtype=np.float32)
    lorenz_parts = np.random.uniform(-20, 20, (100000, 3)).astype(np.float32)
    ifs_grid = np.zeros((gs_h, gs_w), dtype=np.float32)

    # --- INICIALIZAR NUEVOS ELEMENTOS (OPENCV PURO) ---
    lorenz_swarm = LorenzSwarm(WIDTH, HEIGHT, num_attractors=12) # Aumentado masivamente para Caos 3D
    alien_gen = AlienGenerator(gs_w, gs_h)
    gen_hojas = GeneradorHojas(WIDTH, HEIGHT)
    boids_swarm = BoidsSwarm(WIDTH, HEIGHT, num_boids=250)
    
    # --- INICIALIZAR GEOMETRÍA SAGRADA ---
    superforma = SuperformaProcedural(WIDTH, HEIGHT)
    
    # --- INICIALIZAR AGUJERO NEGRO (RELATIVIDAD) ---
    motor_relatividad = MotorRelatividad(WIDTH, HEIGHT)
    
    # --- INICIALIZAR ESPÍRITUS ---
    # Creamos 7 entidades con semillas aleatorias para que sean distintas
    espiritus = []
    num_espiritus = 0
    if use_spirits:
        num_espiritus = 7
        espiritus = [EspirituProcedural(WIDTH, HEIGHT, seed_val=i*100) for i in range(num_espiritus)]
        # Posiciones distribuidas
        pos_espiritus = np.linspace(-5.0, 5.0, num_espiritus)
    
    # Variable para la rotación de color acumulativa
    hue_accumulator = 0.0

    # Inicializar MotorFX estático para el Productor
    fx_producer = MotorFX(WIDTH, HEIGHT)

    # --- INICIALIZAR COLA DE MULTIPROCESAMIENTO (HÍBRIDO GIL-FREE) ---
    import threading
    from queue import Queue
    
    render_queue = Queue(maxsize=30)
    
    out_w, out_h = (1920, 1080) if hq_mode else (WIDTH, HEIGHT)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(nombre_salida_temp, fourcc, fps, (out_w, out_h))
    
    def consumer_thread():
        camara = CamaraVirtual(out_w, out_h)
        fx = MotorFX(out_w, out_h)
        prev_idx_acto_consumer = -1
        
        while True:
            try:
                item = render_queue.get()
                if item is None:
                    break
                    
                (i, frame_final, kick, harm, cymbals_val, textura, use_flash_local, use_lyrics_local, ai_cmd) = item
                
                # --- UPSCALING INICIAL PARA POST-PROCESAMIENTO HQ ---
                # Hacemos el upscale ANTES de la cámara para que el zoom no estire los píxeles de baja resolución
                if hq_mode:
                    frame_final = cv2.resize(frame_final, (out_w, out_h), interpolation=cv2.INTER_LANCZOS4)
                    gaussian_3 = cv2.GaussianBlur(frame_final, (0, 0), 2.0)
                    frame_final = cv2.addWeighted(frame_final, 1.5, gaussian_3, -0.5, 0)
                
                # --- CONTROL DE CÁMARA ESTRUCTURAL ---
                if 'cut_frames' in audio_data and len(audio_data['cut_frames']) > 0:
                    idx_acto_consumer = int(np.searchsorted(audio_data['cut_frames'], i, side='right')) - 1
                else:
                    # Fallback basado en el progreso lineal
                    idx_acto_consumer = int((i / total_frames) * len(local_actos)) if 'local_actos' in locals() else 0
                    
                if ai_cmd and ai_cmd.get("cut"):
                    camara.mode = ai_cmd["mode"]
                    camara.angle += __import__("random").uniform(-10.0, 10.0)
                    prev_idx_acto_consumer = idx_acto_consumer # sync
                elif i == 0 or idx_acto_consumer != prev_idx_acto_consumer:
                    prev_idx_acto_consumer = idx_acto_consumer
                    is_chorus = (textura > 0.7 or kick > 0.8)
                    camara.randomize_mode(is_chorus=is_chorus)
                
                
                # --- POST-PROCESAMIENTO ---
                # 1. Plasma Melt Feedback (Derretimiento Orgánico)
                frame_final = fx.plasma_melt_feedback(frame_final, decay=0.85 + (harm * 0.1), kick=kick)
                
                # 2. Ruido Analógico VHS Cósmico (Plasma texturizado)
                if textura > 0.5:
                    frame_final = fx.aplicar_vhs_noise(frame_final, intensity=textura)
                    
                # 3. Cámara Virtual (Movimiento)
                camara.update(energy=harm, kick=kick, snare=cymbals_val, bass=textura)
                if cymbals_val > 0.6 or kick > 0.75:
                    camara.angle += 0.2 * (1 if i % 20 < 10 else -1)
                frame_final = camara.aplicar(frame_final)
                
                # 4. Bloom, God Rays y Aberración Cromática (Glow de fondo)
                if use_flash_local:
                    # Strobe Lightning en platillos extremos
                    if cymbals_val > 0.85 and i % 2 == 0:
                        frame_final = 255 - frame_final # Inversión negativa (Flash VJ)
                    elif kick > 0.9 and i % 3 == 0:
                        frame_final = np.ones_like(frame_final) * 255 # Flash blanco puro
                    else:
                        frame_final = fx.aplicar_bloom(frame_final, intensity=0.15 + (kick * 0.3), threshold=180)
                        frame_final = fx.apply_god_rays(frame_final, intensity=kick * 0.4, threshold=200)
                        frame_final = fx.aberracion_cromatica(frame_final, strength=5.0 + kick * 15 + textura * 15)
                    
                # 5. Tipografía Cinética Reactiva (Encima de todo)
                if lyrics_engine and use_lyrics_local:
                    tiempo_actual = i / float(fps)
                    # La letra crece y tiembla con la energía armónica (voces) y bombo
                    elastic_scale = 1.0 + (harm * 0.3) + (kick * 0.1)
                    frame_final = lyrics_engine.draw(frame_final, tiempo_actual, kick=kick, scale_mod=elastic_scale)

                # 6. Marca de agua
                es_freemium = True
                if es_freemium:
                    wm_text = "Generated by Cosmic Generator V2"
                    cv2.putText(frame_final, wm_text, (out_w - 500, out_h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7 if not hq_mode else 1.0, (150, 150, 150), 2, cv2.LINE_AA)
                    
                out.write(frame_final)
                render_queue.task_done()
            except Exception as e:
                print(f"Error en Consumer Thread: {e}")
                import traceback
                traceback.print_exc()
                # Vaciar la cola para evitar que el productor se quede bloqueado
                while not render_queue.empty():
                    try:
                        render_queue.get_nowait()
                    except:
                        pass
                break
                
    consumer = threading.Thread(target=consumer_thread)
    consumer.start()
   
    # Estado para aleatoriedad de escenas
    director_ia = DirectorIA(fps) if use_stems else None
    prev_idx_acto = -1
    scene_flags = {'lorenz': False, 'leaves': False, 'superforma': False}

    try:
        # Filtrar ACTOS según motores permitidos
        local_actos = ACTOS
        if allowed_engines:
            local_actos = [a for a in ACTOS if a['engine'] in allowed_engines]
            
            # FIX: Inyectar motores seleccionados que no estén en ACTOS
            present_engines = set(a['engine'] for a in local_actos)
            for eng in allowed_engines:
                if eng not in present_engines:
                    # Inyectar acto genérico
                    local_actos.append({'engine': eng, 'cmap': 'viridis', 'kaleido': False, 'p1': 0.1, 'p2': 0.1})

            if not local_actos:
                print("⚠️ Advertencia: Ningún motor seleccionado coincide con ACTOS. Usando todos.")
                local_actos = ACTOS
        else:
            local_actos.append({'engine': 'PROJECTM', 'cmap': 'viridis', 'kaleido': False, 'p1': 0.1, 'p2': 0.1})

        # Hacer que el Modo Mix sea verdaderamente caótico/aleatorio en su orden
        if allowed_engines is None or len(allowed_engines) > 1:
            import random
            random.shuffle(local_actos)

        # Optimizaciones de Memoria: Pre-alojar matrices para evitar fugas (Garbage Collector Overhead)
        bg_layer = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
        overlay_layer = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)

        # --- PRE-RENDERIZADO DE PROJECTM (AISLADO EN SUBPROCESO) ---
        projectm_cap = None
        has_projectm = ('PROJECTM' in allowed_engines) if allowed_engines else True
        if has_projectm:
            print("--- Pre-renderizando ProjectM en subproceso para aislar OpenGL ---")
            temp_pm_out = "temp_projectm_render.mp4"
            import subprocess
            cmd = [
                sys.executable,
                os.path.join(os.path.dirname(__file__), "render_projectm.py"),
                "--audio", ruta_audio,
                "--output", temp_pm_out,
                "--fps", str(fps),
                "--width", str(WIDTH),
                "--height", str(HEIGHT)
            ]
            if duracion is not None:
                cmd.extend(["--duracion", str(duracion)])
            try:
                if ruta_audio is not None:
                    subprocess.run(cmd, check=True)
                    projectm_cap = cv2.VideoCapture(temp_pm_out)
            except Exception as e:
                print(f"Error pre-renderizando ProjectM: {e}")
                projectm_cap = None

        for i in tqdm(range(total_frames), desc="Renderizando Física + Geometría"):
            if progress_callback:
                progress_callback(i, total_frames)

            # --- DATOS DE AUDIO (Master Fallbacks) ---
            kick = audio_data['rms_perc'][i] if i < len(audio_data['rms_perc']) else 0
            harm = audio_data['rms_harm'][i] if i < len(audio_data['rms_harm']) else 0
            nota = audio_data['dom_note'][i] if i < len(audio_data['dom_note']) else 0
            textura = audio_data['contrast_mean'][i] if i < len(audio_data['contrast_mean']) else 0
            cymbals_val = audio_data['cymbals'][i] if i < len(audio_data['cymbals']) else 0
            
            ai_cmd = None
            # --- SINESTESIA MULTI-STEM (NUEVO FASE 14) ---
            if 'stems' in audio_data:
                drums_onsets = audio_data['stems']['drums_onsets'][i] if i < len(audio_data['stems']['drums_onsets']) else 0
                bass_rms = audio_data['stems']['bass_rms'][i] if i < len(audio_data['stems']['bass_rms']) else 0
                vocals_rms = audio_data['stems']['vocals_rms'][i] if i < len(audio_data['stems']['vocals_rms']) else 0
                other_cent = audio_data['stems']['other_cent'][i] if i < len(audio_data['stems']['other_cent']) else 0
                
                # Director IA: Análisis en tiempo real
                if director_ia:
                    sentiment = director_ia.analyze_frame(drums_onsets, bass_rms, vocals_rms, other_cent)
                    force_cut, new_mode = director_ia.decide_camera_cut(None, drums_onsets, harm)
                    ai_cmd = {"cut": force_cut, "mode": new_mode, "cmap": director_ia.target_cmap}

                # Ruteo específico de instrumentos a fuerzas físicas:
                kick = drums_onsets      # Batería controla flash, aberración cromática y partículas caóticas
                harm = vocals_rms        # Voces controlan intensidad luminosa base y aparición de letras
                textura = bass_rms       # Bajo controla viscosidad, grosor del plasma y gravedad
                cymbals_val = other_cent # Sintetizadores/Pads controlan rotación fractal y vórtices
            
            # Sanitización extra para la nota (asegurar rango 0-11)
            nota = int(nota) % 12
           
            # --- LEER FRAME DE PROJECTM ---
            pm_frame = None
            if projectm_cap is not None:
                ret, p_f = projectm_cap.read()
                if ret:
                    pm_frame = cv2.resize(p_f, (WIDTH, HEIGHT))
                    
            # ============================
            progreso = i / total_frames
            
            # Selector de escena estructural dinámico basado en Energía
            if 'cut_frames' in audio_data and len(audio_data['cut_frames']) > 0:
                idx_acto = int(np.searchsorted(audio_data['cut_frames'], i, side='right')) - 1
                if idx_acto < 0: idx_acto = 0
                
                # Despacho por energía
                if 'cut_energies' in audio_data and idx_acto < len(audio_data['cut_energies']):
                    energy = audio_data['cut_energies'][idx_acto]
                    
                    if energy > 0.7:
                        pool = ACTOS_HIGH_ENERGY
                    elif energy < 0.35:
                        pool = ACTOS_LOW_ENERGY
                    else:
                        pool = ACTOS_MID_ENERGY
                        
                    # Aplicar filtros si el usuario restringió motores
                    if allowed_engines:
                        pool = [a for a in pool if a['engine'] in allowed_engines]
                        
                    if not pool:
                        pool = local_actos # Fallback global
                else:
                    pool = local_actos
                    
                escena = pool[idx_acto % len(pool)]
            else:
                idx_acto = int(progreso * len(local_actos))
                if idx_acto >= len(local_actos): idx_acto = len(local_actos) - 1
                escena = local_actos[idx_acto]

            # MOD: Aleatoriedad al cambiar de escena
            # MOD: Aleatoriedad al cambiar de escena y configuración inicial
            if i == 0 or idx_acto != prev_idx_acto:
                prev_idx_acto = idx_acto
                # Solo activar Lorenz/IFS si están permitidos
                use_lorenz = ('lorenz' in allowed_engines) if allowed_engines else True
                use_geometry = ('ifs' in allowed_engines) if allowed_engines else True
                
                chance_lorenz = 1.0 if (allowed_engines and len(allowed_engines) == 1 and 'lorenz' in allowed_engines) else 0.15
                
                scene_flags['lorenz'] = True if escena['engine'] == 'lorenz' else ((np.random.rand() < chance_lorenz) and use_lorenz)
                scene_flags['leaves'] = np.random.rand() < 0.3
                scene_flags['spirits'] = np.random.rand() < 0.2
                chance_superforma = 1.0 if (allowed_engines and len(allowed_engines) == 1 and 'ifs' in allowed_engines) else 0.05
                scene_flags['superforma'] = True if escena['engine'] == 'ifs' else ((np.random.rand() < chance_superforma) and use_geometry)
            
            bg_layer = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            img_norm = np.zeros((gs_h, gs_w), dtype=np.float32)
            
            # --- CONTROL CFL (DT DINÁMICO) ---
            # Si hay mucho caos (kick alto), reducimos el paso de tiempo para estabilidad
            dt_dynamic = 1.0 / (1.0 + kick * 2.0)

            # --- EJECUTAR MOTOR SEGÚN LA ESCENA ---
            if use_superposition and 'stems' in audio_data:
                # 1. BASS -> Gray-Scott (Magma)
                f_gs = 0.04 + (bass_rms * 0.02)
                k_gs = 0.06 - (drums_onsets * 0.005)
                if np.mean(V) < 0.001 or np.mean(V) > 0.99:
                     V[gs_h//2-20:gs_h//2+20, gs_w//2-20:gs_w//2+20] = np.random.uniform(0.4, 0.6, (40, 40))
                for _ in range(8):
                    simulacion_gray_scott(U, V, U_next, V_next, Da, Db, f_gs, k_gs, dt=1.0 * dt_dynamic)
                    U, U_next = U_next, U
                    V, V_next = V_next, V
                img_gs = V / (np.max(V) + 1e-6)
                
                # 2. VOCALS -> Wave (Cyan water)
                if vocals_rms > 0.2:
                    ry, rx = np.random.randint(1, gs_h-1), np.random.randint(1, gs_w-1)
                    wave_u[ry, rx] += np.random.uniform(-1, 1) * vocals_rms
                if np.max(np.abs(wave_u)) > 50.0:
                    wave_u *= 0.5
                    wave_u_prev *= 0.5
                # Fill missing seed_mask
                simulacion_ondas(wave_u, wave_u_prev, wave_u_next, 0.995, 0.1 * dt_dynamic, None)
                wave_u_prev, wave_u, wave_u_next = wave_u, wave_u_next, wave_u_prev
                img_wave = np.clip(0.5 + (wave_u * 0.5), 0, 1)
                
                # 3. DRUMS -> Particles (White explosions)
                grad_y, grad_x = np.gradient(wave_u) 
                force_field = np.stack((grad_x, grad_y), axis=2) * 50.0
                force_field = np.nan_to_num(force_field, nan=0.0)
                update_particles(p_pos, p_vel, force_field, gs_w, gs_h, 0.95, 2.0 * (1 + drums_onsets * 3), None)
                img_part = np.zeros((gs_h, gs_w), dtype=np.float32)
                for pi in range(num_particles):
                    px, py = int(p_pos[pi, 0]), int(p_pos[pi, 1])
                    if 0 <= px < gs_w and 0 <= py < gs_h:
                        img_part[py, px] = 0.8
                img_part = cv2.GaussianBlur(img_part, (3, 3), 0)
                
                # 4. OTHER -> KS (Green neon)
                if other_cent > 0.5: ks_u += np.random.normal(0, 0.5, ks_u.shape)
                if np.max(np.abs(ks_u)) > 1e3 or np.any(np.isnan(ks_u)):
                    ks_u = np.zeros_like(ks_u) + np.random.normal(0, 0.1, ks_u.shape)
                for _ in range(4):
                    simulacion_ks(ks_u, ks_u_next, dt=0.1 * dt_dynamic)
                    ks_u, ks_u_next = ks_u_next, ks_u
                ks_u = np.nan_to_num(ks_u, nan=0.0, posinf=10.0, neginf=-10.0)
                ks_blur = cv2.GaussianBlur(ks_u, (5, 5), 0)
                min_v, max_v = np.nanmin(ks_blur), np.nanmax(ks_blur)
                denom = max_v - min_v
                img_ks = np.zeros_like(ks_blur) if denom < 1e-6 else (ks_blur - min_v) / denom

            elif not use_superposition and escena['engine'] == 'GS':
                # Gray-Scott
                # SINESTESIA DE FORMA: La textura del sonido define la "biología"
                # Sonido suave (textura baja) = Manchas (f alto)
                # Sonido rugoso (textura alta) = Gusanos/Caos (f bajo)
                f = escena['p1'] + (harm * 0.01)
                k = escena['p2'] - (kick * 0.005)
                
                # HOMEOSTASIS: Si el sistema muere (todo 0 o todo 1), reinyectar vida
                if np.mean(V) < 0.001 or np.mean(V) > 0.99:
                     V[gs_h//2-20:gs_h//2+20, gs_w//2-20:gs_w//2+20] = np.random.uniform(0.4, 0.6, (40, 40))

                for _ in range(8):
                    simulacion_gray_scott(U, V, U_next, V_next, Da, Db, f, k, dt=1.0 * dt_dynamic)
                    U, U_next = U_next, U
                    V, V_next = V_next, V
                img_norm = V / (np.max(V) + 1e-6)
                
            elif escena['engine'] == 'KS':
                # Kuramoto-Sivashinsky
                dt_ks = escena['p1']
                if kick > 0.5: ks_u += np.random.normal(0, 0.5, ks_u.shape)
                
                # HOMEOSTASIS: Si KS explota, reiniciar
                if np.max(np.abs(ks_u)) > 1e3 or np.any(np.isnan(ks_u)):
                    ks_u = np.zeros_like(ks_u) + np.random.normal(0, 0.1, ks_u.shape)
                
                for _ in range(4):
                    simulacion_ks(ks_u, ks_u_next, dt=dt_ks * dt_dynamic)
                    ks_u, ks_u_next = ks_u_next, ks_u
                
                # FIX: Sanitización de NaNs/Infs para evitar RuntimeWarning
                ks_u = np.nan_to_num(ks_u, nan=0.0, posinf=10.0, neginf=-10.0)
                ks_blur = cv2.GaussianBlur(ks_u, (5, 5), 0)
                
                # FIX: Normalización segura (Evita división por cero)
                min_v, max_v = np.nanmin(ks_blur), np.nanmax(ks_blur)
                denom = max_v - min_v
                if denom < 1e-6: img_norm = np.zeros_like(ks_blur)
                else: img_norm = (ks_blur - min_v) / denom
                
            elif escena['engine'] == 'GPE':
                # Gross-Pitaevskii
                gpe_V[:] = 0.1 * (1 + kick) * (np.linspace(-1, 1, gs_w)**2)
                g = escena['p1']
                for _ in range(10):
                    simulacion_gpe(gpe_psi_r, gpe_psi_i, gpe_psi_r_next, gpe_psi_i_next, gpe_V, g, dt=0.002 * dt_dynamic)
                    gpe_psi_r, gpe_psi_r_next = gpe_psi_r_next, gpe_psi_r
                    gpe_psi_i, gpe_psi_i_next = gpe_psi_i_next, gpe_psi_i
                
                # --- HOMEOSTASIS GLOBAL (GPE) ---
                if np.any(np.isnan(gpe_psi_r)) or np.max(np.abs(gpe_psi_r)) > 1e4:
                    gpe_psi_r[:] = np.exp(-(np.linspace(-2, 2, gs_w)**2)).reshape(-1, 1)
                    gpe_psi_i[:] = 0

                gpe_dens = gpe_psi_r**2 + gpe_psi_i**2
                # Contraste adaptativo para evitar pantalla blanca
                d_min, d_max = np.min(gpe_dens), np.max(gpe_dens)
                img_norm = (gpe_dens - d_min) / (d_max - d_min + 1e-8)
                # Corrección gamma extra (luego se aplica la general)
                img_norm = img_norm**1.5
                
            elif escena['engine'] == 'WAVE':
                # Ecuación de Ondas
                damping = escena['p1']
                c2 = escena['p2'] * dt_dynamic
                # Inyectar gotas con el audio
                if kick > 0.4 or harm > 0.6:
                    ry, rx = np.random.randint(1, gs_h-1), np.random.randint(1, gs_w-1)
                    wave_u[ry, rx] += np.random.uniform(-1, 1) * kick
                
                # HOMEOSTASIS WAVE
                if np.max(np.abs(wave_u)) > 50.0:
                    wave_u *= 0.5
                    wave_u_prev *= 0.5 # CORRECCIÓN FÍSICO: Escalar prev también para evitar choque no físico
                
                # FIX: Añadido argumento faltante (seed_mask=None)
                simulacion_ondas(wave_u, wave_u_prev, wave_u_next, damping, c2)
                wave_u_prev, wave_u, wave_u_next = wave_u, wave_u_next, wave_u_prev
                
                img_norm = 0.5 + (wave_u * 0.5) # Centrar en gris medio
                img_norm = np.clip(img_norm, 0, 1) # Asegurar rango
                
            elif escena['engine'] == 'OK':
                # Ohta-Kawasaki (Allen-Cahn extendido - Burbujas y laberintos estables)
                gamma = 0.5 + textura * 0.5
                mobility = 0.1 + kick * 0.05
                simulacion_ohta_kawasaki(ch_u, ch_u_next, dt=0.05 * dt_dynamic, gamma=gamma, mobility=mobility)
                ch_u, ch_u_next = ch_u_next, ch_u
                img_norm = (ch_u + 1.0) / 2.0 # Normalizar de -1,1 a 0,1

            elif escena['engine'] == 'CH':
                # Cahn-Hilliard (Verdadera Separación de Fases)
                gamma = 1.0
                mobility = 1.0 * (1 + kick)
                # Inyección de ruido masivo si el sistema está muy plano (evita que se congele)
                if np.max(ch_u) - np.min(ch_u) < 0.1:
                    ch_u += np.random.uniform(-1, 1, ch_u.shape).astype(np.float32)
                
                # Iterar más veces para que las manchas engorden visiblemente
                for _ in range(15):
                    simulacion_cahn_hilliard(ch_u, ch_u_next, dt=0.001 * dt_dynamic, gamma=gamma, mobility=mobility)
                    ch_u, ch_u_next = ch_u_next, ch_u
                img_norm = (ch_u + 1) / 2 # Normalizar de -1,1 a 0,1
                
            elif escena['engine'] == 'KDV':
                # Korteweg-de Vries (Zakharov-Kuznetsov)
                # p1: alpha (no-linealidad), p2: beta (dispersión)
                alpha = escena['p1'] * 6.0
                beta = escena['p2'] * 2.0
                
                # Inyección de energía (Solitones aleatorios)
                if kick > 0.5:
                    ry, rx = np.random.randint(2, gs_h-2), np.random.randint(2, gs_w-2)
                    kdv_u[ry-2:ry+2, rx-2:rx+2] += np.random.uniform(-2, 2)
                
                # Homeostasis
                if np.max(np.abs(kdv_u)) > 20.0:
                    kdv_u *= 0.5
                
                for _ in range(4):
                    simulacion_kdv(kdv_u, kdv_u_next, dt=0.05 * dt_dynamic, alpha=alpha, beta=beta)
                    kdv_u, kdv_u_next = kdv_u_next, kdv_u
                
                # Normalización
                kdv_blur = cv2.GaussianBlur(kdv_u, (3, 3), 0)
                # FIX: Usar nanmin/nanmax para evitar crash por NaNs
                min_v, max_v = np.nanmin(kdv_blur), np.nanmax(kdv_blur)
                denom = max_v - min_v
                if denom < 1e-6: img_norm = np.zeros_like(kdv_blur)
                else: img_norm = (kdv_blur - min_v) / denom
                
            elif escena['engine'] == 'PARTICLES':
                # Sistema de Partículas
                # Usamos el campo de ondas o ruido como fuerza
                damp = escena['p1']
                speed = escena['p2'] * (1 + kick * 2)
                
                # Generar campo de fuerza basado en ruido Perlin (simulado con ondas suaves)
                # Ojo: Usamos wave_u temporalmente para generar gradientes
                
                # --- SANITIZACIÓN (Evitar NaNs) ---
                wave_u = np.nan_to_num(wave_u, nan=0.0)
                wave_u_prev = np.nan_to_num(wave_u_prev, nan=0.0)
                
                # FIX: Añadido argumento faltante (seed_mask=None)
                simulacion_ondas(wave_u, wave_u_prev, wave_u_next, 0.99, 0.1 * dt_dynamic, None)
                wave_u_prev, wave_u, wave_u_next = wave_u, wave_u_next, wave_u_prev
                
                grad_y, grad_x = np.gradient(wave_u)
                force_field = np.stack((grad_x, grad_y), axis=2) * 50.0
                force_field = np.nan_to_num(force_field, nan=0.0)
                
                # FIX: Añadido argumento faltante (seed_mask=None)
                update_particles(p_pos, p_vel, force_field, gs_w, gs_h, damp, speed, None)
                
            elif escena['engine'] == 'ALIEN':
                # Rostros Alienígenas / Psicodélicos
                img_alien = alien_gen.procesar(harm, kick, cymbals_val)
                # AlienGenerator retorna BGR [0-255]. img_norm espera float [0-1] o escala de grises.
                # Convertiremos a float [0-1] y luego aplicaremos color custom o simplemente dejamos que el pipeline fluya.
                img_alien_gray = cv2.cvtColor(img_alien, cv2.COLOR_BGR2GRAY)
                img_norm = img_alien_gray.astype(np.float32) / 255.0
                
                # Superponemos la imagen a color real en la capa de BG para que mantenga sus colores nativos
                bg_layer[:] = cv2.resize(img_alien, (WIDTH, HEIGHT))
                
            elif escena['engine'] == 'CPPN':
                # Neural Engine
                t_neural = i / fps
                cppn_output = cppn_engine.generate_frame(t_neural, harm + kick)
                # cppn_output ya está normalizado de 0 a 1
                img_norm = cppn_output
                
                # Recuperar partículas perdidas (NaNs)
                if np.isnan(p_pos).any():
                    p_pos = np.nan_to_num(p_pos, nan=gs_w/2)
                    p_vel = np.nan_to_num(p_vel, nan=0.0)

            elif escena['engine'] == 'PROJECTM':
                pass

            elif escena['engine'] == 'CLIFFORD':
                # Simulación 2D Pura: Atractor Caótico de Clifford
                # Es un mapeo discreto 2D que genera patrones fractales espectaculares.
                a, b, c, d = -1.4, 1.6, 1.0, 0.7 # Parámetros estándar de Clifford
                
                # Perturbación con el audio
                a += kick * 0.1
                b -= harm * 0.1
                
                # p_pos actúa como el estado (x,y) normalizado de -2 a 2
                x_idx = np.clip(p_pos[:, 0].astype(int), 0, gs_w-1)
                y_idx = np.clip(p_pos[:, 1].astype(int), 0, gs_h-1)
                
                # Renderizar densidad tipo llama (Flame Fractal)
                lorenz_u *= 0.85 # Decay para rastro 2D
                np.add.at(lorenz_u, (y_idx, x_idx), 1.0)
                
                img_norm = np.log1p(lorenz_u)
                img_norm /= (np.max(img_norm) + 1e-6)
                
            elif escena['engine'] == 'ifs':
                # Geometría Sagrada (Mandalas Dinámicos en lugar de triángulos)
                # Forzamos un mínimo de 5 lados (Pentágono/Hexágono) para que parezca una flor/estrella y NO un triángulo
                num_vertices = 5 + int(np.clip(textura * 4, 0, 4))
                
                # Rotación súper lenta (Casi mística)
                global_angle = i * 0.0003
                
                # Para asegurar que siempre se vea como un fractal (con huecos), s debe ser menor al límite.
                base_s = 0.35
                    
                # Hacemos que "respire" hacia ABAJO con la música
                s = base_s - (harm * 0.1)
                s = np.clip(s, 0.1, 0.49)
                
                transform_matrix = np.zeros((num_vertices, 6), dtype=np.float32)
                prob = np.ones(num_vertices, dtype=np.float32) / num_vertices
                
                R = 4.0 
                for v in range(num_vertices):
                    angle = global_angle + (2 * np.pi * v / num_vertices)
                    vx = R * np.cos(angle)
                    vy = R * np.sin(angle)
                    transform_matrix[v] = [s, 0.0, 0.0, s, (1-s)*vx, (1-s)*vy]
                
                ifs_grid *= 0.65 # Decay rápido para que cambie de forma fluidamente
                
                iters = 30000 + int(kick * 70000)
                simulacion_ifs(ifs_grid, iters, transform_matrix, prob, cx=gs_w/6, cy=gs_h/6)
                
                img_norm = np.log1p(ifs_grid)
                img_norm = (img_norm - np.min(img_norm)) / (np.max(img_norm) - np.min(img_norm) + 1e-6)

            if escena['engine'] == 'PARTICLES':
                # Dibujar partículas en img_norm
                img_norm = np.zeros((gs_h, gs_w), dtype=np.float32)
                for pi in range(num_particles):
                    px, py = int(p_pos[pi, 0]), int(p_pos[pi, 1])
                    if 0 <= px < gs_w and 0 <= py < gs_h:
                        img_norm[py, px] = 0.55 # Reducir brillo base aún más (antes 0.75)
                # Blur para que parezcan luces
                img_norm = cv2.GaussianBlur(img_norm, (3, 3), 0)

            # --- COLOREADO Y EFECTOS ---
            if use_superposition and 'stems' in audio_data and escena['engine'] != 'PROJECTM':
                cmap_gs = plt.get_cmap('magma')
                cmap_wave = plt.get_cmap('GnBu') # cyan water
                cmap_ks = plt.get_cmap('plasma')
                
                layer_gs = (cmap_gs(np.clip(img_gs**1.2, 0, 1))[:, :, :3] * 255).astype(np.uint8)
                layer_wave = (cmap_wave(np.clip(img_wave**1.2, 0, 1))[:, :, :3] * 255).astype(np.uint8)
                layer_ks = (cmap_ks(np.clip(img_ks**1.2, 0, 1))[:, :, :3] * 255).astype(np.uint8)
                
                layer_part = np.zeros((gs_h, gs_w, 3), dtype=np.uint8)
                layer_part[img_part > 0] = 255
                
                layer_gs = cv2.resize(layer_gs, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
                layer_wave = cv2.resize(layer_wave, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
                layer_ks = cv2.resize(layer_ks, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
                layer_part = cv2.resize(layer_part, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
                
                # Fusión aditiva HDR
                bg_layer = cv2.addWeighted(layer_gs, 0.6, layer_wave, 0.6, 0)
                bg_layer = cv2.addWeighted(bg_layer, 1.0, layer_ks, 0.5, 0)
                bg_layer = cv2.add(bg_layer, layer_part)
            elif use_superposition and 'stems' in audio_data and escena['engine'] == 'PROJECTM' and pm_frame is not None:
                layer_part = np.zeros((gs_h, gs_w, 3), dtype=np.uint8)
                layer_part[img_part > 0] = 255
                layer_part = cv2.resize(layer_part, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
                bg_layer = pm_frame.copy()
                bg_layer = cv2.add(bg_layer, layer_part)
            else:
                if escena['engine'] == 'PROJECTM' and pm_frame is not None:
                    bg_layer = pm_frame.copy()
                else:
                    cmap_name = global_cmap if global_cmap else escena['cmap']
                    if ai_cmd and ai_cmd.get("cmap"):
                        cmap_name = ai_cmd["cmap"]
                    cmap = plt.get_cmap(cmap_name)
                    
                    # CORRECCIÓN GAMMA (CONTRASTE):
                    # FIX: Restauramos gamma a 1.2 para no aplastar la simulación a negro
                    img_norm = np.clip(img_norm, 0.0, 1.0)
                    img_norm = np.power(img_norm, 1.2) 
                    
                    bg_layer = (cmap(img_norm)[:, :, :3] * 255).astype(np.uint8)
            
            # EFECTO PSICODÉLICO 1: Rotación de Color Global
            # El color gira lentamente, y rápido cuando hay mucha energía armónica
            # FIX: Solo rotamos el color si la Cromestesia Global está APAGADA.
            if not use_chroma:
                hue_accumulator += 0.5 + (harm * 5.0)
                bg_layer = fx_producer.shift_hue(bg_layer, int(hue_accumulator))
            
            # Forzar fondo negro si el motor principal es exclusivamente Caos 3D o Partículas
            if escena['engine'] in ['lorenz', 'PARTICLES']:
                bg_layer = np.zeros_like(bg_layer)
            
            if escena['engine'] == 'PROJECTM' and pm_frame is None:
                bg_layer = np.zeros_like(bg_layer)
            
            # --- EFECTO CALEIDOSCOPIO (MANDALA) ---
            if 'kaleido' in escena and escena['kaleido'] and use_kaleido:
                bg_layer = fx_producer.kaleidoscopio(bg_layer, active=escena['kaleido'])

            # Escalar a HD
            bg_layer = cv2.resize(bg_layer, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)
           
            # Oscurecer el fondo si la música es baja
            # FIX: Establecer piso mínimo (0.4) para que la física no desaparezca
            bg_layer = (bg_layer * (0.4 + harm * 0.6)).astype(np.uint8)

            # --- UPDATE GEOMETRÍA Y OBJETOS (OPENCV NEON) ---
            overlay_layer = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
            # 1. Lorenz Swarm (Sigue a los platillos)
            dt_lorenz = 0.0003 # Ralentizado drásticamente para movimiento elegante
            if cymbals_val > 0.6:
                dt_lorenz = 0.0006
            
            # Extraer color dominante de la nota actual para las capas superiores
            target_color_bgr = NOTE_PALETTE[nota]
            
            lorenz_color = target_color_bgr if use_chroma else None
            lorenz_swarm.update(overlay_layer, dt_lorenz, kick, cymbals_val, visible=scene_flags['lorenz'], color_bgr_override=lorenz_color)

            if escena['engine'] == 'RELATIVITY':
                motor_relatividad.render(bg_layer, kick, harm, target_color_bgr)
            
            # 2. Generador de Hojas
            if scene_flags['leaves']:
                if kick > 0.7 and np.random.rand() < 0.3:
                    hx = np.random.uniform(-3, 3)
                    hy = np.random.uniform(-2, 2)
                    color_hoja = (target_color_bgr[2]/255, target_color_bgr[1]/255, target_color_bgr[0]/255)
                    gen_hojas.spawn(hx, hy, color_hoja)
            
            gen_hojas.update(overlay_layer, kick, harm)
            
            # 3. Superforma (Arte Matemático)
            color_mpl = (target_color_bgr[2]/255.0, target_color_bgr[1]/255.0, target_color_bgr[0]/255.0)
            if scene_flags['superforma']:
                superforma.update(overlay_layer, i*0.02, kick, harm, color_mpl)
            
            # 4. Espíritus (Metaballs/Trails)
            # FIX: Hacemos que los espíritus aparezcan aleatoriamente con baja probabilidad
            if scene_flags.get('spirits', False) and escena['engine'] != 'lorenz':
                num_active_spirits = int(1 + (num_espiritus - 1) * (progreso ** 1.5))
                for idx, esp in enumerate(espiritus):
                    if idx < num_active_spirits:
                        t_esp = i * 0.05 + (idx * 13.0) 
                        esp.update(overlay_layer, pos_espiritus[idx], -0.5, 0.8, t_esp, kick, harm, color_mpl)
                        
            # 5. Enjambre Boids (Partículas Audio-reactivas)
            if escena['engine'] != 'lorenz':
                boids_swarm.update(overlay_layer, kick, cymbals_val, color_bgr_override=target_color_bgr)
            
            # Aplicar suave resplandor (Neon Glow) al overlay
            overlay_layer = cv2.GaussianBlur(overlay_layer, (3, 3), 0)
            
            # ============================
            # COMPOSICIÓN (Blending)
            # ============================
            # FIX BLENDING: Usar Additive Blending puro para no perder pixeles brillantes (Adiós a las pantallas negras)
            frame_final = cv2.add(bg_layer, overlay_layer)

            # --- POST-PROCESADO (FASE 12: Melting World & Fractales) ---
            # 1.1 Melting World (Fisheye Distortion Sub-Bass)
            frame_final = fx_producer.melting_world_fisheye(frame_final, kick)
            
            # 1.2 Mandelbrot Noise Overlay
            t = i / fps
            frame_final = fx_producer.mandelbrot_overlay(frame_final, t, intensity=0.3 * harm)
            
            # 1.3 Datamoshing Biológico (Pixel Sorting por luminancia)
            frame_final = fx_producer.datamosh_biologico(frame_final, energy=harm, kick=kick)
            
            # 1.4 Efectos VJ Extremos
            frame_final = fx_producer.aberracion_cromatica_ritmica(frame_final, kick, cymbals_val)
            frame_final = fx_producer.vision_infrarroja_neon(frame_final, trigger=(harm > 0.85 and kick > 0.8))
            frame_final = fx_producer.agujero_negro_remap(frame_final, phase=harm, trigger=(kick > 0.9))
            frame_final = fx_producer.time_slice_glitch(frame_final, trigger=(cymbals_val > 0.8))
            
            # --- ENVIAR A COLA DE RENDER ---
            # El productor hace la física, el consumidor hace OpenCV. Timeout para evitar deadlock.
            if not consumer.is_alive():
                print("Error: El hilo consumidor ha muerto. Abortando render.")
                break
            
            # --- MEJORA CALIDAD VISUAL: SHARPEN SUTIL ---
            kernel_sharpen = np.array([[-0.1, -0.1, -0.1],
                                       [-0.1,  1.8, -0.1],
                                       [-0.1, -0.1, -0.1]])
            frame_final = cv2.filter2D(frame_final, -1, kernel_sharpen)
            
            try:
                render_queue.put((i, frame_final, kick, harm, cymbals_val, textura, use_flash, use_lyrics, ai_cmd), timeout=5.0)
            except:
                print("Error: Cola llena y consumidor bloqueado.")
                break
# --- FINALIZAR HILOS ---
        try:
            render_queue.put(None, timeout=2.0)
        except:
            pass
        consumer.join()
        out.release()
        if projectm_cap is not None:
            projectm_cap.release()
        
        # === CONSTRUCCIÓN DEL VIDEO FINAL ===
        if ruta_audio is None:
            print("Guardando simulación de Laboratorio (Sin Audio)... Convirtiendo a H.264")
            try:
                nombre_salida_final_temp = nombre_salida_temp.replace(".mp4", "_final_video.mp4")
                try:
                    from moviepy import VideoFileClip
                except ImportError:
                    from moviepy.editor import VideoFileClip
                
                video = VideoFileClip(nombre_salida_temp)
                video.write_videofile(nombre_salida_final_temp, codec="libx264", audio=False)
                
                import shutil
                if os.path.exists(nombre_salida_final_temp):
                    shutil.move(nombre_salida_final_temp, nombre_salida_temp)
                    return True
                return False
            except Exception as e:
                print(f"Error comprimiendo video de laboratorio: {e}")
                return False
        else:
            # La interfaz (app.py) se encargará de mezclar el audio, evitamos el doble muxing.
            print("Renderizado físico completado. Cediendo control a la Interfaz para Mezcla de Audio.")
            return True

    except Exception as e:
        print(f"Error critico: {e}")
        import traceback
        traceback.print_exc()
        return False

# ==========================================
# RUN
# ==========================================
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generador de Visuales Cuánticos")
    parser.add_argument("audio", nargs="?", default=r"data\Rebeldía Cosmica - Sol Que se Va.flac", help="Ruta del archivo de audio")
    parser.add_argument("--test", action="store_true", help="Renderizar solo 20 segundos de prueba")
    parser.add_argument("--duration", type=float, help="Duración personalizada en segundos")
    parser.add_argument("--seed", type=int, help="Semilla aleatoria")
    parser.add_argument("--engines", nargs="+", help="Lista de motores permitidos")
    parser.add_argument("--no-spirits", action="store_true", help="Desactivar espíritus")
    parser.add_argument("--no-kaleido", action="store_true", help="Desactivar caleidoscopio")
    parser.add_argument("--no-flash", action="store_true", help="Modo seguro (sin flashes fuertes)")
    parser.add_argument("--chroma", action="store_true", help="Activar color por nota")
    parser.add_argument("--lyrics", action="store_true", help="Activar Motor de Letras")
    parser.add_argument("--cmap", type=str, help="Mapa de color global")
    parser.add_argument("--output", type=str, help="Ruta de salida")
    
    args = parser.parse_args()
    
    CANCION = args.audio
    TEMP = "temp_godmode.mp4"
    FINAL = args.output if args.output else "Rebeldia_Cosmica_Official.mp4"
   
    if args.duration:
        DURACION_TEST = args.duration
    else:
        DURACION_TEST = 20 if args.test else None
   
    if generar_animacion_god_mode(CANCION, TEMP, fps=30, duracion=DURACION_TEST, seed=args.seed, allowed_engines=args.engines, use_spirits=not args.no_spirits, use_kaleido=not args.no_kaleido, use_flash=not args.no_flash, use_chroma=args.chroma, use_lyrics=args.lyrics, global_cmap=args.cmap):
        unir_video_con_musica(TEMP, CANCION, FINAL, duracion=DURACION_TEST)