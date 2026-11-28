# Evidencias de validación

## Ejecuciones reales del coordinador

- Mac, Python 3.15, `.venv/bin/python -m pytest -q tests`: 340 passed, candidato final aceptado.
- Windows B, Python 3.14, `.venv\Scripts\python.exe -m pytest -q tests --tb=short`: 340 passed, misma solución y pruebas sincronizadas. Se comprobaron versiones anteriores antes de reemplazar archivos y se guardaron respaldos locales en .nanoteam/pre-sync/.
- Tests de la interfaz de coordinación: siete casos de autorización, cabecera anti-envío cruzado, cola/idempotencia y preservación de mensajes. Las pruebas de conversación reales de ambos Codex no se confunden con pruebas de negocio del reto.

## Cobertura funcional

- Estados: PP/REM, confirmación explícita, fingerprint vigente, correcciones/negación/salida y entradas inválidas.
- Pedido: granja vigente, lotes activos y elección, matching/códigos, varios piensos/repartos, capacidad acumulada, total inclusivo 5000–27000 y cantidades no finitas, MADRES y ENGORDE con consumos proyectados por etapa/mínimos/máximos, última etapa sin medicado.
- Recordatorios: fecha/hora real y futura, DST, texto vacío, tonos permitidos/default, cambios/captura/confirmación/salida.
- Efectos: cero creación antes de validación/confirmación vigente, un helper por flujo válido, receipt real exigido, error/resultado incierto sin falso éxito ni reenvío automático del mismo efecto durante esa conversación.
- HTTP de producción: cliente Flask, config ficticia, LLM/Brain simulados, sin registro ni red. Casos de JSON inválido devuelven 400 antes de llamar al LLM.

## Límites que no acreditan los mocks

No se ha probado Python 3.11/3.12 ni el registro/transportes reales de Brain, creación real en BBDD, reloj o sonido de alarma. Checklist física en CHECKLIST_DEMO.md. No se promete exactamente una creación ante reenvío de un estado viejo o pérdida de red sin soporte de idempotencia del backend.
