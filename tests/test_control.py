"""Comprueba la autonomía visual sin utilizar estados internos de MuJoCo."""

from dataclasses import dataclass

import numpy as np
import pytest

from pickplace.control import RechazoVisual, detectar


@dataclass
class CamaraPrueba:
    """Emite una imagen determinista de la mesa y convierte su centro a metros."""

    rgb: np.ndarray

    def imagen(self) -> np.ndarray:
        """Entrega únicamente la observación RGB al controlador."""
        return self.rgb

    def pixel_a_banco(self, x: float, y: float) -> np.ndarray:
        """Proyecta los centros de las figuras al área válida."""
        return np.array([0.050 + x / 5000, -0.010 + y / 5000])


def test_seleccion_sin_clic() -> None:
    """Una detección única produce la posición de esa región."""
    imagen = np.zeros((200, 320, 3), dtype=np.uint8)
    imagen[45:85, 100:145] = [35, 115, 230]
    resultado = detectar(CamaraPrueba(imagen), "azul")
    assert resultado.mascara.sum() == 1800
    np.testing.assert_allclose(resultado.xy_m, [0.0744, 0.0029])


def test_gemelos_y_objetivo_ausente() -> None:
    """Dos regiones idénticas y una clase ausente provocan rechazos distintos."""
    imagen = np.zeros((200, 320, 3), dtype=np.uint8)
    imagen[45:85, 70:112] = [35, 115, 230]
    imagen[90:130, 170:212] = [35, 115, 230]
    with pytest.raises(RechazoVisual, match="objetivo_ambiguo"):
        detectar(CamaraPrueba(imagen), "azul")
    with pytest.raises(RechazoVisual, match="sin_objetivo"):
        detectar(CamaraPrueba(imagen), "naranja")
