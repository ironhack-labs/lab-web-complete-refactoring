# procesador.py
import re

def limpiar_resena(texto: str, config: dict) -> dict:
    resultado = texto.strip()
    resultado = re.sub(r'\s+', ' ', resultado)

    if config.get("lowercase", True):
        resultado = resultado.lower()

    if config.get("strip_special", True):
        resultado = re.sub(r'[^a-záéíóúüñA-ZÁÉÍÓÚÜÑ0-9\s.,!?]', '', resultado)
        resultado = re.sub(r'[.,!?]+', '', resultado).strip()

    max_length = config.get("max_length", 1000)
    if len(resultado) > max_length:
        resultado = resultado[:max_length]

    palabras = resultado.split()
    stats = {
        "longitud": len(resultado),
        "palabras": len(palabras),
        "tiene_numeros": any(c.isdigit() for c in resultado),
    }

    return {
        "original": texto,
        "procesado": resultado,
        "stats": stats,
        "valido": stats["longitud"] > 0 and stats["palabras"] >= config.get("min_palabras", 3),
    }