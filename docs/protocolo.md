# Recogida autónoma en MuJoCo

Un comando pide una pieza azul o naranja. La cámara cenital toma una imagen real del
simulador. El sistema proyecta al plano de recogida los componentes compatibles por color,
rechaza cero o varias respuestas y, con una única respuesta plausible, envía XY al ciclo
clásico de G10. La confirmación posterior observa de nuevo antes de bajar la pinza.

- Métodos pareados: **una imagen** y **dos revisiones** durante la aproximación. Ambos arrancan
  con la misma imagen, usan el mismo brazo y heredan los límites del ciclo de G10.
- Partición de reserva: seis posiciones iniciales por clase, con variación de ±5 mm en XY y
  ±6° en orientación, en cuatro condiciones. El cubo se desplaza 13 mm en Y tras 0,25 s o
  0,40 s de aproximación en las condiciones correspondientes. En gemelos, los dos cubos son azules.
- En la reserva hay 48 pares. En 36 se espera depósito y en 12 se espera detenerse antes de
  un movimiento si el objetivo no está presente o es indistinguible.
- El éxito físico en simulación sigue el criterio de G10: contacto de ambos dedos, elevación
  de al menos 25 mm, apoyo y liberación, error de depósito de hasta 12 mm y movimiento
  del vecino de hasta 2 mm. Las poses verdaderas se consultan solo para puntuar y generar las
  perturbaciones. Se registran duración de simulación, error final y motivo de rechazo.
- Esta comparación evalúa percepción y frecuencia de observación con el mismo planificador.
  La comparación con una política de control aprendida se incorpora como experimento posterior.
