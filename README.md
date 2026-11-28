# NanoTeam — reto Vall Companys

Backend Flask para PedidoPienso y Recordatorios. Brain recibe el audio del reloj, selecciona el agente, conserva el estado de conversación y devuelve texto y voz. El backend valida los datos y solicita confirmación antes de crear pedidos o recordatorios.

## Instalar y probar

```sh
python -m venv .venv
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Activa `.venv` antes de instalar dependencias o ejecutar las pruebas. Las pruebas usan respuestas simuladas y no registran dispositivos ni crean pedidos reales.

## Arrancar con el reloj

Sigue [la guía oficial](GUIA_PARTICIPANTES.md) para configurar localmente el dispositivo y la URL pública terminada en `/agent`. Usa el mismo puerto en Flask y ngrok y registra un solo backend por dispositivo. Arranca con `python app.py` y comprueba `GET /health`. No subas la configuración privada.

La demo física de Windows A verificó la conexión con Brain, el alta de un pedido y una alarma audible. Esta entrega incorpora la compatibilidad observada con las etapas de alimentación devueltas como texto. Las pruebas automáticas verifican la versión de este repositorio.

La demo del 28 de noviembre de 2026 se ejecutó con la implementación local de Windows A. Brain devolvió el recibo del pedido 35 y el operador confirmó que la alarma sonó. Si cambia la URL del túnel, actualiza la configuración y registra el endpoint nuevo una vez. Para comprobar el transporte tras un cambio de versión, basta iniciar una conversación desde el reloj y detenerse antes de confirmar.

## Consultas por voz y estadísticas de pedidos

Pregunta «¿Qué granjas hay?», «¿Qué piensos hay?» o «¿Qué puedo enviar al silo 1
de la granja 0001 y cuánto como máximo?». Los máximos comparan el programa de
alimentación, el límite del pedido y la capacidad nominal del silo. Brain no
expone el nivel de ocupación.

Pregunta «¿Cuántos pedidos se han enviado?», «¿Cuáles son los piensos más
demandados?» o «¿Qué piensos prefiere la granja 0001?». El ranking cuenta
pedidos distintos por pienso y desempata por kilos. Las preferencias reflejan
el historial observado. Cada alta se guarda localmente tras recibir su
identificador de Brain. El historial empieza al activar esta versión porque
la API del reto no ofrece una consulta de pedidos anteriores.

La base local está en `.nanoteam/pedidos.sqlite3`. Para conservar el historial
al mover el backend, guarda una copia con el servidor detenido y configura
`NANOTEAM_PEDIDOS_DB` con la ruta local deseada. Esa base queda fuera del fork.

## Partes de incidencias desde el reloj

1. Arranca el backend y el túnel como en la guía oficial. En el mismo ordenador,
   abre `http://127.0.0.1:5000/incidencias`. Si usas otro `LOCAL_PORT`, cambia
   el puerto en la dirección.
2. Si hay una conversación activa, di «salir». En una conversación nueva,
   di «quiero anotar un recordatorio». Cuando el reloj te dé las opciones,
   di «anota una incidencia». El agente interno `Incidencias` toma el control
   del diálogo y Brain conserva la conversación bajo `Recordatorios`.
3. Cuando el reloj pregunte dónde, di «granja 9, nave 2». Cuando pregunte qué
   ha pasado, di «el bebedero pierde agua».
4. Comprueba el resumen y di «confirmo». El reloj dará el número de parte y el
   panel mostrará el alta al actualizarse. Puedes decir «corregir» para volver a
   dictar los datos o «salir» para descartar el borrador.
5. En el panel, abre **Ver parte** y pulsa **Marcar como resuelta**. La tabla,
   los totales y el gráfico de estados reflejan el cambio.

El panel se actualiza cada diez segundos mientras está visible. Incluye el
histórico de estados, las altas por día y un registro con búsqueda y filtro por
estado. La base se crea en `.nanoteam/incidencias.sqlite3` y persiste entre
reinicios. Puedes usar otra ruta con `NANOTEAM_INCIDENCIAS_DB`.
