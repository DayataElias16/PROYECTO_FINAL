"""
reglas.py
Reglas de negocio del control de ingreso a obra.
Convierte las detecciones del modelo en una decisión (autorizado / alerta / denegado).
"""

# Clases que el modelo YOLO11 debe detectar (equipo de 3 integrantes)
# Clases que el modelo YOLO11 debe detectar (equipo de 3 integrantes)
REQUERIDOS = ["Hard_Hat", "Safety_Boots", "Safety_Vest"]

NOMBRES_ES = {
    "Hard_Hat": "Casco",
    "Safety_Boots": "Botas de seguridad",
    "Safety_Vest": "Chaleco reflectivo",
}

# Gravedad de cada faltante
GRAVEDAD = {
    "Hard_Hat": "CRITICA",       # protección de cabeza: riesgo de caída de objetos
    "Safety_Vest": "ALTA",       # visibilidad ante maquinaria y tránsito
    "Safety_Boots": "ALTA",      # protección podal: aplastamiento, perforaciones
}

def evaluar_epp(detectados, persona_presente=True):
    """
    detectados: conjunto (set) con los nombres de clase detectados de forma estable.
    persona_presente: True si hay una persona frente a la cámara.
    Devuelve un diccionario con estado, presentes, faltantes y mensaje.
    """
    if not persona_presente:
        return {
            "estado": "SIN_PERSONA",
            "presentes": [],
            "faltantes": [],
            "mensaje": "Esperando persona en el punto de control.",
        }

    presentes = [e for e in REQUERIDOS if e in detectados]
    faltantes = [e for e in REQUERIDOS if e not in detectados]

    if not faltantes:
        return {
            "estado": "AUTORIZADO",
            "presentes": presentes,
            "faltantes": [],
            "mensaje": "EPP completo. Ingreso autorizado.",
        }

    nombres = ", ".join(NOMBRES_ES[e] for e in faltantes)
    if len(faltantes) == len(REQUERIDOS):
        estado = "DENEGADO"
        mensaje = "INGRESO DENEGADO: no se detecta ningún EPP."
    else:
        estado = "ALERTA"
        mensaje = f"ALERTA: no se detectó {nombres}."

    if "Hard_Hat" in faltantes:
        mensaje += " Falta casco: ingreso NO permitido."

    return {
        "estado": estado,
        "presentes": presentes,
        "faltantes": faltantes,
        "mensaje": mensaje,
    }
