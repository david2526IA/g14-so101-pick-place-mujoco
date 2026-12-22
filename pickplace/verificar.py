"""Contrasta las decisiones de una reserva completa con la evidencia distribuida."""

import argparse
import csv
import tomllib
from collections import Counter
from itertools import product
from pathlib import Path

from .ajustes import CONFIG, METODOS, ROOT

REFERENCIA = ROOT / "docs/evidencia/ciclos.csv"
Clave = tuple[int, str, str, str]
Decision = tuple[str, str, str]


def leer(ruta: Path) -> dict[Clave, Decision]:
    """Comprueba la cuadrícula antes de comparar, independientemente del orden."""
    plan = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    esperados = set(product(plan["reserva"], plan["condiciones"], plan["clases"], METODOS))
    registros = {}
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        for i, fila in enumerate(csv.DictReader(archivo), 2):
            clave = (int(fila["semilla"]), fila["condicion"], fila["clase"], fila["metodo"])
            if clave not in esperados or clave in registros:
                raise ValueError(f"Fila {i} inesperada o repetida en {ruta}: {clave}")
            registros[clave] = (fila["exito"], fila["abstencion"], fila["motivo"])
    if faltan := esperados - registros.keys():
        raise ValueError(f"Faltan {len(faltan)} intentos en {ruta}. Primero: {min(faltan)}")
    return registros


def verificar(ruta: Path) -> Counter[str]:
    """Detecta diferencias por escena aunque los totales sean iguales."""
    base, actual = leer(REFERENCIA), leer(ruta)
    cambios = [k for k in base if base[k] != actual[k]]
    if cambios:
        k = cambios[0]
        raise ValueError(f"{len(cambios)} decisiones distintas. Ejemplo {k}: {base[k]} → {actual[k]}")
    return Counter(k[-1] for k, valor in actual.items() if valor[0] == "True")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv", type=Path)
    try:
        print("Decisiones reproducidas. Depósitos por método", dict(verificar(cli.parse_args().csv)))
    except (OSError, KeyError, TypeError, ValueError, csv.Error) as error:
        cli.error(str(error))
