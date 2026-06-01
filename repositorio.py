import csv
import io
from contextlib import contextmanager
from typing import Protocol

from fastapi import HTTPException

DATABASE_URL = "postgresql://user:pass@localhost/resenas"


# DRY — Parte 2: abstracciones para eliminar código duplicado

@contextmanager
def conexion_db():
    import psycopg2
    conn = psycopg2.connect(DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _buscar_por_id(cursor, query: str, params: tuple, mensaje_404: str) -> tuple:
    cursor.execute(query, params)
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, mensaje_404)
    return row


# Funciones CRUD (DRY — escribir solo la SQL para añadir un recurso nuevo)

def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    with conexion_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
            (usuario_id, producto_id, texto, puntuacion),
        )
        return {"id": cursor.fetchone()[0]}


def obtener_resena(id: int) -> dict:
    with conexion_db() as conn:
        cursor = conn.cursor()
        row = _buscar_por_id(
            cursor,
            "SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s",
            (id,), f"Reseña {id} no encontrada",
        )
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}


def eliminar_resena(id: int) -> bool:
    with conexion_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM resenas WHERE id = %s RETURNING id", (id,))
        if not cursor.fetchone():
            raise HTTPException(404, f"Reseña {id} no encontrada")
        return True


def crear_usuario(nombre: str, email: str) -> dict:
    with conexion_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id",
            (nombre, email),
        )
        return {"id": cursor.fetchone()[0]}


def obtener_usuario(id: int) -> dict:
    with conexion_db() as conn:
        cursor = conn.cursor()
        row = _buscar_por_id(
            cursor,
            "SELECT id, nombre, email FROM usuarios WHERE id = %s",
            (id,), f"Usuario {id} no encontrado",
        )
        return {"id": row[0], "nombre": row[1], "email": row[2]}


def crear_producto(nombre: str, categoria: str) -> dict:
    with conexion_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id",
            (nombre, categoria),
        )
        return {"id": cursor.fetchone()[0]}


# ISP — Parte 6: interfaces segregadas usando Protocol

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


class RepositorioResenasSoloLectura:
    """Panel público: solo implementa Readable y Exportable — sin NotImplementedError."""

    def obtener_por_id(self, id: int) -> dict | None:
        with conexion_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s", (id,)
            )
            row = cursor.fetchone()
            if not row:
                return None
            return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}

    def listar_todos(self) -> list[dict]:
        with conexion_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas")
            return [
                {"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]}
                for r in cursor.fetchall()
            ]

    def buscar(self, filtros: dict) -> list[dict]:
        return self.listar_todos()

    def paginar(self, pagina: int, por_pagina: int) -> dict:
        todos = self.listar_todos()
        inicio = (pagina - 1) * por_pagina
        return {"pagina": pagina, "por_pagina": por_pagina, "total": len(todos), "items": todos[inicio:inicio + por_pagina]}

    def exportar_csv(self) -> str:
        resenas = self.listar_todos()
        output = io.StringIO()
        if resenas:
            writer = csv.DictWriter(output, fieldnames=resenas[0].keys())
            writer.writeheader()
            writer.writerows(resenas)
        return output.getvalue()


# Servicios que dependen solo de lo que necesitan

class ServicioExportacion:
    def __init__(self, repo: Exportable):
        self.repo = repo

    def exportar(self) -> str:
        return self.repo.exportar_csv()


class ServicioAuditoria:
    def __init__(self, repo: Auditable):
        self.repo = repo

    def historial(self, id: int) -> list[dict]:
        return self.repo.obtener_historial(id)
