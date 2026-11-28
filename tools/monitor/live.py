#!/usr/bin/env python3
"""Visor de salidas públicas del worker de una máquina, sin iniciar tareas."""
import argparse
import base64
from datetime import datetime
import json
from pathlib import Path
import sys
import time
from monitor import command, clean


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--machine', default='Windows A')
    parser.add_argument('--once', action='store_true')
    parser.add_argument('--config', type=Path, default=Path(__file__).with_name('machines.local.json'))
    args = parser.parse_args()
    machines = json.loads(args.config.read_text())['machines']
    machine = next(m for m in machines if m['name'] == args.machine)
    if not machine.get('host'):
        raise SystemExit('Máquina sin SSH configurado. El coordinador muestra su actividad en el chat.')
    script = r'''
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$p = Join-Path $env:USERPROFILE 'Documents\reto_vallcompanys-main\.nanoteam\live.log'
if (Test-Path $p) { Get-Content -LiteralPath $p -Encoding UTF8 -Tail 100 } else { Write-Output 'Sin ejecución registrada todavía.' }
'''
    encoded = base64.b64encode(script.encode('utf-16le')).decode()
    last = None
    while True:
        try:
            output = command(['ssh', '-i', str(Path(machine['key']).expanduser()),
                              '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes',
                              '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=4',
                              machine['host'], 'powershell', '-NoProfile', '-EncodedCommand', encoded], timeout=machine.get('ssh_timeout', 15))
            connected = True
        except (RuntimeError, OSError, __import__('subprocess').TimeoutExpired):
            output = last or 'Sin salida recibida.'
            connected = False
        if sys.stdout.isatty() and not args.once:
            print('\033[2J\033[H', end='')
        print('NANOTEAM · ' + clean(args.machine) + ' · ' + clean(machine['role']))
        print(('CONECTADO' if connected else 'SIN CONEXIÓN · salida conservada') +
              ' · consulta ' + datetime.now().astimezone().isoformat(timespec='seconds'))
        print('Últimas 100 líneas · actualización cada 2 s · Ctrl+C cierra solo el visor\n')
        for line in output.splitlines():
            print(clean(line))
        if connected:
            last = output
        if args.once:
            break
        time.sleep(2)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nVisor cerrado; la tarea remota continúa.')
