"""Banco pareado que separa percepción, simulación y evaluación del resultado."""

import csv
import json
from itertools import product
from pathlib import Path
from statistics import median
from time import perf_counter
from tomllib import load
from unicodedata import normalize

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from seguimiento.manipulacion import MODELOS, PIEZAS, Celda, Medicion, puntuar_ciclo

from .control import RechazoVisual, detectar, revisar

CONFIG = Path(__file__).resolve().parents[1] / "config/banco.toml"
MOMENTO = {"desplazamiento": 0.25, "desplazamiento_tardio": 0.40}
DESPLAZAMIENTO_MM = 13
METODOS = ("una_imagen", "dos_revisiones")


def _imagen(celda: Celda, ruta: Path, texto: str, mascara: np.ndarray | None = None) -> None:
    """Guarda el render observado con contorno y estado del ciclo."""
    imagen = Image.fromarray(celda.imagen())
    if mascara is not None:
        tinta = np.asarray(imagen).copy()
        tinta[mascara] = (tinta[mascara] * 0.62 + np.array([45, 237, 177]) * 0.38).astype(np.uint8)
        imagen = Image.fromarray(tinta)
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rectangle((0, 0, imagen.width, 31), fill=(18, 30, 43))
    try:
        fuente = ImageFont.truetype("DejaVuSans.ttf", 16)
    except OSError:
        fuente = ImageFont.load_default(size=16)
        texto = normalize("NFKD", texto.replace("·", "-")).encode("ascii", "ignore").decode("ascii")
    dibujo.text((12, 6), texto, fill=(232, 241, 252), font=fuente)
    imagen.save(ruta)


def intento(
    celda: Celda, semilla: int, condicion: str, clase: str, metodo: str, fotos: Path | None = None
) -> dict:
    """Ejecuta un comando sin clics y clasifica depósitos, abstenciones y fallos."""
    celda.reiniciar()
    celda.piezas_gemelas(condicion == "gemelos")
    rng = np.random.default_rng(semilla)
    dx, dy = rng.uniform(-5, 5, size=2)
    celda.desplazar_pieza(clase, dx, dy, giro_deg=float(rng.uniform(-6, 6)))
    iniciales = {nombre: celda.datos.body(nombre).xpos.copy() for nombre in PIEZAS}
    notas = {
        "semilla": semilla,
        "condicion": condicion,
        "clase": clase,
        "metodo": metodo,
        "exito": False,
        "abstencion": False,
        "motivo": "",
        "duracion_sim_s": 0.0,
        "error_recogida_inicial_mm": None,
        "error_deposito_mm": None,
        "elevacion_mm": None,
        "movimiento_otra_pieza_mm": None,
        "revisiones": 0,
        "ms_percepcion": 0.0,
    }
    muestras: list[Medicion] = []
    if fotos:
        fotos.mkdir(parents=True, exist_ok=True)
    inicio = perf_counter()
    try:
        candidato = detectar(celda, clase)
    except RechazoVisual as error:
        notas.update(abstencion=True, motivo=str(error), ms_percepcion=(perf_counter() - inicio) * 1000)
        if fotos:
            _imagen(celda, fotos / "01-rechazo.png", f"SIMULACIÓN · {str(error).replace('_', ' ')}")
        return notas
    notas["ms_percepcion"] = (perf_counter() - inicio) * 1000
    notas["error_recogida_inicial_mm"] = float(np.linalg.norm(candidato.xy_m - iniciales[clase][:2]) * 1000)
    if fotos:
        _imagen(
            celda, fotos / "01-observacion.png", f"SIMULACIÓN · Orden: recoger {clase}", candidato.mascara
        )

    def corregir() -> np.ndarray:
        """Obtiene otra imagen y cancela el ciclo antes de bajar si hay dudas."""
        comienzo = perf_counter()
        try:
            nueva = revisar(celda, clase, candidato)
        finally:
            notas["ms_percepcion"] += (perf_counter() - comienzo) * 1000
        notas["revisiones"] += 1
        if fotos:
            _imagen(
                celda,
                fotos / f"02-revision-{notas['revisiones']}.png",
                "SIMULACIÓN · Revisión de posición",
                nueva.mascara,
            )
        return nueva.xy_m

    desplazada = False
    levantada = False
    try:
        for muestra in celda.ciclo(
            candidato.xy_m,
            cada=25,
            observar=corregir if metodo == "dos_revisiones" else None,
            segunda_revision=metodo == "dos_revisiones",
            ajustar_altura=True,
        ):
            muestras.append(muestra)
            if condicion in MOMENTO and not desplazada and muestra.tiempo + 1e-8 >= MOMENTO[condicion]:
                sentido = 1 if clase == "naranja" else -1
                celda.desplazar_pieza(clase, 0, sentido * DESPLAZAMIENTO_MM)
                desplazada = True
            if fotos and muestra.fase == "Traslado" and not levantada:
                _imagen(celda, fotos / "03-traslado.png", "SIMULACIÓN · Traslado por el SO-101")
                levantada = True
    except RechazoVisual as error:
        muestras.extend(celda.aparcar(cada=25))
        notas.update(motivo=str(error), abstencion=True)
    except ValueError:
        notas["motivo"] = "cinematica"
    if muestras:
        notas["duracion_sim_s"] = muestras[-1].tiempo
    if not notas["motivo"] and muestras:
        valores = puntuar_ciclo(clase, iniciales, muestras)
        for campo in ("exito", "error_deposito_mm", "elevacion_mm", "movimiento_otra_pieza_mm"):
            notas[campo] = valores[campo]
        if not notas["exito"]:
            notas["motivo"] = next(
                motivo
                for motivo, verifica in (
                    ("contacto", valores["contacto_ambos_dedos"]),
                    ("elevacion", valores["elevacion_mm"] >= 25),
                    ("vecino", valores["movimiento_otra_pieza_mm"] <= 2),
                    ("deposito", False),
                )
                if not verifica
            )
    if fotos:
        categoria = "Depósito verificado" if notas["exito"] else f"Fin: {notas['motivo']}"
        _imagen(celda, fotos / "04-final.png", f"SIMULACIÓN · {categoria}")
    return notas


def banco(raiz_g10: Path, salida: Path, particion: str) -> dict:
    """Evalúa las dos estrategias en los mismos casos y guarda el resultado."""
    with CONFIG.open("rb") as archivo:
        config = load(archivo)
    salida.mkdir(parents=True, exist_ok=True)
    filas = []
    celda = Celda(raiz_g10 / MODELOS["so101"])
    try:
        for semilla, condicion, clase, metodo in product(
            config[particion], config["condiciones"], config["clases"], METODOS
        ):
            fotos = None
            if semilla == config[particion][0] and clase == "azul":
                fotos = salida / "ejemplos" / condicion / metodo
            filas.append(intento(celda, semilla, condicion, clase, metodo, fotos))
    finally:
        celda.cerrar()
    with (salida / "ciclos.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(filas)
    resultados = {}
    for condicion, metodo in product(config["condiciones"], METODOS):
        total = [f for f in filas if f["metodo"] == metodo and f["condicion"] == condicion]
        depositos = [f["error_deposito_mm"] for f in total if f["exito"]]
        resultados.setdefault(condicion, {})[metodo] = {
            "ensayos": len(total),
            "depositos": len(depositos),
            "abstenciones": sum(f["abstencion"] for f in total),
            "abstenciones_sin_movimiento": sum(f["abstencion"] and f["duracion_sim_s"] == 0 for f in total),
            "error_deposito_mediana_mm": median(depositos) if depositos else None,
        }
    resumen = {"particion": particion, "ciclos": len(filas), "resultados": resultados}
    (salida / "resumen.json").write_text(json.dumps(resumen, indent=2) + "\n", encoding="utf-8")
    return resumen
