"""Parte 4 — OCP: generación de reportes extensible.

Antes, cada formato nuevo obligaba a tocar la función principal (una cadena de
`if/elif`) con riesgo de romper los formatos existentes. Ahora cada formato es
una clase que implementa `GeneradorReporte.generar`; añadir uno nuevo (p. ej.
`ReporteMarkdown`) no requiere modificar los anteriores — solo registrarlo en
`FORMATOS`.
"""

import csv
import io
import json
from abc import ABC, abstractmethod
from datetime import datetime


class GeneradorReporte(ABC):
    @abstractmethod
    def generar(self, resenas: list[dict]) -> str: ...

    @staticmethod
    def _resumen(resenas: list[dict]) -> tuple[int, float]:
        total = len(resenas)
        promedio = sum(r["puntuacion"] for r in resenas) / total if total else 0
        return total, promedio


class ReporteCSV(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "producto", "puntuacion", "sentimiento"])
        writer.writeheader()
        writer.writerows(resenas)
        return output.getvalue()


class ReporteJSON(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total, promedio = self._resumen(resenas)
        return json.dumps(
            {
                "fecha": datetime.now().strftime("%Y-%m-%d"),
                "resenas": resenas,
                "resumen": {"total": total, "puntuacion_media": round(promedio, 2)},
            },
            ensure_ascii=False,
            indent=2,
        )


class ReporteTXT(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total, promedio = self._resumen(resenas)
        fecha = datetime.now().strftime("%Y-%m-%d")
        lineas = [f"REPORTE DE RESEÑAS — {fecha}", "=" * 40]
        for r in resenas:
            lineas.append(f"  #{r['id']} {r['producto']:25} {r['puntuacion']}/5  {r['sentimiento']}")
        lineas.append("=" * 40)
        lineas.append(f"  Media: {promedio:.2f}/5 sobre {total} reseñas")
        return "\n".join(lineas)


class ReporteMarkdown(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        total, promedio = self._resumen(resenas)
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


FORMATOS: dict[str, type[GeneradorReporte]] = {
    "csv": ReporteCSV,
    "json": ReporteJSON,
    "txt": ReporteTXT,
    "md": ReporteMarkdown,
}


def generar_reporte_resenas(resenas: list[dict], formato: str) -> str:
    if formato not in FORMATOS:
        raise ValueError(f"Formato no soportado: {formato}")
    return FORMATOS[formato]().generar(resenas)
