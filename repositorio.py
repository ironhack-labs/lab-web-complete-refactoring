# PARTE 2 — DRY: Don't Repeat Yourself
#
# ANTES: el bloque conn/cursor/try/finally se copia 6 veces.
# Cada copia es una bomba de tiempo: si falla la conexión,
# hay que arreglar 6 sitios. Si cambia el driver, igual.
#
# SOLUCIÓN: contextmanager que encapsula el ciclo de vida
# de la conexión. Las funciones solo escriben SQL.
# ============================================================

import psycopg2
from contextlib import contextmanager
from fastapi import HTTPException

DATABASE_URL = "postgresql://user:pass@localhost/resenas"


# ── ABSTRACCIÓN 1: ciclo de vida de la conexión ──────────────
# @contextmanager convierte este generador en un bloque "with".
# El yield entrega el cursor; el finally garantiza el cierre.
#
# Patrón: "Resource Acquisition Is Initialization" (RAII).
# La conexión se abre al entrar al bloque y se cierra al salir,
# sin importar si hubo excepción.
@contextmanager
def db_cursor():
    """
    Abre conexión, entrega cursor, hace commit si todo va bien,
    rollback si hay excepción, y cierra siempre.

    DRY en acción: este es el ÚNICO lugar donde vive este patrón.
    """
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    try:
        yield cursor           # ← aquí se ejecuta el bloque "with"
        conn.commit()          # solo si no hubo excepción
    except HTTPException:
        conn.rollback()
        raise                  # re-lanzamos las HTTPException tal cual
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))  # cualquier otro error → 500
    finally:
        conn.close()           # SIEMPRE se cierra, pase lo que pase


# ── ABSTRACCIÓN 2: buscar por id o lanzar 404 ────────────────
# Este patrón (SELECT por PK → fetchone → 404 si None) se repite
# en obtener_resena, obtener_usuario, etc.
# Lo extraemos a una función que recibe la tabla y los campos.
def _fetchone_or_404(cursor, sql: str, params: tuple, mensaje_404: str) -> tuple:
    """
    Ejecuta una SELECT y devuelve la fila, o lanza 404.

    Recibe el cursor del bloque with para no abrir otra conexión.
    """
    cursor.execute(sql, params)
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, mensaje_404)
    return row


# ── FUNCIONES DE RESEÑAS ─────────────────────────────────────
# Ahora cada función es SOLO la SQL. La gestión de conexiones
# está delegada al context manager de arriba.

def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    with db_cursor() as cursor:
        cursor.execute(
            "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
            (usuario_id, producto_id, texto, puntuacion),
        )
        return {"id": cursor.fetchone()[0]}


def obtener_resena(id: int) -> dict:
    with db_cursor() as cursor:
        row = _fetchone_or_404(
            cursor,
            "SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s",
            (id,),
            f"Reseña {id} no encontrada",
        )
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2],
                "texto": row[3], "puntuacion": row[4]}


def eliminar_resena(id: int) -> bool:
    with db_cursor() as cursor:
        cursor.execute("DELETE FROM resenas WHERE id = %s RETURNING id", (id,))
        if not cursor.fetchone():
            raise HTTPException(404, f"Reseña {id} no encontrada")
        return True


# ── FUNCIONES DE USUARIOS ────────────────────────────────────

def crear_usuario(nombre: str, email: str) -> dict:
    with db_cursor() as cursor:
        cursor.execute(
            "INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id",
            (nombre, email),
        )
        return {"id": cursor.fetchone()[0]}


def obtener_usuario(id: int) -> dict:
    with db_cursor() as cursor:
        row = _fetchone_or_404(
            cursor,
            "SELECT id, nombre, email FROM usuarios WHERE id = %s",
            (id,),
            f"Usuario {id} no encontrado",
        )
        return {"id": row[0], "nombre": row[1], "email": row[2]}


# ── FUNCIONES DE PRODUCTOS ───────────────────────────────────

def crear_producto(nombre: str, categoria: str) -> dict:
    with db_cursor() as cursor:
        cursor.execute(
            "INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id",
            (nombre, categoria),
        )
        return {"id": cursor.fetchone()[0]}


# ── DEMOSTRACIÓN: añadir un nuevo recurso (BONUS) ────────────
# Para añadir "categorías" solo necesitas escribir la SQL.
# El patrón DRY hace que todo lo demás sea gratis.

def crear_categoria(nombre: str, descripcion: str) -> dict:
    with db_cursor() as cursor:
        cursor.execute(
            "INSERT INTO categorias (nombre, descripcion) VALUES (%s, %s) RETURNING id",
            (nombre, descripcion),
        )
        return {"id": cursor.fetchone()[0]}
    
# PARTE 6 — ISP: Interface Segregation Principle
#
# ANTES: una interfaz de 11 métodos que obliga a implementar
#        cosas que no tienen sentido para todos los casos.
#
# SOLUCIÓN: Protocol (duck typing estructural de Python 3.8+).
# No hay herencia. No hay NotImplementedError.
# El cliente declara solo lo que necesita.
#
# Protocol vs ABC:
#   ABC = herencia nominal ("soy un Almacenamiento")
#   Protocol = herencia estructural ("tengo estos métodos")
#   Para interfaces pequeñas y composición, Protocol es más flexible.
# ============================================================

from typing import Protocol, runtime_checkable


# ── INTERFACES PEQUEÑAS (ISP) ─────────────────────────────────

@runtime_checkable  # permite isinstance() si hace falta
class Readable(Protocol):
    """Puede leer y buscar reseñas."""
    def obtener_por_id(self, id: int) -> dict | None: ...
    def listar_todos(self) -> list[dict]: ...
    def buscar(self, filtros: dict) -> list[dict]: ...
    def paginar(self, pagina: int, por_pagina: int) -> dict: ...


class Writable(Protocol):
    """Puede crear, modificar y eliminar reseñas."""
    def crear(self, datos: dict) -> dict: ...
    def actualizar(self, id: int, datos: dict) -> dict | None: ...
    def eliminar(self, id: int) -> bool: ...


class Exportable(Protocol):
    """Puede exportar reseñas a CSV."""
    def exportar_csv(self) -> str: ...


class Importable(Protocol):
    """Puede importar reseñas desde CSV."""
    def importar_csv(self, contenido: str) -> int: ...


class Archivable(Protocol):
    """Puede archivar reseñas."""
    def archivar(self, id: int) -> bool: ...


class Auditable(Protocol):
    """Puede consultar el historial de cambios."""
    def obtener_historial(self, id: int) -> list[dict]: ...


# ── IMPLEMENTACIÓN SOLO LECTURA ───────────────────────────────
# Solo implementa Readable y Exportable.
# No tiene que implementar nada más. No hay NotImplementedError.
# ISP en acción: la clase hace exactamente lo que puede hacer.
class RepositorioResenasSoloLectura:
    """
    Repositorio de solo lectura para el panel público.

    ISP: implementa Readable + Exportable.
    No hereda de una interfaz monolítica.
    No tiene raise NotImplementedError en ningún método.
    """

    def obtener_por_id(self, id: int) -> dict | None:
        with db_cursor() as cursor:
            cursor.execute(
                "SELECT id, texto, puntuacion FROM resenas WHERE id = %s", (id,)
            )
            row = cursor.fetchone()
            return {"id": row[0], "texto": row[1], "puntuacion": row[2]} if row else None

    def listar_todos(self) -> list[dict]:
        with db_cursor() as cursor:
            cursor.execute("SELECT id, texto, puntuacion FROM resenas ORDER BY id")
            return [{"id": r[0], "texto": r[1], "puntuacion": r[2]}
                    for r in cursor.fetchall()]

    def buscar(self, filtros: dict) -> list[dict]:
        # Implementación simplificada para el lab
        sentimiento = filtros.get("sentimiento")
        with db_cursor() as cursor:
            if sentimiento:
                cursor.execute(
                    "SELECT id, texto, puntuacion FROM resenas "
                    "JOIN analisis ON resenas.id = analisis.resena_id "
                    "WHERE sentimiento = %s",
                    (sentimiento,),
                )
            else:
                cursor.execute("SELECT id, texto, puntuacion FROM resenas")
            return [{"id": r[0], "texto": r[1], "puntuacion": r[2]}
                    for r in cursor.fetchall()]

    def paginar(self, pagina: int, por_pagina: int) -> dict:
        offset = (pagina - 1) * por_pagina
        with db_cursor() as cursor:
            cursor.execute(
                "SELECT id, texto, puntuacion FROM resenas LIMIT %s OFFSET %s",
                (por_pagina, offset),
            )
            items = [{"id": r[0], "texto": r[1], "puntuacion": r[2]}
                     for r in cursor.fetchall()]
        return {"pagina": pagina, "por_pagina": por_pagina, "items": items}

    def exportar_csv(self) -> str:
        resenas = self.listar_todos()
        return ReporteCSV().generar(resenas)   # reutiliza OCP


# ── SERVICIOS QUE DEPENDEN DE INTERFACES PEQUEÑAS ────────────
# ISP en acción: cada servicio declara la interfaz mínima
# que necesita. No sabe nada de lo demás.

class ServicioExportacion:
    """
    Solo necesita saber exportar. No necesita crear ni paginar.
    Si mañana cambias el repositorio, mientras cumpla Exportable, funciona.
    """
    def __init__(self, repo: Exportable):
        self._repo = repo

    def exportar(self) -> str:
        return self._repo.exportar_csv()


class ServicioAuditoria:
    """
    Solo necesita el historial. No necesita saber paginar ni crear.
    """
    def __init__(self, repo: Auditable):
        self._repo = repo

    def historial_resena(self, id: int) -> list[dict]:
        return self._repo.obtener_historial(id)