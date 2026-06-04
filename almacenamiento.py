from abc import ABC, abstractmethod
from pathlib import Path

class AlmacenamientoLectura(ABC):
    @abstractmethod
    def obtener(self, nombre: str) -> bytes:
        """Lanza FileNotFoundError si no existe"""
        pass

    @abstractmethod
    def listar(self) -> list[str]:
        pass

class AlmacenamientoEscritura(AlmacenamientoLectura):
    @abstractmethod
    def guardar(self, nombre: str, contenido: bytes) -> str:
        pass
        
    @abstractmethod
    def eliminar(self, nombre: str) -> bool:
        """Retorna True si eliminó, False si no existía"""
        pass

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
        self.cache = {}

    def guardar(self, nombre: str, contenido: bytes) -> str:
        self.cache[nombre] = contenido
        return self.base.guardar(nombre, contenido)

    def obtener(self, nombre: str) -> bytes:
        if nombre in self.cache:
            return self.cache[nombre]
        
        # Si no existe, dejará propagar correctamente el FileNotFoundError de self.base
        datos = self.base.obtener(nombre)
        self.cache[nombre] = datos
        return datos

    def eliminar(self, nombre: str) -> bool:
        self.cache.pop(nombre, None)
        return self.base.eliminar(nombre)

    def listar(self) -> list[str]:
        return self.base.listar()


class AlmacenamientoS3(AlmacenamientoEscritura):
    def __init__(self, bucket: str):
        self.bucket = bucket
        # En producción aquí se inicializaría el cliente boto3

    def guardar(self, nombre: str, contenido: bytes) -> str:
        # Lógica para subir a S3
        return f"s3://{self.bucket}/{nombre}"

    def obtener(self, nombre: str) -> bytes:
        # Simulamos la descarga y mantenemos el contrato LSP
        raise FileNotFoundError(f"{nombre} no encontrado en S3")

    def eliminar(self, nombre: str) -> bool:
        return False

    def listar(self) -> list[str]:
        return []

def procesar_adjuntos(storage: AlmacenamientoLectura, nombres: list[str]) -> dict:
    resultados = {}
    for nombre in nombres:
        try:
            contenido = storage.obtener(nombre)
            resultados[nombre] = f"{len(contenido)}_bytes"
        except FileNotFoundError:
            resultados[nombre] = "no_encontrado"
    return resultados