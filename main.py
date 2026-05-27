# main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from procesador import limpiar_resena
from reportes import generar_reporte_resenas, FORMATOS

app = FastAPI(title="Sistema de Reseñas", version="1.0.0")


# ── Modelos ───────────────────────────────────────────────────────────────────

class ResenaInput(BaseModel):
    texto: str
    config: dict = {
        "lowercase": True,
        "strip_special": True,
        "max_length": 1000,
        "min_palabras": 3
    }

class ResenaData(BaseModel):
    id: int
    producto: str
    puntuacion: int
    sentimiento: str


# ── Datos de ejemplo en memoria ───────────────────────────────────────────────

resenas_db: list[dict] = [
    {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
    {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"},
    {"id": 3, "producto": "Monitor HD", "puntuacion": 4, "sentimiento": "positivo"},
]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/procesar")
def procesar_resena(body: ResenaInput):
    return limpiar_resena(body.texto, body.config)

@app.get("/resenas")
def listar_resenas():
    return resenas_db

@app.get("/reportes")
def reporte(formato: str = "json"):
    if formato not in FORMATOS:
        raise HTTPException(400, f"Formato no soportado. Usa: {', '.join(FORMATOS)}")
    return {"reporte": generar_reporte_resenas(resenas_db, formato)}