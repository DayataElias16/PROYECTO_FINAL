"""
rotar_imagenes.py
Gira todas las imágenes de una carpeta y las guarda en otra (las originales no se tocan).

Uso:
    python src/rotar_imagenes.py dataset_limpio dataset_rotado --sentido horario
    python src/rotar_imagenes.py dataset_limpio dataset_rotado --sentido antihorario
    python src/rotar_imagenes.py dataset_limpio dataset_rotado --sentido horario --prefijo p3_ pcasco_

Consejo: prueba primero con pocas fotos (--limite 5) para confirmar que el sentido deja
a la persona de pie. Si quedan de cabeza, usa el otro sentido.
"""
import argparse
import os

import cv2

EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("entrada")
    p.add_argument("salida")
    p.add_argument("--sentido", choices=["horario", "antihorario", "180"], required=True)
    p.add_argument("--prefijo", nargs="*", help="solo imágenes cuyo nombre empiece con estos prefijos")
    p.add_argument("--limite", type=int, help="procesar solo las primeras N (para probar)")
    args = p.parse_args()

    codigo = {
        "horario": cv2.ROTATE_90_CLOCKWISE,
        "antihorario": cv2.ROTATE_90_COUNTERCLOCKWISE,
        "180": cv2.ROTATE_180,
    }[args.sentido]

    os.makedirs(args.salida, exist_ok=True)
    nombres = sorted(n for n in os.listdir(args.entrada) if os.path.splitext(n)[1].lower() in EXT)
    if args.prefijo:
        nombres = [n for n in nombres if n.startswith(tuple(args.prefijo))]
    if args.limite:
        nombres = nombres[: args.limite]

    hechas = 0
    for n in nombres:
        img = cv2.imread(os.path.join(args.entrada, n))
        if img is None:
            print("No se pudo leer:", n)
            continue
        cv2.imwrite(os.path.join(args.salida, n), cv2.rotate(img, codigo))
        hechas += 1
    print(f"Giradas {hechas} imágenes -> '{args.salida}'")


if __name__ == "__main__":
    main()
