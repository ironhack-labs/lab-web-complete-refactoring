from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from repositorio import crear_resena, obtener_resena, eliminar_resena, crear_usuario, crear_producto
from reportes import FORMATOS

app = FastAPI()


class ResenaInput(BaseModel):
    usuario_id: int
    producto_id: int
    texto: str
    puntuacion: int

class UsuarioInput(BaseModel):
    nombre: str
    email: str

class ProductoInput(BaseModel):
    nombre: str
    categoria: str


@app.post("/resenas")
def post_resena(body: ResenaInput):
    return crear_resena(body.usuario_id, body.producto_id, body.texto, body.puntuacion)

@app.get("/resenas/{id}")
def get_resena(id: int):
    return obtener_resena(id)

@app.delete("/resenas/{id}")
def delete_resena(id: int):
    eliminar_resena(id)
    return {"ok": True}

@app.post("/usuarios")
def post_usuario(body: UsuarioInput):
    return crear_usuario(body.nombre, body.email)

@app.post("/productos")
def post_producto(body: ProductoInput):
    return crear_producto(body.nombre, body.categoria)

@app.get("/reportes", response_class=PlainTextResponse)
def get_reporte(formato: str = Query(default="json")):
    if formato not in FORMATOS:
        raise HTTPException(400, f"Formato no soportado. Usa: {', '.join(FORMATOS)}")
    resenas = []
    generador = FORMATOS[formato]()
    return generador.generar(resenas)
