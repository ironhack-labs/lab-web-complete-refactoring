# Tests de verificación — Partes 1, 5 y 7
# Ejecutar con: python tests.py
# ============================================================

from procesador import limpiar_resena
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache
from factory import crear_analizador_test
from analizador import AlertaConsola
import tempfile


# ── PARTE 1: KISS ────────────────────────────────────────────
def test_procesador():
    config = {
        "lowercase": True,
        "strip_special": True,
        "max_length": 50,
        "min_palabras": 3,
    }
    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50
    print("✓ Parte 1 — KISS: todos los tests pasan")


# ── PARTE 5: LSP ─────────────────────────────────────────────
def test_contrato_almacenamiento(storage):
    """
    Este test debe pasar para CUALQUIER AlmacenamientoEscritura.
    Eso es LSP verificado en tests.
    """
    storage.guardar("test.bin", b"datos")
    assert storage.obtener("test.bin") == b"datos"

    try:
        storage.obtener("no_existe.bin")
        assert False, "Debe lanzar FileNotFoundError"
    except FileNotFoundError:
        pass  # correcto: el contrato dice que lanza, y lanza

    assert storage.eliminar("test.bin") == True
    assert storage.eliminar("no_existe.bin") == False


def test_almacenamiento():
    with tempfile.TemporaryDirectory() as tmpdir:
        # Mismo test, dos implementaciones distintas — eso es LSP
        local = AlmacenamientoLocal(tmpdir)
        test_contrato_almacenamiento(local)
        print("✓ AlmacenamientoLocal cumple el contrato LSP")

        local2 = AlmacenamientoLocal(tmpdir)
        cache = AlmacenamientoConCache(local2)
        test_contrato_almacenamiento(cache)
        print("✓ AlmacenamientoConCache cumple el contrato LSP")


# ── PARTE 7: DIP ─────────────────────────────────────────────
# Helper privado: crea un analizador de test con alertas instrumentadas.
# Usamos factory.py (DIP + SoC) y sustituimos _alertas para espiar llamadas.
def _analizador_con_alertas_spy(respuesta_llm: dict) -> tuple:
    """
    Devuelve (analizador, lista_de_alertas_enviadas).
    La lista se rellena automáticamente si se dispara una alerta.
    """
    alertas_enviadas = []
    alertas = AlertaConsola()
    alertas.enviar_alerta = lambda msg: alertas_enviadas.append(msg)  # spy

    analizador = crear_analizador_test(respuesta_llm)
    analizador._alertas = alertas  # sustituimos el mock del factory por el spy

    return analizador, alertas_enviadas


def test_resena_positiva_no_genera_alerta():
    analizador, alertas_enviadas = _analizador_con_alertas_spy(
        {"sentimiento": "positivo", "aspectos": ["calidad"], "resumen": "Muy bueno"}
    )
    analizador.analizar(1, "El producto es excelente, muy recomendable")
    assert len(alertas_enviadas) == 0, "No debería haber alertas para reseña positiva"
    print("✓ Reseña positiva → sin alerta")


def test_resena_negativa_genera_alerta():
    analizador, alertas_enviadas = _analizador_con_alertas_spy(
        {"sentimiento": "negativo", "aspectos": ["envío"], "resumen": "Tardó mucho"}
    )
    analizador.analizar(2, "El producto llegó roto y el envío fue terrible")
    assert len(alertas_enviadas) == 1, "Debe generarse exactamente 1 alerta"
    print("✓ Reseña negativa → 1 alerta generada")


def test_resena_demasiado_corta_lanza_error():
    analizador, _ = _analizador_con_alertas_spy(
        {"sentimiento": "neutro", "aspectos": [], "resumen": ""}
    )
    try:
        analizador.analizar(3, "corta")
        assert False, "Debe lanzar ValueError"
    except ValueError as e:
        assert "corta" in str(e).lower()
        print("✓ Reseña corta → ValueError lanzado correctamente")


# ── RUNNER ───────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 50)
    print("Ejecutando tests del lab de refactorización")
    print("=" * 50)

    test_procesador()
    test_almacenamiento()
    test_resena_positiva_no_genera_alerta()
    test_resena_negativa_genera_alerta()
    test_resena_demasiado_corta_lanza_error()

    print("\n✅ Todos los tests pasan. Lab completado.")