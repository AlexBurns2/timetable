/* ═══════════════════════════════════════════════════════════════════
   fx.js — the moving backgrounds and the page transitions.

   Loaded by theme.js on every page (at once when arriving by a link, so
   the way in is seamless; otherwise in its own time). Nothing here is
   needed for the site to work: with it missing, or Animation off
   (Settings → Animation, html[data-fx="off"]), pages simply change, and
   a theme with a moving background shows one still frame of it.

   · Backgrounds: a theme with a scene (SCENES) gets a <canvas class="fx-bg">
     behind the page, drawn by /fx/<file>.js (loaded only for that theme).
     A scene is FX.scenes[skin] = { dpr, maxPx, fps, create(canvas, env, FX) }
     → { frame(t, dt, ptr), resize(w, h, scale), env(env), dispose() }.
     env = { page, dark, animate }. Time (FX.now) carries on across pages, so
     a background picks up where the last page left it. Frames stop while
     the tab is hidden and while a game is open; on battery or a phone they
     run at 30 a second; a slow device gets a smaller drawing.
   · Transitions: a click on a link to another page of the site plays the
     theme's way out (TR[skin].out), leaves a note (sessionStorage tt.nav)
     and goes; the next page starts under the same cover (TR[skin].cover)
     and plays the way in (TR[skin].in). Layers are .fx-layer children of
     <html>; their looks are in each theme's stylesheet.
   ═══════════════════════════════════════════════════════════════════ */
(() => {
"use strict";
if (window.FX) return;
const root = document.documentElement, TT = window.TT || {};
const cur = document.currentScript;
const V = (cur && (cur.src.match(/[?&]v=([\w.-]+)/) || [])[1]) || TT.ASSET_V || '';
const FX = window.FX = { scenes:{}, V };
const attr = n => root.getAttribute(n) || '';
const on = () => attr('data-fx') === 'on';
const skin = () => attr('data-skin') || 'plain';
const PG = attr('data-pg') || TT.PG || '';
const dark = () => root.style.colorScheme === 'dark';
const ready = fn => { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn, { once:true }); else fn(); };
FX.dark = dark; FX.page = PG;

/* ── the pointer, for anything that reacts to it ── */
const ptr = FX.ptr = { x:.5, y:.5, px:-9999, py:-9999, on:false, down:0 };
addEventListener('pointermove', e => { ptr.px = e.clientX; ptr.py = e.clientY; ptr.x = e.clientX / innerWidth; ptr.y = e.clientY / innerHeight; ptr.on = true; }, { passive:true });
addEventListener('pointerdown', e => { ptr.px = e.clientX; ptr.py = e.clientY; ptr.x = e.clientX / innerWidth; ptr.y = e.clientY / innerHeight; ptr.down = performance.now(); }, { passive:true });
root.addEventListener('mouseleave', () => { ptr.on = false; });

/* ── one clock for every page of a visit (seconds; starts again after two hours) ── */
let t0 = 0;
try { t0 = +sessionStorage.getItem('fx.t0') || 0; if (!t0 || Date.now() - t0 > 7200e3 || Date.now() < t0){ t0 = Date.now(); sessionStorage.setItem('fx.t0', String(t0)); } } catch { t0 = Date.now(); }
FX.now = () => (Date.now() - t0) / 1000;

/* ── a full-screen WebGL program (one fragment shader), for the scenes that are shaders ── */
FX.gl = function(canvas, frag, pre){
  const gl = canvas.getContext('webgl', { alpha:false, antialias:false, depth:false, stencil:false, powerPreference:'low-power' });
  if (!gl) return null;
  if (pre) pre(gl);                                    // e.g. switch an extension on before the shader is compiled
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) || 'shader'); return s; };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'));
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, frag));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog) || 'link');
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  gl.useProgram(prog);
  const U = {};
  return { gl, u: n => (n in U ? U[n] : (U[n] = gl.getUniformLocation(prog, n))),
    draw(){ gl.viewport(0, 0, canvas.width, canvas.height); gl.drawArrays(gl.TRIANGLES, 0, 3); },
    lose(){ const x = gl.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); } };
};

/* ═══════════════ backgrounds ═══════════════ */
const SCENES = { maximal:'maximal', y2k:'y2k', vapor:'vapor', scifi:'scifi', aero:'aero', eco:'eco', synth:'synth', acid:'acid' };       // theme → /fx/<file>.js
const BG = { id:'', canvas:null, scene:null, def:null, env:null, raf:0, last:0, q:1, slow:0, fps:60 };
const loaded = {};
let quiet = false, saving = false;
const coarse = (() => { try { return matchMedia('(pointer:coarse)').matches; } catch { return false; } })();
const envNow = () => ({ page:PG, dark:dark(), animate:on() });
const setFps = () => { BG.fps = (BG.def && BG.def.fps) || ((coarse || saving) ? 30 : 60); if (quiet) BG.fps = Math.min(BG.fps, 20); };
function loadScript(src){
  return new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.async = true; s.onload = ok; s.onerror = no; (document.head || root).appendChild(s); });
}
function sizeBg(force){
  const c = BG.canvas, def = BG.def; if (!c) return false;
  const w0 = c.clientWidth || innerWidth, h0 = c.clientHeight || innerHeight;
  let sc = Math.min(devicePixelRatio || 1, def.dpr || 1.5) * BG.q;
  const maxPx = def.maxPx || 2.2e6;
  if (w0 * h0 * sc * sc > maxPx) sc = Math.sqrt(maxPx / (w0 * h0));
  const w = Math.max(2, Math.round(w0 * sc)), h = Math.max(2, Math.round(h0 * sc));
  if (!force && c.width === w && c.height === h) return false;
  c.width = w; c.height = h;
  if (BG.scene && BG.scene.resize) BG.scene.resize(w, h, sc);
  return true;
}
function unmountBg(){
  if (BG.raf) cancelAnimationFrame(BG.raf);
  if (BG.scene && BG.scene.dispose) try { BG.scene.dispose(); } catch {}
  if (BG.canvas) BG.canvas.remove();
  BG.id = ''; BG.canvas = BG.scene = BG.def = null; BG.raf = 0; BG.last = 0;
  root.classList.remove('fx-live');
}
function mountBg(early){
  const want = (!root.classList.contains('zen') && SCENES[skin()]) ? skin() : '';
  if (want === BG.id){
    if (BG.scene){ BG.env = envNow(); if (BG.scene.env) BG.scene.env(BG.env); setFps(); kick(); }
    return;
  }
  unmountBg(); BG.id = want;
  if (!want) return;
  const file = SCENES[want];
  const make = () => {
    if (BG.id !== want || BG.scene) return;
    const def = FX.scenes[want]; if (!def) return;
    const c = document.createElement('canvas'); c.className = 'fx-bg'; c.setAttribute('aria-hidden', 'true');
    root.appendChild(c);
    BG.canvas = c; BG.def = def; BG.q = 1; BG.slow = 0; BG.env = envNow(); setFps();
    sizeBg(true);
    let scene = null;
    try { scene = def.create(c, BG.env, FX); } catch (e) { console.warn('fx scene:', e && e.message); }
    if (!scene){ c.remove(); BG.canvas = BG.def = null; return; }     // no WebGL, say: the stylesheet's still background stays
    BG.scene = scene;
    if (scene.resize) scene.resize(c.width, c.height, c.width / (c.clientWidth || innerWidth));
    if (early){
      try { scene.frame(FX.now(), 0, ptr); } catch {}           // drawn now, so the first paint already has it
      root.classList.add('fx-live');
    } else {
      /* arriving any other way, the page has already been painted with the stylesheet's still picture: the scene fades in over it */
      c.classList.add('fx-late'); setTimeout(() => { if (BG.canvas === c) root.classList.add('fx-live'); }, 460);
    }
    kick();
  };
  (loaded[file] || (loaded[file] = loadScript('/fx/' + file + '.js?v=' + V))).then(() => early ? make() : ready(make), () => {});
}
/* Arriving by a link, this script was written into the page as it loaded, so the scene's script can be
   too: it runs before the page is first painted, and the background carries straight on from the last
   page instead of dropping to the stylesheet's still picture for a moment (that drop was a flicker).
   Only for the themes whose way in shows the background while the page loads: the others put up an
   opaque cover, and their bigger shaders would only hold the cover up longer. */
const EARLY = { y2k:1, vapor:1, aero:1 };
function writeScene(){
  const want = (!root.classList.contains('zen') && SCENES[skin()]) ? skin() : '';
  try { const nt = performance.getEntriesByType('navigation')[0]; if (nt && nt.type === 'reload' && !(nav && root.classList.contains('fx-in'))) return false; } catch {}
  if (!want || !EARLY[want] || document.readyState !== 'loading' || !cur || cur.async || cur.defer) return false;
  const file = SCENES[want];
  loaded[file] = new Promise((ok, no) => {
    const hit = e => { const el = e.target; if (!el || el.tagName !== 'SCRIPT' || (el.src || '').indexOf('/fx/' + file + '.js') < 0) return false;
      document.removeEventListener('load', onLoad, true); document.removeEventListener('error', onErr, true); return true; };
    const onLoad = e => { if (hit(e)) ok(); }, onErr = e => { if (hit(e)) no(); };
    document.addEventListener('load', onLoad, true); document.addEventListener('error', onErr, true);
  });
  try { document.write('<script src="/fx/' + file + '.js?v=' + V + '"><\/script>'); } catch { delete loaded[file]; return false; }
  return true;
}
function frame(ts){
  BG.raf = 0;
  const sc = BG.scene; if (!sc) return;
  const animate = BG.env.animate && !document.hidden, gap = 1000 / BG.fps;
  if (!BG.last || ts - BG.last >= gap - 4){
    const dt = BG.last ? Math.min(.1, (ts - BG.last) / 1000) : 0;
    if (animate && BG.last){                         // a device that can't keep up gets a smaller drawing
      BG.slow = (ts - BG.last > gap * 1.8) ? BG.slow + 1 : Math.max(0, BG.slow - .3);
      if (BG.slow > 22 && BG.q > .45){ BG.q *= .8; BG.slow = 0; sizeBg(); }
    }
    BG.last = ts;
    try { sc.frame(FX.now(), dt, ptr); } catch (e) { console.warn('fx frame:', e && e.message); unmountBg(); return; }
  }
  if (animate) BG.raf = requestAnimationFrame(frame); else BG.last = 0;
}
function kick(){ if (!BG.raf && BG.scene) BG.raf = requestAnimationFrame(frame); }
FX.refresh = () => mountBg();

addEventListener('tt:look', () => mountBg());
let rz = 0;
addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (sizeBg()) kick(); else if (BG.scene && !BG.env.animate) kick(); }, 140); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) kick(); });
/* a game or a subject open (games.js TTBackOn): the background keeps moving, but at twenty frames a second, so the game has most of the machine.
   (It used to stop altogether, which looked like a fault.) */
setInterval(() => {
  const q = typeof window.TTBackOn === 'function' && !!window.TTBackOn();
  if (q !== quiet){ quiet = q; root.classList.toggle('fx-quiet', q); mountBg(); }
}, 700);
if (navigator.getBattery) navigator.getBattery().then(b => {
  const up = () => { saving = !b.charging; setFps(); };
  b.addEventListener('chargingchange', up); up();
}).catch(() => {});

/* ═══════════════ transitions ═══════════════ */
const NAMES = { home:'Home', timetable:'Timetable', calendar:'Calendar', free:'Free periods', revision:'Revision', resources:'Resources',
                games:'Games', finder:'Finder', mahjong:'Mahjong', notes:'Notes', hkmahjong:'Mahjong' };
FX.NAMES = NAMES;
const pageOf = url => { try { let f = new URL(url, location.href).pathname.split('/').pop().replace(/\.html$/, ''); if (!f || f === 'index') f = 'timetable'; if (f === 'poll') f = 'home'; return f; } catch { return ''; } };
const layer = (cls, html) => { const d = document.createElement('div'); d.className = 'fx-layer ' + (cls || ''); d.setAttribute('aria-hidden', 'true'); if (html) d.innerHTML = html; root.appendChild(d); return d; };
const clearLayers = () => { root.querySelectorAll('.fx-layer').forEach(n => n.remove()); root.classList.remove('fx-in', 'fx-out', 'fx-enter'); };
const after = (ms, fn) => setTimeout(fn, ms);
const ease = { io: p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2, out: p => 1 - Math.pow(1 - p, 3), in: p => p * p * p };
function run(ms, draw, done){
  const s = performance.now();
  (function step(now){ const p = Math.min(1, Math.max(0, (now - s) / ms)); draw(p); if (p < 1) requestAnimationFrame(step); else if (done) done(); })(s);
}
function canvasLayer(cls, scale){
  const L = layer(cls), c = document.createElement('canvas'), w = innerWidth, h = innerHeight;
  const sc = scale || Math.min(devicePixelRatio || 1, 1.5);
  c.width = Math.max(2, Math.round(w * sc)); c.height = Math.max(2, Math.round(h * sc));
  c.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%';
  L.appendChild(c);
  const x = c.getContext('2d'); x.setTransform(sc, 0, 0, sc, 0, 0);
  return { L, c, x, w, h };
}
/* a small seeded random, so the page left and the page reached draw the same cover */
const rnd = seed => { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; };

/* Only a theme listed here changes page with a transition. Plain, Classic, a custom
     theme and the originals change at once, as they always did. */
const TR = {};
const fade = (o, i) => ({ outMs:o, inMs:i, out(n, done){ root.classList.add('fx-out'); after(o, done); }, in(n, done){ after(i, done); } });
TR.glass = fade(120, 260);                       // the page's contents fade; the clouds behind stay exactly where they were (theme.js keeps them)
TR.editorial = fade(90, 180);
TR.coquette = fade(120, 300);
TR.bauhaus = fade(100, 420);                     // only the contents fade; the tile column stays put (bauhaus.css)
TR.destijl = fade(100, 420);                     // the same: nothing moves (destijl.css)
TR.dorfic = fade(110, 420);                      // the page lands with a small bounce (dorfic.css)
TR.eco = fade(120, 460);                         // the page clears like a misted window (eco.css)
TR.xp = fade(80, 160);                           // nothing fades (xp.css): the new page's window opens from what was clicked (xp.js)
TR.decon = fade(80, 160);
TR.surreal = fade(160, 380);                     // only the page goes soft and comes back; the place behind it never moves (surreal.css)                        // a short cross-fade (decon.css)
TR.apple = fade(80, 160);
TR.studio = fade(80, 160);                       // a short cross-fade, nothing else                    // quiet: no movement, barely there
TR.terminal = fade(60, 360);                     // the screen clears, then the page is printed from the top (terminal.css)
TR.brutal = fade(120, 470);                      // the blocks are pressed flat; the next page's are stamped down in turn (brutal.css)
TR.blueprint = fade(120, 440);                   // the sheet is plotted again, left to right (blueprint.css)
TR.synth = fade(130, 420);                       // the page sets a few pixels like the sun; the next one rises into place out of a warm haze (synth.css). Only the page moves; the 3D scene behind is its own
TR.acid = fade(110, 300);                        // the page fades out and back; the field and the object behind it stay put (acid.css)
/* Vectorheart: the page rides its margins' bars: up and out along them, and the next one comes up from below along its own
   (vector.css --vh-ux/--vh-uy, the way up the left side's bars, each page's own). It goes and comes in its parts (the head,
   each panel, each tile), the ones furthest along the bars first, so the angle shows in the order as well as in the travel
   (the owner: "so it clearly looks like its coming in at an angle"). Each part is solid for nearly all of its way; a hard
   ease-out, never past its place. The margins' pictures do not move: with a view transition the next page's is let in
   along its own bars, behind a clean front square to them (vhReveal); without one it is simply there. The way in is the
   page's own parts moving (vhEnter, below). The way out, with a view transition (Chromium; theme.js opts in), is the browser's pictures of the old page's
   parts (vhReveal, by the pagereveal below); without one, vector.css slides the column out whole (fx-out). Reduce
   motion: a plain cross-fade. */
const vhDir = () => { const cs = getComputedStyle(root), x = parseFloat(cs.getPropertyValue('--vh-ux')), y = parseFloat(cs.getPropertyValue('--vh-uy'));
  return isFinite(x) && isFinite(y) && (x || y) ? [x, y] : [.707, -.707]; };
const vhCalm = () => { try { return attr('data-motion') === 'reduced' || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch { return false; } };
TR.vector = {
  outMs:200, inMs:600,
  out(n, done){ if (vtArmed()){ n.vt = 1; done(); return; } root.classList.add('fx-out'); after(vhCalm() ? 120 : 190, done); },
  in(n, done){ const w = document.querySelector('.wrap'); if (w && !vhCalm()) try { vhEnter(w, vhDir(), vhNow(), 0); } catch {}
    after(vhCalm() ? 230 : 560, done); }
};

/* Maximalism: bands of type slide in from alternate sides, carrying the name of the page ahead, and on through */
TR.maximal = {
  outMs:560, inMs:560,
  build(name, cls){
    const cols = ['ink', 'pink', 'cream', 'yellow', 'blue', 'ink'], word = (name || 'MSC Unofficial').toUpperCase();
    return layer('mx-bands ' + (cls || ''), cols.map((c, i) => '<i class="mx-' + c + '" style="--i:' + i + '"><b>' + (word + ' ✳ ').repeat(7) + '</b></i>').join(''));
  },
  out(n, done){ const L = this.build(NAMES[n.to], ''); void L.offsetWidth; L.classList.add('in'); after(540, done); },
  cover(n){ this.build(NAMES[PG], 'in now'); },
  in(n, done){ const L = root.querySelector('.mx-bands'); if (!L) return done(); L.classList.remove('now'); void L.offsetWidth; L.classList.add('go'); after(540, done); }
};

/* Skeuomorphism: what is on the desk is picked up; the next page's things are set down in turn (skeuo.css). Nothing covers the screen. */
TR.skeuo = fade(300, 540);

/* Notebook: a fresh sheet is laid over the page; the next page is written on it */
TR.paper = {
  outMs:380, inMs:380,
  out(n, done){ if (vtArmed()){ n.vt = 1; done(); ppPrep(); return; }      /* (with a view transition the page itself turns over: ppTurn, below) */
    const L = layer('pp-sheet', '<i></i>'); void L.offsetWidth; L.classList.add('in'); after(360, done); },
  cover(){ layer('pp-sheet in now', '<i></i>'); },
  in(n, done){ const L = root.querySelector('.pp-sheet'); if (L) L.classList.add('go'); after(360, done); }
};
/* Notebook, where the browser has view transitions across pages (Chromium, Safari 18.2+; theme.js opts in): the page being left
   turns over like a page in a book (the owner: "actually bend like a book page, not roll"). The sheet is the page's own column,
   not the window (the owner: "relative to the content not to the page"): it is hinged at the column's left edge, the spine, the
   side the timetable's red margin is on and the way a page goes over as you read on, and on a wide screen the margins either
   side lie still. Its free edge lifts first and the sheet bends in one wide curve as it swings up towards the spine, the page
   on it leaning and narrowing, the shade deepening where it turns from the light. It is seen from straight above the spine, so
   as it comes upright it is edge on: it closes to the spine's line and is gone, the next page lying underneath, where its soft
   shadow draws back to the spine. (Its free edge never passes upright, so its back is never seen and nothing crosses the spine.)
   The browser's picture of a page is one flat image, and one flat plane turning reads as card, not paper. So as the page is left
   (pageswap) the sheet is copied into narrow upright strips side by side (ppStrips), each a picture of its own (pp-s0, pp-s1 ...),
   and on the next page each strip is turned a little further than the one before it (ppTurn): together they bend. A strip is
   flat, so one shade each would step from strip to strip; each has a ramp of shade over it as well (ppTurn's pp-ramps), from the
   shade at its spine side to the shade at its far side, so the shading runs smoothly across the sheet. Only transforms, filters
   and opacity change, so the browser runs it while the next page loads. Reduce motion, going back, or no strips: the browser's
   short cross-fade. (paper.css: the strips, the ramps, the shadow.) */
const PP_MS = 720;
const ppCalm = () => { try { return attr('data-motion') === 'reduced' || matchMedia('(prefers-reduced-motion: reduce)').matches; } catch { return false; } };
function ppStrips(){
  const b = document.body; if (!b) return null;
  const src = [...b.getElementsByTagName('*')]; if (src.length > 6000) return null;      /* (a very long page: copying it would hold up the change) */
  /* the sheet: from X0 to X1, the page's column (.wrap) and 8 px either side. Where that leaves under 48 px of margin (a laptop, a
     phone, a page with no column) the sheet runs to the window's edge instead, so no sliver is left lying beside it */
  const W = root.clientWidth || innerWidth, H = root.clientHeight || innerHeight;
  let X0 = 0, X1 = W;
  try { const r = document.querySelector('.wrap').getBoundingClientRect();
    if (r.width > 240){ const a = Math.floor(r.left) - 8, z = Math.ceil(r.right) + 8; if (a >= 48 && a < W - 240) X0 = a; if (W - z >= 48 && z > X0 + 240) X1 = z; } } catch {}
  /* n strips across it, w wide (each copy costs a few ms of layout, so not too many); each but the first also reaches f px back over
     the one before it, fading in across that (paper.css), so the turn blends from strip to strip instead of stepping */
  const L = X1 - X0, n = Math.max(6, Math.min(12, Math.round(L / 110))), w = Math.ceil(L / n), f = Math.round(Math.min(18, w * .15));      /* (wider, the two strips' copies of what is under it part and show double as they turn) */
  /* one copy of the page, made ready: no scripts or styles (the page's own still apply), frames and media as empty boxes of their
     size (a copy would load them again); what a copy loses (scroll positions inside the page, canvases' pictures) is put back below */
  const tpl = b.cloneNode(true), cp = [...tpl.getElementsByTagName('*')], keep = [];
  for (let i = 0; i < src.length; i++){
    const el = src[i], c = cp[i], t = el.tagName;
    if (t === 'SCRIPT' || t === 'STYLE' || t === 'LINK' || t === 'TEMPLATE' || t === 'NOSCRIPT'){ c.remove(); continue; }
    if (t === 'IFRAME' || t === 'OBJECT' || t === 'EMBED' || t === 'VIDEO' || t === 'AUDIO'){
      const r = el.getBoundingClientRect(), cs = getComputedStyle(el), ph = document.createElement('span');
      ph.style.cssText = 'display:' + (cs.display === 'inline' ? 'inline-block' : cs.display) + ';box-sizing:border-box;width:' + r.width + 'px;height:' + r.height + 'px;margin:' + cs.margin +
        ';position:' + cs.position + ';left:' + cs.left + ';top:' + cs.top + ';right:' + cs.right + ';bottom:' + cs.bottom + ';float:' + cs.cssFloat + ';vertical-align:' + cs.verticalAlign + ';background:var(--panel-2)';
      c.replaceWith(ph); continue;
    }
    if (t === 'CANVAS' || el.scrollTop || el.scrollLeft){ c.setAttribute('data-ppk', keep.length); keep.push(el); }
  }
  tpl.style.background = 'none';      /* (the page's background is laid under it, fixed to the window as the page's own is) */
  const hs = getComputedStyle(root), bs = getComputedStyle(b), bg = hs.backgroundImage !== 'none' || hs.backgroundColor !== 'rgba(0, 0, 0, 0)' ? hs : bs;
  const host = document.createElement('div'); host.className = 'pp-strips'; host.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < n; i++){
    const x = X0 + (i ? i * w - f : 0), sw = Math.min(X1, X0 + (i + 1) * w + 2) - x;      /* (and 2 px past its end, so no seam opens) */
    const s = document.createElement('div'), cb = document.createElement('div'), icb = document.createElement('div'), c = i < n - 1 ? tpl.cloneNode(true) : tpl;
    s.className = 'pp-strip'; s.style.cssText = 'left:' + x + 'px;width:' + sw + 'px;height:' + H + 'px;view-transition-name:pp-s' + i + ';view-transition-class:pp-s';
    /* the window (what the page's fixed things and background are placed in), then the page's own frame, scrolled as it was */
    cb.className = 'pp-cb'; cb.style.cssText = 'left:' + (-x) + 'px;width:' + W + 'px;height:' + H + 'px';
    ['backgroundColor', 'backgroundImage', 'backgroundSize', 'backgroundPosition', 'backgroundRepeat'].forEach(k => { cb.style[k] = bg[k]; });
    icb.className = 'pp-icb'; icb.style.cssText = 'left:' + (-scrollX) + 'px;top:' + (-scrollY) + 'px;width:' + W + 'px;height:' + H + 'px';
    icb.appendChild(c); cb.appendChild(icb); s.appendChild(cb); host.appendChild(s);
  }
  root.appendChild(host);
  host.querySelectorAll('[data-ppk]').forEach(c => {
    const el = keep[+c.getAttribute('data-ppk')]; if (!el) return;
    if (el.scrollTop || el.scrollLeft){ c.scrollTop = el.scrollTop; c.scrollLeft = el.scrollLeft; }
    if (el.tagName === 'CANVAS' && el.width && el.height) try { c.getContext('2d').drawImage(el, 0, 0); } catch {}
  });
  return { host, n, w, f, W, H, x0:X0, L };
}
/* The copies are made as the page is left (TR.paper.out: the next page is already on its way, so the work is done while it
   comes), unseen until the browser takes its pictures (pageswap); a page left some other way makes them then. Still here a few
   seconds later (the change didn't happen), they are taken away. */
let ppKit = null;
function ppPrep(){
  if (ppKit || skin() !== 'paper' || !on() || ppCalm()) return;
  try { ppKit = ppStrips(); } catch { ppKit = null; }
  const k = ppKit; if (k) setTimeout(() => { if (ppKit === k){ k.host.remove(); ppKit = null; } }, 6000);
}
addEventListener('pageswap', e => {
  try {
    const ty = e.activation && e.activation.navigationType;
    if (skin() !== 'paper' || !e.viewTransition || !on() || ppCalm() || ty === 'traverse' || ty === 'reload'){ if (ppKit){ ppKit.host.remove(); ppKit = null; } return; }      /* (going back: no page to turn) */
    const k = ppKit || ppStrips(); ppKit = null; if (!k) return;
    k.host.style.opacity = '1';
    sessionStorage.setItem('msc.ppturn', JSON.stringify({ t:Date.now(), n:k.n, w:k.w, f:k.f, W:k.W, H:k.H, x0:k.x0, L:k.L }));
    addEventListener('pageshow', () => k.host.remove(), { once:true });      // (back here from the cache)
  } catch {}
});
/* a strip's box on the sheet (px from the spine): where it starts and ends as laid side by side (a, z), and the box itself (from, to),
   which reaches back over the strip before it and a touch past its own end (ppStrips) */
const ppBox = (k, i) => { const a = i * k.w, z = Math.min(k.L, (i + 1) * k.w); return { a, z, from:i ? a - k.f : 0, to:Math.min(k.L, (i + 1) * k.w + 2) }; };
function ppTurn(vt){
  let k = null; try { k = JSON.parse(sessionStorage.getItem('msc.ppturn') || 'null'); sessionStorage.removeItem('msc.ppturn'); } catch {}
  let back = false; try { back = navigation.activation.navigationType === 'traverse'; } catch {}
  if (k){ k.n = Math.round(+k.n); k.w = +k.w; k.f = +k.f || 0; k.H = +k.H; k.x0 = +k.x0 || 0; k.L = +k.L || +k.W; if (!(k.n >= 1 && k.n <= 16 && k.w > 0 && k.L > 0 && k.H > 0)) k = null; }
  const turn = !!k && Date.now() - k.t < 10000 && !back && !ppCalm(), cls = turn ? 'pp-vt' : 'pp-vt-calm';
  root.classList.add(cls);
  const L = turn ? layer('pp-shade', '<i></i>') : null;      /* (the sheet's shadow on this page: as wide as the sheet, from the spine) */
  /* and one empty box a strip, the strip's size and under its name: with it each strip's group has a second picture, clear, over
     the strip's own, and paper.css paints the ramp of shade on that (ppRun sets how strong) */
  const G = turn ? layer('pp-ramps') : null;
  if (L){
    L.style.cssText += ';left:' + k.x0 + 'px;right:auto;width:' + k.L + 'px;view-transition-name:pp-shade'; root.style.setProperty('--pp-f', k.f + 'px');
    for (let i = 0; i < k.n; i++){ const bx = ppBox(k, i), d = document.createElement('i');
      d.style.cssText = 'position:absolute;top:0;left:' + (k.x0 + bx.from) + 'px;width:' + (bx.to - bx.from) + 'px;height:' + k.H + 'px;view-transition-name:pp-s' + i + ';view-transition-class:pp-s'; G.appendChild(d); }
  }
  vt.ready.then(() => { if (turn) try { ppRun(k); } catch { try { vt.skipTransition(); } catch {} } }, () => {});
  vt.finished.finally(() => { if (L) L.remove(); if (G) G.remove(); root.classList.remove(cls); root.style.removeProperty('--pp-f'); });
}
function ppRun(k){
  const n = k.n, H = k.H, x0 = k.x0, L = k.L, cy = H / 2, D = 4 * L, R = Math.PI / 180, K = 36;
  const sm = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
  /* at a time t (0 to 1), in degrees: the sheet's angle at the spine, and its angle at the free edge. The edge goes first (eased
     off the page, then quickly up) and the sheet between them is one even arc; the edge then waits just short of upright while
     the spine comes up to it, so the sheet straightens as it closes and its edge sweeps to the spine evenly. The edge is never
     past upright: the sheet's face is all that is ever seen, and at t = 1 it is edge on to the eye, which is straight above
     the spine (the perspective's origin), so it ends at nothing with no fade */
  const spine = t => 90 * Math.pow(t, 1.6), edge = t => 90 * (1 - Math.pow(1 - t, 3)) * sm(t / .12);
  /* the light comes from above, a little from the right: the sheet darkens as it turns away from it, smoothly down to .84 as it
     comes upright (no floor it could hit part way across the sheet, which would show as a line) */
  const lit = th => .84 + .16 * Math.pow(Math.max(0, ((Math.cos(th) - .45 * Math.sin(th)) / 1.0966 + .4104) / 1.3223), 1.5);
  const sheet = [...Array(n)].map(() => []), ramp = [...Array(n)].map(() => []), shade = [];
  for (let j = 0; j <= K; j++){
    const t = j / K, a = spine(t) * R, c = Math.max(0, edge(t) * R - a);
    let x = 0, z = 0, far = 0, top = 0;
    for (let i = 0; i < n; i++){
      const bx = ppBox(k, i), ws = bx.z - bx.a, th0 = a + c * bx.a / L, th1 = a + c * bx.z / L, th = (th0 + th1) / 2;
      /* the strip's shade: the sheet's own at each of its two sides, the line between them carried on to the ends of its box. All
         of it gets the lighter end's (a filter); the ramp, clear at that end and black at the other, takes it down to the darker */
      const g = (lit(th1) - lit(th0)) / ws, b0 = lit(th0) - g * (bx.a - bx.from), b1 = lit(th1) + g * (bx.to - bx.z);
      sheet[i].push({ offset:t, transform:'translate(' + x0 + 'px,' + cy + 'px) perspective(' + D + 'px) translate3d(' + x.toFixed(1) + 'px,' + (-cy) + 'px,' + z.toFixed(1) + 'px) rotateY(' + (-th / R).toFixed(2) + 'deg)' + (i ? ' translateX(' + (-k.f) + 'px)' : ''),
        filter:'brightness(' + b0.toFixed(4) + ')' });
      ramp[i].push({ offset:t, opacity:Math.max(0, 1 - b1 / b0).toFixed(4) });
      x += ws * Math.cos(th); z += ws * Math.sin(th);
      far = Math.max(far, x * D / (D - z)); top = Math.max(top, z);
    }
    /* the shadow reaches a little past the sheet, further and fainter the higher the sheet is, and goes with it */
    const reach = far + L * (.04 + .1 * Math.min(1, top / L));
    shade.push({ offset:t, transform:'translateX(' + x0 + 'px) scaleX(' + Math.min(1.5, reach / L).toFixed(4) + ')', opacity:((1 - .45 * Math.min(1, top / L)) * (1 - sm((t - .72) / .28))).toFixed(3) });
  }
  const o = { duration:PP_MS, easing:'linear', fill:'both' }, pe = s => Object.assign({ pseudoElement:'::view-transition-' + s }, o);
  for (let i = 0; i < n; i++){ root.animate(sheet[i], pe('group(pp-s' + i + ')')); root.animate(ramp[i], pe('new(pp-s' + i + ')')); }
  root.animate(shade, pe('group(pp-shade)'));
}

/* Y2K Futurism: the page fades; on the next one a wave of liquid chrome crosses the screen once, on a
   slant, and the page is left behind it (y2k.css clips the page to a line inside the wave's solid part,
   so the edge never shows). The wave is drawn once, as an SVG whose bands follow its curved front the way
   reflections run along a rounded surface, and its back fades out, so it reads as a body of metal rather
   than a column. It goes up under the cover, before the page is first shown, so it is ready to move; after
   that only its position and, at the end, its opacity change, and the browser does both off the main
   thread, so a page busy loading can't make it stutter. */
function ykWave(dk){
  const F = d => 'M' + (392 - d) + ' 0C' + (452 - d) + ' 260 ' + (418 - d) + ' 520 ' + (446 - d) + ' 760S' + (404 - d) + ' 1180 ' + (420 - d) + ' 1400';
  const bands = dk ? [[0, '#e3ecf7', 6], [10, '#06080c', 12], [28, '#8597ac', 22], [56, '#0f141b', 26], [92, '#a9bacd', 34], [140, '#19202a', 44], [200, '#55647a', 64], [270, '#0e1319', 80]]
                   : [[0, '#ffffff', 6], [10, '#6f7d8d', 12], [28, '#f7fafd', 22], [56, '#a3afbd', 26], [92, '#ffffff', 34], [140, '#b9c4d0', 44], [200, '#f1f5f9', 64], [270, '#c9d3de', 80]];
  let h = '<svg viewBox="0 0 480 1400" preserveAspectRatio="none" aria-hidden="true"><defs>' +
    '<linearGradient id="yk-m" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="480" y2="0"><stop offset=".3" stop-color="#fff" stop-opacity="0"/><stop offset=".64" stop-color="#fff"/></linearGradient>' +
    '<mask id="yk-k" maskUnits="userSpaceOnUse" x="-40" y="0" width="560" height="1400"><rect x="-40" y="0" width="560" height="1400" fill="url(#yk-m)"/></mask>' +
    '<clipPath id="yk-c"><path d="' + F(0) + 'L0 1400L0 0Z"/></clipPath></defs><g mask="url(#yk-k)">' +
    '<path d="' + F(-6) + '" fill="none" stroke="' + (dk ? '#9fc0e6' : '#ffffff') + '" stroke-width="18" stroke-opacity=".32"/>' +
    '<g clip-path="url(#yk-c)"><rect width="480" height="1400" fill="' + (dk ? '#232b36' : '#dde4ec') + '"/>';
  bands.slice().reverse().forEach(b => [[1.7, .2], [1, .5], [.5, 1]].forEach(k => {
    h += '<path d="' + F(b[0]) + '" fill="none" stroke="' + b[1] + '" stroke-width="' + (b[2] * k[0]).toFixed(1) + '" stroke-opacity="' + k[1] + '"/>'; }));
  return h + '</g><path d="' + F(0) + '" fill="none" stroke="' + (dk ? 'rgba(200,220,245,.55)' : 'rgba(60,80,110,.5)') + '" stroke-width="1.4"/></g></svg>';
}
const ykLayer = () => root.querySelector('.yk-wave') || layer('yk-wave', '<i><b>' + ykWave(dark()) + '</b></i>');
/* Where the browser can (Chromium): a view transition. Nothing happens on the page being left; the browser
   keeps it on screen, and on the next page the wave and the wipe run over it (pagereveal, below; y2k.css). */
const vtArmed = () => !!document.getElementById('tt-vt');
TR.y2k = {
  outMs:130, inMs:540,
  out(n, done){ if (vtArmed()){ n.vt = 1; done(); return; } root.classList.add('fx-out'); after(120, done); },
  cover(){ ykLayer(); },
  in(n, done){ const L = ykLayer(); void L.offsetWidth; L.classList.add('go'); after(540, done); }
};
/* Art Deco: two halves of a fan rise to meet; on the next page they fold away from the middle */
function fan(k, p){
  const { x, w, h } = k; x.clearRect(0, 0, w, h); if (p <= 0) return;
  const cx = w / 2, cy = h + 8, R = Math.hypot(w / 2, h) + 60, N = 9, Q = Math.PI / 2, dk = dark();
  const gold = dk ? '#d4af37' : '#a8842c', A = dk ? '#0d0f12' : '#f6efde', B = dk ? '#15191f' : '#ebe0c6';
  const sweep = p * Q;
  for (const side of [1, -1]){
    for (let i = 0; i < N; i++){
      const a0 = i * Q / N, a1 = Math.min(sweep, (i + 1) * Q / N + .002); if (a1 <= a0) break;
      x.beginPath(); x.moveTo(cx, cy);
      if (side === 1) x.arc(cx, cy, R, -a0, -a1, true); else x.arc(cx, cy, R, Math.PI + a0, Math.PI + a1, false);
      x.closePath(); x.fillStyle = i % 2 ? A : B; x.fill();
      x.strokeStyle = gold; x.lineWidth = 1.5; x.stroke();
    }
    x.strokeStyle = gold;
    [[.2, 1], [.215, 1], [.42, 2.5], [.44, 1], [.66, 1], [.675, 1], [.69, 2.5], [.9, 1]].forEach(f => {
      x.lineWidth = f[1]; x.beginPath();
      if (side === 1) x.arc(cx, cy, R * f[0], 0, -sweep, true); else x.arc(cx, cy, R * f[0], Math.PI, Math.PI + sweep, false);
      x.stroke();
    });
  }
}
TR.deco = {
  outMs:440, inMs:540,
  out(n, done){ const k = canvasLayer('dc-fan'); run(420, p => fan(k, ease.io(p)), done); },
  cover(){ const k = canvasLayer('dc-fan'); this.k = k; fan(k, 1); },
  in(n, done){ const k = this.k || canvasLayer('dc-fan'); run(520, p => fan(k, 1 - ease.io(p)), done); }
};

/* Swiss: the page is replaced, square by square, with a composition on the grid; the squares
   take a new arrangement, then leave in order */
TR.swiss = {
  outMs:420, inMs:520,
  build(seed, cls){
    const cols = innerWidth >= innerHeight ? 6 : 3, size = Math.ceil(innerWidth / cols), rows = Math.ceil(innerHeight / size), r = rnd(seed);
    const n = cols * rows, pick = () => Math.floor(r() * n), red = pick(), blacks = new Set([pick(), pick(), pick(), pick()]);
    let html = '';
    for (let y = 0; y < rows; y++) for (let c = 0; c < cols; c++){ const i = y * cols + c;
      html += '<i class="' + (i === red ? 'r' : blacks.has(i) ? 'k' : '') + '" style="left:' + c * size + 'px;top:' + y * size + 'px;width:' + (size + 1) + 'px;height:' + (size + 1) + 'px;--d:' + (c + y) + ';--e:' + (c * 2 + (c % 2 ? rows - y : y)) + '"></i>'; }
    const L = layer('sw-blocks ' + (cls || ''), html); L.style.setProperty('--n', cols + rows);
    return L;
  },
  out(n, done){ const L = this.build(n.seed, ''); void L.offsetWidth; L.classList.add('in'); after(400, done); },
  cover(n){ this.build(n.seed, 'in now'); },
  in(n, done){
    const L = root.querySelector('.sw-blocks'); if (!L) return done();
    const cells = [...L.children], r = rnd((n.seed || 7) * 31 + 5);
    cells.forEach(c => { c.className = ''; });                     // the new arrangement
    [0, 1, 2, 3].forEach(() => { cells[Math.floor(r() * cells.length)].className = 'k'; });
    cells[Math.floor(r() * cells.length)].className = 'r';
    after(110, () => { L.classList.remove('now'); L.classList.add('go'); });
    after(500, done);
  }
};

/* Vaporwave: the tape loses tracking. It is the page itself that distorts, not a cover laid over it: an SVG filter
   shifts the page's own pixels sideways in bands (a small picture of grey bands is the displacement map; a new one each
   step) and pulls its red apart from its green and blue. It worsens until the picture is gone; the next page arrives
   torn the same way and settles. Over it: scanlines, a tracking bar rolling up the screen, and the deck's PLAY mark.
   Where SVG filters on a page are unreliable (Safari), the page jitters and its colour runs instead (vapor.css). */
const VP_SVG = !!window.chrome || /Firefox\//.test(navigator.userAgent);
const vpMap = (bands, amp) => {                      /* grey = no shift; a band's red says how far it is pushed */
  const c = document.createElement('canvas'); c.width = 4; c.height = 96;
  const x = c.getContext('2d'), put = (y, h, v) => { x.fillStyle = 'rgb(' + Math.max(0, Math.min(255, Math.round(128 + v*127))) + ',128,128)'; x.fillRect(0, y, 4, h); };
  put(0, 96, 0);
  for (let y = 0; y < 96; y += 2) put(y, 2, (Math.random() - .5)*.06*amp);
  for (let i = 0; i < bands; i++) put(Math.floor(Math.random()*92), 1 + Math.floor(Math.random()*Math.random()*12), (Math.random() < .5 ? -1 : 1)*(.25 + Math.random()*.75)*amp);
  return c.toDataURL('image/png');
};
function vpStart(osd){
  const L = layer('vp-vhs', '<i></i><b></b><em>&#9654; ' + osd + '</em>');
  if (VP_SVG){
    const d = layer('vp-defs', '<svg width="0" height="0" aria-hidden="true"><filter id="vp-tear" x="-10%" y="-2%" width="120%" height="104%" primitiveUnits="objectBoundingBox" color-interpolation-filters="sRGB">' +
      '<feImage x="0" y="0" width="1" height="1" preserveAspectRatio="none" result="m"/>' +
      '<feDisplacementMap in="SourceGraphic" in2="m" scale="0" xChannelSelector="R" yChannelSelector="G" result="d"/>' +
      '<feColorMatrix in="d" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="r"/><feOffset in="r" dx="0" dy="0" result="r2"/>' +
      '<feColorMatrix in="d" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 1 0" result="g"/><feOffset in="g" dx="0" dy="0" result="g2"/>' +
      '<feBlend in="r2" in2="g2" mode="screen"/></filter></svg>');
    L.img = d.querySelector('feImage'); L.dis = d.querySelector('feDisplacementMap'); L.off = d.querySelectorAll('feOffset');
  }
  /* one step of the fault: k 0..1 how bad it is */
  L.set = k => {
    root.style.setProperty('--vp-o', String(Math.max(0, 1 - Math.max(0, k - .55)*2.1)));
    if (!L.img) return;
    L.img.setAttribute('href', vpMap(3 + Math.round(k*9), .35 + k*.65));
    L.dis.setAttribute('scale', (.004 + k*k*.2).toFixed(4));
    L.off[0].setAttribute('dx', (.0012 + k*.011).toFixed(4)); L.off[1].setAttribute('dx', (-.0012 - k*.011).toFixed(4));
  };
  root.classList.add(VP_SVG ? 'vp-tear' : 'vp-jit');
  const w = document.querySelector('.wrap'); if (VP_SVG && w) w.style.filter = 'url(#vp-tear)';      /* set here, in the page, so the reference is to this document */
  return L;
}
const vpEnd = () => { root.classList.remove('vp-tear', 'vp-jit'); root.style.removeProperty('--vp-o'); const w = document.querySelector('.wrap'); if (w) w.style.filter = ''; };
TR.vapor = {
  outMs:340, inMs:400,
  out(n, done){
    const L = vpStart('PLAY'), K = [.08, .16, .28, .42, .6, .8, 1];
    K.forEach((k, i) => after(i*45, () => L.set(k)));
    void L.offsetWidth; L.classList.add('roll');
    after(325, done);
  },
  cover(){ root.style.setProperty('--vp-o', '0'); const L = layer('vp-vhs hold', '<i></i><b></b><em>&#9654; PLAY</em>'); this.hold = L; },
  in(n, done){
    if (this.hold) this.hold.remove();
    const L = vpStart('PLAY'), K = [1, .78, .58, .4, .26, .15, .07];
    L.set(1);
    K.forEach((k, i) => after(i*45, () => L.set(k)));
    void L.offsetWidth; L.classList.add('roll');
    after(330, () => { vpEnd(); L.classList.add('off'); });
    after(390, done);
  }
};

/* Frutiger Aero: a thick wall of bubbles rushes up the screen, the way the old cartoons changed scene: a few strays
   first, then a mass of them packed so close the page behind is lost in them, then the last ones trailing off. Every
   bubble rises at its own speed (the big ones fastest), weaves from side to side, wobbles out of round, swells a little
   as it rises, and here and there one pops. The page changes behind the wall's thickest part: above it the page being
   left is still there, below it the next one. Frutiger Evil: a wall of fire instead, flames flickering all through it
   and licking up from its leading edge, loose flames and sparks flying on ahead, smoke left behind.
   The wall is drawn frame by frame (aeWallEngine), in a worker where the browser can hand it the canvas, so a page busy
   loading can't make it stutter; elsewhere on the page. The next page shows through a soft-edged mask that rises on the
   same curve and clock (the browser runs that part itself), its edge in the wall's thickest part.
   Where the browser has view transitions across pages (Chromium, Safari 18.2+) the page being left really is still
   there above the wall (theme.js opts in, as for Y2K; pagereveal below starts it); elsewhere it fades as it is left and
   the wall uncovers the next one over the background. */
function aeBubble(evil){
  const R = 128, c = document.createElement('canvas'); c.width = c.height = R * 2 + 4;
  const x = c.getContext('2d'), m = R + 2, body = x.createRadialGradient(m, m, R * .2, m, m, R);
  if (evil){ body.addColorStop(0, 'rgba(255,220,210,.03)'); body.addColorStop(.75, 'rgba(255,200,190,.12)'); body.addColorStop(1, 'rgba(255,215,200,.45)'); }
  else { body.addColorStop(0, 'rgba(255,255,255,.02)'); body.addColorStop(.72, 'rgba(255,255,255,.1)'); body.addColorStop(1, 'rgba(255,255,255,.45)'); }
  x.fillStyle = body; x.beginPath(); x.arc(m, m, R, 0, 7); x.fill();
  const f = x.createLinearGradient(m - R, m - R, m + R, m + R);           // the film: colour round the rim, lower right
  if (evil){ f.addColorStop(0, 'rgba(120,255,200,0)'); f.addColorStop(.45, 'rgba(120,255,200,.4)'); f.addColorStop(.7, 'rgba(255,120,220,.45)'); f.addColorStop(1, 'rgba(255,230,120,.4)'); }
  else { f.addColorStop(0, 'rgba(120,220,255,0)'); f.addColorStop(.55, 'rgba(120,220,255,.35)'); f.addColorStop(.8, 'rgba(255,150,220,.3)'); f.addColorStop(1, 'rgba(255,230,140,.25)'); }
  x.strokeStyle = f; x.lineWidth = R * .08; x.beginPath(); x.arc(m, m, R * .95, 0, 7); x.stroke();
  x.strokeStyle = evil ? 'rgba(255,225,215,.6)' : 'rgba(255,255,255,.75)'; x.lineWidth = R * .025; x.beginPath(); x.arc(m, m, R * .985, 0, 7); x.stroke();
  x.save(); x.translate(m - R * .4, m - R * .44); x.rotate(-.7);                // the window of light, up on the left
  const h = x.createRadialGradient(0, 0, 0, 0, 0, R * .3); h.addColorStop(0, 'rgba(255,255,255,.95)'); h.addColorStop(1, 'rgba(255,255,255,0)');
  x.scale(1, .55); x.fillStyle = h; x.beginPath(); x.arc(0, 0, R * .3, 0, 7); x.fill(); x.restore();
  x.fillStyle = 'rgba(255,255,255,.55)'; x.beginPath(); x.arc(m + R * .46, m + R * .5, R * .06, 0, 7); x.fill();
  return c;
}
const AEB = {}; FX.aeBubble = evil => AEB[evil ? 1 : 0] || (AEB[evil ? 1 : 0] = aeBubble(!!evil));     // the background's bubbles too (fx/aero.js)
const AEP = {};
const aePic = n => AEP[n] || (AEP[n] = (() => { const i = new Image(); i.decoding = 'async'; i.src = '/images/th/' + n + '.webp' + (V ? '?v=' + V : ''); return i; })());
const aeOk = i => !!(i && i.complete && i.naturalWidth > 0);

/* ── the wall, frame by frame. Self-contained: everything it needs is passed in (cfg, and the two photographs of fire
   as they arrive), so the same code runs in a worker or on the page. G: the global scope (self, or window). ── */
function aeWallEngine(G){
  const mk = (w, h) => { w = Math.max(1, Math.ceil(w)); h = Math.max(1, Math.ceil(h));
    if (typeof OffscreenCanvas !== 'undefined') return new OffscreenCanvas(w, h);
    const c = G.document.createElement('canvas'); c.width = w; c.height = h; return c; };
  const rnd = seed => { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; };
  const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const bez = (a, b, c, d) => {                       // CSS cubic-bezier(a, b, c, d), so the wall keeps to the mask's curve
    const X = t => ((1 - 3 * c + 3 * a) * t + (3 * c - 6 * a)) * t * t + 3 * a * t, Y = t => ((1 - 3 * d + 3 * b) * t + (3 * d - 6 * b)) * t * t + 3 * b * t;
    return p => { if (p <= 0) return 0; if (p >= 1) return 1; let lo = 0, hi = 1; for (let i = 0; i < 24; i++){ const m = (lo + hi) / 2; if (X(m) < p) lo = m; else hi = m; } return Y((lo + hi) / 2); };
  };
  const now = () => (G.performance.timeOrigin || 0) + G.performance.now();
  const next = G.requestAnimationFrame ? f => G.requestAnimationFrame(f) : f => G.setTimeout(() => f(), 16);
  let cv = null, X = null, C = null, ease = null, start = 0, going = false, stopped = false;
  let B = null, nBack = 0, SPR = null, HZ = null;                                  // Aero
  let FL = null, WSP = null, BODY = null, GL = null, SPK = null, SMK = null, SP = null, WS = null, SM = null;      // Evil
  const lin = (y0, y1, stops) => { const g = X.createLinearGradient(0, y0, 0, y1); stops.forEach(s => g.addColorStop(s[0], s[1])); return g; };
  function toon(v){                                   // a cartoon bubble: clear, a crisp white outline with a little blue round it, a crescent of light; four ways
    const R = 96, c = mk(R * 2 + 10, R * 2 + 10), x = c.getContext('2d'), m = R + 5, b = x.createRadialGradient(m - R * .2, m - R * .25, R * .1, m, m, R);
    b.addColorStop(0, 'rgba(235,250,255,.08)'); b.addColorStop(.78, 'rgba(195,236,255,.2)'); b.addColorStop(1, 'rgba(175,228,255,.42)');
    x.fillStyle = b; x.beginPath(); x.arc(m, m, R, 0, 7); x.fill();
    x.strokeStyle = 'rgba(30,130,210,.7)'; x.lineWidth = R * .035; x.beginPath(); x.arc(m, m, R * 1.01, 0, 7); x.stroke();
    x.strokeStyle = 'rgba(140,220,255,.8)'; x.lineWidth = R * .1; x.beginPath(); x.arc(m, m, R * .935, 0, 7); x.stroke();
    x.strokeStyle = '#fff'; x.lineWidth = R * (.05 + .012 * v); x.beginPath(); x.arc(m, m, R * .97, 0, 7); x.stroke();
    const a0 = [1.08, 1, 1.15, 1.04][v], a1 = [1.42, 1.3, 1.46, 1.52][v];
    x.lineCap = 'round'; x.lineWidth = R * [.11, .09, .13, .1][v]; x.beginPath(); x.arc(m, m, R * .7, Math.PI * a0, Math.PI * a1); x.stroke();
    const ad = Math.PI * (a1 + .1); x.fillStyle = 'rgba(255,255,255,.95)'; x.beginPath(); x.arc(m + Math.cos(ad) * R * .7, m + Math.sin(ad) * R * .7, R * .065, 0, 7); x.fill();
    if (v !== 2){ x.strokeStyle = 'rgba(255,255,255,.5)'; x.lineWidth = R * .05; x.beginPath(); x.arc(m, m, R * .72, Math.PI * .15, Math.PI * .35); x.stroke(); }
    return c;
  }
  /* the flames' cut-out with its faint haze taken out and its edges feathered, so where pieces of it meet or overlap no
     straight edge or pale rectangle shows; and five loose flames cut from it, each feathered into a soft oval */
  function soften(im){
    const iw = im.width, ih = im.height, c = mk(iw, ih), x = c.getContext('2d'); x.drawImage(im, 0, 0);
    try { const d = x.getImageData(0, 0, iw, ih), p = d.data; for (let i = 3; i < p.length; i += 4){ const a = p[i]; p[i] = a < 30 ? 0 : Math.min(255, (a - 30) * 1.14); } x.putImageData(d, 0, 0); } catch {}
    x.globalCompositeOperation = 'destination-in';
    const g = x.createLinearGradient(0, 0, iw, 0); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(.13, '#000'); g.addColorStop(.87, '#000'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, iw, ih);
    const v = x.createLinearGradient(0, 0, 0, ih); v.addColorStop(0, '#000'); v.addColorStop(.88, '#000'); v.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = v; x.fillRect(0, 0, iw, ih);
    return c;
  }
  function wisps(src){
    const iw = src.width, ih = src.height, sw = iw * .26, out = [];
    for (let i = 0; i < 5; i++){
      const c = mk(sw, ih), x = c.getContext('2d'); x.drawImage(src, Math.min(iw - sw, i * iw * .185), 0, sw, ih, 0, 0, sw, ih);
      x.globalCompositeOperation = 'destination-in'; x.translate(sw / 2, ih * .56); x.scale(sw / 2, ih * .5);
      const g = x.createRadialGradient(0, 0, 0, 0, 0, 1); g.addColorStop(0, '#000'); g.addColorStop(.55, '#000'); g.addColorStop(1, 'rgba(0,0,0,0)');
      x.fillStyle = g; x.fillRect(-1, -1.2, 2, 2.4); out.push(c);
    }
    return out;
  }
  function glow(R, inner, outer){ const c = mk(R * 2, R * 2), x = c.getContext('2d'), g = x.createRadialGradient(R, R, 0, R, R, R); g.addColorStop(0, inner); g.addColorStop(1, outer); x.fillStyle = g; x.fillRect(0, 0, R * 2, R * 2); return c; }
  function initAero(){
    const { w, h, T, s } = C, r = rnd(C.seed * 13 + 7), D = h + T;
    SPR = [0, 1, 2, 3].map(toon);
    HZ = lin(0, T, [[.1, 'rgba(225,246,255,0)'], [.3, 'rgba(225,246,255,.26)'], [.65, 'rgba(225,246,255,.26)'], [.92, 'rgba(225,246,255,0)']]);
    const dens = v => v < .05 ? 0 : v < .2 ? (v - .05) / .15 : v < .72 ? 1 : Math.max(.08, 1 - (v - .72) / .3);
    const N = [Math.round(w * T / 2700), Math.round(w * T / 1750 / (s * s)), Math.round(10 + w / 70)];
    B = [];
    for (let kind = 0; kind < 3; kind++) for (let tries = 0, n = 0; n < N[kind] && tries < N[kind] * 8; tries++){
      const v = r(); if (kind < 2 && r() > dens(v)) continue;
      const u = r(), rad = (kind === 0 ? 3 + 13 * u * u : kind === 1 ? 8 + 72 * Math.pow(u, 2.1) : 40 + 95 * u) * s;
      const y0 = h + rad * 1.2 + (kind === 2 ? T * .1 : 0) + v * (kind === 0 ? T * .95 : T);
      let sp = kind === 0 ? .86 + .1 * r() : kind === 1 ? .88 + .24 * Math.pow(rad / (80 * s), .8) + .06 * (r() - .5) : 1.12 + .18 * r();
      sp = Math.max(sp, (y0 + rad * 1.3 + 12) / D);                                  // whatever its speed, it is off the top by the end
      B.push({ kind, x0:r() * w, y0, rad, sp, n:n++,
        wa:(2 + 10 * r()) * Math.sqrt(rad / 20), wf:2 * Math.PI * (1.4 + 1.2 * r()) / (1 + rad / 50), wp:r() * 6.3, dx:(r() - .5) * 50 * s,
        qa:.025 + .05 * r(), qf:2 * Math.PI * (2.4 + 2 * r()), qp:r() * 6.3, rot:(r() - .5) * .9, v:(r() * 4) | 0,
        pop:kind && r() < .2 ? h * (.06 + .5 * r()) : -1e9, pt:-1 });
    }
    B.sort((a, b) => a.kind - b.kind || a.rad - b.rad);
    nBack = B.findIndex(b => b.kind > 0); if (nBack < 0) nBack = B.length;
  }
  function drawAero(e, tau){
    const { w, h, T, k } = C, D = h + T;
    for (let i = 0; i < B.length; i++){
      if (i === nBack){ X.globalAlpha = 1; X.setTransform(k, 0, 0, k, 0, k * (h - D * e)); X.fillStyle = HZ; X.fillRect(0, 0, w, T); }    // a little light in the thick of it
      const b = B[i], rr = b.rad * (1 + .1 * e), y = b.y0 - b.sp * D * e;
      if (y < -rr * 1.6 || y > h + rr * 1.6) continue;
      const x = b.x0 + b.wa * Math.sin(b.wf * tau + b.wp) + b.dx * e;
      if (!b.kind){ X.globalAlpha = .55; X.setTransform(k, 0, 0, k, k * x, k * y); X.drawImage(SPR[b.v], -rr, -rr, rr * 2, rr * 2); continue; }
      let al = b.kind === 1 ? .95 : .9, sc = 1, q = 0;
      if (b.pop > -1e8 && y < b.pop && e > .12){                                    // pop: it swells, thins and is gone, a few drops flying off
        if (b.pt < 0) b.pt = tau;
        q = (tau - b.pt) / .16; if (q >= 1) continue;
        sc = 1 + .45 * q; al *= 1 - q;
      }
      const sq = b.qa * Math.sin(b.qf * tau + b.qp), sx = (1 + sq) * sc, sy = (1 - sq * .8) * sc, ro = b.rot + .12 * Math.sin(.8 * tau + b.wp), co = Math.cos(ro), si = Math.sin(ro);
      X.globalAlpha = al;
      X.setTransform(k * sx * co, k * sy * si, -k * sx * si, k * sy * co, k * x, k * y);
      X.drawImage(SPR[b.v], -rr, -rr, rr * 2, rr * 2);
      if (q > 0){
        X.setTransform(k, 0, 0, k, 0, 0); X.fillStyle = '#fff'; X.globalAlpha = 1 - q;
        for (let j = 0; j < 6; j++){ const a = j * 1.047 + b.wp, d = rr * (1.05 + 1.1 * q); X.beginPath(); X.arc(x + Math.cos(a) * d, y + Math.sin(a) * d, (1.2 + rr * .04) * (1 - q * .6), 0, 7); X.fill(); }
      }
    }
  }
  function initFire(){
    const { w, h, T, s } = C, r = rnd(C.seed * 17 + 3), D = h + T;
    GL = lin(0, T, [[0, 'rgba(255,150,30,0)'], [.14, 'rgba(255,150,30,0)'], [.22, 'rgba(255,130,20,.85)'], [.3, 'rgba(255,100,0,1)'], [.5, 'rgba(220,50,0,1)'],
                    [.66, 'rgba(140,15,0,1)'], [.76, 'rgba(50,4,0,.92)'], [.9, 'rgba(25,0,0,.5)'], [1, 'rgba(20,0,0,0)']]);
    SPK = glow(16, 'rgba(255,230,150,1)', 'rgba(255,90,0,0)');
    SMK = glow(64, 'rgba(22,6,2,.55)', 'rgba(22,6,2,0)');
    SP = []; for (let i = 0; i < 150; i++){ const y0 = h + T * (.04 + .4 * Math.pow(r(), 1.3)); SP.push({ x0:r() * w, y0, sp:1.15 + .45 * r(), wa:(6 + 26 * r()) * s, wf:2 * Math.PI * (.5 + 1.4 * r()), wp:r() * 6.3, rad:(1 + 2.6 * r() * r()) * s * 3, fl:6 + 10 * r(), g:130 + 110 * r() }); }
    WS = []; for (let i = 0; i < 34; i++) WS.push({ x0:r() * w, y0:h + T * (.18 + .5 * r()), sp:1.05 + .28 * r(), wd:(80 + 140 * r()) * s, c:(r() * 5) | 0, fp:r() < .5 ? -1 : 1, wf:2 * Math.PI * (.6 + .8 * r()), wp:r() * 6.3, a:.4 + .4 * r() });
    SM = []; for (let i = 0; i < 26; i++) SM.push({ x0:r() * w, y0:h + T * (.7 + .3 * r()), sp:.86 + .1 * r(), rad:(90 + 120 * r()) * s, dx:(r() - .5) * 120 * s });
  }
  function makeBody(){                                // the photograph of fire across the width: cross-faded copies from different parts of it, faded top and bottom
    const fire = C._fire; if (!fire || BODY) return;
    const { w, T, k } = C, ph = T * .52, iw = fire.width, ih = fire.height, n = Math.max(1, Math.ceil(w / (ph * iw / ih * .65))), cw = w / n, tw = cw * 1.35;
    const t = mk(w * k, ph * k), q = t.getContext('2d'); q.scale(k, k);
    for (let i = 0; i < n; i++){
      const c = mk(tw * k, ph * k), cx = c.getContext('2d'), sx = (i % 3) * iw * .12, kk = (tw - cw) / tw; cx.scale(k, k);
      cx.drawImage(fire, sx, 0, iw * .76, ih, 0, 0, tw, ph);
      const e = cx.createLinearGradient(0, 0, tw, 0);
      e.addColorStop(0, i ? 'rgba(0,0,0,0)' : '#000'); e.addColorStop(kk, '#000'); e.addColorStop(1 - kk, '#000'); e.addColorStop(1, i < n - 1 ? 'rgba(0,0,0,0)' : '#000');
      cx.globalCompositeOperation = 'destination-in'; cx.fillStyle = e; cx.fillRect(0, 0, tw, ph);
      q.drawImage(c, i * cw - (tw - cw) / 2, 0, tw, ph);
    }
    const fd = q.createLinearGradient(0, 0, 0, ph); fd.addColorStop(0, 'rgba(0,0,0,0)'); fd.addColorStop(.2, '#000'); fd.addColorStop(.8, '#000'); fd.addColorStop(1, 'rgba(0,0,0,0)');
    q.globalCompositeOperation = 'destination-in'; q.fillStyle = fd; q.fillRect(0, 0, w, ph);
    BODY = t;
  }
  function tongues(by, tw, al, hk, tau, seed, S){     // a row of flames standing on y = by, each swaying in slices, the tips most
    const iw = FL.width, ih = FL.height, th = tw * ih / iw, r = rnd(seed), k = C.k, off = r() * tw * .5;
    X.globalAlpha = al;
    for (let c = 0, cx = -off; cx < C.w + tw * .5; c++, cx += tw * .45){
      const f1 = 7 + 4 * r(), ph = r() * 6.3, hh = th * hk * (.72 + .32 * r()) * (1 + .1 * Math.sin(tau * f1 + ph) + .05 * Math.sin(tau * 15.3 + c)), fp = c % 2 ? -1 : 1;
      for (let j = 0; j < S; j++){
        const sw = Math.sin(tau * 8.5 + j * .8 + ph) * tw * .024 * Math.pow(1 - j / S, 1.4);
        X.setTransform(k * fp, 0, 0, k, k * (cx + sw), 0);
        X.drawImage(FL, 0, j * ih / S, iw, ih / S, -tw / 2, by - hh + j * hh / S, tw, hh / S + .8);
      }
    }
  }
  function drawFire(e, tau){
    const { w, h, T, k, s } = C, D = h + T, top = h - D * e;
    X.globalCompositeOperation = 'source-over';
    const fade = 1 - ss(.72, 1, e);
    X.setTransform(k, 0, 0, k, 0, 0);
    for (const p of SM){                                 // smoke left behind, spreading and thinning
      const y = p.y0 - p.sp * D * e, rr = p.rad * (1 + .6 * e); if (y < -rr || y > h + rr) continue;
      X.globalAlpha = .9 * fade; X.drawImage(SMK, p.x0 + p.dx * e - rr, y - rr, rr * 2, rr * 2);
    }
    X.globalAlpha = 1; X.setTransform(k, 0, 0, k, 0, k * top); X.fillStyle = GL; X.fillRect(0, 0, w, T);        // the glow
    if (!BODY) makeBody();
    if (BODY){                                           // the body of the fire: its rows sway, the sway running upward, and it breathes
      const ph = T * .52, n = 32, by = top + T * .2, st = 1 + .035 * Math.sin(tau * 3.1) + .02 * Math.sin(tau * 7.7);
      X.globalAlpha = .92;
      for (let j = 0; j < n; j++){
        const yy = j * ph / n, dx = (Math.sin(yy * .012 - tau * 5.2) + .5 * Math.sin(yy * .027 - tau * 8.3 + 1)) * 5 * s;
        X.setTransform(k, 0, 0, k, k * dx, k * (by + yy * st + ph * (1 - st)));
        X.drawImage(BODY, 0, j * BODY.height / n, BODY.width, BODY.height / n, 0, 0, w, ph / n * st + .8);
      }
    }
    if (FL){
      const iw = FL.width, ih = FL.height, tw = Math.min(w * .55, T * .27 * iw / ih);
      tongues(top + T * .47, tw * .8, .42, .8, tau, C.seed * 3 + 5, 8);              // flames flickering inside it
      tongues(top + T * .64, tw * .7, .34, .7, tau * 1.13, C.seed * 3 + 9, 8);
      /* and the tall ones on its leading edge */
      tongues(top + T * .27 + tw * ih / iw * .06, tw, 1, 1, tau, C.seed * 3 + 1, 10);
      X.globalCompositeOperation = 'lighter';           // loose flames flying up ahead of it, growing and fading
      for (const f of WS){
        const y = f.y0 - f.sp * D * e, d = y - top, a = f.a * ss(-h * .22, 0, d) * (.75 + .25 * Math.sin(tau * 9 + f.wp)); if (a < .02) continue;
        const sp = WSP[f.c], wd = f.wd * (1 + .5 * ss(0, -h * .2, d)), hh = wd * sp.height / sp.width * (.85 + .15 * Math.sin(tau * 7 + f.wp)), x = f.x0 + Math.sin(f.wf * tau + f.wp) * 14 * s;
        X.globalAlpha = a; X.setTransform(k * f.fp, 0, 0, k, k * x, 0);
        X.drawImage(sp, -wd / 2, y - hh, wd, hh);
      }
    }
    X.globalCompositeOperation = 'lighter'; X.setTransform(k, 0, 0, k, 0, 0);
    for (const p of SP){                                // sparks, weaving, flickering, flying on ahead
      const y = p.y0 - p.sp * D * e; if (y < -10 || y > h + 10) continue;
      const a = (.55 + .45 * Math.sin(tau * p.fl + p.wp)) * (1 - ss(.85, 1, e)), rr = p.rad * (1 - .4 * e);
      X.globalAlpha = Math.max(0, a); X.drawImage(SPK, p.x0 + p.wa * Math.sin(p.wf * tau + p.wp) - rr, y - rr, rr * 2, rr * 2);
    }
    X.globalCompositeOperation = 'source-over';
  }
  function frame(){
    if (stopped) return;
    const t = now() - start, p = Math.min(1, Math.max(0, t / C.ms)), e = ease(p);
    X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = 1; X.globalCompositeOperation = 'source-over'; X.clearRect(0, 0, cv.width, cv.height);
    if (p < 1){ if (C.evil) drawFire(e, t / 1000); else drawAero(e, t / 1000); next(frame); }
  }
  return {
    init(canvas, cfg){ cv = canvas; C = cfg; X = cv.getContext('2d'); ease = bez.apply(null, cfg.ease); if (cfg.evil) initFire(); else initAero(); },
    image(n, im){ if (!C) return; if (n === 'ar-flames'){ FL = soften(im); WSP = wisps(FL); } if (n === 'ar-fire'){ C._fire = im; } },
    go(epoch){ if (going || !C) return; going = true; start = epoch; frame(); },
    stop(){ stopped = true; }
  };
}
/* the worker that runs it: made from that same function's source, so there is no second copy to keep in step */
let AE_URL = null;
const AE_OFF = (() => { try { return typeof Worker !== 'undefined' && typeof OffscreenCanvas !== 'undefined' && !!HTMLCanvasElement.prototype.transferControlToOffscreen; } catch { return false; } })();
const aeWorkerUrl = () => AE_URL || (AE_URL = URL.createObjectURL(new Blob(['"use strict";const E=(' + aeWallEngine.toString() + ')(self);' +
  'self.onmessage=e=>{const d=e.data;if(d.init)E.init(d.canvas,d.cfg);' +
  'if(d.pics)Object.keys(d.pics).forEach(n=>fetch(d.pics[n]).then(r=>r.blob()).then(b=>createImageBitmap(b)).then(b=>E.image(n,b)).catch(()=>{}));' +
  'if(d.go)E.go(d.go);if(d.stop){E.stop();close();}};'], { type:'text/javascript' })));
/* the wall's measurements: T its thickness (more than the screen is tall), the mask's edge (a fraction of the way down
   the wall) and how soft it is, s a size for bubbles and sparks */
const aeGeo = evil => { const w = innerWidth, h = innerHeight;
  return { w, h, T:Math.round(h * (evil ? 1.25 : 1.4)), s:Math.max(.6, Math.min(1.4, Math.min(w, h) / 800)),
           edge:evil ? .5 : .47, soft:Math.round(h * (evil ? .2 : .32)), ms:evil ? 1000 : 950 }; };
const AE_EASE = [.45, .05, .35, 1];
/* put the wall up (still empty: it is drawn once it is told when it started); vt: it is named, so a view transition draws it over both pages */
function aeSweepLayer(seed, vt){
  const evil = dark(), g = aeGeo(evil), k = Math.min(devicePixelRatio || 1, evil ? .75 : 1.25);
  const L = layer('ae-sweep'); if (vt) L.style.viewTransitionName = 'ae-sweep';
  const c = document.createElement('canvas'); c.width = Math.max(2, Math.round(g.w * k)); c.height = Math.max(2, Math.round(g.h * k)); L.appendChild(c);
  const cfg = { w:g.w, h:g.h, T:g.T, s:g.s, k, evil, seed, ms:g.ms, ease:AE_EASE }, pics = evil ? ['ar-fire', 'ar-flames'] : [];
  let eng = null, wk = null;
  if (AE_OFF) try {
    wk = new Worker(aeWorkerUrl()); const off = c.transferControlToOffscreen();
    wk.postMessage({ init:1, canvas:off, cfg }, [off]);
    if (pics.length){ const P = {}; pics.forEach(n => { P[n] = new URL('/images/th/' + n + '.webp' + (V ? '?v=' + V : ''), location.href).href; }); wk.postMessage({ pics:P }); }
    eng = { go:ep => wk.postMessage({ go:ep }), stop:() => { try { wk.postMessage({ stop:1 }); } catch {} setTimeout(() => { try { wk.terminate(); } catch {} }, 100); } };
  } catch { eng = null; if (wk) try { wk.terminate(); } catch {} }
  if (!eng){                                          // no worker to hand it to: the page draws it
    const E = aeWallEngine(window); E.init(c, cfg);
    pics.forEach(n => { const i = aePic(n); if (aeOk(i)) E.image(n, i); else i.addEventListener('load', () => E.image(n, i), { once:true }); });
    eng = { go:E.go, stop:E.stop };
  }
  Object.assign(L, { g, eng });
  return L;
}
/* run it: the next page (target: the body, or the view transition's new page) shows through a soft-edged mask that rises
   on the wall's curve; the wall is told the moment it started, and keeps to the same clock */
const AE_MASK = (() => { try { return CSS.supports('mask-image', 'linear-gradient(#000,#000)') ? 'mask' : 'webkitMask'; } catch { return 'mask'; } })();
function aeSweepRun(L, target, pseudo, done){
  const { g } = L, o = { duration:g.ms, easing:'cubic-bezier(' + AE_EASE.join(',') + ')', fill:'both' };
  let z = 1; if (!pseudo) try { z = parseFloat(getComputedStyle(target).zoom) || 1; } catch {}
  const q = v => (v / z).toFixed(1) + 'px';
  const img = 'linear-gradient(to bottom,transparent 0,transparent ' + q(2 * g.h - g.soft / 2) + ',#000 ' + q(2 * g.h + g.soft / 2) + ',#000 100%)';
  const mk = y => ({ [AE_MASK + 'Image']:img, [AE_MASK + 'Size']:'100% ' + q(4 * g.h), [AE_MASK + 'Repeat']:'no-repeat', [AE_MASK + 'Position']:'0 ' + q(y - 2 * g.h) });
  let A;
  try { A = target.animate([mk(g.h + g.edge * g.T), mk(-g.T + g.edge * g.T)], pseudo ? Object.assign({ pseudoElement:pseudo }, o) : o); }
  catch { L.eng.stop(); if (done) done(); return null; }
  const st = document.timeline && document.timeline.currentTime;
  if (st != null) try { A.startTime = st; } catch {}
  L.eng.go((performance.timeOrigin || (Date.now() - performance.now())) + (st != null ? +st : performance.now()));
  A.finished.then(() => { if (!pseudo) A.cancel(); L.eng.stop(); if (done) done(); }, () => { L.eng.stop(); if (done) done(); });
  return A;
}
TR.aero = {
  outMs:140, inMs:1000,
  pics(){ if (dark()){ aePic('ar-fire'); aePic('ar-flames'); } },
  out(n, done){ if (vtArmed()){ n.vt = 1; done(); return; } this.pics(); root.classList.add('fx-out'); after(130, done); },
  cover(n){ this.pics(); this.L = aeSweepLayer(n.seed || 7, false); },
  in(n, done){ const L = this.L || aeSweepLayer(n.seed || 7, false); if (!aeSweepRun(L, document.body, null, done)) done(); }
};
if (skin() === 'aero') TR.aero.pics();

/* Gen X Soft Club */
/* Soft Club's photographs, one per kind of page (skins/softclub.css), so the next one can be fetched while this page
   leaves and decoded before the next one smears in (a photograph still arriving was the stutter). The others are
   fetched quietly once the page has settled, so every page after the first finds its photograph waiting. */
const SC_PH = { home:'sc-home', timetable:'sc-calm', games:'sc-green', mahjong:'sc-green', free:'sc-lounge', revision:'sc-lounge', notes:'sc-lounge',
                calendar:'sc-crowd', finder:'sc-crowd', resources:'sc-crowd' };
const scUrl = pg => { const n = SC_PH[pg] || 'sc-home', mm = q => { try { return matchMedia(q).matches; } catch { return false; } };
  return '/images/th/' + n + (mm('(max-aspect-ratio:4/5)') ? '-p' : mm('(max-width:700px)') ? '-s' : '') + '.webp'; };
const SCI = {};
const scPic = pg => { const u = scUrl(pg); if (!SCI[u]){ const i = new Image(); i.decoding = 'async'; i.src = u; SCI[u] = i; } return SCI[u]; };
if (skin() === 'softclub') ready(() => setTimeout(() => (window.requestIdleCallback || (f => setTimeout(f, 1)))(() => {
  if (skin() === 'softclub') [...new Set(Object.values(SC_PH))].forEach((n, k) => setTimeout(() => scPic(Object.keys(SC_PH).find(pg => SC_PH[pg] === n)), k * 300));
}), 1500));
/* The page change: the whole frame, photograph and all, washes out into a bright blur, the way an overexposed long
   exposure looks, while soft streaks of light run past like a platform's lights from a train pulling out; the next page
   comes up out of the same haze. The page itself never moves or changes size: only the light moves. (An SVG filter
   stepped on timers stuttered and split the red from the blue; then the page slid and stretched sideways, which looked
   stiff.) The streaks are drawn once, in two layers twice the screen's width (the far ones fainter and slower), and
   then only moved and faded.
   With a view transition (Chromium, Safari 18.2+; theme.js opts in) scSmear washes the browser's pictures of the two
   pages out and back, and the streaks are named so they are drawn over both. Only opacity, filters and the streaks'
   positions change, which the browser animates by itself, so a page busy loading can't make it stutter. Without one,
   softclub.css washes the page and its photograph out as it is left and brings the next ones back, and the streaks
   run across the change. */
const SC_MS = 660;
const scSm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function scStreaks(seed, named){
  const w = innerWidth, h = innerHeight, k = .5, r = rnd((seed || 7) * 7 + 3), dk = dark(), L = layer('sc-light');
  L.style.opacity = '0'; if (named) L.style.viewTransitionName = 'sc-light';
  const cols = dk ? ['150,225,232', '120,200,215', '205,242,246'] : ['255,255,255', '214,240,246', '196,228,255'], am = dk ? .7 : 1;
  [0, 1].forEach(near => {
    const c = document.createElement('canvas'); c.width = Math.round(w * 2 * k); c.height = Math.max(2, Math.round(h * k));
    const x = c.getContext('2d'); x.scale(k, k);
    if (!near){                                        // the haze the light is in, brightest through the middle
      const g = x.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, 'rgba(' + cols[0] + ',' + (.06 * am) + ')'); g.addColorStop(.5, 'rgba(' + cols[0] + ',' + (.2 * am) + ')'); g.addColorStop(1, 'rgba(' + cols[0] + ',' + (.06 * am) + ')');
      x.fillStyle = g; x.fillRect(0, 0, w * 2, h);
    }
    const streak = (len, th, a, blur, core) => {      // a streak: fading in and out along its length, soft (only its blurred shadow is drawn) or with a bright core
      const col = cols[(r() * 3) | 0], X = r() * w * 2 - len * .3, Y = near ? h * (.06 + .88 * r()) : h * (.12 + .76 * (r() + r()) / 2);
      const g = x.createLinearGradient(X, 0, X + len, 0);
      g.addColorStop(0, 'rgba(' + col + ',0)'); g.addColorStop(.2 + .3 * r(), 'rgba(' + col + ',' + (a * am).toFixed(3) + ')'); g.addColorStop(.88, 'rgba(' + col + ',' + (a * am * .5).toFixed(3) + ')'); g.addColorStop(1, 'rgba(' + col + ',0)');
      x.fillStyle = g; x.shadowColor = 'rgba(' + col + ',1)'; x.shadowBlur = blur * k;
      if (core){ x.fillRect(X, Y - th / 2, len, th); return; }
      x.shadowOffsetX = w * 4 * k; x.fillRect(X - w * 4, Y - th / 2, len, th); x.shadowOffsetX = 0;
    };
    if (!near) for (let i = 0; i < 46; i++) streak(w * (.2 + .7 * r()), 2 + 10 * r(), .08 + .16 * r(), 6 + 8 * r());
    else {
      for (let i = 0; i < 22; i++) streak(w * (.35 + .9 * r()), 4 + 26 * r() * r(), .1 + .22 * r(), 10 + 10 * r());
      for (let i = 0; i < 7; i++) streak(w * (.4 + .8 * r()), 1.2 + 1.4 * r(), .45 + .3 * r(), 8, true);
    }
    L.appendChild(c);
  });
  return L;
}
/* the streaks at a point p (0..1) of the change: they fade in, run past, fade out; the near ones three times as fast */
const scLightAt = (p, w) => ({ op:scSm(0, .32, p) * (1 - scSm(.6, 1, p)), far:-.32 * w * Math.pow(p, 1.25), near:-.95 * w * Math.pow(p, 1.25) });
function scStreakRun(L, p0, p1, ms){
  const w = innerWidth, N = 16, O = [], F = [], NR = [], cs = L.children;
  for (let i = 0; i <= N; i++){
    const s = scLightAt(p0 + (p1 - p0) * i / N, w);
    O.push({ offset:i / N, opacity:s.op.toFixed(3) }); F.push({ offset:i / N, transform:'translateX(' + s.far.toFixed(1) + 'px)' }); NR.push({ offset:i / N, transform:'translateX(' + s.near.toFixed(1) + 'px)' });
  }
  const t = { duration:ms, easing:'linear', fill:'both' };
  try { L.animate(O, t); cs[0].animate(F, t); cs[1].animate(NR, t); } catch {}
}
function scStreakSet(L, p){ const s = scLightAt(p, innerWidth); L.style.opacity = s.op.toFixed(3); L.children[0].style.transform = 'translateX(' + s.far + 'px)'; L.children[1].style.transform = 'translateX(' + s.near + 'px)'; }
/* the browser's pictures of the two pages: the old one washes out (blurred, brighter, paler, flatter), they cross in the
   haze, and the new one comes clear. Their opacities always add up to one, so the crossing never dips. */
function scSmear(){
  const el = document.documentElement, W = 'blur(13px) brightness(1.55) saturate(.45) contrast(.72)', C = 'blur(0px) brightness(1) saturate(1) contrast(1)';
  const o = { duration:SC_MS, fill:'both' };
  try {
    el.animate([{ offset:0, filter:C, opacity:1, easing:'cubic-bezier(.4,0,.75,.6)' }, { offset:.42, filter:W, opacity:1, easing:'ease-in-out' }, { offset:.6, filter:W, opacity:0 }, { offset:1, filter:W, opacity:0 }],
               Object.assign({ pseudoElement:'::view-transition-old(root)' }, o));
    el.animate([{ offset:0, filter:W, opacity:0 }, { offset:.42, filter:W, opacity:0, easing:'ease-in-out' }, { offset:.6, filter:W, opacity:1, easing:'cubic-bezier(.2,.55,.3,1)' }, { offset:1, filter:C, opacity:1 }],
               Object.assign({ pseudoElement:'::view-transition-new(root)' }, o));
    return true;
  } catch { return false; }
}
TR.softclub = {
  outMs:240, inMs:460,
  out(n, done){ scPic(n.to); if (vtArmed()){ n.vt = 1; done(); return; } root.classList.add('fx-out'); scStreakRun(scStreaks(n.seed, false), 0, .4, 230); after(230, done); },
  cover(n){ this.L = scStreaks(n.seed, false); scStreakSet(this.L, .4); },
  in(n, done){ const L = this.L || scStreaks(n.seed, false); scStreakRun(L, .4, 1, 440); after(460, done); }
};

/* Cyberpunk: the panels shift off behind their angles, the signal breaks up for a moment, the next ones shift in */
function bars(L, n){
  let html = '';
  for (let i = 0; i < n; i++){ const hgt = Math.random() < .3 ? 14 + Math.random() * 60 : 1 + Math.random() * 7;
    html += '<u style="top:' + (Math.random() * 100).toFixed(1) + '%;height:' + hgt.toFixed(0) + 'px;left:' + (Math.random() * 30 - 5).toFixed(0) + '%;width:' + (40 + Math.random() * 70).toFixed(0) + '%;background:' +
      ['#d4ff00', '#0a0b0d', '#e8eae4', '#6b4dff', '#0a0b0d', '#ff3b5c'][Math.floor(Math.random() * 6)] + '"></u>'; }
  L.querySelector('s').innerHTML = html;
}
TR.scifi = {
  outMs:400, inMs:460,
  out(n, done){
    root.classList.add('fx-out');
    const L = layer('cy-link', '<s></s><em></em><b>LINK ' + (NAMES[n.to] || '').toUpperCase() + '</b>');
    after(150, () => { L.classList.add('burst'); bars(L, 12); });
    after(215, () => bars(L, 16));
    after(280, () => { L.classList.add('in'); bars(L, 5); });
    after(340, () => { L.querySelector('s').innerHTML = ''; });
    after(380, done);
  },
  cover(){ layer('cy-link in burst', '<s></s><em></em><b>LINK ' + (NAMES[PG] || '').toUpperCase() + '</b>'); },
  in(n, done){
    const L = root.querySelector('.cy-link'); if (!L) return done();
    bars(L, 14);
    after(70, () => bars(L, 8));
    after(140, () => { L.classList.remove('in'); bars(L, 4); });
    after(200, () => { L.remove(); });
    after(440, done);
  }
};

/* the Cities Collection shares one: the page blurs out and back in over a postcard that stays put (cities.css) */
TR.city = fade(160, 340);
const trans = () => TR[skin()] || (root.hasAttribute('data-city') ? TR.city : null);
FX.TR = TR;
let leaving = false;
function leave(url){
  const tr = trans();
  if (!tr){ location.href = url; return; }
  if (leaving) return; leaving = true;
  const note = { t:Date.now(), from:PG, to:pageOf(url), skin:skin(), seed:(Date.now() % 100000) + 1 };
  document.querySelectorAll('dialog[open]').forEach(d => { try { d.close(); } catch {} });      // a dialog would sit over the cover
  let gone = false;
  const go = () => { if (gone) return; gone = true; try { sessionStorage.setItem('tt.nav', JSON.stringify(Object.assign(note, { t:Date.now() }))); } catch {} location.href = url; };
  try { tr.out(note, go); } catch { go(); }
  setTimeout(go, (tr.outMs || 400) + 300);
  setTimeout(() => { leaving = false; clearLayers(); vpEnd(); }, 5000);   // still here (a download, a blocked page): put the page back
}
FX.go = url => { if (on()) leave(url); else location.href = url; };
document.addEventListener('click', e => {
  if (!on() || !trans() || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  const a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
  if (!a || (a.target && a.target !== '_self') || a.hasAttribute('download')) return;
  let u; try { u = new URL(a.href, location.href); } catch { return; }
  if (u.origin !== location.origin || !/^https?:$/.test(u.protocol)) return;
  if (u.pathname === location.pathname && u.search === location.search) return;        // somewhere on this page
  if (/^\/(beta|andre|api|q|jim)(\/|$)/.test(u.pathname)) return;                       // not this site's pages
  if (!(/\.html$/.test(u.pathname) || u.pathname.endsWith('/') || u.pathname === '/poll')) return;
  e.preventDefault();
  leave(u.href);
});
/* back from the page cache: the cover from leaving is still up; take it down */
addEventListener('pageshow', e => { if (e.persisted){ leaving = false; clearLayers(); vpEnd(); kick(); } });

/* arriving */
const nav = TT.nav;
if (nav && root.classList.contains('fx-in') && !trans()) root.classList.remove('fx-in');
if (nav && root.classList.contains('fx-in')){
  const tr = trans();
  try { if (tr.cover) tr.cover(nav); } catch {}
  let entered = false;
  const fin = () => { root.classList.remove('fx-enter', 'fx-in'); root.querySelectorAll('.fx-layer').forEach(n => n.remove()); vpEnd(); };      /* vpEnd: never leave the page under Vaporwave's filter, whatever went wrong */
  const enter = () => {
    if (entered) return; entered = true;
    root.classList.remove('fx-in'); root.classList.add('fx-enter');
    let done = false; const end = () => { if (done) return; done = true; fin(); };
    try { tr.in(nav, end); } catch { end(); }
    setTimeout(end, (tr.inMs || 400) + 500);
  };
  ready(() => requestAnimationFrame(() => requestAnimationFrame(enter)));
  setTimeout(enter, 1400);
}

if (((nav && root.classList.contains('fx-in')) || vtArmed()) && writeScene()) mountBg(true); else ready(() => mountBg());
/* the view transition's way in (Y2K Futurism, Frutiger Aero, Gen X Soft Club): the wave goes up as the new page is first
   shown, starts with the browser's wipe, and comes down when it is done */
/* Windows XP (xp.css): one desktop from page to page. The page being left marks its window xp-prev; on the next page,
   with Animation on, that window shrinks into its button on the taskbar (where xp.js puts the buttons: after the start
   button and Quick Launch, 180 px each, in the order they were opened, msc.xpopen). Otherwise the pages swap at once. */
addEventListener('pageswap', e => {
  try {
    if (skin() !== 'xp' || !e.viewTransition || !on()) return;
    const pg = attr('data-pg');
    if (pg === 'home' || pg === 'hkmahjong' || root.classList.contains('xppagemin')) return;
    const w = document.querySelector('.wrap'); if (!w) return;
    const r = w.getBoundingClientRect();
    /* the start button and the tray live inside the window's element: named apart, they stay out of its picture */
    const fix = [...w.querySelectorAll('#themebtn,#settings,.pagehead .crumbs,.topbar .headbtns,#xptray')].slice(0, 4);
    fix.forEach((el, i) => { el.style.viewTransitionName = 'xp-fix' + (i + 1); });
    w.style.viewTransitionName = 'xp-prev';
    addEventListener('pageshow', () => { w.style.viewTransitionName = ''; fix.forEach(el => { el.style.viewTransitionName = ''; }); }, { once:true });      // (back here from the cache)
    sessionStorage.setItem('msc.xpprev', JSON.stringify({ pg, t:Date.now(), x:r.left, y:r.top }));
  } catch {}
});
function xpReveal(vt){
  let prev = null;
  try { prev = JSON.parse(sessionStorage.getItem('msc.xpprev') || 'null'); sessionStorage.removeItem('msc.xpprev'); } catch {}
  vt.ready.then(() => {
    /* The new page's first frames have no desktop icons, taskbar buttons or clock yet (xp.js makes them once it has run):
       keep the page being left on screen until it has (html.xpjs), at most 1.2 s, then swap. */
    const pe = n => '::view-transition-' + n;
    const anim = (k, f, o) => { try { return root.animate(f, Object.assign({ fill:'forwards' }, o, { pseudoElement:pe(k) })); } catch { return null; } };
    const hold = anim('new(root)', [{ opacity:0 }, { opacity:0 }], { duration:1500 });
    const t0 = Date.now();
    const go = () => {
      if (hold) hold.cancel();
      /* the old start button and tray (named apart as the page was left) go with it */
      for (let k = 1; k <= 4; k++) anim('old(xp-fix' + k + ')', [{ opacity:0 }, { opacity:0 }], { duration:400 });
      if (!prev || Date.now() - prev.t > 8000 || !on()){ anim('old(xp-prev)', [{ opacity:0 }, { opacity:0 }], { duration:400 }); return; }
      let list = []; try { list = JSON.parse(sessionStorage.getItem('msc.xpopen') || '[]'); } catch {}
      const i = Math.max(0, list.findIndex(w => w && w.pg === prev.pg));
      const tb = parseFloat(getComputedStyle(root).getPropertyValue('--xp-tbh')) || 38;
      const tx = Math.min(innerWidth - 200, 150 + i * 182 + 90), ty = innerHeight - tb / 2;
      const o = Math.round(tx - Math.max(0, prev.x)) + 'px ' + Math.round(ty - Math.max(0, prev.y)) + 'px';
      anim('old(xp-prev)', [{ transformOrigin:o, transform:'scale(1)', opacity:1 }, { transformOrigin:o, transform:'scale(.06,.03)', opacity:.15, offset:.85 }, { transformOrigin:o, transform:'scale(.04,.02)', opacity:0 }],
        { duration:230, easing:'cubic-bezier(.45,0,.85,.55)' });
    };
    const wait = () => { if (root.classList.contains('xpjs') || Date.now() - t0 > 1200) requestAnimationFrame(go); else setTimeout(wait, 16); };
    wait();
  }, () => {});
}
/* Vectorheart's page change (TR.vector).
   A page's parts (vhParts): the column's own boxes that are in the window, and, inside a plain holder (nothing drawn of its
   own, nothing clipped, 2 to 12 things in it and no loose text), the things it holds instead, down to three deep. Over 24
   parts: one level less, and at last the column whole. Each with how far along the bars (d, the way up them) its middle is,
   from 0 (the furthest along: it leads) to 1. */
function vhParts(w, d){
  const W = innerWidth, H = innerHeight;
  const plain = cs => cs.backgroundColor === 'rgba(0, 0, 0, 0)' && cs.backgroundImage === 'none' && cs.boxShadow === 'none' && cs.borderTopWidth === '0px' && cs.borderRightWidth === '0px' &&
    cs.borderBottomWidth === '0px' && cs.borderLeftWidth === '0px' && cs.overflowX === 'visible' && cs.overflowY === 'visible' && cs.clipPath === 'none' && cs.opacity === '1' && cs.filter === 'none';
  const loose = el => { for (const n of el.childNodes) if (n.nodeType === 3 && n.nodeValue.trim()) return true; return false; };
  const take = (el, deep, out) => {
    for (const c of el.children){
      const cs = getComputedStyle(c); if (cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'fixed') continue;
      if (cs.display === 'contents'){ take(c, deep, out); continue; }
      const r = c.getBoundingClientRect(); if (!(r.width > 0 && r.height > 0) || r.bottom <= 0 || r.top >= H || r.right <= 0 || r.left >= W) continue;
      if (deep > 0 && c.children.length >= 2 && c.children.length <= 12 && plain(cs) && !loose(c)){ const n0 = out.length; take(c, deep - 1, out); if (out.length > n0) continue; }
      out.push({ el:c, s:(r.left + r.width / 2) * d[0] + (Math.max(0, r.top) + Math.min(H, r.bottom)) / 2 * d[1] });
    }
    return out;
  };
  let out = null;
  for (let deep = 3; deep >= 0 && !out; deep--){ const o = take(w, deep, []); if (o.length && o.length <= 24) out = o; }
  if (!out) out = [{ el:w, s:0 }];
  const lo = Math.min(...out.map(o => o.s)), hi = Math.max(...out.map(o => o.s));
  out.forEach(o => { o.q = hi > lo ? (hi - o.s) / (hi - lo) : 0; });
  return out;
}
const VH_IN = 340, VH_SPREAD = 160, VH_WIPE = 400;
const vhNow = () => { const t = document.timeline && document.timeline.currentTime; return typeof t === 'number' ? t : performance.now(); };      /* (the animations' own clock) */
const vhBack = () => Math.max(84, Math.min(210, .09 * Math.hypot(innerWidth, innerHeight)));
/* The way in: each part rides in along the page's bars from a short way back (far enough to read as a line, 84 to 210 px),
   the leaders first, the last setting off up to 160 ms after; solid from 50 ms in, with well over half its way still to
   go, and eased out gently enough that the line it comes along is seen. The parts
   themselves move (nothing is left on them afterwards), on one timetable worked out from where each is: t0 is when the
   change began, lead how long after that the first sets off. A page still filling itself in is watched until the
   timetable has run out: a part that turns up late, or is drawn again by the page's script, joins where it would be by
   then (or simply appears, if its time has passed), so nothing sets off twice and nothing waits for it. */
function vhEnter(w, d, t0, lead){
  const back = vhBack(), seen = [], from = (-d[0] * back).toFixed(1) + 'px ' + (-d[1] * back).toFixed(1) + 'px';
  let mo = null, pend = false;
  const run = () => {
    pend = false;
    const now = vhNow() - t0; if (now > lead + VH_SPREAD + VH_IN){ if (mo){ mo.disconnect(); mo = null; } return; }
    let parts; try { parts = vhParts(w, d); } catch { return; }
    const spread = Math.min(VH_SPREAD, 30 * Math.max(0, parts.length - 1));
    for (const p of parts){
      if (seen.some(x => x === p.el || x.contains(p.el) || p.el.contains(x))) continue;      /* (it, what holds it or what it holds is already on its way) */
      seen.push(p.el);
      const t = lead + spread * p.q - now; if (t + VH_IN <= 0) continue;
      try {
        p.el.animate([{ translate:from }, { translate:'0px 0px' }], { duration:VH_IN, delay:t, easing:'cubic-bezier(.22,.6,.3,1)', fill:'backwards' });
        p.el.animate([{ opacity:0 }, { opacity:1 }], { duration:50, delay:t, easing:'linear', fill:'backwards' });
      } catch {}
    }
  };
  run();
  try { mo = new MutationObserver(() => { if (!pend){ pend = true; requestAnimationFrame(run); } });
    mo.observe(w, { childList:true, subtree:true, attributes:true, attributeFilter:['hidden', 'class'] }); } catch {}
  setTimeout(() => { if (mo){ mo.disconnect(); mo = null; } }, lead + VH_SPREAD + VH_IN + 200);
}
/* The view transition. The page being left names its parts (vh-o0, vh-o1 ...; and the column, vh-ow, for whatever of it is in
   no part) and notes which way its bars run and how far along them each part is; on the new page the browser's pictures
   of them slide up and out along the old page's bars, the leaders first. The new page names only its column (vh-in: one
   box that is always there; a part named on its own would end the whole transition if the page's script took it away),
   kept unseen until the old parts are off, and its parts ride in inside it (vhEnter). The rest (the margins, the column's
   ground) is let in along the new page's bars by a mask slid over the browser's picture of it (in vhReveal; vector.css
   vh-wipe holds both pictures solid meanwhile, and vh-vt is the cross-fade should the mask not take). Reduce motion: the
   browser's own cross-fade of the whole page. */
const vhUnname = () => { try { document.querySelectorAll('[style*="view-transition-name"]').forEach(el => { if (/^vh-/.test(el.style.viewTransitionName)) el.style.viewTransitionName = ''; }); } catch {} };
addEventListener('pageswap', e => {
  try {
    if (skin() !== 'vector' || !e.viewTransition || !on() || vhCalm()) return;
    const w = document.querySelector('.wrap'); if (!w) return;
    vhUnname();
    const d = vhDir(), parts = vhParts(w, d), whole = parts[0].el === w;
    sessionStorage.setItem('msc.vhout', JSON.stringify({ x:d[0], y:d[1], t:Date.now(), q:parts.map(o => +o.q.toFixed(2)), w:whole ? 0 : 1 }));
    parts.forEach((o, i) => { o.el.style.viewTransitionName = 'vh-o' + i; }); if (!whole) w.style.viewTransitionName = 'vh-ow';
    addEventListener('pageshow', vhUnname, { once:true });      // (back here from the cache)
  } catch {}
});
function vhReveal(vt){
  let o = null; try { o = JSON.parse(sessionStorage.getItem('msc.vhout') || 'null'); sessionStorage.removeItem('msc.vhout'); } catch {}
  const w = document.querySelector('.wrap'), t0 = vhNow();
  root.classList.add('vh-vt');
  vt.finished.finally(() => { root.classList.remove('vh-vt', 'vh-wipe'); if (w) w.style.viewTransitionName = ''; });
  if (vhCalm() || !w) return;
  const d = vhDir(), fresh = o && Date.now() - o.t < 10000, oq = fresh && Array.isArray(o.q) ? o.q.slice(0, 24) : [], lead = oq.length ? 180 : 0;
  w.style.viewTransitionName = 'vh-in';
  try { vhEnter(w, d, t0, lead); } catch {}
  vt.ready.then(() => {
    const od = fresh ? [+o.x || 0, +o.y || 0] : d, D = Math.hypot(innerWidth, innerHeight), pe = n => '::view-transition-' + n;
    const mv = (k, px) => 'translate(' + (k[0] * px).toFixed(1) + 'px,' + (k[1] * px).toFixed(1) + 'px)';
    const A = (k, f, o) => { try { root.animate(f, Object.assign({ fill:'both', pseudoElement:pe(k) }, o)); } catch {} };
    /* the old parts pull away along their bars, the leaders first, each solid for the first half of its time (so it is seen
       to set off along the line) and gone by its end: all of it over as the new ones start, so the two pages are barely
       seen together */
    const far = Math.max(110, Math.min(220, .1 * D));
    const go = (k, q) => { const t = 40 * Math.max(0, Math.min(1, +q || 0));
      A('old(' + k + ')', [{ transform:'none' }, { transform:mv(od, far) }], { duration:160, delay:t, easing:'cubic-bezier(.4,0,1,.7)' });
      A('old(' + k + ')', [{ opacity:1 }, { opacity:1, offset:.5 }, { opacity:0 }], { duration:160, delay:t, easing:'linear' }); };
    oq.forEach((q, i) => go('vh-o' + i, q)); if (fresh && o.w) go('vh-ow', .5);
    /* the new column: there, but unseen, until the first of its parts sets off; and its picture kept up until the last is in
       (the transition lasts as long as its longest animation) */
    A('new(vh-in)', [{ opacity:0 }, { opacity:0, offset:.99 }, { opacity:1 }], { duration:Math.max(1, lead), easing:'linear' });
    A('new(vh-in)', [{ translate:'0px 0px' }, { translate:'0px 0px' }], { duration:lead + VH_SPREAD + VH_IN + 20 });
    /* the margins and the column's ground: the new page's picture is let in along its own bars, behind a front square to
       them that runs from the corner they come from to the one they make for (a mask on the browser's picture of the new
       page, slid along the bars; the old page stays whole beneath it). Should it not take, the two cross-fade (vh-vt) */
    try {
      const W = innerWidth, H = innerHeight, span = Math.abs(d[0]) * W + Math.abs(d[1]) * H, soft = Math.max(12, Math.min(24, .01 * span)), M = span / 2 + soft;      /* (a clean cut, as the pictures are: only wide enough not to shimmer) */
      const bw = W + 2 * M, bh = H + 2 * M, G = Math.abs(d[0]) * bw + Math.abs(d[1]) * bh, ang = Math.atan2(d[0], -d[1]) * 180 / Math.PI;
      const img = 'linear-gradient(' + ang.toFixed(2) + 'deg,#000 0,#000 ' + (G / 2 - soft / 2).toFixed(1) + 'px,transparent ' + (G / 2 + soft / 2).toFixed(1) + 'px,transparent 100%)';
      const mk = u => ({ [AE_MASK + 'Image']:img, [AE_MASK + 'Size']:bw.toFixed(1) + 'px ' + bh.toFixed(1) + 'px', [AE_MASK + 'Repeat']:'no-repeat',
        [AE_MASK + 'Position']:(W / 2 + d[0] * u - bw / 2).toFixed(1) + 'px ' + (H / 2 + d[1] * u - bh / 2).toFixed(1) + 'px' });
      root.animate([mk(-(span / 2 + soft / 2)), mk(span / 2 + soft / 2)], { duration:VH_WIPE, delay:40, easing:'cubic-bezier(.3,.1,.3,1)', fill:'both', pseudoElement:pe('new(root)') });
      root.classList.add('vh-wipe');
    } catch {}
  }, () => {});
}
addEventListener('pagereveal', e => {
  const vt = e.viewTransition; if (!vt) return;
  if (skin() === 'xp'){ xpReveal(vt); return; }
  if (skin() === 'paper' && on()){ ppTurn(vt); return; }
  /* Synthwave: the page goes and comes as before (TR.synth, synth.css); behind it the last page's scene dissolves into this
     one's still (synth.css sy-vt). Without it the scene was cut, and for a frame the screen went dark while the still was decoded */
  if (skin() === 'synth' && on()){ root.classList.add('sy-vt'); vt.finished.finally(() => root.classList.remove('sy-vt')); return; }
  if (skin() === 'vector' && on()){ vhReveal(vt); return; }
  if ((skin() !== 'y2k' && skin() !== 'aero' && skin() !== 'softclub') || !on()){ try { vt.skipTransition(); } catch {} return; }
  if (skin() === 'softclub'){                        /* Gen X Soft Club: both pages wash out and back, the light running past over them */
    root.classList.add('sc-vt');
    const L = scStreaks((nav && nav.seed) || (Date.now() % 100000) + 1, true);
    vt.ready.then(() => { if (scSmear()) scStreakRun(L, 0, 1, SC_MS); else try { vt.skipTransition(); } catch {} }, () => {});
    vt.finished.finally(() => { L.remove(); root.classList.remove('sc-vt'); });
    return;
  }
  if (skin() === 'aero'){                            /* Frutiger Aero: the wall rises over both pages; the next one is uncovered behind it */
    root.classList.add('ae-vt');
    const L = aeSweepLayer((nav && nav.seed) || (Date.now() % 100000) + 1, true);
    vt.ready.then(() => { if (!aeSweepRun(L, root, '::view-transition-new(root)')) try { vt.skipTransition(); } catch {} }, () => {});
    vt.finished.finally(() => { L.remove(); root.classList.remove('ae-vt'); });
    return;
  }
  const L = ykLayer(); L.classList.add('vt');
  vt.ready.then(() => L.classList.add('go'), () => L.remove());
  vt.finished.finally(() => L.remove());
});
})();
