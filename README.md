# G14 · Simulación de recogida y depósito con SO-101 y control visual en MuJoCo

[Ejecutar la demo](#ejecutar-la-demo-interactiva) · [Ver el vídeo](docs/evidencia/g14-demostracion.mp4) · [Consultar resultados](#resultados) · [Reproducir el experimento](docs/guia.md)

Elige una pieza por su color y observa cómo el brazo la localiza, la recoge y comprueba el depósito. La consola permite mover la pieza durante la aproximación, simular una pérdida de cámara y comparar tres estrategias de control en la misma escena.

**Prueba clave.** Cuando la pieza se desplazó 13 mm, el método de imagen única completó 0 de 24 depósitos. Tanto el control clásico con dos revisiones como la política aprendida completaron 24 de 24. Los resultados corresponden a simulación.

| Entorno probado | Interfaz | Banco de evaluación |
|---|---|---|
| Linux · Python 3.11 · MuJoCo 3.5 | Navegador local · puerto 8744 | 108 escenas × 3 métodos · 324 intentos |

Se incluyen los pesos, las mallas del SO-101, los [archivos de diseño](diseno/ENCARGO.md) y la [galería de evidencias](docs/evidencia/README.md). La demo funciona sin robot físico.

![Consola del SO-101 después de un depósito verificado en MuJoCo](docs/evidencia/consola-escritorio.png)

## Ejecutar la demo interactiva

La consola simula el brazo en tu ordenador y muestra imágenes de la cámara virtual. No requiere conectar un robot ni entrenar un modelo. El entorno probado es Linux con Python 3.11. OSMesa permite renderizar por CPU. En Windows puedes utilizar Ubuntu en WSL2 con Python 3.11 y abrir la dirección local en tu navegador.

Si tienes [uv](https://docs.astral.sh/uv/) y Ubuntu, ejecuta estos comandos. Para instalar con venv y pip consulta [Reproducir](#reproducir).

```bash
git clone https://github.com/david2526IA/g14-so101-pick-place-mujoco.git
cd g14-so101-pick-place-mujoco
sudo apt-get update
sudo apt-get install -y libosmesa6
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt
MUJOCO_GL=osmesa LP_NUM_THREADS=4 .venv/bin/python -m pickplace servir
```

Abre [la consola G14](http://127.0.0.1:8744/) con la terminal en marcha. Para terminar pulsa Ctrl+C. Si has descargado el ZIP de GitHub, extrae el contenido y empieza dentro de la carpeta que contiene `requirements.txt`.

1. Elige **Azul**, **Desplazamiento tardío** y **Una imagen**. Pulsa **Iniciar ciclo**. La pieza se mueve 13 mm y el brazo conserva la posición inicial. Observa el fallo de elevación.
2. Conserva la pieza y el escenario. Cambia a **Política aprendida** y repite. La política revisa la posición dos veces. Compara el resultado en el historial y pulsa **Descargar registro** para guardar el JSON del último intento.
3. Prueba **Piezas gemelas**. Si hay dos objetivos posibles, el sistema se abstiene. Con **Pérdida de cámara** y **Dos revisiones clásicas** se retira durante la aproximación.

La tabla inferior resume el banco de referencia. El historial corresponde a tus ejecuciones locales. Para estudiar las diferencias y calcular el número de ensayos, abre [E1](https://github.com/david2526IA/e1-evaluacion-robotica) en otra terminal. Cada aplicación funciona por separado.

## Resultados

La reserva contiene **324 intentos y 108 casos pareados**. Las dos estrategias con
reobservación completaron los **24 de 24 casos** con desplazamientos de 13 mm.
La imagen única completó 0 de 24. Ambos métodos con reobservación se retiraron
en los **12 casos con pérdida de cámara**. Los tres se abstuvieron antes de mover el
brazo en los 12 casos de clase ambigua o ausente.

| Método | Depósitos de 108 ensayos | Abstenciones | Error mediano de los depósitos |
| --- | ---: | ---: | ---: |
| Una imagen | 66 | 12 | 4,35 mm |
| Dos revisiones clásicas | 78 | 24 | 4,35 mm |
| Política aprendida | 72 | 24 | 4,33 mm |

El bloque rectangular expuso el límite del método aprendido. Registró **0 de 12
depósitos**, frente a **6 de 12** con dos revisiones clásicas. Los dos métodos
completaron los 24 casos con cubos de 27 y 33 mm. La política aprende dónde recoger
la pieza y comparte el planificador articular y la pinza con el método clásico.
[Informe](docs/resultados.md) · [Protocolo](docs/protocolo.md) · [CSV](docs/evidencia/ciclos.csv) ·
[Gráfica de resultados](docs/evidencia/comparacion.webp)

## Reproducir

En Ubuntu instala antes Python 3.11 con venv y la biblioteca de renderizado con `sudo apt-get install libosmesa6`. Si ya dispones de EGL puedes usar `export MUJOCO_GL=egl` en lugar de OSMesa. Ejecuta desde la raíz del repositorio.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
export MUJOCO_GL=osmesa LP_NUM_THREADS=4
python -m pytest -q
python -m pickplace servir
```

La consola se abre en [localhost:8744](http://127.0.0.1:8744/). Las imágenes muestran
la simulación y el registro de cada ejecución queda en `salidas/consola`.

```bash
python -m pickplace ciclo azul --metodo aprendida --condicion desplazamiento_tardio
python -m pickplace banco
python -m pickplace entrenar
python -m diseno.evidencia
```

La demostración usa FFmpeg y DejaVu Sans. El banco principal se ejecutó en Linux
con Python 3.11.15, MuJoCo 3.5.0 y EGL. En Linux puede usarse
`MUJOCO_GL=osmesa LP_NUM_THREADS=4` con `libosmesa6`.
[Arquitectura](docs/arquitectura.md) · [Atribuciones](dependencias/README.md) ·
[Guía de validación física](docs/validacion-fisica.md)

## Procedencia y colaboración

La [bancada G10 y el modelo SO-101](dependencias/README.md) conservan sus avisos y licencias. Los archivos de simulación, las capturas y los modelos editables se describen en la [galería](docs/evidencia/README.md).

[Cómo contribuir](CONTRIBUTING.md) · [Cambios](CHANGELOG.md) · [Citación](CITATION.cff)

**Autor** [David (@david2526IA)](https://github.com/david2526IA)
