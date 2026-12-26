// Запуск живого Blender: открывает комнату, где сейчас люди, и меняет её, когда они переходят.
//   node server/live-blender.mjs
// Настройки (.env или переменные): BLENDER — путь к blender.exe, LIVE_SCENES — папка со сценами,
// LIVE_SITE — адрес сайта, LIVE_KEY_FILE — файл ключа (сайт создаёт его сам в data/live-key.txt).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
try { process.loadEnvFile(path.join(ROOT, '.env')); } catch { /* .env необязателен */ }
const HOME = path.join(os.homedir(), 'Documents', 'Kalit Blender');
const BLENDER = process.env.BLENDER || path.join(HOME, 'blender-4.5.9-windows-x64', 'blender.exe');
const SCENES = process.env.LIVE_SCENES || path.join(HOME, 'live');
const SITE = (process.env.LIVE_SITE || 'http://127.0.0.1:5173').replace(/\/$/, '');
const KEY_FILE = path.resolve(process.env.LIVE_KEY_FILE || path.join(ROOT, 'data', 'live-key.txt'));
const LOGS = path.join(ROOT, 'logs');
const say = (...a) => console.log(new Date().toLocaleTimeString('ru-RU'), ...a);
const pause = (ms) => new Promise((r) => setTimeout(r, ms));

for (const [what, p] of [['Blender', BLENDER], ['папка со сценами', SCENES]]) if (!fs.existsSync(p)) { console.error(`Не найдено: ${what}: ${p}`); process.exit(1); }
fs.mkdirSync(LOGS, { recursive: true });

let child = null;
const stop = () => { child?.kill(); process.exit(0); };
process.on('SIGINT', stop); process.on('SIGTERM', stop); process.on('SIGHUP', stop); // SIGHUP — закрыли окно
process.on('exit', () => child?.kill());

function run(room) {
  return new Promise((done) => {
    const log = fs.createWriteStream(path.join(LOGS, `blender-${room}.log`));
    child = spawn(BLENDER, ['-b', '--factory-startup', '--disable-autoexec', '-t', '6', '--python-exit-code', '3', '-P', path.join(ROOT, 'tools', 'blender', 'kalit_live.py'), '--',
      `room=${room}`, `scenes=${SCENES}`, `site=${SITE}`, `key=${KEY_FILE}`, `parent=${process.pid}`], { windowsHide: true, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
    try { os.setPriority(child.pid, os.constants.priority.PRIORITY_BELOW_NORMAL); } catch { /* не страшно */ }
    let tail = '';
    child.stdout.on('data', (b) => {
      log.write(b); const lines = (tail + b).split(/\r?\n/); tail = lines.pop().slice(-2000);
      for (const l of lines) if (/^(ГОТОВ|КАДР|СМЕНА|связь)/.test(l)) say(l);
    });
    child.stderr.pipe(log, { end: false });
    child.on('error', (e) => { say('Blender не запустился:', e.message); done(-1); });
    child.on('close', (code) => { child = null; log.end(); done(code); });
  });
}

say(`Живой Blender для ${SITE}. Остановить: Ctrl+C`);
for (let offline = false; ;) {
  let room = null;
  try {
    const r = await fetch(SITE + '/api/live/want', { headers: { 'X-Live-Key': fs.readFileSync(KEY_FILE, 'utf8').trim() }, signal: AbortSignal.timeout(40_000) });
    if (r.status === 200) room = (await r.json()).room;
    else if (r.status !== 204) throw new Error('сайт ответил ' + r.status);
    if (offline) say('Сайт снова на связи');
    offline = false;
  } catch (e) {
    if (!offline) say('Нет связи с сайтом:', e.message);
    offline = true; await pause(3000); continue;
  }
  if (!room) continue;
  say('Открываю комнату', room);
  const code = await run(room);
  if (code !== 10) { say(`Blender закрылся (код ${code}), подробности: logs/blender-${room}.log`); await pause(5000); }
}
