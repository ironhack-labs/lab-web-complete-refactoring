import pytest
from procesador import limpiar_resena

def test_limpiar_resena():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}
    
    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50


# --- TESTS PARA LA PARTE 5 (LSP) ---
from almacenamiento import AlmacenamientoLocal

def test_contrato_almacenamiento(tmp_path):
    storage = AlmacenamientoLocal(str(tmp_path))
    storage.guardar("test.bin", b"datos")
    assert storage.obtener("test.bin") == b"datos"
    try:
        storage.obtener("no_existe.bin")
        assert False, "Debe lanzar FileNotFoundError"
    except FileNotFoundError:
        pass
    assert storage.eliminar("test.bin") == True
    assert storage.eliminar("no_existe.bin") == False


# --- TESTS PARA LA PARTE 7 (DIP) ---
from analizador import AnalizadorResenas, ValidadorTexto, ClienteLLM, RepositorioAnalisis, ServicioAlertas, AuditorEventos

class ValidadorMock(ValidadorTexto):
    def validar(self, texto: str) -> None:
        if len(texto.strip()) < 10:
            raise ValueError("La reseña es demasiado corta")

class ClienteMock(ClienteLLM):
    def __init__(self, respuesta: dict):
        self.respuesta = respuesta
        
    def procesar(self, texto: str) -> dict:
        return self.respuesta

class RepositorioMemoria(RepositorioAnalisis):
    def guardar(self, resena_id: int, analisis: dict) -> None:
        pass

class AlertaConsola(ServicioAlertas):
    def __init__(self):
        self.alertas_enviadas = []
        
    def enviar_alerta(self, resena_id: int, texto: str, analisis: dict) -> None:
        if analisis.get("sentimiento") == "negativo":
            self.alertas_enviadas.append(f"Alerta: {texto}")

class AuditorConsola(AuditorEventos):
    def registrar(self, resena_id: int, analisis: dict) -> None:
        pass

def test_resena_positiva_no_genera_alerta():
    alertas = AlertaConsola()
    
    analizador = AnalizadorResenas(
        validador=ValidadorMock(),
        llm=ClienteMock({"sentimiento": "positivo", "aspectos": ["calidad"], "resumen": "Muy bueno"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(1, "El producto es excelente, muy recomendable")
    assert len(alertas.alertas_enviadas) == 0

def test_resena_negativa_genera_alerta():
    alertas = AlertaConsola()
    
    analizador = AnalizadorResenas(
        validador=ValidadorMock(),
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["calidad"], "resumen": "Malo"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(2, "Es malísimo, no lo recomiendo")
    assert len(alertas.alertas_enviadas) == 1

def test_resena_demasiado_corta_lanza_error():
    analizador = AnalizadorResenas(
        validador=ValidadorMock(),
        llm=ClienteMock({}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
    try:
        analizador.analizar(3, "Malo")
        assert False, "Debe lanzar ValueError"
    except ValueError as e:
        assert str(e) == "La reseña es demasiado corta"