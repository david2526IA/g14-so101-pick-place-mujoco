# Protocolo G14

La orden pide un bloque azul o naranja. La cámara cenital alimenta un detector de
componentes por color. Cero o varias respuestas terminan en abstención. La bancada
simulada exige contacto de ambos dedos, una elevación mínima de 25 mm, apoyo y
liberación, error de depósito de hasta 12 mm y movimiento del vecino de hasta 2 mm.

- **Una imagen** estima la consigna XY por proyección pinhole y la conserva hasta el agarre.
- **Dos revisiones** vuelve a calcular XY a los 0,30 y 0,50 s de aproximación.
- **Aprendida** sustituye la estimación de XY por un regresor entrenado con demostraciones
  y observa en los mismos momentos. Comparte detector, envolvente, cinemática
  inversa y control de la pinza con el método clásico.

La regresión con regularización L2 aprende a convertir 11 rasgos de la máscara y
el tamaño configurado en la posición XY que conoce un experto simulado. Las semillas
1000–1015 se usan para obtener ejemplos en los tres tamaños de entrenamiento.
La evaluación de la reserva usa exclusivamente las seis semillas de
`config/banco.toml`, aparte de las de desarrollo y entrenamiento.

Cada semilla se aplica a dos órdenes, tres métodos y nueve condiciones. Las dos
perturbaciones de movimiento desplazan 13 mm al objetivo, en Y, a los 0,25 y 0,40 s.
Cada escena empieza con ±5 mm en XY y ±6° de giro. Las demás condiciones elevan la
ambigüedad, reducen la luz, cambian la geometría a cubos de 27 o 33 mm o a una caja
de 30 × 22,8 × 30 mm, o simulan pérdida de cámara a los 0,40 s. El método de una
imagen conserva su estimación bajo pérdida, de modo que se reporta su depósito y
también que continuó sin observación disponible.

Se informan depósitos, abstenciones, motivo, error de destino, duración simulada y
tiempo de percepción, que incluye renderizado y detección. La verdad del simulador
se consulta para puntuar y generar demostraciones. La política recibe únicamente
la máscara, el tamaño configurado y sus parámetros guardados.
