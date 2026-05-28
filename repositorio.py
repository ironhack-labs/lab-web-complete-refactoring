# repositorio.py
import psycopg2
from contextlib import contextmanager
from fastapi import HTTPException

DATABASE_URL = "postgresql://user:pass@localhost/resenas"

@contextmanager
def conexion():
    conn = psycopg2.connect(DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, f"Error de base de datos: {e}")
    finally:
        conn.close()

def obtener_o_404(cursor, sql: str, params: tuple, mensaje: str) -> tuple:
    cursor.execute(sql, params)
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, mensaje)
    return row

def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    with conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
            (usuario_id, producto_id, texto, puntuacion)
        )
        return {"id": cursor.fetchone()[0]}

def obtener_resena(id: int) -> dict:
    with conexion() as conn:
        cursor = conn.cursor()
        row = obtener_o_404(cursor, "SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s", (id,), f"Reseña {id} no encontrada")
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}

def eliminar_resena(id: int) -> bool:
    with conexion() as conn:
        cursor = conn.cursor()
        obtener_o_404(cursor, "DELETE FROM resenas WHERE id = %s RETURNING id", (id,), f"Reseña {id} no encontrada")
        return True

def crear_usuario(nombre: str, email: str) -> dict:
    with conexion() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id", (nombre, email))
        return {"id": cursor.fetchone()[0]}

def obtener_usuario(id: int) -> dict:
    with conexion() as conn:
        cursor = conn.cursor()
        row = obtener_o_404(cursor, "SELECT id, nombre, email FROM usuarios WHERE id = %s", (id,), f"Usuario {id} no encontrado")
        return {"id": row[0], "nombre": row[1], "email": row[2]}

def crear_producto(nombre: str, categoria: str) -> dict:
    with conexion() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id", (nombre, categoria))
        return {"id": cursor.fetchone()[0]}

# ── Interfaces pequeñas (ISP) ─────────────────────────────────────────────────

from typing import Protocol

class Readable(Protocol):
    def obtener_por_id(self, id: int) -> dict | None: ...
    def listar_todos(self) -> list[dict]: ...
    def buscar(self, filtros: dict) -> list[dict]: ...
    def paginar(self, pagina: int, por_pagina: int) -> dict: ...

class Writable(Protocol):
    def crear(self, datos: dict) -> dict: ...
    def actualizar(self, id: int, datos: dict) -> dict | None: ...
    def eliminar(self, id: int) -> bool: ...

class Exportable(Protocol):
    def exportar_csv(self) -> str: ...

class Importable(Protocol):
    def importar_csv(self, contenido: str) -> int: ...

class Archivable(Protocol):
    def archivar(self, id: int) -> bool: ...

class Auditable(Protocol):
    def obtener_historial(self, id: int) -> list[dict]: ...


# ── Repositorio solo lectura — implementa solo lo que necesita ────────────────

class RepositorioResenasSoloLectura:
    def obtener_por_id(self, id: int) -> dict | None: ...
    def listar_todos(self) -> list[dict]: ...
    def buscar(self, filtros: dict) -> list[dict]: ...
    def paginar(self, pagina: int, por_pagina: int) -> dict: ...
    def exportar_csv(self) -> str: ...


# ── Servicios que dependen solo de lo que necesitan ───────────────────────────

class ServicioExportacion:
    def __init__(self, repo: Exportable):
        self.repo = repo

class ServicioAuditoria:
    def __init__(self, repo: Auditable):
        self.repo = repo