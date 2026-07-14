"""Partes 2 (DRY) y 6 (ISP) — repositorio de reseñas, usuarios y productos.

Parte 2 — DRY
-------------
El original repetía en cada función el bloque
`connect / cursor / try / except / rollback / finally / close`. Se han extraído
tres abstracciones:

- `obtener_conexion()`: context manager que abre la conexión, hace commit al
  salir, rollback ante error y siempre cierra.
- `insertar()`: inserta y devuelve el id nuevo.
- `buscar_o_404()` / `eliminar_o_404()`: patrón "búscalo por id o lanza 404".

Con ellas, añadir un recurso nuevo requiere solo escribir su SQL.

Parte 6 — ISP
-------------
La interfaz gigante `RepositorioResenas` se ha partido en `Protocol`s pequeños
(`Readable`, `Writable`, `Exportable`, ...). Cada servicio depende solo del
protocolo que usa, y `RepositorioResenasSoloLectura` implementa únicamente
`Readable` + `Exportable`, sin un solo `NotImplementedError`.

psycopg2 se importa de forma perezosa dentro del context manager para que el
resto del módulo (protocolos, repositorio en memoria) funcione sin la BD.
"""

from contextlib import contextmanager
from typing import Protocol, runtime_checkable

from fastapi import HTTPException

DATABASE_URL = "postgresql://user:pass@localhost/resenas"


# --------------------------------------------------------------------------- #
# Parte 2 — DRY: abstracciones de acceso a la base de datos
# --------------------------------------------------------------------------- #
@contextmanager
def obtener_conexion():
    import psycopg2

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


def insertar(sql: str, params: tuple) -> dict:
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        return {"id": cursor.fetchone()[0]}


def buscar_o_404(sql: str, params: tuple, recurso: str) -> tuple:
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        row = cursor.fetchone()
        if not row:
            raise HTTPException(404, f"{recurso} no encontrado")
        return row


def eliminar_o_404(sql: str, params: tuple, recurso: str) -> bool:
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        if not cursor.fetchone():
            raise HTTPException(404, f"{recurso} no encontrado")
        return True


# --- Reseñas --------------------------------------------------------------- #
def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    return insertar(
        "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) "
        "VALUES (%s, %s, %s, %s) RETURNING id",
        (usuario_id, producto_id, texto, puntuacion),
    )


def obtener_resena(id: int) -> dict:
    row = buscar_o_404(
        "SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s",
        (id,),
        f"Reseña {id}",
    )
    return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}


def eliminar_resena(id: int) -> bool:
    return eliminar_o_404("DELETE FROM resenas WHERE id = %s RETURNING id", (id,), f"Reseña {id}")


# --- Usuarios -------------------------------------------------------------- #
def crear_usuario(nombre: str, email: str) -> dict:
    return insertar(
        "INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id",
        (nombre, email),
    )


def obtener_usuario(id: int) -> dict:
    row = buscar_o_404(
        "SELECT id, nombre, email FROM usuarios WHERE id = %s", (id,), f"Usuario {id}"
    )
    return {"id": row[0], "nombre": row[1], "email": row[2]}


# --- Productos ------------------------------------------------------------- #
def crear_producto(nombre: str, categoria: str) -> dict:
    return insertar(
        "INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id",
        (nombre, categoria),
    )


def obtener_producto(id: int) -> dict:
    row = buscar_o_404(
        "SELECT id, nombre, categoria FROM productos WHERE id = %s", (id,), f"Producto {id}"
    )
    return {"id": row[0], "nombre": row[1], "categoria": row[2]}


# --------------------------------------------------------------------------- #
# Parte 6 — ISP: interfaces segregadas mediante Protocol
# --------------------------------------------------------------------------- #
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
    """Repositorio de consulta para el panel público.

    Implementa solo `Readable` + `Exportable`. No hereda de una interfaz
    "todo en uno", así que no necesita declarar métodos de escritura ni lanzar
    `NotImplementedError`. Implementación en memoria para poder usarlo/testarlo
    sin base de datos.
    """

    def __init__(self, resenas: list[dict] | None = None):
        self._resenas = list(resenas) if resenas else []

    def obtener_por_id(self, id: int) -> dict | None:
        return next((r for r in self._resenas if r.get("id") == id), None)

    def listar_todos(self) -> list[dict]:
        return list(self._resenas)

    def buscar(self, filtros: dict) -> list[dict]:
        return [
            r for r in self._resenas
            if all(r.get(k) == v for k, v in filtros.items())
        ]

    def paginar(self, pagina: int, por_pagina: int) -> dict:
        inicio = (pagina - 1) * por_pagina
        items = self._resenas[inicio : inicio + por_pagina]
        return {
            "pagina": pagina,
            "por_pagina": por_pagina,
            "total": len(self._resenas),
            "items": items,
        }

    def exportar_csv(self) -> str:
        import csv
        import io

        if not self._resenas:
            return ""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(self._resenas[0].keys()))
        writer.writeheader()
        writer.writerows(self._resenas)
        return output.getvalue()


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
