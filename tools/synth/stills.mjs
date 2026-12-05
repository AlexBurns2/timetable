/* Synthwave's still pictures (images/synth/*.webp): each scene's own frame, rendered by fx/synth.js in headless Chrome.

   The page is opened with sessionStorage synth.still = 1 (fx/synth.js's STILL mode: the page itself hidden, a fixed
   moment, no grain flicker, a larger drawing), and the canvas is captured as WebP by Chrome itself.
   localStorage gets only a look: the theme, light or dark, and the moderator flag a mod-only theme needs.
   No account, no timetable, nothing of anyone's.

   usage (Node 22 or later; the site served locally, e.g. python -m http.server 3000 from the repo root):
     node tools/synth/stills.mjs [--base http://localhost:3000] [--out images/synth] [--only drive,bay] [--suf -p,w]
                                 [--t 40] [--quality 70] [--chrome <path to chrome>] [--port 9333] [--gpu d3d11]
   Each scene gives one still for each kind of window, each drawn at its own shape (fx/synth.js ANCHORS: the stills are the
   framings, and the live picture is always a part of one of them, laid exactly as skins/synth.css lays the still, so the one
   fades into the other without a jump). The street's stills hold the car parked as for the window each is mostly seen in.
   They have no vignette (the stylesheet lays it on, as the live picture has it). Synthwave is dark only.
   Keep in step with fx/synth.js (FRAMES, ANCHORS) and skins/synth.css. */
import { spawn } from 'node:child_process';
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';

const HERE = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'));
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 && process.argv[i + 1] ? process.argv[i + 1] : d; };
const BASE = arg('base', 'http://localhost:3000').replace(/\/$/, '');
const OUT = path.resolve(arg('out', path.join(HERE, '..', '..', 'images', 'synth')));
const ONLY = arg('only', '') ? arg('only', '').split(',') : null;
const ONLY_SUF = arg('suf', '') ? arg('suf', '').split(',') : null;      /* e.g. --suf -u,w (w: the one with no suffix) */
const T = arg('t', '40'), Q = +arg('quality', '70'), PORT = +arg('port', '9333');
const GPU = arg('gpu', '');      /* --gpu d3d11 (Windows), metal, gl...: draw on the machine's own graphics card, much faster than the software one */
const CHROME = arg('chrome', process.env.CHROME || (process.platform === 'win32' ? 'C:/Program Files/Google/Chrome/Application/chrome.exe'
  : process.platform === 'darwin' ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'google-chrome'));
/* the scenes, and a page that shows each (fx/synth.js PAGE) */
const SCENES = [['drive', '/games.html'], ['bay', '/'], ['pyramid', '/calendar.html'], ['street', '/home.html'], ['shore-b', '/notes.html']];
const SIZES = [      /* the bay, the road, the pyramid, the shore (AN_STD): a phone, a tablet upright, about square, a tablet on its side, a computer, an ultrawide */
  { w:448, h:800, dpr:1.5, suf:'-p' }, { w:810, h:1000, dpr:1, suf:'-t' }, { w:1100, h:1000, dpr:1, suf:'-s' }, { w:1314, h:900, dpr:1, suf:'-m' },
  { w:2160, h:900, dpr:1, suf:'' }, { w:3240, h:900, dpr:1, suf:'-u' }];
const STREET = [     /* the street (AN_STREET; the car in each is parked as fx/synth.js's STREET_REP says) */
  { w:432, h:1080, dpr:1.5, suf:'-p' }, { w:750, h:1000, dpr:1, suf:'-t' }, { w:1200, h:1000, dpr:1, suf:'-m' },
  { w:1600, h:900, dpr:1, suf:'' }, { w:3240, h:900, dpr:1, suf:'-l' }, { w:3240, h:900, dpr:1, suf:'-u' }];

const sleep = ms => new Promise(r => setTimeout(r, ms));
fs.mkdirSync(OUT, { recursive:true });
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'synth-stills-'));
const ch = spawn(CHROME, ['--headless=new', '--remote-debugging-port=' + PORT, '--user-data-dir=' + prof, '--no-first-run', '--no-default-browser-check',
  '--hide-scrollbars', '--ignore-gpu-blocklist', '--disable-extensions'].concat(GPU ? ['--use-angle=' + GPU, '--enable-gpu'] : ['--enable-unsafe-swiftshader'], ['about:blank']), { stdio:'ignore' });
let ok = false;
for (let i = 0; i < 60 && !ok; i++){ await sleep(250); try { ok = !!(await (await fetch('http://127.0.0.1:' + PORT + '/json/version')).json()); } catch {} }
if (!ok){ console.error('Chrome did not start (' + CHROME + '); pass --chrome <path>'); ch.kill(); process.exit(1); }

async function tab(){
  const t = await (await fetch('http://127.0.0.1:' + PORT + '/json/new?about:blank', { method:'PUT' })).json();
  const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const wait = new Map();
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && wait.has(d.id)){ wait.get(d.id)(d); wait.delete(d.id); } };
  const send = (method, params) => new Promise(res => { const i = ++id; wait.set(i, res); ws.send(JSON.stringify({ id:i, method, params:params || {} })); });
  return { send, close: async () => { try { await fetch('http://127.0.0.1:' + PORT + '/json/close/' + t.id); } catch {} ws.close(); } };
}
const READY = 'new Promise(r => { const t0 = Date.now(); (function w(){ if (window.__synthReady || window.__synthErr || Date.now() - t0 > 120000) r({ ok:!!window.__synthReady, err:window.__synthErr || null }); else setTimeout(w, 250); })(); })';
let failed = 0;
for (const [name, url] of SCENES){
  if (ONLY && !ONLY.includes(name)) continue;
  for (const [mode, label] of [['dark', 'night']]) for (const s of (name === 'street' ? STREET : SIZES)){
    if (ONLY_SUF && !ONLY_SUF.includes(s.suf || 'w')) continue;
    const c = await tab();
    await c.send('Emulation.setDeviceMetricsOverride', { width:s.w, height:s.h, deviceScaleFactor:s.dpr, mobile:s.w < 700 });
    if (s.w < 700) await c.send('Emulation.setTouchEmulationEnabled', { enabled:true });
    await c.send('Page.enable'); await c.send('Runtime.enable'); await c.send('Network.enable');
    await c.send('Network.setCacheDisabled', { cacheDisabled:true }); await c.send('Network.setBypassServiceWorker', { bypass:true });
    const ls = { 'tt.skin':JSON.stringify('synth'), 'tt.mode':JSON.stringify(mode), 'tt.themes2_note':'1', 'msc.ismod':'1' };
    await c.send('Page.addScriptToEvaluateOnNewDocument', { source:'(() => { try { if (location.origin !== ' + JSON.stringify(new URL(BASE).origin) + ') return; ' +
      'const L = ' + JSON.stringify(ls) + '; for (const k in L) localStorage.setItem(k, L[k]); sessionStorage.setItem("synth.still", "1"); sessionStorage.setItem("synth.t", ' + JSON.stringify(T) + '); ' +
      'sessionStorage.setItem("synth.anchor", ' + JSON.stringify(s.suf) + '); } catch (e) {} })();' });
    await c.send('Page.navigate', { url:BASE + url });
    await sleep(1500);
    const r = await c.send('Runtime.evaluate', { expression:READY, awaitPromise:true, returnByValue:true });
    const v = r.result && r.result.result && r.result.result.value;
    const file = name + '-' + label + s.suf + '.webp';
    if (!v || !v.ok){ console.error(file, 'not drawn:', v && v.err); failed++; await c.close(); continue; }
    await sleep(1500);
    const shot = await c.send('Page.captureScreenshot', { format:'webp', quality:Q });
    if (shot.result && shot.result.data){ const b = Buffer.from(shot.result.data, 'base64'); fs.writeFileSync(path.join(OUT, file), b); console.log(file, Math.round(b.length / 1024) + ' KB'); }
    else { console.error(file, 'capture failed'); failed++; }
    await c.close();
  }
}
ch.kill();
await sleep(500); try { fs.rmSync(prof, { recursive:true, force:true }); } catch {}
process.exit(failed ? 1 : 0);
