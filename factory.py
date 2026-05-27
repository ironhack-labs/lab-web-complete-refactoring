# SoC: la responsabilidad de CONSTRUIR el analizador con sus
# dependencias vive aquí, separada del analizador en sí.
#
# DIP en acción: el analizador no sabe qué dependencias tiene.
# El factory decide eso según el entorno (producción vs test).
#
# Ventaja clave: si mañana cambias OpenAI por Claude,
# solo tocas crear_analizador_produccion(). Nada más.
# ============================================================

from analizador import (
    AnalizadorResenas,
    ValidadorTexto,
    # Implementaciones de producción
    ClienteOpenAI,
    RepositorioAnalisisPostgres,
    AlertaEmail,
    AuditorLogger,
    # Implementaciones mock para tests
    ClienteMock,
    RepositorioMemoria,
    AlertaConsola,
    AuditorConsola,
)


def crear_analizador_produccion() -> AnalizadorResenas:
    """
    Construye el analizador con dependencias reales.

    Requiere:
    - API key de OpenAI en variable de entorno OPENAI_API_KEY
    - PostgreSQL corriendo con la BD configurada
    - Servidor SMTP accesible
    """
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteOpenAI(),
        repo=RepositorioAnalisisPostgres(),
        alertas=AlertaEmail(),
        auditor=AuditorLogger(),
    )


def crear_analizador_test(
    respuesta_llm: dict | None = None,
) -> AnalizadorResenas:
    """
    Construye el analizador con mocks.

    No necesita API key, BD ni SMTP.
    Perfecto para tests unitarios y desarrollo local.

    Args:
        respuesta_llm: respuesta fija que devolverá el mock del LLM.
                       Si no se pasa, usa un neutro por defecto.
    """
    respuesta_por_defecto = {
        "sentimiento": "neutro",
        "aspectos": [],
        "resumen": "respuesta de test",
    }

    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock(respuesta_llm or respuesta_por_defecto),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
