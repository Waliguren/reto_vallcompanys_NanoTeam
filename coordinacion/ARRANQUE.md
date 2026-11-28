# Dos cuentas, tres funciones

A combina arquitecto y revisor; B implementa. No hacen falta tres cuentas ni tres procesos para estas tres funciones. Este paquete prepara el flujo, no establece comunicación automática entre chats.

## Preparación en 60 minutos
- Minutos 0–10: crear el fork público del equipo y dar acceso GitHub al compañero. Ambos clonan ese mismo fork en sus ordenadores. Crear una rama de coordinación y otra de implementación. Copiar estos archivos al fork y compartirlos mediante commit/push.
- Minutos 10–20: abrir un chat en cada ordenador con los prompts de PROMPTS.md. A concreta T01; B inspecciona la plantilla y prepara pruebas sin llamadas reales mientras recibe la especificación.
- Minutos 20–40: A entrega el contrato y casos; B inicia T01 y comunica dudas. A prepara T02 y sus criterios sin bloquear la implementación de T01.
- Minutos 40–60: B entrega un primer commit comprobable; A revisa ese commit y responde con incidencias o aceptación. Queda verificado el primer ciclo de coordinación, aunque la solución completa siga pendiente.

## Git
Repositorio del equipo: https://github.com/Waliguren/reto_vallcompanys_NanoTeam. Los comandos de configuración inicial del primer ordenador ya no deben repetirse si sus remotos y rama están preparados.

En este ordenador, que ya contiene la plantilla original:
```sh
git remote rename origin upstream
git remote add origin https://github.com/Waliguren/reto_vallcompanys_NanoTeam.git
git switch -c equipo/coordinacion
git add AGENTS.md coordinacion
git commit -m "Preparar coordinación del equipo"
git push -u origin equipo/coordinacion
```
En el segundo ordenador:
```sh
git clone https://github.com/Waliguren/reto_vallcompanys_NanoTeam.git
cd reto_vallcompanys_NanoTeam
git switch -c equipo/implementacion origin/equipo/coordinacion
```
A publica sus siguientes especificaciones en equipo/coordinacion. B hace commit de su trabajo antes de incorporar especificaciones mediante git fetch origin y git merge origin/equipo/coordinacion. B publica su rama. A hace git fetch origin y revisa el SHA de entrega mediante git show/diff o un worktree separado. No hacer pull de una rama ajena sobre trabajo sin guardar.

## Protocolo por tarea
1. A publica una tarea LISTA con contrato, archivos permitidos, dependencias y criterios de aceptación; comparte SHA.
2. El humano avisa a B: «Incorpora especificaciones del commit SHA y ejecuta Txx». B verifica la tarea y comienza.
3. B publica código y ENTREGA.md en su rama e indica SHA, pruebas, resultado y bloqueos. El humano avisa a A: «Revisa Txx en SHA».
4. A entrega revisión vinculada al SHA: ACEPTADA o CAMBIOS, con archivos, evidencias y criterios incumplidos. B corrige; se repite la revisión.
5. Integrar el cambio aceptado en el fork mediante PR. No confundir entrega con aceptación ni aceptación con integración.

Sin avisos manuales, los chats no se despiertan entre sí con este protocolo. Si un agente termina su turno, enviarle el siguiente mensaje. El tiempo de preparación no garantiza completar el reto en una hora.

## Preparación comprobada
- Ambos acceden al fork y ven el mismo commit de coordinación.
- Ambos han leído su prompt y confirman sus archivos y tarea.
- B publica un primer commit; A lo puede leer y devolver una revisión.
- Un único ordenador queda designado para Flask/ngrok y el reloj.
