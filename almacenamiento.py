"""
Parte 5 — LSP: jerarquía de almacenamiento corregida.

Violaciones originales:
  1. AlmacenamientoSoloLectura.guardar() lanzaba PermissionError
     → rompe el contrato de Almacenamiento (cualquier caller espera poder guardar)
  2. AlmacenamientoSoloLectura.eliminar() lanzaba PermissionError — ídem
  3. AlmacenamientoConCache.obtener() devolvía None en vez de lanzar FileNotFoundError
     → el tipo de retorno diverge del contrato; los callers no pueden confiar en el valor

Solución: separar la jerarquía en dos ramas según capacidad real.
  AlmacenamientoLectura  — solo obtener / listar
  AlmacenamientoEscritura — hereda Lectura + guardar / eliminar
"""

from abc import ABC, abstractmethod
from pathlib import Path


# ──────────────────────────────────────────────────────────────
# Contratos separados — sin métodos que una subclase no pueda cumplir
# ──────────────────────────────────────────────────────────────

class AlmacenamientoLectura(ABC):
    @abstractmethod
    def obtener(self, nombre: str) -> bytes: ...  # lanza FileNotFoundError si no existe

    @abstractmethod
    def listar(self) -> list[str]: ...


class AlmacenamientoEscritura(AlmacenamientoLectura):
    @abstractmethod
    def guardar(self, nombre: str, contenido: bytes) -> str: ...

    @abstractmethod
    def eliminar(self, nombre: str) -> bool: ...  # True si eliminó, False si no existía


# ──────────────────────────────────────────────────────────────
# Implementaciones — cada una cumple su contrato al 100%
# ──────────────────────────────────────────────────────────────

class AlmacenamientoLocal(AlmacenamientoEscritura):
    def __init__(self, directorio: str):
        self.directorio = Path(directorio)
        self.directorio.mkdir(exist_ok=True)

    def guardar(self, nombre: str, contenido: bytes) -> str:
        ruta = self.directorio / nombre
        ruta.write_bytes(contenido)
        return str(ruta)

    def obtener(self, nombre: str) -> bytes:
        ruta = self.directorio / nombre
        if not ruta.exists():
            raise FileNotFoundError(f"{nombre} no encontrado")
        return ruta.read_bytes()

    def eliminar(self, nombre: str) -> bool:
        ruta = self.directorio / nombre
        if ruta.exists():
            ruta.unlink()
            return True
        return False

    def listar(self) -> list[str]:
        return [f.name for f in self.directorio.iterdir() if f.is_file()]


class AlmacenamientoSoloLectura(AlmacenamientoLectura):
    """Recursos estáticos del sistema (logos, plantillas) — no necesita guardar ni eliminar."""

    def __init__(self, directorio: str):
        self.directorio = Path(directorio)

    def obtener(self, nombre: str) -> bytes:
        ruta = self.directorio / nombre
        if not ruta.exists():
            raise FileNotFoundError(f"{nombre} no encontrado")
        return ruta.read_bytes()

    def listar(self) -> list[str]:
        return [f.name for f in self.directorio.iterdir() if f.is_file()]


class AlmacenamientoConCache(AlmacenamientoEscritura):
    def __init__(self, base: AlmacenamientoEscritura):
        self.base = base
        self._cache: dict[str, bytes] = {}

    def guardar(self, nombre: str, contenido: bytes) -> str:
        self._cache[nombre] = contenido
        return self.base.guardar(nombre, contenido)

    def obtener(self, nombre: str) -> bytes:
        if nombre in self._cache:
            return self._cache[nombre]
        datos = self.base.obtener(nombre)  # propaga FileNotFoundError — nunca devuelve None
        self._cache[nombre] = datos
        return datos

    def eliminar(self, nombre: str) -> bool:
        self._cache.pop(nombre, None)
        return self.base.eliminar(nombre)

    def listar(self) -> list[str]:
        return self.base.listar()


# ──────────────────────────────────────────────────────────────
# Bonus — AlmacenamientoS3 (esqueleto, requiere boto3)
# ──────────────────────────────────────────────────────────────

class AlmacenamientoS3(AlmacenamientoEscritura):
    def __init__(self, bucket: str, prefijo: str = ""):
        self.bucket = bucket
        self.prefijo = prefijo
        # import boto3; self._s3 = boto3.client("s3")

    def guardar(self, nombre: str, contenido: bytes) -> str:
        key = f"{self.prefijo}{nombre}"
        # self._s3.put_object(Bucket=self.bucket, Key=key, Body=contenido)
        return f"s3://{self.bucket}/{key}"

    def obtener(self, nombre: str) -> bytes:
        key = f"{self.prefijo}{nombre}"
        try:
            # response = self._s3.get_object(Bucket=self.bucket, Key=key)
            # return response["Body"].read()
            raise FileNotFoundError(f"{nombre} no encontrado en S3")
        except Exception:
            raise FileNotFoundError(f"{nombre} no encontrado en S3")

    def eliminar(self, nombre: str) -> bool:
        key = f"{self.prefijo}{nombre}"
        # self._s3.delete_object(Bucket=self.bucket, Key=key)
        return True

    def listar(self) -> list[str]:
        # paginator = self._s3.get_paginator("list_objects_v2")
        # return [obj["Key"].removeprefix(self.prefijo) for page in paginator.paginate(...) for obj in page.get("Contents", [])]
        return []


# ──────────────────────────────────────────────────────────────
# Función que funciona con CUALQUIER AlmacenamientoLectura
# Sin checks de tipo, sin catch de PermissionError
# ──────────────────────────────────────────────────────────────

def procesar_adjuntos(storage: AlmacenamientoLectura, nombres: list[str]) -> dict:
    resultados = {}
    for nombre in nombres:
        try:
            contenido = storage.obtener(nombre)
            resultados[nombre] = f"{len(contenido)}_bytes"
        except FileNotFoundError:
            resultados[nombre] = "no_encontrado"
    return resultados
