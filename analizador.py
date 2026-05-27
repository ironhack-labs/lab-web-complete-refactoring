# analizador.py
import json
import logging
import smtplib
import psycopg2
from abc import ABC, abstractmethod
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage


# ── Interfaces abstractas (DIP) ───────────────────────────────────────────────

class ClienteLLMBase(ABC):
    @abstractmethod
    def analizar_texto(self, texto: str) -> dict: ...

class RepositorioAnalisisBase(ABC):
    @abstractmethod
    def guardar(self, resena_id: int, analisis: dict) -> None: ...

class ServicioAlertasBase(ABC):
    @abstractmethod
    def enviar_alerta(self, mensaje: str) -> None: ...

class AuditorBase(ABC):
    @abstractmethod
    def registrar(self, resena_id: int, sentimiento: str) -> None: ...


# ── Implementaciones de producción ───────────────────────────────────────────

class ClienteOpenAI(ClienteLLMBase):
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    def analizar_texto(self, texto: str) -> dict:
        respuesta = self.llm.invoke([HumanMessage(content=f"""
        Analiza esta reseña y devuelve JSON con:
        - sentimiento: positivo/negativo/neutro
        - aspectos: lista de aspectos mencionados
        - resumen: una frase

        Reseña: {texto}
        """)])
        try:
            return json.loads(respuesta.content)
        except json.JSONDecodeError:
            return {"sentimiento": "neutro", "aspectos": [], "resumen": texto[:50]}


class RepositorioAnalisisPostgres(RepositorioAnalisisBase):
    DATABASE_URL = "postgresql://user:pass@localhost/resenas"

    def guardar(self, resena_id: int, analisis: dict) -> None:
        conn = psycopg2.connect(self.DATABASE_URL)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO analisis (resena_id, sentimiento, aspectos, resumen, fecha) VALUES (%s, %s, %s, %s, %s)",
            (resena_id, analisis["sentimiento"], json.dumps(analisis["aspectos"]), analisis["resumen"], datetime.now())
        )
        conn.commit()
        conn.close()


class AlertaEmail(ServicioAlertasBase):
    SMTP_HOST = "smtp.gmail.com"
    SMTP_PORT = 587
    EMAIL_FROM = "sistema@tienda.com"
    EMAIL_ADMIN = "admin@tienda.com"

    def enviar_alerta(self, mensaje: str) -> None:
        with smtplib.SMTP(self.SMTP_HOST, self.SMTP_PORT) as smtp:
            smtp.starttls()
            smtp.login(self.EMAIL_FROM, "password123")
            smtp.sendmail(self.EMAIL_FROM, self.EMAIL_ADMIN, mensaje)


class AuditorConsola(AuditorBase):
    def registrar(self, resena_id: int, sentimiento: str) -> None:
        logging.info(json.dumps({
            "evento": "resena_analizada",
            "resena_id": resena_id,
            "sentimiento": sentimiento,
            "timestamp": datetime.now().isoformat()
        }))


# ── Implementaciones mock para tests ─────────────────────────────────────────

class ClienteMock(ClienteLLMBase):
    def __init__(self, respuesta: dict):
        self.respuesta = respuesta

    def analizar_texto(self, texto: str) -> dict:
        return self.respuesta


class RepositorioMemoria(RepositorioAnalisisBase):
    def __init__(self):
        self.datos: list[dict] = []

    def guardar(self, resena_id: int, analisis: dict) -> None:
        self.datos.append({"resena_id": resena_id, **analisis})


class AlertaConsola(ServicioAlertasBase):
    def enviar_alerta(self, mensaje: str) -> None:
        print(f"[ALERTA] {mensaje}")


# ── Validador ─────────────────────────────────────────────────────────────────

class ValidadorTexto:
    def validar(self, texto: str) -> None:
        if len(texto.strip()) < 10:
            raise ValueError("La reseña es demasiado corta")


# ── Orquestador ───────────────────────────────────────────────────────────────

class AnalizadorResenas:
    def __init__(self, validador, llm, repo, alertas, auditor):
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
            self.alertas.enviar_alerta(f"Reseña negativa #{resena_id}:\n{texto[:200]}")
        self.auditor.registrar(resena_id, analisis["sentimiento"])
        return {**analisis, "resena_id": resena_id}