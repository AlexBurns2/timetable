/* Cybergrunge: each page's name, set for the cut in its plate. Step one of two: the raw setting.
   The names are set in Anybody at its narrowest and heaviest (wdth 50, wght 900), squeezed to SQUEEZE of its width so they
   stand as tall and tight as a poster's title, white on black, one PNG a name. Drawn by headless Chrome, which fetches the
   typeface from Google Fonts as the site does, so no font file is downloaded or kept (tools/acid/words.mjs does the same).
   Step two, tools/grunge/words.py, rounds the corners and writes the masks (images/grunge/w-<page>.svg).
   usage: node tools/grunge/words.mjs <work folder>     then     py -I tools/grunge/words.py <work folder> */
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const OUT = process.argv[2]; if (!OUT){ console.log('usage: node tools/grunge/words.mjs <work folder>'); process.exit(1); }
fs.mkdirSync(OUT, { recursive:true });
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe', PORT = 9447;
/* the pages that have a plate (skins/grunge.css, html[data-pg]) and the name cut into each */
const WORDS = { home:'HOME', timetable:'TIMETABLE', games:'GAMES', calendar:'CALENDAR', free:'FREE PERIODS', revision:'REVISION',
                resources:'RESOURCES', notes:'NOTES', themes:'THEME FINDER', finder:'STUDENT FINDER', mahjong:'MAHJONG CLUB', tas:'TAS' };
const CAP = 1000;         /* the capitals' height in the PNG, px (measured from an H, so every name sits on the same lines) */
const SQUEEZE = 0.50;     /* the names' width, as a share of the typeface's own at wdth 50 */
const SPACE = 0.20;       /* a word space, as a share of CAP (the typeface's own is too wide once the letters are this tight) */
const sleep = ms => new Promise(r => setTimeout(r, ms));
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'grw-'));
const ch = spawn(CHROME, ['--headless=new', '--remote-debugging-port=' + PORT, '--user-data-dir=' + prof, '--no-first-run', 'about:blank'], { stdio:'ignore' });
let ver = null;
for (let i = 0; i < 40 && !ver; i++){ await sleep(250); try { ver = await (await fetch('http://127.0.0.1:' + PORT + '/json/version')).json(); } catch {} }
if (!ver){ console.log('chrome did not start'); ch.kill(); process.exit(1); }
const t = await (await fetch('http://127.0.0.1:' + PORT + '/json/new?about:blank', { method:'PUT' })).json();
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => { ws.onopen = r; });
let id = 0; const wait = new Map();
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && wait.has(d.id)){ wait.get(d.id)(d); wait.delete(d.id); } };
const send = (method, params) => new Promise(res => { const i = ++id; wait.set(i, res); ws.send(JSON.stringify({ id:i, method, params:params || {} })); });
const ev = async expr => { const r = await send('Runtime.evaluate', { expression:expr, awaitPromise:true, returnByValue:true }); return r.result.result ? r.result.result.value : undefined; };
await send('Page.enable');
await send('Page.navigate', { url:'data:text/html,<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anybody:wdth,wght@50..150,400..900&display=block"><body style="margin:0;background:#000">' });
await sleep(1500);
const ok = await ev(`document.fonts.load('ultra-condensed 900 200px Anybody').then(() => document.fonts.ready).then(() => document.fonts.check('ultra-condensed 900 200px Anybody'))`);
if (!ok){ console.log('Anybody did not load'); ws.close(); ch.kill(); process.exit(1); }
/* the font size at which an H is CAP px tall, and where its top and foot fall */
const met = JSON.parse(await ev(`(() => { const c = document.createElement('canvas'), x = c.getContext('2d');
  x.font = '900 1000px Anybody'; x.fontStretch = 'ultra-condensed'; const m = x.measureText('H');
  return JSON.stringify({ asc:m.actualBoundingBoxAscent, desc:m.actualBoundingBoxDescent }); })()`));
const PX = Math.round(1000 * CAP / met.asc * 100) / 100, PAD = Math.round(CAP * 0.12);
const meta = { cap:CAP, pad:PAD, squeeze:SQUEEZE, space:SPACE, px:PX, words:{} };
for (const [k, w] of Object.entries(WORDS)){
  const r = JSON.parse(await ev(`(() => {
    const c = document.createElement('canvas'), x = c.getContext('2d'), px = ${PX}, parts = ${JSON.stringify(w)}.split(' ');
    const set = () => { x.font = '900 ' + px + 'px Anybody'; x.fontStretch = 'ultra-condensed'; x.textBaseline = 'alphabetic'; };
    set(); const ws = parts.map(p => x.measureText(p).width * ${SQUEEZE}), gap = ${SPACE * CAP};
    const W = Math.ceil(ws.reduce((a, b) => a + b, 0) + gap * (parts.length - 1) + ${PAD * 2});
    c.width = W; c.height = ${CAP + PAD * 2}; set();
    x.fillStyle = '#000'; x.fillRect(0, 0, c.width, c.height); x.fillStyle = '#fff';
    let at = ${PAD};
    parts.forEach((p, i) => { x.save(); x.translate(at, ${PAD + CAP}); x.scale(${SQUEEZE}, 1); x.fillText(p, 0, 0); x.restore(); at += ws[i] + gap; });
    return JSON.stringify({ w:c.width, h:c.height, url:c.toDataURL('image/png') });
  })()`));
  fs.writeFileSync(path.join(OUT, 'word-' + k + '.png'), Buffer.from(r.url.split(',')[1], 'base64'));
  meta.words[k] = { text:w, w:r.w, h:r.h };
  console.log('word', k, r.w + 'x' + r.h);
}
fs.writeFileSync(path.join(OUT, 'words.json'), JSON.stringify(meta, null, 1));
ws.close(); ch.kill();
