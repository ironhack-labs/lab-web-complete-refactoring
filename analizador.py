"""Partes 3 (SRP) y 7 (DIP) — análisis de reseñas.

Parte 3 — SRP
-------------
El `AnalizadorResenas` original hacía cinco cosas en un solo método: validar,
llamar al LLM, guardar en BD, alertar por email y auditar en el log. Cada
responsabilidad se ha extraído a su propia clase:

    ValidadorTexto · ClienteLLM · RepositorioAnalisis · ServicioAlertas · AuditorEventos

`AnalizadorResenas.analizar` solo orquesta (menos de 10 líneas).

Parte 7 — DIP
-------------
El analizador depende de abstracciones (`ClienteLLM`, `RepositorioAnalisis`,
`ServicioAlertas`, `AuditorEventos`), no de implementaciones concretas. Las
dependencias se inyectan en el constructor, de modo que:

- En producción se usan `ClienteOpenAI`, `RepositorioAnalisisPostgres`,
  `AlertaEmail`, `AuditorLog`.
- En tests se usan `ClienteMock`, `RepositorioMemoria`, `AlertaConsola`,
  `AuditorConsola` — sin API key ni servidor SMTP.
- Cambiar de OpenAI a Claude es solo crear `ClienteClaude` y pasarlo al
  constructor.

Los SDK externos (langchain, psycopg2, smtplib) se importan de forma perezosa
dentro de las implementaciones de producción para que los mocks funcionen sin
instalarlos.
"""

import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime


# --------------------------------------------------------------------------- #
# Responsabilidades como abstracciones (SRP + DIP)
# --------------------------------------------------------------------------- #
class ValidadorTexto:
    def __init__(self, min_longitud: int = 10):
        self.min_longitud = min_longitud

    def validar(self, texto: str) -> None:
        if len(texto.strip()) < self.min_longitud:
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


class AuditorEventos(ABC):
    @abstractmethod
    def registrar(self, evento: dict) -> None: ...


# --------------------------------------------------------------------------- #
# Implementaciones de PRODUCCIÓN
# --------------------------------------------------------------------------- #
_PROMPT = """
Analiza esta reseña de producto y devuelve un JSON con:
- sentimiento: positivo/negativo/neutro
- aspectos: lista de aspectos mencionados (precio, calidad, envío, etc.)
- resumen: una frase

Reseña: {texto}
"""


class ClienteOpenAI(ClienteLLM):
    def __init__(self, model: str = "gpt-4o-mini"):
        from langchain_openai import ChatOpenAI

        self.llm = ChatOpenAI(model=model, temperature=0)

    def analizar_texto(self, texto: str) -> dict:
        from langchain_core.messages import HumanMessage

        respuesta = self.llm.invoke([HumanMessage(content=_PROMPT.format(texto=texto))])
        try:
            return json.loads(respuesta.content)
        except json.JSONDecodeError:
            return {"sentimiento": "neutro", "aspectos": [], "resumen": texto[:50]}


class RepositorioAnalisisPostgres(RepositorioAnalisis):
    DATABASE_URL = "postgresql://user:pass@localhost/resenas"

    def guardar(self, resena_id: int, analisis: dict) -> None:
        import psycopg2

        conn = psycopg2.connect(self.DATABASE_URL)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO analisis (resena_id, sentimiento, aspectos, resumen, fecha) "
                "VALUES (%s, %s, %s, %s, %s)",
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
            conn.close()


class AlertaEmail(ServicioAlertas):
    SMTP_HOST = "smtp.gmail.com"
    SMTP_PORT = 587
    EMAIL_FROM = "sistema@tienda.com"
    EMAIL_ADMIN = "admin@tienda.com"

    def __init__(self, password: str):
        self.password = password

    def enviar_alerta(self, mensaje: str) -> None:
        import smtplib

        with smtplib.SMTP(self.SMTP_HOST, self.SMTP_PORT) as smtp:
            smtp.starttls()
            smtp.login(self.EMAIL_FROM, self.password)
            smtp.sendmail(self.EMAIL_FROM, self.EMAIL_ADMIN, mensaje)


class AuditorLog(AuditorEventos):
    def registrar(self, evento: dict) -> None:
        logging.info(json.dumps(evento))


# --------------------------------------------------------------------------- #
# Implementaciones para TESTS (sin dependencias externas)
# --------------------------------------------------------------------------- #
class ClienteMock(ClienteLLM):
    def __init__(self, respuesta: dict):
        self.respuesta = respuesta

    def analizar_texto(self, texto: str) -> dict:
        return self.respuesta


class RepositorioMemoria(RepositorioAnalisis):
    def __init__(self):
        self.guardados: list[dict] = []

    def guardar(self, resena_id: int, analisis: dict) -> None:
        self.guardados.append({"resena_id": resena_id, **analisis})


class AlertaConsola(ServicioAlertas):
    def enviar_alerta(self, mensaje: str) -> None:
        print(f"[ALERTA] {mensaje}")


class AuditorConsola(AuditorEventos):
    def registrar(self, evento: dict) -> None:
        print(f"[AUDIT] {json.dumps(evento)}")


# --------------------------------------------------------------------------- #
# Orquestador — solo coordina las responsabilidades inyectadas
# --------------------------------------------------------------------------- #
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
            self.alertas.enviar_alerta(f"Reseña negativa #{resena_id}: {texto[:200]}")
        self.auditor.registrar({
            "evento": "resena_analizada",
            "resena_id": resena_id,
            "sentimiento": analisis["sentimiento"],
            "timestamp": datetime.now().isoformat(),
        })
        return {**analisis, "resena_id": resena_id}
