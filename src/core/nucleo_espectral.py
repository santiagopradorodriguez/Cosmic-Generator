# (C) Rebeldia Cosmica | Creado por Santiago Prado
# nucleo_espectral.py - Metodos Pseudo-Espectrales para EDPS (Cero Rigidez CFL, Forzado Organico)
import numpy as np


class NucleoEspectral:
    def __init__(self, w, h, dx=1.0, dy=1.0):
        self.w = int(w)
        self.h = int(h)
        self.dx = float(dx)
        self.dy = float(dy)

        # Frecuencias espaciales isotropicas (kx, ky)
        kx = np.fft.fftfreq(self.w) * 2.0 * np.pi / self.dx
        ky = np.fft.fftfreq(self.h) * 2.0 * np.pi / self.dy

        self.KX, self.KY = np.meshgrid(kx.astype(np.float32), ky.astype(np.float32))
        self.K_sq = (self.KX * self.KX + self.KY * self.KY).astype(np.float32)
        self.K_quad = (self.K_sq * self.K_sq).astype(np.float32)

        # Mascara Anti-Aliasing suave (Regla de los 2/3 de Orszag isotropica)
        k_max = float(min(np.pi / self.dx, np.pi / self.dy))
        k_cut_sq = max(1e-6, (0.68 * k_max) ** 2)
        self.mask_dealias = np.exp(-np.power(self.K_sq / k_cut_sq, 6.0)).astype(np.float32)

        # Operador Lineal de Kuramoto-Sivashinsky: L = k^2 - k^4
        self.scale_ks = 0.5
        self.L_KS = (self.K_sq * self.scale_ks) - (self.K_quad * (self.scale_ks ** 2))

        # Mascara de anillo espectral inestable para inyeccion organica de impulsos musicales
        k_scaled = self.K_sq * self.scale_ks
        self._kick_band = (
            np.exp(-((k_scaled - 0.55) / 0.34) ** 2) * self.mask_dealias
        ).astype(np.float32)
        self._kick_band[0, 0] = 0.0

        # Caches KS
        self.dt_cache_ks = -1.0
        self.exp_L_KS_dt = None
        self.NL_KS = None
        self.hyper_visc = None

        # Caches GPE
        self.dt_cache_gpe = -1.0
        self.propagador_k = None

    def simulacion_ks_espectral(self, u_hat, dt, kick_intensity=0.0, tension=0.0):
        """
        Integrador Pseudo-Espectral para Kuramoto-Sivashinsky (ETD1 Scheme Estabilizado)
        u_t = -(nabla^2 + nabla^4)u - 0.5 |nabla u|^2
        """
        dt_f = float(np.clip(dt, 1e-4, 0.85))
        if abs(self.dt_cache_ks - dt_f) > 1e-6:
            self.dt_cache_ks = dt_f
            z = np.clip(self.L_KS * dt_f, -40.0, 6.0)
            self.exp_L_KS_dt = np.exp(z).astype(np.float32)

            # Taylor-safe ETD1 phi_1(z) * dt = (exp(z) - 1) / L (zero catastrophic cancellation near L=0)
            small = np.abs(z) < 1e-3
            nl = np.empty_like(self.L_KS, dtype=np.float32)
            with np.errstate(divide="ignore", invalid="ignore"):
                nl[~small] = (self.exp_L_KS_dt[~small] - 1.0) / self.L_KS[~small]
            zs = z[small]
            nl[small] = dt_f * (1.0 + 0.5 * zs + (zs * zs) / 6.0)
            self.NL_KS = nl

            # Filtro Hiper-Viscoso para suprimir ruido de aliasing en altas frecuencias
            nu = 1.2e-4
            self.hyper_visc = np.exp(-nu * np.power(self.K_sq, 3.0) * dt_f).astype(np.float32)

        # Sanitizar entrada espectral
        if np.any(~np.isfinite(u_hat)):
            u_hat = np.nan_to_num(u_hat, nan=0.0, posinf=0.0, neginf=0.0)

        # 1. Gradientes exactos en espacio de Fourier
        u_x_hat = 1j * self.KX * u_hat
        u_y_hat = 1j * self.KY * u_hat

        # 2. Espacio real para evaluar 0.5 * |nabla u|^2
        u_x = np.real(np.fft.ifft2(u_x_hat)).astype(np.float32)
        u_y = np.real(np.fft.ifft2(u_y_hat)).astype(np.float32)
        u_x *= u_x
        u_y *= u_y
        u_x += u_y
        u_x *= 0.5
        # Soft saturation guard prevents nonlinear shock blowups
        nonlin_real = np.tanh(u_x * 0.08) * 12.5

        # 3. Volver a Fourier con anti-aliasing
        nonlin_hat = np.fft.fft2(nonlin_real) * self.mask_dealias

        # 4. Inyeccion organica de impulsos musicales en la banda celular inestable (suave y continua)
        ki = float(np.clip(kick_intensity, 0.0, 2.0))
        if ki > 0.02:
            phase_rnd = np.random.uniform(0.0, 2.0 * np.pi, (self.h, self.w)).astype(np.float32)
            # Forzado estructurado en el anillo celular de KS (cero ruido blanco granulado!)
            forcing = np.exp(1j * phase_rnd) * self._kick_band * (ki * (1.8 + float(tension) * 0.8) * np.sqrt(self.w * self.h) * 0.14)
            u_hat = u_hat + forcing

        # 5. Integracion Exacta ETD1 + estabilizacion hiperviscosa
        u_hat = u_hat * self.exp_L_KS_dt - nonlin_hat * self.NL_KS
        u_hat *= self.hyper_visc
        u_hat *= self.mask_dealias
        # Eliminar deriva DC (modo k=0) para mantener f centrado y contrastado
        u_hat[0, 0] = 0.0

        return u_hat

    def simulacion_gpe_espectral(self, psi, V, g, dt):
        """
        Integrador Split-Step Fourier Method (SSFM) para Gross-Pitaevskii.
        psi_t = (i/2) nabla^2 psi - i V psi - i g |psi|^2 psi
        Estabilidad incondicional y conservacion unitaria cuasi-perfecta.
        """
        dt_f = float(np.clip(dt, 1e-5, 0.5))
        if abs(self.dt_cache_gpe - dt_f) > 1e-6:
            self.dt_cache_gpe = dt_f
            self.propagador_k = (np.exp(-0.5j * self.K_sq * dt_f) * self.mask_dealias).astype(np.complex64)

        psi_c = np.nan_to_num(psi, nan=0.0, posinf=0.0, neginf=0.0)
        V_c = np.nan_to_num(V, nan=0.0, posinf=0.0, neginf=0.0)
        g_f = float(g)

        # PASO 1: Potencial y No linealidad (Medio dt)
        densidad = (psi_c.real * psi_c.real + psi_c.imag * psi_c.imag)
        fase_nl = np.exp(-1j * (V_c + g_f * densidad) * (dt_f * 0.5))
        psi_half = psi_c * fase_nl

        # PASO 2: Termino Cinetico en Espacio de Fourier (dt completo + suave anti-aliasing)
        psi_hat = np.fft.fft2(psi_half)
        psi_hat *= self.propagador_k
        psi_half_2 = np.fft.ifft2(psi_hat)

        # PASO 3: Potencial y No linealidad (Medio dt)
        densidad2 = (psi_half_2.real * psi_half_2.real + psi_half_2.imag * psi_half_2.imag)
        fase_nl2 = np.exp(-1j * (V_c + g_f * densidad2) * (dt_f * 0.5))
        psi_next = psi_half_2 * fase_nl2

        # Renormalizacion Conservativa (Garantizar sum(|psi|^2) = 1.0)
        norma = float(np.sum(psi_next.real * psi_next.real + psi_next.imag * psi_next.imag))
        if np.isfinite(norma) and norma > 1e-10:
            psi_next /= np.sqrt(norma)

        return psi_next
