import re
import unicodedata
from copy import deepcopy
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from PedidoPienso.state_machine import fingerprint, is_exit_request, next_state


_MADRID = ZoneInfo("Europe/Madrid")
_FECHA_ISO = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
_FECHA_DIA_PRIMERO = r"[0-9]{2}([-\/])[0-9]{2}\1[0-9]{4}"
_HORA = r"[0-9]{2}:[0-9]{2}(?::[0-9]{2})?"
_CAMPOS = ("Texto", "Fecha", "Hora", "Tono")
_RESUMEN = "_confirmation_fingerprint"
_INTENTOS_INCIERTOS = "_uncertain_creation_fingerprints"
_MENSAJE_INCIERTO = (
    "Brain no confirmó la creación. Comprueba si el recordatorio ya existe antes de reintentarlo."
)


def _fecha_local(texto):
    if re.fullmatch(_FECHA_ISO, texto):
        return date.fromisoformat(texto)
    if re.fullmatch(_FECHA_DIA_PRIMERO, texto):
        dia, mes, anio = map(int, texto.replace("/", "-").split("-"))
        return date(anio, mes, dia)
    raise ValueError("Formato de fecha inválido")


def _instantes_utc(local, zone):
    """Devuelve los instantes que corresponden a esa hora de pared en Madrid."""
    instantes = set()
    for fold in (0, 1):
        candidato = local.replace(tzinfo=zone, fold=fold).astimezone(timezone.utc)
        if candidato.astimezone(zone).replace(tzinfo=None) == local:
            instantes.add(candidato)
    return instantes


def _texto_utf8(valor):
    """Comprueba que el texto pueda enviarse como UTF-8 sin sustitutos aislados."""
    if not isinstance(valor, str):
        return False
    try:
        valor.encode("utf-8")
    except UnicodeError:
        return False
    return True


def _parte_temporal(texto):
    """Separa la programación del texto citado o introducido como mensaje."""
    temporal = re.sub(r'["“«][^"”»]*["”»]', " ", texto)
    temporal = "".join(letra for letra in unicodedata.normalize("NFD", temporal.casefold())
                       if not unicodedata.combining(letra))
    return re.sub(r"\b(?:con el texto|con texto|con el mensaje|que diga)\b.*", "", temporal)


_DURACION = re.compile(r"\b(?:dentro de|en) ([0-9]{1,6}|[a-z]+) (minutos?|horas?|dias?)\b")
_NUMEROS = {
    "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "quince": 15,
    "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60,
}
_UNIDADES = {"minuto": "minutes", "hora": "hours", "dia": "days"}


_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre")
_FECHA_EXPLICITA = re.compile(
    r"\b(?:(?P<iso>[0-9]{4}-[0-9]{2}-[0-9]{2})|"
    r"(?P<dia>[0-9]{1,2})(?:(?P<sep>[-/])(?P<mes>[0-9]{1,2})(?P=sep)|"
    r" de (?P<nombre>" + "|".join(_MESES) + r") de(?:l)? )(?P<anio>[0-9]{4}))\b"
)
_HORA_EXPLICITA = re.compile(
    r"\b(?:(?:a la(?:s)? )(?P<hora>[0-9]{1,2}|[a-z]+)(?::(?P<minuto>[0-9]{2})(?::(?P<segundo>[0-9]{2}))?)?"
    r"(?: y (?P<fraccion>media|cuarto))?(?: de la (?P<franja>manana|tarde|noche|madrugada))?\b(?! y )|(?P<reloj>[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?))\b"
)


def _fecha_explicita(coincidencia):
    if coincidencia["iso"]:
        return coincidencia["iso"]
    mes = int(coincidencia["mes"]) if coincidencia["mes"] else _MESES.index(coincidencia["nombre"]) + 1
    return f"{coincidencia['anio']}-{mes:02d}-{int(coincidencia['dia']):02d}"


def _hora_explicita(coincidencia):
    if coincidencia["reloj"]:
        hora, resto = coincidencia["reloj"].split(":", 1)
        return f"{int(hora):02d}:{resto}"
    texto = coincidencia["hora"]
    hora = int(texto) if texto.isdigit() else _NUMEROS.get(texto)
    if hora is None:
        return None
    if coincidencia["franja"] in ("tarde", "noche") and 1 <= hora < 12:
        hora += 12
    elif coincidencia["franja"] in ("manana", "madrugada") and hora == 12:
        hora = 0
    minuto = coincidencia["minuto"] or {"media": "30", "cuarto": "15"}.get(coincidencia["fraccion"], "00")
    segundo = f":{coincidencia['segundo']}" if coincidencia["segundo"] else ""
    return f"{hora:02d}:{minuto}{segundo}"


def _duracion_relativa(temporal):
    coincidencias = _DURACION.findall(temporal)
    if len(coincidencias) != 1 or re.search(rf"\b{_HORA}\b", temporal):
        return None
    cantidad, unidad = coincidencias[0]
    valor = int(cantidad) if cantidad.isascii() and cantidad.isdigit() else _NUMEROS.get(cantidad)
    if not valor:
        return None
    return timedelta(**{_UNIDADES[unidad.rstrip("s")]: valor})


def _operacion_no_disponible(texto):
    """Reconoce peticiones directas de funciones opcionales a partir del mensaje."""
    texto_sin_contenido = _parte_temporal(texto)
    sin_tildes = "".join(
        letra for letra in unicodedata.normalize("NFD", texto.casefold())
        if not unicodedata.combining(letra)
    )
    texto = re.sub(r"[^a-z0-9:/-]+", " ", sin_tildes).strip()
    inicio = (
        r"^(?:(?:hola|oye|por favor|quiero(?: que)?|quisiera|necesito|"
        r"(?:me )?(?:puedes|podrias|puede)) )*"
    )
    if re.match(inicio + r"(?:cancelalo|cancelala|cancelalos|cancelalas|anulalo|anulala|borralo|borrala)\b", texto):
        return "REM_CANCEL"
    if re.search(r"\b(?:recordatorios?|alarmas?)\b", texto):
        if re.match(
            inicio + r"(?:cancela|cancelar|cancelame|canceles|borra|borrar|borres|"
            r"elimina|eliminar|elimines|quita|quitar|anula|anular)\b", texto
        ):
            return "REM_CANCEL"
        if re.match(
            inicio + r"(?:consulta|consultar|lista|listar|ver|muestra|mostrar|"
            r"muestrame|ensename|dime|decir|que|cuales|cuantos|cuantas|tengo)\b", texto
        ) or re.fullmatch(r"(?:mis )?(?:recordatorios|alarmas)(?: activ[oa]s)?", texto):
            return "REM_INFO_LIST"
    temporal = texto_sin_contenido
    if not _FECHA_EXPLICITA.search(temporal):
        if re.search(
            r"\b(?:hoy|(?<!la )manana|esta tarde|esta noche|lunes|martes|miercoles|jueves|viernes|sabado|domingo|"
            r"(?:en|dentro de) (?:[0-9]+|[a-z]+) (?:minutos?|horas?|dias?))\b", temporal
        ):
            return "relativa"
    return None


class ReminderAgent:
    AGENT_NAME = "Recordatorios"
    _timezone = _MADRID
    EXIT_STATES = {"REM_EXIT"}
    INFO_STATES = {"REM_INFO_LIST"}
    VALID_STATES = {
        "REM_WAITING_REQUEST", "REM_CAPTURE", "REM_CONFIRM", "REM_CREATE",
        "REM_INFO_LIST", "REM_CANCEL", "REM_EXIT",
    }
    VALID_TONES = {"tono1", "tono2", "tono3"}

    def __init__(self, payload, brain_api, logger=None):
        self.payload = deepcopy(payload) if isinstance(payload, dict) else {}
        self.brain_api = brain_api
        self.logger = logger
        texto = self.payload.get("user_text")
        self.userMessageText = texto.strip() if isinstance(texto, str) else ""
        self.prevState = self.load_previous_state()
        self.chatGPTResponse = self.build_default_state()
        self.delete_conversation_requested = False
        self._proposal = None
        self._creation_permit = None
        self._create_attempted = False

    @classmethod
    def _now(cls):
        """Reloj del agente, sustituible por un reloj fijo en pruebas."""
        return datetime.now(cls._timezone)

    def end_conversation(self):
        """Solicita a Brain que elimine el contexto al terminar la respuesta."""
        self.delete_conversation_requested = True

    def build_default_reminder(self):
        return {"ReminderId": "", "Texto": "", "Fecha": "", "Hora": "", "Tono": "tono1"}

    def build_default_state(self):
        saludo = "Dime la fecha y la hora del recordatorio que quieres crear."
        return {
            "ModelName": self.AGENT_NAME,
            "ModelParms": {
                "Estado": "REM_WAITING_REQUEST",
                "Validado": "No",
                "Reminder": self.build_default_reminder(),
            },
            "Message_text": saludo,
            "Message_voice": saludo,
        }

    def load_previous_state(self):
        previous_state = self.payload.get("previous_state")
        if isinstance(previous_state, dict):
            nombre = previous_state.get("ModelName")
            if isinstance(nombre, str) and nombre.strip() == self.AGENT_NAME:
                return deepcopy(previous_state)
        return self.build_default_state()

    def set_llm_response(self, llm_response):
        self._creation_permit = None
        self._proposal = deepcopy(llm_response)

    def _leer_propuesta(self):
        """Extrae únicamente los campos editables de una propuesta bien formada."""
        propuesta = self._proposal
        if not isinstance(propuesta, dict):
            return None
        if propuesta.get("ModelName", self.AGENT_NAME) != self.AGENT_NAME:
            return None
        if any(not isinstance(propuesta.get(clave, ""), str)
               for clave in ("Message_text", "Message_voice")):
            return None
        parametros = propuesta.get("ModelParms", {})
        if not isinstance(parametros, dict):
            return None
        if "Estado" in parametros:
            estado = parametros["Estado"]
            if not isinstance(estado, str) or estado not in self.VALID_STATES:
                return None
        if not isinstance(parametros.get("Validado", ""), str):
            return None
        recordatorio = parametros.get("Reminder", {})
        if not isinstance(recordatorio, dict):
            return None
        ediciones = {clave: recordatorio[clave] for clave in _CAMPOS if clave in recordatorio}
        if any(not _texto_utf8(valor) for valor in ediciones.values()):
            return None
        return ediciones

    def _datos_de_captura(self, recordatorio):
        """Prepara datos editables y seguros para devolver a Brain."""
        resultado = self.build_default_reminder()
        for clave in _CAMPOS:
            valor = recordatorio.get(clave)
            if _texto_utf8(valor):
                resultado[clave] = valor.strip()
        if resultado["Tono"] not in self.VALID_TONES:
            resultado["Tono"] = "tono1"
        return resultado

    def validateReminder(self, reminder):
        """Devuelve (datos canónicos, error) sin modificar el recordatorio."""
        if not isinstance(reminder, dict) or any(
            clave in reminder and not _texto_utf8(reminder[clave]) for clave in _CAMPOS
        ):
            return None, "Los datos del recordatorio deben ser texto."
        datos = self._datos_de_captura(reminder)
        if not datos["Fecha"]:
            return None, "Indica la fecha del recordatorio."
        try:
            fecha = _fecha_local(datos["Fecha"])
        except ValueError:
            return None, "Indica una fecha válida en formato día-mes-año o año-mes-día."
        if not datos["Hora"]:
            return None, "Indica la hora del recordatorio."
        try:
            if not re.fullmatch(_HORA, datos["Hora"]):
                raise ValueError("Formato de hora inválido")
            # No depender de si la versión de Python admite 24:00 como alias.
            componentes = [int(valor) for valor in datos["Hora"].split(":")]
            if componentes[0] > 23 or componentes[1] > 59 or (len(componentes) == 3 and componentes[2] > 59):
                raise ValueError("Hora fuera de rango")
            hora = time.fromisoformat(datos["Hora"])
            instantes = _instantes_utc(datetime.combine(fecha, hora), self._timezone)
        except (ValueError, OverflowError):
            return None, "Indica una hora válida en formato HH:MM o HH:MM:SS."
        if not instantes:
            return None, "Esa hora no existe en Madrid por el cambio horario. Indica otra hora."
        if len(instantes) != 1:
            return None, "Esa hora ocurre dos veces en Madrid. Indica otra hora que sea inequívoca."
        if next(iter(instantes)) <= self._now().astimezone(timezone.utc):
            return None, "La fecha y la hora deben estar en el futuro. Indica un momento futuro."
        datos["Fecha"] = fecha.isoformat()
        datos["Hora"] = hora.isoformat(timespec="seconds" if hora.second else "minutes")
        return {clave: datos[clave] for clave in _CAMPOS}, None

    def _huella_previa(self, estado, parametros, datos):
        if estado != "REM_CONFIRM":
            return None
        guardada = parametros.get(_RESUMEN)
        if not isinstance(guardada, str):
            return None
        normalizados, _ = self.validateReminder(datos)
        if normalizados is not None and fingerprint(normalizados) == guardada:
            return guardada
        return None

    def _mostrar_resumen(self, datos, huella):
        parametros = self.chatGPTResponse["ModelParms"]
        parametros["Estado"] = "REM_CONFIRM"
        parametros["Validado"] = "Si"
        parametros["Reminder"] = self._datos_de_captura(datos)
        parametros[_RESUMEN] = huella
        fecha, hora, tono = datos["Fecha"], datos["Hora"], datos["Tono"]
        detalle = f"con el texto «{datos['Texto']}»" if datos["Texto"] else "sin texto"
        self.set_message(f"Recordatorio para el {fecha} a las {hora}, {detalle}, con {tono}. ¿Confirmas?")

    def validateResponse(self):
        """Combina las ediciones con el estado de Brain y decide la transición."""
        self._creation_permit = None
        if self._create_attempted or self.delete_conversation_requested:
            return

        anteriores = self.prevState.get("ModelParms")
        if not isinstance(anteriores, dict):
            anteriores = {}
        estado_anterior = anteriores.get("Estado")
        if not isinstance(estado_anterior, str) or estado_anterior not in self.VALID_STATES:
            estado_anterior = "REM_WAITING_REQUEST"
        recordatorio_anterior = anteriores.get("Reminder")
        if not isinstance(recordatorio_anterior, dict):
            recordatorio_anterior = {}

        self.chatGPTResponse = self.build_default_state()
        parametros = self.chatGPTResponse["ModelParms"]
        parametros["Reminder"] = self._datos_de_captura(recordatorio_anterior)
        inciertos = anteriores.get(_INTENTOS_INCIERTOS)
        if isinstance(inciertos, list):
            huellas = sorted({valor for valor in inciertos if isinstance(valor, str)
                              and re.fullmatch(r"[0-9a-f]{64}", valor)})
            if huellas:
                parametros[_INTENTOS_INCIERTOS] = huellas

        # La salida tiene prioridad, incluso si la propuesta es ilegible.
        if is_exit_request(self.userMessageText):
            parametros["Estado"] = next_state(
                estado_anterior, self.userMessageText, False, fingerprint({}), prefix="REM"
            )
            self.set_message("Has salido de Recordatorios.")
            return

        opcional = _operacion_no_disponible(self.userMessageText)
        propuesta_parametros = self._proposal.get("ModelParms") if isinstance(self._proposal, dict) else None
        # Una señal del extractor puede impedir efectos; nunca los autoriza.
        if isinstance(propuesta_parametros, dict) and propuesta_parametros.get("Estado") in ("REM_CANCEL", "REM_INFO_LIST"):
            opcional = propuesta_parametros["Estado"]
        if opcional in self.INFO_STATES:
            self.handle_info_state()
            return
        if opcional == "REM_CANCEL":
            self.handle_cancel_state()
            return
        if any(clave in recordatorio_anterior and not _texto_utf8(recordatorio_anterior[clave]) for clave in _CAMPOS):
            self._volver_a_captura("El estado anterior contiene texto no válido. Revisa los datos del recordatorio.")
            return
        ediciones = self._leer_propuesta()
        if ediciones is None:
            self._volver_a_captura("No he podido leer los datos. Indícame qué quieres recordar y cuándo.")
            return

        recordatorio = parametros["Reminder"] | ediciones
        parametros["Reminder"] = self._datos_de_captura(recordatorio)
        temporal = _parte_temporal(self.userMessageText)
        fechas = {_fecha_explicita(m) for m in _FECHA_EXPLICITA.finditer(temporal)}
        horas = {_hora_explicita(m) for m in _HORA_EXPLICITA.finditer(temporal)} - {None}
        hoy = self._now().astimezone(self._timezone).date().isoformat()
        if re.search(r"\bhoy\b", temporal):
            fechas.add(hoy)
        if len(fechas) > 1 or len(horas) > 1:
            for campo, opciones in (("Fecha", fechas), ("Hora", horas)):
                if len(opciones) > 1:
                    parametros["Reminder"][campo] = ""
            self._volver_a_captura("Indica una sola fecha y una sola hora para el recordatorio.")
            return
        if fechas and (opcional != "relativa" or re.search(r"\bhoy\b", temporal)):
            recordatorio["Fecha"] = next(iter(fechas))
        if horas and (opcional != "relativa" or fechas):
            recordatorio["Hora"] = next(iter(horas))
            if not recordatorio["Fecha"] and "Fecha" not in ediciones:
                recordatorio["Fecha"] = hoy
        if opcional == "relativa" and not fechas:
            duracion = _duracion_relativa(temporal)
            if duracion is not None:
                momento = (self._now().astimezone(timezone.utc) + duracion).astimezone(self._timezone)
                recordatorio.update(Fecha=momento.date().isoformat(), Hora=momento.strftime("%H:%M:%S"))
            else:
                # Una corrección relativa no conserva silenciosamente la fecha anterior.
                parametros["Reminder"]["Fecha"] = ""
                horas_explicitas = set(re.findall(r"\b[0-9]{2}:[0-9]{2}(?::[0-9]{2})?\b", temporal))
                if "Hora" in ediciones and not ediciones["Hora"].strip():
                    parametros["Reminder"]["Hora"] = ""
                else:
                    if len(horas_explicitas) > 1:
                        parametros["Reminder"]["Hora"] = ""
                    else:
                        parametros["Reminder"]["Hora"] = (next(iter(horas_explicitas)) if horas_explicitas
                                                           else self._datos_de_captura(recordatorio_anterior)["Hora"])
                self._volver_a_captura("Indica una fecha y una hora concretas para el recordatorio.")
                return
        datos, error = self.validateReminder(recordatorio)
        if datos is None:
            self._volver_a_captura(error)
            return

        huella = fingerprint(datos)
        parametros["Reminder"] = self._datos_de_captura(datos)
        if huella in parametros.get(_INTENTOS_INCIERTOS, ()):
            self._volver_a_captura(_MENSAJE_INCIERTO)
            return

        anterior = self._huella_previa(estado_anterior, anteriores, recordatorio_anterior)
        estado = next_state(
            estado_anterior, self.userMessageText, True, huella, anterior, prefix="REM"
        )
        if estado == "REM_CREATE":
            parametros["Estado"] = estado
            parametros["Validado"] = "Si"
            self._creation_permit = huella
            self.set_message("Voy a crear el recordatorio.")
        else:
            self._mostrar_resumen(datos, huella)

    def _volver_a_captura(self, mensaje):
        parametros = self.chatGPTResponse["ModelParms"]
        parametros["Estado"] = "REM_CAPTURE"
        parametros["Validado"] = "No"
        parametros.pop(_RESUMEN, None)
        self.set_message(mensaje)

    def handle_info_state(self):
        self._volver_a_captura("La consulta de recordatorios aún no está disponible.")

    def handle_cancel_state(self):
        self._volver_a_captura("La cancelación de recordatorios aún no está disponible.")

    def processResponse(self):
        """Ejecuta el cierre o una creación autorizada en este mismo turno."""
        parametros = self.chatGPTResponse["ModelParms"]
        if parametros["Estado"] in self.EXIT_STATES:
            self.end_conversation()
        elif parametros["Estado"] == "REM_CREATE" and self._creation_permit is not None:
            self.createReminder(parametros["Reminder"])

    def createReminder(self, reminder):
        """Consume el permiso, revalida y comprueba el recibo antes de cerrar."""
        parametros = self.chatGPTResponse["ModelParms"]
        permiso = self._creation_permit
        self._creation_permit = None
        if (permiso is None or self._create_attempted or self.delete_conversation_requested
                or parametros["Estado"] != "REM_CREATE" or parametros["Validado"] != "Si"):
            return None

        datos, error = self.validateReminder(reminder)
        if datos is None:
            self._volver_a_captura(error)
            return None
        huella = fingerprint(datos)
        if huella in parametros.get(_INTENTOS_INCIERTOS, ()):
            self._volver_a_captura(_MENSAJE_INCIERTO)
            return None
        if huella != permiso:
            self._mostrar_resumen(datos, huella)
            return None

        self._create_attempted = True
        try:
            resultado = self.brain_api["create_reminder"](
                text=datos["Texto"],
                scheduled_at=f"{datos['Fecha']} {datos['Hora']}",
                tone=datos["Tono"],
            )
        except Exception:
            # El helper puede fallar después de que Brain haya recibido la solicitud.
            resultado = None
        recibo = resultado.get("reminder") if isinstance(resultado, dict) else None
        identificador = recibo.get("reminder_id") if isinstance(recibo, dict) else None
        if not isinstance(identificador, str) or not identificador.strip():
            intentos = parametros.setdefault(_INTENTOS_INCIERTOS, [])
            intentos.append(huella)
            self._volver_a_captura(_MENSAJE_INCIERTO)
            return None

        parametros["Reminder"] = self._datos_de_captura(datos)
        parametros["Reminder"]["ReminderId"] = identificador
        self.set_message("Recordatorio creado.")
        if self.should_end_conversation_after_create(resultado):
            self.end_conversation()
        return resultado

    def should_end_conversation_after_create(self, created_result):
        return True

    def set_message(self, text, voice_text=None):
        message_text = (text.strip() if isinstance(text, str) else "") or "Indícame qué necesitas."
        message_voice = (voice_text.strip() if isinstance(voice_text, str) else "") or message_text
        self.chatGPTResponse["Message_text"] = message_text
        self.chatGPTResponse["Message_voice"] = message_voice

    def build_result(self):
        estado = deepcopy(self.chatGPTResponse)
        return {
            "reply": estado["Message_text"],
            "voice_reply": estado["Message_voice"],
            "delete_conversation": self.delete_conversation_requested,
            "agent_state": estado,
        }
