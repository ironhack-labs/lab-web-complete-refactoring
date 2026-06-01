import os
import tempfile
from procesador import limpiar_resena
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache
from analizador import AnalizadorResenas, ValidadorTexto, ClienteLLM, RepositorioAnalisis, ServicioAlertas, AuditorEventos

def test_limpiar_resena():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}
    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50
    print("✅ Parte 1 (KISS): tests superados")

def contrato_almacenamiento(storage):
    storage.guardar("test.bin", b"datos")
    assert storage.obtener("test.bin") == b"datos"
    
    lanzo_error = False
    try:
        storage.obtener("no_existe.bin")
    except FileNotFoundError:
        lanzo_error = True
    assert lanzo_error, "Debe lanzar FileNotFoundError"
    
    assert storage.eliminar("test.bin") == True
    assert storage.eliminar("no_existe.bin") == False

def test_almacenamientos():
    with tempfile.TemporaryDirectory() as tmpdir:
        local = AlmacenamientoLocal(tmpdir)
        contrato_almacenamiento(local)
        
        con_cache = AlmacenamientoConCache(local)
        contrato_almacenamiento(con_cache)
    print("✅ Parte 5 (LSP): tests superados")

class ClienteMock(ClienteLLM):
    def __init__(self, respuesta): self.respuesta = respuesta
    def analizar_texto(self, texto: str) -> dict: return self.respuesta

class RepositorioMemoria(RepositorioAnalisis):
    def __init__(self): self.db = {}
    def guardar(self, resena_id: int, analisis: dict) -> None: self.db[resena_id] = analisis

class AlertaConsola(ServicioAlertas):
    def __init__(self): self.alertas = []
    def enviar_alerta(self, mensaje: str) -> None: self.alertas.append(mensaje)

class AuditorConsola(AuditorEventos):
    def registrar(self, evento: dict) -> None: pass

def test_analizador():
    alertas = AlertaConsola()
    analizador = AnalizadorResenas(
        ValidadorTexto(), ClienteMock({"sentimiento": "positivo"}),
        RepositorioMemoria(), alertas, AuditorConsola()
    )
    analizador.analizar(1, "Excelente producto, muy bueno.")
    assert len(alertas.alertas) == 0

    alertas = AlertaConsola()
    analizador_negativo = AnalizadorResenas(
        ValidadorTexto(), ClienteMock({"sentimiento": "negativo"}),
        RepositorioMemoria(), alertas, AuditorConsola()
    )
    analizador_negativo.analizar(2, "Pésimo producto, horrible.")
    assert len(alertas.alertas) == 1

    error_lanzado = False
    try:
        analizador.analizar(3, "malo")
    except ValueError as e:
        error_lanzado = True
        assert str(e) == "La reseña es demasiado corta"
    assert error_lanzado
    print("✅ Parte 7 (DIP): tests superados")

if __name__ == "__main__":
    print("Iniciando batería de pruebas...")
    test_limpiar_resena()
    test_almacenamientos()
    test_analizador()
    print("🏆 ¡Todos los tests pasaron exitosamente!")