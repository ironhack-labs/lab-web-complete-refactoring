import re
from typing import Dict, Any


def limpiar_resena(texto: str, config: Dict[str, Any]) -> Dict[str, Any]:
    texto_original = texto

    # 1. Trim y normalizar espacios
    texto = texto.strip()
    texto = re.sub(r"\s+", " ", texto)

    # 2. Opciones de transformación
    if config.get("lowercase", True):
        texto = texto.lower()

    if config.get("strip_special", True):
        texto = re.sub(r"[^a-záéíóúüñA-ZÁÉÍÓÚÜÑ0-9\s\.,!\?]", "", texto)

    # 3. Truncado
    max_length = config.get("max_length", 1000)
    if len(texto) > max_length:
        texto = texto[:max_length]

    palabras = texto.split()

    stats = {
        "longitud": len(texto),
        "palabras": len(palabras),
        "tiene_numeros": any(c.isdigit() for c in texto),
    }

    valido = stats["longitud"] > 0 and stats["palabras"] >= config.get("min_palabras", 3)

    return {
        "original": texto_original,
        "procesado": texto,
        "stats": stats,
        "valido": valido,
    }
