"""Parte 5 — LSP: jerarquía de almacenamiento de adjuntos.

Problemas del diseño original (violaciones de Liskov):

- `AlmacenamientoSoloLectura.guardar` / `.eliminar` lanzaban `PermissionError`.
  Heredaban de `Almacenamiento` (que promete poder escribir) pero rompían ese
  contrato: un cliente que recibía un `Almacenamiento` no podía sustituirlo por
  un `AlmacenamientoSoloLectura` sin que explotara.

- `AlmacenamientoConCache.obtener` cambiaba el tipo de retorno a `bytes | None`
  y devolvía `None` en lugar de relanzar `FileNotFoundError`, debilitando la
  postcondición del método base.

Solución: separar la interfaz de LECTURA de la de ESCRITURA. Quien solo lee
depende de `AlmacenamientoLectura`; quien además escribe depende de
`AlmacenamientoEscritura`. Así `AlmacenamientoSoloLectura` es un
`AlmacenamientoLectura` legítimo y nadie lo trata como escribible.
"""

from abc import ABC, abstractmethod
from pathlib import Path


class AlmacenamientoLectura(ABC):
    @abstractmethod
    def obtener(self, nombre: str) -> bytes:
        """Devuelve el contenido. Lanza FileNotFoundError si no existe."""
        ...

    @abstractmethod
    def listar(self) -> list[str]: ...


class AlmacenamientoEscritura(AlmacenamientoLectura):
    @abstractmethod
    def guardar(self, nombre: str, contenido: bytes) -> str: ...

    @abstractmethod
    def eliminar(self, nombre: str) -> bool:
        """True si eliminó, False si no existía."""
        ...


class AlmacenamientoLocal(AlmacenamientoEscritura):
    def __init__(self, directorio: str):
        self.directorio = Path(directorio)
        self.directorio.mkdir(exist_ok=True, parents=True)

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
    """Para recursos estáticos del sistema (logos, plantillas).

    Solo implementa la interfaz de lectura: no promete escribir, así que nunca
    aparece donde se espera un `AlmacenamientoEscritura` y no viola LSP.
    """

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
        self.cache: dict[str, bytes] = {}

    def guardar(self, nombre: str, contenido: bytes) -> str:
        self.cache[nombre] = contenido
        return self.base.guardar(nombre, contenido)

    def obtener(self, nombre: str) -> bytes:
        if nombre in self.cache:
            return self.cache[nombre]
        datos = self.base.obtener(nombre)  # propaga FileNotFoundError, nunca None
        self.cache[nombre] = datos
        return datos

    def eliminar(self, nombre: str) -> bool:
        self.cache.pop(nombre, None)
        return self.base.eliminar(nombre)

    def listar(self) -> list[str]:
        return self.base.listar()


def procesar_adjuntos(storage: AlmacenamientoLectura, nombres: list[str]) -> dict:
    """Funciona con CUALQUIER almacenamiento de lectura, sin checks por tipo."""
    resultados = {}
    for nombre in nombres:
        try:
            contenido = storage.obtener(nombre)
            resultados[nombre] = f"{len(contenido)}_bytes"
        except FileNotFoundError:
            resultados[nombre] = "no_encontrado"
    return resultados
