from abc import ABC, abstractmethod
from pathlib import Path


class AlmacenamientoLectura(ABC):
    @abstractmethod
    def obtener(self, nombre: str) -> bytes: ...

    @abstractmethod
    def listar(self) -> list[str]: ...


class AlmacenamientoEscritura(AlmacenamientoLectura):
    @abstractmethod
    def guardar(self, nombre: str, contenido: bytes) -> str: ...

    @abstractmethod
    def eliminar(self, nombre: str) -> bool: ...


Almacenamiento = AlmacenamientoEscritura


class AlmacenamientoLocal(AlmacenamientoEscritura):
    def __init__(self, directorio: str):
        self.directorio = Path(directorio)
        self.directorio.mkdir(parents=True, exist_ok=True)

    def guardar(self, nombre: str, contenido: bytes) -> str:
        ruta = self.directorio / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(contenido)
        return str(ruta)

    def obtener(self, nombre: str) -> bytes:
        ruta = self.directorio / nombre
        if not ruta.exists():
            raise FileNotFoundError(f"{nombre} no encontrado")
        return ruta.read_bytes()

    def eliminar(self, nombre: str) -> bool:
        ruta = self.directorio / nombre
        if not ruta.exists():
            return False
        ruta.unlink()
        return True

    def listar(self) -> list[str]:
        return [ruta.name for ruta in self.directorio.iterdir() if ruta.is_file()]


class AlmacenamientoSoloLectura(AlmacenamientoLectura):
    def __init__(self, directorio: str):
        self.directorio = Path(directorio)

    def obtener(self, nombre: str) -> bytes:
        ruta = self.directorio / nombre
        if not ruta.exists():
            raise FileNotFoundError(f"{nombre} no encontrado")
        return ruta.read_bytes()

    def listar(self) -> list[str]:
        return [ruta.name for ruta in self.directorio.iterdir() if ruta.is_file()]


class AlmacenamientoConCache(AlmacenamientoEscritura):
    def __init__(self, base: AlmacenamientoEscritura):
        self.base = base
        self.cache: dict[str, bytes] = {}

    def guardar(self, nombre: str, contenido: bytes) -> str:
        self.cache[nombre] = contenido
        return self.base.guardar(nombre, contenido)

    def obtener(self, nombre: str) -> bytes:
        if nombre not in self.cache:
            self.cache[nombre] = self.base.obtener(nombre)
        return self.cache[nombre]

    def eliminar(self, nombre: str) -> bool:
        self.cache.pop(nombre, None)
        return self.base.eliminar(nombre)

    def listar(self) -> list[str]:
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
