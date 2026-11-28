# Cola vigente — mantener Brain

Estados: LISTA para investigación/diseño; BORRADOR para implementación dependiente de contrato. No se ha iniciado ninguna tarea nueva. Los casos de negocio anteriores se conservan en TAREAS_ANTERIORES.md como referencia, no como asignación vigente.

## A01 — LISTA — Integración Brain y contrato de estados
Responsable: Windows A. Entregar coordinacion/INTEGRACION_BRAIN.md y ESTADOS.md. Leer app.py, PedidoPienso y las guías. Documentar flujo reloj→Brain→/agent, entrada/salida exactas, previous_state, helpers y cierre. Separar contrato existente de propuestas. Definir eventos, transiciones e invariantes: captura, validación, resumen, confirmación, creación, error y salida. Una propuesta del LLM no habilita PP_CREATE. Correcciones invalidan confirmación. No modificar firmware ni registrar endpoints reales. Acordar con B la interfaz de state_machine.py.

## A02 — BORRADOR — Implementar máquina de estados
Depende de A01 revisada por Mac y acordada con B; entorno de ejecución operativo. Archivos: PedidoPienso/state_machine.py y tests/test_state_machine.py. Módulo sin efectos externos; transiciones deterministas, eventos de validación/rechazo/confirmación/corrección/salida. Probar confirmación obsoleta, estados inválidos y salida desde cualquier estado. B conserva las validaciones de negocio y los efectos reales.

## B01 — LISTA — Servidor compatible con Brain
Responsable: Windows B. Inspeccionar app.py, call_LLM.py y GUIA_PARTICIPANTES.md. Entregar coordinacion/SERVIDOR.md: cómo ejecutar /health y /agent, probar contratos sin registrar ni llamar a servicios reales, integrar el módulo de A y conservar build_result(). Proponer cambios mínimos, sin reescribir infraestructura ya resuelta. Concretar con A el contrato del módulo de estados.

## B02 — BORRADOR — Lógica de los agentes
Depende del contrato A01/B01 y disponibilidad de A02 para integración de estados. Implementar las reglas obligatorias de PedidoPienso: matching oficial con aclaraciones, granja vigente, lote, capacidades acumuladas, programas MADRES/ENGORDE, consumos proyectados, límites 5000–27000, confirmación y cierre. Probar con Brain simulado. Integrar con el módulo de A, sin cambiarlo simultáneamente. Crear pedidos solo tras validar y confirmar el resumen vigente. Después abordar Recordatorios con sus reglas, no considerar terminado el reto con solo PedidoPienso.

## B03 — LISTA para diseño; implementación pendiente — Audio adicional
Diseñar servicio de transcripción para pruebas fuera del recorrido normal de Brain. Documentar formatos, límites de audio, errores y proveedor necesario; no inventar disponibilidad de modelos, claves ni GPU. Mantener endpoint separado y opción de pruebas sin proveedor real. La conexión de Brain a ese servicio no se presupone. Primero concretar para qué pruebas lo necesita el equipo.

## M01 — Mac — Revisión e integración
Revisar contratos y SHAs, incorporar tareas aceptadas y verificar flujo completo con mocks. Solo el ordenador designado registra el backend real del equipo. Mantener monitor y chat de salidas. No afirmar trabajo remoto activo sin procesos/salidas comprobados.
