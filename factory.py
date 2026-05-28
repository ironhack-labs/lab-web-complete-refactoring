from analizador import AnalizadorResenas, ValidadorTexto, ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola
from analizador import ClienteLLM, RepositorioAnalisis, ServicioAlertas
import logging


class ClienteOpenAI(ClienteLLM):
    def __init__(self, *args, **kwargs):
        # Implementación real aquí (se puede intercambiar por ClienteClaude)
        pass

    def analizar_texto(self, texto: str) -> dict:
        raise NotImplementedError("ClienteOpenAI no implementado en este entorno")


class RepositorioAnalisisPostgres(RepositorioAnalisis):
    def __init__(self, dsn: str):
        self.dsn = dsn

    def guardar(self, resena_id: int, analisis: dict) -> None:
        # Implementación real: insertar en Postgres
        logging.debug("Guardar en Postgres (stub)")


class AlertaEmail(ServicioAlertas):
    def __init__(self, smtp_host: str, smtp_port: int, usuario: str, password: str):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.usuario = usuario
        self.password = password

    def enviar_alerta(self, mensaje: str) -> None:
        raise NotImplementedError("AlertaEmail requiere configuración en producción")


def crear_analizador_test(mock_response: dict = None) -> AnalizadorResenas:
    mock = ClienteMock(mock_response or {"sentimiento": "neutro", "aspectos": [], "resumen": ""})
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=mock,
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )


def crear_analizador_produccion() -> AnalizadorResenas:
    # Construye las dependencias de producción (stubs aquí)
    llm = ClienteOpenAI()
    repo = RepositorioAnalisisPostgres("postgresql://user:pass@localhost/resenas")
    alertas = AlertaEmail("smtp.example.com", 587, "noreply@example.com", "secret")
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=llm,
        repo=repo,
        alertas=alertas,
        auditor=AuditorConsola(),
    )
