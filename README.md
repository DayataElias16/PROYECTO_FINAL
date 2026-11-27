# Control de ingreso a obra con visión computacional (YOLO11)

## Problema
En las obras, el ingreso de personal sin el equipo de protección personal (EPP) completo es una causa frecuente de accidentes. La revisión manual en el acceso depende de la atención de una persona y se vuelve lenta cuando entra mucho personal a la vez.

## Objetivo
Verificar el cumplimiento básico de EPP antes del ingreso a la obra, detectando **casco, chaleco reflectivo y botas de seguridad** en tiempo real, y generando alertas, registros y reportes con IA generativa para apoyar la decisión del supervisor.

## Integrantes
- Elías Ramírez, Dáyata
- [Nombre del integrante 2]
- [Nombre del integrante 3]

Curso de Visión Computacional, Ingeniería Civil, Universidad Tecnológica del Perú.

## Tecnologías utilizadas
- Python y Visual Studio Code
- YOLO11 (Ultralytics) para la detección de objetos
- OpenCV para la lectura de cámara/video y el dibujo de resultados
- Roboflow para el etiquetado y el entrenamiento
- DroidCam / webcam para la captura en tiempo real
- IA generativa (Gemini) para reportes, observaciones y recomendaciones
- GitHub y GitHub Pages para la publicación

## Clases detectadas
| Clase | Equipo | Gravedad si falta |
|---|---|---|
| `Hard_Hat` | Casco | Crítica |
| `Safety_Vest` | Chaleco reflectivo | Alta |
| `Safety_Boots` | Botas de seguridad | Alta |

## Dataset
- Fotos y videos propios del equipo, con distintos ángulos, distancias, iluminación y fondos.
- Imágenes: **[N]** | Clases: **3** | División: **[70/20/10]**
- Dataset: [enlace a la carpeta de Drive]

## Cómo funciona
1. `src/detector.py` lee la cámara o el video y detecta los EPP con el modelo YOLO11 entrenado (`models/best.pt`).
2. `src/reglas.py` convierte las detecciones en una decisión: **AUTORIZADO**, **ALERTA** o **DENEGADO**.
3. Cada cambio de estado se guarda en `registros/registro.csv`, con una captura como evidencia cuando hay alerta.
4. `src/reporte_ia.py` envía el resumen del registro a una IA generativa, que redacta el reporte para el supervisor.

## Cómo ejecutarlo
```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

python src/detector.py                                        # webcam
python src/detector.py --fuente http://IP_DEL_CELULAR:4747/video   # DroidCam
python src/detector.py --fuente videos/prueba.mp4              # video pregrabado

# Reporte con IA (requiere una clave de Gemini en la variable GEMINI_API_KEY)
python src/reporte_ia.py
```
Teclas del detector: `q` para salir, `s` para guardar una captura.

## Resultados
| Métrica | Valor |
|---|---|
| Precisión | [0.00] |
| Recall | [0.00] |
| mAP50 | [0.00] |
| mAP50-95 | [0.00] |

Configuración del entrenamiento: modelo base `yolo11s`, imágenes de 640 px, [épocas] épocas.

## Capturas del sistema
![EPP completo](evidencias/captura_autorizado.jpg)
![Alerta por EPP faltante](evidencias/captura_alerta.jpg)
![Ingreso denegado](evidencias/captura_denegado.jpg)

## Limitaciones
[Completar con los falsos positivos y falsos negativos observados, y las mejoras propuestas.]

## Estructura del repositorio
```
├── index.html          página del proyecto (GitHub Pages)
├── README.md
├── requirements.txt
├── src/                detector.py, reglas.py, reporte_ia.py, auditar_dataset.py
├── models/best.pt      modelo entrenado
├── notebooks/          entrenamiento en Colab
└── evidencias/         capturas del sistema
```
