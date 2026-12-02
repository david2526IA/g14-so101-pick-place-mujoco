"""Percepción por clase y decisión de aproximación a partir de la cámara."""

from dataclasses import dataclass
from typing import Protocol

import cv2
import numpy as np
from numpy.typing import NDArray
from seguimiento.correccion import (
    ObservacionInvalida,
    comprobar_correccion,
    pixeles_del_tono,
    proyectar,
    regiones_por_area,
)

TONO_HSV = {"azul": 110, "naranja": 10}
AREA_ESTIMADA_PX = 2700


class CamaraCenital(Protocol):
    """Subconjunto del simulador que puede consultar el control visual."""

    def imagen(self, camara: str = "cenital") -> NDArray[np.uint8]:
        """Devuelve el RGB registrado de la cámara."""

    def pixel_a_banco(self, x: float, y: float) -> NDArray[np.float64]:
        """Convierte una observación cenital a metros en el plano de trabajo."""


class RechazoVisual(ValueError):
    """Una observación impide seleccionar el objetivo o proseguir."""


@dataclass(frozen=True)
class Deteccion:
    """Contiene la medida visual y la región observada, sin estado del simulador."""

    xy_m: NDArray[np.float64]
    mascara: NDArray[np.bool_]


def detectar(celda: CamaraCenital, clase: str) -> Deteccion:
    """Reconoce exactamente una respuesta compatible en la zona de recogida."""
    imagen = celda.imagen()
    binario = pixeles_del_tono(imagen, TONO_HSV[clase]).astype(np.uint8)
    nucleo = np.ones((3, 3), dtype=np.uint8)
    binario = cv2.morphologyEx(binario, cv2.MORPH_CLOSE, nucleo)
    validas = []
    for mascara in regiones_por_area(binario, AREA_ESTIMADA_PX, proporcion_minima=0.28):
        try:
            xy = proyectar(celda, mascara)
        except ObservacionInvalida:
            continue
        validas.append(Deteccion(xy, mascara))
    if not validas:
        raise RechazoVisual("sin_objetivo")
    if len(validas) > 1:
        raise RechazoVisual("objetivo_ambiguo")
    return validas[0]


def revisar(celda: CamaraCenital, clase: str, original: Deteccion) -> Deteccion:
    """Comprueba que una nueva observación concuerda con la detección inicial."""
    actual = detectar(celda, clase)
    try:
        comprobar_correccion(celda, actual.mascara, original.xy_m, int(original.mascara.sum()))
    except ObservacionInvalida as error:
        raise RechazoVisual("revision_inconsistente") from error
    return actual
