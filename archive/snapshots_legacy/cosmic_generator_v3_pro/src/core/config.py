# (C) Rebeldía Cósmica | Creado por Santiago Prado
# Cosmic Generator V3.0 Pro — Configuración Global, Constantes y Presets Cinematográficos

# Resolución de Render por defecto
WIDTH = 1280
HEIGHT = 720
FPS = 30

# Paleta Sinestésica (Cromestesia) - Formato BGR (OpenCV)
NOTE_PALETTE = [
    (0, 0, 255),    # C (Do) - Rojo
    (128, 0, 128),  # C# - Púrpura
    (0, 255, 255),  # D (Re) - Amarillo
    (128, 128, 0),  # D# - Oliva/Dorado
    (0, 215, 255),  # E (Mi) - Dorado Intenso
    (0, 0, 128),    # F (Fa) - Rojo Oscuro/Marrón
    (0, 128, 255),  # F# - Naranja Intenso
    (255, 0, 0),    # G (Sol) - Azul
    (255, 0, 128),  # G# - Violeta
    (0, 255, 0),    # A (La) - Verde
    (128, 255, 0),  # A# - Verde Azulado
    (255, 255, 0)   # B (Si) - Cian/Celeste
]

# Paleta Sinestésica Global (Envolvente de la Canción entera)
GLOBAL_MOOD_PALETTES = {
    0: 'inferno',          # C (Do)
    1: 'plasma',           # C#
    2: 'Wistia',           # D (Re)
    3: 'twilight',         # D#
    4: 'copper',           # E (Mi)
    5: 'afmhot',           # F (Fa)
    6: 'twilight_shifted', # F#
    7: 'ocean',            # G (Sol)
    8: 'seismic',          # G#
    9: 'viridis',          # A (La)
    10: 'YlGnBu',          # A#
    11: 'winter'           # B (Si)
}

# Definición de Actos Visuales por Energía (Dinámico)
# FIX V3.0: WAVE damping corregido de 0.1 (mataba la onda en 1 frame) a 0.992 / 0.985
ACTOS_LOW_ENERGY = [
    {'engine': 'MOIRE_TUNNEL', 'cmap': 'twilight',  'kaleido': False, 'p1': 0.35,  'p2': 0.2},
    {'engine': 'WAVE',         'cmap': 'ocean',     'kaleido': False, 'p1': 0.992, 'p2': 0.22},
    {'engine': 'ifs',          'cmap': 'copper',    'kaleido': True,  'p1': 0.1,   'p2': 0.0},
    {'engine': 'CPPN',         'cmap': 'twilight',  'kaleido': False, 'p1': 0.1,   'p2': 0.0},
    {'engine': 'lorenz',       'cmap': 'bone',      'kaleido': False, 'p1': 0.1,   'p2': 0.0},
]

ACTOS_MID_ENERGY = [
    {'engine': 'GS',           'cmap': 'magma',     'kaleido': False, 'p1': 0.055, 'p2': 0.062},
    {'engine': 'CLIFFORD',     'cmap': 'plasma',    'kaleido': False, 'p1': -1.4,  'p2': 1.6},
    {'engine': 'CH',           'cmap': 'viridis',   'kaleido': False, 'p1': 0.1,   'p2': 0.1},
    {'engine': 'MOIRE_TUNNEL', 'cmap': 'plasma',    'kaleido': False, 'p1': 0.55,  'p2': 0.35},
    {'engine': 'ALIEN',        'cmap': 'spring',    'kaleido': False, 'p1': 0.1,   'p2': 0.0},
    {'engine': 'OK',           'cmap': 'YlGnBu',    'kaleido': False, 'p1': 0.1,   'p2': 0.0},
]

ACTOS_HIGH_ENERGY = [
    {'engine': 'KS',           'cmap': 'inferno',   'kaleido': True,  'p1': 0.03,  'p2': 0.0},
    {'engine': 'RELATIVITY',   'cmap': 'inferno',   'kaleido': False, 'p1': 0.1,   'p2': 0.0},
    {'engine': 'MOIRE_TUNNEL', 'cmap': 'magma',     'kaleido': True,  'p1': 0.85,  'p2': 0.65},
    {'engine': 'GPE',          'cmap': 'plasma',    'kaleido': False, 'p1': -2.0,  'p2': 0.0},
    {'engine': 'CLIFFORD',     'cmap': 'inferno',   'kaleido': True,  'p1': -1.7,  'p2': 1.8},
    {'engine': 'KDV',          'cmap': 'seismic',   'kaleido': True,  'p1': 0.1,   'p2': 0.1},
    {'engine': 'WAVE',         'cmap': 'magma',     'kaleido': True,  'p1': 0.985, 'p2': 0.30},
]

# Compatibilidad legacy
ACTOS = ACTOS_LOW_ENERGY + ACTOS_MID_ENERGY + ACTOS_HIGH_ENERGY

# Preset Maestro por defecto para "Chica Lunar" (Rebeldía Cósmica)
CHICA_LUNAR_PRESET = {
    "name": "Chica Lunar - Official 3 Acts (Rebeldía Cósmica)",
    "art_preset": "chica_lunar_3_actos",
    "fps": 24,
    "posterize_fps": 12,
    "width": 1920,
    "height": 1080,
    "relief_3d_strength": 0.60,
    "grain": 0.07,
    "enable_procedural_symbols": True,
    "enable_stage_25d": True,
    "crossfade_frames": 10,
    "act_boundaries_sec": [0.0, 71.0, 158.0],
    "timeline": [
        {"start": 0.0,   "end": 18.0,  "act": 0, "engine": "MOIRE_TUNNEL", "cmap": "magma",   "kaleido": False, "label": "Intro FX Espacial"},
        {"start": 18.0,  "end": 38.0,  "act": 0, "engine": "GS",           "cmap": "magma",   "kaleido": False, "label": "Intro Rítmica / Cápsula"},
        {"start": 38.0,  "end": 71.0,  "act": 0, "engine": "WAVE",         "cmap": "plasma",  "kaleido": False, "label": "Estrofa 1 - Solo busco una señal"},
        {"start": 71.0,  "end": 101.0, "act": 1, "engine": "MOIRE_TUNNEL", "cmap": "winter",  "kaleido": True,  "label": "Estribillo 1 - Dos líneas tangentes"},
        {"start": 101.0, "end": 118.0, "act": 1, "engine": "CLIFFORD",     "cmap": "ocean",   "kaleido": False, "label": "Post-Estribillo 1 + Transición Sintes"},
        {"start": 118.0, "end": 158.0, "act": 1, "engine": "GS",           "cmap": "GnBu",    "kaleido": False, "label": "Solo Space-Funk Psicodélico"},
        {"start": 158.0, "end": 192.0, "act": 2, "engine": "RELATIVITY",   "cmap": "plasma",  "kaleido": False, "label": "Estribillo 2 - Eclipse Lunar"},
        {"start": 192.0, "end": 209.0, "act": 2, "engine": "CLIFFORD",     "cmap": "magma",   "kaleido": False, "label": "Post-Estribillo 2 + Puente Coral"},
        {"start": 209.0, "end": 236.0, "act": 2, "engine": "KS",           "cmap": "inferno", "kaleido": True,  "label": "Clímax Final - Chica Lunar"},
        {"start": 236.0, "end": 260.0, "act": 2, "engine": "MOIRE_TUNNEL", "cmap": "twilight","kaleido": False, "label": "Outro Espacial"}
    ]
}
