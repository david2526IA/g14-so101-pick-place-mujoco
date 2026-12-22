# Cómo contribuir

Antes de cambiar un método, reproduce el ejemplo del README y guarda la versión de Python, el comando, el resultado esperado y el observado. Para describir un error, aporta un caso mínimo sin credenciales, rutas privadas ni grabaciones personales.

Trabaja en una rama independiente. Incluye una prueba de regresión, documenta las unidades y explica si el cambio modifica el protocolo o solo la implementación. Conserva los fallos y las abstenciones. No uses las escenas reservadas para ajustar un modelo.

Antes de proponer un cambio, ejecuta las pruebas indicadas en el README y revisa [las comprobaciones de integración](.github/workflows/calidad.yml). Si sustituyes datos, identifica su origen y actualiza los informes asociados. Separa los resultados simulados de las observaciones físicas.
