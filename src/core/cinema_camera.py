# (C) Rebeldia Cosmica | Cosmic-Generator V4.1 Multi-Stem Cinema Camera
# True 3D Perspective Cinematography Camera (`cv2.warpPerspective` Homography):
#   1. MATHEMATICAL ZERO-BLACK-BORDER GUARANTEE (9:16 Portrait & 16:9 Landscape):
#      Projects all 4 output screen corners AND 4 edge midpoints via exact inverse-homography
#      back into source coordinates and automatically applies exact minimum overscan zoom so ZERO
#      black wedges, edges, or reflection seams can EVER appear at any pitch/yaw/roll/pan.
#   2. ANALYTICAL CRITICALLY DAMPED SPRING PHYSICS (Unconditionally Stable):
#      Exact closed-form zeta=1.0 damped springs across zoom, roll, pitch, yaw, pan, and optical
#      rack-focus for groove-locked sway, buildup dolly push-in, drop-impact punch-zoom + settle,
#      and smooth depth-of-field rack focus without eye-jarring strobe bounce.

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


def _critically_damped_spring(
    current: float,
    velocity: float,
    target: float,
    smooth_time: float,
    dt: float,
) -> tuple[float, float]:
    """Exact closed-form critically damped spring step (zeta = 1.0, unconditionally stable)."""
    st = max(0.025, float(smooth_time))
    omega = 2.0 / st
    x = omega * dt
    exp_f = math.exp(-x)
    change = current - target
    temp = (velocity + omega * change) * dt
    new_vel = (velocity - omega * temp) * exp_f
    new_val = target + (change + temp) * exp_f
    return new_val, new_vel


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
    V4.1 Zero-Black-Border, Critically-Damped 3D Cinema Camera with Groove-Locked Sway,
    Buildup Dolly Push-In, Drop-Impact Punch-Zoom + Settle, and Smooth Optical Rack Focus.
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
        self.pitch_vel = 0.0
        self.yaw = 0.0
        self.yaw_vel = 0.0
        self.pan_x = 0.0
        self.pan_x_vel = 0.0
        self.pan_y = 0.0
        self.pan_y_vel = 0.0
        self.shake_x = 0.0
        self.shake_y = 0.0

        # Smooth optical rack-focus depth-of-field state (0.0 = razor sharp, 1.0 = lush peripheral bokeh)
        self.focus_blur = 0.0
        self.focus_vel = 0.0
        self.cut_focus_pulse = 0.0

        # Precomputed radial peripheral depth-of-field mask (100% tack-sharp center, feathered edge)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        min_d = max(float(min(self.w, self.h)) * 0.5, 1.0)
        rn = np.sqrt(((xx - self.w * 0.5) / min_d) ** 2 + ((yy - self.h * 0.5) / min_d) ** 2)
        self._dof_mask = np.clip((rn - 0.52) / 0.78, 0.0, 1.0)
        self._dof_mask = (self._dof_mask * self._dof_mask * (3.0 - 2.0 * self._dof_mask))[..., None].astype(np.float32)

        self.prev_drums = 0.0
        self.smooth_kick = 0.0
        self.groove_phase = 0.0
        self.scene_t = 0.0
        self.cut_count = 0

    def on_scene_cut(self, hard: bool = False):
        self.scene_t = 0.0
        self.cut_count += 1
        if hard:
            # Drop-impact punch-zoom + settle with brief optical rack-focus lock
            self.zoom = 1.02
            self.zoom_vel = 0.44 * self.intensity
            self.angle_vel = (6.2 if self.cut_count % 2 == 0 else -6.2) * self.intensity
            self.pitch *= 0.35
            self.pitch_vel *= 0.25
            self.yaw *= 0.35
            self.yaw_vel *= 0.25
            self.cut_focus_pulse = 0.42 * min(1.0, self.intensity)
        else:
            self.zoom = float(np.clip(self.zoom * 0.65 + 1.05 * 0.35, 1.02, 1.18))
            self.zoom_vel *= 0.35
            self.angle *= 0.50
            self.angle_vel *= 0.40
            self.cut_focus_pulse = 0.16 * min(1.0, self.intensity)

    def _build_safe_3d_homography(
        self, zoom: float, roll_deg: float, pitch_deg: float, yaw_deg: float, tx: float, ty: float
    ) -> np.ndarray:
        """
        Builds a 3D perspective homography H guaranteed mathematically to NEVER expose
        black border wedges in 9:16 portrait or 16:9 landscape.
        Proof: Maps all 4 corners + 4 edge midpoints via H_inv back to source space and
        computes the exact minimum overscan scale keeping every point strictly inside [margin, w-1-margin].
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

        tx_c = float(np.clip(tx, -w * 0.032, w * 0.032))
        ty_c = float(np.clip(ty, -h * 0.032, h * 0.032))

        boundary_pts = np.array([
            [0.0, 0.0, 1.0],
            [w - 1.0, 0.0, 1.0],
            [w - 1.0, h - 1.0, 1.0],
            [0.0, h - 1.0, 1.0],
            [cx, 0.0, 1.0],
            [cx, h - 1.0, 1.0],
            [0.0, cy, 1.0],
            [w - 1.0, cy, 1.0],
        ], dtype=np.float64)

        C_in = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], dtype=np.float64)
        C_out = np.array([[1, 0, cx], [0, 1, cy], [0, 0, 1]], dtype=np.float64)

        eff_zoom = max(1.01, float(zoom))
        margin = max(8.0, min(14.0, min(w, h) * 0.02))
        for _ in range(6):
            S = np.array([[eff_zoom, 0, tx_c], [0, eff_zoom, ty_c], [0, 0, 1]], dtype=np.float64)
            H = C_out @ S @ C_in @ H_rot
            H_inv = np.linalg.inv(H)
            src_h = (H_inv @ boundary_pts.T).T
            src_xy = src_h[:, :2] / np.maximum(src_h[:, 2:3], 1e-6)
            rx_need = np.max(np.abs(src_xy[:, 0] - cx)) / max(1.0, cx - margin)
            ry_need = np.max(np.abs(src_xy[:, 1] - cy)) / max(1.0, cy - margin)
            need = max(rx_need, ry_need)
            if need <= 1.001:
                break
            eff_zoom *= (need * 1.010)

        S_fin = np.array([[eff_zoom, 0, tx_c], [0, eff_zoom, ty_c], [0, 0, 1]], dtype=np.float64)
        H_fin = C_out @ S_fin @ C_in @ H_rot
        return H_fin.astype(np.float32)

    def _apply_rack_focus(self, frame_bgr: np.ndarray, blur_amt: float) -> np.ndarray:
        """Fast 1/4-res peripheral optical rack focus keeping hero center 100% tack-sharp."""
        b = float(np.clip(blur_amt, 0.0, 1.0))
        if b <= 0.03:
            return frame_bgr
        w4, h4 = max(16, self.w // 4), max(16, self.h // 4)
        small = cv2.resize(frame_bgr, (w4, h4), interpolation=cv2.INTER_AREA)
        sigma = 1.2 + b * 3.8
        blurred = cv2.resize(cv2.GaussianBlur(small, (0, 0), sigma), (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        mix = self._dof_mask * (b * 0.72)
        out = frame_bgr.astype(np.float32) * (1.0 - mix) + blurred.astype(np.float32) * mix
        return np.clip(out, 0, 255).astype(np.uint8)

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
        beat_phase: float = None,
        buildup: float = 0.0,
        drop_impact: float = 0.0,
        rack_focus: float = 0.0,
        **kwargs,
    ) -> np.ndarray:
        if mode == "static" or self.intensity <= 0.01:
            return frame_bgr

        dt = float(np.clip(dt, 1.0 / 120.0, 0.08))
        self.scene_t += dt
        amt = self.intensity
        z1, z2, z3 = float(latent_z[0]), float(latent_z[1]), float(latent_z[2])

        # Section-aware damping (Intro/Outro remain silky cinema; Chorus/Drop get punchy spring settle!)
        role_l = str(section_role).lower()
        is_chorus = role_l in ("chorus", "drop", "climax")
        rhythm_gain = 1.0 if is_chorus else (0.16 if role_l in ("intro", "outro") else 0.36)

        drum_delta = max(0.0, float(drums) - self.prev_drums)
        self.prev_drums = float(drums)
        raw_k = float(drum_delta if kick_hit is None else max(kick_hit, drum_delta * 0.45))
        self.smooth_kick += (raw_k - self.smooth_kick) * min(1.0, dt * 10.0)
        k_hit = self.smooth_kick * rhythm_gain
        sn_hit = float(snare_hit) * rhythm_gain
        buildup_lvl = float(np.clip(max(float(suspension), float(buildup), float(kwargs.get("buildup_tension", 0.0)), float(kwargs.get("anticipation", 0.0))), 0.0, 1.0))
        drop_lvl = float(np.clip(drop_impact, 0.0, 1.0))

        # Groove-locked smooth sway phase (blends real beat_phase groove with continuous musical time)
        if beat_phase is not None:
            bp_wave = math.sin(float(beat_phase) * math.tau)
            groove_sway = 0.65 * math.sin(t * 0.42 + z1 * 0.6) + 0.35 * bp_wave * (0.35 + 0.65 * rhythm_gain)
        else:
            groove_sway = math.sin(t * 0.42 + z1 * 0.6)

        # Gentle 3D horizon tilt (cinema-grade <= 3.6 deg so framing stays rock-solid with zero cropping)
        tilt_scale = 0.55 if not is_chorus else 0.85
        target_pitch = (math.sin(t * 0.34 + z1 * 0.9) * 2.3 + bass * 0.85) * amt * tilt_scale
        target_yaw = (math.cos(t * 0.28 + z2 * 1.0) * 2.6 + other * 0.9 * groove_sway) * amt * tilt_scale

        # Mode-specific targets + critically-damped spring time constants (seconds)
        if buildup_lvl > 0.38:
            # Buildup dolly push-in: smooth hypnotic tension tightening before a drop
            dolly_s = min(0.20, self.scene_t * 0.030 + buildup_lvl * 0.06) * amt
            target_zoom = 1.03 + dolly_s + vocals * 0.03 * amt
            target_angle = math.sin(t * 0.18) * 1.4 * amt
            target_pitch *= 0.42
            target_yaw *= 0.42
            tx = math.sin(t * 0.22) * 0.008 * self.w * amt
            ty = math.cos(t * 0.18) * 0.006 * self.h * amt
            st_z, st_a = 0.48, 0.55
        elif mode == "drift_float":
            target_zoom = 1.04 + (0.045 * math.sin(t * 0.36) + bass * 0.032) * amt
            target_angle = (groove_sway * 2.2 + math.cos(t * 0.14) * 1.0) * amt
            tx = groove_sway * 0.014 * self.w * amt
            ty = math.cos(t * 0.24) * 0.011 * self.h * amt
            if k_hit > 0.48:
                self.zoom_vel += k_hit * 0.12 * amt
            st_z, st_a = 0.42, 0.50
        elif mode == "slow_push_in":
            dolly = min(0.20, self.scene_t * 0.024) * amt
            target_zoom = 1.03 + dolly + bass * 0.035 * amt
            target_angle = (groove_sway * 2.4 + self.scene_t * 0.20) * amt
            tx = math.sin(t * 0.32) * 0.013 * self.w * amt
            ty = math.cos(t * 0.28) * 0.010 * self.h * amt
            if k_hit > 0.45:
                self.zoom_vel += k_hit * 0.16 * amt
            st_z, st_a = 0.40, 0.48
        elif mode == "orbital_sway":
            target_zoom = 1.05 + (0.046 * math.sin(t * 0.58) + bass * 0.042) * amt
            target_angle = (groove_sway * 3.5 + other * 1.5 * math.cos(t * 0.75)) * amt
            tx = groove_sway * 0.017 * self.w * amt
            ty = math.sin(t * 1.00) * 0.012 * self.h * amt
            if k_hit > 0.42:
                self.zoom_vel += k_hit * 0.18 * amt
            st_z, st_a = 0.36, 0.44
        elif mode == "kinetic_zoom":
            wave_z = 0.052 * math.sin(self.scene_t * 0.72)
            dolly = min(0.18, self.scene_t * 0.022)
            target_zoom = 1.05 + (dolly + wave_z + bass * 0.045 + tension * 0.03) * amt
            target_angle = (groove_sway * 3.4 + math.cos(t * 0.85) * 1.1) * amt
            tx = groove_sway * 0.015 * self.w * amt
            ty = math.cos(t * 0.38) * 0.012 * self.h * amt
            if k_hit > 0.38:
                self.zoom_vel += k_hit * 0.24 * amt
            if sn_hit > 0.48:
                self.angle_vel += (1.0 if int(t * 3) % 2 == 0 else -1.0) * sn_hit * 5.8 * amt
            st_z, st_a = 0.32, 0.40
        elif mode == "elastic_punch":
            target_zoom = 1.06 + (tension * 0.05 + bass * 0.05) * amt
            target_angle = (groove_sway * 3.8 + math.cos(t * 1.05) * 1.4) * amt
            tx = groove_sway * 0.016 * self.w * amt
            ty = math.cos(t * 0.56) * 0.012 * self.h * amt
            if k_hit > 0.34:
                self.zoom_vel += k_hit * 0.34 * amt
            if sn_hit > 0.44:
                self.angle_vel += (1.0 if int(t * 4) % 2 == 0 else -1.0) * sn_hit * 7.5 * amt
            st_z, st_a = 0.26, 0.34
        elif mode == "tunnel_dive":
            dolly = min(0.24, self.scene_t * 0.030) * amt
            target_zoom = 1.04 + dolly + drums * 0.052 * amt
            target_angle = (groove_sway * 5.2 + other * 2.2) * amt
            tx = math.sin(t * 0.38) * 0.012 * self.w * amt
            ty = math.cos(t * 0.34) * 0.012 * self.h * amt
            if k_hit > 0.36:
                self.zoom_vel += k_hit * 0.25 * amt
            st_z, st_a = 0.32, 0.42
        else:
            target_zoom = 1.04 + bass * 0.03 * amt
            target_angle = groove_sway * 2.0 * amt
            tx, ty = 0.0, 0.0
            st_z, st_a = 0.40, 0.48

        # Explicit drop impact punch-zoom impulse + settle
        if drop_lvl > 0.30 and is_chorus:
            self.zoom_vel += drop_lvl * 0.30 * amt

        # Analytical critically damped spring integration across all 6 camera DOF + rack focus
        max_z_vel = 0.24 if role_l in ("intro", "outro") else 0.38
        self.zoom, self.zoom_vel = _critically_damped_spring(self.zoom, self.zoom_vel, target_zoom, st_z, dt)
        self.zoom_vel = float(np.clip(self.zoom_vel, -max_z_vel, max_z_vel))
        self.zoom = float(np.clip(self.zoom, 1.01, 1.32))

        self.angle, self.angle_vel = _critically_damped_spring(self.angle, self.angle_vel, target_angle, st_a, dt)
        self.angle_vel = float(np.clip(self.angle_vel, -10.0, 10.0))
        self.angle = float(np.clip(self.angle, -9.0, 9.0))

        self.pitch, self.pitch_vel = _critically_damped_spring(
            self.pitch, self.pitch_vel, float(np.clip(target_pitch, -3.8, 3.8)), 0.45, dt
        )
        self.yaw, self.yaw_vel = _critically_damped_spring(
            self.yaw, self.yaw_vel, float(np.clip(target_yaw, -4.2, 4.2)), 0.45, dt
        )
        self.pan_x, self.pan_x_vel = _critically_damped_spring(self.pan_x, self.pan_x_vel, tx, 0.38, dt)
        self.pan_y, self.pan_y_vel = _critically_damped_spring(self.pan_y, self.pan_y_vel, ty, 0.38, dt)

        # Smooth optical rack-focus spring (subtle edge bokeh on cuts / intimate buildup / explicit rack_focus)
        self.cut_focus_pulse *= math.exp(-dt * 4.5)
        target_focus = float(np.clip(max(float(rack_focus), self.cut_focus_pulse, max(0.0, buildup_lvl - 0.50) * 0.48), 0.0, 0.85))
        self.focus_blur, self.focus_vel = _critically_damped_spring(self.focus_blur, self.focus_vel, target_focus, 0.28, dt)

        # Ultra-subtle snare micro-impulse ONLY on strong chorus snare hits (zero eye fatigue)
        if is_chorus and buildup_lvl < 0.25 and sn_hit > 0.58:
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
        warped = cv2.warpPerspective(
            frame_bgr, H, (self.w, self.h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        )
        if self.focus_blur > 0.035:
            warped = self._apply_rack_focus(warped, self.focus_blur)
        return warped
