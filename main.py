from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from reportes import FORMATOS

app = FastAPI(title="Sistema de Reseñas")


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


@app.post("/resenas", status_code=201)
def crear_resena(body: ResenaIn):
    from repositorio import crear_resena as _crear
    return _crear(body.usuario_id, body.producto_id, body.texto, body.puntuacion)


@app.get("/resenas/{id}")
def obtener_resena(id: int):
    from repositorio import obtener_resena as _obtener
    return _obtener(id)


@app.delete("/resenas/{id}", status_code=204)
def eliminar_resena(id: int):
    from repositorio import eliminar_resena as _eliminar
    _eliminar(id)


@app.post("/usuarios", status_code=201)
def crear_usuario(body: UsuarioIn):
    from repositorio import crear_usuario as _crear
    return _crear(body.nombre, body.email)


@app.get("/usuarios/{id}")
def obtener_usuario(id: int):
    from repositorio import obtener_usuario as _obtener
    return _obtener(id)


@app.post("/productos", status_code=201)
def crear_producto(body: ProductoIn):
    from repositorio import crear_producto as _crear
    return _crear(body.nombre, body.categoria)


@app.get("/reportes")
def generar_reporte(formato: str = "json"):
    if formato not in FORMATOS:
        raise HTTPException(400, f"Formato no soportado. Opciones: {list(FORMATOS.keys())}")
    resenas_ejemplo = [
        {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
        {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"},
    ]
    generador = FORMATOS[formato]()
    return {"reporte": generador.generar(resenas_ejemplo), "formato": formato}
