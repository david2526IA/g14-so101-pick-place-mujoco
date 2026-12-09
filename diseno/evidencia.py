"""Produce vídeo y capturas a partir del flujo real del simulador y del banco de reserva."""

import argparse
import json
import subprocess
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from pickplace.ajustes import PESOS, ROOT, activar_base
from pickplace.politica import Politica

BASE_COLOR = (13, 23, 33)
TEXTO = (237, 241, 249)
SUAVE = (173, 190, 208)
ACENTO = (246, 202, 106)
ANCHO, ALTO, FPS = 1920, 1080, 30
FUENTE = "DejaVuSans.ttf"
NEGRITA = "DejaVuSans-Bold.ttf"
CASOS = (
    ("nominal", "dos_revisiones", "Recogida clásica"),
    ("desplazamiento_tardio", "aprendida", "Política aprendida con desplazamiento"),
    ("perdida_visual", "aprendida", "Pérdida de visión y retirada"),
    ("gemelos", "dos_revisiones", "Abstención con piezas gemelas"),
)
ESCENARIOS = {
    "nominal": "Nominal",
    "desplazamiento": "Desplazamiento temprano",
    "desplazamiento_tardio": "Desplazamiento tardío",
    "gemelos": "Piezas gemelas",
    "luz_baja": "Luz baja",
    "cubo_27": "Cubo de 27 mm",
    "cubo_33": "Cubo de 33 mm",
    "rectangular": "Pieza rectangular",
    "perdida_visual": "Pérdida de cámara",
}


def _texto(
    dibujo: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    s: str,
    tamano: int,
    color: tuple,
    negrita: bool = False,
) -> None:
    """Dibuja texto con la fuente que acompaña al formato de evidencias."""
    fuente = ImageFont.truetype(NEGRITA if negrita else FUENTE, tamano)
    dibujo.text(xy, s, fill=color, font=fuente)


def _lamina(titulo: str, subtitulo: str, imagen: Image.Image | None = None) -> Image.Image:
    """Compone una imagen de vídeo con título, datos y aspecto 16:9."""
    base = Image.new("RGB", (ANCHO, ALTO), BASE_COLOR)
    d = ImageDraw.Draw(base)
    _texto(d, (54, 25), "G14 / SO-101 / MUJOCO", 23, ACENTO, True)
    _texto(d, (54, 64), titulo, 48, TEXTO, True)
    _texto(d, (56, 125), subtitulo, 24, SUAVE)
    d.line((55, 169, ANCHO - 55, 169), fill=(54, 74, 94), width=2)
    if imagen is not None:
        base.paste(imagen.resize((1174, 880), Image.Resampling.BICUBIC), (54, 179))
    return base


def _banco(informe: dict) -> Image.Image:
    """Dibuja el recuento por método directamente del JSON de reserva."""
    imagen = _lamina("Evaluación reservada", f"{informe['ciclos']} intentos en MuJoCo")
    d = ImageDraw.Draw(imagen)
    llaves = ("una_imagen", "dos_revisiones", "aprendida")
    for x, nombre in zip((590, 990, 1370), ("Una imagen", "Dos revisiones", "Aprendida"), strict=True):
        _texto(d, (x, 205), nombre, 25, ACENTO, True)
    for i, (escenario, resultados) in enumerate(informe["resultados"].items()):
        y = 266 + i * 79
        d.line((56, y - 10, ANCHO - 56, y - 10), fill=(54, 74, 94), width=2)
        _texto(d, (58, y), ESCENARIOS[escenario], 26, TEXTO)
        for x, metodo in zip((590, 990, 1370), llaves, strict=True):
            r = resultados[metodo]
            leyenda = f"{r['depositos']}/{r['ensayos']} depósitos"
            if r["abstenciones"]:
                leyenda += f" · {r['abstenciones']} abst."
            _texto(d, (x, y), leyenda, 24, SUAVE)
    return imagen


def _clip(titulo: str, escena: str, tiempo: float, captura: bytes) -> Image.Image:
    """Presenta una imagen del ciclo junto a sus datos de contexto."""
    with Image.open(BytesIO(captura)) as imagen:
        cuadro = _lamina(titulo, f"{ESCENARIOS[escena]} · Pieza azul · Semilla 103", imagen)
    d = ImageDraw.Draw(cuadro)
    _texto(d, (1272, 245), f"{tiempo:.2f} s", 53, ACENTO, True)
    _texto(d, (1274, 326), "Tiempo simulado", 25, SUAVE)
    _texto(d, (1274, 440), "Cámara y percepción", 28, TEXTO, True)
    for i, linea in enumerate(
        (
            "La vista cenital muestra la",
            "detección y las revisiones.",
            "",
            "La vista general registra",
            "la trayectoria y el contacto.",
        )
    ):
        _texto(d, (1274, 500 + 42 * i), linea, 27, SUAVE)
    return cuadro


def generar(destino: Path, resumen: Path) -> None:
    """Vuelve a ejecutar casos elegidos, guarda etapas y compone el MP4."""
    base = activar_base()
    from pickplace.banco import Evento, abrir_celda, intento, pintar

    destino.mkdir(parents=True, exist_ok=True)
    politica = Politica.cargar(PESOS)
    informe = json.loads(resumen.read_text(encoding="utf-8"))
    resultados = []
    peliculas = []
    hojas = []
    for condicion, metodo, titulo in CASOS:
        eventos: list[tuple[float, str, bytes]] = []
        fases: dict[str, bytes] = {}

        def registrar(
            evento: Evento,
            eventos: list[tuple[float, str, bytes]] = eventos,
            fases: dict[str, bytes] = fases,
        ) -> None:
            """Conserva el fotograma y su tiempo sin depender de capturas de escritorio."""
            buffer = BytesIO()
            pintar(evento).save(buffer, "JPEG", quality=89)
            recorte = buffer.getvalue()
            eventos.append((evento.tiempo, evento.fase, recorte))
            fases.setdefault(evento.fase, recorte)

        with abrir_celda(base, condicion) as (celda, lado):
            resultado = intento(
                celda, 103, condicion, "azul", metodo, lado_mm=lado, politica=politica, emitir=registrar
            )
        resultados.append(resultado)
        subcarpeta = destino / "fases" / condicion
        subcarpeta.mkdir(parents=True, exist_ok=True)
        for i, captura in enumerate(fases.values(), 1):
            (subcarpeta / f"{i:02d}.jpg").write_bytes(captura)
        peliculas.append((titulo, condicion, eventos))
        hojas.append(_clip(titulo, condicion, eventos[-1][0], eventos[-1][2]))
    (destino / "resultados-demo.json").write_text(json.dumps(resultados, indent=2) + "\n", encoding="utf-8")
    banco = _banco(informe)
    banco.save(destino / "comparacion.webp", "WEBP", quality=91)
    rejilla = Image.new("RGB", (1920, 1080), BASE_COLOR)
    for i, hoja in enumerate(hojas):
        rejilla.paste(hoja.resize((960, 540), Image.Resampling.LANCZOS), ((i % 2) * 960, (i // 2) * 540))
    rejilla.save(destino / "resultados-visuales.webp", "WEBP", quality=91)
    ruta_video = destino / "g14-demostracion.mp4"
    comando = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{ANCHO}x{ALTO}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "22",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(ruta_video),
    ]
    with subprocess.Popen(comando, stdin=subprocess.PIPE) as proceso:
        assert proceso.stdin is not None

        def escribir(imagen: Image.Image, fotogramas: int) -> None:
            """Envía un fotograma al codificador tantas veces como dura su intervalo."""
            datos = imagen.tobytes()
            for _ in range(fotogramas):
                proceso.stdin.write(datos)

        escribir(
            _lamina(
                "Recogida autónoma con SO-101", "Percepción, actualización de consigna, agarre y depósito"
            ),
            3 * FPS,
        )
        for titulo, condicion, eventos in peliculas:
            anterior = 0
            for i, (tiempo, _, captura) in enumerate(eventos):
                proximo = eventos[i + 1][0] if i + 1 < len(eventos) else tiempo + 2.4
                hasta = round(proximo * FPS)
                if hasta > anterior:
                    escribir(_clip(titulo, condicion, tiempo, captura), hasta - anterior)
                    anterior = hasta
        escribir(banco, 4 * FPS)
        proceso.stdin.close()
        if proceso.wait():
            raise RuntimeError("FFmpeg no pudo codificar la demostración")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--salida", type=Path, default=ROOT / "docs/evidencia")
    cli.add_argument("--resumen", type=Path, default=ROOT / "docs/evidencia/resumen.json")
    args = cli.parse_args()
    generar(args.salida, args.resumen)
