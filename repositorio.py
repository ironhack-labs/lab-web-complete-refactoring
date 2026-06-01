import sqlite3
from contextlib import contextmanager
from fastapi import HTTPException
from typing import Protocol, Optional

DATABASE_URL = "resenas.db"

@contextmanager
def get_db_cursor(commit: bool = False):
    conn = sqlite3.connect(DATABASE_URL)
    try:
        cursor = conn.cursor()
        yield cursor
        if commit:
            conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def ejecutar_insert(query: str, params: tuple, nombre_recurso: str) -> dict:
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(query, params)
            return {"id": cursor.lastrowid}
    except Exception as e:
        raise HTTPException(500, f"Error al crear {nombre_recurso}: {e}")

def obtener_o_404(query: str, params: tuple, nombre_recurso: str, recurso_id: int, columnas: list[str]) -> dict:
    try:
        with get_db_cursor() as cursor:
            cursor.execute(query, params)
            row = cursor.fetchone()
            if not row:
                raise HTTPException(404, f"{nombre_recurso.capitalize()} {recurso_id} no encontrado")
            return dict(zip(columnas, row))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Error al obtener {nombre_recurso}: {e}")

def eliminar_recurso(query: str, params: tuple, nombre_recurso: str, recurso_id: int) -> bool:
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(query, params)
            if cursor.rowcount == 0:
                raise HTTPException(404, f"{nombre_recurso.capitalize()} {recurso_id} no encontrado")
            return True
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Error al eliminar {nombre_recurso}: {e}")

def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    return ejecutar_insert("INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (?, ?, ?, ?)", 
                           (usuario_id, producto_id, texto, puntuacion), "reseña")

def obtener_resena(id: int) -> dict:
    return obtener_o_404("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = ?", 
                         (id,), "reseña", id, ["id", "usuario_id", "producto_id", "texto", "puntuacion"])

def eliminar_resena(id: int) -> bool:
    return eliminar_recurso("DELETE FROM resenas WHERE id = ?", (id,), "reseña", id)

class Readable(Protocol):
    def obtener_por_id(self, id: int) -> Optional[dict]: ...
    def listar_todos(self) -> list[dict]: ...
    def buscar(self, filtros: dict) -> list[dict]: ...
    def paginar(self, pagina: int, por_pagina: int) -> dict: ...

class Writable(Protocol):
    def crear(self, datos: dict) -> dict: ...
    def actualizar(self, id: int, datos: dict) -> Optional[dict]: ...
    def eliminar(self, id: int) -> bool: ...

class Exportable(Protocol):
    def exportar_csv(self) -> str: ...

class RepositorioResenasSoloLectura:
    def obtener_por_id(self, id: int) -> Optional[dict]: ...
    def listar_todos(self) -> list[dict]: ...
    def buscar(self, filtros: dict) -> list[dict]: ...
    def paginar(self, pagina: int, por_pagina: int) -> dict: ...
    def exportar_csv(self) -> str: ...