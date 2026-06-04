from analizador import (
    AnalizadorResenas, ValidadorLongitud, ClienteOpenAI, 
    RepositorioAnalisisPostgres, AlertaEmail, AuditorLogger
)

# Importamos los mocks que ya habías creado en tests.py o los creamos aquí.
# Para simplificar, creamos unas versiones minimalistas de prueba.
from tests import (
    ValidadorMock, ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola
)

def crear_analizador_produccion() -> AnalizadorResenas:
    """
    Instancia el analizador con las dependencias reales (Base de datos, OpenAI, Email).
    Útil cuando la aplicación se despliega.
    """
    return AnalizadorResenas(
        validador=ValidadorLongitud(),
        llm=ClienteOpenAI(),
        repo=RepositorioAnalisisPostgres(),
        alertas=AlertaEmail(),
        auditor=AuditorLogger()
    )

def crear_analizador_test() -> AnalizadorResenas:
    """
    Instancia el analizador con dependencias simuladas (Mocks).
    Útil para desarrollo local y evitar gastos de API / Base de datos.
    """
    respuesta_mock = {"sentimiento": "positivo", "aspectos": ["precio"], "resumen": "Es barato"}
    return AnalizadorResenas(
        validador=ValidadorMock(),
        llm=ClienteMock(respuesta_mock),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola()
    )