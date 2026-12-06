/* ═══════════════════════════════════════════════════════════════════
   Acid Graphix in motion (fx.js loads this for that theme only).

   The pictures are the stylesheet's (skins/acid.css): the field behind
   each page (on the timetable, the liquid), one chrome object in the
   right-hand margin and the page's name, poured, in the left. This
   brings them to life, slowly and only a little:
     · the field drifts and turns on itself, a faint sheen moves over it
       as a light would going slowly round, and the grain glitters: single
       grains catch that light, each in its own turn, swelling and fading
       over a couple of seconds (never frame-by-frame noise). On the
       timetable the liquid swirls in place: a few broad eddies wind the
       bands one way and back, each at its own pace. Drawn on fx.js's
       canvas with WebGL, from the stylesheet's own picture, at about that
       picture's own fineness, thirty frames a second; the grain stays the
       stylesheet's, laid over it;
     · the object moves as the owner asked (5 and 6 December 2026):
         heart    beats, lub-dub and a rest, its cushion bulging between the
                  turns of the wire, which bites in and stays put; between
                  beats it floats: a slow bob and a slight rock
         chain    swings, slowly, about the line it hangs from
         star     spins about its long axis and bobs up and down
         thorns   the vine twists about its own stem: the loop stays where
                  it is, the thorns travel round it
       Every frame is an offline render (tools/acid/render.py, packed by
       tools/acid/anim.py into images/acid/<object>-anim.bin); here they
       are only chosen, blended two at a time, and placed. Drawn on a canvas
       of their own, lined up on the stylesheet's still; the float is that
       canvas moved, not redrawn;
     · the name in the left margin dribbles: here and there a drip forms
       under a letter, slowly lengthens, lets a drop go and starts again,
       each in its own time. Drawn on a canvas over the stylesheet's own
       mask, in its colour;
     · the two things in the margins (the object and the name) lean a few
       pixels toward the mouse, lagging softly. Only those: the field, the
       liquid and the page never follow the pointer, and a finger never
       moves anything.
   The still pictures show first. The canvases take over once they have
   what they need, at the very picture the stylesheet shows (the field's
   flow and sheen start at nothing; the object's frame 0 is the still; the
   name starts with no drip), and the motion eases in from there, so
   nothing jumps. Animation off (or reduce motion): nothing here loads, the
   stills stay. A hidden tab: fx.js stops asking for frames, and the clock
   here only runs while they come, so the motion carries on from where it
   was.
   ═══════════════════════════════════════════════════════════════════ */
(() => {
"use strict";
const FX = window.FX; if (!FX) return;
const root = document.documentElement;
const PG = root.getAttribute('data-pg') || FX.page || '';
const V = FX.V ? '?v=' + FX.V : '';
const css = (el, pseudo) => { try { return getComputedStyle(el, pseudo); } catch { return null; } };
const urls = bg => (String(bg || '').match(/url\((['"]?)(.*?)\1\)/g) || []).map(u => u.replace(/^url\((['"]?)(.*?)\1\)$/, '$2'));
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const rnd = seed => { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; };

/* ═══════════════ the tuning: every number that sets how it moves ═══════════════
   (seconds; degrees; pixels of the page; shares of the window's or the object's height) */
/* The field's flow is the curl of a few slow waves (so it turns the picture about without bunching it up or thinning it
   out): each wave a direction, a length (times the base length), a speed (radians a second), a phase and a strength. Their
   periods run from about 25 to 50 seconds. */
const WAVES = [[0.3, 1.0, 0.16, 0.0, 0.45], [2.1, 1.35, -0.21, 1.7, 0.3], [4.0, 0.8, 0.13, 3.1, 0.35], [5.3, 1.7, 0.24, 4.4, 0.2]];
/* each page's flow: its reach and its waves' base length (shares of the window's height); the sheen's strength (the
   picture's own light and dark read as a relief, lit faintly from a light going round once every two minutes or so) and how
   much of a slope catches it; the broad brightening. The liquid's bands are fine and its sharp slopes need little gain; the
   field's streaks are broad and soft and take more. After dark the sheen is fainter (light on black shows more). */
const FLOW = { field:{ amp:.016, len:.85, relief:.05, gain:12, glow:.025 }, liquid:{ amp:.010, len:.75, relief:.07, gain:3, glow:.015 } };
const DARK_SHEEN = .7;
/* The timetable's liquid swirls in place. A few broad eddies stand in the window, about `gap` apart (shares of the
   window's height; a narrow window counts by its width), neighbours turning opposite ways. Each turns the picture about
   its own middle, most at the middle and less further out (a bell `size` wide), by up to `turn` degrees one way and back:
   two slow sines, the main one a period between `periods`, the other `second` as strong and slower by the golden ratio, so
   no two eddies keep step and none repeats soon. A turn that only depends on the distance from the middle moves the bands
   round without squeezing or spreading them. Reach: about 40 px at a 1080 px window where one eddy has the bands to itself,
   up to about 70 between two that happen to pull the same way; a few pixels a second. `ease`: how long it takes to start.
   `edge`: within this of the window's edge the turning dies away to nothing, so nothing is pulled in from outside the picture. */
const SWIRL = { gap:.62, size:.24, turn:14, periods:[46, 74], second:.3, ease:10, edge:.16 };
/* The field's shimmer: glitter in the grain. Each grain of the canvas is a facet with its own bearing; a light goes round
   (once in `period` seconds) and a facet glints while the light is within a narrow lobe of its bearing (`lobe`: the higher,
   the narrower; 40 is about 20 degrees, so a glint lasts a little over two seconds, swelling and fading smoothly). Only a
   `share` of the grains are facets at all, the brighter the rarer. A soft band where the glitter is stronger drifts across
   (`bandLen` window heights from one to the next, crossing in `bandPeriod` seconds; `band`: how much fainter between).
   `strength`: how far a glint goes toward white (after dark toward lilac, and `dark` as strong). `grain`: a facet's size in
   page pixels (never under one of the canvas's own). */
const GLINT = { strength:.72, dark:.5, lobe:40, period:43, share:.34, grain:1.5, band:.6, bandLen:1.5, bandPeriod:52 };
/* the objects' moves */
const MOVE = {
  beat:  { period:1.45, first:.8, lub:[0, .11, .24, 1], dub:[.27, .09, .26, .55] },      // a bump each: start, rise, fall, how far
  swing: { period:5.6 },                                                                   // a slow pendulum, as far as the frames go (render.py SWING)
  spin:  { turn:11, ease:4 },                                                              // a turn every 11 s
  twist: { turn:40, ease:6 }                                                               // the vine's stem, a turn about itself every 40 s
};
/* the float: the whole object, carried a little, all the time. bob: up and down (a period, a share of its height);
   rock: tipped about its middle (a period, degrees); sway: side to side. Periods that share no beat, so the path never
   closes. The chain hangs from two fixed points and the vine's loop stays where it is: neither floats. */
const FLOAT = {
  heart: { bob:[6.8, .013], rock:[10.3, 1.5], sway:[13.7, .005] },
  star:  { bob:[8, .035] }
};
/* the margins lean toward the mouse: how far at most (the mouse at the window's edge), and how long they take to catch up */
const FOLLOW = { object:12, name:8, lag:.56 };
/* the name's drips. sites: how many places at most; room: the least clear air under a place (px); wait, grow: how long
   nothing happens, then how long a drip takes to lengthen (seconds, between); reach: how long it gets before a drop lets go
   (px, between, for a stem of the least width; a wider one runs longer); stem: half the drip's width, as a share of the
   stroke it hangs from, and the least and most that may be (px); bead: the drop's radius, in stems (between); pinch,
   recoil: the neck closing and the stem drawing back (seconds); gravity, speed: the drop's fall (px/s², px/s at most);
   fall: how far a drop with nothing under it falls before it has faded out (px) */
const DRIP = { sites:6, room:26, wait:[2, 8], grow:[5, 9.5], reach:[20, 38], stem:[.085, 2.8, 5.2], bead:[1.4, 1.65], pinch:.8, recoil:1.1,
               gravity:240, speed:170, fall:230 };

/* ═══════════════ the mouse (never a finger), for the margins only ═══════════════ */
const mouse = { x:0, y:0, on:false };                                // from the window's middle: −1 … 1
const onMouse = e => { if (e.pointerType !== 'mouse') return;
  mouse.x = Math.max(-1, Math.min(1, e.clientX / Math.max(1, innerWidth) * 2 - 1)); mouse.y = Math.max(-1, Math.min(1, e.clientY / Math.max(1, innerHeight) * 2 - 1)); mouse.on = true; };
const offMouse = () => { mouse.on = false; };
/* where the margins have got to, catching up: smoothed twice over, so they set off gently as well as arrive gently */
const lean = { x:0, y:0, x1:0, y1:0 };
function leanStep(dt){
  const k = 1 - Math.exp(-dt / (FOLLOW.lag / 2)), tx = mouse.on ? mouse.x : 0, ty = mouse.on ? mouse.y : 0;
  lean.x1 += (tx - lean.x1) * k; lean.y1 += (ty - lean.y1) * k;
  lean.x += (lean.x1 - lean.x) * k; lean.y += (lean.y1 - lean.y) * k;
  if (!mouse.on && Math.abs(lean.x) + Math.abs(lean.y) + Math.abs(lean.x1) + Math.abs(lean.y1) < 2e-3) lean.x = lean.y = lean.x1 = lean.y1 = 0;
}

/* ═══════════════ the field: the picture, flowing ═══════════════ */
const NV = 8;                                                        // eddies at most (the shader's loop)
const FRAG = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#define FINE
#else
precision mediump float;
#endif
uniform sampler2D tex;
uniform vec2 res, px;            // the canvas in its pixels; page pixels per canvas pixel
uniform vec4 img;                // the picture as the stylesheet lays it (cover): x, y, w, h in page pixels
uniform vec2 texel;              // one of the picture's pixels, in its own coordinates
uniform float t, amp, k, relief, gain, glow, lit;
uniform vec4 w0, w1, w2, w3;     // the waves: direction times length (x, y), speed, phase
uniform vec4 a4;                 // their strengths
#ifdef SWIRL
uniform vec4 vx[${NV}];          // the eddies: middle (page pixels), how fast the turn falls off, the turn now (radians)
uniform float edge;             // how far in from the window's edge they have their full turn (page pixels)
#endif
#ifdef GLINT
uniform vec4 gl4;                // the glitter: strength, the light's bearing, the lobe, the share of grains that are facets
uniform vec4 gb;                 // its band: direction times 2π/length (x, y), phase, depth
uniform vec3 gtint;
uniform float gsize;            // a facet's size, in the canvas's pixels
float hash(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
#endif
/* one wave's share of the flow (the curl of its stream function: across its slope) and of the stream function itself */
vec3 wave(vec4 w, float a, vec2 q){ float ph = dot(w.xy, q) + w.z * t + w.w; return vec3(vec2(w.y, -w.x) * (a * cos(ph)), a * sin(ph)); }
/* past the picture's edge it is read folded back (a mirror), so what the flow pulls in from outside is more of the same and
   never a smear of the last row */
vec2 fold(vec2 uv){ return 1.0 - abs(1.0 - abs(uv)); }
float lum(vec2 uv){ return dot(texture2D(tex, fold(uv)).rgb, vec3(.3, .59, .11)); }
void main(){
  vec2 p0 = vec2(gl_FragCoord.x, res.y - gl_FragCoord.y) * px, p = p0;
#ifdef SWIRL
  /* (toward the window's edges the turning dies away, so the picture's own edge stays at the edge) */
  vec2 rim = min(p0, res * px - p0) / edge;
  float hold = smoothstep(0.0, 1.0, rim.x) * smoothstep(0.0, 1.0, rim.y);
  for (int i = 0; i < ${NV}; i++){
    vec2 d = p - vx[i].xy;
    float a = vx[i].w * hold * exp(-dot(d, d) * vx[i].z);
    float sn = sin(a);
    float co = cos(a);
    p = vx[i].xy + vec2(co * d.x - sn * d.y, sn * d.x + co * d.y);
  }
#endif
  vec2 q = p * k;
  vec3 s = wave(w0, a4.x, q) + wave(w1, a4.y, q) + wave(w2, a4.z, q) + wave(w3, a4.w, q);
  vec2 uv = (p + s.xy * amp - img.xy) / img.zw;
  vec3 c = texture2D(tex, fold(uv)).rgb;
  if (relief > 0.0){
    /* the sheen: the picture's slopes (light against dark, over a few of its pixels) catch a light going slowly round */
    vec2 e = texel * 3.0;
    vec2 g = vec2(lum(uv + vec2(e.x, 0.)) - lum(uv - vec2(e.x, 0.)), lum(uv + vec2(0., e.y)) - lum(uv - vec2(0., e.y)));
    float h = clamp(dot(g, vec2(cos(lit), sin(lit))) * gain, 0.0, 1.0);
    c += relief * h * h * (vec3(1.0) - c * .35);
  }
  c *= 1.0 + glow * s.z;         // and a broad, slow brightening that drifts with the flow
#if defined(GLINT) && defined(FINE)
  /* the glitter: this grain's bearing against the light's, and whether it is a facet at all */
  vec2 cell = floor(gl_FragCoord.xy / gsize);
  float lobe = pow(max(0.0, cos(6.2831853 * hash(cell) - gl4.y)), gl4.z);
  float facet = smoothstep(1.0 - gl4.w, 1.0, hash(cell + 91.7));
  float band = 1.0 - gb.w * (.5 + .5 * cos(dot(p0, gb.xy) - gb.z));
  c += gl4.x * lobe * facet * facet * band * (gtint - c * .25);
#endif
  gl_FragColor = vec4(c, 1.0);
}`;

/* where the eddies stand in a window W by H, and how each turns: a loose grid, each a little off its place */
function eddies(W, H){
  const U = Math.min(H, W / 1.1), g = SWIRL.gap * U, sig = SWIRL.size * U, r = rnd(5), out = [];
  let nx = Math.max(1, Math.round(W / g)), ny = Math.max(1, Math.round(H / g));
  while (nx * ny > NV){ if (nx >= ny) nx--; else ny--; }
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++){
    const jx = (r() - .5) * .36 + (nx > 1 ? (j % 2 ? .13 : -.13) : 0), jy = (r() - .5) * .36, m = SWIRL.edge * U * 1.5;
    out.push({ x:Math.max(Math.min(m, W / 2), Math.min(W - m, (i + .5 + jx) * W / nx)), y:Math.max(Math.min(m, H / 2), Math.min(H - m, (j + .5 + jy) * H / ny)), k:1 / (2 * sig * sig), sense:(i + j) % 2 ? -1 : 1,
               period:SWIRL.periods[0] + (SWIRL.periods[1] - SWIRL.periods[0]) * r(), ph:r() * 6.2832 });
  }
  return out;
}
/* an eddy's turn at time T (radians): it starts from nothing, at rest, and winds one way and back for good */
const eddyTurn = (e, T) => { const w = 2 * Math.PI / e.period;
  return e.sense * SWIRL.turn * Math.PI / 180 * smooth(0, SWIRL.ease, T) * ((1 - SWIRL.second) * Math.sin(w * T) + SWIRL.second * Math.sin(w * T / 1.618 + e.ph)); };

function makeField(canvas){
  let G = null, tex = null, img = null, url = '', live = false, T = 0, gen = 0, box = null, texW = 1, texH = 1, ed = [];
  const kind = PG === 'timetable' ? 'liquid' : 'field';
  const vx = new Float32Array(NV * 4);
  const pick = () => {
    const cs = css(document.body, '::before');
    if (!cs || cs.display === 'none' || cs.content === 'none') return '';
    return urls(cs.backgroundImage).filter(u => !/grain\./.test(u)).pop() || '';
  };
  const measure = () => {
    const cs = css(document.body, '::before');
    const bw = cs ? parseFloat(cs.width) || innerWidth : innerWidth, bh = cs ? parseFloat(cs.height) || innerHeight : innerHeight;
    const sc = Math.max(bw / texW, bh / texH), dw = texW * sc, dh = texH * sc;
    box = [(bw - dw) / 2, (bh - dh) / 2, dw, dh];
    if (kind === 'liquid') ed = eddies(bw, bh);
  };
  const hide = () => { live = false; canvas.classList.add('ac-wait'); root.classList.remove('ac-live'); };
  /* the context is made once and kept while the canvas is (Animation off and on again reuses it: a canvas whose context has
     been let go can't have another); the picture's texture only while it flows */
  function gl(){
    if (!G){
      try { G = FX.gl(canvas, (kind === 'liquid' ? '#define SWIRL\n' : '#define GLINT\n') + FRAG); } catch (e) { G = null; }
      if (!G) return null;
      const g = G.gl;
      g.uniform1i(G.u('tex'), 0);
      WAVES.forEach((w, i) => g.uniform4f(G.u('w' + i), Math.cos(w[0]) * w[1], Math.sin(w[0]) * w[1], w[2], w[3]));
      const tot = WAVES.reduce((s, w) => s + w[4] * w[1], 0) * .8;      // (so the flow's reach comes out about amp at its most)
      g.uniform4f(G.u('a4'), WAVES[0][4] / tot, WAVES[1][4] / tot, WAVES[2][4] / tot, WAVES[3][4] / tot);
      canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); hide(); G = null; tex = null; img = null; url = ''; }, { once:true });
    }
    if (!tex){
      const g = G.gl;
      tex = g.createTexture(); g.bindTexture(g.TEXTURE_2D, tex);
      [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]].forEach(a => g.texParameteri(g.TEXTURE_2D, a[0], a[1]));
    }
    return G;
  }
  function load(){
    const u = pick();
    if (!u){ hide(); url = ''; return; }
    if (u === url) return;
    url = u; hide(); T = 0;
    const my = ++gen, im = new Image(); im.decoding = 'async';
    im.onload = () => {
      if (my !== gen || !gl()) return;
      const g = G.gl; g.bindTexture(g.TEXTURE_2D, tex);
      try { g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, im); } catch (e) { return; }
      img = im; texW = im.naturalWidth; texH = im.naturalHeight; measure();
      draw();
      canvas.classList.remove('ac-wait');
      /* the stylesheet's picture lies over this canvas until it gives way, so the canvas can fade in (fx.js) unseen beneath it;
         it gives way only once the canvas is whole, or the page would show through for a moment */
      const fading = canvas.getAnimations ? canvas.getAnimations().map(a => a.finished.catch(() => {})) : [];
      Promise.all(fading).then(() => { if (my === gen && img === im){ root.classList.add('ac-live'); live = true; } });
    };
    im.src = u;
  }
  function draw(){
    if (!G || !img) return;
    const g = G.gl, f = FLOW[kind], dk = FX.dark(), H = canvas.clientHeight || innerHeight, W = canvas.clientWidth || innerWidth;
    const e = smooth(0, 6, T);                                       // the flow and the sheen ease in from nothing over six seconds
    g.uniform2f(G.u('res'), canvas.width, canvas.height);
    g.uniform2f(G.u('px'), W / canvas.width, H / canvas.height);
    g.uniform4f(G.u('img'), box[0], box[1], box[2], box[3]);
    g.uniform2f(G.u('texel'), 1 / texW, 1 / texH);
    g.uniform1f(G.u('t'), T);
    g.uniform1f(G.u('amp'), f.amp * H * e);
    g.uniform1f(G.u('k'), 2 * Math.PI / (f.len * H));
    g.uniform1f(G.u('relief'), f.relief * (dk ? DARK_SHEEN : 1) * e);
    g.uniform1f(G.u('gain'), f.gain);
    g.uniform1f(G.u('glow'), f.glow * (dk ? DARK_SHEEN : 1) * e);
    g.uniform1f(G.u('lit'), 2.2 + T * .05);
    if (kind === 'liquid'){
      vx.fill(0);
      ed.forEach((d, i) => { vx[i * 4] = d.x; vx[i * 4 + 1] = d.y; vx[i * 4 + 2] = d.k; vx[i * 4 + 3] = eddyTurn(d, T); });
      g.uniform4fv(G.u('vx[0]'), vx); g.uniform1f(G.u('edge'), SWIRL.edge * Math.min(H, W / 1.1));
    } else {
      const kb = 2 * Math.PI / (GLINT.bandLen * H);
      g.uniform4f(G.u('gl4'), GLINT.strength * (dk ? GLINT.dark : 1) * e, 2 * Math.PI * T / GLINT.period, GLINT.lobe, GLINT.share);
      g.uniform4f(G.u('gb'), kb * .82, kb * .57, 2 * Math.PI * T / GLINT.bandPeriod, GLINT.band);
      if (dk) g.uniform3f(G.u('gtint'), .86, .8, 1); else g.uniform3f(G.u('gtint'), 1, 1, 1);
      g.uniform1f(G.u('gsize'), Math.max(1, Math.min(2, GLINT.grain * canvas.width / W)));
    }
    G.draw();
  }
  return {
    start(){ load(); },
    frame(dt){ if (!url) return; if (live) T += dt; if (img) draw(); },
    resize(){ if (img) measure(); if (G) draw(); },
    env(){ load(); },
    stop(){ gen++; hide(); url = ''; img = null; if (G && tex){ try { G.gl.deleteTexture(tex); } catch {} } tex = null; },
    dispose(){ this.stop(); if (G){ try { G.lose(); } catch {} } G = null; },
    info: () => ({ live, url, kind, T:+T.toFixed(2), canvas:[canvas.width, canvas.height], tex:[texW, texH], eddies:ed.map(d => [Math.round(d.x), Math.round(d.y), +(eddyTurn(d, T) * 180 / Math.PI).toFixed(2)]) })
  };
}

/* ═══════════════ the object: rendered frames, chosen and blended ═══════════════ */
const bump = (u, b) => { const x = u - b[0]; if (x <= 0 || x >= b[1] + b[2]) return 0;
  return b[3] * (x < b[1] ? Math.pow(Math.sin(Math.PI / 2 * x / b[1]), 2) : Math.pow(Math.cos(Math.PI / 2 * (x - b[1]) / b[2]), 2)); };
/* how far round a turning thing has got at time T, starting from rest and reaching its speed over `ease` seconds */
const turned = (T, deg, secs, ease) => { const w = deg / secs; return w * (T < ease ? T * T / (2 * ease) : T - ease / 2); };
/* a canvas in a margin, carried: put (x, y) pixels from its place and tipped `deg` about a point of its own */
function carry(cv, x, y, deg, last){
  const key = Math.round(x * 20) + ':' + Math.round(y * 20) + ':' + Math.round((deg || 0) * 200);
  if (key === last) return last;
  cv.style.transform = key === '0:0:0' ? '' : 'translate3d(' + x.toFixed(2) + 'px,' + y.toFixed(2) + 'px,0)' + (deg ? ' rotate(' + deg.toFixed(3) + 'deg)' : '');
  return key;
}

function makeObject(){
  let name = '', pack = null, cv = null, x = null, T = 0, live = false, gen = 0, place = null, lastKey = '', lastAt = '', want = [];
  const cache = new Map(), pending = new Map();
  const still = () => {
    const cs = css(document.body, '::after');
    if (!cs || cs.display === 'none') return null;
    const u = urls(cs.backgroundImage)[0] || '', m = u.match(/\/images\/acid\/(heart|chain|star|thorns)\.webp/);
    return m ? { name:m[1], cs } : null;
  };
  /* where the stylesheet shows the still (a box, the picture contained in it, centred), and so where the frames' canvas goes */
  function layout(){
    const s = still(); if (!s || !pack || !cv) return false;
    const cs = s.cs, H = pack.head, vw = root.clientWidth || innerWidth;
    const w = parseFloat(cs.width), h = parseFloat(cs.height), top = parseFloat(cs.top);
    let left = parseFloat(cs.left); if (!isFinite(left)) left = vw - parseFloat(cs.right) - w;
    if (!(w > 0 && h > 0) || !isFinite(top) || !isFinite(left)) return false;
    /* the picture contained in the box, then its edges put on whole pixels (as Chrome paints it) */
    const ar = H.px ? H.px[0] / H.px[1] : H.still[2] / H.still[3], tw = Math.min(w, h * ar), th = tw / ar, tx = left + (w - tw) / 2, ty = top + (h - th) / 2;
    const ix = Math.round(tx), iy = Math.round(ty), iw = Math.round(tx + tw) - ix, ih = Math.round(ty + th) - iy;
    const q = iw / H.still[2], qy = ih / H.still[3];                 // page pixels per frame pixel, across and down (a hair apart: whole pixels)
    const r = [ix - H.still[0] * q, iy - H.still[1] * qy, H.W * q, H.H * qy];
    /* the canvas on whole pixels, a whole number of its own to each (a canvas at a fraction is moved onto the pixels when it's
       shown, and the picture with it), and the frames drawn at the fraction inside it, where the still lies */
    const dpr = devicePixelRatio || 1, sd = Math.min(dpr, Math.max(1, 1 / q));      // never finer than the frames themselves
    const L = Math.floor(r[0]), Tp = Math.floor(r[1]), cssW = Math.ceil(r[0] + r[2]) - L, cssH = Math.ceil(r[1] + r[3]) - Tp;
    const cw = Math.max(1, Math.round(cssW * sd)), ch = Math.max(1, Math.round(cssH * sd));
    if (cv.width !== cw || cv.height !== ch){ cv.width = cw; cv.height = ch; }
    cv.style.left = L + 'px'; cv.style.top = Tp + 'px'; cv.style.width = cssW + 'px'; cv.style.height = cssH + 'px';
    cv.style.transformOrigin = (ix + iw / 2 - L).toFixed(1) + 'px ' + (iy + ih / 2 - Tp).toFixed(1) + 'px';      // (the float tips it about the still's middle)
    const sc = cw / cssW;
    place = { r, q, qy, s:sc, ix, iy, ih, dx:(r[0] - L) * sc, dy:(r[1] - Tp) * sc, w:r[2] * sc, h:r[3] * sc };
    lastKey = '';
    return true;
  }
  /* the frames: fetched once, each decoded when it's about to be needed and let go when it's well past */
  async function open(n){
    const res = await fetch('/images/acid/' + n + '-anim.bin' + V);
    if (!res.ok) throw new Error('pack ' + res.status);
    const buf = await res.arrayBuffer(), dv = new DataView(buf);
    if (dv.getUint32(0) !== 0x41434631) throw new Error('pack');
    const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, dv.getUint32(4, true))));
    if (!MOVE[head.kind]) throw new Error('pack kind');
    const N = head.frames.length;
    const keep = head.kind === 'beat' || head.kind === 'swing' ? N : head.kind === 'spin' ? 12 : 6;   // the short ones all at once
    /* the frames of a swing in the order of their angles (the still, the middle one, is stored first) */
    const order = head.angles && head.kind === 'swing' ? head.angles.map((a, i) => [a, i]).sort((a, b) => a[0] - b[0]).map(p => p[1]) : head.frames.map((f, i) => i);
    return { head, buf, N, keep, order };
  }
  /* each frame decoded at about the size it's drawn (a small window: smaller, to spare memory); if the window grows or shrinks
     a good deal, the frames are decoded again at the new size as they come round, the old ones serving until then */
  const decK = () => { const k = place ? place.q * place.s : 1; return k < .8 ? k : 1; };
  const close = c => { if (c && c.bm && c.bm.close) c.bm.close(); };
  function decode(i){
    const c = cache.get(i), kd = decK();
    if (pending.has(i) || !pack || (c && Math.abs(c.kd / kd - 1) < .1)) return;
    const f = pack.head.frames[i], my = gen;
    const blob = new Blob([new Uint8Array(pack.buf, f[0], f[1])], { type:'image/webp' });
    const opt = kd < 1 ? { resizeWidth:Math.max(1, Math.round(f[4] * kd)), resizeHeight:Math.max(1, Math.round(f[5] * kd)), resizeQuality:'high' } : undefined;
    const p = (opt ? createImageBitmap(blob, opt).catch(() => createImageBitmap(blob)) : createImageBitmap(blob)).then(b => {      // (a browser that won't resize: whole)
      pending.delete(i);
      if (my !== gen){ b.close && b.close(); return; }
      close(cache.get(i)); cache.set(i, { bm:b, kd });
      while (cache.size > pack.keep){                       // let go of the one furthest from what's wanted
        let worst = -1, wd = -1;
        for (const j of cache.keys()){ const d = want.length ? Math.min(...want.map(w => Math.min(Math.abs(w - j), pack.N - Math.abs(w - j)))) : 0; if (d > wd){ wd = d; worst = j; } }
        close(cache.get(worst)); cache.delete(worst);
      }
    }, () => { pending.delete(i); });
    pending.set(i, p);
  }
  function ask(list){
    want = list;
    for (const i of list){ if (pending.size >= 3) break; decode(i); }
  }
  /* what to show at time T: two frames (by index) and how much of the second */
  function pose(){
    const H = pack.head, N = pack.N, m = MOVE[H.kind];
    if (H.kind === 'beat'){
      const u = T < m.first ? -1 : (T - m.first) % m.period;
      const s = Math.min(1, bump(u, m.lub) + bump(u, m.dub)), at = s * (N - 1), i = Math.min(N - 2, Math.floor(at));
      return { a:i, b:i + 1, f:at - i, ahead:[] };
    }
    if (H.kind === 'swing'){
      const amp = smooth(0, m.period * 1.2, T), th = amp * Math.sin(2 * Math.PI * T / m.period);       // -1 … 1 of the frames' reach
      const at = (th + 1) / 2 * (N - 1), i = Math.min(N - 2, Math.floor(at));
      return { a:pack.order[i], b:pack.order[i + 1], f:at - i, ahead:[] };
    }
    /* a spin or a twist: round and round through the frames, which cover a part of a turn that looks the same as the next */
    const deg = turned(T, 360, m.turn, m.ease), at = ((deg % H.turn) + H.turn) % H.turn / H.turn * N, i = Math.floor(at) % N;
    return { a:i, b:(i + 1) % N, f:at - Math.floor(at), ahead:(H.kind === 'spin' ? [1, 2, 3, 4, 5, 6, 7] : [1, 2, 3]).map(k => (i + k) % N) };
  }
  function draw(force){
    if (!pack || !cv || !place) return false;
    const P = pose(), A = (cache.get(P.a) || {}).bm, B = P.f > .002 ? (cache.get(P.b) || {}).bm : null;
    ask([P.a, P.b].concat(P.ahead));
    if (!A || (P.f > .002 && !B)) return false;                      // (not decoded yet: what's on the canvas stays a moment longer)
    const key = P.a + ':' + P.b + ':' + Math.round(P.f * 96);
    if (!force && key === lastKey) return true;
    lastKey = key;
    const H = pack.head, k = place.q * place.s, ky = place.qy * place.s;
    x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over';
    x.clearRect(0, 0, cv.width, cv.height);
    x.translate(place.dx, place.dy); x.scale(k, ky);
    const put = (bm, i) => { const f = H.frames[i]; x.drawImage(bm, f[2], f[3], f[4], f[5]); };
    /* two frames blended evenly: the first at (1 - f), the second added on at f (both premultiplied), so where they agree the
       picture is exactly either, and nothing goes thin or heavy at the edges halfway */
    x.globalAlpha = B ? 1 - P.f : 1; put(A, P.a);
    if (B){ x.globalCompositeOperation = 'lighter'; x.globalAlpha = P.f; put(B, P.b); }
    x.globalAlpha = 1; x.globalCompositeOperation = 'source-over';
    return true;
  }
  /* the float and the lean: the canvas itself is moved (the compositor's work; nothing is drawn again) */
  function carried(){
    const f = FLOAT[name], w = 2 * Math.PI;
    let dx = lean.x * FOLLOW.object, dy = lean.y * FOLLOW.object, deg = 0;
    if (f && place){
      if (f.bob) dy -= f.bob[1] * place.ih * Math.sin(w * T / f.bob[0]) * smooth(0, f.bob[0] / 2, T);
      if (f.sway) dx += f.sway[1] * place.ih * Math.sin(w * T / f.sway[0] + 1.3) * smooth(0, f.sway[0] / 2, T);
      if (f.rock) deg = f.rock[1] * Math.sin(w * T / f.rock[0]) * smooth(0, f.rock[0] / 2, T);
    }
    lastAt = carry(cv, dx, dy, deg, lastAt);
  }
  async function start(){
    const s = still(); if (!s || s.name === name) return;
    stop(); name = s.name; const my = ++gen;
    try {
      const p = await open(name); if (my !== gen) return;
      pack = p;
      cv = document.createElement('canvas'); cv.className = 'ac-obj ac-wait'; cv.setAttribute('aria-hidden', 'true');
      root.appendChild(cv); x = cv.getContext('2d');
      if (!x || !layout()) throw new Error('layout');
      x.imageSmoothingEnabled = true; x.imageSmoothingQuality = 'high';
      /* what it needs before it takes over: the short ones all their frames, the long ones the first few */
      const first = pack.keep >= pack.N ? pack.head.frames.map((f, i) => i) : pack.head.kind === 'spin' ? [0, 1, 2, 3, 4, 5, 6, 7] : [0, 1, 2, 3];
      first.forEach(decode);
      await Promise.all(first.map(i => pending.get(i)).filter(Boolean));
      if (my !== gen || !cache.has(0)) throw new Error('frames');
      T = 0;
      draw(true);
      /* the canvas fades in over the still, showing the still's own picture, and then the still steps aside and the clock starts */
      cv.classList.remove('ac-wait');
      const fading = cv.getAnimations ? cv.getAnimations().map(a => a.finished.catch(() => {})) : [];
      await Promise.all(fading);
      if (my !== gen) return;
      root.classList.add('ac-objlive'); live = true;
    } catch (e) { if (my === gen) stop(); }
  }
  function stop(){
    gen++; live = false; name = '';
    root.classList.remove('ac-objlive');
    if (cv) cv.remove();
    cv = x = null; pack = null; place = null; lastKey = ''; lastAt = '';
    cache.forEach(close); cache.clear(); pending.clear();
  }
  return {
    start,
    frame(dt){ if (!live) return; T += dt; draw(false); carried(); },
    resize(){
      const s = still();
      if (!s){ if (name) stop(); return; }                           // (narrower than 1200 px the stylesheet leaves the heart, star and vine out)
      if (s.name !== name){ start(); return; }
      if (layout()) draw(true);
    },
    stop,
    info: () => ({ name, live, kind:pack && pack.head.kind, frames:pack && pack.N, decoded:cache.size, at:cv ? cv.style.transform : '',
                   decodedMB:+([...cache.values()].reduce((t, c) => t + (c.bm.width || 0) * (c.bm.height || 0) * 4, 0) / 1048576).toFixed(1),
                   canvas:cv ? [cv.width, cv.height] : null, packKB:pack ? Math.round(pack.buf.byteLength / 1024) : 0 })
  };
}

/* ═══════════════ the name in the left margin: poured, and dribbling ═══════════════ */
/* The stylesheet shows the name as a mask filled with a colour (html::before). Here the same mask is drawn on a canvas in the
   same place and colour, and drips are drawn under it in that colour: a drip grows out of the underside of a letter,
   lengthens, its neck closes, a drop lets go and falls, onto the letter below if there is one (where it is taken up), and
   the stem draws back to a bead that the next drip grows from. Where: read off the mask itself, once (the undersides with
   a thick stroke above and clear air below), so a name poured again needs nothing changed here. */
function makeName(){
  let cv = null, x = null, im = null, url = '', live = false, gen = 0, lay = null, tint = null, col = '', found = null, sites = [], lastAt = '';
  const pick = () => {
    const cs = css(root, '::before');
    if (!cs || cs.display === 'none' || cs.content === 'none' || !cs.content) return null;
    const u = urls(cs.maskImage || cs.webkitMaskImage)[0];
    return u ? { u, cs } : null;
  };
  /* the undersides of the letters, read from the mask at a quarter of its size: for each, where it is lowest, how thick the
     stroke above it is and how much clear air lies below (to the next letter, or none below at all) */
  function undersides(img){
    const K = 4, W = Math.max(4, Math.round(img.naturalWidth / K)), H = Math.max(4, Math.round(img.naturalHeight / K));
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const g = c.getContext('2d', { willReadFrequently:true }); g.drawImage(img, 0, 0, W, H);
    let d; try { d = g.getImageData(0, 0, W, H).data; } catch (e) { return []; }
    const on = (px, py) => px >= 0 && px < W && py >= 0 && py < H && d[(py * W + px) * 4 + 3] > 127;
    const runs = [];                                                 // an underside: a run of columns whose lowest filled pixel steps by one at most
    let open = [];
    for (let px = 0; px < W; px++){
      const here = [];
      for (let py = 1; py < H; py++){
        if (!on(px, py) || on(px, py + 1)) continue;
        let thick = 0; while (thick < 40 && on(px, py - thick)) thick++;
        let air = 1; while (py + air < H && !on(px, py + air)) air++;
        here.push({ x:px, y:py, thick, air:py + air >= H ? 1e4 : air - 1 });
      }
      const next = [];
      for (const p of here){
        const r = open.find(o => !o.taken && Math.abs(o.pts[o.pts.length - 1].y - p.y) <= 1);
        if (r){ r.pts.push(p); r.taken = true; next.push(r); } else { const nr = { pts:[p], taken:true }; runs.push(nr); next.push(nr); }
      }
      next.forEach(r => { r.taken = false; }); open = next;
    }
    const out = [];
    for (const r of runs){
      if (r.pts.length < 5) continue;
      /* its lowest stretch, and the middle of that; not at the very ends of the run */
      const inner = r.pts.slice(1, -1), low = Math.max(...inner.map(p => p.y)), at = inner.filter(p => p.y >= low);
      const p = at[Math.floor(at.length / 2)];
      if (p.thick < 4 || p.air < 4) continue;
      out.push({ x:(p.x + .5) * K, y:(p.y + 1) * K, thick:p.thick * K, air:p.air >= 1e4 ? Infinity : p.air * K, wide:r.pts.length * K });
    }
    return out;
  }
  /* which of them drip: the ones with the most room, spread out along the name */
  function choose(all, s, h){
    const ok = all.filter(c => c.air * s >= DRIP.room && c.thick * s >= 7 && c.wide * s >= 9)
      .map(c => Object.assign({ score:Math.min(c.air * s, 70) + (c.air === Infinity ? 26 : 0) + Math.min(c.wide * s, 40) * .4 }, c)).sort((a, b) => b.score - a.score);
    const got = [], apart = Math.max(40, h / (DRIP.sites + 1) * .8);
    for (const c of ok){ if (got.length >= DRIP.sites) break; if (got.every(o => Math.hypot((o.x - c.x) * s, (o.y - c.y) * s) >= apart)) got.push(c); }
    return got;
  }
  function layout(){
    const pk = pick(); if (!pk || !im || !cv) return false;
    const cs = pk.cs, w = parseFloat(cs.width), h = parseFloat(cs.height), left = parseFloat(cs.left), top = parseFloat(cs.top);
    if (!(w > 0 && h > 0) || !isFinite(left) || !isFinite(top)) return false;
    /* the mask contained in its box and centred, its edges on whole pixels (as the stylesheet paints it) */
    const ar = im.naturalWidth / im.naturalHeight, tw = Math.min(w, h * ar), th = tw / ar, tx = left + (w - tw) / 2, ty = top + (h - th) / 2;
    const ix = Math.round(tx), iy = Math.round(ty), iw = Math.round(tx + tw) - ix, ih = Math.round(ty + th) - iy;
    const pad = 14, sd = Math.min(devicePixelRatio || 1, 2);
    const cssW = iw + 2 * pad, cssH = Math.min(ih + DRIP.fall, Math.max(ih, innerHeight - iy)) + 2 * pad;
    cv.width = Math.round(cssW * sd); cv.height = Math.round(cssH * sd);
    cv.style.left = (ix - pad) + 'px'; cv.style.top = (iy - pad) + 'px'; cv.style.width = cssW + 'px'; cv.style.height = cssH + 'px';
    col = cs.backgroundColor || '#7656ee';
    /* the name itself, in its colour, drawn once */
    tint = document.createElement('canvas'); tint.width = Math.max(1, Math.round(iw * sd)); tint.height = Math.max(1, Math.round(ih * sd));
    const g = tint.getContext('2d'); g.imageSmoothingQuality = 'high';
    g.fillStyle = col; g.fillRect(0, 0, tint.width, tint.height); g.globalCompositeOperation = 'destination-in'; g.drawImage(im, 0, 0, tint.width, tint.height);
    const s = ih / im.naturalHeight, floor = cssH - pad;             // page pixels per mask pixel; where the canvas ends
    lay = { pad, sd, iw, ih, s, floor };
    /* the drips keep their state through a resize where they can (the same places), and start afresh otherwise */
    const old = sites; let n = 0;
    sites = choose(found || (found = undersides(im)), s, ih).map(c => {
      const r = rnd(977 + Math.round(c.x) * 31 + Math.round(c.y) * 17 + n++), U = (a, b) => a + (b - a) * r();
      const prev = old.find(o => o.cx === c.x && o.cy === c.y);
      const st = { cx:c.x, cy:c.y, x:pad + c.x * s, y:pad + c.y * s - .5, room:c.air === Infinity ? Infinity : c.air * s, r, U, a:Math.max(DRIP.stem[1], Math.min(DRIP.stem[2], c.thick * s * DRIP.stem[0])) * U(.92, 1.08),
                   phase:'wait', t:0, dur:U(.5, DRIP.wait[1] + DRIP.grow[0]), L:0, from:0, go:0, b:0, n:0, drops:[] };
      if (prev){ ['phase', 't', 'dur', 'L', 'from', 'go', 'b', 'n', 'bead'].forEach(k => { st[k] = prev[k]; }); st.go = Math.min(st.go, reachFor(st)); }
      return st;
    });
    return true;
  }
  const reachFor = st => Math.min(st.U(DRIP.reach[0], DRIP.reach[1]) * Math.sqrt(st.a / DRIP.stem[1]), st.room - 5);
  /* a drip's outline: out of the letter's edge with a small fillet either side, down a stem that narrows to a neck, and a
     round bead at the end. L: its length; a: half its width at the root; n: half the neck; b: the bead's radius */
  function dripPath(g, px, py, L, a, n, b){
    if (L < .6) return;
    b = Math.max(.5, Math.min(b, L * .36)); const f = Math.min(a * 1.15, L * .26), cy = py + L - b, ny = Math.max(py + f, cy - b * .95);
    g.moveTo(px - a - f, py - 2);
    g.bezierCurveTo(px - a - f * .4, py, px - a, py + f * .45, px - a, py + f);
    g.bezierCurveTo(px - a, py + f + (ny - py - f) * .6, px - n, ny - (ny - py - f) * .35, px - n, ny);
    g.bezierCurveTo(px - n, cy - b * .5, px - b, cy - b * .6, px - b, cy);
    g.arc(px, cy, b, Math.PI, 0, true);
    g.bezierCurveTo(px + b, cy - b * .6, px + n, cy - b * .5, px + n, ny);
    g.bezierCurveTo(px + n, ny - (ny - py - f) * .35, px + a, py + f + (ny - py - f) * .6, px + a, py + f);
    g.bezierCurveTo(px + a, py + f * .45, px + a + f * .4, py, px + a + f, py - 2);
    g.closePath();
  }
  function step(st, dt){
    st.t += dt;
    if (st.phase === 'wait'){
      if (st.t >= st.dur){ st.phase = 'grow'; st.t = 0; st.dur = st.U(DRIP.grow[0], DRIP.grow[1]); st.from = st.L; st.go = reachFor(st); st.bead = st.a * st.U(DRIP.bead[0], DRIP.bead[1]); }
    } else if (st.phase === 'grow'){
      const g = Math.min(1, st.t / st.dur), e = Math.pow(g, 1.7);     // slowly at first, quicker as it gets heavier
      st.L = st.from + (st.go - st.from) * e; st.b = st.bead * (.5 + .5 * g); st.n = st.a * (1 - .2 * g);
      if (g >= 1){ st.phase = 'pinch'; st.t = 0; }
    } else if (st.phase === 'pinch'){
      const q = Math.min(1, st.t / DRIP.pinch);
      st.L = st.go + 4 * q; st.b = st.bead; st.n = st.a * .8 * (1 - q * q);
      if (q >= 1){
        /* the drop lets go; the stem is left ending where the neck was, and draws back to a bead */
        st.drops.push({ y:st.y + st.L - st.bead, v:26, r:st.bead, from:st.y + st.L - st.bead, a:1, land:isFinite(st.room) ? st.y + st.room : Infinity });
        st.phase = 'recoil'; st.t = 0; st.from = Math.max(2, st.L - 2 * st.bead); st.rest = st.go * st.U(.08, .3);
      }
    } else if (st.phase === 'recoil'){
      const q = Math.min(1, st.t / DRIP.recoil), e = 1 - Math.pow(1 - q, 3);
      st.L = st.from + (st.rest - st.from) * e; st.n = st.a * (.12 + .88 * e); st.b = st.a * (.2 + .7 * e);      // a point where the neck closed, rounding off as it draws back
      if (q >= 1){ st.phase = 'wait'; st.t = 0; st.dur = st.U(DRIP.wait[0], DRIP.wait[1]); }
    }
    for (const d of st.drops){
      d.v = Math.min(DRIP.speed, d.v + DRIP.gravity * dt); d.y += d.v * dt;
      if (d.y > d.land + d.r * .4) d.a -= dt / .16;                                        // taken up by the letter it lands on
      else if (d.land === Infinity) d.a = 1 - smooth(DRIP.fall * .45, DRIP.fall, d.y - d.from);      // nothing under it: it fades as it falls
      if (d.y + d.r > lay.floor) d.a = Math.min(d.a, Math.max(0, (lay.floor + d.r - d.y) / (2 * d.r)));
    }
    st.drops = st.drops.filter(d => d.a > .01);
  }
  function draw(){
    if (!cv || !lay || !tint) return;
    const sd = lay.sd;
    x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; x.clearRect(0, 0, cv.width, cv.height);
    x.drawImage(tint, Math.round(lay.pad * sd), Math.round(lay.pad * sd));
    x.setTransform(sd, 0, 0, sd, 0, 0); x.fillStyle = col;
    x.beginPath();
    for (const st of sites) dripPath(x, st.x, st.y, st.L, st.a, st.n, st.b);
    x.fill();
    for (const st of sites) for (const d of st.drops){
      const k = d.v / DRIP.speed;
      x.globalAlpha = Math.max(0, Math.min(1, d.a)); x.beginPath(); x.ellipse(st.x, d.y, d.r * (1 - .1 * k), d.r * (1 + .28 * k), 0, 0, 2 * Math.PI); x.fill();
    }
    x.globalAlpha = 1;
  }
  function start(){
    const pk = pick();
    if (!pk){ if (url) stop(); return; }
    if (pk.u === url){ if (im && layout()) draw(); return; }
    stop(); url = pk.u; const my = ++gen, img = new Image(); img.decoding = 'async';
    img.onload = async () => {
      if (my !== gen) return;
      im = img; found = null; sites = [];
      cv = document.createElement('canvas'); cv.className = 'ac-obj ac-name ac-wait'; cv.setAttribute('aria-hidden', 'true');
      root.appendChild(cv); x = cv.getContext('2d');
      if (!x || !layout()){ stop(); return; }
      draw();
      /* as the object's: it fades in over the stylesheet's own name, the same picture, and then that one steps aside */
      cv.classList.remove('ac-wait');
      const fading = cv.getAnimations ? cv.getAnimations().map(a => a.finished.catch(() => {})) : [];
      await Promise.all(fading);
      if (my !== gen) return;
      root.classList.add('ac-namelive'); live = true;
    };
    img.src = pk.u;
  }
  function stop(){
    gen++; live = false; url = ''; im = null; lay = null; tint = null; found = null; sites = []; lastAt = '';
    root.classList.remove('ac-namelive');
    if (cv) cv.remove();
    cv = x = null;
  }
  return {
    start, stop,
    frame(dt){ if (!live) return; for (const st of sites) step(st, dt); draw(); lastAt = carry(cv, lean.x * FOLLOW.name, lean.y * FOLLOW.name, 0, lastAt); },
    resize: start,
    info: () => ({ live, url:url.split('/').pop(), at:cv ? cv.style.transform : '', canvas:cv ? [cv.width, cv.height] : null, scale:lay ? +lay.s.toFixed(3) : 0,
                   sites:sites.map(s => ({ x:Math.round(s.x), y:Math.round(s.y), room:isFinite(s.room) ? Math.round(s.room) : -1, phase:s.phase, L:+s.L.toFixed(1), drops:s.drops.length })) })
  };
}

FX.scenes.acid = {
  /* the field is drawn at about its own picture's fineness (1600 × 900; the liquid's 1920 × 1080): finer would only blur the
     same pixels further, and a big window doesn't pay for pixels nobody sees */
  dpr:1, fps:30,
  get maxPx(){ return PG === 'timetable' ? 2.1e6 : 1.5e6; },
  create(canvas, env){
    canvas.classList.add('ac-wait');                                 // (hidden until it has drawn the still: the stylesheet's picture shows till then)
    const field = makeField(canvas), obj = makeObject(), name = makeName();
    let on = false, rz = 0;
    const onResize = () => { clearTimeout(rz); rz = setTimeout(() => { if (on){ obj.resize(); name.resize(); } }, 160); };
    const listen = yes => {
      const f = yes ? 'addEventListener' : 'removeEventListener';
      window[f]('resize', onResize); window[f]('pointermove', onMouse, { passive:true }); window[f]('blur', offMouse); root[f]('mouseleave', offMouse);
      if (!yes){ mouse.on = false; lean.x = lean.y = lean.x1 = lean.y1 = 0; }
    };
    const go = e => {
      const want = !!(e && e.animate);
      if (want && !on){ on = true; field.start(); obj.start(); name.start(); listen(true); }
      else if (!want && on){ on = false; field.stop(); obj.stop(); name.stop(); listen(false); }
      else if (want){ field.env(); obj.resize(); name.resize(); }
    };
    go(env);
    FX.acidInfo = () => ({ field:field.info(), object:obj.info(), name:name.info(), lean:[+lean.x.toFixed(3), +lean.y.toFixed(3)] });
    return {
      frame(t, dt){ if (!on) return; dt = Math.min(dt || 0, .1); leanStep(dt); field.frame(dt); obj.frame(dt); name.frame(dt); },
      resize(){ if (on) field.resize(); },
      env(e){ go(e); },
      dispose(){ on = false; field.dispose(); obj.stop(); name.stop(); listen(false); canvas.classList.remove('ac-wait'); delete FX.acidInfo; }
    };
  }
};
})();
