# (C) Rebeldia Cosmica | Cosmic-Generator V2.5 Commercial
import numpy as np
import cv2

try:
    from numba import jit, prange
    HAS_NUMBA = True
except ImportError:
    HAS_NUMBA = False
    def jit(*args, **kwargs):
        def decorator(func): return func
        return decorator
    def prange(*args): return range(*args)

_LAP9_KERNEL = (np.array([
    [0.2,  0.8, 0.2],
    [0.8, -4.0, 0.8],
    [0.2,  0.8, 0.2],
], dtype=np.float32) / (1.2 ** 2))

_LAP5_KS = (np.array([
    [0.0,  1.0, 0.0],
    [1.0, -4.0, 1.0],
    [0.0,  1.0, 0.0],
], dtype=np.float32) / (1.5 ** 2))


def simulacion_gray_scott_fast(U, V, out_U, out_V, Du, Dv, f, k, dt, seed_mask=None, tension=0.0):
    """Vectorized C++/OpenCV Gray-Scott reaction-diffusion (works identically with or without Numba)."""
    k_mod = float(k) + float(tension) * 0.015
    lap_u = cv2.filter2D(U, cv2.CV_32F, _LAP9_KERNEL, borderType=cv2.BORDER_REFLECT_101)
    lap_v = cv2.filter2D(V, cv2.CV_32F, _LAP9_KERNEL, borderType=cv2.BORDER_REFLECT_101)
    uvv = U * V * V
    du = float(Du) * lap_u - uvv + float(f) * (1.0 - U)
    dv = float(Dv) * lap_v + uvv - (float(f) + k_mod) * V
    np.add(U, du * float(dt), out=out_U)
    np.add(V, dv * float(dt), out=out_V)
    if seed_mask is not None:
        m = seed_mask > 0.1
        out_V[m] += seed_mask[m] * (0.5 * float(dt))
        out_U[m] -= seed_mask[m] * (0.1 * float(dt))
    np.clip(out_U, 0.0, 1.0, out=out_U)
    np.clip(out_V, 0.0, 1.0, out=out_V)


def simulacion_ondas_fast(u, u_prev, out_u, damping, c2_dt2, seed_mask=None):
    """Vectorized C++/OpenCV 2D wave equation with overflow guard."""
    lap = cv2.filter2D(u, cv2.CV_32F, _LAP9_KERNEL, borderType=cv2.BORDER_REFLECT_101)
    np.multiply(u, 2.0, out=out_u)
    out_u -= u_prev
    out_u += float(c2_dt2) * lap
    out_u *= float(damping)
    if seed_mask is not None:
        m = seed_mask > 0.1
        out_u[m] += 0.1
    np.clip(out_u, -40.0, 40.0, out=out_u)


def simulacion_ks_fast(u, out_u, dt):
    """Vectorized C++/OpenCV stabilized Kuramoto-Sivashinsky fallback."""
    lap = cv2.filter2D(u, cv2.CV_32F, _LAP5_KS, borderType=cv2.BORDER_REFLECT_101)
    bilap = cv2.filter2D(lap, cv2.CV_32F, _LAP5_KS, borderType=cv2.BORDER_REFLECT_101)
    gx = cv2.Sobel(u, cv2.CV_32F, 1, 0, ksize=3, scale=0.125 / 1.5, borderType=cv2.BORDER_REFLECT_101)
    gy = cv2.Sobel(u, cv2.CV_32F, 0, 1, ksize=3, scale=0.125 / 1.5, borderType=cv2.BORDER_REFLECT_101)
    val = u + float(dt) * (-bilap - lap - (gx * gx + gy * gy))
    np.tanh(val / 20.0, out=out_u)
    out_u *= 20.0

# ==========================================
# 1. GRAY-SCOTT (OPTIMIZADO + INYECCIÓN)
# ==========================================
@jit(nopython=True, parallel=True, fastmath=True)
def _jit_simulacion_gray_scott(U, V, out_U, out_V, Du, Dv, f, k, dt, seed_mask=None, tension=0.0):
    rows, cols = U.shape
    
    # Modulación de parámetros por tensión (Anticipación)
    k_mod = k + (tension * 0.015)
    
    for r in prange(1, rows - 1):
        for c in range(1, cols - 1):
            # Stencil de 9 puntos (Laplaciano Isotrópico ESCALADO espacialmente)
            dx_g = 1.2 # Mayor a 1 = Estructuras más grandes y suaves
            lap_u = (0.8 * (U[r+1, c] + U[r-1, c] + U[r, c+1] + U[r, c-1]) + 0.2 * (U[r+1, c+1] + U[r+1, c-1] + U[r-1, c+1] + U[r-1, c-1]) - 4.0 * U[r, c]) / (dx_g**2)
            lap_v = (0.8 * (V[r+1, c] + V[r-1, c] + V[r, c+1] + V[r, c-1]) + 0.2 * (V[r+1, c+1] + V[r+1, c-1] + V[r-1, c+1] + V[r-1, c-1]) - 4.0 * V[r, c]) / (dx_g**2)
            
            uvv = U[r, c] * V[r, c] * V[r, c]
            
            # Reacción-Difusión
            du = Du * lap_u - uvv + f * (1 - U[r, c])
            dv = Dv * lap_v + uvv - (f + k_mod) * V[r, c]
            
            val_u = U[r, c] + du * dt
            val_v = V[r, c] + dv * dt
            
            # --- INYECCIÓN SEMÁNTICA (TEXTO) ---
            if seed_mask is not None:
                mask_val = seed_mask[r, c]
                if mask_val > 0.1:
                    val_v += mask_val * 0.5 * dt
                    val_u -= mask_val * 0.1 * dt

            # Clamping seguro
            if val_u > 1.0: val_u = 1.0
            elif val_u < 0.0: val_u = 0.0
            if val_v > 1.0: val_v = 1.0
            elif val_v < 0.0: val_v = 0.0
            
            out_U[r, c] = val_u
            out_V[r, c] = val_v

# ==========================================
# 2. ONDAS (OPTIMIZADO)
# ==========================================
@jit(nopython=True, parallel=True, fastmath=True)
def _jit_simulacion_ondas(u, u_prev, out_u, damping, c2_dt2, seed_mask=None):
    rows, cols = u.shape
    
    for r in prange(1, rows - 1):
        for c in range(1, cols - 1):
            # Stencil escalado espacialmente
            dx_g = 1.2
            lap = (0.8 * (u[r+1, c] + u[r-1, c] + u[r, c+1] + u[r, c-1]) + 0.2 * (u[r+1, c+1] + u[r+1, c-1] + u[r-1, c+1] + u[r-1, c-1]) - 4.0 * u[r, c]) / (dx_g**2)
            val = 2*u[r, c] - u_prev[r, c] + c2_dt2 * lap
            val *= damping
            
            if seed_mask is not None:
                if seed_mask[r, c] > 0.1:
                    val += np.sin(r * 0.5) * 0.1
            if val > 40.0:
                val = 40.0
            elif val < -40.0:
                val = -40.0
            out_u[r, c] = val



# ==========================================
# 3. KURAMOTO-SIVASHINSKY (ESTABILIZADO)
# ==========================================
@jit(nopython=True, parallel=True, fastmath=True)
def _jit_simulacion_ks(u, out_u, dt):
    rows, cols = u.shape
    
    for r in prange(2, rows - 2):
        for c in range(2, cols - 2):
            # Grid scale (Estructuras más grandes y turbulentas)
            dx_g = 1.5
            
            # Laplaciano
            lap = (u[r+1, c] + u[r-1, c] + u[r, c+1] + u[r, c-1] - 4*u[r, c]) / (dx_g**2)
            
            # Biharmónico (Stencil expandido para evitar buffer intermedio)
            bilap = (u[r+2,c] + u[r-2,c] + u[r,c+2] + u[r,c-2] + 
                     2*(u[r+1,c+1] + u[r+1,c-1] + u[r-1,c+1] + u[r-1,c-1]) - 
                     8*(u[r+1,c] + u[r-1,c] + u[r,c+1] + u[r,c-1]) + 20*u[r,c]) / (dx_g**4)
            
            # Gradiente al cuadrado
            dx = (u[r, c+1] - u[r, c-1]) * 0.5 / dx_g
            dy = (u[r+1, c] - u[r-1, c]) * 0.5 / dx_g
            grad_sq = dx*dx + dy*dy
            
            val = u[r, c] + dt * (-bilap - lap - grad_sq)
            
            # Estabilidad KS: Clamping suave con tanh (evita bloqueos numéricos)
            val = np.tanh(val / 20.0) * 20.0
            
            out_u[r, c] = val
            
    out_u[0:2, :] = 0; out_u[-2:, :] = 0
    out_u[:, 0:2] = 0; out_u[:, -2:] = 0

# ==========================================
# 4. GROSS-PITAEVSKII (RENORMALIZADO)
# ==========================================
@jit(nopython=True, parallel=True, fastmath=True)
def simulacion_gpe(psi_real, psi_imag, out_r, out_i, V, g, dt):
    rows, cols = psi_real.shape
    total_prob = 0.0
    
    # Paso 1: Evolución
    for r in prange(1, rows - 1):
        for c in range(1, cols - 1):
            # Stencil escalado x4
            dx_g = 1.2
            lap_r = (0.8 * (psi_real[r+1, c] + psi_real[r-1, c] + psi_real[r, c+1] + psi_real[r, c-1]) + 0.2 * (psi_real[r+1, c+1] + psi_real[r+1, c-1] + psi_real[r-1, c+1] + psi_real[r-1, c-1]) - 4.0 * psi_real[r, c]) / (dx_g**2)
            lap_i = (0.8 * (psi_imag[r+1, c] + psi_imag[r-1, c] + psi_imag[r, c+1] + psi_imag[r, c-1]) + 0.2 * (psi_imag[r+1, c+1] + psi_imag[r+1, c-1] + psi_imag[r-1, c+1] + psi_imag[r-1, c-1]) - 4.0 * psi_imag[r, c]) / (dx_g**2)
            
            densidad = psi_real[r, c]**2 + psi_imag[r, c]**2
            potencial = V[r, c] + g * densidad
            
            H_real = -0.5 * lap_r + potencial * psi_real[r, c]
            H_imag = -0.5 * lap_i + potencial * psi_imag[r, c]
            
            # Clamping suave de la fase para evitar explosión numérica en Euler Explícito
            nr = psi_real[r, c] + np.tanh(H_imag * dt)
            ni = psi_imag[r, c] - np.tanh(H_real * dt)
            
            out_r[r, c] = nr
            out_i[r, c] = ni
            
    # Paso 2: Renormalización de Probabilidad (Fórmula: Psi = Psi / sqrt(sum(|Psi|^2)))
    for r in range(rows):
        for c in range(cols):
            total_prob += out_r[r, c]**2 + out_i[r, c]**2
            
    if total_prob > 1e-6:
        norm_factor = 1.0 / np.sqrt(total_prob)
        for r in prange(rows):
            for c in range(cols):
                out_r[r, c] *= norm_factor
                out_i[r, c] *= norm_factor

# ==========================================
# 5A. OHTA-KAWASAKI (FRUSTRACIÓN TOPOLÓGICA / ALLEN-CAHN EXTENDIDO)
# ==========================================
@jit(nopython=True, parallel=True, fastmath=True)
def simulacion_ohta_kawasaki(u, out_u, dt, gamma, mobility, sigma=0.08):
    rows, cols = u.shape
    
    # Calcular masa media para interacción no-local
    u_mean = 0.0
    for r in range(rows):
        for c in range(cols):
            u_mean += u[r, c]
    u_mean /= (rows * cols)

    for r in prange(2, rows - 2):
        for c in range(2, cols - 2):
            dx_g = 1.5
            lap_u = (u[r+1, c] + u[r-1, c] + u[r, c+1] + u[r, c-1] - 4*u[r, c]) / (dx_g**2)
            
            # Potencial químico (doble pozo)
            mu = (u[r, c]**3 - u[r, c]) - gamma * lap_u
            
            # Evolución con repulsión de largo alcance (Frustración Topológica)
            val = u[r, c] - dt * mobility * mu - dt * sigma * (u[r, c] - u_mean)
            
            val = np.tanh(val) # Clamping suave
            out_u[r, c] = val

# ==========================================
# 5B. CAHN-HILLIARD (CLÁSICO / ACEITE Y AGUA)
# ==========================================
@jit(nopython=True, parallel=True, fastmath=True)
def simulacion_cahn_hilliard(u, out_u, dt, gamma, mobility):
    rows, cols = u.shape
    mu = np.zeros_like(u)
    
    # Paso 1: Calcular potencial químico (mu) en todo el grid
    for r in prange(1, rows - 1):
        for c in range(1, cols - 1):
            lap_u = u[r+1, c] + u[r-1, c] + u[r, c+1] + u[r, c-1] - 4*u[r, c]
            mu[r, c] = (u[r, c]**3 - u[r, c]) - gamma * lap_u
            
    # Paso 2: Evolucionar u usando el Laplaciano de mu (Conservación de masa)
    for r in prange(2, rows - 2):
        for c in range(2, cols - 2):
            lap_mu = mu[r+1, c] + mu[r-1, c] + mu[r, c+1] + mu[r, c-1] - 4*mu[r, c]
            # La verdadera ec. Cahn-Hilliard usa + Laplaciano(mu)
            val = u[r, c] + dt * mobility * lap_mu
            
            # Estabilidad visual: Clamping suave
            val = np.tanh(val)
            out_u[r, c] = val


# ==========================================
# 6. KORTEWEG-DE VRIES (ZK EQUATION 2D)
# ==========================================
@jit(nopython=True, parallel=True, fastmath=True)
def simulacion_kdv(u, out_u, dt, alpha, beta):
    rows, cols = u.shape
    
    for r in prange(2, rows - 2):
        for c in range(2, cols - 2):
            # Derivada primera en X (u_x)
            ux = 0.5 * (u[r, c+1] - u[r, c-1])
            
            # Derivada tercera en X (u_xxx)
            uxxx = 0.5 * (u[r, c+2] - 2*u[r, c+1] + 2*u[r, c-1] - u[r, c-2])
            
            # Derivada mixta (u_xyy) -> (u_y)_y_x approx D_x(D_yy(u))
            # D_yy en c+1
            uyy_right = u[r+1, c+1] - 2*u[r, c+1] + u[r-1, c+1]
            # D_yy en c-1
            uyy_left = u[r+1, c-1] - 2*u[r, c-1] + u[r-1, c-1]
            uxyy = 0.5 * (uyy_right - uyy_left)
            
            # Ecuación ZK: u_t + alpha*u*u_x + beta*(u_xxx + u_xyy) = 0
            du = - (alpha * u[r, c] * ux + beta * (uxxx + uxyy))
            
            val = u[r, c] + dt * du
            
            # Clamping suave (evita saltos bruscos en los solitones)
            val = np.tanh(val / 15.0) * 15.0
            
            out_u[r, c] = val
            
    # Condiciones de frontera
    out_u[0:2, :] = 0; out_u[-2:, :] = 0
    out_u[:, 0:2] = 0; out_u[:, -2:] = 0

@jit(nopython=True, parallel=True, fastmath=True)
def update_particles(pos, vel, force_field, width, height, damp, max_speed, seed_mask=None):
    n = pos.shape[0]
    for i in prange(n):
        x, y = int(pos[i, 0]), int(pos[i, 1])
        
        if 0 <= x < width and 0 <= y < height:
            fx = force_field[y, x, 0]
            fy = force_field[y, x, 1]
            
            if seed_mask is not None:
                if seed_mask[y, x] > 0.1:
                    fx += np.random.normal(0, 1.0)
                    fy -= 2.0 # Hacia arriba
            
            vel[i, 0] += fx
            vel[i, 1] += fy
        
        speed = np.sqrt(vel[i, 0]**2 + vel[i, 1]**2)
        if speed > max_speed:
            vel[i] = (vel[i] / speed) * max_speed
            
        pos[i] += vel[i]
        vel[i] *= damp
        
        if pos[i, 0] < 0: pos[i, 0] += width
        if pos[i, 0] >= width: pos[i, 0] -= width
        if pos[i, 1] < 0: pos[i, 1] += height
        if pos[i, 1] >= height: pos[i, 1] -= height

    return pos, vel

# ==========================================
# 7. CAOS 3D (ATRACTOR DE LORENZ)
# ==========================================
@jit(nopython=True, parallel=True, fastmath=True)
def simulacion_lorenz(particulas, dt, sigma=10.0, rho=28.0, beta=8.0/3.0):
    n = particulas.shape[0]
    for i in prange(n):
        x = particulas[i, 0]
        y = particulas[i, 1]
        z = particulas[i, 2]
        
        dx = sigma * (y - x) * dt
        dy = (x * (rho - z) - y) * dt
        dz = (x * y - beta * z) * dt
        
        particulas[i, 0] += dx
        particulas[i, 1] += dy
        particulas[i, 2] += dz
    return particulas

# ==========================================
# 8. FRACTALES IFS (GEOMETRÍA SAGRADA)
# ==========================================
@jit(nopython=True, fastmath=True)
def simulacion_ifs(grid, iters, transform_matrix, prob, cx, cy):
    h, w = grid.shape
    x, y = 0.0, 0.0
    N = transform_matrix.shape[0]
    
    for i in range(iters):
        r = np.random.random()
        acum = 0.0
        idx = 0
        for j in range(N):
            acum += prob[j]
            if r <= acum:
                idx = j
                break
                
        a = transform_matrix[idx, 0]
        b = transform_matrix[idx, 1]
        c = transform_matrix[idx, 2]
        d = transform_matrix[idx, 3]
        e = transform_matrix[idx, 4]
        f = transform_matrix[idx, 5]
        
        nx = a*x + b*y + e
        ny = c*x + d*y + f
        x, y = nx, ny
        
        px = int(x * cx + w/2)
        py = int(y * cy + h/2)
        
        # Ignorar las primeras 50 iteraciones para no dibujar el rastro desde el origen
        if i > 50 and 0 <= px < w and 0 <= py < h:
            grid[py, px] += 1.0


@jit(nopython=True, parallel=True, fastmath=True)
def _jit_compute_lensing_map(width, height, center_x, center_y, Rs, spin, epsilon=1e-5):
    """
    Computa el mapa de distorsion vectorial 2D para simular una Lente Gravitacional
    de un Agujero Negro usando una metrica de Schwarzschild modificada con
    Frame-Dragging (Efecto Lense-Thirring de Kerr).
    """
    map_x = np.empty((height, width), dtype=np.float32)
    map_y = np.empty((height, width), dtype=np.float32)
    event_horizon_mask = np.zeros((height, width), dtype=np.bool_)

    for y in prange(height):
        for x in range(width):
            dx = x - center_x
            dy = y - center_y
            r_sq = dx**2 + dy**2
            r = np.sqrt(r_sq) + epsilon

            if r < Rs:
                map_x[y, x] = x
                map_y[y, x] = y
                event_horizon_mask[y, x] = True
            else:
                r_prime = r + (Rs**2) / r
                theta = np.arctan2(dy, dx)
                d_theta = spin * (Rs**3) / (r**3 + epsilon)
                theta_prime = theta + d_theta
                map_x[y, x] = center_x + r_prime * np.cos(theta_prime)
                map_y[y, x] = center_y + r_prime * np.sin(theta_prime)
                event_horizon_mask[y, x] = False

    return map_x, map_y, event_horizon_mask


def compute_lensing_map(width, height, center_x, center_y, Rs, spin, epsilon=1e-5):
    """Fast lensing map dispatcher (uses Numba JIT when available, vectorized NumPy otherwise)."""
    if HAS_NUMBA:
        return _jit_compute_lensing_map(width, height, center_x, center_y, Rs, spin, epsilon)
    yy, xx = np.mgrid[0:int(height), 0:int(width)].astype(np.float32)
    dx = xx - float(center_x)
    dy = yy - float(center_y)
    r = np.sqrt(dx * dx + dy * dy) + float(epsilon)
    eh = r < float(Rs)
    r_safe = np.maximum(r, float(Rs))
    r_prime = r_safe + (float(Rs) ** 2) / r_safe
    theta = np.arctan2(dy, dx)
    d_theta = float(spin) * (float(Rs) ** 3) / (r_safe ** 3 + float(epsilon))
    th_p = theta + d_theta
    map_x = np.where(eh, xx, float(center_x) + r_prime * np.cos(th_p)).astype(np.float32)
    map_y = np.where(eh, yy, float(center_y) + r_prime * np.sin(th_p)).astype(np.float32)
    return map_x, map_y, eh


# ==========================================
# 9. ATRACTOR DE CLIFFORD (FLAME FRACTAL NUMBA - ISOTROPICO 9:16 & 16:9)
# ==========================================
@jit(nopython=True, fastmath=True)
def simulacion_clifford_flame(grid, iters, a, b, c, d, x0=0.1, y0=0.1):
    """
    Evalua el verdadero Atractor Caotico de Clifford en 2D:
        x_{n+1} = sin(a * y_n) + c * cos(a * x_n)
        y_{n+1} = sin(b * x_n) + d * cos(b * y_n)
    Acumula densidad isotropica en `grid` (cero estiramiento en 9:16 o 16:9).
    """
    h, w = grid.shape
    x = x0
    y = y0
    for _ in range(30):
        nx = np.sin(a * y) + c * np.cos(a * x)
        ny = np.sin(b * x) + d * np.cos(b * y)
        x = nx
        y = ny

    scale_iso = (w if w < h else h) / 4.8
    cx = w * 0.5
    cy = h * 0.5

    for _ in range(iters):
        nx = np.sin(a * y) + c * np.cos(a * x)
        ny = np.sin(b * x) + d * np.cos(b * y)
        x = nx
        y = ny
        px = int(x * scale_iso + cx)
        py = int(y * scale_iso + cy)
        if 0 <= px < w and 0 <= py < h:
            grid[py, px] += 1.0

    return x, y


# Unified fast dispatchers (uses C++/OpenCV vectorized kernels if Numba is unavailable, zero slowdown!)
def simulacion_gray_scott(U, V, out_U, out_V, Du, Dv, f, k, dt, seed_mask=None, tension=0.0):
    if HAS_NUMBA:
        return _jit_simulacion_gray_scott(U, V, out_U, out_V, Du, Dv, f, k, dt, seed_mask, tension)
    return simulacion_gray_scott_fast(U, V, out_U, out_V, Du, Dv, f, k, dt, seed_mask, tension)


def simulacion_ondas(u, u_prev, out_u, damping, c2_dt2, seed_mask=None):
    if HAS_NUMBA:
        return _jit_simulacion_ondas(u, u_prev, out_u, damping, c2_dt2, seed_mask)
    return simulacion_ondas_fast(u, u_prev, out_u, damping, c2_dt2, seed_mask)


def simulacion_ks(u, out_u, dt):
    if HAS_NUMBA:
        return _jit_simulacion_ks(u, out_u, dt)
    return simulacion_ks_fast(u, out_u, dt)
