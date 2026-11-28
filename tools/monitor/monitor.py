#!/usr/bin/env python3
"""Monitor local/SSH de NanoTeam. Solo consulta estado; no lanza agentes."""
import argparse
import base64
import json
from pathlib import Path
import shutil
import subprocess
import time
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]
PROBE = r'''
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$repo = Join-Path $env:USERPROFILE 'Documents\reto_vallcompanys-main'
$processes = @(Get-CimInstance Win32_Process | Where-Object {
    $_.Name -match '^codex(\.exe)?$' -and $_.CommandLine -match '\s(exec|review)(\s|$)'
})
$task = $null
$taskPath = Join-Path $repo '.nanoteam-task.json'
if (Test-Path $taskPath) { try { $task = Get-Content -Raw -Encoding UTF8 $taskPath | ConvertFrom-Json } catch {} }
$branch = git -C $repo branch --show-current 2>$null
$commit = git -C $repo log -1 --format='%h %s' 2>$null
[pscustomobject]@{ online=$true; running=($processes.Count -gt 0); branch="$branch"; commit="$commit"; task=$task } | ConvertTo-Json -Compress -Depth 5
'''


def command(args, timeout=15):
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Comando fallido')
    return result.stdout.strip()


def remote(config):
    encoded = base64.b64encode(PROBE.encode('utf-16le')).decode('ascii')
    try:
        output = command(['ssh', '-i', str(Path(config['key']).expanduser()),
                          '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes',
                          '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=4',
                          config['host'], 'powershell', '-NoProfile', '-EncodedCommand', encoded], timeout=config.get('ssh_timeout', 15))
        return json.loads(output)
    except (RuntimeError, subprocess.TimeoutExpired, ValueError, OSError):
        return {'online': False, 'task': None, 'commit': '', 'branch': ''}


def local():
    task = None
    try:
        task = json.loads((ROOT / '.nanoteam-task.json').read_text())
    except (OSError, ValueError):
        pass
    return {'online': True, 'running': None, 'task': task,
            'branch': command(['git', '-C', str(ROOT), 'branch', '--show-current']),
            'commit': command(['git', '-C', str(ROOT), 'log', '-1', '--format=%h %s'])}


def clean(value):
    # Datos remotos se muestran como texto, nunca como secuencias del terminal.
    return ''.join(c for c in str(value) if c.isprintable())


def display(machine, state):
    print('\n' + clean(machine['name']) + ' · ' + clean(machine['role']))
    if state is None:
        print('  ○ SIN CONFIGURAR — faltan dirección SSH y verificación')
        return
    if not state.get('online'):
        print('  ○ SIN CONEXIÓN — no se puede consultar el estado')
        return
    task = state.get('task') or {}
    if state.get('running'):
        print('  ● TRABAJANDO — proceso Codex exec/review detectado')
    elif state.get('running') is None:
        print('  ● LOCAL — actividad del coordinador declarada abajo')
    else:
        print('  ○ DISPONIBLE — no se detecta Codex exec/review')
    print('  Tarea: ' + clean(task.get('description', 'Sin tarea declarada')))
    if task:
        print('  Informe: ' + clean(task.get('state', 'sin estado')) +
              ' · actualizado ' + clean(task.get('updated_at', 'sin fecha')))
    print('  Rama: ' + clean(state.get('branch', '')))
    print('  Último commit: ' + clean(state.get('commit', '')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=Path(__file__).with_name('machines.local.json'))
    parser.add_argument('--once', action='store_true', help='Consultar una sola vez')
    parser.add_argument('--interval', type=int, default=10)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    while True:
        states = [(m, local() if m.get('local') else remote(m) if m.get('host') else None)
                  for m in config['machines']]
        if not args.once and __import__('sys').stdout.isatty():
            print('\033[2J\033[H', end='')
        print('NANOTEAM · ESTADO DE LAS MÁQUINAS')
        print(datetime.now().astimezone().isoformat(timespec='seconds'))
        print('─' * min(shutil.get_terminal_size().columns, 78))
        for machine, state in states:
            display(machine, state)
        print('\nConsulta cada %ss · Ctrl+C para cerrar' % max(2, args.interval))
        print('Las tareas son declaradas; la actividad remota se comprueba por proceso.')
        if args.once:
            return
        time.sleep(max(2, args.interval))


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nMonitor cerrado; los agentes siguen su curso.')
