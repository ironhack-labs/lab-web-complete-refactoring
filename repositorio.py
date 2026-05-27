import psycopg2
from contextlib import contextmanager
from fastapi import HTTPException
from abc import ABC, abstractmethod

DATABASE_URL = "postgresql://user:pass@localhost/resenas"

@contextmanager
def conexion_db():
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

def _obtener_o_404(cursor, mensaje: str) -> tuple:
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, mensaje)
    return row

def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    with conexion_db() as cursor:
        cursor.execute(
            "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
            (usuario_id, producto_id, texto, puntuacion)
        )
        return {"id": cursor.fetchone()[0]}

def obtener_resena(id: int) -> dict:
    with conexion_db() as cursor:
        cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s", (id,))
        row = _obtener_o_404(cursor, f"Reseña {id} no encontrada")
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}

def eliminar_resena(id: int) -> bool:
    with conexion_db() as cursor:
        cursor.execute("DELETE FROM resenas WHERE id = %s RETURNING id", (id,))
        _obtener_o_404(cursor, f"Reseña {id} no encontrada")
        return True

def crear_usuario(nombre: str, email: str) -> dict:
    with conexion_db() as cursor:
        cursor.execute(
            "INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id",
            (nombre, email)
        )
        return {"id": cursor.fetchone()[0]}

def obtener_usuario(id: int) -> dict:
    with conexion_db() as cursor:
        cursor.execute("SELECT id, nombre, email FROM usuarios WHERE id = %s", (id,))
        row = _obtener_o_404(cursor, f"Usuario {id} no encontrado")
        return {"id": row[0], "nombre": row[1], "email": row[2]}

def crear_producto(nombre: str, categoria: str) -> dict:
    with conexion_db() as cursor:
        cursor.execute(
            "INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id",
            (nombre, categoria)
        )
        return {"id": cursor.fetchone()[0]}


# --- Parte 6: ISP ---

from typing import Protocol, runtime_checkable

@runtime_checkable
class Readable(Protocol):
    def obtener_por_id(self, id: int) -> dict | None: ...
    def listar_todos(self) -> list[dict]: ...
    def buscar(self, filtros: dict) -> list[dict]: ...
    def paginar(self, pagina: int, por_pagina: int) -> dict: ...

@runtime_checkable
class Writable(Protocol):
    def crear(self, datos: dict) -> dict: ...
    def actualizar(self, id: int, datos: dict) -> dict | None: ...
    def eliminar(self, id: int) -> bool: ...

@runtime_checkable
class Exportable(Protocol):
    def exportar_csv(self) -> str: ...

@runtime_checkable
class Importable(Protocol):
    def importar_csv(self, contenido: str) -> int: ...

@runtime_checkable
class Archivable(Protocol):
    def archivar(self, id: int) -> bool: ...

@runtime_checkable
class Auditable(Protocol):
    def obtener_historial(self, id: int) -> list[dict]: ...


class RepositorioResenasSoloLectura:
    """Repositorio de consulta para el panel público — solo lectura y exportación."""
    def obtener_por_id(self, id: int) -> dict | None: ...
    def listar_todos(self) -> list[dict]: ...
    def buscar(self, filtros: dict) -> list[dict]: ...
    def paginar(self, pagina: int, por_pagina: int) -> dict: ...
    def exportar_csv(self) -> str: ...


class ServicioExportacion:
    def __init__(self, repo: Exportable): ...

class ServicioAuditoria:
    def __init__(self, repo: Auditable): ...
