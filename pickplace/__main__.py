"""Comandos de evaluación y reproducción de G14 en el simulador."""

import argparse
import json
import os
import sys
from pathlib import Path

REV_G10 = "c88ba57e9e86404ab9654df3a5f6f6ac34230bdd"


def main() -> None:
    """Valida la ubicación de G10 y ejecuta el banco desde una terminal."""
    cli = argparse.ArgumentParser(description="G14 · Recogida y depósito autónomos")
    cli.add_argument(
        "--g10", type=Path, required=True, help=f"Checkout de G10 con la versión {REV_G10[:7]}"
    )
    ordenes = cli.add_subparsers(dest="orden", required=True)
    evaluar = ordenes.add_parser("banco", help="Ejecutar la comparación pareada")
    evaluar.add_argument("--particion", choices=["desarrollo", "reserva"], default="reserva")
    evaluar.add_argument("--salida", type=Path, default=Path("salidas/reserva"))
    ciclo = ordenes.add_parser("ciclo", help="Ordenar al brazo que recoja una pieza por su color")
    ciclo.add_argument("clase", choices=["azul", "naranja"])
    ciclo.add_argument(
        "--condicion",
        choices=["nominal", "desplazamiento", "desplazamiento_tardio", "gemelos"],
        default="nominal",
    )
    ciclo.add_argument("--metodo", choices=["una_imagen", "dos_revisiones"], default="dos_revisiones")
    ciclo.add_argument("--semilla", type=int, default=103)
    ciclo.add_argument("--salida", type=Path, default=Path("salidas/ciclo"))
    args = cli.parse_args()
    base = args.g10.resolve()
    if not (base / "seguimiento/manipulacion.py").is_file() or not (base / "modelos/so101").is_dir():
        cli.error("La carpeta de G10 debe incluir su código y los modelos del SO-101")
    os.environ.setdefault("MUJOCO_GL", "egl")
    sys.path.insert(0, str(base))
    try:
        from seguimiento.manipulacion import MODELOS, Celda

        from .banco import banco, intento

        if args.orden == "banco":
            resultado = banco(base, args.salida, args.particion)
        else:
            celda = Celda(base / MODELOS["so101"])
            try:
                resultado = intento(
                    celda, args.semilla, args.condicion, args.clase, args.metodo, args.salida
                )
                (args.salida / "resultado.json").write_text(
                    json.dumps(resultado, indent=2) + "\n", encoding="utf-8"
                )
            finally:
                celda.cerrar()
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
        print(args.salida.resolve())
    except (ImportError, OSError, ValueError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
