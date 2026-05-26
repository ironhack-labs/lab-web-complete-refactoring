from fastapi import FastAPI, HTTPException, Query

from procesador import limpiar_resena
from reportes import FORMATOS

app = FastAPI(title="Sistema de Reseñas")


# Datos en memoria para demo sin PostgreSQL
_resenas = []
_next_id = 1


@app.get("/")
def root():
    return {"message": "Sistema de Reseñas — Refactorizado"}


@app.post("/resenas")
def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int):
    global _next_id
    if puntuacion < 1 or puntuacion > 5:
        raise HTTPException(400, "Puntuacion debe estar entre 1 y 5")
    config = {"lowercase": True, "strip_special": True, "max_length": 1000, "min_palabras": 3}
    limpia = limpiar_resena(texto, config)
    if not limpia["valido"]:
        raise HTTPException(400, "Texto de reseña inválido")
    resena = {
        "id": _next_id,
        "usuario_id": usuario_id,
        "producto_id": producto_id,
        "texto": limpia["procesado"],
        "puntuacion": puntuacion,
        "sentimiento": "pendiente",
        "producto": f"Producto {producto_id}",
    }
    _resenas.append(resena)
    _next_id += 1
    return resena


@app.get("/resenas/{resena_id}")
def obtener_resena(resena_id: int):
    for r in _resenas:
        if r["id"] == resena_id:
            return r
    raise HTTPException(404, f"Reseña {resena_id} no encontrada")


@app.delete("/resenas/{resena_id}")
def eliminar_resena(resena_id: int):
    for i, r in enumerate(_resenas):
        if r["id"] == resena_id:
            _resenas.pop(i)
            return {"ok": True}
    raise HTTPException(404, f"Reseña {resena_id} no encontrada")


@app.get("/reportes")
def generar_reporte(formato: str = Query("json", regex="^(csv|json|txt|md)$")):
    if not _resenas:
        raise HTTPException(404, "No hay reseñas para generar el reporte")
    clase = FORMATOS.get(formato)
    if not clase:
        raise HTTPException(400, f"Formato no soportado: {formato}")
    return clase().generar(_resenas)
