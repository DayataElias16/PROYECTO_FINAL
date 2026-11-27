"""
reporte_ia.py
Lee registros/registro.csv (generado por detector.py) y usa IA generativa (Gemini)
para redactar observaciones, alertas, recomendaciones y un reporte de supervisión.

Configuración:
    1) Crea una API key gratuita en https://aistudio.google.com/apikey
    2) En la terminal (PowerShell):   $env:GEMINI_API_KEY="tu_clave"
       En Linux/Mac:                  export GEMINI_API_KEY="tu_clave"
    3) pip install google-genai
    4) python src/reporte_ia.py

Si no hay API key o falla la conexión, genera un reporte local con plantilla,
para que el sistema nunca se quede sin salida.
Puedes cambiar el modelo con la variable GEMINI_MODEL (revisa los nombres vigentes en AI Studio).
"""
import csv
import os
from collections import Counter
from datetime import datetime

RUTA_CSV = "registros/registro.csv"
MODELO = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def leer_registro():
    if not os.path.exists(RUTA_CSV):
        raise SystemExit("No existe registros/registro.csv. Ejecuta primero detector.py.")
    with open(RUTA_CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def resumir(eventos):
    estados = Counter(e["estado"] for e in eventos)
    faltantes = Counter()
    for e in eventos:
        for item in filter(None, e["faltantes"].split("|")):
            faltantes[item] += 1
    return {
        "total_eventos": len(eventos),
        "por_estado": dict(estados),
        "faltantes_frecuentes": dict(faltantes.most_common()),
        "primer_evento": eventos[0]["fecha_hora"],
        "ultimo_evento": eventos[-1]["fecha_hora"],
    }


def construir_prompt(resumen, eventos):
    ultimos = eventos[-10:]
    detalle = "\n".join(
        f"- {e['fecha_hora']} | {e['estado']} | faltantes: {e['faltantes'] or 'ninguno'}"
        for e in ultimos
    )
    return f"""Eres un supervisor de seguridad y salud ocupacional en una obra de construcción en Perú.
Un sistema de visión computacional (YOLO11) controla el ingreso a obra verificando casco,
botas de seguridad y chaleco reflectivo. Con los datos siguientes redacta, en español,
un reporte breve y profesional con estas secciones:
1. Resumen del turno (2-3 líneas)
2. Observaciones técnicas
3. Alertas prioritarias (indica cuál EPP faltante es más crítico y por qué)
4. Recomendaciones concretas para el residente/supervisor (máximo 5)

Referencia normativa: menciona la Norma G.050 "Seguridad durante la construcción" cuando corresponda.
No inventes datos que no estén abajo.

RESUMEN ESTADÍSTICO:
{resumen}

ÚLTIMOS EVENTOS:
{detalle}
"""


def reporte_local(resumen):
    """Plantilla de respaldo sin IA (por si no hay internet o API key)."""
    lineas = [
        "REPORTE DE CONTROL DE INGRESO (generado localmente)",
        f"Eventos registrados: {resumen['total_eventos']}",
        f"Distribución por estado: {resumen['por_estado']}",
        f"EPP faltantes más frecuentes: {resumen['faltantes_frecuentes'] or 'ninguno'}",
        "Recomendación: reforzar la verificación de los EPP con mayor número de faltantes "
        "y capacitar al personal antes del ingreso.",
    ]
    return "\n".join(lineas)


def generar_con_gemini(prompt):
    from google import genai  # pip install google-genai

    cliente = genai.Client()  # lee GEMINI_API_KEY del entorno
    respuesta = cliente.models.generate_content(model=MODELO, contents=prompt)
    return respuesta.text


def main():
    eventos = leer_registro()
    if not eventos:
        raise SystemExit("El registro está vacío.")
    resumen = resumir(eventos)
    prompt = construir_prompt(resumen, eventos)

    fuente = "Gemini"
    try:
        if not os.getenv("GEMINI_API_KEY"):
            raise RuntimeError("Falta GEMINI_API_KEY")
        texto = generar_con_gemini(prompt)
    except Exception as err:
        print(f"[Aviso] No se pudo usar IA generativa ({err}). Se usa reporte local.")
        texto = reporte_local(resumen)
        fuente = "Plantilla local"

    os.makedirs("reportes", exist_ok=True)
    nombre = datetime.now().strftime("reportes/reporte_%Y%m%d_%H%M.md")
    with open(nombre, "w", encoding="utf-8") as f:
        f.write(f"# Reporte de control de ingreso a obra\n\n_Generado con: {fuente}_\n\n{texto}\n")
    print(texto)
    print(f"\nReporte guardado en {nombre}")


if __name__ == "__main__":
    main()
