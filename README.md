# G14 · Recogida y depósito autónomos con SO-101

**English summary.** A color command triggers a simulated SO-101 to detect a target,
plan a pick, optionally refresh its visual estimate and place the object. The
paired evaluation includes moved targets and visually indistinguishable objects.

Pide al SO-101 que recoja una pieza **azul** o **naranja**. El brazo recibe la posición
del objeto que detecta la cámara cenital, hace dos revisiones mientras se acerca y
lleva el cubo al destino. Si hay varias piezas compatibles o no encuentra la clase,
el comando termina antes de mover el brazo. Se reutilizan la bancada, los modelos y
la física de contacto de G10. [Base G10 v0.3.2](https://github.com/david2526IA/sam2-robot-manipulation/releases/tag/v0.3.2)

![Percepción, nueva observación, traslado y depósito del cubo azul en MuJoCo](docs/evidencia/cuatro-fases.webp)

## Resultado reservado

| Condición | Una imagen | Dos revisiones |
| --- | ---: | ---: |
| Nominal | 12/12 depósitos | 12/12 depósitos |
| Desplazamiento de 13 mm a los 0,25 s | 0/12 depósitos | 12/12 depósitos |
| Desplazamiento de 13 mm a los 0,40 s | 0/12 depósitos | 12/12 depósitos |
| Dos piezas azules | 12/12 abstenciones | 12/12 abstenciones |

Son **96 intentos en 48 casos pareados**. Con dos revisiones se completaron los 36
casos que admitían depósito. El ciclo exitoso duró 11,1 s de simulación. La mediana
del error final por condición quedó entre 4,55 y 4,66 mm. El comparador usa la misma
trayectoria con una sola estimación inicial. Ambos se abstuvieron antes de mover
el brazo si la orden era ambigua o la clase solicitada no estaba presente.
[Protocolo](docs/protocolo.md) · [CSV](docs/evidencia/ciclos.csv) · [Resumen](docs/evidencia/resumen.json)

## Reproducción local

El argumento `--g10` debe apuntar a G10 v0.3.2 con sus fuentes y el modelo del SO-101
respetando la atribución original. G14 no necesita los pesos de SAM. En un checkout
limpio de G10, instala el modelo según su guía. [Instrucciones para los modelos](https://github.com/david2526IA/sam2-robot-manipulation/blob/v0.3.2/diseno/README.md#abrir-la-interfaz)

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

python -m pickplace --g10 /ruta/a/g10 ciclo azul --condicion desplazamiento_tardio
python -m pickplace --g10 /ruta/a/g10 banco
PYTHONPATH=/ruta/a/g10 python -m pytest -q
```

La primera orden guarda las imágenes y el diagnóstico de un ciclo. La segunda crea
el CSV y el resumen de la reserva. Se probó Python 3.11.15, MuJoCo 3.5.0 y render EGL.

## Fase siguiente

El banco actual se ejecuta en MuJoCo con el SO-101, dos cubos de 30 mm y un destino fijo.
La comparación con una política aprendida, la generalización a otros objetos y la
validación física siguen pendientes. Los desplazamientos deliberados se aplican antes
del descenso. El ciclo todavía necesita evaluarse frente a perturbaciones posteriores.
