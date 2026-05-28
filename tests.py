from tempfile import TemporaryDirectory

from almacenamiento import (
    AlmacenamientoConCache,
    AlmacenamientoLocal,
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


CONFIG_LIMPIEZA = {
    "lowercase": True,
    "strip_special": True,
    "max_length": 50,
    "min_palabras": 3,
}


def test_limpiar_resena():
    assert (
        limpiar_resena("  Muy BUENO el producto!!!  ", CONFIG_LIMPIEZA)[
            "procesado"
        ]
        == "muy bueno el producto"
    )
    assert limpiar_resena("ok", CONFIG_LIMPIEZA)["valido"] is False
    assert limpiar_resena("A" * 100, CONFIG_LIMPIEZA)["procesado"] == "a" * 50


def contrato_almacenamiento(storage):
    storage.guardar("test.bin", b"datos")
    assert storage.obtener("test.bin") == b"datos"

    try:
        storage.obtener("no_existe.bin")
        assert False, "Debe lanzar FileNotFoundError"
    except FileNotFoundError:
        pass

    assert storage.eliminar("test.bin") is True
    assert storage.eliminar("no_existe.bin") is False


def test_contrato_almacenamiento_local():
    with TemporaryDirectory() as directorio:
        contrato_almacenamiento(AlmacenamientoLocal(directorio))


def test_contrato_almacenamiento_con_cache():
    with TemporaryDirectory() as directorio:
        storage = AlmacenamientoConCache(AlmacenamientoLocal(directorio))
        contrato_almacenamiento(storage)


def test_procesar_adjuntos_no_necesita_checks_especiales():
    with TemporaryDirectory() as directorio:
        storage = AlmacenamientoLocal(directorio)
        storage.guardar("foto.bin", b"abc")

        assert procesar_adjuntos(storage, ["foto.bin", "missing.bin"]) == {
            "foto.bin": "3_bytes",
            "missing.bin": "no_encontrado",
        }


def crear_analizador_para_test(respuesta_llm: dict, alertas: AlertaConsola):
    return AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock(respuesta_llm),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )


def test_resena_positiva_no_genera_alerta():
    alertas = AlertaConsola()
    alertas_enviadas = []

    def registrar_alerta(mensaje):
        alertas_enviadas.append(mensaje)

    alertas.enviar_alerta = registrar_alerta

    analizador = crear_analizador_para_test(
        {"sentimiento": "positivo", "aspectos": ["calidad"], "resumen": "Muy bueno"},
        alertas,
    )

    analizador.analizar(1, "El producto es excelente, muy recomendable")
    assert len(alertas_enviadas) == 0


def test_resena_negativa_genera_alerta():
    alertas = AlertaConsola()
    alertas_enviadas = []

    def registrar_alerta(mensaje):
        alertas_enviadas.append(mensaje)

    alertas.enviar_alerta = registrar_alerta

    analizador = crear_analizador_para_test(
        {"sentimiento": "negativo", "aspectos": ["envio"], "resumen": "Llegó tarde"},
        alertas,
    )

    resultado = analizador.analizar(2, "El producto llegó tarde y en mal estado")
    assert resultado["sentimiento"] == "negativo"
    assert len(alertas_enviadas) == 1
    assert "Reseña negativa #2" in alertas_enviadas[0]


def test_resena_demasiado_corta_lanza_error():
    analizador = crear_analizador_para_test(
        {"sentimiento": "positivo", "aspectos": [], "resumen": "Ok"},
        AlertaConsola(),
    )

    try:
        analizador.analizar(3, "ok")
        assert False, "Debe lanzar ValueError"
    except ValueError:
        pass


def ejecutar_tests():
    tests = [
        test_limpiar_resena,
        test_contrato_almacenamiento_local,
        test_contrato_almacenamiento_con_cache,
        test_procesar_adjuntos_no_necesita_checks_especiales,
        test_resena_positiva_no_genera_alerta,
        test_resena_negativa_genera_alerta,
        test_resena_demasiado_corta_lanza_error,
    ]

    for test in tests:
        test()


if __name__ == "__main__":
    ejecutar_tests()
    print("Todos los tests pasaron")
