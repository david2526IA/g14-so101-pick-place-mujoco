"""Rutas compartidas y condiciones de simulación para las entradas del proyecto."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "dependencias/g10"
CONFIG = ROOT / "config/banco.toml"
PESOS = ROOT / "entrenamiento/politica.json"
CONDICIONES = (
    "nominal",
    "desplazamiento",
    "desplazamiento_tardio",
    "gemelos",
    "luz_baja",
    "cubo_27",
    "cubo_33",
    "rectangular",
    "perdida_visual",
)
CLASES = ("azul", "naranja")
METODOS = ("una_imagen", "dos_revisiones", "aprendida")


def activar_base(base: Path = BASE) -> Path:
    """Hace visible la interfaz de la bancada y elige EGL si falta una selección."""
    base = base.resolve()
    if not (base / "seguimiento/manipulacion.py").is_file() or not (base / "modelos/so101").is_dir():
        raise ValueError("La base debe contener la bancada y el modelo del SO-101")
    os.environ.setdefault("MUJOCO_GL", "egl")
    if str(base) not in sys.path:
        sys.path.insert(0, str(base))
    return base
