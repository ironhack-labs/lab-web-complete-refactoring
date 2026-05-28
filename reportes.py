import csv
import io
import json
from abc import ABC, abstractmethod
from datetime import datetime


class GeneradorReporte(ABC):
    @abstractmethod
    def generar(self, resenas: list[dict]) -> str: ...

    def resumen(self, resenas: list[dict]) -> dict:
        total = len(resenas)
        promedio = sum(resena["puntuacion"] for resena in resenas) / total if total else 0

        return {
            "fecha": datetime.now().strftime("%Y-%m-%d"),
            "total": total,
            "promedio": promedio,
        }


class ReporteCSV(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=["id", "producto", "puntuacion", "sentimiento"],
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(resenas)
        return output.getvalue()


class ReporteJSON(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        resumen = self.resumen(resenas)

        return json.dumps(
            {
                "fecha": resumen["fecha"],
                "resenas": resenas,
                "resumen": {
                    "total": resumen["total"],
                    "puntuacion_media": round(resumen["promedio"], 2),
                },
            },
            ensure_ascii=False,
            indent=2,
        )


class ReporteTXT(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        resumen = self.resumen(resenas)
        lineas = [f"REPORTE DE RESEÑAS — {resumen['fecha']}", "=" * 40]

        for resena in resenas:
            lineas.append(
                f"#{resena['id']} {resena['producto']:25} "
                f"{resena['puntuacion']}/5 {resena['sentimiento']}"
            )

        lineas.append("=" * 40)
        lineas.append(
            f"Media: {resumen['promedio']:.2f}/5 sobre {resumen['total']} reseñas"
        )
        return "\n".join(lineas)


class ReporteMarkdown(GeneradorReporte):
    def generar(self, resenas: list[dict]) -> str:
        resumen = self.resumen(resenas)
        lineas = [
            f"# Reporte de reseñas — {resumen['fecha']}",
            "",
            "| Producto | Puntuación | Sentimiento |",
            "|----------|------------|-------------|",
        ]

        for resena in resenas:
            lineas.append(
                f"| {resena['producto']} | {resena['puntuacion']}/5 | "
                f"{resena['sentimiento']} |"
            )

        lineas.append("")
        lineas.append(
            f"**Media: {resumen['promedio']:.2f}/5 · "
            f"Total: {resumen['total']} reseñas**"
        )
        return "\n".join(lineas)


FORMATOS = {
    "csv": ReporteCSV,
    "json": ReporteJSON,
    "txt": ReporteTXT,
    "md": ReporteMarkdown,
    "markdown": ReporteMarkdown,
}


def generar_reporte_resenas(resenas: list[dict], formato: str) -> str:
    try:
        generador = FORMATOS[formato]()
    except KeyError as error:
        raise ValueError(f"Formato no soportado: {formato}") from error

    return generador.generar(resenas)
