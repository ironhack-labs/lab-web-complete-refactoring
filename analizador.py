# PARTE 3 — SRP: Single Responsibility Principle
#
# ANTES: una clase, 5 responsabilidades mezcladas.
# DESPUÉS: una clase por responsabilidad + orquestador.
#
# La prueba de fuego del SRP:
#   "¿Cuántas razones tiene esta clase para cambiar?"
#   Si la respuesta es > 1, está violando SRP.
# ============================================================

import json
import logging
import smtplib
import psycopg2
from datetime import datetime
from abc import ABC, abstractmethod

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage


# ── RESPONSABILIDAD 1: validar texto ─────────────────────────
# Solo sabe una cosa: si el texto es válido para analizar.
# Razón de cambio: las reglas de validación.
class ValidadorTexto:
    """Valida que un texto cumpla los requisitos mínimos para ser analizado."""

    def validar(self, texto: str) -> None:
        """Lanza ValueError si el texto no es válido."""
        if len(texto.strip()) < 10:
            raise ValueError("La reseña es demasiado corta (mínimo 10 caracteres)")


# ── RESPONSABILIDAD 2: llamar al LLM ─────────────────────────
# (Parte 7 — DIP: aquí definimos la INTERFAZ abstracta)
# La clase concreta está abajo. Aquí solo el contrato.
class ClienteLLM(ABC):
    """Contrato que debe cumplir cualquier proveedor de LLM."""

    @abstractmethod
    def analizar_texto(self, texto: str) -> dict:
        """
        Analiza el texto y devuelve un dict con:
        - sentimiento: positivo/negativo/neutro
        - aspectos: list[str]
        - resumen: str
        """
        ...


# Implementación de producción (depende de OpenAI)
class ClienteOpenAI(ClienteLLM):
    """Llama a GPT-4o-mini para analizar el sentimiento."""

    def __init__(self):
        # La dependencia concreta (OpenAI) está aislada en esta clase.
        # Si mañana pasamos a Claude, creamos ClienteClaude y listo.
        self._llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    def analizar_texto(self, texto: str) -> dict:
        respuesta = self._llm.invoke([HumanMessage(content=f"""
        Analiza esta reseña y devuelve JSON con:
        - sentimiento: positivo/negativo/neutro
        - aspectos: lista de aspectos (precio, calidad, envío...)
        - resumen: una frase

        Reseña: {texto}
        """)])
        try:
            return json.loads(respuesta.content)
        except json.JSONDecodeError:
            # Fallback defensivo: el LLM a veces devuelve texto envuelto en ```json
            return {"sentimiento": "neutro", "aspectos": [], "resumen": texto[:50]}


# ── RESPONSABILIDAD 3: persistir el análisis ─────────────────
class RepositorioAnalisis(ABC):
    """Contrato para guardar análisis."""

    @abstractmethod
    def guardar(self, resena_id: int, analisis: dict) -> None: ...


class RepositorioAnalisisPostgres(RepositorioAnalisis):
    """Guarda análisis en PostgreSQL."""

    DATABASE_URL = "postgresql://user:pass@localhost/resenas"

    def guardar(self, resena_id: int, analisis: dict) -> None:
        # Reutilizamos el context manager de repositorio.py
        # (en un proyecto real, importaríamos db_cursor desde allí)
        conn = psycopg2.connect(self.DATABASE_URL)
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO analisis (resena_id, sentimiento, aspectos, resumen, fecha) "
                "VALUES (%s, %s, %s, %s, %s)",
                (resena_id, analisis["sentimiento"],
                 json.dumps(analisis["aspectos"]), analisis["resumen"], datetime.now()),
            )
            conn.commit()
        finally:
            conn.close()


# ── RESPONSABILIDAD 4: enviar alertas ────────────────────────
class ServicioAlertas(ABC):
    """Contrato para enviar alertas."""

    @abstractmethod
    def enviar_alerta(self, mensaje: str) -> None: ...


class AlertaEmail(ServicioAlertas):
    """Envía alertas por email vía SMTP."""

    SMTP_HOST = "smtp.gmail.com"
    SMTP_PORT = 587
    EMAIL_FROM = "sistema@tienda.com"
    EMAIL_ADMIN = "admin@tienda.com"

    def enviar_alerta(self, mensaje: str) -> None:
        with smtplib.SMTP(self.SMTP_HOST, self.SMTP_PORT) as smtp:
            smtp.starttls()
            smtp.login(self.EMAIL_FROM, "password123")
            smtp.sendmail(self.EMAIL_FROM, self.EMAIL_ADMIN, mensaje)


# ── RESPONSABILIDAD 5: registrar eventos ─────────────────────
class AuditorEventos(ABC):
    """Contrato para registrar eventos del sistema."""

    @abstractmethod
    def registrar(self, evento: str, datos: dict) -> None: ...


class AuditorLogger(AuditorEventos):
    """Registra eventos usando el módulo logging estándar."""

    def registrar(self, evento: str, datos: dict) -> None:
        logging.info(json.dumps({
            "evento": evento,
            **datos,
            "timestamp": datetime.now().isoformat(),
        }))


# ── ORQUESTADOR: AnalizadorResenas ───────────────────────────
# SOLO orquesta. No conoce detalles de ninguna dependencia.
# Cambiar el proveedor de email = cambiar el objeto que se pasa,
# no tocar esta clase. Eso es SRP + DIP combinados.
class AnalizadorResenas:
    """
    Orquesta el flujo de análisis de reseñas.

    No implementa ninguna responsabilidad directamente:
    delega en las clases especializadas que recibe por inyección.
    """

    def __init__(
        self,
        validador: ValidadorTexto,
        llm: ClienteLLM,
        repo: RepositorioAnalisis,
        alertas: ServicioAlertas,
        auditor: AuditorEventos,
    ):
        # DIP: dependemos de abstracciones (ABC), no de concretos.
        self._validador = validador
        self._llm = llm
        self._repo = repo
        self._alertas = alertas
        self._auditor = auditor

    def analizar(self, resena_id: int, texto: str) -> dict:
        """
        Flujo completo en menos de 10 líneas.
        Cada línea es UNA responsabilidad delegada.
        """
        self._validador.validar(texto)                          # ¿Es válido?
        analisis = self._llm.analizar_texto(texto)              # ¿Qué dice el LLM?
        self._repo.guardar(resena_id, analisis)                 # Persiste
        if analisis["sentimiento"] == "negativo":
            self._alertas.enviar_alerta(                        # Alerta si negativo
                f"Reseña negativa #{resena_id}:\n{texto[:200]}"
            )
        self._auditor.registrar(                                # Log de auditoría
            "resena_analizada",
            {"resena_id": resena_id, "sentimiento": analisis["sentimiento"]},
        )
        return {**analisis, "resena_id": resena_id}

# PARTE 7 — DIP: Dependency Inversion Principle
#
# ANTES: AnalizadorResenas instancia ChatOpenAI, psycopg2, smtplib.
#        → imposible testear sin infraestructura real.
#
# DESPUÉS: AnalizadorResenas recibe las dependencias inyectadas.
#          En producción: dependencias reales.
#          En tests: mocks que no necesitan nada externo.
#
# DIP en dos pasos:
#   1. Las clases de alto nivel dependen de ABSTRACCIONES (ABC/Protocol)
#   2. Las implementaciones concretas se inyectan desde fuera
# ============================================================


# ── IMPLEMENTACIONES MOCK (para tests) ───────────────────────

class ClienteMock(ClienteLLM):
    """
    Simula el LLM sin llamadas a API.
    Devuelve siempre el mismo resultado predefinido.
    """

    def __init__(self, respuesta_fija: dict):
        # Permite configurar la respuesta en el test.
        # ClienteMock({"sentimiento": "negativo", ...})
        self._respuesta = respuesta_fija

    def analizar_texto(self, texto: str) -> dict:
        return self._respuesta   # sin latencia, sin coste, sin API key


class RepositorioMemoria(RepositorioAnalisis):
    """
    Guarda análisis en un dict en memoria.
    Perfecto para tests: no necesita BD, no deja datos sucios.
    """

    def __init__(self):
        self._datos: dict[int, dict] = {}

    def guardar(self, resena_id: int, analisis: dict) -> None:
        self._datos[resena_id] = analisis

    def obtener(self, resena_id: int) -> dict | None:
        return self._datos.get(resena_id)


class AlertaConsola(ServicioAlertas):
    """
    Imprime alertas en consola en vez de enviar emails.
    En tests, interceptamos enviar_alerta para verificar llamadas.
    """

    def enviar_alerta(self, mensaje: str) -> None:
        print(f"[ALERTA] {mensaje}")


class AuditorConsola(AuditorEventos):
    """Registra eventos en stdout. Sin ficheros, sin logging config."""

    def registrar(self, evento: str, datos: dict) -> None:
        print(f"[AUDIT] {evento}: {datos}")

