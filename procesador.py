import re

# 1. [x] Reescribe `limpiar_resena` eliminando el `reduce` y las lambdas encadenadas
# 2. [x] Elimina las estadísticas que nadie usa (`ratio_espacios`, `densidad_lexica`)
# 3. [x] El resultado debe ser legible sin comentarios

def limpiar_resena(texto: str, config: dict) -> dict:

    procesado = texto.strip().lower() if config.get("lowercase", True) else texto.strip()

    procesado = re.sub(r'\s+', ' ', procesado)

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
