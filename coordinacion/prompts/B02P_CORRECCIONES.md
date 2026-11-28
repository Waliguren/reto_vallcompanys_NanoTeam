# B02-P-C1 — Correcciones de integración

El candidato de B pasó 103 tests propios. El coordinador reprodujo fallos adicionales en tests/test_review_cases.py y corrigió:

- Texto con sustitutos Unicode aislados en propuesta o estado previo: validar UTF-8 al leer texto del pedido, kilos en cadena y datos oficiales, devolver captura sin excepciones ni efectos.
- PP_INFO_* del extractor: señal negativa que invalida confirmación y avisa de consulta no disponible; nunca un permiso de efecto. Caso: resumen → «¿Hay alguna granja disponible?» con PP_INFO_FARMS → «sí», cero creación en esa confirmación.
- Matching de códigos: ignorar separadores únicamente si da una coincidencia oficial única (P1 frente a P-1); no aproximar a otro código numérico desconocido ni elegir empates.
- Etapas intermedias: aplicar exactamente mínimo proyectado >= umbral, incluido umbral cero. No exigir kilos ficticios de una etapa cuyo mínimo ya está satisfecho.

Preservar cambios del coordinador y tests/test_http.py de /agent real. No crear otra máquina de estados, no tocar Recordatorios o config. Producción autorizada solo PedidoPiensoAgent.py, PedidoPiensoPrompt.py y validation.py; pruebas de regresión en tests. Resultado local tras integración: 328 tests pasan; pendiente revisión independiente de A y ejecución final en Windows B. No afirmar ejecución propia ni prueba física.

## C2 — Hallazgos independientes de A

- En confirmación pura no convertir el eco del lote del extractor (03/3/tres) en una elección nueva: mantener origen automático/elección previa.
- Juntar candidatos de nombre exacto y alias numérico; si «Nueve» nombra otra granja distinta de 0009, pedir desambiguación.
- Vincular el lote con su granja oficial mediante metadato servidor; cambiar granja sin lote nuevo obliga a resolver lotes de nuevo. Mantener esa procedencia en captura y no borrar la selección si solo cambió un alias de la misma granja.
- Guardar copia del pedido normalizado autorizado antes de processResponse. Una corrección de fecha/lote no se compara contra el propio objeto ya mutado: validar y resumir el valor nuevo.

El coordinador convirtió los casos del revisor en tests y aplicó las correcciones. La suite completa pasa con 335 casos en Mac; pendiente nueva revisión independiente por el mismo contrato. No modificar esos cambios al sincronizar.

## C3/C4 — Evitar regresiones en ecos de lote
No eliminar retiradas vacías ni cambios de lote explícito al confirmar: solo se descarta un eco equivalente del lote que había sido automático. No borrar el origen del lote por aparecer ese campo en una propuesta del modelo: cambiar granja oficial invalida la selección vinculada a la anterior, con elección posterior si hay varios activos, incluso si el extractor repite el lote. Regresiones agregadas; 340 pruebas locales pasan.
