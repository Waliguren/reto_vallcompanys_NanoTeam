#!/usr/bin/env python3
"""Interfaz local, de solo lectura, para conversaciones de los workers NanoTeam."""
import base64
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import threading
import time
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from monitor import ROOT, PROBE, command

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
                           machine['host'], 'powershell', '-NoProfile', '-EncodedCommand', encoded], timeout=12)
            data = json.loads(raw)
            status = 'working' if data.get('running') else 'idle'
        return {**result, 'status': status, 'task': data.get('task'),
                'branch': data.get('branch'), 'commit': data.get('commit'),
                'messages': parse_messages(data.get('log', '')), 'checked_at': timestamp()}
    except Exception:
        return {**(previous or result), 'status': 'offline', 'error': 'No se pudo consultar la máquina. Se conserva la última salida recibida.'}


def poll():
    while True:
        try:
            machines = json.loads(CONFIG.read_text())['machines']
            for machine in machines:
                with LOCK:
                    previous = next((m for m in STATE['machines'] if m['name'] == machine['name']), None)
                current = collect(machine, previous)
                with LOCK:
                    STATE['machines'] = [m for m in STATE['machines'] if m['name'] != machine['name']] + [current]
                    STATE['updated_at'] = timestamp()
        except (OSError, ValueError):
            pass
        time.sleep(3)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Solo acceso local; no se exponen claves ni acciones de ejecución.
        if self.headers.get('Host') not in ('127.0.0.1:8765', 'localhost:8765'):
            self.send_error(403)
            return
        route = urlparse(self.path).path
        if route == '/api/state':
            with LOCK:
                body = json.dumps(STATE, ensure_ascii=False).encode()
            mime = 'application/json; charset=utf-8'
        elif route == '/':
            body = (HERE / 'index.html').read_bytes()
            mime = 'text/html; charset=utf-8'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


if __name__ == '__main__':
    threading.Thread(target=poll, daemon=True).start()
    server = ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    print('NanoTeam Chat: http://127.0.0.1:8765', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
