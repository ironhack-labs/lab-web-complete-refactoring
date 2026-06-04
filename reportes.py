import csv, io, json
from datetime import datetime
from abc import ABC, abstractmethod

class GeneradorReporte(ABC):
    @abstractmethod
    def generar(self, resenas: list[dict]) -> str:
        pass

class ReporteCSV(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "producto", "puntuacion", "sentimiento"])
        writer.writeheader()
        writer.writerows(resenas)
        return output.getvalue()

class ReporteJSON(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total = len(resenas)
        promedio = sum(r["puntuacion"] for r in resenas) / total if total else 0
        fecha = datetime.now().strftime("%Y-%m-%d")
        return json.dumps({
            "fecha": fecha,
            "resenas": resenas,
            "resumen": {"total": total, "puntuacion_media": round(promedio, 2)}
        }, ensure_ascii=False, indent=2)

class ReporteTXT(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total = len(resenas)
        promedio = sum(r["puntuacion"] for r in resenas) / total if total else 0
        fecha = datetime.now().strftime("%Y-%m-%d")
        
        lineas = [f"REPORTE DE RESEÑAS — {fecha}", "=" * 40]
        for r in resenas:
            lineas.append(f"  #{r['id']} {r['producto']:25} {r['puntuacion']}/5  {r['sentimiento']}")
        lineas.append("=" * 40)
        lineas.append(f"  Media: {promedio:.2f}/5 sobre {total} reseñas")
        return "\n".join(lineas)

class ReporteMarkdown(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total = len(resenas)
        promedio = sum(r["puntuacion"] for r in resenas) / total if total else 0
        fecha = datetime.now().strftime("%Y-%m-%d")
        
        lineas = [f"# Reporte de reseñas — {fecha}", ""]
        lineas.append("| Producto | Puntuación | Sentimiento |")
        lineas.append("|----------|------------|-------------|")
        for r in resenas:
            lineas.append(f"| {r['producto']} | {r['puntuacion']}/5 | {r['sentimiento']} |")
        lineas.append("")
        lineas.append(f"**Media: {promedio:.2f}/5 · Total: {total} reseñas**")
        return "\n".join(lineas)

FORMATOS = {
    "csv": ReporteCSV(),
    "json": ReporteJSON(),
    "txt": ReporteTXT(),
    "md": ReporteMarkdown()
}