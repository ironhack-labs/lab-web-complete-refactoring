# PARTE 1 — KISS: Keep It Simple, Stupid
#
# ANTES: reduce() + lista de lambdas. "Elegante" pero opaco.
# El compilador lo ejecuta igual, pero tú tardas 3 min en leerlo.
#
# REGLA: si necesitas un comentario para explicar UNA línea,
#        la línea está mal escrita.
# ============================================================

import re


def limpiar_resena(texto: str, config: dict) -> dict:
    """
    Limpia y valida el texto de una reseña.

    KISS en acción: cada paso es una línea explícita.
    No hay magia, no hay lambdas, no hay reduce.
    Un junior lo entiende a la primera lectura.
    """

    # --- PASO 1: normalizar espacios ---
    # strip() quita los extremos, re.sub colapsa espacios internos.
    # Dos operaciones separadas = dos intenciones claras.
    texto = texto.strip()
    texto = re.sub(r'\s+', ' ', texto)

    # --- PASO 2: minúsculas (opcional según config) ---
    # Leer config.get() con default evita KeyError sin ser críptico.
    if config.get("lowercase", True):
        texto = texto.lower()

    # --- PASO 3: eliminar caracteres especiales (opcional) ---
    # El patrón permite letras con tilde, ñ, dígitos y puntuación básica.
    if config.get("strip_special", True):
        texto = re.sub(r'[^a-záéíóúüñA-ZÁÉÍÓÚÜÑ0-9\s.,]', '', texto)

    # --- PASO 4: truncar si excede el límite ---
    # [:n] es más legible que una lambda de truncado en un pipeline.
    max_length = config.get("max_length", 1000)
    texto = texto[:max_length]

    # --- STATS: solo las que se usan ---
    # YAGNI en acción: ratio_espacios y densidad_lexica se eliminan.
    # Si en el futuro se necesitan, se añaden. Ahora sobran.
    palabras = texto.split()
    stats = {
        "longitud": len(texto),
        "palabras": len(palabras),
        "tiene_numeros": any(c.isdigit() for c in texto),
    }

    # Devolvemos el original para auditoría, el procesado para uso,
    # stats para métricas, y valido como gate de calidad.
    return {
        "original": texto,         
        "procesado": texto,
        "stats": stats,
        "valido": stats["longitud"] > 0 and stats["palabras"] >= config.get("min_palabras", 3),
    }


# ===================
# TESTS DE LA PARTE 1 
# ===================
if __name__ == "__main__":
    config = {
        "lowercase": True,
        "strip_special": True,
        "max_length": 50,
        "min_palabras": 3,
    }

    # Test 1: limpieza básica — espacios, mayúsculas, especiales
    resultado = limpiar_resena("  Muy BUENO el producto!!!  ", config)
    assert resultado["procesado"] == "muy bueno el producto", \
        f"Test 1 falló: '{resultado['procesado']}'"
    print("✓ Test 1 pasado")

    # Test 2: texto demasiado corto → valido = False
    resultado = limpiar_resena("ok", config)
    assert resultado["valido"] == False, "Test 2 falló"
    print("✓ Test 2 pasado")

    # Test 3: truncado a max_length
    resultado = limpiar_resena("A" * 100, config)
    assert resultado["procesado"] == "a" * 50, \
        f"Test 3 falló: longitud {len(resultado['procesado'])}"
    print("✓ Test 3 pasado")

    print("\n✅ Todos los tests de la Parte 1 pasan.")