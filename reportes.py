# PARTE 4 — OCP: Open/Closed Principle
#
# ANTES: un if/elif que crece con cada nuevo formato.
#        Añadir Markdown = tocar código que ya funciona.
#
# DESPUÉS: clase base + implementaciones.
#          Añadir Markdown = crear ReporteMarkdown. Fin.
#          El código existente no se toca.
#
# La señal de que estás violando OCP:
#   "Necesito añadir X, voy a tocar la función principal"
# ============================================================

import csv
import io
import json
from abc import ABC, abstractmethod
from datetime import datetime


# ── CLASE BASE ABSTRACTA ─────────────────────────────────────
# Define el contrato que todos los formatos deben cumplir.
# El método generar() es el único punto de entrada.
class GeneradorReporte(ABC):
    """
    Contrato para todos los generadores de reportes.

    Para añadir un nuevo formato: heredar de esta clase
    e implementar generar(). No tocar nada más.
    """

    def _calcular_resumen(self, resenas: list[dict]) -> dict:
        """
        Utilidad compartida entre subclases (DRY dentro de OCP).

        Los métodos auxiliares que comparten lógica van en la base.
        Los que son específicos del formato van en la subclase.
        """
        total = len(resenas)
        promedio = sum(r["puntuacion"] for r in resenas) / total if total else 0
        return {
            "total": total,
            "promedio": round(promedio, 2),
            "fecha": datetime.now().strftime("%Y-%m-%d"),
        }

    @abstractmethod
    def generar(self, resenas: list[dict]) -> str:
        """Genera el reporte en el formato específico."""
        ...


# ── FORMATO CSV ──────────────────────────────────────────────
class ReporteCSV(GeneradorReporte):
    """Genera un CSV con las columnas estándar."""

    def generar(self, resenas: list[dict]) -> str:
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=["id", "producto", "puntuacion", "sentimiento"],
        )
        writer.writeheader()
        writer.writerows(resenas)
        return output.getvalue()


# ── FORMATO JSON ─────────────────────────────────────────────
class ReporteJSON(GeneradorReporte):
    """Genera JSON con metadata de resumen incluida."""

    def generar(self, resenas: list[dict]) -> str:
        resumen = self._calcular_resumen(resenas)   # reutiliza el método de la base
        return json.dumps(
            {
                "fecha": resumen["fecha"],
                "resenas": resenas,
                "resumen": {
                    "total": resumen["total"],
                    "puntuacion_media": resumen["promedio"],
                },
            },
            ensure_ascii=False,
            indent=2,
        )


# ── FORMATO TXT ──────────────────────────────────────────────
class ReporteTXT(GeneradorReporte):
    """Genera un reporte de texto con bordes ASCII."""

    def generar(self, resenas: list[dict]) -> str:
        resumen = self._calcular_resumen(resenas)
        lineas = [f"REPORTE DE RESEÑAS — {resumen['fecha']}", "=" * 40]
        for r in resenas:
            lineas.append(
                f"  #{r['id']} {r['producto']:25} {r['puntuacion']}/5  {r['sentimiento']}"
            )
        lineas.append("=" * 40)
        lineas.append(f"  Media: {resumen['promedio']:.2f}/5 sobre {resumen['total']} reseñas")
        return "\n".join(lineas)


# ── FORMATO MARKDOWN (añadido SIN tocar lo anterior) ─────────
# Aquí está el OCP en acción: esta clase se añade DESPUÉS
# sin modificar GeneradorReporte, ReporteCSV, ReporteJSON
# ni ReporteTXT. El código existente ni se entera.
class ReporteMarkdown(GeneradorReporte):
    """
    Genera un reporte en Markdown con tabla GitHub-flavored.

    OCP: se añadió sin tocar ninguna línea existente.
    """

    def generar(self, resenas: list[dict]) -> str:
        resumen = self._calcular_resumen(resenas)

        # Cabecera con fecha
        lineas = [
            f"# Reporte de reseñas — {resumen['fecha']}",
            "",
            "| Producto | Puntuación | Sentimiento |",
            "|----------|------------|-------------|",
        ]

        # Una fila por reseña
        for r in resenas:
            lineas.append(
                f"| {r['producto']} | {r['puntuacion']}/5 | {r['sentimiento']} |"
            )

        # Resumen al final
        lineas.append("")
        lineas.append(
            f"**Media: {resumen['promedio']:.2f}/5 · Total: {resumen['total']} reseñas**"
        )

        return "\n".join(lineas)


# ── REGISTRO DE FORMATOS ─────────────────────────────────────
# Este dict es el "punto de extensión" del sistema.
# Para añadir XML mañana: añadir "xml": ReporteXML.
# El endpoint FastAPI no necesita cambiar nunca.
FORMATOS: dict[str, type[GeneradorReporte]] = {
    "csv":  ReporteCSV,
    "json": ReporteJSON,
    "txt":  ReporteTXT,
    "md":   ReporteMarkdown,
}