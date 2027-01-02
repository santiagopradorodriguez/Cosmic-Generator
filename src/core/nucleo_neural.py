# (C) Rebeldia Cosmica | Creado por Santiago Prado
# nucleo_neural.py - CPPN Vectorizado en float32 con Integrador RK4 de Lorenz y Armonicos Organicos Isotropicos
import numpy as np


class CPPNEngine:
    """
    Compositional Pattern Producing Network (CPPN)
    Motor generativo neuronal vectorizado en NumPy float32 sobre cuadrilla isotropica 9:16 & 16:9.
    """

    def __init__(self, width, height, hidden_size=32, num_layers=4, seed=42):
        self.width = int(width)
        self.height = int(height)
        self.hidden_size = int(hidden_size)
        self.num_layers = max(2, int(num_layers))

        self._rng = np.random.RandomState(int(seed))

        # Cuadricula espacial estrictamente isotropica (cero estiramiento en 9:16 ni 16:9)
        min_s = max(float(min(self.width, self.height)), 1.0)
        sx = self.width / min_s
        sy = self.height / min_s
        x = np.linspace(-sx, sx, self.width, dtype=np.float32)
        y = np.linspace(-sy, sy, self.height, dtype=np.float32)
        xv, yv = np.meshgrid(x, y)

        self.X = xv.reshape(-1, 1)
        self.Y = yv.reshape(-1, 1)
        self.R = np.sqrt(self.X * self.X + self.Y * self.Y + 1e-6).astype(np.float32)
        self.TH = np.arctan2(self.Y, self.X).astype(np.float32)
        self.N = int(self.X.shape[0])

        # Estado de Lorenz (Caos continuo integrado por RK4)
        self.lorenz_state = np.array([1.2, 1.0, 1.4], dtype=np.float64)

        # Pesos en float32 (input_dim = 8: x, y, r, sin(2*th+phi), cos(2*th-phi), lx, ly, lz)
        self.weights = []
        self.biases = []
        input_dim = 8
        self.weights.append((self._rng.randn(input_dim, self.hidden_size) * 1.35).astype(np.float32))
        self.biases.append((self._rng.randn(self.hidden_size) * 0.65).astype(np.float32))

        for _ in range(self.num_layers - 1):
            scale = np.sqrt(2.2 / float(self.hidden_size))
            self.weights.append((self._rng.randn(self.hidden_size, self.hidden_size) * scale).astype(np.float32))
            self.biases.append((self._rng.randn(self.hidden_size) * 0.45).astype(np.float32))

        # Capa de salida: 2 canales (macro-forma organica + detalle armonico fino)
        self.weights.append((self._rng.randn(self.hidden_size, 2) * 0.85).astype(np.float32))
        self.biases.append((self._rng.randn(2) * 0.25).astype(np.float32))

        # Secuencia curada de activaciones (garantiza riqueza organica en todo seed sin colapso plano)
        self.activations = [np.sin, np.tanh, np.cos, self._gaussian]
        cycle = [np.sin, np.tanh, self._gaussian, np.cos]
        offset = int(self._rng.randint(0, len(cycle)))
        self.layer_acts = [cycle[(i + offset) % len(cycle)] for i in range(self.num_layers)]
        # Garantizar al menos una activacion periodica y una suave
        if self.layer_acts[0] is self._gaussian:
            self.layer_acts[0] = np.sin

        # Pre-alocar matriz de entrada para evitar hstack cada frame
        self._in_buf = np.empty((self.N, input_dim), dtype=np.float32)
        self._in_buf[:, 2:3] = self.R

    @staticmethod
    def _gaussian(x):
        return np.exp(-np.clip(x * x, 0.0, 20.0)).astype(np.float32)

    @staticmethod
    def _lorenz_deriv(state):
        sigma, rho, beta = 10.0, 28.0, 8.0 / 3.0
        x, y, z = state
        return np.array([sigma * (y - x), x * (rho - z) - y, x * y - beta * z], dtype=np.float64)

    def _step_lorenz(self, dt=0.01):
        """Integrador Runge-Kutta de 4to orden (RK4) para trayectorias caoticas suaves y estables."""
        dt_c = float(np.clip(dt, 1e-4, 0.18))
        num_steps = max(1, int(np.ceil(dt_c / 0.008)))
        h = dt_c / num_steps
        st = self.lorenz_state
        for _ in range(num_steps):
            k1 = self._lorenz_deriv(st)
            k2 = self._lorenz_deriv(st + 0.5 * h * k1)
            k3 = self._lorenz_deriv(st + 0.5 * h * k2)
            k4 = self._lorenz_deriv(st + h * k3)
            st = st + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            st = np.clip(st, -80.0, 80.0)
        self.lorenz_state = st
        return (st / 22.0).astype(np.float32)

    def generate_frame(self, time_t, audio_z, drums: float = 0.0, bass: float = 0.0, vocals: float = 0.0, other: float = 0.0):
        """
        Genera un campo escalar organico [0, 1] de alta riqueza armonica modulado por tiempo y audio.
        """
        az = float(np.clip(audio_z if np.isfinite(audio_z) else 0.0, 0.0, 3.0))
        t = float(time_t if np.isfinite(time_t) else 0.0)
        lx, ly, lz = self._step_lorenz(dt=0.008 + az * 0.036 + float(drums) * 0.025)

        # Rotacion espacial organica lenta + respiracion radial modulada por tiempo y bajo
        ang = t * 0.18 + float(other) * 0.45
        ca, sa = np.float32(np.cos(ang)), np.float32(np.sin(ang))
        scale_r = np.float32(1.0 + 0.14 * np.sin(t * 0.42) + float(bass) * 0.18)

        xr = (self.X * ca - self.Y * sa) * scale_r
        yr = (self.X * sa + self.Y * ca) * scale_r

        # Codificacion armonica polar continua (sin simetria rigida artificial)
        phi_t = np.float32(t * 0.55 + float(vocals) * 1.15)
        h1 = np.sin(self.TH * 2.0 + self.R * (1.8 + float(drums) * 0.8) - phi_t)
        h2 = np.cos(self.TH * 3.0 - self.R * 1.4 + phi_t * 0.7)

        buf = self._in_buf
        buf[:, 0:1] = xr
        buf[:, 1:2] = yr
        buf[:, 2:3] = self.R * scale_r
        buf[:, 3:4] = h1
        buf[:, 4:5] = h2
        buf[:, 5] = lx + np.float32(0.25 * np.sin(t * 0.37))
        buf[:, 6] = ly + np.float32(0.25 * np.cos(t * 0.29) + float(vocals) * 0.35)
        buf[:, 7] = lz + np.float32(az * 0.38)

        h = buf
        for i in range(self.num_layers):
            h = np.dot(h, self.weights[i]) + self.biases[i]
            h = self.layer_acts[i](h)

        out2 = np.dot(h, self.weights[-1]) + self.biases[-1]
        # Combinar macro-forma suave + modulacion armonica fina para riqueza tipo museo
        macro = np.tanh(out2[:, 0] * 1.15)
        detail = np.sin(out2[:, 1] * (1.85 + az * 0.65) + macro * 1.4)
        combined = macro * 0.68 + detail * 0.32

        # Auto-normalizacion suave que garantiza rango dinamico rico sin parpadeo ni NaN
        combined = np.nan_to_num(combined, nan=0.0, posinf=1.0, neginf=-1.0)
        p_lo, p_hi = float(np.percentile(combined, 2.0)), float(np.percentile(combined, 98.0))
        if p_hi - p_lo > 1e-4:
            normed = np.clip((combined - p_lo) / (p_hi - p_lo), 0.0, 1.0)
        else:
            normed = np.clip(0.5 + 0.5 * combined, 0.0, 1.0)

        return normed.reshape((self.height, self.width)).astype(np.float32)
