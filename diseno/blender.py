"""Aísla la celda SO-101 y renderiza la bancada utilizada en G14."""

import sys
from pathlib import Path

import bpy


def main() -> None:
    """Guarda la escena editable y renderiza la portada a 1080p."""
    destino = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    escena = bpy.data.scenes["SO-101"]
    bpy.context.window.scene = escena
    for otra in list(bpy.data.scenes):
        if otra != escena:
            bpy.data.scenes.remove(otra)
    bpy.data.orphans_purge(do_recursive=True)
    escena.name = "G14 · Estación SO-101"
    escena["Origen"] = "Bancada de G10 v0.3.2. Diseño de la celda simulada de G14."
    escena.render.resolution_x = 1920
    escena.render.resolution_y = 1080
    escena.render.resolution_percentage = 100
    escena.cycles.samples = 20
    escena.render.filepath = "//g14-portada.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(destino / "G14_estacion.blend"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
