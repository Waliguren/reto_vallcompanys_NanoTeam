# Instrucciones de trabajo — NanoTeam

## Arquitectura acordada
Se mantiene Brain. Flujo: reloj → Brain (transcripción/routing/estado/voz) → backend externo del equipo `/agent` → Brain → reloj. No modificar firmware ni red/audio del reloj para desviar peticiones. Leer GUIA_PARTICIPANTES.md y las guías/reglas oficiales de cada agente. No modificar las reglas para hacer pasar una implementación.
La transcripción propia de Windows B es un componente adicional para pruebas; no sustituye automáticamente la transcripción de Brain ni se presupone un endpoint de audio en Brain que no esté documentado.

## Reparto por máquina (sustituye al reparto anterior por cuentas)
- Mac: coordinación, contratos compartidos, revisión e integración; monitor en tools/monitor/.
- Windows A: integración del agente externo con Brain y diseño/implementación de la máquina de estados. Propiedad de coordinacion/INTEGRACION_BRAIN.md, coordinacion/ESTADOS.md, PedidoPienso/state_machine.py y tests/test_state_machine.py. Primero inspeccionar el contrato existente; no cambiar app.py ni registrar otro backend para el reloj sin coordinar con B.
- Windows B: servidor HTTP, componente de transcripción adicional e implementación de la lógica de los agentes. Propiedad de server/, audio/, PedidoPienso/PedidoPiensoAgent.py, PedidoPienso/PedidoPiensoPrompt.py, helpers de negocio, Recordatorios/ y sus pruebas. Integra el módulo de estados de A; no lo modifica en paralelo. app.py/configuración de arranque quedan a su cargo solo cuando haga falta y conservando el contrato oficial.
- Cada máquina usa rama propia: equipo/reloj-estados (A), equipo/servidor-agentes (B), equipo/coordinacion (Mac). No hay dos escritores sobre la misma rama o archivo.

## Coordinación y validación
Seguir coordinacion/ARRANQUE.md, ROLES.md y TAREAS.md. Mantener constructor, validateResponse(), processResponse() y build_result() compatibles con app.py. No crear un segundo controlador contradictorio del estado.
Usar los helpers de self.brain_api. No inventar códigos, tokens, endpoints ni acceso directo a BBDD. La salida del LLM no autoriza efectos reales: validar negocio y exigir confirmación vigente antes de crear un pedido. Una corrección exige nueva validación y resumen.
Probar con dobles de Brain; no lanzar pedidos reales en pruebas automáticas. Un solo backend se registra por DEVICE_ID del equipo. No alterar el reloj ni reprogramar el firmware: el usuario ha elegido mantener Brain.
Entregar SHA, comandos/resultados de pruebas, bloqueos y contrato utilizado. El Mac revisa y coordina integración. Código e informes en el fork público del equipo; secretos y registros locales quedan fuera de Git.
