from contextlib import contextmanager
from typing import Protocol

import psycopg2
from fastapi import HTTPException

DATABASE_URL = "postgresql://user:pass@localhost/resenas"


@contextmanager
def conexion():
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
        raise HTTPException(500, f"Error de base de datos: {e}")
    finally:
        conn.close()


def buscar_por_id(cursor, tabla, id, columnas, nombre_entidad=None):
    cursor.execute(f"SELECT {columnas} FROM {tabla} WHERE id = %s", (id,))
    row = cursor.fetchone()
    if not row:
        entidad = nombre_entidad or tabla.capitalize()
        raise HTTPException(404, f"{entidad} {id} no encontrado")
    return row


def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    with conexion() as cursor:
        cursor.execute(
            "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
            (usuario_id, producto_id, texto, puntuacion)
        )
        return {"id": cursor.fetchone()[0]}


def obtener_resena(id: int) -> dict:
    with conexion() as cursor:
        row = buscar_por_id(cursor, "resenas", id, "id, usuario_id, producto_id, texto, puntuacion")
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}


def eliminar_resena(id: int) -> bool:
    with conexion() as cursor:
        cursor.execute("DELETE FROM resenas WHERE id = %s RETURNING id", (id,))
        if not cursor.fetchone():
            raise HTTPException(404, f"Reseña {id} no encontrada")
        return True


def crear_usuario(nombre: str, email: str) -> dict:
    with conexion() as cursor:
        cursor.execute(
            "INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id",
            (nombre, email)
        )
        return {"id": cursor.fetchone()[0]}


def obtener_usuario(id: int) -> dict:
    with conexion() as cursor:
        row = buscar_por_id(cursor, "usuarios", id, "id, nombre, email")
        return {"id": row[0], "nombre": row[1], "email": row[2]}


def crear_producto(nombre: str, categoria: str) -> dict:
    with conexion() as cursor:
        cursor.execute(
            "INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id",
            (nombre, categoria)
        )
        return {"id": cursor.fetchone()[0]}


# ─── ISP: Protocolos pequeños ──────────────────────────────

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


# ─── Implementaciones ──────────────────────────────────────

class RepositorioResenas:
    """Implementación completa que satisface todos los protocolos."""

    def crear(self, datos: dict) -> dict:
        return crear_resena(**datos)

    def obtener_por_id(self, id: int) -> dict | None:
        try:
            return obtener_resena(id)
        except HTTPException:
            return None

    def listar_todos(self) -> list[dict]:
        with conexion() as cursor:
            cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas")
            return [
                {"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]}
                for r in cursor.fetchall()
            ]

    def actualizar(self, id: int, datos: dict) -> dict | None:
        with conexion() as cursor:
            campos = ", ".join(f"{k} = %s" for k in datos)
            valores = list(datos.values()) + [id]
            cursor.execute(f"UPDATE resenas SET {campos} WHERE id = %s RETURNING id, usuario_id, producto_id, texto, puntuacion", valores)
            row = cursor.fetchone()
            if not row:
                return None
            return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}

    def eliminar(self, id: int) -> bool:
        try:
            eliminar_resena(id)
            return True
        except HTTPException:
            return False

    def buscar(self, filtros: dict) -> list[dict]:
        with conexion() as cursor:
            condiciones = " AND ".join(f"{k} = %s" for k in filtros)
            valores = list(filtros.values())
            cursor.execute(f"SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE {condiciones}", valores)
            return [
                {"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]}
                for r in cursor.fetchall()
            ]

    def paginar(self, pagina: int, por_pagina: int) -> dict:
        offset = (pagina - 1) * por_pagina
        with conexion() as cursor:
            cursor.execute("SELECT count(*) FROM resenas")
            total = cursor.fetchone()[0]
            cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas ORDER BY id OFFSET %s LIMIT %s", (offset, por_pagina))
            items = [
                {"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]}
                for r in cursor.fetchall()
            ]
            return {"items": items, "total": total, "pagina": pagina, "por_pagina": por_pagina, "paginas": (total + por_pagina - 1) // por_pagina}

    def exportar_csv(self) -> str:
        import csv, io
        resenas = self.listar_todos()
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "usuario_id", "producto_id", "texto", "puntuacion"])
        writer.writeheader()
        writer.writerows(resenas)
        return output.getvalue()

    def importar_csv(self, contenido: str) -> int:
        import csv, io
        reader = csv.DictReader(io.StringIO(contenido))
        count = 0
        for row in reader:
            self.crear({
                "usuario_id": int(row["usuario_id"]),
                "producto_id": int(row["producto_id"]),
                "texto": row["texto"],
                "puntuacion": int(row["puntuacion"]),
            })
            count += 1
        return count

    def archivar(self, id: int) -> bool:
        with conexion() as cursor:
            cursor.execute("UPDATE resenas SET archivada = TRUE WHERE id = %s", (id,))
            return cursor.rowcount > 0

    def obtener_historial(self, id: int) -> list[dict]:
        with conexion() as cursor:
            cursor.execute(
                "SELECT id, resena_id, sentimiento, aspectos, resumen, fecha FROM analisis WHERE resena_id = %s ORDER BY fecha",
                (id,)
            )
            return [
                {"id": r[0], "resena_id": r[1], "sentimiento": r[2], "aspectos": r[3], "resumen": r[4], "fecha": r[5]}
                for r in cursor.fetchall()
            ]


class RepositorioResenasSoloLectura:
    """Solo lectura — implementa Readable y Exportable sin NotImplementedError."""

    def obtener_por_id(self, id: int) -> dict | None:
        try:
            return obtener_resena(id)
        except HTTPException:
            return None

    def listar_todos(self) -> list[dict]:
        with conexion() as cursor:
            cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas")
            return [
                {"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]}
                for r in cursor.fetchall()
            ]

    def buscar(self, filtros: dict) -> list[dict]:
        with conexion() as cursor:
            condiciones = " AND ".join(f"{k} = %s" for k in filtros)
            valores = list(filtros.values())
            cursor.execute(f"SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE {condiciones}", valores)
            return [
                {"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]}
                for r in cursor.fetchall()
            ]

    def paginar(self, pagina: int, por_pagina: int) -> dict:
        offset = (pagina - 1) * por_pagina
        with conexion() as cursor:
            cursor.execute("SELECT count(*) FROM resenas")
            total = cursor.fetchone()[0]
            cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas ORDER BY id OFFSET %s LIMIT %s", (offset, por_pagina))
            items = [
                {"id": r[0], "usuario_id": r[1], "producto_id": r[2], "texto": r[3], "puntuacion": r[4]}
                for r in cursor.fetchall()
            ]
            return {"items": items, "total": total, "pagina": pagina, "por_pagina": por_pagina, "paginas": (total + por_pagina - 1) // por_pagina}

    def exportar_csv(self) -> str:
        import csv, io
        resenas = self.listar_todos()
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "usuario_id", "producto_id", "texto", "puntuacion"])
        writer.writeheader()
        writer.writerows(resenas)
        return output.getvalue()


# ─── Servicios que usan protocolos específicos ─────────────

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
