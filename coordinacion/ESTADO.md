# Estado del proyecto — fase obligatoria implementada

## Completado y comprobado
- Fork NanoTeam correcto en Windows B: C:\Users\Usuario\Documents\reto_vallcompanys-main, rama equipo/servidor-agentes; entorno .venv con Flask/Requests/Pytest/tzdata.
- Máquina de estados compartida y lógica de PedidoPienso/Recordatorios implementadas; transporte y helpers originales conservados.
- 340 pruebas pasan en Mac (Python 3.15) y Windows B (Python 3.14), incluidos /agent real con config/LLM/Brain simulados y regresiones independientes.
- Ambos controladores aceptados por revisión independiente de Windows A, con informes y hashes en REVISION.md y revisiones/.
- Prompts de implementación, revisión y corrección guardados en prompts/; arquitectura, dependencias y criterios en ESPECIFICACION.md/TAREAS.md.
- El chat permite enviar prompts y responder a los Windows, con cola por máquina, continuidad y salidas públicas.

## Límites y pendientes
El usuario ha identificado la etiqueta: raton3. DEVICE_ID está configurado únicamente en config.py local de Windows B. El backend está arrancado con Flask en 127.0.0.1:5000, sin auto-registro. Ngrok 3.39.13 está instalado, pero el túnel devuelve ERR_NGROK_4018 por falta de autenticación. Hace falta configurar su authtoken directamente en Windows B para obtener la URL y registrar el endpoint. No se ha registrado un backend en Brain ni probado el reloj, la creación real o el sonido. Seguir CHECKLIST_DEMO.md cuando estén disponibles esos datos. La configuración del reloj se mantiene local; tokens y firmware no se modificaron ni se publicaron.
No se ha ejecutado la matriz Python 3.11/3.12 preferida. Los agentes son compatibles en sintaxis con esas versiones, pero esa ejecución no se afirma.
La CLI de Codex no puede usar sus herramientas de sandbox en los Windows por un fallo de arranque; no se desactivó el aislamiento. Los Codex recibieron fuentes y entregaron código estructurado, el coordinador revisó/aplicó archivos y ejecutó pytest por SSH en el venv. Los informes distinguen generación, revisión estática y pruebas reales.

## Opcionales pospuestos
Consultas/cancelación, expresiones relativas, secundarios/división/fechas avanzadas, transcripción adicional e interfaz de reloj. Brain ya ofrece transcripción y voz; no se duplican como requisito del /agent obligatorio.
