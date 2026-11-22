# Cosmic Optics Lab — Psicodelia por Óptica Física Real (Rebeldía Cósmica)

Laboratorio enfocado y sin relleno para probar el nuevo rumbo visual: **cero colormaps científicos de Matplotlib, cero recortes pegados y cero bloat**. Toda la psicodelia nace de **óptica física real** aplicada sobre **ecuaciones físicas acopladas**.

## Los 3 Ecosistemas Físico-Ópticos Incluidos
1. **`oil_slick_lbm_gs` — Proyección Líquida Iridiscente:**
   - Navier-Stokes (`LBM D2Q9`) adveccionando físicamente las concentraciones químicas de `Gray-Scott`.
   - La curva de tensión musical navega el diagrama de fases de Pearson $(f, k)$ (gotas laminares → mitosis → laberintos turbulentos).
   - Coloreado por **Interferencia de Películas Delgadas** ($\Delta = 2 n d \cos	heta$ en 650/532/460 nm) + brillo especular aceitoso.
2. **`caustics_wave_clifford` — Cáusticas Refractivas:**
   - Ecuación de Ondas 2D excitada por `drums` y `bass` actuando como lente líquida (Ley de Snell con dispersión cromática $n_R, n_G, n_B$).
   - Refracta en tiempo real un **Atractor Caótico de Clifford** detrás y enfoca redes reales de luz cáustica por transporte de fotones.
3. **`quantum_kerr_gpe` — Óptica Cuántica + Relatividad:**
   - Condensado cuántico de **Gross-Pitaevskii** resuelto por **Split-Step Fourier (SSFM)** (incondicionalmente estable).
   - **Domain Coloring Cuántico** + detección real de **vórtices topológicos** (winding numbers $\pm 2\pi$) + **Lente Gravitacional de Kerr** (frame-dragging + anillo de fotones con Doppler beaming).

## Comandos Rápidos para Probar en 2 Minutos

### 1. Comparar los 3 mundos en 3 imágenes HD (tarda ~5 segundos)
```bash
python render_lab.py --compare-worlds
```
Abrí `previews/preview_oil_slick_lbm_gs.png`, `previews/preview_caustics_wave_clifford.png` y `previews/preview_quantum_kerr_gpe.png`.

### 2. Renderizar 15 segundos de prueba cruzando el estribillo de "Chica Lunar" (`1:05` a `1:20`)
```bash
python render_lab.py "master chica lunar nuevo.flac" --world oil_slick_lbm_gs --start-sec 65 --duration 15 --output RENDERS/lab_oil_slick_15s.mp4
python render_lab.py "master chica lunar nuevo.flac" --world caustics_wave_clifford --start-sec 65 --duration 15 --output RENDERS/lab_caustics_15s.mp4
python render_lab.py "master chica lunar nuevo.flac" --world quantum_kerr_gpe --start-sec 65 --duration 15 --output RENDERS/lab_quantum_kerr_15s.mp4
```

### 3. Modo Autónomo (para cualquier canción de tu disco)
```bash
python render_lab.py "mi_cancion.flac" --world auto --width 1920 --height 1080 --output RENDERS/mi_cancion_optics.mp4
```
