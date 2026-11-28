"""Cola por máquina y envío de prompts al worker remoto mediante SSH."""
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import queue
import re
import subprocess
import threading
import uuid

ROOT = Path(__file__).resolve().parents[3]
DIRECTORY = ROOT / '.nanoteam' / 'dispatch'
GUARD = threading.RLock()
JOBS = []
QUEUES = {}


def now():
    return datetime.now(timezone.utc).isoformat()


def save():
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    temp = DIRECTORY / 'jobs.tmp'
    temp.write_text(json.dumps(JOBS, ensure_ascii=False))
    temp.replace(DIRECTORY / 'jobs.json')


def load():
    with GUARD:
        try:
            JOBS.extend(json.loads((DIRECTORY / 'jobs.json').read_text()))
        except (OSError, ValueError):
            pass
        for job in JOBS:
            if job['status'] in ('queued', 'running'):
                job.update(status='interrupted', error='El servidor se reinició. Comprueba el worker antes de reenviar; no se reintenta automáticamente.')
        save()


def snapshot():
    with GUARD:
        return [dict(j) for j in JOBS[-100:]]


def submit(machine, prompt, sandbox, request_id):
    if machine.get('local') or not machine.get('host'):
        raise ValueError('Selecciona un Windows conectado.')
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 20000:
        raise ValueError('El mensaje debe tener entre 1 y 20000 caracteres.')
    if sandbox not in ('read-only', 'workspace-write'):
        raise ValueError('Modo no válido.')
    if not isinstance(request_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{8,80}', request_id):
        raise ValueError('Identificador de envío no válido.')
    with GUARD:
        duplicate = next((j for j in JOBS if j['request_id'] == request_id), None)
        if duplicate:
            if (duplicate['machine'], duplicate['prompt'], duplicate['sandbox']) != (machine['name'], prompt, sandbox):
                raise ValueError('El identificador ya se utilizó para otro mensaje.')
            return dict(duplicate)
        waiting = sum(j['machine'] == machine['name'] and j['status'] in ('queued', 'running') for j in JOBS)
        if waiting >= 10:
            raise ValueError('Ya hay diez mensajes pendientes para esta máquina.')
        job = {'id': str(uuid.uuid4()), 'request_id': request_id, 'machine': machine['name'],
               'prompt': prompt, 'sandbox': sandbox, 'status': 'queued', 'created_at': now()}
        JOBS.append(job)
        save()
        if machine['name'] not in QUEUES:
            QUEUES[machine['name']] = queue.Queue()
            threading.Thread(target=consume, args=(QUEUES[machine['name']],), daemon=True).start()
        QUEUES[machine['name']].put((dict(machine), job))
        return dict(job)


def script_for(job):
    # Todo el contenido variable es JSON ASCII y bytes; nunca se interpola en shell.
    worker = base64.b64encode((ROOT / 'tools/monitor/worker.cjs').read_bytes()).decode()
    payload = json.dumps({'worker': worker, 'id': job['id'], 'prompt': job['prompt'],
                          'sandbox': job['sandbox']}, ensure_ascii=True)
    return r'''
const fs=require('fs'),path=require('path'),cp=require('child_process');
const input=PAYLOAD;
const repo=path.join(process.env.USERPROFILE,'Documents','reto_vallcompanys-main');
const dir=path.join(repo,'.nanoteam');fs.mkdirSync(dir,{recursive:true});
const lock=path.join(dir,'worker.lock');
if(fs.existsSync(lock)){
 const pid=Number(fs.readFileSync(lock,'utf8').trim());let alive=false;
 if(!Number.isInteger(pid)||pid<=0){console.error('Bloqueo de worker no valido. Revisar manualmente.');process.exit(3)}
 try{process.kill(pid,0);alive=true}catch(e){if(e.code!=='ESRCH'){console.error('No se pudo comprobar el worker.');process.exit(3)}}
 if(alive){console.error('Ya hay un worker remoto activo. El mensaje no se ha ejecutado.');process.exit(3)}
 fs.unlinkSync(lock);
}
const worker=path.join(repo,'tools','monitor','worker.cjs');
fs.mkdirSync(path.dirname(worker),{recursive:true});
fs.writeFileSync(worker,Buffer.from(input.worker,'base64'));
const inbox=path.join(dir,'inbox');fs.mkdirSync(inbox,{recursive:true});
const prompt=path.join(inbox,input.id+'.txt');fs.writeFileSync(prompt,input.prompt);
const child=cp.spawn(process.execPath,[worker,prompt,'Mensaje-chat',input.sandbox],{cwd:repo,stdio:'inherit'});
child.on('error',e=>{console.error(e.message);process.exitCode=1});
child.on('close',code=>{process.exitCode=code===null?1:code});
'''.replace('PAYLOAD', payload)


def consume(tasks):
    while True:
        machine, job = tasks.get()
        try:
            with GUARD:
                job.update(status='running', started_at=now())
                save()
            args = ['ssh', '-i', str(Path(machine['key']).expanduser()), '-o', 'IdentitiesOnly=yes',
                    '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=8',
                    '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=3', machine['host'], 'node']
            with (DIRECTORY / (job['id'] + '.log')).open('w') as log:
                result = subprocess.run(args, input=script_for(job), text=True, encoding='ascii',
                                        stdout=log, stderr=subprocess.STDOUT, timeout=7200)
            with GUARD:
                job.update(status='completed' if result.returncode == 0 else 'failed',
                           finished_at=now(), exit_code=result.returncode)
                if result.returncode:
                    job['error'] = 'La ejecución remota falló. Consulta la conversación o el registro de envío; no se reintenta automáticamente.'
                save()
        except Exception:
            with GUARD:
                job.update(status='failed', finished_at=now(),
                           error='No se pudo completar el envío. Comprueba la conexión y el worker antes de reenviar.')
                save()
        finally:
            tasks.task_done()
