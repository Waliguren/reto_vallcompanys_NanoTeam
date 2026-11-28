# B02-R-C1 — Correcciones tras revisión independiente

Resultado del revisor A: CHANGES REQUIRED sobre el candidato Recordatorios f2fba70511d204ae04af18caf1bd318f0fe113116a60404f9c189bb424f5a9d9. El coordinador aplica estas correcciones durante la integración y las devuelve al implementador como contrato revisado; no sobrescribirlas al entregar otra tarea.

1. Validar UTF-8 de campos de la propuesta y del estado previo antes del fingerprint; sustituir únicamente datos previos no utilizables por valores vacíos, conservar los demás y pedir aclaración sin crear. Reproducir Texto='\\ud800' y verificar captura/no excepción/no efecto.
2. Reconocer «Cancélalo»/«Cancélala» como cancelación de recurso no soportada y borrar el permiso/resumen anterior. Una propuesta REM_CANCEL puede bloquear la creación y pedir aclaración, pero nunca autorizar cancelación/creación. Probar resumen → cancélalo → sí, cero helpers.
3. La palabra «hoy» dentro del texto explícito de una alarma no es su fecha. Excluir texto citado o introducido por «con el texto» del clasificador de relativas; conservar ediciones válidas. Probar fecha previa + hora concreta + texto citado.
4. Usar zona de calendario sustituible en pruebas y tzdata como dependencia runtime Windows (ya declarada por coordinador).
5. Sustituir la confianza en el adaptador Flask local de tests por pruebas del /agent real con config/LLM/Brain simulados (tests/test_http.py ya añadido por coordinador). No borrar esos tests.
6. Mantener rechazo explícito de 24:00 independiente de la versión de time.fromisoformat, corregido por coordinador tras fallo real en Python 3.15.

Archivos de producción permitidos solo Recordatorios/ReminderAgent.py; pruebas tests/test_reminders.py y tests/test_review_cases.py. Preservar prompts/reglas, app.py, estados y PedidoPienso. Tras aplicar: ejecutar suite, entregar versión exacta y resultados reales, solicitar nueva revisión independiente A. No afirmar sonido en reloj por pruebas simuladas.

## C2–C5 — Preservación de correcciones y contenido
REM_INFO_LIST también bloquea creación e invalida resumen. Las correcciones relativas dejan Fecha pendiente; una Hora retirada se conserva vacía y múltiples horas ambiguas también requieren aclaración. Usar un único helper de parte temporal que excluya texto citado o introducido como mensaje tanto para detectar fechas como extraer horas. No reconstruir una hora previa que el usuario retiró ni tomar horas del contenido del recordatorio. Casos del revisor reproducidos en tests; R-C5 aceptado por A sobre hash c368fa6026a29d2a1bda829a0db93171c1e1bb9e6dd4f7bbe8bccaf33ebeaeb0.
