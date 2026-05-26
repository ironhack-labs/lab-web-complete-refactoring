import json
import logging
import smtplib
from abc import ABC, abstractmethod
from datetime import datetime


# --- Interfaces abstractas (DIP — Parte 7) ---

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


# --- Validador (SRP — Parte 3) ---

class ValidadorTexto:
    def validar(self, texto: str) -> None:
        if len(texto.strip()) < 10:
            raise ValueError("La reseña es demasiado corta")


# --- Implementaciones de producción ---

class ClienteOpenAI(ClienteLLM):
    def __init__(self):
        from langchain_openai import ChatOpenAI
        self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    def analizar_texto(self, texto: str) -> dict:
        from langchain_core.messages import HumanMessage
        respuesta = self.llm.invoke([HumanMessage(content=f"""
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
    DATABASE_URL = "postgresql://user:pass@localhost/resenas"

    def guardar(self, resena_id: int, analisis: dict) -> None:
        import psycopg2
        conn = psycopg2.connect(self.DATABASE_URL)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO analisis (resena_id, sentimiento, aspectos, resumen, fecha) VALUES (%s, %s, %s, %s, %s)",
            (resena_id, analisis["sentimiento"], json.dumps(analisis["aspectos"]), analisis["resumen"], datetime.now())
        )
        conn.commit()
        conn.close()


class AlertaEmail(ServicioAlertas):
    SMTP_HOST = "smtp.gmail.com"
    SMTP_PORT = 587
    EMAIL_FROM = "sistema@tienda.com"
    EMAIL_ADMIN = "admin@tienda.com"

    def enviar_alerta(self, mensaje: str) -> None:
        with smtplib.SMTP(self.SMTP_HOST, self.SMTP_PORT) as smtp:
            smtp.starttls()
            smtp.login(self.EMAIL_FROM, "password123")
            smtp.sendmail(self.EMAIL_FROM, self.EMAIL_ADMIN, mensaje)


class AuditorLogger(AuditorEventos):
    def registrar(self, evento: dict) -> None:
        logging.info(json.dumps(evento))


# --- Implementaciones para tests (mock) ---

class ClienteMock(ClienteLLM):
    def __init__(self, respuesta: dict):
        self.respuesta = respuesta

    def analizar_texto(self, texto: str) -> dict:
        return self.respuesta


class RepositorioMemoria(RepositorioAnalisis):
    def __init__(self):
        self.registros = []

    def guardar(self, resena_id: int, analisis: dict) -> None:
        self.registros.append({"resena_id": resena_id, **analisis})


class AlertaConsola(ServicioAlertas):
    def enviar_alerta(self, mensaje: str) -> None:
        print(f"ALERTA: {mensaje}")


class AuditorConsola(AuditorEventos):
    def registrar(self, evento: dict) -> None:
        print(json.dumps(evento))


# --- Orquestador (SRP + DIP) ---

class AnalizadorResenas:
    def __init__(self, validador: ValidadorTexto, llm: ClienteLLM, repo: RepositorioAnalisis,
                 alertas: ServicioAlertas, auditor: AuditorEventos):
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
        self.auditor.registrar({"evento": "resena_analizada", "resena_id": resena_id,
                                "sentimiento": analisis["sentimiento"], "timestamp": datetime.now().isoformat()})
        return {**analisis, "resena_id": resena_id}
