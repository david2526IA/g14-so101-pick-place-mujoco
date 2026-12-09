"""Cubre la política numérica y los escenarios críticos de la entrega."""

from pathlib import Path

import numpy as np
import pytest

from pickplace.ajustes import BASE, PESOS
from pickplace.banco import abrir_celda, intento
from pickplace.control import Deteccion, RechazoVisual, validar_consigna
from pickplace.politica import Politica


def test_politica_y_envolvente(tmp_path: Path) -> None:
    """Los pesos admiten relectura y las acciones fuera de alcance se rechazan."""
    politica = Politica.cargar(PESOS)
    ruta = tmp_path / "politica.json"
    politica.guardar(ruta)
    copia = Politica.cargar(ruta)
    assert np.array_equal(politica.coeficientes, copia.coeficientes)
    mascara = np.zeros((480, 640), dtype=bool)
    mascara[190:235, 280:330] = True
    assert np.isfinite(copia.decidir(mascara, 30)).all()
    observacion = Deteccion(np.array([0.075, 0.028]), mascara)
    with pytest.raises(RechazoVisual, match="envolvente"):
        validar_consigna(np.array([0.109, 0.095]), observacion)


@pytest.mark.parametrize(
    ("condicion", "motivo"), [("gemelos", "objetivo_ambiguo"), ("perdida_visual", "sin_objetivo")]
)
def test_abstenciones(condicion: str, motivo: str) -> None:
    """Las revisiones rechazan una orden ambigua y una observación que se pierde."""
    with abrir_celda(BASE, condicion) as (celda, lado):
        resultado = intento(
            celda, 103, condicion, "azul", "aprendida", lado_mm=lado, politica=Politica.cargar(PESOS)
        )
    assert resultado["abstencion"] and resultado["motivo"] == motivo
    if condicion == "gemelos":
        assert resultado["duracion_sim_s"] == 0
    else:
        assert resultado["revisiones"] == 1
        assert resultado["duracion_sim_s"] < 2


def test_aprendida_con_cambio_tardio() -> None:
    """La política completa el ciclo con la corrección que solicita la segunda imagen."""
    with abrir_celda(BASE, "desplazamiento_tardio") as (celda, lado):
        resultado = intento(
            celda,
            103,
            "desplazamiento_tardio",
            "azul",
            "aprendida",
            lado_mm=lado,
            politica=Politica.cargar(PESOS),
        )
    assert resultado["exito"] and resultado["revisiones"] == 2
