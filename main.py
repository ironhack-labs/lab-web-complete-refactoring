from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from procesador import limpiar_resena
from repositorio import crear_resena, obtener_resena, eliminar_resena, crear_usuario, obtener_usuario, crear_producto
from reportes import generar_reporte, FORMATOS

app = FastAPI(title="Sistema de Reseñas", version="2.0.0")


# ── Modelos de entrada ──────────────────────────────────────────

class ResenaIn(BaseModel):
    usuario_id: int
    producto_id: int
    texto: str
    puntuacion: int

class UsuarioIn(BaseModel):
    nombre: str
    email: str

class ProductoIn(BaseModel):
    nombre: str
    categoria: str


# ── Endpoints de reseñas ────────────────────────────────────────

@app.post("/resenas", status_code=201)
def post_resena(body: ResenaIn):
    config = {"lowercase": True, "strip_special": True, "max_length": 2000, "min_palabras": 3}
    resultado = limpiar_resena(body.texto, config)
    if not resultado["valido"]:
        raise HTTPException(422, "El texto de la reseña es demasiado corto o inválido")
    return crear_resena(body.usuario_id, body.producto_id, resultado["procesado"], body.puntuacion)

@app.get("/resenas/{id}")
def get_resena(id: int):
    return obtener_resena(id)

@app.delete("/resenas/{id}")
def delete_resena(id: int):
    eliminar_resena(id)
    return {"eliminado": True}


# ── Endpoints de usuarios ───────────────────────────────────────

@app.post("/usuarios", status_code=201)
def post_usuario(body: UsuarioIn):
    return crear_usuario(body.nombre, body.email)

@app.get("/usuarios/{id}")
def get_usuario(id: int):
    return obtener_usuario(id)


# ── Endpoints de productos ──────────────────────────────────────

@app.post("/productos", status_code=201)
def post_producto(body: ProductoIn):
    return crear_producto(body.nombre, body.categoria)


# ── Reportes ────────────────────────────────────────────────────

RESENAS_DEMO = [
    {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
    {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"},
    {"id": 3, "producto": "Monitor HD",  "puntuacion": 4, "sentimiento": "positivo"},
]

@app.get("/reportes")
def get_reporte(formato: str = Query(default="json", description=f"Formatos: {list(FORMATOS)}")):
    try:
        contenido = generar_reporte(RESENAS_DEMO, formato)
    except ValueError as e:
        raise HTTPException(400, str(e))
    media_types = {"csv": "text/csv", "json": "application/json", "txt": "text/plain", "md": "text/markdown"}
    from fastapi.responses import Response
    return Response(content=contenido, media_type=media_types.get(formato, "text/plain"))


# ── Health ──────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok"}
