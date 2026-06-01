import re

def limpiar_resena(texto: str, config: dict) -> dict:

    texto_procesado = texto.strip()
    texto_procesado = re.sub(r'\s+', ' ', texto_procesado)
    
    if config.get("lowercase", True):
        texto_procesado = texto_procesado.lower()
        
    if config.get("strip_special", True):
            texto_procesado = re.sub(r'[^a-záéíóúüñA-ZÁÉÍÓÚÜÑ0-9\s]', '', texto_procesado)
        
    max_len = config.get("max_length", 1000)
    if len(texto_procesado) > max_len:
        texto_procesado = texto_procesado[:max_len]

    palabras = texto_procesado.split()
    stats = {
        "longitud": len(texto_procesado),
        "palabras": len(palabras),
        "tiene_numeros": any(c.isdigit() for c in texto_procesado)
    }

    min_palabras = config.get("min_palabras", 3)
    valido = stats["longitud"] > 0 and stats["palabras"] >= min_palabras

    return {
        "original": texto,
        "procesado": texto_procesado,
        "stats": stats,
        "valido": valido,
    }