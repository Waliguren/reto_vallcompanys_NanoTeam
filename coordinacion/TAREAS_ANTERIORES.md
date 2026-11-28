# Archivo histórico; sustituido por TAREAS.md

# Cola inicial — pendiente de especificación por A

Estado inicial de todas las tareas: BORRADOR. A puede partirlas en entregas más pequeñas y marcar LISTA cuando el contrato y los criterios estén concretados.

## T01 — Contrato y flujo conversacional
Responsable de especificación/revisión: A. Implementación: B.
Archivos: PedidoPienso/, tests/. Dependencias: especificación de A.
Definir y probar normalización de respuestas malformadas, conservación del pedido entre turnos, captura, resumen, confirmación y salida. ModelName debe permanecer PedidoPienso. Una propuesta del LLM PP_CREATE o Validado=Si no autoriza crear. Corregir datos exige nuevo resumen y confirmación. Salir llama a end_conversation(); errores conservan conversación. En esta entrega, la creación permanece bloqueada hasta integrar la validación real de T02 y los controles de T03.

## T02 — Validación obligatoria y resolución
Dependencia: contrato T01. Archivos: PedidoPienso/, tests/.
Cubrir las reglas oficiales 1–8: una granja existente/vigente; lote activo con elección si hay varios; códigos oficiales obtenidos de Brain y aclaración ante matching ambiguo; varias líneas y silos; capacidad acumulada por silo; positivos y total inclusivo 5000–27000; MADRES según silo/programa; ENGORDE según etapa y consumos proyectados agregados, mínimos y máximos, sin medicado en última etapa. Cubrir los límites exactos y ambos lados de cada umbral. No aplicar etapas a MADRES. No habilitar opcionales de forma implícita.

## T03 — Creación y pruebas de integración local
Dependencias: T01 y T02. Archivos: PedidoPienso/, tests/.
Aplanar líneas sin alterar cantidades, piensos, silos u observaciones. Crear únicamente el resumen vigente confirmado y validado. Con mocks comprobar cero llamadas a create_pedido en captura, error, consulta, salida o confirmación obsoleta; una llamada en un flujo válido normal. Verificar comportamiento ante fallo de Brain sin falso éxito. Analizar reintentos: no afirmar garantía global de exactamente una creación sin soporte de idempotencia del backend. Mantener build_result().

## T04 — Revisión y demostración
A revisa SHA entregado; B corrige. Ejecutar los seis casos de la checklist oficial, más capacidad acumulada, límites globales, cambio de pedido tras resumen y salida. Pruebas locales con mocks primero. La demostración real con Brain/reloj se realiza en el ordenador designado con la configuración del equipo y confirmación del operador para pedidos. Registrar qué se comprobó realmente y qué queda pendiente. Recordatorios sigue fuera de esta primera fase.
