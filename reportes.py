# reportes.py
import csv
import io
import json
from abc import ABC, abstractmethod
from datetime import datetime


# ── Clase base abstracta ──────────────────────────────────────────────────────

class GeneradorReporte(ABC):
    @abstractmethod
    def generar(self, resenas: list[dict]) -> str: ...


# ── Implementaciones ──────────────────────────────────────────────────────────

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
        return json.dumps({
            "fecha": datetime.now().strftime("%Y-%m-%d"),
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
        lineas = [
            f"# Reporte de reseñas — {fecha}",
            "",
            "| Producto | Puntuación | Sentimiento |",
            "|----------|------------|-------------|",
        ]
        for r in resenas:
            lineas.append(f"| {r['producto']} | {r['puntuacion']}/5 | {r['sentimiento']} |")
        lineas.append("")
        lineas.append(f"**Media: {promedio:.2f}/5 · Total: {total} reseñas**")
        return "\n".join(lineas)


# ── Registro de formatos ──────────────────────────────────────────────────────

FORMATOS: dict[str, type[GeneradorReporte]] = {
    "csv": ReporteCSV,
    "json": ReporteJSON,
    "txt": ReporteTXT,
    "md": ReporteMarkdown,
}


def generar_reporte_resenas(resenas: list[dict], formato: str) -> str:
    if formato not in FORMATOS:
        raise ValueError(f"Formato no soportado: {formato}. Usa: {', '.join(FORMATOS)}")
    return FORMATOS[formato]().generar(resenas)