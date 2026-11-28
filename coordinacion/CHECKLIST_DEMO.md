# Demostración con Brain y reloj — pendiente de ejecución física

Antes: Windows B con suite aprobada, DEVICE_ID de la etiqueta, ngrok apuntando al puerto Flask, PUBLIC_ENDPOINT_URL terminado en /agent. Un único backend registrado. Confirmar con el operador cualquier creación real.

1. /health responde; el reloj entrega una frase y recibe texto/voz. Esto verifica transporte, no todas las reglas.
2. Pedido: granja no vigente → rechazo y conversación abierta; varios lotes activos → elegir, sin selección arbitraria.
3. Pedido: exceso de capacidad acumulada por silo, pienso de etapa inválida y total <5000 → rechazo, cero creación.
4. Pedido válido con varios repartos y observaciones → resumen exacto; corregir un dato → nuevo resumen; confirmar → recibo oficial y líneas exactas en Brain.
5. Recordatorio futuro con texto y tono; después alarma sin texto → resumen/confirmación, recibo y reproducción real en el reloj. Fecha/hora pasada o inválida → pedir corrección.
6. Salir desde captura → volver al selector de Brain. Fallo de Brain → no anunciar creación correcta ni cerrar durante corrección.
7. Si la creación pierde respuesta, comprobar el resultado en Brain antes de repetir. Los clientes de prueba no demuestran idempotencia del backend.

Registrar: fecha/hora España, dispositivo del equipo, versión/commit, pasos observados, recibos y resultados, incidencias. No guardar tokens ni audios personales en Git. Hasta observar el sonido y la creación reales, marcar estos pasos PENDIENTES.

## Estado de preparación actual
Etiqueta confirmada: raton3. Backend Flask arrancado en Windows B, puerto5000. DEVICE_ID configurado localmente; no se publica config.py del equipo. Ngrok requiere autenticación (ERR_NGROK_4018). El operador debe obtener su authtoken en https://dashboard.ngrok.com/get-started/your-authtoken e instalarlo directamente en Windows B con `.\ngrok.exe config add-authtoken SU_TOKEN`. Después el coordinador puede abrir el túnel, guardar PUBLIC_ENDPOINT_URL terminada en /agent y registrar ese endpoint de raton3. No enviar el token por chat ni guardarlo en Git.
