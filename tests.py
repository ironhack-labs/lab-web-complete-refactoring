import tempfile
from procesador import limpiar_resena
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache
from analizador import (
    AnalizadorResenas, ValidadorTexto, ClienteMock,
    RepositorioMemoria, AlertaConsola, AuditorConsola,
)


# --- Parte 1: KISS ---

def test_parte1():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}

    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50
    print("Parte 1 (KISS) OK")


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


def test_parte5():
    with tempfile.TemporaryDirectory() as tmpdir:
        test_contrato_almacenamiento(AlmacenamientoLocal(tmpdir))
        print("  AlmacenamientoLocal OK")

    with tempfile.TemporaryDirectory() as tmpdir:
        test_contrato_almacenamiento(AlmacenamientoConCache(AlmacenamientoLocal(tmpdir)))
        print("  AlmacenamientoConCache OK")

    print("Parte 5 (LSP) OK")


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
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["calidad"], "resumen": "Muy malo"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(2, "El producto es terrible, no lo recomiendo para nadie")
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
        analizador.analizar(3, "ok")
        assert False, "Debe lanzar ValueError"
    except ValueError:
        pass


def test_parte7():
    test_resena_positiva_no_genera_alerta()
    test_resena_negativa_genera_alerta()
    test_resena_demasiado_corta_lanza_error()
    print("Parte 7 (DIP) OK")


if __name__ == "__main__":
    test_parte1()
    test_parte5()
    test_parte7()
    print("\nTodos los tests pasaron!")
