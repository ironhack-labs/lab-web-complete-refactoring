import psycopg2
from fastapi import HTTPException

DATABASE_URL = "postgresql://user:pass@localhost/resenas"

def crear_resena(usuario_id: int, producto_id: int, texto: str, puntuacion: int) -> dict:
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO resenas (usuario_id, producto_id, texto, puntuacion) VALUES (%s, %s, %s, %s) RETURNING id",
            (usuario_id, producto_id, texto, puntuacion)
        )
        id_nuevo = cursor.fetchone()[0]
        conn.commit()
        return {"id": id_nuevo}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, f"Error al crear reseña: {e}")
    finally:
        conn.close()

def obtener_resena(id: int) -> dict:
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, usuario_id, producto_id, texto, puntuacion FROM resenas WHERE id = %s", (id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(404, f"Reseña {id} no encontrada")
        return {"id": row[0], "usuario_id": row[1], "producto_id": row[2], "texto": row[3], "puntuacion": row[4]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Error al obtener reseña: {e}")
    finally:
        conn.close()

def eliminar_resena(id: int) -> bool:
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM resenas WHERE id = %s RETURNING id", (id,))
        if not cursor.fetchone():
            raise HTTPException(404, f"Reseña {id} no encontrada")
        conn.commit()
        return True
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, f"Error al eliminar reseña: {e}")
    finally:
        conn.close()

def crear_usuario(nombre: str, email: str) -> dict:
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO usuarios (nombre, email) VALUES (%s, %s) RETURNING id",
            (nombre, email)
        )
        id_nuevo = cursor.fetchone()[0]
        conn.commit()
        return {"id": id_nuevo}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, f"Error al crear usuario: {e}")
    finally:
        conn.close()

def obtener_usuario(id: int) -> dict:
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, nombre, email FROM usuarios WHERE id = %s", (id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(404, f"Usuario {id} no encontrado")
        return {"id": row[0], "nombre": row[1], "email": row[2]}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Error al obtener usuario: {e}")
    finally:
        conn.close()

def crear_producto(nombre: str, categoria: str) -> dict:
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO productos (nombre, categoria) VALUES (%s, %s) RETURNING id",
            (nombre, categoria)
        )
        id_nuevo = cursor.fetchone()[0]
        conn.commit()
        return {"id": id_nuevo}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, f"Error al crear producto: {e}")
    finally:
        conn.close()
