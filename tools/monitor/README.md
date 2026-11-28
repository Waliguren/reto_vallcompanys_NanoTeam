# Monitor de NanoTeam

Desde la raíz del proyecto en el Mac:

```sh
python3 tools/monitor/monitor.py
```

Consulta local y SSH cada 10 segundos. No inicia tareas ni consume una llamada al modelo. Cerrar el monitor no detiene agentes. `--once` permite una consulta. Requiere Python 3 y SSH, con las identidades de los servidores previamente verificadas.

Configuración: copiar `machines.example.json` a `machines.local.json` y completar host/key de cada Windows. Este archivo local no se publica.

Estado remoto TRABAJANDO significa que se detecta un proceso codex exec/review. La aplicación abierta, un app-server o una sesión interactiva no se contabilizan. DISPONIBLE significa que no se detecta ese proceso; no prueba que una tarea haya concluido con éxito. Un proceso bloqueado puede seguir apareciendo activo: consultar su informe/log para diagnosticarlo. SIN CONEXIÓN no equivale a detenido.

Cada ejecutor debe escribir `.nanoteam-task.json` en la raíz de su copia al empezar/cambiar/finalizar una tarea, con este formato:

```json
{"description":"T02: validación de silos", "state":"en curso", "updated_at":"2026-11-28T14:00:00+01:00"}
```

El monitor muestra ese estado como declarado, con su fecha: no inventa una tarea a partir del proceso. El coordinador local también actualiza este archivo; su estado se indica como LOCAL, no como proceso remoto verificado. No hay porcentajes estimados. Los informes de entrega y revisión siguen en coordinacion/.
