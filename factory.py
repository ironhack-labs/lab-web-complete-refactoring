"""Bonus — factories que arman el `AnalizadorResenas` con sus dependencias.

Concentran el cableado (composition root) en un solo sitio: el resto del código
solo recibe un `AnalizadorResenas` ya construido y no sabe qué implementaciones
concretas lo componen.
"""

import os

from analizador import (
    AlertaConsola,
    AlertaEmail,
    AnalizadorResenas,
    AuditorConsola,
    AuditorLog,
    ClienteMock,
    ClienteOpenAI,
    RepositorioAnalisisPostgres,
    RepositorioMemoria,
    ValidadorTexto,
)


def crear_analizador_produccion() -> AnalizadorResenas:
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteOpenAI(),
        repo=RepositorioAnalisisPostgres(),
        alertas=AlertaEmail(password=os.getenv("SMTP_PASSWORD", "")),
        auditor=AuditorLog(),
    )


def crear_analizador_test(respuesta_llm: dict | None = None) -> AnalizadorResenas:
    respuesta = respuesta_llm or {
        "sentimiento": "positivo",
        "aspectos": ["calidad"],
        "resumen": "Reseña de prueba",
    }
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock(respuesta),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
