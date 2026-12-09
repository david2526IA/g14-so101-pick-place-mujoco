"""Política de recogida por imitación supervisada a partir de la máscara y su tamaño."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

VECTOR = NDArray[np.float64]
PENALIZACION = 1e-4
VERSION = 1
FORMA = 11


def caracteristicas(mascara: NDArray[np.bool_], lado_mm: float) -> VECTOR:
    """Codifica posición, forma observada y tamaño configurado sin consultar la pose real."""
    y, x = np.nonzero(mascara)
    alto, ancho = mascara.shape
    u, v = x / ancho - 0.5, y / alto - 0.5
    uc, vc = float(u.mean()), float(v.mean())
    escala = (lado_mm - 30.0) / 10.0
    return np.array(
        [
            uc,
            vc,
            escala,
            uc * escala,
            vc * escala,
            uc * vc,
            (float(np.median(u)) - uc),
            (float(np.median(v)) - vc),
            np.ptp(u),
            np.ptp(v),
            float(mascara.mean()),
        ]
    )


@dataclass(frozen=True)
class Politica:
    """Regresor regularizado de consignas XY en metros con escalado fijado en entrenamiento."""

    media: VECTOR
    escala: VECTOR
    salida: VECTOR
    coeficientes: VECTOR

    def decidir(self, mascara: NDArray[np.bool_], lado_mm: float) -> VECTOR:
        """Predice el punto de recogida para la observación actual."""
        x = (caracteristicas(mascara, lado_mm) - self.media) / self.escala
        return x @ self.coeficientes + self.salida

    def guardar(self, ruta: Path) -> None:
        """Exporta solo matrices numéricas y versión, sin ejecutar código al cargar."""
        datos = {"version": VERSION}
        for nombre in ("media", "escala", "salida", "coeficientes"):
            datos[nombre] = getattr(self, nombre).tolist()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(datos, allow_nan=False, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def cargar(cls, ruta: Path) -> "Politica":
        """Comprueba versión, dimensiones y valores antes de usar los parámetros."""
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if datos.get("version") != VERSION:
            raise ValueError("Versión de política incompatible")
        matrices = dict()
        for nombre, forma in (
            ("media", (FORMA,)),
            ("escala", (FORMA,)),
            ("salida", (2,)),
            ("coeficientes", (FORMA, 2)),
        ):
            matriz = np.asarray(datos.get(nombre), dtype=float)
            if matriz.shape != forma or not np.isfinite(matriz).all():
                raise ValueError(f"Parámetro de política inválido: {nombre}")
            matrices[nombre] = matriz
        if np.any(matrices["escala"] <= 0):
            raise ValueError("Las escalas de la política deben ser positivas")
        return cls(**matrices)


def ajustar(x: VECTOR, y: VECTOR) -> Politica:
    """Minimiza el error cuadrático regularizado de la consigna del experto en simulación."""
    media, escala = x.mean(axis=0), np.maximum(x.std(axis=0), 1e-8)
    salida = y.mean(axis=0)
    z = (x - media) / escala
    r = z.T @ z + PENALIZACION * len(z) * np.eye(z.shape[1])
    coeficientes = np.linalg.solve(r, z.T @ (y - salida))
    return Politica(media, escala, salida, coeficientes)
