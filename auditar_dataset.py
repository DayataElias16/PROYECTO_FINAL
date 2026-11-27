"""
auditar_dataset.py
Revisa las fotos que suben los integrantes (carpeta descargada de Drive) y,
opcionalmente, junta las buenas en una sola carpeta lista para subir a Roboflow.

Qué detecta:
  - Cantidad de imágenes por subcarpeta (integrante)
  - Archivos que no son imagen o formatos que Roboflow/OpenCV pueden no leer (HEIC)
  - Imágenes duplicadas exactas
  - Imágenes muy pequeñas
  - Imágenes posiblemente borrosas (varianza del Laplaciano, solo es una pista)

Uso:
    python src/auditar_dataset.py Dataset_EPP                 # solo reporte
    python src/auditar_dataset.py Dataset_EPP --exportar dataset_limpio
"""
import argparse
import hashlib
import os
import shutil
from collections import defaultdict

import cv2

EXT_OK = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
EXT_CONVERTIR = {".heic", ".heif"}


def md5(ruta):
    h = hashlib.md5()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def nitidez(img):
    """Varianza del Laplaciano sobre una versión de 640 px de ancho (comparable entre fotos)."""
    alto, ancho = img.shape[:2]
    if ancho != 640:
        img = cv2.resize(img, (640, int(alto * 640 / ancho)))
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(gris, cv2.CV_64F).var()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("carpeta", help="carpeta raíz descargada de Drive")
    p.add_argument("--min-lado", type=int, default=400, help="lado menor mínimo en píxeles")
    p.add_argument("--umbral-borroso", type=float, default=20.0,
                   help="por debajo de este valor se marca como posiblemente borrosa")
    p.add_argument("--exportar", help="carpeta destino con las imágenes aprobadas")
    args = p.parse_args()

    por_autor = defaultdict(int)
    vistos = {}
    aprobadas = []
    problemas = defaultdict(list)

    for raiz, _, archivos in os.walk(args.carpeta):
        autor = os.path.relpath(raiz, args.carpeta).split(os.sep)[0]
        for nombre in sorted(archivos):
            ruta = os.path.join(raiz, nombre)
            ext = os.path.splitext(nombre)[1].lower()
            if ext in EXT_CONVERTIR:
                problemas["Convertir a JPG (HEIC)"].append(ruta)
                continue
            if ext not in EXT_OK:
                problemas["No es imagen (o formato no admitido)"].append(ruta)
                continue

            img = cv2.imread(ruta)
            if img is None:
                problemas["No se pudo leer (archivo dañado)"].append(ruta)
                continue

            por_autor[autor] += 1
            h = md5(ruta)
            if h in vistos:
                problemas["Duplicada exacta"].append(f"{ruta}  (igual a {vistos[h]})")
                continue
            vistos[h] = ruta

            if min(img.shape[:2]) < args.min_lado:
                problemas["Resolución baja"].append(ruta)
                continue

            n = nitidez(img)
            if n < args.umbral_borroso:
                problemas["Posiblemente borrosa (revisar a mano)"].append(f"{ruta}  (nitidez={n:.1f})")
                # no se descarta automáticamente: solo se avisa
            aprobadas.append((autor, ruta))

    print("=== IMÁGENES LEÍDAS POR CARPETA ===")
    for autor, n in sorted(por_autor.items()):
        print(f"  {autor}: {n}")
    print(f"  TOTAL leídas: {sum(por_autor.values())}")
    print(f"  Únicas y válidas: {len(aprobadas)}\n")

    if problemas:
        print("=== PROBLEMAS DETECTADOS ===")
        for tipo, lista in problemas.items():
            print(f"- {tipo}: {len(lista)}")
            for item in lista[:15]:
                print(f"    {item}")
            if len(lista) > 15:
                print(f"    ... y {len(lista) - 15} más")
    else:
        print("Sin problemas detectados.")

    if args.exportar:
        os.makedirs(args.exportar, exist_ok=True)
        contador = defaultdict(int)
        for autor, ruta in aprobadas:
            contador[autor] += 1
            prefijo = "".join(c for c in autor if c.isalnum())[:12] or "x"
            ext = os.path.splitext(ruta)[1].lower()
            destino = os.path.join(args.exportar, f"{prefijo}_{contador[autor]:04d}{ext}")
            shutil.copy2(ruta, destino)
        print(f"\nCopiadas {len(aprobadas)} imágenes a '{args.exportar}' (renombradas con prefijo por carpeta).")


if __name__ == "__main__":
    main()
