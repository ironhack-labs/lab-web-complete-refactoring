import json
import logging
import smtplib
from abc import ABC, abstractmethod
from datetime import datetime


class ValidadorTexto:
    def __init__(self, min_caracteres: int = 10):
        self.min_caracteres = min_caracteres

    def validar(self, texto: str) -> None:
        if len(texto.strip()) < self.min_caracteres:
            raise ValueError("La reseña es demasiado corta")


class ClienteLLM(ABC):
    @abstractmethod
    def analizar_texto(self, texto: str) -> dict: ...


class RepositorioAnalisis(ABC):
    @abstractmethod
    def guardar(self, resena_id: int, analisis: dict) -> None: ...


class ServicioAlertas(ABC):
    @abstractmethod
    def enviar_alerta(self, mensaje: str) -> None: ...


class ClienteOpenAI(ClienteLLM):
    def __init__(self, modelo: str = "gpt-4o-mini", temperatura: float = 0):
        from langchain_openai import ChatOpenAI

        self.llm = ChatOpenAI(model=modelo, temperature=temperatura)

    def analizar_texto(self, texto: str) -> dict:
        from langchain_core.messages import HumanMessage

        respuesta = self.llm.invoke([HumanMessage(content=self._prompt(texto))])

        try:
            return json.loads(respuesta.content)
        except json.JSONDecodeError:
            return self._analisis_neutro(texto)

    def _prompt(self, texto: str) -> str:
        return f"""
        Analiza esta reseña de producto y devuelve solo JSON con:
        - sentimiento: positivo/negativo/neutro
        - aspectos: lista de aspectos mencionados
        - resumen: una frase

        Reseña: {texto}
        """

    def _analisis_neutro(self, texto: str) -> dict:
        return {"sentimiento": "neutro", "aspectos": [], "resumen": texto[:50]}


class RepositorioAnalisisPostgres(RepositorioAnalisis):
    def __init__(self, database_url: str = "postgresql://user:pass@localhost/resenas"):
        self.database_url = database_url

    def guardar(self, resena_id: int, analisis: dict) -> None:
        import psycopg2

        conn = psycopg2.connect(self.database_url)
        cursor = conn.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO analisis
                (resena_id, sentimiento, aspectos, resumen, fecha)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    resena_id,
                    analisis["sentimiento"],
                    json.dumps(analisis["aspectos"]),
                    analisis["resumen"],
                    datetime.now(),
                ),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()


class AlertaEmail(ServicioAlertas):
    def __init__(
        self,
        smtp_host: str = "smtp.gmail.com",
        smtp_port: int = 587,
        email_from: str = "sistema@tienda.com",
        email_admin: str = "admin@tienda.com",
        password: str = "password123",
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.email_from = email_from
        self.email_admin = email_admin
        self.password = password

    def enviar_alerta(self, mensaje: str) -> None:
        with smtplib.SMTP(self.smtp_host, self.smtp_port) as smtp:
            smtp.starttls()
            smtp.login(self.email_from, self.password)
            smtp.sendmail(self.email_from, self.email_admin, mensaje)


class AuditorEventos:
    def registrar(self, resena_id: int, analisis: dict) -> None:
        logging.info(
            json.dumps(
                {
                    "evento": "resena_analizada",
                    "resena_id": resena_id,
                    "sentimiento": analisis["sentimiento"],
                    "timestamp": datetime.now().isoformat(),
                },
                ensure_ascii=False,
            )
        )


class ClienteMock(ClienteLLM):
    def __init__(self, respuesta: dict):
        self.respuesta = respuesta

    def analizar_texto(self, texto: str) -> dict:
        return dict(self.respuesta)


class RepositorioMemoria(RepositorioAnalisis):
    def __init__(self):
        self.analisis: list[dict] = []

    def guardar(self, resena_id: int, analisis: dict) -> None:
        self.analisis.append({"resena_id": resena_id, **analisis})


class AlertaConsola(ServicioAlertas):
    def __init__(self):
        self.mensajes: list[str] = []

    def enviar_alerta(self, mensaje: str) -> None:
        self.mensajes.append(mensaje)
        print(mensaje)


class AuditorConsola(AuditorEventos):
    pass


class AnalizadorResenas:
    def __init__(
        self,
        validador: ValidadorTexto,
        llm: ClienteLLM,
        repo: RepositorioAnalisis,
        alertas: ServicioAlertas,
        auditor: AuditorEventos,
    ):
        self.validador = validador
        self.llm = llm
        self.repo = repo
        self.alertas = alertas
        self.auditor = auditor

    def analizar(self, resena_id: int, texto: str) -> dict:
        self.validador.validar(texto)
        analisis = self.llm.analizar_texto(texto)
        self.repo.guardar(resena_id, analisis)
        if analisis["sentimiento"] == "negativo":
            self.alertas.enviar_alerta(self._mensaje_alerta(resena_id, texto))
        self.auditor.registrar(resena_id, analisis)
        return {**analisis, "resena_id": resena_id}

    def _mensaje_alerta(self, resena_id: int, texto: str) -> str:
        return f"Reseña negativa #{resena_id}:\n{texto[:200]}"
