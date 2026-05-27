import psycopg2
from contextlib import contextmanager
from typing import Any, Dict, Optional, List, Protocol
from fastapi import HTTPException

DATABASE_URL = "postgresql://user:pass@localhost/resenas"


@contextmanager
def db_connection():
    conn = psycopg2.connect(DATABASE_URL)
    try:
        cursor = conn.cursor()
        yield conn, cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _fetch_one_or_404(cursor, query: str, params: tuple, resource: str) -> Dict[str, Any]:
    cursor.execute(query, params)
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, f"{resource} no encontrada")
    # convertir row a dict de forma simple (asumiendo orden conocido en SQL)
    return row


def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> Dict[str, Any]:
    with db_connection() as (conn, cursor):
        cursor.execute(
            "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
            (usuario_id, producto_id, texto, puntuacion),
        )
        id_nuevo = cursor.fetchone()[0]
        return {"id": id_nuevo}


def obtener_resena(id: int) -> Dict[str, Any]:
    with db_connection() as (conn, cursor):
        cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s", (id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(404, f"Reseña {id} no encontrada")
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}


def eliminar_resena(id: int) -> bool:
    with db_connection() as (conn, cursor):
        cursor.execute("DELETE FROM resenas WHERE id = %s RETURNING id", (id,))
        if not cursor.fetchone():
            raise HTTPException(404, f"Reseña {id} no encontrada")
        return True


def crear_usuario(nombre: str, email: str) -> Dict[str, Any]:
    with db_connection() as (conn, cursor):
        cursor.execute(
            "INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id",
            (nombre, email),
        )
        id_nuevo = cursor.fetchone()[0]
        return {"id": id_nuevo}


def obtener_usuario(id: int) -> Dict[str, Any]:
    with db_connection() as (conn, cursor):
        cursor.execute("SELECT id, nombre, email FROM usuarios WHERE id = %s", (id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(404, f"Usuario {id} no encontrado")
        return {"id": row[0], "nombre": row[1], "email": row[2]}


def crear_producto(nombre: str, categoria: str) -> Dict[str, Any]:
    with db_connection() as (conn, cursor):
        cursor.execute(
            "INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id",
            (nombre, categoria),
        )
        id_nuevo = cursor.fetchone()[0]
        return {"id": id_nuevo}


# --- Parte 6: Interfaces pequeñas usando Protocol ---


class Readable(Protocol):
    def obtener_por_id(self, id: int) -> Optional[Dict[str, Any]]: ...
    def listar_todos(self) -> List[Dict[str, Any]]: ...
    def buscar(self, filtros: Dict[str, Any]) -> List[Dict[str, Any]]: ...
    def paginar(self, pagina: int, por_pagina: int) -> Dict[str, Any]: ...


class Writable(Protocol):
    def crear(self, datos: Dict[str, Any]) -> Dict[str, Any]: ...
    def actualizar(self, id: int, datos: Dict[str, Any]) -> Optional[Dict[str, Any]]: ...
    def eliminar(self, id: int) -> bool: ...


class Exportable(Protocol):
    def exportar_csv(self) -> str: ...


class Importable(Protocol):
    def importar_csv(self, contenido: str) -> int: ...


class Archivable(Protocol):
    def archivar(self, id: int) -> bool: ...


class Auditable(Protocol):
    def obtener_historial(self, id: int) -> List[Dict[str, Any]]: ...
