from analizador import (
    AlertaConsola,
    AlertaEmail,
    AnalizadorResenas,
    AuditorConsola,
    AuditorLog,
    ClienteMock,
    ClienteOpenAI,
    RepositorioMemoria,
    RepositorioAnalisisPostgres,
    ValidadorTexto,
)


def crear_analizador_produccion() -> AnalizadorResenas:
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteOpenAI(),
        repo=RepositorioAnalisisPostgres(),
        alertas=AlertaEmail(),
        auditor=AuditorLog(),
    )


def crear_analizador_test() -> AnalizadorResenas:
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "neutro", "aspectos": [], "resumen": "test"}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
