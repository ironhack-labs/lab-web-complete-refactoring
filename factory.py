"""
Bonus — factory.py: crea el analizador con sus dependencias correctas.

DIP en acción: el llamador solo conoce AnalizadorResenas,
no las implementaciones concretas de cada dependencia.
"""

import os
from analizador import (
    AnalizadorResenas, ValidadorTexto,
    ClienteOpenAI, RepositorioAnalisisPostgres, AlertaEmail, AuditorLogger,
    ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola,
)


def crear_analizador_produccion() -> AnalizadorResenas:
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteOpenAI(model="gpt-4o-mini"),
        repo=RepositorioAnalisisPostgres(),
        alertas=AlertaEmail(
            host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
            port=int(os.getenv("SMTP_PORT", "587")),
            user=os.getenv("EMAIL_FROM", "sistema@tienda.com"),
            password=os.getenv("EMAIL_PASSWORD", ""),
            dest=os.getenv("EMAIL_ADMIN", "admin@tienda.com"),
        ),
        auditor=AuditorLogger(),
    )


def crear_analizador_test(respuesta_llm: dict | None = None) -> AnalizadorResenas:
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock(respuesta_llm or {"sentimiento": "neutro", "aspectos": [], "resumen": "ok"}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
