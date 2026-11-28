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

## Interfaz de chat

```sh
python3 tools/monitor/chat/server.py
```

Abrir http://127.0.0.1:8765 en este Mac. El servidor reutiliza las conexiones SSH verificadas; permite ver conversaciones y enviar prompts autenticados a los Windows. Ofrece una conversación por máquina, mensajes legibles, comandos/resultados plegables, seguimiento automático y copia de conversación. Consulta las máquinas cada 3 segundos más la duración de SSH. El estado y la hora de la última consulta distinguen una desconexión de una máquina disponible.

Windows A y B muestran los registros del worker. El Mac muestra los avances que el coordinador registra en `.nanoteam/coordinator.log`, no una copia automática de este chat. Para los mensajes, usar el mismo formato `[fecha ISO] COORDINADOR: texto`. La máquina B permanece sin configurar hasta añadir su acceso a machines.local.json. El historial visible está acotado a las últimas 500 líneas; los registros completos de cada ejecución permanecen en `.nanoteam/runs/`.

Mantener el servidor activo para recibir nuevas salidas y ejecutar los mensajes enviados. No requiere paquetes externos ni servicios de hosting.

### Acceso desde los ordenadores del equipo

```sh
python3 tools/monitor/chat/server.py --lan
```

El servidor escucha en la red local en el puerto 8765. En los Windows abrir `http://IP-DEL-MAC:8765`. Deben poder alcanzar el Mac por la red. El acceso remoto exige el código guardado en `.nanoteam/chat-access-code`; no compartirlo en Git. Se envía mediante formulario y la sesión usa una cookie HttpOnly y SameSite Strict de hasta ocho horas. Reiniciar el servidor invalida las sesiones. El acceso local por loopback no necesita código. Este modo utiliza HTTP en la red del equipo, sin publicar el visor en Internet. El navegador integrado puede usar origen opaco (`null`); la autenticación sigue exigiendo el código completo.

Los mensajes con bloques Markdown delimitados por tres acentos graves muestran un botón Copiar código por bloque. Se copia su contenido sin los delimitadores ni la etiqueta de lenguaje. En HTTP de red usa copia compatible con contextos no seguros; si el navegador rechaza copiar, permite seleccionar el código. La interfaz continúa siendo un visor: no refleja automáticamente código enviado a este chat de Codex salvo que el coordinador lo registre en el visor.

Validación: acceso real desde Windows A (API sin sesión 401, login 303, API con sesión 200), entrada al visor desde su URL de red y confirmación Copiado en un bloque bash.


### Escribir a los Codex de Windows

Seleccionar Windows A/B, escribir el mensaje y pulsar Enviar. Consulta usa sandbox read-only; Desarrollo usa workspace-write. Se continúa exclusivamente la sesión que inició este worker, guardada en `.nanoteam/session-id`; no se retoma arbitrariamente la última sesión del usuario. Si no existe una sesión previa, se crea una. El prompt se registra en la conversación con autor Tú. Los mensajes sucesivos conservan el historial visible y sus informes por ejecución.

Si un Codex está ejecutando un turno, los mensajes quedan en cola (máximo diez por máquina). Se envían al terminar ese turno: no interrumpen una herramienta ni responden a un cuadro de aprobación del sistema. Un turno que pregunta y finaliza puede recibir la respuesta como continuación. Hay un solo consumidor por máquina y el worker remoto usa bloqueo; no se ejecutan dos mensajes simultáneos del chat sobre el mismo proyecto. Un worker externo activo provoca error, sin sobreescribirlo ni reintentar automáticamente.

El servidor del Mac mantiene abierta la conexión SSH durante cada ejecución. Si se reinicia, las tareas pendientes se marcan interrumpidas y no se reejecutan sin intervención; comprobar los procesos remotos antes de reenviar. Los mensajes y estados de cola se guardan localmente en `.nanoteam/dispatch/`, excluidos de Git. La API exige sesión del equipo para clientes remotos y una cabecera de aplicación para evitar envíos accidentales desde otra web. El identificador de petición evita duplicados del mismo envío.

Validación del envío: siete pruebas de autorización/idempotencia/cola y dos turnos reales en Windows B, verificando que el segundo recordó la palabra del primero. La prueba de conversación no acredita que el sandbox de Windows A pueda ejecutar herramientas; ese fallo permanece separado.
