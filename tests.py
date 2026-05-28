# tests.py
from procesador import limpiar_resena
from analizador import (
    AnalizadorResenas, ValidadorTexto,
    ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola
)
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache


# ── Tests Parte 1 — KISS ──────────────────────────────────────────────────────

def test_procesador():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}
    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50
    print("✅ Parte 1 — KISS: OK")


# ── Tests Parte 5 — LSP ───────────────────────────────────────────────────────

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

def test_almacenamiento():
    local = AlmacenamientoLocal("test_storage")
    test_contrato_almacenamiento(local)
    cache = AlmacenamientoConCache(AlmacenamientoLocal("test_storage_cache"))
    test_contrato_almacenamiento(cache)
    print("✅ Parte 5 — LSP: OK")


# ── Tests Parte 7 — DIP ───────────────────────────────────────────────────────

def test_resena_positiva_no_genera_alerta():
    alertas_enviadas = []
    alertas = AlertaConsola()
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
    print("✅ Test reseña positiva no genera alerta: OK")


def test_resena_negativa_genera_alerta():
    alertas_enviadas = []
    alertas = AlertaConsola()
    alertas.enviar_alerta = lambda msg: alertas_enviadas.append(msg)

    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["envio"], "resumen": "Muy malo"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(2, "El producto llegó roto y el envío fue fatal")
    assert len(alertas_enviadas) == 1
    print("✅ Test reseña negativa genera alerta: OK")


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
    print("✅ Test reseña corta lanza error: OK")


# ── Ejecutar todos ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    test_procesador()
    test_almacenamiento()
    test_resena_positiva_no_genera_alerta()
    test_resena_negativa_genera_alerta()
    test_resena_demasiado_corta_lanza_error()
    print("\n✅ Todos los tests pasan")