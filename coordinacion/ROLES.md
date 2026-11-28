# Reparto vigente — tres ordenadores

La decisión del usuario es mantener Brain y conectar desde él el agente externo. Sustituye al reparto anterior de arquitecto/implementador/revisor y a la propuesta de desviar el reloj mediante firmware.

| Máquina | Responsabilidad | Primera entrega |
| --- | --- | --- |
| Mac | Coordinación, contratos, revisión e integración | Consolidar contratos y revisar entregas de A/B |
| Windows A | Integración con Brain; máquina de estados | A01: mapa del flujo y contrato de estados; A02: módulo de transiciones y pruebas |
| Windows B | Servidor, transcripción adicional y lógica de agentes | B01: diseño/arranque compatible con /agent; B02: lógica y validaciones; B03: componente de audio de pruebas |

## Frontera A/B
A diseña e implementa PedidoPienso/state_machine.py sin efectos HTTP ni creación de pedidos. Publica eventos, estados, entradas/salidas e invariantes en ESTADOS.md. B integra ese módulo en el agente, obtiene datos reales mediante brain_api y ejecuta efectos solo después de validación. Ambos acuerdan eventos y responsabilidades antes de programar integración. Recordatorios tiene su propia especificación posterior.

Brain ya transcribe, guarda estado conversacional y genera voz según la plantilla. B no debe replicar esa infraestructura como requisito de /agent: el endpoint recibe user_text y previous_state. Un servicio propio de transcripción puede recibir audio en un endpoint separado para pruebas, con proveedor, formatos y hardware por concretar. No afirmar que Brain le enviará audio sin evidencia de ese contrato.

## Estado operativo
Windows A: SSH y cuenta comprobados; CLI instalada. La última prueba de herramientas del sandbox falló (CreateProcessWithLogonW 267 y runner pipe-in); resolver antes de dar por ejecutadas implementaciones. No se ha lanzado una tarea con estos nuevos roles todavía.
Windows B: SSH e identidad verificados; repositorio en Documents/reto_vallcompanys-main, rama equipo/servidor-agentes. Codex CLI instalado y sesión ChatGPT activa. Cuenta confirmada por el equipo; no ha empezado implementación.
El monitor refleja los roles, pero un cambio de etiqueta no activa los agentes.
