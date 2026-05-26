import os
import tempfile
from pathlib import Path

from almacenamiento import (
    AlmacenamientoConCache,
    AlmacenamientoEscritura,
    AlmacenamientoLectura,
    AlmacenamientoLocal,
    AlmacenamientoS3,
    AlmacenamientoSoloLectura,
    procesar_adjuntos,
)
from analizador import (
    AlertaConsola,
    AnalizadorResenas,
    AuditorConsola,
    ClienteMock,
    RepositorioMemoria,
    ValidadorTexto,
)
from procesador import limpiar_resena


# ============================================================
# Parte 1 — KISS
# ============================================================

CONFIG = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}


def test_kiss_limpia_correctamente():
    resultado = limpiar_resena("  Muy BUENO el producto!!!  ", CONFIG)
    assert resultado["procesado"] == "muy bueno el producto"
    assert resultado["original"] == "  Muy BUENO el producto!!!  "


def test_kiss_texto_corto_invalido():
    resultado = limpiar_resena("ok", CONFIG)
    assert resultado["valido"] is False


def test_kiss_trunca_longitud():
    resultado = limpiar_resena("A" * 100, CONFIG)
    assert resultado["procesado"] == "a" * 50


def test_kiss_sin_lambdas_ni_reduce():
    import inspect
    source = inspect.getsource(limpiar_resena)
    assert "reduce" not in source
    assert "lambda" not in source


# ============================================================
# Parte 5 — LSP
# ============================================================

def test_contrato_almacenamiento_local():
    with tempfile.TemporaryDirectory() as tmp:
        storage = AlmacenamientoLocal(tmp)
        _ejecutar_contrato(storage)


def test_contrato_almacenamiento_con_cache():
    with tempfile.TemporaryDirectory() as tmp:
        base = AlmacenamientoLocal(tmp)
        storage = AlmacenamientoConCache(base)
        _ejecutar_contrato(storage)


def test_contrato_almacenamiento_s3():
    storage = AlmacenamientoS3("test-bucket")
    _ejecutar_contrato(storage)


def _ejecutar_contrato(storage: AlmacenamientoEscritura):
    storage.guardar("test.bin", b"datos")
    assert storage.obtener("test.bin") == b"datos"
    try:
        storage.obtener("no_existe.bin")
        assert False, "Debe lanzar FileNotFoundError"
    except FileNotFoundError:
        pass
    assert storage.eliminar("test.bin") is True
    assert storage.eliminar("no_existe.bin") is False


def test_procesar_adjuntos_sin_permisionerror_ni_none():
    with tempfile.TemporaryDirectory() as tmp:
        storage = AlmacenamientoLocal(tmp)
        storage.guardar("existe.txt", b"hola")
        storage.guardar("otro.txt", b"mundo")

        resultados = procesar_adjuntos(storage, ["existe.txt", "faltante.txt", "otro.txt"])
        assert resultados["existe.txt"] == "4_bytes"
        assert resultados["faltante.txt"] == "no_encontrado"
        assert resultados["otro.txt"] == "5_bytes"


def test_almacenamiento_solo_lectura_no_tiene_guardar():
    assert not hasattr(AlmacenamientoSoloLectura, "guardar")
    assert not hasattr(AlmacenamientoSoloLectura, "eliminar")


def test_almacenamiento_con_cache_obtener_nunca_devuelve_none():
    with tempfile.TemporaryDirectory() as tmp:
        base = AlmacenamientoLocal(tmp)
        cache = AlmacenamientoConCache(base)
        base.guardar("existe.txt", b"datos")
        assert cache.obtener("existe.txt") == b"datos"
        try:
            cache.obtener("no_existe.txt")
            assert False, "Debe lanzar FileNotFoundError"
        except FileNotFoundError:
            pass


def test_procesar_adjuntos_con_solo_lectura():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "logo.png").write_bytes(b"imagen")
        storage = AlmacenamientoSoloLectura(tmp)
        resultados = procesar_adjuntos(storage, ["logo.png", "faltante.png"])
        assert resultados["logo.png"] == "6_bytes"
        assert resultados["faltante.png"] == "no_encontrado"


# ============================================================
# Parte 7 — DIP
# ============================================================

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
    resultado = analizador.analizar(1, "El producto es excelente, muy recomendable")
    assert resultado["sentimiento"] == "positivo"
    assert len(alertas_enviadas) == 0


def test_resena_negativa_genera_alerta():
    alertas = AlertaConsola()
    alertas_enviadas = []
    alertas.enviar_alerta = lambda msg: alertas_enviadas.append(msg)

    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["precio"], "resumen": "Muy caro"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    resultado = analizador.analizar(2, "El producto es muy caro y de mala calidad")
    assert resultado["sentimiento"] == "negativo"
    assert len(alertas_enviadas) == 1
    assert "Reseña negativa #2" in alertas_enviadas[0]


def test_resena_demasiado_corta_lanza_error():
    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "neutro", "aspectos": [], "resumen": "test"}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
    try:
        analizador.analizar(3, "Corto")
        assert False, "Debe lanzar ValueError"
    except ValueError as e:
        assert "corta" in str(e).lower()


def test_repositorio_memoria_guarda_analisis():
    repo = RepositorioMemoria()
    repo.guardar(1, {"sentimiento": "positivo", "aspectos": ["calidad"], "resumen": "Bueno"})
    assert len(repo.analisis) == 1
    assert repo.analisis[0]["resena_id"] == 1
    assert repo.analisis[0]["sentimiento"] == "positivo"


# ============================================================
# Parte 4 — OCP (adicional)
# ============================================================

def test_formato_markdown_sin_modificar_clases_existentes():
    from reportes import FORMATOS, GeneradorReporte, ReporteMarkdown
    assert "md" in FORMATOS
    assert ReporteMarkdown.__bases__[0] == GeneradorReporte


def test_todos_los_reportes_generan_string():
    from reportes import FORMATOS
    resenas = [
        {"id": 1, "producto": "Teclado", "puntuacion": 5, "sentimiento": "positivo"},
        {"id": 2, "producto": "Ratón", "puntuacion": 2, "sentimiento": "negativo"},
    ]
    for fmt, cls in FORMATOS.items():
        resultado = cls().generar(resenas)
        assert isinstance(resultado, str)
        assert len(resultado) > 0
