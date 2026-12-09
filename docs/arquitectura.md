# Arquitectura

```mermaid
flowchart LR
  A["Orden por color"] --> B["Cámara cenital y detección"]
  B --> C["Proyección clásica"]
  B --> D["Política de imitación"]
  C --> E["Validación de consigna"]
  D --> E
  E --> F["Cinemática, pinza y MuJoCo"]
  F --> B
  F --> G["Contacto, elevación y depósito"]
  G --> H["Informe y consola"]
```

`control.py` valida la identidad por color y el área de trabajo. `politica.py`
carga parámetros numéricos y genera una consigna en metros. `banco.py` ejecuta la
trayectoria y puntúa contactos, elevación y posición final con verdad simulada.
`web.py` mantiene un ciclo activo por instancia con historial JSONL y puntuación.
El modo de una imagen y los dos modos con reobservación comparten la misma dinámica.
