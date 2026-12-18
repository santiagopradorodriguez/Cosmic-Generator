# (C) Rebeldía Cósmica | Creado por Santiago Prado
# Cosmic Generator V3.0 Pro — Video Pipeline de Alta Fidelidad (Single-Pass FFmpeg Pipe)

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
    raise RuntimeError("No se encontró ffmpeg. Instalá 'imageio-ffmpeg' o agregá ffmpeg al PATH.")


class FFmpegPipeWriter:
    """
    Escritor de video de estudio por tubería directa a FFmpeg.
    Elimina el archivo intermedio en códec mp4v (que generaba bloques y banding)
    y opcionalmente muxea la pista de audio en una sola pasada con CRF 16 y AAC 320k.
    """

    def __init__(
        self,
        output_path: str,
        width: int,
        height: int,
        fps: float = 30.0,
        audio_path: str = None,
        audio_start_sec: float = 0.0,
        duration_sec: float = None,
        crf: int = 16,
        preset: str = "medium",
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
            "-crf", str(crf),
            "-preset", preset,
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
        ])

        if has_audio:
            cmd.extend([
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:a", "aac",
                "-b:a", "320k",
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


def unir_video_con_musica(video_path, audio_path, output_path, duracion=None):
    """
    Une video y audio sin re-comprimir video si ya es H.264 (rápido y sin pérdida),
    con fallback seguro a MoviePy.
    """
    print("--- 3. Renderizando Audio Final (FFmpeg Directo V3) ---")

    if not os.path.exists(video_path):
        print(f"[X] Error: El archivo de video '{video_path}' no existe.")
        return False
    if os.path.getsize(video_path) == 0:
        print(f"[X] Error: El archivo de video '{video_path}' está vacío (0 bytes).")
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
            "-crf", "16",
            "-preset", "medium",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "320k",
            "-movflags", "+faststart",
            "-shortest",
            "-loglevel", "error",
            output_path,
        ])
        subprocess.run(cmd, check=True)
        print(f"OK -> Video final guardado en: {output_path}")
        return True
    except Exception as e_ff:
        print(f"[Aviso] Fallback a MoviePy ({e_ff})...")
        try:
            try:
                from moviepy import VideoFileClip, AudioFileClip
            except ImportError:
                from moviepy.editor import VideoFileClip, AudioFileClip

            video = VideoFileClip(video_path)
            audio = AudioFileClip(audio_path)
            limit = min(video.duration, audio.duration)
            if duracion:
                limit = min(limit, float(duracion))
            if hasattr(audio, "subclipped"):
                audio = audio.subclipped(0, limit)
                video = video.subclipped(0, limit)
            else:
                audio = audio.subclip(0, limit)
                video = video.subclip(0, limit)
            final = video.with_audio(audio) if hasattr(video, "with_audio") else video.set_audio(audio)
            final.write_videofile(output_path, codec="libx264", audio_codec="aac", fps=video.fps, bitrate="22000k")
            return True
        except Exception as e:
            print(f"Error uniendo audio: {e}")
            return False
