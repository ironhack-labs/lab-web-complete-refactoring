# -*- coding: utf-8 -*-
"""
Tests de verificacion -- partes 1, 5 y 7.
Ejecutar: python tests.py
"""

import sys
import tempfile

# Forzar UTF-8 en la salida de la consola Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")


# ──────────────────────────────────────────────────────────────
# Parte 1 — KISS: procesador
# ──────────────────────────────────────────────────────────────

def test_procesador():
    from procesador import limpiar_resena

    config = {"lowercase": True, "strip_special": True, "max_length": 50, "min_palabras": 3}

    assert limpiar_resena("  Muy BUENO el producto!!!  ", config)["procesado"] == "muy bueno el producto"
    assert limpiar_resena("ok", config)["valido"] == False
    assert limpiar_resena("A" * 100, config)["procesado"] == "a" * 50

    print("[OK] Parte 1 - KISS: todos los tests pasan")


# ──────────────────────────────────────────────────────────────
# Parte 5 — LSP: contrato de almacenamiento
# ──────────────────────────────────────────────────────────────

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
    from almacenamiento import AlmacenamientoLocal, AlmacenamientoConCache, procesar_adjuntos

    with tempfile.TemporaryDirectory() as tmpdir:
        local = AlmacenamientoLocal(tmpdir)
        test_contrato_almacenamiento(local)
        print("[OK] Parte 5 - LSP: AlmacenamientoLocal pasa el contrato")

    with tempfile.TemporaryDirectory() as tmpdir:
        local = AlmacenamientoLocal(tmpdir)
        cache = AlmacenamientoConCache(local)
        test_contrato_almacenamiento(cache)
        print("[OK] Parte 5 - LSP: AlmacenamientoConCache pasa el contrato")

    with tempfile.TemporaryDirectory() as tmpdir:
        storage = AlmacenamientoLocal(tmpdir)
        storage.guardar("a.bin", b"hola")
        resultado = procesar_adjuntos(storage, ["a.bin", "no_existe.bin"])
        assert resultado["a.bin"] == "4_bytes"
        assert resultado["no_existe.bin"] == "no_encontrado"
        print("[OK] Parte 5 - LSP: procesar_adjuntos funciona sin checks de tipo")


# ──────────────────────────────────────────────────────────────
# Parte 7 — DIP: tests sin API key ni SMTP
# ──────────────────────────────────────────────────────────────

def test_resena_positiva_no_genera_alerta():
    from analizador import AnalizadorResenas, ValidadorTexto, ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola

    alertas = AlertaConsola()
    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "positivo", "aspectos": ["calidad"], "resumen": "Muy bueno"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(1, "El producto es excelente, muy recomendable")
    assert len(alertas.alertas_enviadas) == 0
    print("[OK] Parte 7 - DIP: resena positiva no genera alerta")


def test_resena_negativa_genera_alerta():
    from analizador import AnalizadorResenas, ValidadorTexto, ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola

    alertas = AlertaConsola()
    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "negativo", "aspectos": ["envio"], "resumen": "Llego roto"}),
        repo=RepositorioMemoria(),
        alertas=alertas,
        auditor=AuditorConsola(),
    )
    analizador.analizar(2, "El producto llego completamente roto, muy decepcionante")
    assert len(alertas.alertas_enviadas) == 1
    print("[OK] Parte 7 - DIP: resena negativa genera alerta")


def test_resena_demasiado_corta_lanza_error():
    from analizador import AnalizadorResenas, ValidadorTexto, ClienteMock, RepositorioMemoria, AlertaConsola, AuditorConsola

    analizador = AnalizadorResenas(
        validador=ValidadorTexto(),
        llm=ClienteMock({"sentimiento": "neutro", "aspectos": [], "resumen": "ok"}),
        repo=RepositorioMemoria(),
        alertas=AlertaConsola(),
        auditor=AuditorConsola(),
    )
    try:
        analizador.analizar(3, "corto")
        assert False, "Debe lanzar ValueError"
    except ValueError as e:
        assert "corta" in str(e)
    print("[OK] Parte 7 - DIP: resena demasiado corta lanza ValueError")


# ──────────────────────────────────────────────────────────────
# Parte 4 — OCP: reportes
# ──────────────────────────────────────────────────────────────

def test_reportes():
    from reportes import generar_reporte, FORMATOS

    resenas = [
        {"id": 1, "producto": "Teclado Pro", "puntuacion": 5, "sentimiento": "positivo"},
        {"id": 2, "producto": "Raton Basic", "puntuacion": 2, "sentimiento": "negativo"},
    ]

    assert "Teclado Pro" in generar_reporte(resenas, "csv")
    assert '"puntuacion_media"' in generar_reporte(resenas, "json")
    assert "REPORTE" in generar_reporte(resenas, "txt")
    assert "# Reporte" in generar_reporte(resenas, "md")
    assert set(FORMATOS.keys()) == {"csv", "json", "txt", "md"}

    print("[OK] Parte 4 - OCP: todos los formatos de reporte funcionan")


# ──────────────────────────────────────────────────────────────
# Runner
# ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n=== Tests del sistema de resenas ===\n")

    test_procesador()
    test_almacenamiento()
    test_resena_positiva_no_genera_alerta()
    test_resena_negativa_genera_alerta()
    test_resena_demasiado_corta_lanza_error()
    test_reportes()

    print("\n[PASS] Todos los tests pasaron.\n")
