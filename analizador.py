import json
import logging
import sqlite3
import smtplib
from datetime import datetime
from abc import ABC, abstractmethod
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

class Validador(ABC):
    @abstractmethod
    def validar(self, texto: str) -> None: ...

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

class ValidadorTexto(Validador):
    def validar(self, texto: str) -> None:
        if len(texto.strip()) < 10:
            raise ValueError("La reseña es demasiado corta")

class ClienteOpenAI(ClienteLLM):
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    def analizar_texto(self, texto: str) -> dict:
        respuesta = self.llm.invoke([HumanMessage(content=f"""
        Analiza esta reseña de producto y devuelve un JSON con:
        - sentimiento: positivo/negativo/neutro
        - aspectos: lista de aspectos mencionados (precio, calidad, envío, etc.)
        - resumen: una frase
        Reseña: {texto}
        """)])
        
        contenido = respuesta.content if hasattr(respuesta, "content") else str(respuesta)
        
        try:
            return json.loads(str(contenido))
        except json.JSONDecodeError:
            return {"sentimiento": "neutro", "aspectos": [], "resumen": texto[:50]}

class RepositorioAnalisisSQLite(RepositorioAnalisis):
    def guardar(self, resena_id: int, analisis: dict) -> None:
        conn = sqlite3.connect("resenas.db")
        try:
            cursor = conn.cursor()
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS analisis (resena_id INTEGER, sentimiento TEXT, aspectos TEXT, resumen TEXT, fecha TEXT)"
            )
            cursor.execute(
                "INSERT INTO analisis (resena_id, sentimiento, aspectos, resumen, fecha) VALUES (?, ?, ?, ?, ?)",
                (
                    resena_id, 
                    analisis.get("sentimiento", "neutro"), 
                    json.dumps(analisis.get("aspectos", [])), 
                    analisis.get("resumen", ""), 
                    datetime.now().isoformat()
                )
            )
            conn.commit()
        finally:
            conn.close()

class AlertaEmail(ServicioAlertas):
    def __init__(self, host: str, port: int, email_from: str, email_admin: str, password: str):
        self.host = host
        self.port = port
        self.email_from = email_from
        self.email_admin = email_admin
        self.password = password

    def enviar_alerta(self, mensaje: str) -> None:
        try:
            with smtplib.SMTP(self.host, self.port) as smtp:
                smtp.starttls()
                smtp.login(self.email_from, self.password)
                smtp.sendmail(self.email_from, self.email_admin, mensaje)
        except Exception as e:
            # Capturamos el error para que un fallo en el email no rompa el análisis principal
            logging.error(f"Error al enviar email de alerta: {e}")

class AuditorLog(AuditorEventos):
    def registrar(self, evento: dict) -> None:
        logging.info(json.dumps(evento))


class AnalizadorResenas:
    def __init__(self, validador: Validador, llm: ClienteLLM, repo: RepositorioAnalisis, alertas: ServicioAlertas, auditor: AuditorEventos):
        self.validador = validador
        self.llm = llm
        self.repo = repo
        self.alertas = alertas
        self.auditor = auditor

    def analizar(self, resena_id: int, texto: str) -> dict:
        self.validador.validar(texto)
        
        analisis = self.llm.analizar_texto(texto)
        
        self.repo.guardar(resena_id, analisis)
        
        if analisis.get("sentimiento") == "negativo":
            self.alertas.enviar_alerta(f"Reseña negativa #{resena_id}:\n{texto[:200]}")
            
        self.auditor.registrar({
            "evento": "resena_analizada", 
            "resena_id": resena_id,
            "sentimiento": analisis.get("sentimiento"),
            "timestamp": datetime.now().isoformat()
        })
        
        return {**analisis, "resena_id": resena_id}