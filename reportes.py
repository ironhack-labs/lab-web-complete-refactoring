import csv, io, json
from datetime import datetime
from abc import ABC, abstractmethod

class GeneradorReporte(ABC):
    def _obtener_stats(self, resenas: list[dict]) -> tuple[int, float, str]:
        total = len(resenas)
        promedio = sum(r["puntuacion"] for r in resenas) / total if total else 0
        fecha = datetime.now().strftime("%Y-%m-%d")
        return total, promedio, fecha

    @abstractmethod
    def generar(self, resenas: list[dict]) -> str: ...

class ReporteCSV(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "producto", "puntuacion", "sentimiento"])
        writer.writeheader()
        writer.writerows(resenas)
        return output.getvalue()

class ReporteJSON(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total, promedio, fecha = self._obtener_stats(resenas)
        return json.dumps({
            "fecha": fecha, "resenas": resenas,
            "resumen": {"total": total, "media": round(promedio, 2)}
        }, ensure_ascii=False, indent=2)

class ReporteTXT(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total, promedio, fecha = self._obtener_stats(resenas)
        lineas = [f"REPORTE — {fecha}", "=" * 40]
        for r in resenas:
            lineas.append(f"#{r['id']} {r['producto']:25} {r['puntuacion']}/5  {r['sentimiento']}")
        lineas.extend(["=" * 40, f"Media: {promedio:.2f}/5 sobre {total} reseñas"])
        return "\n".join(lineas)

class ReporteMarkdown(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total, promedio, fecha = self._obtener_stats(resenas)
        lineas = [
            f"# Reporte de reseñas — {fecha}", "",
            "| Producto | Puntuación | Sentimiento |",
            "|----------|------------|-------------|"
        ]
        for r in resenas:
            lineas.append(f"| {r['producto']} | {r['puntuacion']}/5 | {r['sentimiento']} |")
        lineas.extend(["", f"**Media: {promedio:.2f}/5 · Total: {total} reseñas**"])
        return "\n".join(lineas)

FORMATOS = {
    "csv": ReporteCSV(), "json": ReporteJSON(),
    "txt": ReporteTXT(), "md": ReporteMarkdown()
}

def generar_reporte_resenas(resenas: list[dict], formato: str) -> str:
    if formato not in FORMATOS:
        raise ValueError(f"Formato no soportado: {formato}")
    return FORMATOS[formato].generar(resenas)