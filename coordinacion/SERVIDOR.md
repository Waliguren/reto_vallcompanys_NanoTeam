# Servidor del equipo y entorno de Windows B

Fork: Waliguren/reto_vallcompanys_NanoTeam. Copia: C:\Users\Usuario\Documents\reto_vallcompanys-main; rama equipo/servidor-agentes. Se ha sincronizado sin borrar cambios ajenos; el worker previo se conservó en .nanoteam/worker-before-sync.cjs.

Entorno instalado: `.venv` con Python 3.14 disponible en ese Windows, Flask 3.0.3, Requests 2.32.3, Pytest y tzdata. Código previsto compatible con Python 3.11/3.12, aún no ejecutado en esas versiones. Para preparar/repetir entorno:

```powershell
cd C:\Users\Usuario\Documents\reto_vallcompanys-main
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q tests
```

No ejecutar app.py para correr tests: su arranque puede auto-registrar el dispositivo. Las pruebas HTTP importan Flask con configuración ficticia e inyectan LLM/brain_api, sin red. Mantener los helpers y build_result; /agent recibe user_text/selected_agent/previous_state y no audio. /health responde estado básico del proceso, no demuestra pruebas de negocio ni reloj.

Para demo real (pendiente): el equipo debe configurar DEVICE_ID de su etiqueta y PUBLIC_ENDPOINT_URL con ngrok terminado en /agent, un solo backend por reloj. No modificar tokens/Brain ni publicar secretos. Arrancar ngrok apuntando al mismo puerto de LOCAL_PORT, después app.py. Verificar primero /health y el registro del equipo. Hacer pedido y alarma con confirmación del operador y comprobar el reloj; no declarar éxito por mocks. El monitor de Codex en 8765 es distinto del backend del reto en 5000.

## Arranque local observado
Se configuró raton3 en la copia local de Windows B y se arrancó `.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5000` para evitar el auto-registro mientras falta la URL. El túnel `ngrok.exe http 5000` exige primero autenticación (ERR_NGROK_4018). La sesión SSH de Flask debe mantenerse abierta; si se cierra, reiniciar antes de probar. Falta probar /agent a través de Brain y el reloj.
