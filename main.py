from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from reportes import FORMATOS, generar_reporte_resenas


app = FastAPI(title="Sistema de reseñas")


class SolicitudReporte(BaseModel):
    formato: str
    resenas: list[dict]


@app.get("/")
def estado():
    return {"estado": "ok"}


@app.post("/reporte")
def generar_reporte(solicitud: SolicitudReporte):
    if solicitud.formato not in FORMATOS:
        raise HTTPException(status_code=400, detail="Formato no soportado")

    return {
        "formato": solicitud.formato,
        "contenido": generar_reporte_resenas(solicitud.resenas, solicitud.formato),
    }
