#!/usr/bin/env python3
"""Chat de NanoTeam: monitor y envío autenticado de prompts a los workers."""
import argparse
import base64
from http.cookies import SimpleCookie
import ipaddress
import secrets
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from monitor import ROOT, PROBE, command
import dispatch

HERE = Path(__file__).resolve().parent
CONFIG = HERE.parent / 'machines.local.json'
LOCK = threading.Lock()
STATE = {'machines': [], 'updated_at': None}
REMOTE = PROBE[:PROBE.index('[pscustomobject]')] + r'''
$logPath = Join-Path $repo '.nanoteam\live.log'
$log = ''
if (Test-Path $logPath) { $log = (Get-Content -LiteralPath $logPath -Encoding UTF8 -Tail 500) -join "`n" }
[pscustomobject]@{ online=$true; running=($processes.Count -gt 0); branch="$branch"; commit="$commit"; task=$task; log=$log } | ConvertTo-Json -Compress -Depth 6
'''


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def parse_messages(log):
    messages = []
    for line in log.splitlines():
        match = re.match(r'^\[([^\]]+)\] (.*)', line)
        if match:
            stamp, body = match.groups()
            kind = 'status'
            title = 'Sistema'
            for prefix, category, label in [
                ('CODEX · ', 'assistant', 'Codex'),
                ('USER · ', 'user', 'Tú'),
                ('COORDINADOR: ', 'assistant', 'Coordinador'),
                ('COMANDO · ', 'command', 'Comando'),
                ('RESULTADO · ', 'result', 'Resultado'),
                ('CLI · ', 'diagnostic', 'Diagnóstico'),
                ('ERROR · ', 'error', 'Error'),
                ('ERROR: ', 'error', 'Error'),
                ('ARCHIVOS · ', 'files', 'Archivos modificados'),
            ]:
                if body.startswith(prefix):
                    kind, title, body = category, label, body[len(prefix):]
                    break
            messages.append({'id': str(len(messages)) + ':' + stamp, 'time': stamp,
                             'kind': kind, 'title': title, 'text': body})
        elif messages:
            messages[-1]['text'] += '\n' + line
    return messages


def collect(machine, previous):
    result = {k: machine[k] for k in ('name', 'role')}
    if not machine.get('local') and not machine.get('host'):
        return {**result, 'status': 'unconfigured', 'messages': [], 'task': None}
    try:
        if machine.get('local'):
            log = ROOT / '.nanoteam' / 'coordinator.log'
            task = ROOT / '.nanoteam-task.json'
            data = {'log': log.read_text() if log.exists() else '',
                    'task': json.loads(task.read_text()) if task.exists() else None,
                    'branch': command(['git', '-C', str(ROOT), 'branch', '--show-current']),
                    'commit': command(['git', '-C', str(ROOT), 'log', '-1', '--format=%h %s'])}
            status = 'local'
        else:
            encoded = base64.b64encode(REMOTE.encode('utf-16le')).decode()
            raw = command(['ssh', '-i', str(Path(machine['key']).expanduser()),
                           '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes',
                           '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=4',
                           machine['host'], 'powershell', '-NoProfile', '-EncodedCommand', encoded], timeout=machine.get('ssh_timeout', 15))
            data = json.loads(raw)
            status = 'working' if data.get('running') else 'idle'
        return {**result, 'status': status, 'task': data.get('task'),
                'branch': data.get('branch'), 'commit': data.get('commit'),
                'messages': parse_messages(data.get('log', '')), 'checked_at': timestamp()}
    except Exception:
        return {**(previous or result), 'status': 'offline', 'error': 'No se pudo consultar la máquina. Se conserva la última salida recibida.'}


def poll_machine(name):
    while True:
        try:
            machines = json.loads(CONFIG.read_text())['machines']
            machine = next(m for m in machines if m['name'] == name)
            with LOCK:
                previous = next((m for m in STATE['machines'] if m['name'] == name), None)
            current = collect(machine, previous)
            with LOCK:
                STATE['machines'] = [m for m in STATE['machines'] if m['name'] != name] + [current]
                STATE['updated_at'] = timestamp()
        except (OSError, ValueError, StopIteration):
            pass
        time.sleep(3)


def poll():
    names = [m['name'] for m in json.loads(CONFIG.read_text())['machines']]
    for name in names:
        threading.Thread(target=poll_machine, args=(name,), daemon=True).start()


ACCESS_CODE = ''
SESSION = secrets.token_urlsafe(32)
LOGIN = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NanoTeam · Acceso</title><style>body{color-scheme:dark;background:#111214;color:#ebedf0;font:16px/1.6 system-ui;display:grid;place-items:center;min-height:95vh;margin:0}form{width:min(360px,85vw);padding:30px;background:#191b1e;border:1px solid #34383e;border-radius:14px}h1{font-size:23px}input,button{box-sizing:border-box;width:100%;padding:12px;margin-top:12px;border:1px solid #4a515b;border-radius:7px;font:inherit}button{background:#c6f28c;color:#152009;cursor:pointer}p{color:#b5bbc5}.error{color:#ffaaaa}</style><form method="post" action="/login"><h1>NanoTeam Chat</h1><p>Introduce el código de acceso del equipo para ver las conversaciones.</p><label for="code">Código del equipo</label><input id="code" name="code" type="password" required autocomplete="off"><button>Entrar</button>ERROR</form></html>"""


class Handler(BaseHTTPRequestHandler):
    def valid_host(self):
        host = self.headers.get('Host', '').split(':')[0]
        if host == 'localhost':
            return True
        try:
            address = ipaddress.ip_address(host)
            return address.is_private or address.is_loopback
        except ValueError:
            return False

    def authorized(self):
        if ipaddress.ip_address(self.client_address[0]).is_loopback:
            return True
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get('Cookie', ''))
            value = cookie.get('nanoteam_session')
            return bool(value and secrets.compare_digest(value.value, SESSION))
        except Exception:
            return False

    def respond(self, body, mime='text/html; charset=utf-8', status=200, extra=None):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.valid_host():
            self.send_error(403)
            return
        route = urlparse(self.path).path
        if not self.authorized():
            if route == '/api/state':
                self.respond('{"error":"authentication_required"}', 'application/json', 401)
            else:
                self.respond(LOGIN.replace('ERROR', ''))
            return
        if route == '/api/state':
            with LOCK:
                body = json.dumps({**STATE, 'jobs': dispatch.snapshot()}, ensure_ascii=False)
            self.respond(body, 'application/json; charset=utf-8')
        elif route == '/':
            self.respond((HERE / 'index.html').read_bytes())
        else:
            self.send_error(404)

    def do_POST(self):
        route = urlparse(self.path).path
        if not self.valid_host() or route not in ('/login', '/api/prompts'):
            self.send_error(403)
            return
        if route == '/api/prompts':
            if not self.authorized():
                self.respond('{"error":"Debes iniciar sesión."}', 'application/json', 401)
                return
            if self.headers.get('X-NanoTeam-Request') != 'prompt' or self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                self.respond('{"error":"Solicitud no válida."}', 'application/json', 403)
                return
            origin = self.headers.get('Origin')
            if origin and origin not in ('null', 'http://' + self.headers.get('Host', '')):
                self.send_error(403)
                return
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 100000:
                    raise ValueError('Mensaje demasiado grande.')
                payload = json.loads(self.rfile.read(size).decode())
                if not isinstance(payload, dict):
                    raise ValueError('Solicitud no válida.')
                machines = json.loads(CONFIG.read_text())['machines']
                machine = next((m for m in machines if m['name'] == payload.get('machine')), None)
                if machine is None:
                    raise ValueError('Máquina no válida.')
                job = dispatch.submit(machine, payload.get('prompt'), payload.get('sandbox', 'read-only'), payload.get('request_id'))
                self.respond(json.dumps({'job': job}), 'application/json', 202)
            except (ValueError, UnicodeError) as error:
                self.respond(json.dumps({'error': str(error)}), 'application/json', 400)
            return
        origin = self.headers.get('Origin')
        if origin and origin not in ('null', 'http://' + self.headers.get('Host', '')):
            self.send_error(403)
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 2048:
                raise ValueError()
            code = parse_qs(self.rfile.read(size).decode()).get('code', [''])[0]
        except (ValueError, UnicodeError):
            self.send_error(400)
            return
        if ACCESS_CODE and secrets.compare_digest(code, ACCESS_CODE):
            self.respond('', status=303, extra={'Location': '/', 'Set-Cookie':
                'nanoteam_session=' + SESSION + '; Path=/; HttpOnly; SameSite=Strict; Max-Age=28800'})
        else:
            self.respond(LOGIN.replace('ERROR', '<p class="error">Código incorrecto.</p>'), status=401)

    def log_message(self, *_):
        pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lan', action='store_true', help='Compartir en la red local con código de acceso')
    args = parser.parse_args()
    if args.lan:
        code_path = ROOT / '.nanoteam' / 'chat-access-code'
        code_path.parent.mkdir(exist_ok=True)
        if code_path.exists():
            ACCESS_CODE = code_path.read_text().strip()
        else:
            ACCESS_CODE = secrets.token_urlsafe(18)
            code_path.write_text(ACCESS_CODE)
        code_path.chmod(0o600)
        if len(ACCESS_CODE) < 20:
            raise SystemExit('Código de acceso inválido: regenerar .nanoteam/chat-access-code')
    dispatch.load()
    threading.Thread(target=poll, daemon=True).start()
    server = ThreadingHTTPServer(('0.0.0.0' if args.lan else '127.0.0.1', 8765), Handler)
    print('NanoTeam Chat: http://127.0.0.1:8765', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
