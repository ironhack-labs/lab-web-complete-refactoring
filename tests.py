# Tests Parte 1 — KISS

from procesador import limpiar_resena

config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}

assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
assert limpiar_resena("ok", config)["valido"] == False
assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50

print("Tests parte 1: OK")


# Tests Parte 5 — LSP

from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache
import tempfile, os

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

with tempfile.TemporaryDirectory() as tmpdir:
    test_contrato_almacenamiento(AlmacenamientoLocal(tmpdir))

with tempfile.TemporaryDirectory() as tmpdir:
    test_contrato_almacenamiento(AlmacenamientoConCache(AlmacenamientoLocal(tmpdir)))

print("Tests parte 5: OK")


# Tests Parte 7 — DIP

from analizador import AnalizadorResenas, ValidadorTexto, ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola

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
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["envío"], "resumen": "Muy malo"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(2, "El producto es horrible, no lo recomiendo")
    assert len(alertas_enviadas) == 1

def test_resena_demasiado_corta_lanza_error():
    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "neutro", "aspectos": [], "resumen": ""}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
    try:
        analizador.analizar(3, "corto")
        assert False, "Debe lanzar ValueError"
    except ValueError:
        pass

test_resena_positiva_no_genera_alerta()
test_resena_negativa_genera_alerta()
test_resena_demasiado_corta_lanza_error()

print("Tests parte 7: OK")
