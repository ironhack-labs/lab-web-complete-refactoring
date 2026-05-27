from fastapi import FastAPI, Query, HTTPException
from typing import List
from reportes import FORMATOS

app = FastAPI()


@app.get("/reportes")
def get_reporte(formato: str = Query("json", regex="^(csv|json|txt|md)$")):
    # datos de ejemplo
    resenas = [
        {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
        {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"},
    ]
    try:
        generador_cls = FORMATOS[formato]
    except KeyError:
        raise HTTPException(400, f"Formato no soportado: {formato}")
    generador = generador_cls()
    return generador.generar(resenas)
