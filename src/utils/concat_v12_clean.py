# (C) Rebeldia Cosmica | Cosmic Generator V12.0 - Clean Chunk Concatenator (Zero AAC Glitches)
import argparse, os, sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from core.video_utils import concat_segments_with_master_audio

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Concatena tramos de video sin saltos de audio y muxea el master una sola vez.")
    p.add_argument("--audio", required=True, help="Archivo maestro de audio (.flac/.wav)")
    p.add_argument("--output", required=True, help="Archivo MP4 final")
    p.add_argument("--audio-start", type=float, default=0.0, help="Inicio en segundos del audio maestro")
    p.add_argument("segments", nargs="+", help="Lista ordenada de tramos .mp4")
    args = p.parse_args()
    ok = concat_segments_with_master_audio(args.segments, args.audio, args.output, audio_start_sec=args.audio_start)
    print("OK ->", args.output if ok else "ERROR")
