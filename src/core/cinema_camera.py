# (C) Rebeldia Cosmica | Cosmic-Generator V3.2 Sinestesica
# True 3D Perspective Cinematography Camera (`cv2.warpPerspective` Homography):
#   - 2nd-order damped harmonic oscillator on Z-zoom, Dutch roll, 3D Pitch & 3D Yaw horizon tilt
#   - Strictly separated percussion kinetics:
#       * `kick_hit`  -> elastic forward Z-punch (camera rushes into the beat)
#       * `snare_hit` -> crisp 2-frame directional recoil + snappy Dutch micro-kick
#       * `latent_z`  -> smooth orbital 3D pitch/yaw drift guided by the song's PCA manifold
#   - Whip-zoom entry on structural chorus drops (`hard=True`) + velocity inheritance on soft cuts
#   - Zero jitter pre-drop suspension dolly-in

import math
import cv2
import numpy as np


CAMERA_MODES = {
    "auto": "Automatic (Dynamic per engine, energy & beat)",
    "kinetic_zoom": "Kinetic 3D Zoom (Bolder push-ins, 3D tilt & elastic kick punches)",
    "drift_float": "Drift Float (Hypnotic 3D horizon breathing & gentle sway)",
    "slow_push_in": "Slow Push-In (Relentless dolly-in with micro-roll)",
    "orbital_sway": "Orbital 3D Sway (Lissajous sway + 3D yaw/pitch tilt)",
    "elastic_punch": "Elastic Punch (Snappy spring kick-punch + snare recoil)",
    "tunnel_dive": "Tunnel Dive (Fast rotating continuous dive for drops/fractals)",
    "static": "Static (Locked tripod framing)",
}


def pick_camera_mode_for_scene(engine: str, energy: float, kaleido: bool = False, phrase_half: int = 0) -> str:
    eng = str(engine or "").upper()
    if kaleido:
        return ("orbital_sway", "tunnel_dive")[phrase_half % 2]
    if eng == "SPACETIME_FABRIC":
        return ("orbital_sway", "kinetic_zoom")[phrase_half % 2]
    if eng == "CHLADNI_CYMATICS":
        return ("kinetic_zoom", "elastic_punch")[phrase_half % 2] if energy > 0.45 else ("slow_push_in", "kinetic_zoom")[phrase_half % 2]
    if eng in ("MIRROR_FEEDBACK_CHAMBER", "EVENT_HORIZON_REFLECTION", "QUANTUM_ORBITALS", "CURL_SPIRITS"):
        return ("orbital_sway", "kinetic_zoom")[phrase_half % 2]
    if eng in ("DEEP_SPACE_WARP", "CONSTELLATION_WEB"):
        return ("slow_push_in", "tunnel_dive")[phrase_half % 2]
    if eng in ("LIGHT_GATE_TUNNEL", "MOIRE_TUNNEL", "IFS", "OPTICS_QUANTUM_KERR"):
        return ("kinetic_zoom", "tunnel_dive")[phrase_half % 2]
    if eng in ("OPTICS_OIL_SLICK", "COUPLED_OIL_SLICK", "LBM", "GS", "LENIA"):
        return ("orbital_sway", "kinetic_zoom")[phrase_half % 2]
    if eng in ("KS", "CLIFFORD", "CHAOS", "OPTICS_CAUSTICS", "COUPLED_CAUSTICS"):
        return ("elastic_punch", "tunnel_dive")[phrase_half % 2]
    return ("kinetic_zoom", "orbital_sway")[phrase_half % 2]


class CinemaCamera:
    """
    True 3D Virtual Cinema Camera with homography perspective tilt (pitch/yaw),
    Kick Z-punch, Snare 2-frame recoil, and Chorus Whip-Zoom!
    """

    def __init__(self, width: int, height: int, intensity: float = 1.0):
        self.w = int(width)
        self.h = int(height)
        self.intensity = float(np.clip(intensity, 0.0, 2.0))

        self.zoom = 1.08
        self.zoom_vel = 0.0
        self.angle = 0.0
        self.angle_vel = 0.0
        self.pitch = 0.0
        self.yaw = 0.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.shake_x = 0.0
        self.shake_y = 0.0
        self.prev_drums = 0.0
        self.scene_t = 0.0
        self.cut_count = 0

    def on_scene_cut(self, hard: bool = False):
        """Whip-zoom dive on structural chorus drops; smooth momentum inheritance on soft cuts."""
        self.scene_t = 0.0
        self.cut_count += 1
        if hard:
            # Explosive whip-zoom inward rush on drop!
            self.zoom = 1.02
            self.zoom_vel = 0.82 * self.intensity
            self.angle_vel += (14.0 if self.cut_count % 2 == 0 else -14.0) * self.intensity
            self.pitch *= 0.3
            self.yaw *= 0.3
        else:
            self.zoom = float(np.clip(self.zoom * 0.72 + 1.08 * 0.28, 1.02, 1.24))
            self.zoom_vel = self.zoom_vel * 0.55 + (0.18 if self.cut_count % 2 == 0 else -0.12) * self.intensity
            self.angle *= 0.55
            self.angle_vel *= 0.55

    def _build_3d_homography(self, zoom: float, roll_deg: float, pitch_deg: float, yaw_deg: float, tx: float, ty: float) -> np.ndarray:
        """Builds a true 3D camera perspective homography matrix H around frame center."""
        w, h = float(self.w), float(self.h)
        f = max(w, h) * 1.45  # 35mm cinema focal length equivalent
        cx, cy = w * 0.5, h * 0.5

        rx = math.radians(pitch_deg)
        ry = math.radians(yaw_deg)
        rz = math.radians(roll_deg)

        Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]], dtype=np.float64)
        Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]], dtype=np.float64)
        Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]], dtype=np.float64)
        R = Rz @ Ry @ Rx

        # Auto-overscale slightly when tilting in 3D so borders stay lush without harsh mirroring
        tilt_pad = 1.0 + (abs(pitch_deg) + abs(yaw_deg)) * 0.028
        eff_zoom = max(1.02, float(zoom) * tilt_pad)

        K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]], dtype=np.float64)
        K_inv = np.array([[1.0 / f, 0, -cx / f], [0, 1.0 / f, -cy / f], [0, 0, 1]], dtype=np.float64)
        S = np.array([[eff_zoom, 0, tx], [0, eff_zoom, ty], [0, 0, 1]], dtype=np.float64)
        C_in = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], dtype=np.float64)
        C_out = np.array([[1, 0, cx], [0, 1, cy], [0, 0, 1]], dtype=np.float64)

        H = C_out @ S @ C_in @ (K @ R @ K_inv)
        return H.astype(np.float32)

    def step_and_apply(
        self,
        frame_bgr: np.ndarray,
        t: float,
        dt: float,
        drums: float,
        bass: float,
        vocals: float,
        other: float,
        tension: float,
        mode: str = "kinetic_zoom",
        suspension: float = 0.0,
        kick_hit: float = None,
        snare_hit: float = 0.0,
        latent_z: tuple = (0.0, 0.0, 0.0),
    ) -> np.ndarray:
        if mode == "static" or self.intensity <= 0.01:
            return frame_bgr

        dt = float(np.clip(dt, 1.0 / 120.0, 0.1))
        self.scene_t += dt
        amt = self.intensity
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        drum_delta = max(0.0, float(drums) - self.prev_drums)
        self.prev_drums = float(drums)
        k_hit = float(drum_delta if kick_hit is None else max(kick_hit, drum_delta * 0.6))
        sn_hit = float(snare_hit)

        # Base 3D horizon tilt (pitch & yaw) guided smoothly by latent manifold + music!
        target_pitch = (math.sin(t * 0.42 + z1 * 1.1) * 3.4 + bass * 1.4) * amt
        target_yaw = (math.cos(t * 0.36 + z2 * 1.2) * 3.8 + other * 1.4 * math.sin(t * 0.6)) * amt

        if suspension > 0.35:
            dolly_s = min(0.28, self.scene_t * 0.040) * amt
            target_zoom = 1.06 + dolly_s + vocals * 0.06 * amt
            target_angle = math.sin(t * 0.22) * 2.2 * amt
            target_pitch *= 0.45
            target_yaw *= 0.45
            tx = math.sin(t * 0.24) * 0.012 * self.w * amt
            ty = math.cos(t * 0.20) * 0.009 * self.h * amt
            stiffness, damping = 16.0, 7.6
        elif mode == "kinetic_zoom":
            wave_z = 0.10 * math.sin(self.scene_t * 0.95)
            dolly = min(0.24, self.scene_t * 0.028)
            target_zoom = 1.08 + (dolly + wave_z + bass * 0.10 + tension * 0.06) * amt
            target_angle = (math.sin(t * 0.65 + z3) * 6.5 + math.cos(t * 1.15) * 2.4) * amt
            tx = math.sin(t * 0.58) * 0.030 * self.w * amt
            ty = math.cos(t * 0.49) * 0.024 * self.h * amt
            if k_hit > 0.32:
                self.zoom_vel += k_hit * 0.95 * amt
            if sn_hit > 0.35:
                self.angle_vel += (1.0 if int(t * 4) % 2 == 0 else -1.0) * sn_hit * 24.0 * amt
            stiffness, damping = 34.0, 8.0
        elif mode == "drift_float":
            target_zoom = 1.07 + (0.07 * math.sin(t * 0.45) + bass * 0.065) * amt
            target_angle = (math.sin(t * 0.32) * 4.5 + math.cos(t * 0.16) * 2.0) * amt
            tx = (math.sin(t * 0.34) * 0.028 + math.cos(t * 0.18) * 0.012) * self.w * amt
            ty = (math.cos(t * 0.28) * 0.022 + math.sin(t * 0.21) * 0.010) * self.h * amt
            if k_hit > 0.45:
                self.zoom_vel += k_hit * 0.48 * amt
            stiffness, damping = 20.0, 7.0
        elif mode == "slow_push_in":
            dolly = min(0.30, self.scene_t * 0.036) * amt
            target_zoom = 1.05 + dolly + (bass * 0.08 + tension * 0.05) * amt
            target_angle = (math.sin(t * 0.38) * 5.0 + self.scene_t * 0.38) * amt
            tx = math.sin(t * 0.42) * 0.024 * self.w * amt
            ty = math.cos(t * 0.36) * 0.018 * self.h * amt
            if k_hit > 0.38:
                self.zoom_vel += k_hit * 0.65 * amt
            stiffness, damping = 24.0, 7.6
        elif mode == "orbital_sway":
            target_zoom = 1.10 + (0.08 * math.sin(t * 0.85) + bass * 0.09) * amt
            target_angle = (math.sin(t * 0.68 + z1) * 7.8 + other * 3.8 * math.cos(t * 1.1)) * amt
            target_pitch *= 1.35
            target_yaw *= 1.35
            tx = math.sin(t * 0.72) * 0.036 * self.w * amt
            ty = math.sin(t * 1.44) * 0.024 * self.h * amt
            if k_hit > 0.35:
                self.zoom_vel += k_hit * 0.68 * amt
            if sn_hit > 0.40:
                self.angle_vel += (1.0 if int(t * 3) % 2 == 0 else -1.0) * sn_hit * 18.0 * amt
            stiffness, damping = 26.0, 7.6
        elif mode == "elastic_punch":
            target_zoom = 1.10 + (tension * 0.09 + bass * 0.09) * amt
            target_angle = (math.sin(t * 0.88) * 7.2 + math.cos(t * 1.55) * 2.8) * amt
            tx = math.sin(t * 0.95) * 0.028 * self.w * amt
            ty = math.cos(t * 0.86) * 0.022 * self.h * amt
            if k_hit > 0.28:
                self.zoom_vel += k_hit * 1.18 * amt
            if sn_hit > 0.32:
                self.angle_vel += (1.0 if int(t * 4) % 2 == 0 else -1.0) * sn_hit * 26.0 * amt
            stiffness, damping = 44.0, 8.4
        elif mode == "tunnel_dive":
            dolly = min(0.34, self.scene_t * 0.044) * amt
            target_zoom = 1.07 + dolly + drums * 0.11 * amt
            target_angle = (math.sin(t * 0.55) * 11.0 + other * 5.5) * amt
            tx = math.sin(t * 0.50) * 0.020 * self.w * amt
            ty = math.cos(t * 0.45) * 0.020 * self.h * amt
            if k_hit > 0.30:
                self.zoom_vel += k_hit * 0.88 * amt
            stiffness, damping = 32.0, 7.8
        else:
            target_zoom = 1.06 + bass * 0.06 * amt
            target_angle = math.sin(t * 0.30) * 3.5 * amt
            tx, ty = 0.0, 0.0
            stiffness, damping = 20.0, 7.5

        acc_z = stiffness * (target_zoom - self.zoom) - damping * self.zoom_vel
        self.zoom_vel += acc_z * dt
        self.zoom = float(np.clip(self.zoom + self.zoom_vel * dt, 1.01, 1.52))

        acc_a = (stiffness * 0.75) * (target_angle - self.angle) - (damping * 0.82) * self.angle_vel
        self.angle_vel += acc_a * dt
        self.angle = float(np.clip(self.angle + self.angle_vel * dt, -18.0, 18.0))

        alpha_t = min(1.0, dt * 4.5)
        self.pitch += (float(np.clip(target_pitch, -5.5, 5.5)) - self.pitch) * alpha_t
        self.yaw += (float(np.clip(target_yaw, -6.0, 6.0)) - self.yaw) * alpha_t

        alpha_p = min(1.0, dt * 5.4)
        self.pan_x += (tx - self.pan_x) * alpha_p
        self.pan_y += (ty - self.pan_y) * alpha_p

        # Crisp 2-frame directional recoil strictly on SNARE_HIT!
        if suspension < 0.25 and sn_hit > 0.45:
            amp_sh = min(1.0, sn_hit * 1.45) * 0.014 * self.w * amt
            self.shake_x = float(math.sin(t * 83.1) * amp_sh)
            self.shake_y = float(math.cos(t * 97.7) * amp_sh * 0.85)
        else:
            self.shake_x *= 0.56
            self.shake_y *= 0.56

        H = self._build_3d_homography(
            self.zoom, self.angle, self.pitch, self.yaw,
            self.pan_x + self.shake_x, self.pan_y + self.shake_y,
        )
        return cv2.warpPerspective(
            frame_bgr, H, (self.w, self.h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(8, 4, 14),
        )
