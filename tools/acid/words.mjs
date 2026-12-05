/* Acid graphics: each page's name set in Anybody at its widest and heaviest, white on black, as the raw for the warped
   names in the margin (tools/acid/pack.py words bends them; skins/acid.css shows them). Drawn by headless Chrome, which
   fetches the typeface from Google Fonts as the site does, so no font file is downloaded or kept.
   usage: node tools/acid/words.mjs <out folder>   (writes word-<name>.png) */
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const OUT = process.argv[2]; fs.mkdirSync(OUT, { recursive:true });
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe', PORT = 9443;
const WORDS = { msc:'MSC', games:'GAMES', calendar:'CALENDAR', free:'FREE', revision:'REVISION', resources:'RESOURCES',
                themes:'THEMES', notes:'NOTES', finder:'FINDER', mahjong:'MAHJONG' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'acidw-'));
const ch = spawn(CHROME, ['--headless=new', '--remote-debugging-port=' + PORT, '--user-data-dir=' + prof, '--no-first-run', 'about:blank'], { stdio:'ignore' });
let ver = null;
for (let i = 0; i < 40 && !ver; i++){ await sleep(250); try { ver = await (await fetch('http://127.0.0.1:' + PORT + '/json/version')).json(); } catch {} }
const t = await (await fetch('http://127.0.0.1:' + PORT + '/json/new?about:blank', { method:'PUT' })).json();
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => { ws.onopen = r; });
let id = 0; const wait = new Map();
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && wait.has(d.id)){ wait.get(d.id)(d); wait.delete(d.id); } };
const send = (method, params) => new Promise(res => { const i = ++id; wait.set(i, res); ws.send(JSON.stringify({ id:i, method, params:params || {} })); });
const ev = async expr => (await send('Runtime.evaluate', { expression:expr, awaitPromise:true, returnByValue:true })).result.result.value;
await send('Page.enable');
await send('Page.navigate', { url:'data:text/html,<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anybody:wdth,wght@50..150,400..900&display=block"><body style="margin:0;background:#000">' });
await sleep(1500);
await ev(`document.fonts.load('extra-expanded 800 200px Anybody').then(() => document.fonts.ready).then(() => document.fonts.check('extra-expanded 800 200px Anybody'))`);
for (const [k, w] of Object.entries(WORDS)){
  const url = await ev(`(() => {
    const c = document.createElement('canvas'), x = c.getContext('2d'), px = 300;
    x.font = '800 ' + px + 'px Anybody'; x.fontStretch = 'extra-expanded'; x.letterSpacing = '-6px';
    const m = x.measureText(${JSON.stringify(w)});
    c.width = Math.ceil(m.width + px * .5); c.height = Math.ceil(px * 1.3);
    x.font = '800 ' + px + 'px Anybody'; x.fontStretch = 'extra-expanded'; x.letterSpacing = '-6px';
    x.fillStyle = '#000'; x.fillRect(0, 0, c.width, c.height); x.fillStyle = '#fff'; x.textBaseline = 'alphabetic';
    x.fillText(${JSON.stringify(w)}, px * .25, px * 1.0);
    return c.toDataURL('image/png');
  })()`);
  fs.writeFileSync(path.join(OUT, 'word-' + k + '.png'), Buffer.from(url.split(',')[1], 'base64'));
  console.log('word', k);
}
ws.close(); ch.kill();
