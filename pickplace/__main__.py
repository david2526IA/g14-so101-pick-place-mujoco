"""Línea de órdenes de la estación simulada G14."""

import argparse
import json
from pathlib import Path

from .ajustes import BASE, CLASES, CONDICIONES, METODOS, PESOS, activar_base


def main() -> None:
    """Despacha demostraciones, entrenamiento, evaluación y consola."""
    cli = argparse.ArgumentParser(description="G14 · Recogida y depósito autónomos")
    cli.add_argument("--g10", type=Path, default=BASE, help="Ubicación de la bancada compatible")
    cli.add_argument("--pesos", type=Path, default=PESOS, help="Parámetros de la política aprendida")
    ordenes = cli.add_subparsers(dest="orden", required=True)
    evaluar = ordenes.add_parser("banco", help="Ejecutar la comparación pareada")
    evaluar.add_argument("--particion", choices=["desarrollo", "reserva"], default="reserva")
    evaluar.add_argument("--salida", type=Path, default=Path("salidas/reserva"))
    evaluar.add_argument("--reducido", action="store_true", help="Ejecutar una prueba corta")
    entrenar = ordenes.add_parser("entrenar", help="Generar demostraciones y ajustar la política")
    entrenar.add_argument("--salida", type=Path, default=Path("salidas/entrenamiento"))
    ciclo = ordenes.add_parser("ciclo", help="Ordenar al brazo que recoja una pieza por su color")
    ciclo.add_argument("clase", choices=CLASES)
    ciclo.add_argument("--condicion", choices=CONDICIONES, default="nominal")
    ciclo.add_argument("--metodo", choices=METODOS, default="dos_revisiones")
    ciclo.add_argument("--semilla", type=int, default=103)
    ciclo.add_argument("--salida", type=Path, default=Path("salidas/ciclo"))
    web = ordenes.add_parser("servir", help="Abrir la consola en localhost")
    web.add_argument("--puerto", type=int, default=8744)
    web.add_argument("--salida", type=Path, default=Path("salidas/consola"))
    args = cli.parse_args()
    try:
        base = activar_base(args.g10)
        from .banco import abrir_celda, banco, intento
        from .politica import Politica

        if args.orden == "entrenar":
            from .entrenar import entrenar

            resultado = entrenar(base, args.salida)
        elif args.orden == "servir":
            import uvicorn

            from .web import crear_aplicacion

            aplicacion = crear_aplicacion(base, args.salida, Politica.cargar(args.pesos))
            uvicorn.run(aplicacion, host="127.0.0.1", port=args.puerto)
            return
        elif args.orden == "banco":
            resultado = banco(
                base, args.salida, args.particion, Politica.cargar(args.pesos), reducido=args.reducido
            )
        else:
            if args.semilla < 0:
                cli.error("La semilla debe ser positiva o cero")
            politica = Politica.cargar(args.pesos) if args.metodo == "aprendida" else None
            with abrir_celda(base, args.condicion) as (celda, lado):
                resultado = intento(
                    celda,
                    args.semilla,
                    args.condicion,
                    args.clase,
                    args.metodo,
                    args.salida,
                    lado_mm=lado,
                    politica=politica,
                )
            (args.salida / "resultado.json").write_text(
                json.dumps(resultado, indent=2) + "\n", encoding="utf-8"
            )
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
        print(args.salida.resolve())
    except (ImportError, OSError, ValueError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
