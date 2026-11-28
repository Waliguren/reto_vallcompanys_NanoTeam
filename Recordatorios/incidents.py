"""Partes de voz y panel local de incidencias."""

import ipaddress
import re
import sqlite3
import unicodedata
from contextlib import closing
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from flask import Blueprint, abort, current_app, jsonify, render_template, request

from PedidoPienso.state_machine import fingerprint, is_confirmation, is_exit_request


MADRID = ZoneInfo("Europe/Madrid")
START = re.compile(
    r"(?:recordatorios[\s,:]+)?"
    r"(?:anot[ao]|registr[ao]|report[ao]|crea|(?:quiero )?(?:anotar|registrar|reportar|crear)) "
    r"(?:una |un parte de )?incidencia(?: por favor)?"
)


class IncidentStore:
    def __init__(self, path):
        self.path = Path(path)

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            db.execute("""CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY,
                draft_id TEXT NOT NULL UNIQUE,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL,
                resolved_at TEXT
            )""")
        except sqlite3.Error:
            db.close()
            raise
        return db

    def create(self, draft_id, location, description):
        with closing(self._connect()) as db, db:
            db.execute(
                """INSERT INTO incidents (draft_id, location, description, created_at)
                   VALUES (?, ?, ?, ?) ON CONFLICT (draft_id) DO NOTHING""",
                (draft_id, location, description, datetime.now(MADRID).isoformat(timespec="seconds")),
            )
            return db.execute("SELECT id FROM incidents WHERE draft_id = ?", (draft_id,)).fetchone()["id"]

    def list(self):
        with closing(self._connect()) as db:
            return [dict(row) for row in db.execute(
                """SELECT id, location, description, created_at, resolved_at
                   FROM incidents ORDER BY id DESC"""
            )]

    def resolve(self, incident_id):
        with closing(self._connect()) as db, db:
            return db.execute(
                "UPDATE incidents SET resolved_at = COALESCE(resolved_at, ?) WHERE id = ?",
                (datetime.now(MADRID).isoformat(timespec="seconds"), incident_id),
            ).rowcount == 1


def _command(text):
    return "".join(
        char for char in unicodedata.normalize("NFD", text.casefold())
        if not unicodedata.combining(char)
    ).strip(" .,!¡¿?")


def _field(value, limit):
    if not isinstance(value, str):
        return ""
    value = " ".join(value.split())
    if (not 0 < len(value) <= limit or not any(char.isalnum() for char in value)
            or any(unicodedata.category(char) in {"Cs", "Cc"} for char in value)):
        return ""
    return value


class IncidentAgent:
    """Agente interno de Recordatorios para tramitar un parte de voz."""

    NAME = "Incidencias"
    PARENT = "Recordatorios"
    ASK_LOCATION = "¿Dónde ha ocurrido la incidencia? Indica la granja y, si la sabes, la nave."

    def __init__(self, store, logger):
        self.store = store
        self.logger = logger

    def _reply(self, message, draft=None):
        parms = {"AgenteInterno": self.NAME, "Incidencia": draft} if draft is not None else {}
        return {
            "reply": message,
            "voice_reply": message,
            "delete_conversation": draft is None,
            "agent_state": {
                "ModelName": self.PARENT,
                "ModelParms": parms,
                "Message_text": message,
                "Message_voice": message,
            },
        }

    def handle(self, payload):
        """Devuelve None si el turno corresponde al flujo habitual de recordatorios."""
        text = payload["user_text"]
        command = " ".join(_command(text).split())
        previous = payload.get("previous_state")
        parms = previous.get("ModelParms") if isinstance(previous, dict) else None
        draft = parms.get("Incidencia") if isinstance(parms, dict) else None
        if draft is None and not START.fullmatch(command):
            if isinstance(parms, dict) and parms.get("AgenteInterno") == self.NAME:
                return self._reply("El borrador ya no está disponible. Di «anota una incidencia» para empezar.")
            return None

        if is_exit_request(text) or command in {"cancelar el parte", "cancelar la incidencia"}:
            return self._reply("He cerrado el parte sin guardar los cambios.")

        if START.fullmatch(command):
            return self._reply(self.ASK_LOCATION, {"id": uuid4().hex})
        return self._continue(text, command, draft)

    def _continue(self, text, command, draft):
        draft_id = draft.get("id") if isinstance(draft, dict) else None
        if not isinstance(draft_id, str) or not re.fullmatch(r"[0-9a-f]{32}", draft_id):
            return self._reply("El borrador ya no está disponible. Di «anota una incidencia» para empezar.")

        location = _field(draft.get("location"), 100)
        description = _field(draft.get("description"), 500)
        confirmed = is_confirmation(text)
        if command in {"no", "corregir", "quiero corregir"} and location and description:
            return self._reply(self.ASK_LOCATION, {"id": uuid4().hex})

        if not location:
            location = "" if confirmed else _field(text, 100)
            if not location:
                return self._reply(self.ASK_LOCATION, {"id": draft_id})
            return self._reply("¿Qué ha pasado?", {"id": draft_id, "location": location})
        if not description:
            description = "" if confirmed else _field(text, 500)
            if not description:
                return self._reply("Describe brevemente el problema, por ejemplo, el bebedero pierde agua.",
                                   {"id": draft_id, "location": location})

        details = {"id": draft_id, "location": location, "description": description}
        summary_hash = fingerprint(details)
        if draft.get("summary") == summary_hash and confirmed:
            try:
                incident_id = self.store.create(draft_id, location, description)
            except (OSError, sqlite3.Error):
                self.logger.exception("No se pudo guardar el parte local")
                return self._reply("No he podido guardar el parte. Di «confirmo» para reintentar.",
                                   {**details, "summary": summary_hash})
            return self._reply(f"Parte {incident_id} registrado.")

        return self._reply(f"Ubicación: {location.rstrip('.')}. Incidencia: {description.rstrip('.')}. "
                           "¿Guardo el parte? Di «confirmo», «corregir» o «salir».",
                           {**details, "summary": summary_hash})


incidents_panel = Blueprint("incidents", __name__, url_prefix="/incidencias")


@incidents_panel.before_request
def _local_panel():
    # Ngrok comparte Flask con Brain, pero el panel se abre desde el ordenador.
    host_is_local = re.fullmatch(r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]+)?", request.host)
    try:
        peer_is_local = ipaddress.ip_address(request.remote_addr).is_loopback
    except ValueError:
        peer_is_local = False
    if not host_is_local or not peer_is_local or request.headers.get("X-Forwarded-For"):
        abort(404)


@incidents_panel.get("", strict_slashes=False)
def index():
    return render_template("incidents.html")


@incidents_panel.get("/datos")
def data():
    response = jsonify(
        today=datetime.now(MADRID).date().isoformat(),
        incidents=current_app.config["INCIDENT_STORE"]().list(),
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@incidents_panel.post("/<int:incident_id>/resolver")
def resolve(incident_id):
    if not request.is_json:
        abort(415)
    if not current_app.config["INCIDENT_STORE"]().resolve(incident_id):
        abort(404)
    return jsonify(ok=True)
