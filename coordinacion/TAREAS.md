# Tareas vigentes — fase obligatoria completa

Contrato técnico: ESPECIFICACION.md. Decisiones: DECISIONES.md. Todas las tareas preservan config.py, reglas oficiales, firmware e infraestructura Brain; sin llamadas reales de creación/registro.

| ID | Responsable | Estado | Dependencia | Entrega/archivos permitidos | Aceptación y pruebas |
| --- | --- | --- | --- | --- | --- |
| ENV-B | Mac / Windows B | COMPLETADA | ninguna | fork Documentos, .venv, requirements-dev.txt, .gitignore | fork correcto/rama servidor, dependencias importables; estado Git revisado sin borrar cambios |
| M01 | Mac | COMPLETADA | reglas de ambos agentes | ESPECIFICACION.md, DECISIONES.md, ESTADO.md, prompts/ | contratos, obligatorios/opcionales, fronteras y casos de aceptación definidos |
| A02 | Windows A | ACEPTADA Y PROBADA | M01 | PedidoPienso/state_machine.py, tests/test_state_machine.py | API exacta de ESPECIFICACION; transiciones/puntuación/negación/NaN/snapshot sin efectos; prompt A02_ESTADOS.md |
| B02-R | Windows B | ACEPTADA; SUITE FINAL PASA | contrato A02 fijado | Recordatorios/ReminderAgent.py, ReminderPrompt.py, tests/test_reminders.py | seis reglas obligatorias, corrección/confirmación/efectos, fechas futuras y tonos, mocks; prompt B02_RECORDATORIOS.md |
| B02-P | Windows B | ACEPTADA; SUITE FINAL PASA | contrato A02 fijado | PedidoPiensoAgent.py, PedidoPiensoPrompt.py, validation.py, tests/test_pedidos.py | diez reglas obligatorias, matching, capacidad y etapas agregadas, confirmación y salida; prompt B02_PEDIDOS.md |
| B01-HTTP | Windows B / Mac | COMPLETADA Y PROBADA | A02, B02-R/P | tests/test_http.py, coordinacion/SERVIDOR.md; app.py solo si fallo probado | cliente Flask y config simulada, /health y /agent sin red/registro, contratos preservados |
| REV-01 | Windows A (sobre código B) / Mac (sobre código A) | ACCEPTED | entregas implementadas | coordinacion/REVISION.md, tests/test_review_cases.py si procede | ACCEPTED o CHANGES REQUIRED por versión exacta; reproducir/corregir/revisar de nuevo; prompt REVISION_OBLIGATORIOS.md |
| M02 | Mac | COMPLETADA EN CÓDIGO; DEMO PENDIENTE | revisión aceptada y pruebas | integración Git, ESTADO.md, checklist | integrar cambios aceptados, ejecutar suite completa, sincronizar B y verificar allí; documentar límites |
| DEMO | equipo | PENDIENTE EXTERNO | M02, DEVICE_ID/ngrok | instrucciones de demo | pedido/alarma reales en reloj con confirmación del operador, sin afirmar resultados no observados |

Cada tarea: leer guías/especificación, modificar únicamente sus archivos, entregar JSON de archivos y notas porque las herramientas remotas fallan. No afirmar tests ejecutados. El Mac inspecciona la entrega, aplica archivos permitidos y ejecuta pruebas por separado. Revisión sobre SHA/archivos inspeccionados. Si hay fallos, prompt de corrección por tarea.

Opcionales pospuestos: audio adicional (B03), consultas/cancelación, secundarios/división/fechas avanzadas, interfaz/firmware. No bloquear las obligaciones en estas mejoras. No iniciar dos trabajos simultáneos sobre los mismos archivos.
