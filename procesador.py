import re


def limpiar_resena(texto: str, config: dict) -> dict:
    procesado = texto.strip()
    procesado = re.sub(r'\s+', ' ', procesado)

    if config.get("lowercase", True):
        procesado = procesado.lower()

    if config.get("strip_special", True):
        procesado = re.sub(r'[^a-záéíóúüñA-ZÁÉÍÓÚÜÑ0-9\s.,]', '', procesado)

    max_length = config.get("max_length", 1000)
    if len(procesado) > max_length:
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
