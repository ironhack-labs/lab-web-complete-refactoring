"""
Partes 2 (DRY) y 6 (ISP) — repositorio de reseñas.
"""

import csv
import io
from contextlib import contextmanager
from typing import Protocol, runtime_checkable

import psycopg2
from fastapi import HTTPException

DATABASE_URL = "postgresql://user:pass@localhost/resenas"


# ──────────────────────────────────────────────────────────────
# Parte 2 — DRY: context manager que elimina el boilerplate
# ──────────────────────────────────────────────────────────────

@contextmanager
def conexion_db():
    conn = psycopg2.connect(DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


def _fetchone_o_404(cursor, id: int, recurso: str) -> tuple:
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, f"{recurso} {id} no encontrado")
    return row


# ──────────────────────────────────────────────────────────────
# Operaciones de reseñas — solo SQL cambia entre recursos
# ──────────────────────────────────────────────────────────────

def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    with conexion_db() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
            (usuario_id, producto_id, texto, puntuacion),
        )
        return {"id": cur.fetchone()[0]}


def obtener_resena(id: int) -> dict:
    with conexion_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s", (id,))
        row = _fetchone_o_404(cur, id, "Reseña")
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}


def eliminar_resena(id: int) -> bool:
    with conexion_db() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM resenas WHERE id = %s RETURNING id", (id,))
        _fetchone_o_404(cur, id, "Reseña")
        return True


def crear_usuario(nombre: str, email: str) -> dict:
    with conexion_db() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id", (nombre, email))
        return {"id": cur.fetchone()[0]}


def obtener_usuario(id: int) -> dict:
    with conexion_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, nombre, email FROM usuarios WHERE id = %s", (id,))
        row = _fetchone_o_404(cur, id, "Usuario")
        return {"id": row[0], "nombre": row[1], "email": row[2]}


def crear_producto(nombre: str, categoria: str) -> dict:
    with conexion_db() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id", (nombre, categoria))
        return {"id": cur.fetchone()[0]}


# ──────────────────────────────────────────────────────────────
# Parte 6 — ISP: interfaces pequeñas con Protocol
# ──────────────────────────────────────────────────────────────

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


# ──────────────────────────────────────────────────────────────
# Implementación de solo lectura — sin NotImplementedError
# ──────────────────────────────────────────────────────────────

class RepositorioResenasSoloLectura:
    """Panel público: solo consultas y exportación."""

    def obtener_por_id(self, id: int) -> dict | None:
        with conexion_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s", (id,))
            row = cur.fetchone()
            if not row:
                return None
            return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}

    def listar_todos(self) -> list[dict]:
        with conexion_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas")
            rows = cur.fetchall()
            return [{"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]} for r in rows]

    def buscar(self, filtros: dict) -> list[dict]:
        condiciones = " AND ".join(f"{k} = %s" for k in filtros)
        sql = f"SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE {condiciones}"
        with conexion_db() as conn:
            cur = conn.cursor()
            cur.execute(sql, list(filtros.values()))
            rows = cur.fetchall()
            return [{"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]} for r in rows]

    def paginar(self, pagina: int, por_pagina: int) -> dict:
        offset = (pagina - 1) * por_pagina
        with conexion_db() as conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM resenas")
            total = cur.fetchone()[0]
            cur.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas LIMIT %s OFFSET %s", (por_pagina, offset))
            items = [{"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]} for r in cur.fetchall()]
            return {"total": total, "pagina": pagina, "items": items}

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
