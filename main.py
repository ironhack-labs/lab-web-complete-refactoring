"""FastAPI — endpoints principales del sistema de reseñas.

Une las piezas refactorizadas:
- `procesador.limpiar_resena` para preprocesar texto.
- `repositorio` (CRUD sobre PostgreSQL) para reseñas, usuarios y productos.
- `reportes.FORMATOS` para el endpoint de reportes (Parte 4 / OCP).
- `factory.crear_analizador_produccion` para el análisis con IA (Partes 3 y 7).

Las operaciones que tocan la base de datos requieren PostgreSQL en marcha; el
endpoint de reportes funciona con datos de ejemplo sin BD.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

import repositorio
from procesador import limpiar_resena
from reportes import FORMATOS

app = FastAPI(title="Sistema de Reseñas", version="1.0.0")


# --------------------------------------------------------------------------- #
# Modelos de entrada
# --------------------------------------------------------------------------- #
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


# --------------------------------------------------------------------------- #
# Reseñas
# --------------------------------------------------------------------------- #
@app.post("/resenas")
def crear_resena(resena: ResenaIn):
    return repositorio.crear_resena(
        resena.usuario_id, resena.producto_id, resena.texto, resena.puntuacion
    )


@app.get("/resenas/{resena_id}")
def obtener_resena(resena_id: int):
    return repositorio.obtener_resena(resena_id)


@app.delete("/resenas/{resena_id}")
def eliminar_resena(resena_id: int):
    repositorio.eliminar_resena(resena_id)
    return {"eliminada": resena_id}


# --------------------------------------------------------------------------- #
# Usuarios y productos
# --------------------------------------------------------------------------- #
@app.post("/usuarios")
def crear_usuario(usuario: UsuarioIn):
    return repositorio.crear_usuario(usuario.nombre, usuario.email)


@app.post("/productos")
def crear_producto(producto: ProductoIn):
    return repositorio.crear_producto(producto.nombre, producto.categoria)


# --------------------------------------------------------------------------- #
# Preprocesado y análisis
# --------------------------------------------------------------------------- #
@app.post("/resenas/{resena_id}/preprocesar")
def preprocesar(resena_id: int, texto: str):
    config = {"lowercase": True, "strip_special": True, "max_length": 1000, "min_palabras": 3}
    return limpiar_resena(texto, config)


@app.post("/resenas/{resena_id}/analizar")
def analizar(resena_id: int, texto: str):
    from factory import crear_analizador_produccion

    analizador = crear_analizador_produccion()
    return analizador.analizar(resena_id, texto)


# --------------------------------------------------------------------------- #
# Reportes (Parte 4 — OCP): el endpoint usa el dict FORMATOS
# --------------------------------------------------------------------------- #
_RESENAS_DEMO = [
    {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
    {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"},
]


@app.get("/reportes", response_class=PlainTextResponse)
def reportes(formato: str = Query("json", pattern="^(csv|json|txt|md)$")):
    if formato not in FORMATOS:
        raise HTTPException(400, f"Formato no soportado: {formato}")
    return FORMATOS[formato]().generar(_RESENAS_DEMO)
