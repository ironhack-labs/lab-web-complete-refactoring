from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel

from factory import crear_analizador_test
from reportes import FORMATOS

app = FastAPI(title="Sistema de Reseñas API")

# Usamos la configuración de test para que no te pete al intentar 
# conectar a PostgreSQL u OpenAI sin tener cuentas/bases de datos configuradas.
analizador = crear_analizador_test()

class ResenaRequest(BaseModel):
    texto: str

@app.post("/resenas/{resena_id}/analizar")
def analizar_resena(resena_id: int, request: ResenaRequest):
    try:
        resultado = analizador.analizar(resena_id, request.texto)
        return {"success": True, "datos": resultado}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/reportes")
def descargar_reporte(formato: str = Query("json", description="Opciones: csv, json, txt, md")):
    if formato not in FORMATOS:
        raise HTTPException(status_code=400, detail="Formato no soportado")
    
    # Simulamos unas reseñas que vendrían de la base de datos
    resenas_mock = [
        {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
        {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"}
    ]
    
    contenido_reporte = FORMATOS[formato].generar(resenas_mock)
    
    # Devolvemos el reporte puro con su formato correspondiente en lugar de un JSON anidado
    return Response(content=contenido_reporte, media_type="text/plain")