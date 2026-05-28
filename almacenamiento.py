from abc import ABC, abstractmethod
from pathlib import Path
from typing import List

try:
    import boto3
except Exception:
    boto3 = None


class AlmacenamientoLectura(ABC):
    @abstractmethod
    def obtener(self, nombre: str) -> bytes: ...

    @abstractmethod
    def listar(self) -> List[str]: ...


class AlmacenamientoEscritura(AlmacenamientoLectura):
    @abstractmethod
    def guardar(self, nombre: str, contenido: bytes) -> str: ...

    @abstractmethod
    def eliminar(self, nombre: str) -> bool: ...


class AlmacenamientoLocal(AlmacenamientoEscritura):
    def __init__(self, directorio: str):
        self.directorio = Path(directorio)
        self.directorio.mkdir(parents=True, exist_ok=True)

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

    def listar(self) -> List[str]:
        return [f.name for f in self.directorio.iterdir() if f.is_file()]


class AlmacenamientoSoloLectura(AlmacenamientoLectura):
    """Para recursos estáticos del sistema (logos, plantillas)."""
    def __init__(self, directorio: str):
        self.directorio = Path(directorio)

    def obtener(self, nombre: str) -> bytes:
        ruta = self.directorio / nombre
        if not ruta.exists():
            raise FileNotFoundError(f"{nombre} no encontrado")
        return ruta.read_bytes()

    def listar(self) -> List[str]:
        return [f.name for f in self.directorio.iterdir() if f.is_file()]


class AlmacenamientoConCache(AlmacenamientoEscritura):
    def __init__(self, base: AlmacenamientoEscritura):
        self.base = base
        self.cache: dict[str, bytes] = {}

    def guardar(self, nombre: str, contenido: bytes) -> str:
        self.cache[nombre] = contenido
        return self.base.guardar(nombre, contenido)

    def obtener(self, nombre: str) -> bytes:
        if nombre in self.cache:
            return self.cache[nombre]
        datos = self.base.obtener(nombre)  # debe lanzar FileNotFoundError si no existe
        self.cache[nombre] = datos
        return datos

    def eliminar(self, nombre: str) -> bool:
        self.cache.pop(nombre, None)
        return self.base.eliminar(nombre)

    def listar(self) -> List[str]:
        return self.base.listar()


def procesar_adjuntos(storage: AlmacenamientoLectura, nombres: list[str]) -> dict:
    resultados = {}
    for nombre in nombres:
        try:
            contenido = storage.obtener(nombre)
            resultados[nombre] = f"{len(contenido)}_bytes"
        except FileNotFoundError:
            resultados[nombre] = "no_encontrado"
    return resultados


class AlmacenamientoS3(AlmacenamientoEscritura):
    def __init__(self, bucket: str, prefix: str = ""):
        if boto3 is None:
            raise RuntimeError("boto3 no está disponible")
        self.s3 = boto3.client("s3")
        self.bucket = bucket
        self.prefix = prefix.rstrip("/")

    def _key(self, nombre: str) -> str:
        return f"{self.prefix}/{nombre}" if self.prefix else nombre

    def guardar(self, nombre: str, contenido: bytes) -> str:
        key = self._key(nombre)
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=contenido)
        return f"s3://{self.bucket}/{key}"

    def obtener(self, nombre: str) -> bytes:
        key = self._key(nombre)
        try:
            resp = self.s3.get_object(Bucket=self.bucket, Key=key)
            return resp["Body"].read()
        except self.s3.exceptions.NoSuchKey:
            raise FileNotFoundError(f"{nombre} no encontrado")

    def eliminar(self, nombre: str) -> bool:
        key = self._key(nombre)
        self.s3.delete_object(Bucket=self.bucket, Key=key)
        return True

    def listar(self) -> List[str]:
        paginator = self.s3.get_paginator("list_objects_v2")
        pref = self.prefix + "/" if self.prefix else ""
        keys = []
        for page in paginator.paginate(Bucket=self.bucket, Prefix=pref):
            for obj in page.get("Contents", []):
                keys.append(obj["Key"].removeprefix(pref))
        return keys
