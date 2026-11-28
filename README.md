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
