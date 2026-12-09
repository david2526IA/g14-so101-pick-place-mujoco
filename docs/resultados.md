# Resultado de la comparación en MuJoCo

La política de imitación se ajustó en CPU con 1.152 observaciones, 16 semillas
y tres tamaños de entrenamiento. La mediana del error de posición en los datos
de entrenamiento fue de 0,079 mm. Las seis semillas de evaluación se mantuvieron
separadas. [Registro del entrenamiento](../entrenamiento/resumen-entrenamiento.json) ·
[Demostraciones](../entrenamiento/demostraciones.csv) · [Pesos](../entrenamiento/politica.json)

| Escenario | Una imagen | Dos revisiones | Aprendida |
| --- | ---: | ---: | ---: |
| Nominal | 12/12 | 12/12 | 12/12 |
| Desplazamiento temprano | 0/12 | 12/12 | 12/12 |
| Desplazamiento tardío | 0/12 | 12/12 | 12/12 |
| Piezas gemelas | 12 abstenciones | 12 abstenciones | 12 abstenciones |
| Luz baja | 12/12 | 12/12 | 12/12 |
| Cubo de 27 mm | 12/12 | 12/12 | 12/12 |
| Cubo de 33 mm | 12/12 | 12/12 | 12/12 |
| Pieza rectangular | 6/12 | 6/12 | 0/12 |
| Cámara perdida | 12/12 | 12 abstenciones | 12 abstenciones |

Con la pieza rectangular, el método aprendido registró 12 fallos de depósito.
El clásico a dos revisiones completó los seis bloques azules y falló con las seis
órdenes naranjas en la fase de depósito. El resultado caracteriza la combinación
de percepción, pinza y trayectoria de la prueba. La regularización de la política
y el tamaño medido durante calibración forman parte de la configuración ensayada.
[CSV por ciclo](evidencia/ciclos.csv) · [Resumen](evidencia/resumen.json)

Durante la pérdida de cámara, la imagen única pudo continuar por haber conservado
la posición anterior dentro de la escena. Los otros dos métodos detectaron la
ausencia de imagen útil y retiraron el brazo durante la aproximación. La medición
de éxito físico se obtiene de contactos y posiciones de MuJoCo. La simulación
registra ambas cosas para poder distinguir el movimiento de su resultado.
[Vídeo](evidencia/g14-demostracion.mp4) · [Capturas](evidencia/resultados-visuales.webp)
