"""Verifica los datos entregados y la detección de regresiones."""

from pathlib import Path

import pytest

from pickplace.verificar import REFERENCIA, verificar


def test_referencia() -> None:
    """Fija los tres recuentos que se comunican en el README."""
    assert verificar(REFERENCIA) == {"una_imagen": 66, "dos_revisiones": 78, "aprendida": 72}


def test_incompleto_y_alterado(tmp_path: Path) -> None:
    """Una reserva incompleta o una decisión distinta deben fallar."""
    ruta = tmp_path / "ciclos.csv"
    texto = REFERENCIA.read_text(encoding="utf-8")
    ruta.write_text("\n".join(texto.splitlines()[:-1]), encoding="utf-8")
    with pytest.raises(ValueError, match="Faltan"):
        verificar(ruta)
    ruta.write_text(texto.replace(",True,False,", ",False,False,", 1), encoding="utf-8")
    with pytest.raises(ValueError, match="decisiones distintas"):
        verificar(ruta)
