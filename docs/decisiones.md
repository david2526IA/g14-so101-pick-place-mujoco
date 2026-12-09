# Decisiones técnicas

- La bancada y el controlador articular provienen de G10. La versión incluida extiende el
  tamaño de las cajas en el eje Y y conserva la configuración original por defecto.
- Los métodos comparten detección, cinemática y pinza. El cambio entre clásico y aprendizaje
  afecta la elección de las consignas XY. Esta decisión hace comparables los resultados.
- La política se guarda como matrices JSON versionadas. La estimación debe permanecer dentro
  de la zona calibrada y a menos de 10 mm de la observación analítica.
- Las imágenes de evidencia y las del navegador provienen de ejecuciones de MuJoCo.
  La portada de Blender representa la bancada y el CAD define la instalación del estudio.
- La pérdida de cámara se aplica sobre la entrada de percepción. Los contactos físicos
  de MuJoCo se conservan para medir el efecto de continuar o retirarse.
