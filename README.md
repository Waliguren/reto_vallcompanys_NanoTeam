# NanoTeam — agentes para el reto Vall Companys

Backend Flask compatible con Brain para `PedidoPienso` y `Recordatorios`. Brain recibe el audio del reloj, transcribe, selecciona el agente, conserva `previous_state` y devuelve texto/voz al reloj. Este proyecto valida datos y ejecuta los helpers oficiales después de confirmar.

## Preparar y comprobar

En Windows B, copia de trabajo: `C:\Users\Usuario\Documents\reto_vallcompanys-main`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q tests
```

Para una copia nueva, crear antes `.venv` con `py -3.12 -m venv .venv` (o la versión instalada). Código orientado a Python 3.11+, validación ejecutada con las versiones indicadas en `coordinacion/ESTADO.md`. Las pruebas usan datos y respuestas de Brain simulados; no registran dispositivos ni crean pedidos reales.

## Ejecutar con el reloj

Seguir `GUIA_PARTICIPANTES.md`: configurar el DEVICE_ID de la etiqueta y la URL pública ngrok terminada en `/agent`. Solo un backend del equipo debe registrarse para ese reloj. Mantener el puerto de ngrok y LOCAL_PORT iguales. Con el entorno activo, ejecutar `python app.py`; `/health` permite comprobar el proceso. La demo con reloj/Brain tiene una checklist propia y no se presupone por pasar pruebas locales.

## Diseño y coordinación

- `coordinacion/ESPECIFICACION.md`: contratos y requisitos.
- `coordinacion/TAREAS.md` y `ESTADO.md`: tareas y evidencias reales.
- `coordinacion/DECISIONES.md`: decisiones y límites.
- `coordinacion/prompts/`: prompts de implementación, revisión y corrección.
- `coordinacion/REVISION.md`: incidencias y aceptación por versión.
- `tools/monitor/README.md`: chat del equipo y workers de Codex. Es una herramienta de desarrollo distinta del backend del reto.

Se preservan las guías y reglas oficiales del repositorio original. La fase obligatoria prioriza validación determinista, confirmación vigente y salida de conversación; las mejoras opcionales se registran como pendientes cuando no estén implementadas.
