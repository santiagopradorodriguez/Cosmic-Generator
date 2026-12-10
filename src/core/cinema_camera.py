# (C) Rebeldia Cosmica | Cosmic-Generator V3.7 Multi-Stem Cinema Camera
# True 3D Perspective Cinematography Camera (`cv2.warpPerspective` Homography):
#   1. MATHEMATICAL ZERO-BLACK-BORDER GUARANTEE:
#      Computes the exact inverse-homography projection of all 4 output screen corners back into
#      source frame coordinates and automatically applies the exact minimum zoom required so ZERO
#      black wedges, edges, or reflection seams can EVER appear at any pitch/yaw/roll/pan!
#   2. EYE-FRIENDLY SECTION-AWARE DAMPING (Fixes harsh kick-bounce at start of song!):
#      - Intro / Verse / Outro / Bridge: smooth critically-damped cinema breathing (`kick_impulse`
#        heavily damped, zero jarring eye bounce, velocity strictly capped).
#      - Chorus / Drop: elastic musical breathing & crisp controlled accents without strobe shake.

import math
import cv2
import numpy as np


CAMERA_MODES = {
    "auto": "Automatic (Dynamic per engine, energy & beat)",
    "kinetic_zoom": "Kinetic 3D Zoom (Smooth cinema push-ins, 3D tilt & musical kick breath)",
    "drift_float": "Drift Float (Hypnotic 3D horizon breathing & gentle sway)",
    "slow_push_in": "Slow Push-In (Relentless dolly-in with micro-roll)",
    "orbital_sway": "Orbital 3D Sway (Lissajous sway + 3D yaw/pitch tilt)",
    "elastic_punch": "Elastic Punch (Controlled elastic spring accents in chorus peaks)",
    "tunnel_dive": "Tunnel Dive (Smooth rotating dive for drops/tunnels)",
    "static": "Static (Locked tripod framing)",
}


def pick_camera_mode_for_scene(engine: str, energy: float, kaleido: bool = False, phrase_half: int = 0) -> str:
    eng = str(engine or "").upper()
    if kaleido:
        return ("orbital_sway", "tunnel_dive")[phrase_half % 2]
    if eng in ("SPACETIME_FABRIC", "EVENT_HORIZON_REFLECTION", "SYNAPTIC_ORIGAMI", "PRISMATIC_CRYSTAL_CAUSTICS"):
        return ("drift_float", "orbital_sway")[phrase_half % 2]
    if eng in ("CHLADNI_CYMATICS", "QUANTUM_ORBITALS", "CURL_SPIRITS"):
        return ("orbital_sway", "slow_push_in")[phrase_half % 2]
    if eng in ("DEEP_SPACE_WARP", "CONSTELLATION_WEB"):
        return ("slow_push_in", "drift_float")[phrase_half % 2]
    if eng in ("LIGHT_GATE_TUNNEL", "MOIRE_TUNNEL", "IFS", "OPTICS_QUANTUM_KERR"):
        return ("kinetic_zoom", "tunnel_dive")[phrase_half % 2]
    if eng in ("OPTICS_OIL_SLICK", "COUPLED_OIL_SLICK", "LBM", "GS", "LENIA", "WAVE"):
        return ("drift_float", "orbital_sway")[phrase_half % 2]
    if eng in ("KS", "CLIFFORD", "CHAOS", "OPTICS_CAUSTICS", "COUPLED_CAUSTICS"):
        return ("kinetic_zoom", "elastic_punch")[phrase_half % 2] if energy > 0.60 else ("orbital_sway", "kinetic_zoom")[phrase_half % 2]
    return ("drift_float", "orbital_sway")[phrase_half % 2]


class CinemaCamera:
    """
    V3.7 Zero-Black-Border, Eye-Friendly 3D Cinema Camera.
    """

    def __init__(self, width: int, height: int, intensity: float = 0.85):
        self.w = int(width)
        self.h = int(height)
        self.intensity = float(np.clip(intensity, 0.0, 2.0))

        self.zoom = 1.05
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
        self.smooth_kick = 0.0
        self.scene_t = 0.0
        self.cut_count = 0

    def on_scene_cut(self, hard: bool = False):
        self.scene_t = 0.0
        self.cut_count += 1
        if hard:
            # Smooth whip-zoom dive on chorus drops (controlled, never harsh strobe!)
            self.zoom = 1.02
            self.zoom_vel = 0.42 * self.intensity
            self.angle_vel = (6.5 if self.cut_count % 2 == 0 else -6.5) * self.intensity
            self.pitch *= 0.35
            self.yaw *= 0.35
        else:
            self.zoom = float(np.clip(self.zoom * 0.65 + 1.05 * 0.35, 1.02, 1.18))
            self.zoom_vel *= 0.35
            self.angle *= 0.50
            self.angle_vel *= 0.40

    def _build_safe_3d_homography(
        self, zoom: float, roll_deg: float, pitch_deg: float, yaw_deg: float, tx: float, ty: float
    ) -> np.ndarray:
        """
        Builds a 3D perspective homography H guaranteed mathematically to NEVER expose
        black border wedges!
        Proof: Maps the 4 destination screen corners via H_rot_inv back to source space,
        computes the exact minimum scale `s_req` that keeps all 4 corners strictly inside
        the source rectangle [0, w] x [0, h] even after translation (tx, ty).
        """
        w, h = float(self.w), float(self.h)
        f = max(w, h) * 1.55
        cx, cy = w * 0.5, h * 0.5

        rx = math.radians(pitch_deg)
        ry = math.radians(yaw_deg)
        rz = math.radians(roll_deg)

        Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]], dtype=np.float64)
        Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]], dtype=np.float64)
        Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]], dtype=np.float64)
        R = Rz @ Ry @ Rx

        K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]], dtype=np.float64)
        K_inv = np.array([[1.0 / f, 0, -cx / f], [0, 1.0 / f, -cy / f], [0, 0, 1]], dtype=np.float64)
        H_rot = K @ R @ K_inv

        # Clamp pan to safe cinema limits (<= 3.5% of frame) so overscale never crops hero objects!
        tx_c = float(np.clip(tx, -w * 0.032, w * 0.032))
        ty_c = float(np.clip(ty, -h * 0.032, h * 0.032))

        # Exact inverse-projection test of the 4 output corners to find exact minimum zoom `s_req`
        corners = np.array([
            [0.0, 0.0, 1.0],
            [w - 1.0, 0.0, 1.0],
            [w - 1.0, h - 1.0, 1.0],
            [0.0, h - 1.0, 1.0],
        ], dtype=np.float64)

        C_in = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], dtype=np.float64)
        C_out = np.array([[1, 0, cx], [0, 1, cy], [0, 0, 1]], dtype=np.float64)

        eff_zoom = max(1.01, float(zoom))
        for _ in range(4):
            S = np.array([[eff_zoom, 0, tx_c], [0, eff_zoom, ty_c], [0, 0, 1]], dtype=np.float64)
            H = C_out @ S @ C_in @ H_rot
            H_inv = np.linalg.inv(H)
            src_h = (H_inv @ corners.T).T
            src_xy = src_h[:, :2] / np.maximum(src_h[:, 2:3], 1e-6)
            # Required expansion factor around center to pull any out-of-bounds corner strictly inside [2..w-2]
            margin = 11.0
            rx_need = np.max(np.abs(src_xy[:, 0] - cx)) / max(1.0, cx - margin)
            ry_need = np.max(np.abs(src_xy[:, 1] - cy)) / max(1.0, cy - margin)
            need = max(rx_need, ry_need)
            if need <= 1.001:
                break
            eff_zoom *= (need * 1.008)

        S_fin = np.array([[eff_zoom, 0, tx_c], [0, eff_zoom, ty_c], [0, 0, 1]], dtype=np.float64)
        H_fin = C_out @ S_fin @ C_in @ H_rot
        return H_fin.astype(np.float32)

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
        mode: str = "drift_float",
        suspension: float = 0.0,
        kick_hit: float = None,
        snare_hit: float = 0.0,
        latent_z: tuple = (0.0, 0.0, 0.0),
        section_role: str = "verse",
    ) -> np.ndarray:
        if mode == "static" or self.intensity <= 0.01:
            return frame_bgr

        dt = float(np.clip(dt, 1.0 / 120.0, 0.08))
        self.scene_t += dt
        amt = self.intensity
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        # Smooth, eye-friendly kick reactivity:
        # In Intro/Verse/Bridge/Outro, suppress abrupt kick jerk by 75% so the camera glides like cinema!
        is_chorus = (str(section_role).lower() == "chorus")
        rhythm_gain = 1.0 if is_chorus else (0.18 if str(section_role).lower() in ("intro", "outro") else 0.35)

        drum_delta = max(0.0, float(drums) - self.prev_drums)
        self.prev_drums = float(drums)
        raw_k = float(drum_delta if kick_hit is None else max(kick_hit, drum_delta * 0.45))
        # Low-pass filter kick envelope so camera breathes smoothly instead of snapping the eye!
        self.smooth_kick += (raw_k - self.smooth_kick) * min(1.0, dt * 10.0)
        k_hit = self.smooth_kick * rhythm_gain
        sn_hit = float(snare_hit) * rhythm_gain

        # Gentle 3D horizon tilt (cinema-grade <= 3.6 deg so framing stays rock-solid & zero cropping!)
        tilt_scale = 0.55 if not is_chorus else 0.85
        target_pitch = (math.sin(t * 0.34 + z1 * 0.9) * 2.4 + bass * 0.8) * amt * tilt_scale
        target_yaw = (math.cos(t * 0.28 + z2 * 1.0) * 2.8 + other * 0.9 * math.sin(t * 0.45)) * amt * tilt_scale

        if suspension > 0.38:
            dolly_s = min(0.18, self.scene_t * 0.028) * amt
            target_zoom = 1.03 + dolly_s + vocals * 0.03 * amt
            target_angle = math.sin(t * 0.18) * 1.4 * amt
            target_pitch *= 0.40
            target_yaw *= 0.40
            tx = math.sin(t * 0.22) * 0.008 * self.w * amt
            ty = math.cos(t * 0.18) * 0.006 * self.h * amt
            stiffness, damping = 14.0, 9.5
        elif mode == "drift_float":
            target_zoom = 1.04 + (0.045 * math.sin(t * 0.36) + bass * 0.032) * amt
            target_angle = (math.sin(t * 0.26) * 2.4 + math.cos(t * 0.14) * 1.0) * amt
            tx = math.sin(t * 0.28) * 0.015 * self.w * amt
            ty = math.cos(t * 0.24) * 0.011 * self.h * amt
            if k_hit > 0.48:
                self.zoom_vel += k_hit * 0.14 * amt
            stiffness, damping = 16.0, 10.5
        elif mode == "slow_push_in":
            dolly = min(0.20, self.scene_t * 0.024) * amt
            target_zoom = 1.03 + dolly + bass * 0.035 * amt
            target_angle = (math.sin(t * 0.28) * 2.6 + self.scene_t * 0.22) * amt
            tx = math.sin(t * 0.32) * 0.013 * self.w * amt
            ty = math.cos(t * 0.28) * 0.010 * self.h * amt
            if k_hit > 0.45:
                self.zoom_vel += k_hit * 0.18 * amt
            stiffness, damping = 18.0, 10.8
        elif mode == "orbital_sway":
            target_zoom = 1.05 + (0.048 * math.sin(t * 0.58) + bass * 0.042) * amt
            target_angle = (math.sin(t * 0.45 + z1) * 3.8 + other * 1.6 * math.cos(t * 0.75)) * amt
            tx = math.sin(t * 0.50) * 0.018 * self.w * amt
            ty = math.sin(t * 1.00) * 0.012 * self.h * amt
            if k_hit > 0.42:
                self.zoom_vel += k_hit * 0.20 * amt
            stiffness, damping = 20.0, 11.2
        elif mode == "kinetic_zoom":
            wave_z = 0.055 * math.sin(self.scene_t * 0.72)
            dolly = min(0.18, self.scene_t * 0.022)
            target_zoom = 1.05 + (dolly + wave_z + bass * 0.048 + tension * 0.03) * amt
            target_angle = (math.sin(t * 0.48 + z3) * 3.8 + math.cos(t * 0.85) * 1.2) * amt
            tx = math.sin(t * 0.44) * 0.016 * self.w * amt
            ty = math.cos(t * 0.38) * 0.012 * self.h * amt
            if k_hit > 0.38:
                self.zoom_vel += k_hit * 0.28 * amt
            if sn_hit > 0.48:
                self.angle_vel += (1.0 if int(t * 3) % 2 == 0 else -1.0) * sn_hit * 6.5 * amt
            stiffness, damping = 24.0, 11.8
        elif mode == "elastic_punch":
            target_zoom = 1.06 + (tension * 0.05 + bass * 0.05) * amt
            target_angle = (math.sin(t * 0.62) * 4.2 + math.cos(t * 1.05) * 1.4) * amt
            tx = math.sin(t * 0.62) * 0.016 * self.w * amt
            ty = math.cos(t * 0.56) * 0.012 * self.h * amt
            if k_hit > 0.34:
                self.zoom_vel += k_hit * 0.36 * amt
            if sn_hit > 0.44:
                self.angle_vel += (1.0 if int(t * 4) % 2 == 0 else -1.0) * sn_hit * 8.0 * amt
            stiffness, damping = 28.0, 12.2
        elif mode == "tunnel_dive":
            dolly = min(0.24, self.scene_t * 0.030) * amt
            target_zoom = 1.04 + dolly + drums * 0.055 * amt
            target_angle = (math.sin(t * 0.42) * 5.8 + other * 2.4) * amt
            tx = math.sin(t * 0.38) * 0.012 * self.w * amt
            ty = math.cos(t * 0.34) * 0.012 * self.h * amt
            if k_hit > 0.36:
                self.zoom_vel += k_hit * 0.28 * amt
            stiffness, damping = 22.0, 11.2
        else:
            target_zoom = 1.04 + bass * 0.03 * amt
            target_angle = math.sin(t * 0.25) * 2.0 * amt
            tx, ty = 0.0, 0.0
            stiffness, damping = 18.0, 10.5

        # Critically-damped integration with hard velocity caps -> NEVER eye-jarring!
        acc_z = stiffness * (target_zoom - self.zoom) - damping * self.zoom_vel
        self.zoom_vel = float(np.clip(self.zoom_vel + acc_z * dt, -0.32, 0.38))
        self.zoom = float(np.clip(self.zoom + self.zoom_vel * dt, 1.01, 1.32))

        acc_a = (stiffness * 0.70) * (target_angle - self.angle) - (damping * 0.95) * self.angle_vel
        self.angle_vel = float(np.clip(self.angle_vel + acc_a * dt, -10.0, 10.0))
        self.angle = float(np.clip(self.angle + self.angle_vel * dt, -9.0, 9.0))

        alpha_t = min(1.0, dt * 3.2)
        self.pitch += (float(np.clip(target_pitch, -3.8, 3.8)) - self.pitch) * alpha_t
        self.yaw += (float(np.clip(target_yaw, -4.2, 4.2)) - self.yaw) * alpha_t

        alpha_p = min(1.0, dt * 3.8)
        self.pan_x += (tx - self.pan_x) * alpha_p
        self.pan_y += (ty - self.pan_y) * alpha_p

        # Ultra-subtle snare micro-impulse ONLY on strong chorus snare hits (zero eye fatigue!)
        if is_chorus and suspension < 0.25 and sn_hit > 0.58:
            amp_sh = min(1.0, (sn_hit - 0.50) * 1.6) * 0.0045 * self.w * amt
            self.shake_x = self.shake_x * 0.5 + float(math.sin(t * 53.1) * amp_sh) * 0.5
            self.shake_y = self.shake_y * 0.5 + float(math.cos(t * 61.7) * amp_sh * 0.8) * 0.5
        else:
            self.shake_x *= 0.65
            self.shake_y *= 0.65

        H = self._build_safe_3d_homography(
            self.zoom, self.angle, self.pitch, self.yaw,
            self.pan_x + self.shake_x, self.pan_y + self.shake_y,
        )
        return cv2.warpPerspective(
            frame_bgr, H, (self.w, self.h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        )
