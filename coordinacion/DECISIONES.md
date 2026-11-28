# Decisiones técnicas

- D01: mantener Brain, reloj y contrato /agent; completar agentes obligatorios antes de audio adicional/opcionales.
- D02: una sola implementación pura de transiciones (A) utilizada por los controladores de negocio (B). API exacta en ESPECIFICACION.md; revisión/integración por Mac.
- D03: confirmación explícita ligada al fingerprint de un resumen normalizado; metadatos nuevos del LLM nunca autorizan efectos. Validación de negocio determinista.
- D04: efectos exclusivamente mediante helpers de brain_api, pruebas sin red ni dispositivo. Un fallo incierto de creación bloquea reenvíos automáticos; no se afirma idempotencia del backend.
- D05: las herramientas de Codex fallan actualmente en ambos Windows dentro de su sandbox. No desactivar aislamiento para avanzar: proporcionar fuentes en los prompts, recibir entregas estructuradas, revisarlas y aplicar únicamente archivos permitidos. Ejecutar pruebas por separado y registrar quién/cuándo las ejecutó.
- D06: Windows B solo tiene Python 3.14 instalado. Usar un venv aislado con ese intérprete disponible para comprobar el trabajo; preservar compatibilidad de código con 3.11/3.12 preferidos y registrar que falta esa matriz de ejecución. No instalar otro intérprete sin necesidad.
- D07: tzdata es necesario para ZoneInfo en instalaciones Windows sin base IANA; se admite esa dependencia. Flask/Requests conservan las versiones del reto, pytest solo como dependencia de desarrollo.

- D08: se modifica únicamente la entrada HTTP de app.py para rechazar tipos inválidos antes de .get/.strip. Necesidad reproducida por seis pruebas que devolvían 500 o éxito aparente para JSON de tipo incorrecto; ahora 400 sin llamar al LLM. Se preservan rutas, helpers y ciclo de agentes.

- D09: vincular el lote a la granja oficial del servidor, no a la presencia del campo en la propuesta del extractor. Cambiar granja obliga a resolver lote de nuevo; con varios activos se escoge en un turno posterior. Se preserva selección para alias de la misma granja y se distinguen ecos automáticos de retiradas/cambios explícitos.
