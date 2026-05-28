import re


ESPACIOS_REPETIDOS = re.compile(r"\s+")
CARACTERES_ESPECIALES = re.compile(r"[^a-zA-Z0-9áéíóúüñÁÉÍÓÚÜÑ\s]")


def limpiar_resena(texto: str, config: dict | None = None) -> dict:
    config = config or {}

    texto_procesado = texto.strip()
    texto_procesado = ESPACIOS_REPETIDOS.sub(" ", texto_procesado)

    if config.get("lowercase", True):
        texto_procesado = texto_procesado.lower()

    if config.get("strip_special", True):
        texto_procesado = CARACTERES_ESPECIALES.sub("", texto_procesado)
        texto_procesado = ESPACIOS_REPETIDOS.sub(" ", texto_procesado).strip()

    max_length = config.get("max_length", 1000)
    texto_procesado = texto_procesado[:max_length]

    palabras = texto_procesado.split()
    stats = {
        "longitud": len(texto_procesado),
        "palabras": len(palabras),
        "tiene_numeros": any(caracter.isdigit() for caracter in texto_procesado),
    }

    return {
        "original": texto,
        "procesado": texto_procesado,
        "stats": stats,
        "valido": stats["longitud"] > 0
        and stats["palabras"] >= config.get("min_palabras", 3),
    }
