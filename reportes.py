import csv
import io
import json
from datetime import datetime
from abc import ABC, abstractmethod
from typing import List, Dict, Type


class GeneradorReporte(ABC):
    @abstractmethod
    def generar(self, resenas: List[Dict]) -> str: ...


class ReporteCSV(GeneradorReporte):
    def generar(self, resenas: List[Dict]) -> str:
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "producto", "puntuacion", "sentimiento"])
        writer.writeheader()
        writer.writerows(resenas)
        return output.getvalue()


class ReporteJSON(GeneradorReporte):
    def generar(self, resenas: List[Dict]) -> str:
        total = len(resenas)
        promedio = sum(r["puntuacion"] for r in resenas) / total if total else 0
        fecha = datetime.now().strftime("%Y-%m-%d")
        return json.dumps({"fecha": fecha, "resenas": resenas, "resumen": {"total": total, "puntuacion_media": round(promedio, 2)}}, ensure_ascii=False, indent=2)


class ReporteTXT(GeneradorReporte):
    def generar(self, resenas: List[Dict]) -> str:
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
    def generar(self, resenas: List[Dict]) -> str:
        fecha = datetime.now().strftime("%Y-%m-%d")
        total = len(resenas)
        promedio = sum(r["puntuacion"] for r in resenas) / total if total else 0
        lines = [f"# Reporte de reseñas — {fecha}", ""]
        lines.append("| Producto | Puntuación | Sentimiento |")
        lines.append("|----------|------------|-------------|")
        for r in resenas:
            lines.append(f"| {r['producto']} | {r['puntuacion']}/5 | {r['sentimiento']} |")
        lines.append("")
        lines.append(f"**Media: {promedio:.2f}/5 · Total: {total} reseñas**")
        return "\n".join(lines)


FORMATOS: Dict[str, Type[GeneradorReporte]] = {
    "csv": ReporteCSV,
    "json": ReporteJSON,
    "txt": ReporteTXT,
    "md": ReporteMarkdown,
}
