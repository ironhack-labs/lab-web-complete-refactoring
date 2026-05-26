from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from procesador import limpiar_resena
from reportes import FORMATOS

app = FastAPI(title="Sistema de Reseñas")


class ConfigLimpieza(BaseModel):
    lowercase: bool = True
    strip_special: bool = True
    max_length: int = 1000
    min_palabras: int = 3


@app.post("/resenas/limpiar")
def endpoint_limpiar(texto: str, config: ConfigLimpieza = None):
    if config is None:
        config = ConfigLimpieza()
    return limpiar_resena(texto, config.model_dump())


@app.get("/reportes")
def endpoint_reporte(formato: str = "json"):
    if formato not in FORMATOS:
        raise HTTPException(400, f"Formato no soportado: '{formato}'. Opciones: {list(FORMATOS.keys())}")

    resenas_ejemplo = [
        {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
        {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"},
    ]
    return {"reporte": FORMATOS[formato]().generar(resenas_ejemplo)}
