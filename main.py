from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from procesador import limpiar_resena
from reportes import FORMATOS
from almacenamiento import AlmacenamientoLocal

app = FastAPI(title="Sistema de Reseñas")
storage = AlmacenamientoLocal("adjuntos")


class TextoRequest(BaseModel):
    texto: str
    config: dict = {}


class ResenaRequest(BaseModel):
    id: int
    producto: str
    puntuacion: int
    sentimiento: str


@app.post("/procesar")
def procesar(req: TextoRequest):
    return limpiar_resena(req.texto, req.config)


@app.get("/reportes")
def reporte(formato: str = "json", resenas: str = ""):
    if formato not in FORMATOS:
        raise HTTPException(400, f"Formato no soportado: {formato}. Usa: {', '.join(FORMATOS)}")
    datos = [
        {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
        {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"},
    ]
    generador = FORMATOS[formato]()
    return {"reporte": generador.generar(datos)}
