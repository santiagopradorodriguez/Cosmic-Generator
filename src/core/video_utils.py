# (C) Rebeldia Cosmica | Creado por Santiago Prado
# Cosmic Generator V12.0 Cyberpunk Cinema - Zero-Lag H.264 VBV Video Pipeline

import os
import shutil
import subprocess
import numpy as np

try:
    import imageio_ffmpeg
except ImportError:
    imageio_ffmpeg = None


def get_ffmpeg_executable() -> str:
    """Devuelve el binario de ffmpeg disponible (imageio_ffmpeg o PATH del sistema)."""
    if imageio_ffmpeg is not None:
        try:
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and os.path.exists(exe):
                return exe
        except Exception:
            pass
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    raise RuntimeError("No se encontro ffmpeg. Instala 'imageio-ffmpeg' o agrega ffmpeg al PATH.")


class FFmpegPipeWriter:
    """
    Escritor de video de estudio V12 por tuberia directa a FFmpeg.
    Usa VBV rate control (-crf 18 -maxrate 14M -bufsize 28M -profile:v high -level:v 4.1 -g 48)
    para eliminar picos de 60-90 Mbps que hacian laguear imagen y audio en escenas de particulas
    y transiciones, manteniendo nitidez 1080p de estudio.
    """

    def __init__(
        self,
        output_path: str,
        width: int,
        height: int,
        fps: float = 24.0,
        audio_path: str = None,
        audio_start_sec: float = 0.0,
        duration_sec: float = None,
        crf: int = 18,
        preset: str = "medium",
        maxrate: str = "14M",
        bufsize: str = "28M",
        audio_fade_out_sec: float = 0.0,
    ):
        self.output_path = output_path
        self.width = int(width)
        self.height = int(height)
        self.fps = float(fps)
        self.proc = None

        parent = os.path.dirname(os.path.abspath(output_path))
        if parent:
            os.makedirs(parent, exist_ok=True)

        ffmpeg_exe = get_ffmpeg_executable()
        gop = max(24, int(round(self.fps * 2.0)))

        cmd = [
            ffmpeg_exe, "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{self.width}x{self.height}",
            "-pix_fmt", "bgr24",
            "-r", f"{self.fps:.3f}",
            "-i", "-",
        ]

        has_audio = bool(audio_path and os.path.exists(audio_path))
        if has_audio:
            if audio_start_sec > 0.0:
                cmd.extend(["-ss", f"{audio_start_sec:.3f}"])
            if duration_sec is not None and duration_sec > 0.0:
                cmd.extend(["-t", f"{duration_sec:.3f}"])
            cmd.extend(["-i", audio_path])

        cmd.extend([
            "-c:v", "libx264",
            "-profile:v", "high",
            "-level:v", "4.1",
            "-crf", str(crf),
            "-maxrate", str(maxrate),
            "-bufsize", str(bufsize),
            "-g", str(gop),
            "-keyint_min", str(gop),
            "-sc_threshold", "0",
            "-bf", "2",
            "-preset", preset,
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
        ])

        if has_audio:
            fade_out = float(audio_fade_out_sec or 0.0)
            if fade_out > 0.0 and duration_sec is not None and duration_sec > 0.0:
                eff_fade = min(fade_out, float(duration_sec))
                fade_st = max(0.0, float(duration_sec) - eff_fade)
                cmd.extend(["-af", f"afade=t=out:st={fade_st:.3f}:d={eff_fade:.3f}"])
            cmd.extend([
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:a", "aac",
                "-b:a", "320k",
                "-ar", "44100",
                "-shortest",
            ])
        else:
            cmd.append("-an")

        cmd.extend(["-loglevel", "error", output_path])
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, frame_bgr: np.ndarray) -> None:
        if self.proc is None or self.proc.stdin is None:
            return
        if frame_bgr.shape[1] != self.width or frame_bgr.shape[0] != self.height:
            import cv2
            frame_bgr = cv2.resize(frame_bgr, (self.width, self.height), interpolation=cv2.INTER_AREA)
        if frame_bgr.dtype != np.uint8:
            frame_bgr = np.clip(frame_bgr, 0, 255).astype(np.uint8)
        self.proc.stdin.write(np.ascontiguousarray(frame_bgr).tobytes())

    def release(self) -> int:
        if self.proc is None:
            return 0
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except Exception:
            pass
        ret = self.proc.wait()
        self.proc = None
        return ret

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()


def concat_segments_with_master_audio(segment_paths: list, audio_path: str, output_path: str, audio_start_sec: float = 0.0) -> bool:
    """
    Concatena tramos de video (video-only, sin arrastrar cortes de AAC) y muxea el audio
    maestro completo en UNA sola pasada continua desde audio_start_sec para eliminar
    saltos/tirones de sonido y PTS en los empalmes.
    """
    if not segment_paths:
        return False
    ffmpeg_exe = get_ffmpeg_executable()
    list_file = os.path.splitext(output_path)[0] + "_concat_list.txt"
    with open(list_file, "w", encoding="utf-8") as f:
        for sp in segment_paths:
            abs_p = os.path.abspath(sp).replace("'", "'\\''")
            f.write(f"file '{abs_p}'\n")

    cmd = [
        ffmpeg_exe, "-y",
        "-f", "concat", "-safe", "0", "-i", list_file,
    ]
    if audio_path and os.path.exists(audio_path):
        if audio_start_sec > 0.0:
            cmd.extend(["-ss", f"{audio_start_sec:.3f}"])
        cmd.extend(["-i", audio_path])
        cmd.extend([
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "320k",
            "-ar", "44100",
            "-movflags", "+faststart",
            "-shortest",
        ])
    else:
        cmd.extend(["-map", "0:v:0", "-c:v", "copy", "-an", "-movflags", "+faststart"])

    cmd.extend(["-loglevel", "error", output_path])
    subprocess.run(cmd, check=True)
    return True


def unir_video_con_musica(video_path, audio_path, output_path, duracion=None):
    """Une video y audio con VBV controlado y AAC 320k continuo."""
    print("--- 3. Renderizando Audio Final (FFmpeg Directo V12) ---")
    if not os.path.exists(video_path) or os.path.getsize(video_path) == 0:
        print(f"[X] Error: El archivo de video '{video_path}' no existe o esta vacio.")
        return False

    try:
        ffmpeg_exe = get_ffmpeg_executable()
        cmd = [ffmpeg_exe, "-y", "-i", video_path]
        if duracion is not None and duracion > 0:
            cmd.extend(["-t", f"{float(duracion):.3f}"])
        cmd.extend(["-i", audio_path])
        cmd.extend([
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-profile:v", "high",
            "-level:v", "4.1",
            "-crf", "18",
            "-maxrate", "14M",
            "-bufsize", "28M",
            "-g", "48",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "320k",
            "-ar", "44100",
            "-movflags", "+faststart",
            "-shortest",
            "-loglevel", "error",
            output_path,
        ])
        subprocess.run(cmd, check=True)
        print(f"OK -> Video final guardado en: {output_path}")
        return True
    except Exception as e_ff:
        print(f"[Error] FFmpeg fallo al unir audio: {e_ff}")
        return False
