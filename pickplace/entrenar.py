"""Genera demostraciones en MuJoCo y ajusta la política reproducible de G14."""

import csv
import json
from itertools import product
from pathlib import Path
from time import perf_counter

import numpy as np

from .banco import abrir_celda, configuracion, intento
from .control import Deteccion
from .politica import PENALIZACION, ajustar, caracteristicas

GEOMETRIAS = ((28.0, 1.0), (30.0, 1.0), (32.0, 1.0))
ESCENARIOS = ("nominal", "desplazamiento", "desplazamiento_tardio", "luz_baja")


def entrenar(raiz: Path, salida: Path) -> dict:
    """Ajusta pesos con demostraciones de semillas exclusivas de entrenamiento."""
    config = configuracion()
    salida.mkdir(parents=True, exist_ok=True)
    muestras: list[tuple[np.ndarray, np.ndarray]] = []
    filas = []
    inicio = perf_counter()
    for geometria in GEOMETRIAS:
        with abrir_celda(raiz, "nominal", geometria) as (celda, lado):
            for semilla, clase, escenario in product(config["entrenamiento"], config["clases"], ESCENARIOS):

                def registrar(
                    deteccion: Deteccion,
                    lado_mm: float,
                    objetivo: np.ndarray,
                    caso: tuple[int, str, str] = (semilla, clase, escenario),
                ) -> None:
                    """Recoge rasgos de la imagen y la posición del experto en metros."""
                    caracter = caracteristicas(deteccion.mascara, lado_mm)
                    muestras.append((caracter, objetivo))
                    filas.append((*caso, lado_mm, *caracter.tolist(), *objetivo.tolist()))

                intento(
                    celda, semilla, escenario, clase, "dos_revisiones", lado_mm=lado, observador=registrar
                )
    x, y = map(np.stack, zip(*muestras, strict=True))
    politica = ajustar(x, y)
    politica.guardar(salida / "politica.json")
    with (salida / "demostraciones.csv").open("w", newline="", encoding="utf-8") as archivo:
        escribir = csv.writer(archivo, lineterminator="\n")
        escribir.writerow(
            [
                "semilla",
                "clase",
                "escenario",
                "lado_mm",
                *[f"f{i}" for i in range(x.shape[1])],
                "experto_x_m",
                "experto_y_m",
            ]
        )
        escribir.writerows(filas)
    pred = (x - politica.media) / politica.escala @ politica.coeficientes + politica.salida
    informe = {
        "semillas": config["entrenamiento"],
        "observaciones": len(x),
        "penalizacion": PENALIZACION,
        "error_euclidiano_mediano_entrenamiento_mm": float(
            np.median(np.linalg.norm(pred - y, axis=1)) * 1000
        ),
        "duracion_s": round(perf_counter() - inicio, 2),
    }
    (salida / "resumen-entrenamiento.json").write_text(
        json.dumps(informe, indent=2) + "\n", encoding="utf-8"
    )
    return informe
