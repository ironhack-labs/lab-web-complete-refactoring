import shutil
import tempfile

from procesador import limpiar_resena
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache
from analizador import (
    AnalizadorResenas, ValidadorTexto,
    ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola,
)


# --- Parte 1: KISS ---

def test_parte1_kiss():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}

    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50

    print("✓ Parte 1 (KISS): todos los tests pasan")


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


def test_parte5_lsp():
    tmpdir = tempfile.mkdtemp()
    try:
        test_contrato_almacenamiento(AlmacenamientoLocal(tmpdir))
        print("✓ AlmacenamientoLocal cumple el contrato")
    finally:
        shutil.rmtree(tmpdir)

    tmpdir = tempfile.mkdtemp()
    try:
        base = AlmacenamientoLocal(tmpdir)
        test_contrato_almacenamiento(AlmacenamientoConCache(base))
        print("✓ AlmacenamientoConCache cumple el contrato")
    finally:
        shutil.rmtree(tmpdir)

    print("✓ Parte 5 (LSP): todos los tests pasan")


# --- Parte 7: DIP ---

def _make_analizador(llm, alertas=None):
    if alertas is None:
        alertas = AlertaConsola()
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=llm,
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )


def test_resena_positiva_no_genera_alerta():
    alertas = AlertaConsola()
    alertas_enviadas = []
    alertas.enviar_alerta = lambda msg: alertas_enviadas.append(msg)

    analizador = _make_analizador(
        ClienteMock({"sentimiento": "positivo", "aspectos": ["calidad"], "resumen": "Muy bueno"}),
        alertas=alertas,
    )
    analizador.analizar(1, "El producto es excelente, muy recomendable")
    assert len(alertas_enviadas) == 0
    print("✓ Reseña positiva no genera alerta")


def test_resena_negativa_genera_alerta():
    alertas = AlertaConsola()
    alertas_enviadas = []
    alertas.enviar_alerta = lambda msg: alertas_enviadas.append(msg)

    analizador = _make_analizador(
        ClienteMock({"sentimiento": "negativo", "aspectos": ["calidad"], "resumen": "Muy malo"}),
        alertas=alertas,
    )
    analizador.analizar(1, "Este producto es una basura, no lo compren")
    assert len(alertas_enviadas) == 1
    print("✓ Reseña negativa genera alerta")


def test_resena_demasiado_corta_lanza_error():
    analizador = _make_analizador(
        ClienteMock({"sentimiento": "neutro", "aspectos": [], "resumen": ""})
    )
    try:
        analizador.analizar(1, "ok")
        assert False, "Debe lanzar ValueError"
    except ValueError:
        pass
    print("✓ Reseña demasiado corta lanza ValueError")


def test_parte7_dip():
    test_resena_positiva_no_genera_alerta()
    test_resena_negativa_genera_alerta()
    test_resena_demasiado_corta_lanza_error()
    print("✓ Parte 7 (DIP): todos los tests pasan")


if __name__ == "__main__":
    test_parte1_kiss()
    test_parte5_lsp()
    test_parte7_dip()
    print("\n✓ Todos los tests pasaron")
