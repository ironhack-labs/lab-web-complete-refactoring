import tempfile
import os

from procesador import limpiar_resena
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache
from analizador import (
    AnalizadorResenas, ValidadorTexto,
    ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola,
)


# --- Parte 1: KISS ---

def test_procesador_lowercase_y_strip_special():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}
    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"


def test_procesador_invalido_muy_corto():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}
    assert limpiar_resena("ok", config)["valido"] == False


def test_procesador_trunca_max_length():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50


# --- Parte 5: LSP ---

def test_contrato_almacenamiento(storage):
    storage.guardar("test.bin", b"datos")
    assert storage.obtener("test.bin") == b"datos"
    try:
        storage.obtener("no_existe.bin")
        assert False, "Debe lanzar FileNotFoundError"
    except FileNotFoundError:
        pass
    assert storage.eliminar("test.bin") == True
    assert storage.eliminar("no_existe.bin") == False


def test_almacenamiento_local():
    with tempfile.TemporaryDirectory() as tmpdir:
        test_contrato_almacenamiento(AlmacenamientoLocal(tmpdir))


def test_almacenamiento_con_cache():
    with tempfile.TemporaryDirectory() as tmpdir:
        test_contrato_almacenamiento(AlmacenamientoConCache(AlmacenamientoLocal(tmpdir)))


# --- Parte 7: DIP ---

def test_resena_positiva_no_genera_alerta():
    alertas = AlertaConsola()
    alertas_enviadas = []
    alertas.enviar_alerta = lambda msg: alertas_enviadas.append(msg)

    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "positivo", "aspectos": ["calidad"], "resumen": "Muy bueno"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(1, "El producto es excelente, muy recomendable")
    assert len(alertas_enviadas) == 0


def test_resena_negativa_genera_alerta():
    alertas = AlertaConsola()
    alertas_enviadas = []
    alertas.enviar_alerta = lambda msg: alertas_enviadas.append(msg)

    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["envio"], "resumen": "Muy malo"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(2, "El producto llegó roto y el envío tardó semanas")
    assert len(alertas_enviadas) == 1


def test_resena_demasiado_corta_lanza_error():
    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
    try:
        analizador.analizar(3, "corto")
        assert False, "Debe lanzar ValueError"
    except ValueError:
        pass


if __name__ == "__main__":
    test_procesador_lowercase_y_strip_special()
    test_procesador_invalido_muy_corto()
    test_procesador_trunca_max_length()
    test_almacenamiento_local()
    test_almacenamiento_con_cache()
    test_resena_positiva_no_genera_alerta()
    test_resena_negativa_genera_alerta()
    test_resena_demasiado_corta_lanza_error()
    print("Todos los tests pasaron.")
