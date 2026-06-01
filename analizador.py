"""
Partes 3 (SRP) y 7 (DIP) — analizador de reseñas.

SRP: cada clase tiene una única responsabilidad.
DIP: AnalizadorResenas depende de abstracciones, no de implementaciones concretas.
"""

import json
import logging
import smtplib
from abc import ABC, abstractmethod
from datetime import datetime

import psycopg2
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from repositorio import conexion_db


# ──────────────────────────────────────────────────────────────
# Parte 7 — DIP: interfaces abstractas
# ──────────────────────────────────────────────────────────────

class ClienteLLM(ABC):
    @abstractmethod
    def analizar_texto(self, texto: str) -> dict: ...


class RepositorioAnalisis(ABC):
    @abstractmethod
    def guardar(self, resena_id: int, analisis: dict) -> None: ...


class ServicioAlertas(ABC):
    @abstractmethod
    def enviar_alerta(self, mensaje: str) -> None: ...


class Auditor(ABC):
    @abstractmethod
    def registrar(self, evento: str, datos: dict) -> None: ...


# ──────────────────────────────────────────────────────────────
# Parte 3 — SRP: una clase, una responsabilidad
# ──────────────────────────────────────────────────────────────

class ValidadorTexto:
    def validar(self, texto: str) -> None:
        if len(texto.strip()) < 10:
            raise ValueError("La reseña es demasiado corta")


# ──────────────────────────────────────────────────────────────
# Implementaciones de producción
# ──────────────────────────────────────────────────────────────

class ClienteOpenAI(ClienteLLM):
    def __init__(self, model: str = "gpt-4o-mini"):
        self._llm = ChatOpenAI(model=model, temperature=0)

    def analizar_texto(self, texto: str) -> dict:
        respuesta = self._llm.invoke([HumanMessage(content=f"""
        Analiza esta reseña de producto y devuelve un JSON con:
        - sentimiento: positivo/negativo/neutro
        - aspectos: lista de aspectos mencionados (precio, calidad, envío, etc.)
        - resumen: una frase

        Reseña: {texto}
        """)])
        try:
            return json.loads(respuesta.content)
        except json.JSONDecodeError:
            return {"sentimiento": "neutro", "aspectos": [], "resumen": texto[:50]}


class RepositorioAnalisisPostgres(RepositorioAnalisis):
    def guardar(self, resena_id: int, analisis: dict) -> None:
        with conexion_db() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO analisis (resena_id, sentimiento, aspectos, resumen, fecha) VALUES (%s, %s, %s, %s, %s)",
                (resena_id, analisis["sentimiento"], json.dumps(analisis["aspectos"]), analisis["resumen"], datetime.now()),
            )


class AlertaEmail(ServicioAlertas):
    def __init__(self, host: str, port: int, user: str, password: str, dest: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.dest = dest

    def enviar_alerta(self, mensaje: str) -> None:
        with smtplib.SMTP(self.host, self.port) as smtp:
            smtp.starttls()
            smtp.login(self.user, self.password)
            smtp.sendmail(self.user, self.dest, mensaje)


class AuditorLogger(Auditor):
    def registrar(self, evento: str, datos: dict) -> None:
        logging.info(json.dumps({"evento": evento, **datos, "timestamp": datetime.now().isoformat()}))


# ──────────────────────────────────────────────────────────────
# Parte 7 — Implementaciones para tests (sin API key ni SMTP)
# ──────────────────────────────────────────────────────────────

class ClienteMock(ClienteLLM):
    def __init__(self, respuesta: dict):
        self._respuesta = respuesta

    def analizar_texto(self, texto: str) -> dict:
        return self._respuesta


class RepositorioMemoria(RepositorioAnalisis):
    def __init__(self):
        self.guardados: list[dict] = []

    def guardar(self, resena_id: int, analisis: dict) -> None:
        self.guardados.append({"resena_id": resena_id, **analisis})


class AlertaConsola(ServicioAlertas):
    def __init__(self):
        self.alertas_enviadas: list[str] = []

    def enviar_alerta(self, mensaje: str) -> None:
        self.alertas_enviadas.append(mensaje)
        print(f"[ALERTA] {mensaje}")


class AuditorConsola(Auditor):
    def registrar(self, evento: str, datos: dict) -> None:
        print(f"[AUDIT] {evento}: {datos}")


# ──────────────────────────────────────────────────────────────
# Parte 3 — SRP: orquestador de máximo 10 líneas
# ──────────────────────────────────────────────────────────────

class AnalizadorResenas:
    def __init__(self, validador: ValidadorTexto, llm: ClienteLLM,
                 repo: RepositorioAnalisis, alertas: ServicioAlertas, auditor: Auditor):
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
        self.auditor.registrar("resena_analizada", {"resena_id": resena_id, "sentimiento": analisis["sentimiento"]})
        return {**analisis, "resena_id": resena_id}
