import psycopg2
from fastapi import HTTPException
from contextlib import contextmanager
from typing import Protocol

DATABASE_URL = "postgresql://user:pass@localhost/resenas"


@contextmanager
def funcion_generica():
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()

    try:
        yield cursor
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, f"Error en la base de datos: {e}") #No sé qué número añadir
    finally:
        conn.close()

def verificar_existencia(row, mensaje: str):
    if not row:
        raise HTTPException(404, mensaje)
    return row

def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:

    with funcion_generica() as cursor:
        cursor.execute("INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
        (usuario_id, producto_id, texto, puntuacion))
                
        id_nuevo = cursor.fetchone()[0]
        return {"id": id_nuevo}
 

def obtener_resena(id: int) -> dict:
    with funcion_generica() as cursor:
        cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s", (id,))
        row = verificar_existencia(cursor.fetchone(), f"Reseña {id} no encontrada")
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}
    

def eliminar_resena(id: int) -> bool:
    with funcion_generica() as cursor:
        cursor.execute("DELETE FROM resenas WHERE id = %s RETURNING id", (id,))
        verificar_existencia(cursor.fetchone(), f"Reseña {id} no encontrada")
        return True

def crear_usuario(nombre: str, email: str) -> dict:
    with funcion_generica() as cursor:
        cursor.execute(
            "INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id",
            (nombre, email)
        )
        id_nuevo = cursor.fetchone()[0]
        return {"id": id_nuevo}
    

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
    """Repositorio de consulta para el panel público — no puede crear ni eliminar."""
    
    def obtener_por_id(self, id: int) -> dict | None: ...
    def listar_todos(self) -> list[dict]: ...
    def buscar(self, filtros: dict) -> list[dict]: ...
    def paginar(self, pagina: int, por_pagina: int) -> dict: ...
    def exportar_csv(self) -> str: ...

def obtener_usuario(id: int) -> dict:
    with funcion_generica() as cursor:
        cursor.execute("SELECT id, nombre, email FROM usuarios WHERE id = %s", (id,))
        row = verificar_existencia(cursor.fetchone(), f"Usuario {id} no encontrado")
        return {"id": row[0], "nombre": row[1], "email": row[2]}
    

def crear_producto(nombre: str, categoria: str) -> dict:
    with funcion_generica() as cursor:
        cursor.execute(
            "INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id",
            (nombre, categoria)
        )
        id_nuevo = cursor.fetchone()[0]
        return {"id": id_nuevo}
    