import re


def limpiar_resena(texto: str, config: dict) -> dict:
    original = texto
    texto = texto.strip()
    texto = re.sub(r'\s+', ' ', texto)

    if config.get("lowercase", True):
        texto = texto.lower()

    if config.get("strip_special", True):
        texto = re.sub(r'[^a-záéíóúüñA-ZÁÉÍÓÚÜÑ0-9\s.,]', '', texto)

    max_length = config.get("max_length", 1000)
    if len(texto) > max_length:
        texto = texto[:max_length]

    palabras = texto.split()
    stats = {
        "longitud": len(texto),
        "palabras": len(palabras),
        "tiene_numeros": any(c.isdigit() for c in texto),
    }

    return {
        "original": original,
        "procesado": texto,
        "stats": stats,
        "valido": stats["longitud"] > 0 and stats["palabras"] >= config.get("min_palabras", 3),
    }
