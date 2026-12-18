#!/usr/bin/env python3
"""
Recorta el fondo de tus ilustraciones de personajes (PNG/JPG) usando rembg (si existe)
o segmentación inteligente por borde y las deja listas con canal Alfa en `assets/chica_lunar/`.

Uso:
    python src/utils/cutout_sprites.py imagen_protagonista.jpg assets/chica_lunar/protagonist.png --force
"""

import argparse
import os
import sys
import cv2

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from core.stage_25d import auto_cutout_rgba


def main():
    parser = argparse.ArgumentParser(description="Recorte automático de sprites 2.5D con canal Alfa.")
    parser.add_argument("input_image", help="Imagen fuente (.png/.jpg)")
    parser.add_argument("output_png", help="Ruta destino PNG con transparencia")
    parser.add_argument("--force", action="store_true", help="Fuerza re-recorte aunque el PNG ya tenga canal alfa")
    parser.add_argument("--tolerance", type=float, default=26.0, help="Tolerancia de color de fondo para fallback")
    args = parser.parse_args()

    img = cv2.imread(args.input_image, cv2.IMREAD_UNCHANGED)
    if img is None:
        print(f"Error: no se pudo leer {args.input_image}", file=sys.stderr)
        sys.exit(1)

    rgba = auto_cutout_rgba(img, force_rekey=args.force, tolerance=args.tolerance)
    os.makedirs(os.path.dirname(os.path.abspath(args.output_png)), exist_ok=True)
    cv2.imwrite(args.output_png, rgba)
    print(f"OK -> Sprite PNG recortado guardado en: {args.output_png} ({rgba.shape[1]}x{rgba.shape[0]})")


if __name__ == "__main__":
    main()
