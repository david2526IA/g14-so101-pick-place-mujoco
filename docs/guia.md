# Del primer ciclo a la reserva completa

Sigue la [instalación](../README.md#reproducir). Los comandos siguientes parten de la raíz, con el entorno virtual activo. La consola sirve la interfaz en la propia máquina. Para comparar desde la terminal, abre otra terminal con el mismo entorno o detén el servidor con Ctrl+C.

## Tres experimentos con la misma pieza

Selecciona azul y semilla 103. Primero prueba la posición nominal. Después compara la misma perturbación con y sin corrección. Usa carpetas distintas para conservar las imágenes.

```bash
python -m pickplace ciclo azul --semilla 103 --metodo una_imagen --condicion nominal --salida salidas/base
python -m pickplace ciclo azul --semilla 103 --metodo una_imagen --condicion desplazamiento_tardio --salida salidas/fija
python -m pickplace ciclo azul --semilla 103 --metodo aprendida --condicion desplazamiento_tardio --salida salidas/correccion
```

Abre el archivo `resultado.json` de cada carpeta. En el segundo ensayo la pieza se desplaza 13 mm a los 0,40 s. En el tercero la revisión de los 0,50 s permite corregir el objetivo. La política estima XY a partir de la máscara. El planificador y la pinza son comunes a los tres métodos. El [protocolo](protocolo.md) especifica los límites de contacto, elevación y depósito.

| Campo | Cómo interpretarlo |
|---|---|
| exito, abstencion, motivo | Un depósito válido, una retirada deliberada y un fallo de manipulación son resultados diferentes. |
| revisiones | Número de observaciones adicionales durante la aproximación. |
| elevacion_mm, error_deposito_mm | Altura alcanzada y distancia al destino. Un valor ausente no equivale a cero. |
| duracion_sim_s, ms_percepcion | Tiempo del mundo simulado y tiempo de cálculo del equipo, respectivamente. |

Prueba también `gemelos` para observar una abstención antes del movimiento y `perdida_visual` para ver una retirada. Continuar sin cámara puede acabar en depósito. Por eso se informa de las abstenciones por separado.

## Comprobar la reserva

```bash
python -m pickplace banco --particion desarrollo --reducido --salida salidas/prueba
python -m pickplace banco --particion reserva --salida salidas/reserva
python -m pickplace.verificar salidas/reserva/ciclos.csv
```

La prueba corta genera 24 filas. La completa genera 324. El [verificador](../pickplace/verificar.py) exige una fila por semilla, condición, color y método. Compara éxito, abstención y motivo con el [CSV distribuido](evidencia/ciclos.csv). Sale con error si una decisión cambia, falta una escena o hay duplicados. Se puede ejecutar con Python 3.11 sin instalar MuJoCo.

El 22 de diciembre de 2026 se repitió la reserva con Linux, Python 3.11, MuJoCo 3.5 y EGL. Coincidieron las 324 decisiones y el resumen JSON. Variaron los tiempos de percepción, tres errores iniciales de recogida, un error de depósito y una elevación. La diferencia geométrica máxima fue de 0,16 mm. El banco corto también se ejecutó con OSMesa en un entorno limpio.

## Entrenar sin alterar la referencia

```bash
python -m pickplace entrenar --salida salidas/modelo
python -m pickplace --pesos salidas/modelo/politica.json banco --particion desarrollo --salida salidas/modelo_dev
```

[El entrenamiento](../pickplace/entrenar.py) recoge demostraciones y ajusta una regresión regularizada. Inspecciona la tabla y los pesos antes de evaluar. Ajusta hiperparámetros solo en desarrollo. Si modificas el diseño después de ver la reserva, crea otra reserva independiente para confirmar el cambio.

## Analizar con E1

Si instalaste el comando de E1, ejecuta desde G14 lo siguiente.

```bash
e1 g14 salidas/reserva/ciclos.csv config/banco.toml > salidas/analisis.md
```

E1 agrupa por semilla para conservar las dependencias entre escenas. Para revisar el banco sin E1 basta con el [informe local](resultados.md).

## Diagnóstico

- Si EGL falla al abrir la cámara virtual, instala libosmesa6 y exporta `MUJOCO_GL=osmesa` antes de iniciar Python.
- Si ROS carga complementos incompatibles, ejecuta `env -u PYTHONPATH PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q`.
- Si el puerto está ocupado, usa `python -m pickplace servir --puerto 8750` y abre 127.0.0.1 en ese puerto.
- Si falta un modelo, comprueba que descargaste también [la bancada incluida](../dependencias/README.md). El vídeo, Blender y FreeCAD son opcionales para ejecutar la simulación.
