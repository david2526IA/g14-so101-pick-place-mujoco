"""Ejecución pareada, observaciones de aprendizaje y trazas de los ciclos simulados."""

import csv
import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from statistics import median
from threading import Event
from time import perf_counter
from tomllib import load
from unicodedata import normalize

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from seguimiento.manipulacion import MODELOS, PIEZAS, Celda, Medicion, puntuar_ciclo

from .ajustes import CONFIG, METODOS
from .control import Deteccion, RechazoVisual, detectar, revisar, validar_consigna
from .politica import Politica

MOMENTO = {"desplazamiento": 0.25, "desplazamiento_tardio": 0.40, "perdida_visual": 0.40}
DESPLAZAMIENTO_MM = 13
GEOMETRIA = {"cubo_27": (27.0, 1.0), "cubo_33": (33.0, 1.0), "rectangular": (30.0, 0.76)}
ELEVACION_MIN_MM = 25
MOVIMIENTO_VECINO_MAX_MM = 2
LADO_NOMINAL_MM = 30.0
Observador = Callable[[Deteccion, float, np.ndarray], None]


@dataclass(frozen=True)
class Evento:
    """Imagen y fase de una simulación, sin modificar la dinámica."""

    fase: str
    tiempo: float
    rgb: np.ndarray
    mascara: np.ndarray | None = None


@contextmanager
def abrir_celda(
    raiz: Path, condicion: str, geometria: tuple[float, float] | None = None
) -> Iterator[tuple[Celda, float]]:
    """Compila la geometría solicitada y garantiza la liberación del renderizador."""
    lado, factor_y = geometria or GEOMETRIA.get(condicion, (LADO_NOMINAL_MM, 1.0))
    ajustes = {} if factor_y == 1.0 else {"factor_y": factor_y}
    celda = Celda(raiz / MODELOS["so101"], lado_mm=lado, **ajustes)
    try:
        yield celda, lado
    finally:
        celda.cerrar()


def pintar(evento: Evento) -> Image.Image:
    """Compone una imagen anotada para el visor, el vídeo y las capturas."""
    rgb = evento.rgb.copy()
    if evento.mascara is not None:
        mask = evento.mascara
        rgb[mask] = (rgb[mask] * 0.62 + np.array([45, 237, 177]) * 0.38).astype(np.uint8)
    imagen = Image.fromarray(rgb)
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rectangle((0, 0, imagen.width, 31), fill=(18, 30, 43))
    texto = f"SIMULACIÓN · {evento.fase} · {evento.tiempo:.2f} s"
    try:
        fuente = ImageFont.truetype("DejaVuSans.ttf", 16)
    except OSError:
        fuente = ImageFont.load_default(size=16)
        texto = normalize("NFKD", texto.replace("·", "-")).encode("ascii", "ignore").decode("ascii")
    dibujo.text((12, 6), texto, fill=(232, 241, 252), font=fuente)
    return imagen


def _rgb(celda: Celda, condicion: str, perdida: bool) -> np.ndarray:
    """Inyecta el cambio de luz o la pérdida de imagen solo en el canal observado."""
    imagen = celda.imagen()
    if perdida and condicion == "perdida_visual":
        return np.full_like(imagen, 24)
    if condicion == "luz_baja":
        return np.round(imagen * 0.57).astype(np.uint8)
    return imagen


def intento(
    celda: Celda,
    semilla: int,
    condicion: str,
    clase: str,
    metodo: str,
    fotos: Path | None = None,
    *,
    lado_mm: float = LADO_NOMINAL_MM,
    politica: Politica | None = None,
    observador: Observador | None = None,
    emitir: Callable[[Evento], None] | None = None,
    parar: Event | None = None,
) -> dict:
    """Ejecuta un comando y puntúa depósitos, abstenciones y fallos con el mismo protocolo."""
    if metodo == "aprendida" and politica is None:
        raise ValueError("El método aprendido necesita pesos entrenados")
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
        "lado_mm": lado_mm,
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
    indice_foto = 0
    perdida = False
    if fotos:
        fotos.mkdir(parents=True, exist_ok=True)

    def mostrar(
        fase: str, rgb: np.ndarray, mascara: np.ndarray | None = None, guardar: bool = True
    ) -> None:
        """Publica una observación y guarda solo las etapas seleccionadas."""
        nonlocal indice_foto
        evento = Evento(fase, round(float(celda.datos.time), 4), rgb, mascara)
        if emitir:
            emitir(evento)
        if fotos and guardar:
            indice_foto += 1
            pintar(evento).save(fotos / f"{indice_foto:02d}.png")

    def decidir(deteccion: Deteccion) -> np.ndarray:
        """Entrega la consigna del método y opcionalmente registra una demostración."""
        if observador is not None:
            observador(deteccion, lado_mm, celda.datos.body(clase).xpos[:2].copy())
        if metodo == "aprendida":
            assert politica is not None
            return validar_consigna(politica.decidir(deteccion.mascara, lado_mm), deteccion)
        return deteccion.xy_m

    inicio = perf_counter()
    imagen = _rgb(celda, condicion, perdida)
    try:
        candidato = detectar(celda, clase, imagen)
        consigna = decidir(candidato)
    except RechazoVisual as error:
        notas.update(abstencion=True, motivo=str(error), ms_percepcion=(perf_counter() - inicio) * 1000)
        mostrar(f"Abstención: {str(error).replace('_', ' ')}", imagen)
        return notas
    notas["ms_percepcion"] = (perf_counter() - inicio) * 1000
    notas["error_recogida_inicial_mm"] = float(np.linalg.norm(consigna - iniciales[clase][:2]) * 1000)
    mostrar(f"Orden: recoger {clase}", imagen, candidato.mascara)

    def corregir() -> np.ndarray:
        """Renueva la consigna y cancela el ciclo si pierde la observación."""
        comienzo = perf_counter()
        imagen_actual = _rgb(celda, condicion, perdida)
        try:
            nueva = revisar(celda, clase, candidato, imagen_actual)
            salida = decidir(nueva)
        except RechazoVisual:
            mostrar("Revisión sin una observación válida", imagen_actual)
            raise
        finally:
            notas["ms_percepcion"] += (perf_counter() - comienzo) * 1000
        notas["revisiones"] += 1
        mostrar(f"Revisión visual {notas['revisiones']}", imagen_actual, nueva.mascara)
        return salida

    perturbada = False
    fase_anterior = ""
    continuo = metodo != "una_imagen"
    try:
        for i, muestra in enumerate(
            celda.ciclo(
                consigna,
                cada=25,
                observar=corregir if continuo else None,
                segunda_revision=continuo,
                ajustar_altura=True,
            )
        ):
            muestras.append(muestra)
            if parar is not None and parar.is_set():
                notas["motivo"] = "cancelado"
                break
            if condicion in MOMENTO and not perturbada and muestra.tiempo + 1e-8 >= MOMENTO[condicion]:
                if condicion == "perdida_visual":
                    perdida = True
                else:
                    sentido = 1 if clase == "naranja" else -1
                    celda.desplazar_pieza(clase, 0, sentido * DESPLAZAMIENTO_MM)
                perturbada = True
            cambio = muestra.fase != fase_anterior
            if (fotos and cambio) or (emitir and (cambio or i % 3 == 0)):
                mostrar(muestra.fase, celda.imagen("general"), guardar=cambio)
            fase_anterior = muestra.fase
    except RechazoVisual as error:
        for i, muestra in enumerate(celda.aparcar(cada=25)):
            muestras.append(muestra)
            if (i == 0 and fotos) or (emitir and i % 3 == 0):
                mostrar(muestra.fase, celda.imagen("general"), guardar=i == 0)
        notas.update(motivo=str(error), abstencion=True)
    except ValueError:
        notas["motivo"] = "cinematica"
    if muestras:
        notas["duracion_sim_s"] = round(muestras[-1].tiempo, 4)
    if not notas["motivo"] and muestras:
        valores = puntuar_ciclo(clase, iniciales, muestras)
        for campo in ("exito", "error_deposito_mm", "elevacion_mm", "movimiento_otra_pieza_mm"):
            notas[campo] = valores[campo]
        if not notas["exito"]:
            notas["motivo"] = next(
                motivo
                for motivo, verifica in (
                    ("contacto", valores["contacto_ambos_dedos"]),
                    ("elevacion", valores["elevacion_mm"] >= ELEVACION_MIN_MM),
                    ("vecino", valores["movimiento_otra_pieza_mm"] <= MOVIMIENTO_VECINO_MAX_MM),
                    ("deposito", False),
                )
                if not verifica
            )
    categoria = "Depósito verificado" if notas["exito"] else f"Fin: {notas['motivo']}"
    if fotos or emitir:
        mostrar(categoria, celda.imagen())
    return notas


def configuracion() -> dict:
    """Lee la partición experimental y comprueba que las semillas sean disjuntas."""
    with CONFIG.open("rb") as archivo:
        config = load(archivo)
    semillas = config["entrenamiento"] + config["desarrollo"] + config["reserva"]
    if len(semillas) != len(set(semillas)):
        raise ValueError("Las semillas de entrenamiento, desarrollo y reserva deben ser disjuntas")
    return config


def _resumir(filas: list[dict], condiciones: list[str], metodos: tuple[str, ...]) -> dict:
    """Agrega ensayos, abstenciones y error final por condición y método."""
    resultados = {}
    for condicion, metodo in product(condiciones, metodos):
        total = [f for f in filas if f["metodo"] == metodo and f["condicion"] == condicion]
        depositos = [f["error_deposito_mm"] for f in total if f["exito"]]
        resultados.setdefault(condicion, {})[metodo] = {
            "ensayos": len(total),
            "depositos": len(depositos),
            "abstenciones": sum(f["abstencion"] for f in total),
            "abstenciones_sin_movimiento": sum(f["abstencion"] and f["duracion_sim_s"] == 0 for f in total),
            "error_deposito_mediana_mm": median(depositos) if depositos else None,
        }
    return resultados


def banco(
    raiz_g10: Path, salida: Path, particion: str, politica: Politica, *, reducido: bool = False
) -> dict:
    """Evalúa los tres métodos con idéntica geometría, imágenes iniciales y perturbaciones."""
    config = configuracion()
    condiciones = config["condiciones"][:4] if reducido else config["condiciones"]
    semillas = config[particion][:1] if reducido else config[particion]
    salida.mkdir(parents=True, exist_ok=True)
    filas = []
    for condicion in condiciones:
        with abrir_celda(raiz_g10, condicion) as (celda, lado):
            for semilla, clase, metodo in product(semillas, config["clases"], METODOS):
                fotos = None
                if semilla == semillas[0] and clase == "azul":
                    fotos = salida / "ejemplos" / condicion / metodo
                filas.append(
                    intento(
                        celda, semilla, condicion, clase, metodo, fotos, lado_mm=lado, politica=politica
                    )
                )
    with (salida / "ciclos.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(filas)
    resumen = {
        "particion": particion,
        "casos_pareados": len(filas) // len(METODOS),
        "ciclos": len(filas),
        "resultados": _resumir(filas, condiciones, METODOS),
    }
    (salida / "resumen.json").write_text(json.dumps(resumen, indent=2) + "\n", encoding="utf-8")
    return resumen
