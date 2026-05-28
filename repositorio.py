import csv
import io
from contextlib import contextmanager
from typing import Any, Protocol

from fastapi import HTTPException


DATABASE_URL = "postgresql://user:pass@localhost/resenas"


@contextmanager
def cursor_bd():
    conn = None
    cursor = None

    try:
        import psycopg2

        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        yield cursor
        conn.commit()
    except HTTPException:
        if conn:
            conn.rollback()
        raise
    except Exception as error:
        if conn:
            conn.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error de base de datos: {error}",
        ) from error
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def buscar_por_id_o_404(
    cursor: Any,
    sql: str,
    id: int,
    recurso: str,
    convertir=None,
):
    cursor.execute(sql, (id,))
    fila = cursor.fetchone()

    if not fila:
        raise HTTPException(status_code=404, detail=f"{recurso} {id} no encontrado")

    if convertir:
        return convertir(fila)

    return fila


def insertar_y_devolver_id(sql: str, parametros: tuple) -> dict:
    with cursor_bd() as cursor:
        cursor.execute(sql, parametros)
        return {"id": cursor.fetchone()[0]}


def _fila_resena(fila) -> dict:
    return {
        "id": fila[0],
        "usuario_id": fila[1],
        "producto_id": fila[2],
        "texto": fila[3],
        "puntuacion": fila[4],
    }


def _fila_usuario(fila) -> dict:
    return {"id": fila[0], "nombre": fila[1], "email": fila[2]}


def _fila_producto(fila) -> dict:
    return {"id": fila[0], "nombre": fila[1], "categoria": fila[2]}


def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    return insertar_y_devolver_id(
        """
        INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (usuario_id, producto_id, texto, puntuacion),
    )


def obtener_resena(id: int) -> dict:
    with cursor_bd() as cursor:
        return buscar_por_id_o_404(
            cursor,
            "SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s",
            id,
            "Reseña",
            _fila_resena,
        )


def eliminar_resena(id: int) -> bool:
    with cursor_bd() as cursor:
        buscar_por_id_o_404(
            cursor,
            "DELETE FROM resenas WHERE id = %s RETURNING id",
            id,
            "Reseña",
        )
        return True


def crear_usuario(nombre: str, email: str) -> dict:
    return insertar_y_devolver_id(
        """
        INSERT INTO usuarios (nombre, email)
        VALUES (%s, %s)
        RETURNING id
        """,
        (nombre, email),
    )


def obtener_usuario(id: int) -> dict:
    with cursor_bd() as cursor:
        return buscar_por_id_o_404(
            cursor,
            "SELECT id, nombre, email FROM usuarios WHERE id = %s",
            id,
            "Usuario",
            _fila_usuario,
        )


def crear_producto(nombre: str, categoria: str) -> dict:
    return insertar_y_devolver_id(
        """
        INSERT INTO productos (nombre, categoria)
        VALUES (%s, %s)
        RETURNING id
        """,
        (nombre, categoria),
    )


def obtener_producto(id: int) -> dict:
    with cursor_bd() as cursor:
        return buscar_por_id_o_404(
            cursor,
            "SELECT id, nombre, categoria FROM productos WHERE id = %s",
            id,
            "Producto",
            _fila_producto,
        )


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
    def __init__(self, resenas: list[dict] | None = None):
        self._resenas = resenas or []

    def obtener_por_id(self, id: int) -> dict | None:
        return next((resena for resena in self._resenas if resena["id"] == id), None)

    def listar_todos(self) -> list[dict]:
        return list(self._resenas)

    def buscar(self, filtros: dict) -> list[dict]:
        return [
            resena
            for resena in self._resenas
            if all(resena.get(campo) == valor for campo, valor in filtros.items())
        ]

    def paginar(self, pagina: int, por_pagina: int) -> dict:
        inicio = (pagina - 1) * por_pagina
        fin = inicio + por_pagina

        return {
            "pagina": pagina,
            "por_pagina": por_pagina,
            "total": len(self._resenas),
            "items": self._resenas[inicio:fin],
        }

    def exportar_csv(self) -> str:
        output = io.StringIO()
        campos = ["id", "producto", "puntuacion", "sentimiento"]
        writer = csv.DictWriter(output, fieldnames=campos, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(self._resenas)
        return output.getvalue()


class ServicioExportacion:
    def __init__(self, repo: Exportable):
        self.repo = repo

    def exportar_csv(self) -> str:
        return self.repo.exportar_csv()


class ServicioAuditoria:
    def __init__(self, repo: Auditable):
        self.repo = repo

    def historial_resena(self, id: int) -> list[dict]:
        return self.repo.obtener_historial(id)
