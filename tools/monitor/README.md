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

## Salida de Codex en directo

```sh
python3 tools/monitor/live.py --machine "Windows A"
```

Muestra los últimos 100 renglones de la ejecución remota, actualizados cada 2 segundos más latencia de SSH. Conserva el último contenido si falla la conexión; la cabecera indica el fallo. Una ventana por máquina. El Mac coordinador comunica sus avances en el chat; no es una sesión `codex exec` capturable con este visor.

Para registrar una tarea en Windows, desde la raíz del repositorio:

```powershell
node tools/monitor/worker.cjs ruta\tarea.txt "Descripción" read-only
```

Usar `workspace-write` cuando la tarea requiera modificar el proyecto. El worker captura `codex exec --json`, mantiene `.nanoteam/live.log` y archiva eventos, salida e informe final por ejecución en `.nanoteam/runs/`. Estos archivos son locales y están excluidos de Git. No hay garantía de que cada evento sea una línea de texto incremental: los comandos pueden entregar su salida al terminar. Se muestran los mensajes públicos de progreso, no el razonamiento interno del modelo. Evitar secretos en prompts o comandos, porque sus salidas quedan registradas.

Un bloqueo por worker impide dos ejecuciones simultáneas. Si hay una caída abrupta, comprobar que terminó el proceso antes de retirar `.nanoteam/worker.lock`. Mantener abierta la sesión SSH que ejecuta el worker. En esta instalación Start-Process no ha mantenido vivo el worker al cerrar SSH; no se garantiza continuidad si esa sesión se corta. Cerrar una ventana del visor no cierra la sesión de ejecución ni detiene la tarea. La revisión y la publicación de cambios no se ejecutan automáticamente por el visor.

Verificación Windows A: se recibieron mensajes agent_message, command_execution y errores reales. La lectura de archivos dentro del sandbox falló con CreateProcessWithLogonW 267 al iniciar pwsh.exe; queda pendiente resolver ese entorno antes de implementar. El visor no oculta ni interpreta un error de herramienta como éxito.
