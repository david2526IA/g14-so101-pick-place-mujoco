"""Consola FastAPI para ejecutar y revisar un ciclo simulado desde localhost."""

import base64
import json
import logging
from collections import deque
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from threading import Event, Lock, Thread
from time import perf_counter

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .ajustes import CLASES, CONDICIONES, METODOS, ROOT
from .banco import Evento, abrir_celda, intento, pintar
from .politica import Politica

LOGGER = logging.getLogger(__name__)
HISTORIAL = 12


class Orden(BaseModel):
    """Parámetros de una orden de recogida de la interfaz."""

    clase: str
    condicion: str
    metodo: str
    semilla: int = 103
    rapidez: int = 1

    def validar(self) -> None:
        """Restringe la orden a los casos implementados y los ritmos admitidos."""
        if (
            self.clase not in CLASES
            or self.condicion not in CONDICIONES
            or self.metodo not in METODOS
            or not 0 <= self.semilla <= 2**32 - 1
            or self.rapidez not in (1, 4)
        ):
            raise HTTPException(422, "Orden de simulación inválida")


class Sesion:
    """Serializa ciclos, conserva la última imagen y persiste resultados en JSONL."""

    def __init__(self, base: Path, carpeta: Path, politica: Politica) -> None:
        """Inicializa el estado y recupera las últimas ejecuciones en disco."""
        self.base = base
        self.politica = politica
        self.carpeta = carpeta
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.ruta = carpeta / "historial.jsonl"
        self.historial = deque(maxlen=HISTORIAL)
        if self.ruta.is_file():
            for linea in self.ruta.read_text(encoding="utf-8").splitlines():
                try:
                    entrada = json.loads(linea)
                    if isinstance(entrada, dict) and "resultado" in entrada:
                        self.historial.append(entrada)
                except ValueError:
                    continue
        self.lock = Lock()
        self.parar = Event()
        self.estado: dict = {"activa": False, "id": 0, "fase": "En espera", "tiempo": 0.0}

    def iniciar(self, orden: Orden) -> int:
        """Crea un ciclo y rechaza solapamientos con otro brazo simulado."""
        orden.validar()
        with self.lock:
            if self.estado["activa"]:
                raise HTTPException(409, "Ya hay un ciclo activo")
            self.parar.clear()
            ciclo = self.estado["id"] + 1
            self.estado = {
                "activa": True,
                "id": ciclo,
                "fase": "Preparando la bancada",
                "tiempo": 0.0,
                "orden": orden.model_dump(),
            }
            Thread(target=self.ejecutar, args=(orden,), daemon=True).start()
            return ciclo

    def detener(self) -> None:
        """Solicita el final del ciclo en la siguiente muestra simulada."""
        with self.lock:
            if self.estado["activa"]:
                self.parar.set()

    def leer(self) -> dict:
        """Devuelve una instantánea coherente para el navegador."""
        with self.lock:
            return {**self.estado, "historial": list(reversed(self.historial))}

    def ejecutar(self, orden: Orden) -> None:
        """Ejecuta MuJoCo fuera del hilo HTTP y guarda el desenlace."""
        marca = perf_counter()

        def publicar(evento: Evento) -> None:
            """Actualiza el fotograma y acompasa el tiempo de la demostración."""
            espera = evento.tiempo / orden.rapidez - (perf_counter() - marca)
            if espera > 0:
                self.parar.wait(espera)
            buffer = BytesIO()
            pintar(evento).save(buffer, "JPEG", quality=83)
            imagen = "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
            with self.lock:
                self.estado.update(fase=evento.fase, tiempo=evento.tiempo, imagen=imagen)

        try:
            with abrir_celda(self.base, orden.condicion) as (celda, lado):
                resultado = intento(
                    celda,
                    orden.semilla,
                    orden.condicion,
                    orden.clase,
                    orden.metodo,
                    lado_mm=lado,
                    politica=self.politica,
                    emitir=publicar,
                    parar=self.parar,
                )
        except Exception:
            LOGGER.exception("Falló el ciclo de MuJoCo")
            resultado = {
                "exito": False,
                "abstencion": False,
                "motivo": "error_simulador",
                "clase": orden.clase,
                "metodo": orden.metodo,
                "condicion": orden.condicion,
            }
        registro = {"fecha": datetime.now(UTC).isoformat(timespec="seconds"), "resultado": resultado}
        with self.lock:
            try:
                with self.ruta.open("a", encoding="utf-8") as archivo:
                    archivo.write(json.dumps(registro, allow_nan=False) + "\n")
            except OSError:
                self.estado["aviso"] = "El historial no pudo guardarse en disco."
            self.historial.append(registro)
            self.estado.update(activa=False, resultado=resultado)
            if resultado["motivo"] == "error_simulador":
                self.estado["fase"] = "Error del simulador"


def crear_aplicacion(base: Path, salida: Path, politica: Politica) -> FastAPI:
    """Sirve recursos locales y restringe los controles mutantes al origen del visor."""
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    sesion = Sesion(base, salida, politica)
    fuentes = ROOT / "pickplace/interfaz"
    evidencia = ROOT / "docs/evidencia"
    app.mount("/recursos", StaticFiles(directory=fuentes))

    @app.middleware("http")
    async def validar_origen(request: Request, siguiente: object) -> object:
        """Verifica el origen de las órdenes enviadas desde un navegador."""
        origen = request.headers.get("origin")
        if request.method == "POST" and origen and origen != str(request.base_url).rstrip("/"):
            return JSONResponse({"detail": "Origen de control no permitido"}, status_code=403)
        return await siguiente(request)

    @app.get("/")
    def interfaz() -> FileResponse:
        """Entrega la consola local."""
        return FileResponse(fuentes / "index.html")

    @app.get("/api/estado")
    def estado() -> dict:
        """Devuelve la fase, la imagen y el historial de la sesión."""
        return sesion.leer()

    @app.post("/api/iniciar", status_code=202)
    def iniciar(orden: Orden) -> dict:
        """Acepta un ciclo nuevo y devuelve su identificador."""
        return {"id": sesion.iniciar(orden)}

    @app.post("/api/detener", status_code=202)
    def detener() -> dict:
        """Solicita la cancelación del ciclo activo."""
        sesion.detener()
        return {"aceptada": True}

    @app.get("/api/banco")
    def datos_banco() -> FileResponse:
        """Entrega las métricas de reserva incluidas con la versión."""
        return FileResponse(evidencia / "resumen.json", media_type="application/json")

    return app
