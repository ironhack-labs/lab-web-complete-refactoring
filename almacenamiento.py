# PARTE 5 — LSP: Liskov Substitution Principle
#
# ANTES: AlmacenamientoSoloLectura hereda Almacenamiento
#        pero lanza PermissionError en guardar/eliminar.
#        → procesar_adjuntos necesita catch especiales.
#        → el código cliente NO puede tratar todo como Almacenamiento.
#
# REGLA LSP: cualquier subclase debe poder sustituir a su padre
#            SIN que el código cliente lo note.
#
# SOLUCIÓN: separar la jerarquía en dos contratos independientes.
# ============================================================

from abc import ABC, abstractmethod
from pathlib import Path


# ── CONTRATO SOLO LECTURA ────────────────────────────────────
# Solo los métodos que tienen sentido en un almacenamiento de lectura.
# No hay guardar, no hay eliminar. No hay NotImplementedError.
class AlmacenamientoLectura(ABC):
    """
    Contrato para almacenamientos de solo lectura.

    Casos de uso: logos, plantillas, recursos estáticos del sistema.
    ISP aplicado: la interfaz es exactamente lo que el cliente necesita.
    """

    @abstractmethod
    def obtener(self, nombre: str) -> bytes:
        """Lanza FileNotFoundError si el archivo no existe."""
        ...

    @abstractmethod
    def listar(self) -> list[str]:
        """Devuelve la lista de nombres de archivo disponibles."""
        ...


# ── CONTRATO LECTURA/ESCRITURA ───────────────────────────────
# Hereda de Lectura (puede leer) y añade escritura.
# LSP: AlmacenamientoEscritura ES-UN AlmacenamientoLectura.
class AlmacenamientoEscritura(AlmacenamientoLectura):
    """
    Contrato para almacenamientos de lectura y escritura.

    Cualquier implementación DEBE cumplir el contrato completo:
    - guardar → devuelve la ruta/URL del archivo guardado
    - obtener → lanza FileNotFoundError (NUNCA devuelve None)
    - eliminar → True si eliminó, False si no existía (NUNCA lanza)
    - listar  → lista de nombres
    """

    @abstractmethod
    def guardar(self, nombre: str, contenido: bytes) -> str:
        """Guarda el archivo y devuelve su ruta/URL."""
        ...

    @abstractmethod
    def eliminar(self, nombre: str) -> bool:
        """True si eliminó, False si no existía. Nunca lanza excepción."""
        ...


# ── IMPLEMENTACIÓN: almacenamiento local ─────────────────────
class AlmacenamientoLocal(AlmacenamientoEscritura):
    """
    Almacena archivos en disco local.
    Implementa el contrato completo de AlmacenamientoEscritura.
    """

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
            raise FileNotFoundError(f"{nombre} no encontrado")  # contrato cumplido
        return ruta.read_bytes()

    def eliminar(self, nombre: str) -> bool:
        ruta = self.directorio / nombre
        if ruta.exists():
            ruta.unlink()
            return True
        return False   # no existía → False, sin excepción

    def listar(self) -> list[str]:
        return [f.name for f in self.directorio.iterdir() if f.is_file()]


# ── IMPLEMENTACIÓN: solo lectura ─────────────────────────────
# Ahora solo implementa AlmacenamientoLectura.
# No tiene guardar ni eliminar → no puede violar LSP.
class AlmacenamientoSoloLectura(AlmacenamientoLectura):
    """
    Para recursos estáticos: logos, plantillas, certificados.

    LSP: implementa SOLO los métodos que puede cumplir.
    No hereda escritura, así no hay contrato que violar.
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


# ── IMPLEMENTACIÓN: caché en memoria ─────────────────────────
class AlmacenamientoConCache(AlmacenamientoEscritura):
    """
    Decorador que añade caché en memoria a cualquier AlmacenamientoEscritura.

    Patrón Decorator: envuelve otro Almacenamiento sin cambiar su interfaz.
    LSP: cumple el mismo contrato que AlmacenamientoEscritura.
    """

    def __init__(self, base: AlmacenamientoEscritura):
        self._base = base
        self._cache: dict[str, bytes] = {}

    def guardar(self, nombre: str, contenido: bytes) -> str:
        self._cache[nombre] = contenido
        return self._base.guardar(nombre, contenido)

    def obtener(self, nombre: str) -> bytes:
        if nombre in self._cache:
            return self._cache[nombre]
        # LSP CUMPLIDO: si no existe en base, se propaga FileNotFoundError.
        # NUNCA devuelve None. El llamador puede asumir: datos o excepción.
        datos = self._base.obtener(nombre)   # lanza FileNotFoundError si no existe
        self._cache[nombre] = datos
        return datos

    def eliminar(self, nombre: str) -> bool:
        self._cache.pop(nombre, None)
        return self._base.eliminar(nombre)

    def listar(self) -> list[str]:
        return self._base.listar()


# ── FUNCIÓN CLIENTE: sin checks especiales ───────────────────
# LSP en acción: procesar_adjuntos recibe AlmacenamientoEscritura
# y SOLO maneja FileNotFoundError (el único error del contrato).
# No hay isinstance, no hay catch de PermissionError.
def procesar_adjuntos(storage: AlmacenamientoEscritura, nombres: list[str]) -> dict:
    """
    Procesa adjuntos usando cualquier AlmacenamientoEscritura.

    Gracias a LSP, esta función no necesita saber
    qué implementación concreta recibe.
    """
    resultados = {}
    for nombre in nombres:
        try:
            contenido = storage.obtener(nombre)
            resultados[nombre] = f"{len(contenido)}_bytes"
        except FileNotFoundError:
            resultados[nombre] = "no_encontrado"
        # ← SIN catch de PermissionError: no es parte del contrato
        # ← SIN check de None: el contrato garantiza que nunca llega None
    return resultados


# ── BONUS: AlmacenamientoS3 ───────────────────────────────────
# Para implementar S3 en producción:
# class AlmacenamientoS3(AlmacenamientoEscritura):
#     def __init__(self, bucket: str):
#         import boto3
#         self._s3 = boto3.client("s3")
#         self._bucket = bucket
#
#     def guardar(self, nombre, contenido):
#         self._s3.put_object(Bucket=self._bucket, Key=nombre, Body=contenido)
#         return f"s3://{self._bucket}/{nombre}"
#     ...
# procesar_adjuntos(AlmacenamientoS3("mi-bucket"), archivos)  ← funciona sin cambios