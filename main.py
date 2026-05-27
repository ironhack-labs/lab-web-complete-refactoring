# BONUS: FastAPI con todos los endpoints
# Los endpoints son finos: no tienen lógica, solo coordinan.
# La lógica vive en los módulos correspondientes.
# ============================================================

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from procesador import limpiar_resena
from reportes import FORMATOS
from factory import crear_analizador_produccion, crear_analizador_test

app = FastAPI(title="Sistema de Reseñas — Refactorizado")


# ── MODELOS DE REQUEST ────────────────────────────────────────
class ResenaInput(BaseModel):
    usuario_id: int
    producto_id: int
    texto: str
    puntuacion: int


class AnalizarInput(BaseModel):
    resena_id: int
    texto: str


# ── ENDPOINTS ─────────────────────────────────────────────────

@app.post("/resenas/limpiar")
def endpoint_limpiar(texto: str, max_length: int = 500):
    """Limpia y valida el texto de una reseña."""
    config = {
        "lowercase": True,
        "strip_special": True,
        "max_length": max_length,
        "min_palabras": 3,
    }
    return limpiar_resena(texto, config)


@app.post("/resenas/analizar")
def endpoint_analizar(datos: AnalizarInput):
    """Analiza el sentimiento de una reseña (producción: requiere API key)."""
    analizador = crear_analizador_produccion()
    return analizador.analizar(datos.resena_id, datos.texto)


@app.get("/reportes")
def endpoint_reportes(formato: str = "json"):
    """
    Genera un reporte en el formato solicitado.

    OCP en acción: añadir un nuevo formato solo requiere
    añadirlo al dict FORMATOS. Este endpoint no cambia nunca.
    """
    if formato not in FORMATOS:
        raise HTTPException(
            400,
            f"Formato '{formato}' no soportado. "
            f"Formatos disponibles: {list(FORMATOS.keys())}",
        )

    # En producción, cargarías las reseñas de la BD.
    # Para el lab, datos de ejemplo.
    resenas_ejemplo = [
        {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
        {"id": 2, "producto": "Ratón Basic", "puntuacion": 2, "sentimiento": "negativo"},
    ]

    generador = FORMATOS[formato]()   # instancia la clase del formato
    return {"reporte": generador.generar(resenas_ejemplo), "formato": formato}