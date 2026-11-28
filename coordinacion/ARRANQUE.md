# Arranque vigente — tres máquinas

Ver ROLES.md, PROMPTS.md y TAREAS.md. Se mantiene Brain y no se cambia el firmware. Mac coordina e integra; Windows A lleva integración/estados; Windows B servidor/audio adicional/negocio.

Cada ordenador usa su copia del fork NanoTeam. Ramas: equipo/coordinacion (Mac), equipo/reloj-estados (A), equipo/servidor-agentes (B). Guardar cambios antes de incorporar la coordinación; revisar conflictos en lugar de sobreescribir. El Mac hace revisión por SHA y acuerda los contratos compartidos antes de integrar.

A empieza por A01; B puede hacer B01 y diseño B03 en paralelo. A02 y B02 dependen de contratos acordados. Las tareas concretas se ejecutan mediante el worker, que registra mensajes e informes visibles en el chat; publicar documentos no lo activa automáticamente. Windows A tiene pendiente resolver el sandbox y Windows B aún no está conectado.

Repositorio: https://github.com/Waliguren/reto_vallcompanys_NanoTeam
Interfaz: arrancar tools/monitor/chat/server.py --lan; acceso con código del equipo. Consultar tools/monitor/README.md.
