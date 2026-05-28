import tempfile
import os

from procesador import limpiar_resena
from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache
from analizador import (
    AnalizadorResenas,
    ValidadorTexto,
    ClienteMock,
    RepositorioMemoria,
    AlertaConsola,
    AuditorConsola,
)


def test_parte1():
    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}
    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50


def test_contrato_almacenamiento():
    with tempfile.TemporaryDirectory() as tmp:
        local = AlmacenamientoLocal(tmp)
        cache = AlmacenamientoConCache(local)

        for storage in (local, cache):
            storage.guardar("test.bin", b"datos")
            assert storage.obtener("test.bin") == b"datos"
            try:
                storage.obtener("no_existe.bin")
                assert False, "Debe lanzar FileNotFoundError"
            except FileNotFoundError:
                pass
            assert storage.eliminar("test.bin") == True
            assert storage.eliminar("no_existe.bin") == False


def test_parte7():
    # caso positivo: no alerta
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

    # caso negativo: genera alerta
    alertas_enviadas = []
    alertas.enviar_alerta = lambda msg: alertas_enviadas.append(msg)
    analizador_neg = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["envio"], "resumen": "Mala experiencia"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador_neg.analizar(2, "No llegó y el soporte fue inútil")
    assert len(alertas_enviadas) == 1

    # caso demasiado corta
    analizador_short = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "neutro", "aspectos": [], "resumen": ""}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
    try:
        analizador_short.analizar(3, "muy corto")
        assert False, "Debe lanzar ValueError por texto corto"
    except ValueError:
        pass


if __name__ == "__main__":
    test_parte1()
    print("Parte 1 OK")
    test_contrato_almacenamiento()
    print("Parte 5 OK")
    test_parte7()
    print("Parte 7 OK")
