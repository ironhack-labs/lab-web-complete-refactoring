from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from reportes import FORMATOS, generar_reporte_resenas
from analizador import AnalizadorResenas, ValidadorTexto, AuditorLog
from tests import ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola

app = FastAPI(title="Sistema Refactorizado")

analizador = AnalizadorResenas(
    validador=ValidadorTexto(),
    llm=ClienteMock({"sentimiento": "positivo", "aspectos": ["envío"], "resumen": "Ok"}),
    repo=RepositorioMemoria(),
    alertas=AlertaConsola(),
    auditor=AuditorConsola()
)

class ResenaIn(BaseModel):
    resena_id: int
    texto: str

@app.post("/analizar")
def analizar_resena(payload: ResenaIn):
    try:
        return analizador.analizar(payload.resena_id, payload.texto)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/reportes")
def obtener_reporte(formato: str = Query("json", description="csv|json|txt|md")):
    if formato not in FORMATOS:
        raise HTTPException(status_code=400, detail="Formato inválido")
    
    mock_datos = [{"id": 1, "producto": "Teclado", "puntuacion": 5, "sentimiento": "positivo"}]
    return {"reporte": generar_reporte_resenas(mock_datos, formato)}