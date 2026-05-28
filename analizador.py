import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, List


class ValidadorTexto:
    def validar(self, texto: str) -> None:
        if len(texto.strip()) < 10:
            raise ValueError("La reseña es demasiado corta")


class ClienteLLM(ABC):
    @abstractmethod
    def analizar_texto(self, texto: str) -> Dict[str, Any]: ...


class ClienteMock(ClienteLLM):
    def __init__(self, respuesta: Dict[str, Any]):
        self.respuesta = respuesta

    def analizar_texto(self, texto: str) -> Dict[str, Any]:
        return self.respuesta


class RepositorioAnalisis(ABC):
    @abstractmethod
    def guardar(self, resena_id: int, analisis: Dict[str, Any]) -> None: ...


class RepositorioMemoria(RepositorioAnalisis):
    def __init__(self):
        self._almacen: List[Dict[str, Any]] = []

    def guardar(self, resena_id: int, analisis: Dict[str, Any]) -> None:
        self._almacen.append({"resena_id": resena_id, "analisis": analisis, "fecha": datetime.now().isoformat()})


class ServicioAlertas(ABC):
    @abstractmethod
    def enviar_alerta(self, mensaje: str) -> None: ...


class AlertaConsola(ServicioAlertas):
    def enviar_alerta(self, mensaje: str) -> None:
        print("ALERTA:", mensaje)


class AuditorEventos(ABC):
    @abstractmethod
    def registrar(self, evento: Dict[str, Any]) -> None: ...


class AuditorConsola(AuditorEventos):
    def registrar(self, evento: Dict[str, Any]) -> None:
        logging.info(json.dumps(evento, ensure_ascii=False))


class AnalizadorResenas:
    def __init__(self, validador: ValidadorTexto, llm: ClienteLLM, repo: RepositorioAnalisis, alertas: ServicioAlertas, auditor: AuditorEventos):
        self.validador = validador
        self.llm = llm
        self.repo = repo
        self.alertas = alertas
        self.auditor = auditor

    def analizar(self, resena_id: int, texto: str) -> Dict[str, Any]:
        self.validador.validar(texto)
        analisis = self.llm.analizar_texto(texto)
        self.repo.guardar(resena_id, analisis)
        if analisis.get("sentimiento") == "negativo":
            self.alertas.enviar_alerta(f"Reseña negativa #{resena_id}: {texto[:200]}")
        self.auditor.registrar({"evento": "resena_analizada", "resena_id": resena_id, "sentimiento": analisis.get("sentimiento"), "timestamp": datetime.now().isoformat()})
        return {**analisis, "resena_id": resena_id}
