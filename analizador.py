import psycopg2, smtplib, json, logging
from datetime import datetime
from abc import ABC, abstractmethod
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

# --- INTERFACES ---
class ValidadorTexto(ABC):
    @abstractmethod
    def validar(self, texto: str) -> None:
        pass

class ClienteLLM(ABC):
    @abstractmethod
    def procesar(self, texto: str) -> dict:
        pass

class RepositorioAnalisis(ABC):
    @abstractmethod
    def guardar(self, resena_id: int, analisis: dict) -> None:
        pass

class ServicioAlertas(ABC):
    @abstractmethod
    def enviar_alerta(self, resena_id: int, texto: str, analisis: dict) -> None:
        pass

class AuditorEventos(ABC):
    @abstractmethod
    def registrar(self, resena_id: int, analisis: dict) -> None:
        pass


# --- IMPLEMENTACIONES DE PRODUCCIÓN ---
class ValidadorLongitud(ValidadorTexto):
    def validar(self, texto: str) -> None:
        if len(texto.strip()) < 10:
            raise ValueError("La reseña es demasiado corta")

class ClienteOpenAI(ClienteLLM):
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        
    def procesar(self, texto: str) -> dict:
        respuesta = self.llm.invoke([HumanMessage(content=f"""
        Analiza esta reseña de producto y devuelve un JSON con:
        - sentimiento: positivo/negativo/neutro
        - aspectos: lista de aspectos mencionados (precio, calidad, envío, etc.)
        - resumen: una frase

        Reseña: {texto}
        """)])
        try:
            analisis = json.loads(respuesta.content)
        except json.JSONDecodeError:
            analisis = {"sentimiento": "neutro", "aspectos": [], "resumen": texto[:50]}
        return analisis

class RepositorioAnalisisPostgres(RepositorioAnalisis):
    def __init__(self):
        self.DATABASE_URL = "postgresql://user:pass@localhost/resenas"
        
    def guardar(self, resena_id: int, analisis: dict) -> None:
        conn = psycopg2.connect(self.DATABASE_URL)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO analisis (resena_id, sentimiento, aspectos, resumen, fecha) VALUES (%s, %s, %s, %s, %s)",
            (resena_id, analisis["sentimiento"], json.dumps(analisis["aspectos"]), analisis["resumen"], datetime.now())
        )
        conn.commit()
        conn.close()

class AlertaEmail(ServicioAlertas):
    def __init__(self):
        self.SMTP_HOST = "smtp.gmail.com"
        self.SMTP_PORT = 587
        self.EMAIL_FROM = "sistema@tienda.com"
        self.EMAIL_ADMIN = "admin@tienda.com"
        
    def enviar_alerta(self, resena_id: int, texto: str, analisis: dict) -> None:
        if analisis["sentimiento"] == "negativo":
            with smtplib.SMTP(self.SMTP_HOST, self.SMTP_PORT) as smtp:
                smtp.starttls()
                smtp.login(self.EMAIL_FROM, "password123")
                smtp.sendmail(self.EMAIL_FROM, self.EMAIL_ADMIN,
                              f"Reseña negativa #{resena_id}:\n{texto[:200]}")

class AuditorLogger(AuditorEventos):
    def registrar(self, resena_id: int, analisis: dict) -> None:
        logging.info(json.dumps({
            "evento": "resena_analizada",
            "resena_id": resena_id,
            "sentimiento": analisis["sentimiento"],
            "timestamp": datetime.now().isoformat()
        }))

# --- ORQUESTADOR ---
class AnalizadorResenas:
    def __init__(self, validador: ValidadorTexto, llm: ClienteLLM, repo: RepositorioAnalisis, alertas: ServicioAlertas, auditor: AuditorEventos):
        self.validador = validador
        self.cliente_llm = llm
        self.repositorio = repo
        self.alertas = alertas
        self.auditor = auditor

    def analizar(self, resena_id: int, texto: str) -> dict:
        self.validador.validar(texto)
        analisis = self.cliente_llm.procesar(texto)
        self.repositorio.guardar(resena_id, analisis)
        self.alertas.enviar_alerta(resena_id, texto, analisis)
        self.auditor.registrar(resena_id, analisis)
        
        return {**analisis, "resena_id": resena_id}