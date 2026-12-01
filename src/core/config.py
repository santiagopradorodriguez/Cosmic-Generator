# (C) Rebeldia Cosmica | Creado por Santiago Prado
# Cosmic Generator V6.0 Final - Configuracion Global, Catalogo de Motores y Presets

WIDTH = 1280
HEIGHT = 720
FPS = 30

ALL_V6_ENGINES = [
    "SPACETIME_FABRIC",
    "CHLADNI_CYMATICS",
    "QUANTUM_ORBITALS",
    "CURL_SPIRITS",
    "DEEP_SPACE_WARP",
    "CONSTELLATION_WEB",
    "OPTICS_OIL_SLICK",
    "OPTICS_CAUSTICS",
    "OPTICS_QUANTUM_KERR",
    "COUPLED_OIL_SLICK",
    "COUPLED_CAUSTICS",
    "COUPLED_QUANTUM_KERR",
    "MOIRE_TUNNEL",
    "GS",
    "WAVE",
    "KS",
    "GPE",
    "CH",
    "OK",
    "KDV",
    "CLIFFORD",
    "LENIA",
    "LBM",
    "CHAOS",
    "IFS",
    "PROJECTM",
    "CPPN",
    "ALIEN",
    "RELATIVITY",
]

ALL_V4_ENGINES = ALL_V6_ENGINES

ENGINE_DESCRIPTIONS = {
    "SPACETIME_FABRIC": "V10 Native 1080p: Tela espacio-temporal 3D (paraboloide de Flamm + ondas gravitacionales) con 2 haces geodesicos curvos.",
    "CHLADNI_CYMATICS": "V10 Native 1080p: Cimatica real con 24,000 granos de polvo estelar cristalizando mandalas nodales en cada acorde.",
    "QUANTUM_ORBITALS": "V10 Native 1080p: Armonicos Esfericos 3D reales Y_l^m(theta, phi) con 30,000 particulas bioluminiscentes.",
    "CURL_SPIRITS": "V10 Native 1080p: Espectros de seda 3D en pareja por Curl-Noise sin divergencia bailando al stem vocal.",
    "DEEP_SPACE_WARP": "V8 Native 1080p Vector: 3D Starfield con aceleracion Warp, orbitas keplerianas y constelaciones sobre negro absoluto.",
    "CONSTELLATION_WEB": "V8 Native 1080p Vector: Red de constelaciones astronomicas (estilo Objects: Meanwhile) con brillo cobalto profundo.",
    "OPTICS_OIL_SLICK": "Optics Lab v6.2: Navier-Stokes (LBM D2Q9) advectando Gray-Scott con diagrama de Pearson e interferencia real Thin-Film (650/532/460 nm).",
    "OPTICS_CAUSTICS": "Optics Lab v6.2: Ecuacion de Ondas 2D como lente liquida (Snell RGB) refractando un atractor de Clifford con redes de causticas.",
    "OPTICS_QUANTUM_KERR": "Optics Lab v6.2: Gross-Pitaevskii SSFM con Domain Coloring cuantico, vortices topologicos y lente gravitacional de Kerr.",
    "COUPLED_OIL_SLICK": "Ecosistema V6: Fluido Navier-Stokes (LBM) advectando reaccion-difusion Gray-Scott con interferencia optica Thin-Film (proyeccion liquida 70s).",
    "COUPLED_CAUSTICS": "Ecosistema V6: Ondas fisicas refractando por Ley de Snell un fractal caotico de Clifford con redes de causticas prismaticas.",
    "COUPLED_QUANTUM_KERR": "Ecosistema V6: Condensado cuantico Gross-Pitaevskii con coloracion de fase compleja curvado por lente gravitacional de Kerr.",
    "MOIRE_TUNNEL": "Tunel hipnotico de interferencia de ondas concentricas y patrones Moire en resolucion completa.",
    "GS": "Gray-Scott: Morfogenesis y patrones biologicos de Turing (reaccion-difusion).",
    "WAVE": "Ecuacion de Ondas 2D: Interferencia liquida y ondas estacionarias reactivas a impulsos.",
    "KS": "Kuramoto-Sivashinsky: Turbulencia caotica y llamas no lineales de alta energia.",
    "GPE": "Gross-Pitaevskii: Condensado cuantico con vortices de fase compleja.",
    "CH": "Cahn-Hilliard: Separacion termodinamica de fases (aceite y agua).",
    "OK": "Ohta-Kawasaki: Membranas celulares y laberintos topologicos estables.",
    "KDV": "Korteweg-de Vries: Ondas solitarias (solitones) y propagacion dispersiva.",
    "CLIFFORD": "Atractor de Clifford: Flame Fractal 2D de alta nitidez en espacio de fases.",
    "LENIA": "Lenia: Vida artificial matematica basada en automatas celulares continuos.",
    "LBM": "Lattice Boltzmann (D2Q9): Dinamica de fluidos computacional y vorticidad real.",
    "CHAOS": "Atractor 3D de Aizawa: Orbitas no lineales con estelas volumetricas.",
    "IFS": "Fractales IFS: Geometria sagrada y mandalas recursivos por Juego del Caos.",
    "PROJECTM": "Shader hibrido estilo MilkDrop / ProjectM con deformacion por pixel.",
    "CPPN": "Red Neuronal Compositional Pattern Producing Network guiada por Lorenz.",
    "ALIEN": "Pareidolia biomecanica con Domain Warping y simetria bilateral.",
    "RELATIVITY": "Relatividad General: Lente gravitacional de Schwarzschild/Kerr y disco de acrecion.",
}

ALL_V4_TRANSITIONS = ["cut", "cyber_slice", "zoom_whip", "liquid_dissolve", "luma_burn", "cross_dissolve", "glitch_warp", "beat_flash", "palette_morph"]
ALL_V7_CAMERA_MODES = ["auto", "kinetic_zoom", "drift_float", "slow_push_in", "orbital_sway", "elastic_punch", "tunnel_dive", "static"]

ALL_LYRICS_STYLES = [
    "cyberpunk_modular_neon", "cyberpunk_hud", "cyberpunk_neon_hollow", "kinetic_editorial_split", "retro_chrome_70s", "letter_reveal", "word_mask_rise", "monumental_split", "cinema_editorial", "kinetic_word_pop", "syllable_pulse", "spatial_orbit_3d",
    "liquid_acid_v5", "neon_glow", "glitch_rgb", "typewriter_progressive", "elastic_bounce",
]

BLENDER_HARDWARE_PROFILES = {
    "AUTO": "Auto-Detectar Hardware (GPU Dedicada vs Integrada/CPU)",
    "INTEGRATED_FAST": "Sin GPU Dedicada - Fast EEVEE Next (10 samples, Nebulosa 4D sin volumetricos pesados)",
    "HIGH_END_GPU": "GPU Dedicada - Cinema HQ (32 samples, Volumetricos reales, Maxima densidad GN)",
    "CYCLES_CPU_OIDN": "Cycles CPU + OpenImageDenoise (32 samples, Path Tracing limpio)",
}

NOTE_PALETTE = [
    (0, 0, 255), (128, 0, 128), (0, 255, 255), (128, 128, 0),
    (0, 215, 255), (0, 0, 128), (0, 128, 255), (255, 0, 0),
    (255, 0, 128), (0, 255, 0), (128, 255, 0), (255, 255, 0),
]

GLOBAL_MOOD_PALETTES = {
    0: "inferno", 1: "plasma", 2: "Wistia", 3: "twilight",
    4: "copper", 5: "afmhot", 6: "twilight_shifted", 7: "ocean",
    8: "seismic", 9: "viridis", 10: "YlGnBu", 11: "winter",
}

ACTOS_LOW_ENERGY = [
    {"engine": "MOIRE_TUNNEL", "cmap": "twilight", "kaleido": False, "p1": 0.35, "p2": 0.2},
    {"engine": "WAVE", "cmap": "ocean", "kaleido": False, "p1": 0.992, "p2": 0.22},
    {"engine": "LENIA", "cmap": "magma", "kaleido": False, "p1": 0.15, "p2": 0.017},
    {"engine": "ifs", "cmap": "copper", "kaleido": True, "p1": 0.1, "p2": 0.0},
    {"engine": "CPPN", "cmap": "twilight", "kaleido": False, "p1": 0.1, "p2": 0.0},
    {"engine": "lorenz", "cmap": "bone", "kaleido": False, "p1": 0.1, "p2": 0.0},
]

ACTOS_MID_ENERGY = [
    {"engine": "COUPLED_OIL_SLICK", "cmap": "magma", "kaleido": False, "p1": 0.055, "p2": 0.062},
    {"engine": "GS", "cmap": "magma", "kaleido": False, "p1": 0.055, "p2": 0.062},
    {"engine": "CLIFFORD", "cmap": "plasma", "kaleido": False, "p1": -1.4, "p2": 1.6},
    {"engine": "LBM", "cmap": "inferno", "kaleido": False, "p1": 0.9, "p2": 0.1},
    {"engine": "CH", "cmap": "viridis", "kaleido": False, "p1": 0.1, "p2": 0.1},
    {"engine": "MOIRE_TUNNEL", "cmap": "plasma", "kaleido": False, "p1": 0.55, "p2": 0.35},
    {"engine": "ALIEN", "cmap": "spring", "kaleido": False, "p1": 0.1, "p2": 0.0},
    {"engine": "OK", "cmap": "YlGnBu", "kaleido": False, "p1": 0.1, "p2": 0.0},
]

ACTOS_HIGH_ENERGY = [
    {"engine": "COUPLED_CAUSTICS", "cmap": "ocean", "kaleido": False, "p1": 0.1, "p2": 0.0},
    {"engine": "COUPLED_QUANTUM_KERR", "cmap": "plasma", "kaleido": False, "p1": -2.0, "p2": 0.0},
    {"engine": "KS", "cmap": "inferno", "kaleido": True, "p1": 0.03, "p2": 0.0},
    {"engine": "RELATIVITY", "cmap": "inferno", "kaleido": False, "p1": 0.1, "p2": 0.0},
    {"engine": "CHAOS", "cmap": "plasma", "kaleido": False, "p1": 0.95, "p2": 3.5},
    {"engine": "MOIRE_TUNNEL", "cmap": "magma", "kaleido": True, "p1": 0.85, "p2": 0.65},
    {"engine": "GPE", "cmap": "plasma", "kaleido": False, "p1": -2.0, "p2": 0.0},
    {"engine": "CLIFFORD", "cmap": "inferno", "kaleido": True, "p1": -1.7, "p2": 1.8},
    {"engine": "KDV", "cmap": "seismic", "kaleido": True, "p1": 0.1, "p2": 0.1},
    {"engine": "WAVE", "cmap": "magma", "kaleido": True, "p1": 0.985, "p2": 0.30},
]

ACTOS = ACTOS_LOW_ENERGY + ACTOS_MID_ENERGY + ACTOS_HIGH_ENERGY

DEFAULT_UNIVERSAL_PRESET = {
    "name": "Universal Synesthetic Physics V6 (Auto-Adaptive)",
    "art_preset": "liquid_oil_cinema",
    "palette": "liquid_oil_70s",
    "optics_mode": "thin_film",
    "fps": 24,
    "posterize_fps": 0,
    "width": 1920,
    "height": 1080,
    "crf": 18,
    "relief_3d_strength": 0.65,
    "grain": 0.025,
    "moire_scale": 0.80,
    "enable_procedural_symbols": False,
    "enable_climax_tesseract": True,
    "enable_stage_25d": False,
    "crossfade_frames": 14,
    "lyrics_style": "cyberpunk_modular_neon",
    "lyrics_pos": "Centro",
    "lyrics_above_master": True,
    "auto_stems": True,
    "act_boundaries_sec": [0.0, 60.0, 140.0],
    "timeline": [
        {"start": 0.0,   "end": 20.0,  "act": 0, "engine": "WAVE",                 "cmap": "magma",   "palette": "liquid_oil_70s",   "optics_mode": "thin_film",     "kaleido": False, "transition": "cut",            "show_tesseract": False, "label": "Act 1 - Intro"},
        {"start": 20.0,  "end": 60.0,  "act": 0, "engine": "COUPLED_OIL_SLICK",    "cmap": "magma",   "palette": "obsidian_magenta", "optics_mode": "thin_film",     "kaleido": False, "transition": "cross_dissolve", "show_tesseract": False, "label": "Act 1 - Verse Flow"},
        {"start": 60.0,  "end": 100.0, "act": 1, "engine": "COUPLED_CAUSTICS",     "cmap": "ocean",   "palette": "electric_cobalt",  "optics_mode": "caustics",      "kaleido": False, "transition": "beat_flash",     "show_tesseract": False, "label": "Act 2 - Chorus Caustics"},
        {"start": 100.0, "end": 140.0, "act": 1, "engine": "LENIA",                "cmap": "viridis", "palette": "acid_emerald",     "optics_mode": "thin_film",     "kaleido": False, "transition": "palette_morph",  "show_tesseract": False, "label": "Act 2 - Bridge / Solo"},
        {"start": 140.0, "end": 200.0, "act": 2, "engine": "COUPLED_QUANTUM_KERR", "cmap": "plasma",  "palette": "crimson_eclipse",  "optics_mode": "quantum_phase", "kaleido": False, "transition": "glitch_warp",    "show_tesseract": True,  "label": "Act 3 - Climax Singularity"},
        {"start": 200.0, "end": 300.0, "act": 2, "engine": "MOIRE_TUNNEL",         "cmap": "twilight","palette": "mercury_monochrome","optics_mode": "standard",     "kaleido": False, "transition": "cross_dissolve", "show_tesseract": False, "label": "Act 3 - Outro"},
    ],
}

CHICA_LUNAR_PRESET = {
    "name": "Sample Preset: Chica Lunar (3 Acts - Rebeldia Cosmica)",
    "art_preset": "chica_lunar_3_actos",
    "palette": "obsidian_magenta",
    "optics_mode": "thin_film",
    "fps": 24,
    "posterize_fps": 0,
    "width": 1920,
    "height": 1080,
    "crf": 18,
    "relief_3d_strength": 0.62,
    "grain": 0.025,
    "moire_scale": 1.0,
    "enable_procedural_symbols": True,
    "enable_climax_tesseract": True,
    "enable_stage_25d": False,
    "crossfade_frames": 14,
    "lyrics_style": "cyberpunk_modular_neon",
    "lyrics_pos": "Centro",
    "lyrics_above_master": True,
    "auto_stems": True,
    "act_boundaries_sec": [0.0, 71.0, 158.0],
    "timeline": [
        {"start": 0.0,   "end": 18.0,  "act": 0, "engine": "MOIRE_TUNNEL",         "cmap": "magma",   "palette": "obsidian_magenta", "optics_mode": "standard",      "kaleido": False, "transition": "cut",            "show_tesseract": False, "label": "Intro FX"},
        {"start": 18.0,  "end": 38.0,  "act": 0, "engine": "COUPLED_OIL_SLICK",    "cmap": "magma",   "palette": "liquid_oil_70s",   "optics_mode": "thin_film",     "kaleido": False, "transition": "cross_dissolve", "show_tesseract": False, "label": "Intro Groove"},
        {"start": 38.0,  "end": 71.0,  "act": 0, "engine": "WAVE",                 "cmap": "plasma",  "palette": "obsidian_magenta", "optics_mode": "caustics",      "kaleido": False, "transition": "palette_morph",  "show_tesseract": False, "label": "Verse 1"},
        {"start": 71.0,  "end": 101.0, "act": 1, "engine": "MOIRE_TUNNEL",         "cmap": "winter",  "palette": "electric_cobalt",  "optics_mode": "standard",      "kaleido": True,  "transition": "beat_flash",     "show_tesseract": False, "label": "Chorus 1"},
        {"start": 101.0, "end": 118.0, "act": 1, "engine": "COUPLED_CAUSTICS",     "cmap": "ocean",   "palette": "electric_cobalt",  "optics_mode": "caustics",      "kaleido": False, "transition": "glitch_warp",    "show_tesseract": False, "label": "Post-Chorus 1"},
        {"start": 118.0, "end": 138.0, "act": 1, "engine": "COUPLED_OIL_SLICK",    "cmap": "GnBu",    "palette": "liquid_oil_70s",   "optics_mode": "thin_film",     "kaleido": False, "transition": "cross_dissolve", "show_tesseract": False, "label": "Solo Part 1 (LBM+GS)"},
        {"start": 138.0, "end": 158.0, "act": 1, "engine": "LENIA",                "cmap": "viridis", "palette": "acid_emerald",     "optics_mode": "thin_film",     "kaleido": False, "transition": "palette_morph",  "show_tesseract": False, "label": "Solo Part 2 (Lenia)"},
        {"start": 158.0, "end": 192.0, "act": 2, "engine": "COUPLED_QUANTUM_KERR", "cmap": "plasma",  "palette": "crimson_eclipse",  "optics_mode": "quantum_phase", "kaleido": False, "transition": "beat_flash",     "show_tesseract": False, "label": "Chorus 2 (Quantum Kerr)"},
        {"start": 192.0, "end": 209.0, "act": 2, "engine": "CHAOS",                "cmap": "magma",   "palette": "crimson_eclipse",  "optics_mode": "standard",      "kaleido": False, "transition": "glitch_warp",    "show_tesseract": False, "label": "Bridge (Aizawa 3D)"},
        {"start": 209.0, "end": 236.0, "act": 2, "engine": "KS",                   "cmap": "inferno", "palette": "crimson_eclipse",  "optics_mode": "thin_film",     "kaleido": True,  "transition": "beat_flash",     "show_tesseract": True,  "label": "Climax Singularity"},
        {"start": 236.0, "end": 260.0, "act": 2, "engine": "MOIRE_TUNNEL",         "cmap": "twilight","palette": "mercury_monochrome","optics_mode": "standard",     "kaleido": False, "transition": "cross_dissolve", "show_tesseract": False, "label": "Outro"},
    ],
}
