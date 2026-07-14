"""Parte 1 — KISS: preprocesador de texto de reseñas.

Se limpia el texto antes de analizarlo. La versión anterior usaba un pipeline
de lambdas encadenadas con `reduce`; aquí cada paso es una línea explícita y
se han eliminado las estadísticas que nadie consumía.
"""

import re


def limpiar_resena(texto: str, config: dict) -> dict:
    procesado = texto.strip()
    procesado = re.sub(r"\s+", " ", procesado)

    if config.get("lowercase", True):
        procesado = procesado.lower()

    if config.get("strip_special", True):
        procesado = re.sub(r"[^a-záéíóúüñA-ZÁÉÍÓÚÜÑ0-9\s]", "", procesado)

    max_length = config.get("max_length", 1000)
    procesado = procesado[:max_length]

    palabras = procesado.split()
    stats = {
        "longitud": len(procesado),
        "palabras": len(palabras),
        "tiene_numeros": any(c.isdigit() for c in procesado),
    }

    return {
        "original": texto,
        "procesado": procesado,
        "stats": stats,
        "valido": stats["longitud"] > 0 and stats["palabras"] >= config.get("min_palabras", 3),
    }
