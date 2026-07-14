"""Tests de verificación de las Partes 1 (KISS), 5 (LSP) y 7 (DIP).

No requieren pytest, ni base de datos, ni API key de OpenAI, ni SMTP.
Ejecuta simplemente:  python tests.py
"""

import tempfile

from procesador import limpiar_resena
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache
from analizador import (
    AnalizadorResenas,
    AuditorConsola,
    AlertaConsola,
    ClienteMock,
    RepositorioMemoria,
    ValidadorTexto,
)


# --------------------------------------------------------------------------- #
# Parte 1 — KISS
# --------------------------------------------------------------------------- #
def test_parte1_kiss():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}

    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] is False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50


# --------------------------------------------------------------------------- #
# Parte 5 — LSP: contrato válido para cualquier AlmacenamientoEscritura
# --------------------------------------------------------------------------- #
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
    with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
        local = AlmacenamientoLocal(d1)
        cache = AlmacenamientoConCache(AlmacenamientoLocal(d2))
        test_contrato_almacenamiento(local)
        test_contrato_almacenamiento(cache)


# --------------------------------------------------------------------------- #
# Parte 7 — DIP: analizador con dependencias inyectadas (sin API key)
# --------------------------------------------------------------------------- #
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

    repo = RepositorioMemoria()
    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["envío"], "resumen": "Llegó roto"}),
        repo=repo,
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(2, "El producto llegó completamente roto, una decepción")
    assert len(alertas_enviadas) == 1
    assert len(repo.guardados) == 1


def test_resena_demasiado_corta_lanza_error():
    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "neutro", "aspectos": [], "resumen": ""}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
    try:
        analizador.analizar(3, "corta")
        assert False, "Debe lanzar ValueError"
    except ValueError:
        pass


# --------------------------------------------------------------------------- #
# Runner
# --------------------------------------------------------------------------- #
def _run():
    tests = [
        test_parte1_kiss,
        test_parte5_lsp,
        test_resena_positiva_no_genera_alerta,
        test_resena_negativa_genera_alerta,
        test_resena_demasiado_corta_lanza_error,
    ]
    fallos = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except AssertionError as e:
            fallos += 1
            print(f"FAIL  {t.__name__}: {e}")
        except Exception as e:  # noqa: BLE001
            fallos += 1
            print(f"ERROR {t.__name__}: {type(e).__name__}: {e}")

    print("-" * 50)
    print(f"{len(tests) - fallos}/{len(tests)} tests OK")
    return fallos


if __name__ == "__main__":
    import sys

    sys.exit(1 if _run() else 0)
