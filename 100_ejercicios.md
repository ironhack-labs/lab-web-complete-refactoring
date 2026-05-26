# Ejercicios D2 — Buenas Prácticas

## Ejercicio 1: Detecta el principio violado

Para cada fragmento de código, identifica qué principio viola y reescríbelo correctamente.

### 1a

```python
def procesar_datos_usuario(datos):
    nombre = datos["nombre"].strip().title()
    email = datos["email"].lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Email inválido")
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO usuarios (nombre, email) VALUES (%s, %s)", (nombre, email))
    conn.commit()
    requests.post("https://api.mailchimp.com/...", json={"email": email})
    return {"nombre": nombre, "email": email, "creado": True}
```

**Principio violado: SRP** — la función tiene 4 responsabilidades distintas: formatear datos, validar el email, persistir en BD y llamar a una API externa. Si cambia el proveedor de email marketing, la BD o la lógica de validación, hay que tocar la misma función.

**Solución:**

```python
def normalizar_datos(datos: dict) -> dict:
    return {
        "nombre": datos["nombre"].strip().title(),
        "email": datos["email"].lower(),
    }

def validar_email(email: str) -> None:
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Email inválido")

def guardar_usuario(nombre: str, email: str) -> None:
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO usuarios (nombre, email) VALUES (%s, %s)", (nombre, email))
    conn.commit()
    conn.close()

def suscribir_a_mailchimp(email: str) -> None:
    requests.post("https://api.mailchimp.com/...", json={"email": email})

def procesar_datos_usuario(datos: dict) -> dict:
    usuario = normalizar_datos(datos)
    validar_email(usuario["email"])
    guardar_usuario(usuario["nombre"], usuario["email"])
    suscribir_a_mailchimp(usuario["email"])
    return {**usuario, "creado": True}
```

### 1b

```python
class Notificador:
    def notificar(self, tipo: str, mensaje: str, destino: str):
        if tipo == "email":
            smtplib.SMTP("smtp.gmail.com").sendmail("app@app.com", destino, mensaje)
        elif tipo == "sms":
            twilio.send(destino, mensaje)
        elif tipo == "push":
            firebase.notify(destino, mensaje)
        # cada nuevo canal requiere modificar esta función
```

**Principio violado: OCP** — añadir un canal nuevo (Slack, WhatsApp…) obliga a modificar `Notificador` y arriesgarse a romper los canales que ya funcionan.

**Solución:**

```python
from abc import ABC, abstractmethod

class CanalNotificacion(ABC):
    @abstractmethod
    def enviar(self, destino: str, mensaje: str) -> None: ...

class CanalEmail(CanalNotificacion):
    def enviar(self, destino: str, mensaje: str) -> None:
        smtplib.SMTP("smtp.gmail.com").sendmail("app@app.com", destino, mensaje)

class CanalSMS(CanalNotificacion):
    def enviar(self, destino: str, mensaje: str) -> None:
        twilio.send(destino, mensaje)

class CanalPush(CanalNotificacion):
    def enviar(self, destino: str, mensaje: str) -> None:
        firebase.notify(destino, mensaje)

class CanalSlack(CanalNotificacion):  # nuevo canal sin tocar nada anterior
    def enviar(self, destino: str, mensaje: str) -> None:
        slack.post(destino, mensaje)

class Notificador:
    def __init__(self, canal: CanalNotificacion):
        self.canal = canal

    def notificar(self, destino: str, mensaje: str) -> None:
        self.canal.enviar(destino, mensaje)
```

### 1c

```python
class Animal:
    def hacer_sonido(self) -> str:
        return "..."

class Pez(Animal):
    def hacer_sonido(self) -> str:
        raise NotImplementedError("Los peces no hacen sonidos audibles")

def anunciar_animales(animales: list[Animal]):
    for a in animales:
        print(a.hacer_sonido())  # explota con Pez
```

**Principio violado: LSP** — `Pez` no puede sustituir a `Animal` porque rompe el contrato: donde se espera un `str` de vuelta, `Pez` lanza una excepción. La función `anunciar_animales` explota al recibir un `Pez`.

**Solución:**

```python
from abc import ABC, abstractmethod

class Animal(ABC):
    @abstractmethod
    def describirse(self) -> str: ...  # contrato que TODOS los animales cumplen

class AnimalSonoro(Animal):
    @abstractmethod
    def hacer_sonido(self) -> str: ...

    def describirse(self) -> str:
        return self.hacer_sonido()

class AnimalSilencioso(Animal):
    def describirse(self) -> str:
        return "(silencio)"

class Perro(AnimalSonoro):
    def hacer_sonido(self) -> str:
        return "Guau"

class Gato(AnimalSonoro):
    def hacer_sonido(self) -> str:
        return "Miau"

class Pez(AnimalSilencioso):
    pass  # no necesita implementar hacer_sonido

def anunciar_animales(animales: list[Animal]):
    for a in animales:
        print(a.describirse())  # nunca explota — LSP cumplido
```

---

## Ejercicio 2: Refactoriza con DRY

Este código tiene 4 endpoints de FastAPI que repiten la misma validación de permisos. Extrae la lógica duplicada en un único lugar (puede ser una función, un decorador, o un `Depends`).

```python
@app.get("/admin/usuarios")
def listar_usuarios(token: str):
    if not token or token not in tokens_validos:
        raise HTTPException(403, "Sin permisos")
    if tokens_validos[token]["rol"] != "admin":
        raise HTTPException(403, "Solo admins")
    return db.listar_usuarios()

@app.delete("/admin/usuarios/{id}")
def eliminar_usuario(id: int, token: str):
    if not token or token not in tokens_validos:
        raise HTTPException(403, "Sin permisos")
    if tokens_validos[token]["rol"] != "admin":
        raise HTTPException(403, "Solo admins")
    db.eliminar(id)

@app.post("/admin/config")
def actualizar_config(config: dict, token: str):
    if not token or token not in tokens_validos:
        raise HTTPException(403, "Sin permisos")
    if tokens_validos[token]["rol"] != "admin":
        raise HTTPException(403, "Solo admins")
    settings.actualizar(config)
```

**Solución con `Depends`:**

```python
from fastapi import Depends, HTTPException

def verificar_admin(token: str) -> dict:
    if not token or token not in tokens_validos:
        raise HTTPException(403, "Sin permisos")
    if tokens_validos[token]["rol"] != "admin":
        raise HTTPException(403, "Solo admins")
    return tokens_validos[token]

@app.get("/admin/usuarios")
def listar_usuarios(admin=Depends(verificar_admin)):
    return db.listar_usuarios()

@app.delete("/admin/usuarios/{id}")
def eliminar_usuario(id: int, admin=Depends(verificar_admin)):
    db.eliminar(id)

@app.post("/admin/config")
def actualizar_config(config: dict, admin=Depends(verificar_admin)):
    settings.actualizar(config)
```

La lógica de validación vive en un único lugar (`verificar_admin`). Si cambia la política de permisos (p.ej. añadir roles `superadmin`), solo hay que tocar esa función.

---

## Ejercicio 3: Aplica OCP

Tienes un sistema de exportación que solo exporta a CSV. Necesitas añadir JSON, XML y Excel sin tocar la lógica existente.

```python
def exportar_pedidos(pedidos: list[dict], formato: str) -> str:
    if formato == "csv":
        import csv, io
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=pedidos[0].keys())
        writer.writeheader()
        writer.writerows(pedidos)
        return output.getvalue()
    # Añadir JSON aquí implica modificar esta función ← problema
```

Diseña la solución con OCP usando clases o funciones. El resultado debe permitir añadir un nuevo formato sin modificar el código existente.

**Solución:**

```python
import csv, io, json
from abc import ABC, abstractmethod

class ExportadorPedidos(ABC):
    @abstractmethod
    def exportar(self, pedidos: list[dict]) -> str: ...

class ExportadorCSV(ExportadorPedidos):
    def exportar(self, pedidos: list[dict]) -> str:
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=pedidos[0].keys())
        writer.writeheader()
        writer.writerows(pedidos)
        return output.getvalue()

class ExportadorJSON(ExportadorPedidos):  # nuevo — sin tocar ExportadorCSV
    def exportar(self, pedidos: list[dict]) -> str:
        return json.dumps(pedidos, ensure_ascii=False, indent=2)

class ExportadorXML(ExportadorPedidos):   # nuevo — sin tocar nada anterior
    def exportar(self, pedidos: list[dict]) -> str:
        lineas = ["<pedidos>"]
        for p in pedidos:
            lineas.append("  <pedido>")
            for k, v in p.items():
                lineas.append(f"    <{k}>{v}</{k}>")
            lineas.append("  </pedido>")
        lineas.append("</pedidos>")
        return "\n".join(lineas)

class ExportadorExcel(ExportadorPedidos):  # nuevo — sin tocar nada anterior
    def exportar(self, pedidos: list[dict]) -> str:
        # en producción usaría openpyxl; aquí TSV como ejemplo
        filas = ["\t".join(str(k) for k in pedidos[0].keys())]
        for p in pedidos:
            filas.append("\t".join(str(v) for v in p.values()))
        return "\n".join(filas)

EXPORTADORES: dict[str, type[ExportadorPedidos]] = {
    "csv": ExportadorCSV,
    "json": ExportadorJSON,
    "xml": ExportadorXML,
    "excel": ExportadorExcel,
}

def exportar_pedidos(pedidos: list[dict], formato: str) -> str:
    if formato not in EXPORTADORES:
        raise ValueError(f"Formato no soportado: {formato}")
    return EXPORTADORES[formato]().exportar(pedidos)
```

---

## Ejercicio 4: Aplica DIP a un agente LangChain

Tienes este agente que guarda el historial de conversaciones siempre en memoria:

```python
class AgenteChat:
    def __init__(self):
        self.historial = {}  # siempre en memoria — no se puede cambiar

    def chat(self, session_id: str, mensaje: str) -> str:
        if session_id not in self.historial:
            self.historial[session_id] = []
        self.historial[session_id].append({"role": "user", "content": mensaje})
        respuesta = llm.invoke(self.historial[session_id])
        self.historial[session_id].append({"role": "ai", "content": respuesta})
        return respuesta
```

Refactoriza para que `AgenteChat` pueda usar cualquier backend de historial (memoria, Redis, PostgreSQL) sin cambiar su código.

**Solución:**

```python
import json
from abc import ABC, abstractmethod

class HistorialBackend(ABC):
    @abstractmethod
    def obtener(self, session_id: str) -> list[dict]: ...
    @abstractmethod
    def guardar(self, session_id: str, mensajes: list[dict]) -> None: ...


class HistorialMemoria(HistorialBackend):
    def __init__(self):
        self._store: dict[str, list[dict]] = {}

    def obtener(self, session_id: str) -> list[dict]:
        return self._store.get(session_id, [])

    def guardar(self, session_id: str, mensajes: list[dict]) -> None:
        self._store[session_id] = mensajes


class HistorialRedis(HistorialBackend):
    def __init__(self, client):
        self.client = client

    def obtener(self, session_id: str) -> list[dict]:
        data = self.client.get(session_id)
        return json.loads(data) if data else []

    def guardar(self, session_id: str, mensajes: list[dict]) -> None:
        self.client.set(session_id, json.dumps(mensajes))


class HistorialPostgres(HistorialBackend):
    def __init__(self, conn):
        self.conn = conn

    def obtener(self, session_id: str) -> list[dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT mensajes FROM historial WHERE session_id = %s", (session_id,))
        row = cursor.fetchone()
        return json.loads(row[0]) if row else []

    def guardar(self, session_id: str, mensajes: list[dict]) -> None:
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO historial (session_id, mensajes) VALUES (%s, %s) "
            "ON CONFLICT (session_id) DO UPDATE SET mensajes = %s",
            (session_id, json.dumps(mensajes), json.dumps(mensajes))
        )
        self.conn.commit()


class AgenteChat:
    def __init__(self, historial: HistorialBackend):  # inyección de dependencia
        self.historial = historial

    def chat(self, session_id: str, mensaje: str) -> str:
        mensajes = self.historial.obtener(session_id)
        mensajes.append({"role": "user", "content": mensaje})
        respuesta = llm.invoke(mensajes)
        mensajes.append({"role": "ai", "content": respuesta})
        self.historial.guardar(session_id, mensajes)
        return respuesta


# Uso — cambiar de backend sin tocar AgenteChat:
agente_dev   = AgenteChat(HistorialMemoria())
agente_prod  = AgenteChat(HistorialRedis(redis_client))
agente_audit = AgenteChat(HistorialPostgres(pg_conn))
```
