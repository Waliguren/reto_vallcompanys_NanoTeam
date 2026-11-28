// Ejecutar en Windows: node tools/monitor/worker.cjs tarea.txt "Descripción"
// Captura eventos públicos de Codex, no razonamiento interno ni credenciales.
const fs = require('fs');
const path = require('path');
const { spawn, spawnSync } = require('child_process');
const repo = process.cwd();
const promptFile = process.argv[2];
const description = process.argv[3] || 'Tarea Codex';
const sandbox = process.argv[4] || 'read-only';
if (!promptFile || !['read-only', 'workspace-write'].includes(sandbox)) {
  console.error('Uso: node worker.cjs tarea.txt "Descripción" [read-only|workspace-write]');
  process.exit(2);
}
const prompt = fs.readFileSync(promptFile, 'utf8');
const dir = path.join(repo, '.nanoteam');
fs.mkdirSync(dir, { recursive: true });
const lock = path.join(dir, 'worker.lock');
try { fs.writeFileSync(lock, String(process.pid), { flag: 'wx' }); }
catch { console.error('Ya existe worker.lock. Verifica si hay otra tarea activa antes de retirarlo.'); process.exit(2); }
const run = path.join(dir, 'runs', new Date().toISOString().replace(/[:.]/g, '-'));
fs.mkdirSync(run, { recursive: true });
const live = path.join(dir, 'live.log');
if (!fs.existsSync(live)) fs.writeFileSync(live, '');
function log(text) {
  const message = '[' + new Date().toISOString() + '] ' + text + '\n';
  fs.appendFileSync(live, message);
  fs.appendFileSync(path.join(run, 'output.log'), message);
  process.stdout.write(message);
}
function status(state) {
  const target = path.join(repo, '.nanoteam-task.json');
  const temp = target + '.tmp';
  fs.writeFileSync(temp, JSON.stringify({ description, state, updated_at: new Date().toISOString() }));
  fs.renameSync(temp, target);
}
let finished = false;
function finish(code, error) {
  if (finished) return;
  finished = true;
  if (error) log('ERROR: ' + error.message);
  log('FIN · código ' + code);
  status(code === 0 ? 'completada; pendiente de revisión' : 'fallida; consultar salida');
  fs.unlinkSync(lock);
  process.exitCode = code;
}
status('en curso');
log('USER · ' + prompt);
log('INICIO · ' + description + ' · sandbox ' + sandbox);
const cli = path.join(process.env.APPDATA, 'npm', 'node_modules', '@openai', 'codex', 'bin', 'codex.js');
const sessionFile = path.join(dir, 'session-id');
let session = fs.existsSync(sessionFile) ? fs.readFileSync(sessionFile, 'utf8').trim() : '';
if (!/^[0-9a-f-]{36}$/i.test(session)) session = '';
const args = [cli, '--no-daemon', '--sandbox', sandbox, '-C', repo, 'exec'];
if (session) args.push('resume', '--json', '-o', path.join(run, 'final.md'), session, '-');
else args.push('--json', '--color', 'never', '-o', path.join(run, 'final.md'), '-');
const child = spawn(process.execPath, args, { cwd: repo, stdio: ['pipe', 'pipe', 'pipe'] });
let completed = false;
function stopCompletedTurn() {
  // Tras el evento de fin, cerrar también posibles procesos auxiliares de la CLI.
  if (finished) return;
  if (process.platform === 'win32') spawnSync('taskkill', ['/PID', String(child.pid), '/T', '/F'], { stdio: 'ignore' });
  else child.kill();
  finish(0);
}
let pending = '';
function event(line) {
  fs.appendFileSync(path.join(run, 'events.jsonl'), line + '\n');
  let e;
  try { e = JSON.parse(line); } catch { log(line); return; }
  const item = e.item || {};
  if (e.type === 'thread.started' && /^[0-9a-f-]{36}$/i.test(e.thread_id || '')) {
    fs.writeFileSync(sessionFile, e.thread_id);
  }
  if (item.type === 'agent_message' && item.text) log('CODEX · ' + item.text);
  else if (item.type === 'command_execution') {
    if (e.type === 'item.started') log('COMANDO · ' + item.command);
    if (e.type === 'item.completed') {
      log('RESULTADO · salida ' + item.exit_code + '\n' + (item.aggregated_output || ''));
    }
  } else if (item.type === 'file_change' && e.type === 'item.completed') {
    log('ARCHIVOS · ' + (item.changes || []).map(c => c.path).join(', '));
  } else if (e.type === 'error' || e.type === 'turn.failed') {
    log('ERROR · ' + (e.message || e.error?.message || JSON.stringify(e)));
  } else if (e.type === 'turn.started') log('Codex ha iniciado el turno.');
  else if (e.type === 'turn.completed') {
    completed = true;
    log('Codex ha terminado el turno.');
    setTimeout(stopCompletedTurn, 5000).unref();
  }
}
child.stdout.setEncoding('utf8');
child.stdout.on('data', chunk => {
  pending += chunk;
  let n;
  while ((n = pending.indexOf('\n')) >= 0) {
    const line = pending.slice(0, n); pending = pending.slice(n + 1);
    if (line.trim()) event(line);
  }
});
child.stderr.setEncoding('utf8');
child.stderr.on('data', chunk => log('CLI · ' + chunk.trimEnd()));
child.on('error', err => finish(1, err));
child.on('close', code => { if (pending.trim()) event(pending); finish(completed ? 0 : (code === null ? 1 : code)); });
child.stdin.end(prompt);
