"""
detector.py
Detección de EPP en tiempo real con YOLO11 + reglas de negocio + registro de eventos.

Ejemplos de uso:
    python src/detector.py                          # webcam (0)
    python src/detector.py --fuente 1               # otra cámara / DroidCam cliente
    python src/detector.py --fuente http://192.168.1.50:4747/video   # DroidCam por WiFi
    python src/detector.py --fuente videos/prueba.mp4 --guardar      # video pregrabado

Teclas: q = salir | s = guardar captura
"""
import argparse
import csv
import os
import time
from collections import deque
from datetime import datetime

import cv2
from ultralytics import YOLO

from reglas import REQUERIDOS, NOMBRES_ES, evaluar_epp

COLOR_ESTADO = {
    "AUTORIZADO": (0, 200, 0),
    "ALERTA": (0, 165, 255),
    "DENEGADO": (0, 0, 255),
    "SIN_PERSONA": (200, 200, 200),
}

CONF_POR_CLASE = {
    "Hard_Hat": 0.50,
    "Safety_Boots": 0.40,
    "Safety_Vest": 0.35,
}


def parse_args():
    p = argparse.ArgumentParser(description="Control de ingreso a obra - detección de EPP")
    p.add_argument("--fuente", default="0", help="0/1 (cámara), URL de DroidCam o ruta de video")
    p.add_argument("--modelo", default="models/best.pt", help="pesos YOLO11 entrenados")
    p.add_argument("--conf", type=float, default=0.5, help="confianza mínima de detección")
    p.add_argument(
        "--sin-persona",
        action="store_true",
        help="desactiva el filtro de persona (usa solo el modelo de EPP)",
    )
    p.add_argument("--guardar", action="store_true", help="guarda el video procesado")
    return p.parse_args()


def preparar_carpetas():
    for carpeta in ("registros", "evidencias", "salidas"):
        os.makedirs(carpeta, exist_ok=True)
    ruta_csv = "registros/registro.csv"
    if not os.path.exists(ruta_csv):
        with open(ruta_csv, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["fecha_hora", "estado", "presentes", "faltantes", "evidencia"])
    return ruta_csv


def registrar(ruta_csv, resultado, evidencia=""):
    with open(ruta_csv, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            resultado["estado"],
            "|".join(resultado["presentes"]),
            "|".join(resultado["faltantes"]),
            evidencia,
        ])


def dibujar_panel(frame, resultado):
    """Panel con checklist de EPP y mensaje de estado."""
    alto, ancho = frame.shape[:2]
    cv2.rectangle(frame, (0, 0), (ancho, 40), (30, 30, 30), -1)
    color = COLOR_ESTADO[resultado["estado"]]
    cv2.putText(
        frame,
        resultado["mensaje"],
        (10, 27),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        color,
        2,
    )

    y = 70
    for clase in REQUERIDOS:
        ok = clase in resultado["presentes"]
        txt = f"{NOMBRES_ES[clase]}: {'OK' if ok else 'FALTA'}"
        if resultado["estado"] == "SIN_PERSONA":
            txt = f"{NOMBRES_ES[clase]}: --"
        c = (0, 200, 0) if ok else (0, 0, 255)
        if resultado["estado"] == "SIN_PERSONA":
            c = (200, 200, 200)
        cv2.rectangle(frame, (5, y - 20), (300, y + 8), (30, 30, 30), -1)
        cv2.putText(frame, txt, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, c, 2)
        y += 32


def main():
    args = parse_args()
    fuente = int(args.fuente) if args.fuente.isdigit() else args.fuente

    modelo_epp = YOLO(args.modelo)
    # Modelo preentrenado COCO solo para saber si hay una persona (clase 0)
    modelo_persona = None if args.sin_persona else YOLO("yolo11n.pt")

    cap = cv2.VideoCapture(fuente)
    if not cap.isOpened():
        raise SystemExit(f"No se pudo abrir la fuente de video: {args.fuente}")

    writer = None
    if args.guardar:
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        nombre = datetime.now().strftime("salidas/salida_%Y%m%d_%H%M%S.mp4")
        writer = cv2.VideoWriter(nombre, cv2.VideoWriter_fourcc(*"mp4v"), 20, (w, h))

    ruta_csv = preparar_carpetas()

    # Suavizado: un EPP cuenta como "presente" si aparece en >= 40% de los últimos fotogramas
    historial = deque(maxlen=6)
    estado_anterior = None
    ultima_evidencia = 0

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        # 1) Detección de EPP
        res = modelo_epp(frame, conf=min(CONF_POR_CLASE.values()), imgsz=800, verbose=False)[0]
        detectados = {
            modelo_epp.names[int(c)]
            for c, s in zip(res.boxes.cls, res.boxes.conf)
            if float(s) >= CONF_POR_CLASE.get(modelo_epp.names[int(c)], args.conf)
        }
        historial.append(detectados)

        # 2) Filtro de persona
        if modelo_persona is None:
            hay_persona = True
        else:
            rp = modelo_persona(frame, classes=[0], conf=0.5, verbose=False)[0]
            hay_persona = len(rp.boxes) > 0

        # 3) Estabilización temporal
        estables = {
            e for e in REQUERIDOS
            if sum(e in h for h in historial) >= 0.4 * len(historial)
        }

        # 4) Reglas de negocio
        resultado = evaluar_epp(estables, hay_persona)

        # 5) Dibujo: cajas + clase + confianza (lo hace ultralytics) y panel de estado
        anotado = res.plot()
        dibujar_panel(anotado, resultado)

        # 6) Registro de eventos (solo cuando cambia el estado y hay persona)
        if resultado["estado"] != estado_anterior and resultado["estado"] != "SIN_PERSONA":
            evidencia = ""
            if resultado["estado"] in ("ALERTA", "DENEGADO") and time.time() - ultima_evidencia > 5:
                evidencia = datetime.now().strftime("evidencias/alerta_%Y%m%d_%H%M%S.jpg")
                cv2.imwrite(evidencia, anotado)
                ultima_evidencia = time.time()
            registrar(ruta_csv, resultado, evidencia)
        estado_anterior = resultado["estado"]

        if writer:
            writer.write(anotado)
        cv2.imshow("Control de ingreso a obra - EPP", anotado)

        tecla = cv2.waitKey(1) & 0xFF
        if tecla == ord("q"):
            break
        if tecla == ord("s"):
            cv2.imwrite(datetime.now().strftime("evidencias/captura_%Y%m%d_%H%M%S.jpg"), anotado)

    cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
