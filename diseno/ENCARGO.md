# Diseño y evidencia de G14

La geometría de bancada de G10 corresponde a la celda reutilizada en el ensayo.
Incluye el tablero de 500 × 380 × 18 mm, el soporte cenital, la zona verde y la
posición de referencia del SO-101. El conjunto FreeCAD y su STEP conservan la
geometría de origen. La escena Blender presenta el brazo de G14 en esa bancada.
[Diseño G10 v0.3.2](https://github.com/david2526IA/sam2-robot-manipulation/releases/tag/v0.3.2)

| Entregable | Archivo |
| --- | --- |
| Bancada editable | [FreeCAD](archivos/G14_bancada.FCStd) |
| Sólidos de bancada | [STEP](archivos/G14_bancada.step) |
| Estación editable | [Blender](archivos/G14_estacion.blend) |
| Portada en 1920 × 1080 | [Render](archivos/g14-portada.png) |
| Ejecución en MuJoCo | [Vídeo](../docs/evidencia/g14-demostracion.mp4) |
| Capturas de etapas | [Fases](../docs/evidencia/fases/) |

Para regenerar la escena de G14, abrir `G10_Celulas.blend` del ZIP de diseño de
G10 v0.3.2 y ejecutar
`blender -b G10_Celulas.blend --python-exit-code 1 --python diseno/blender.py -- diseno/archivos`.
