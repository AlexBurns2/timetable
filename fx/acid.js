/* ═══════════════════════════════════════════════════════════════════
   Acid Graphics in motion (fx.js loads this for that theme only).

   The pictures are the stylesheet's (skins/acid.css): the field behind
   each page (on the timetable, the liquid) and one chrome object in the
   right-hand margin. This brings them to life, slowly and only a little:
     · the field, or the liquid, drifts and turns on itself, and a faint
       sheen moves over it as a light would going slowly round. Drawn on
       fx.js's canvas with WebGL, from the stylesheet's own picture, at
       about that picture's own fineness, thirty frames a second; the grain
       stays the stylesheet's, laid over it;
     · the object moves as the owner asked (5 December 2026):
         heart    beats, lub-dub and a rest, its cushion bulging between the
                  turns of the wire, which bites in and stays put
         chain    swings, slowly, about the line it hangs from
         star     spins about its long axis and bobs a little
         thorns   the loop twirls, slowly, its reflections staying with the
                  lights
       Every frame is an offline render (tools/acid/render.py, packed by
       tools/acid/anim.py into images/acid/<object>-anim.bin); here they
       are only chosen, blended two at a time, and placed. Drawn on a canvas
       of their own, lined up on the stylesheet's still.
   The still pictures show first. The canvases take over once they have
   what they need, at the very picture the stylesheet shows (the field's
   flow and sheen start at nothing; the object's frame 0 is the still), and
   the motion eases in from there, so nothing jumps. Animation off (or
   reduce motion): nothing here loads, the stills stay. A hidden tab: fx.js
   stops asking for frames, and the clock here only runs while they come,
   so the motion carries on from where it was. Nothing follows the pointer.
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

/* ═══════════════ the field: the picture, flowing ═══════════════ */
/* The flow is the curl of a few slow waves (so it turns the picture about without bunching it up or thinning it out): each
   wave a direction, a length (times the base length), a speed (radians a second) and a phase. Their periods run from
   about 25 to 50 seconds. The sheen: the picture's own light and dark read as a relief, lit faintly from a light going
   round once every two minutes or so. */
const WAVES = [[0.3, 1.0, 0.16, 0.0, 0.45], [2.1, 1.35, -0.21, 1.7, 0.3], [4.0, 0.8, 0.13, 3.1, 0.35], [5.3, 1.7, 0.24, 4.4, 0.2]];
const FRAG = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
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
/* one wave's share of the flow (the curl of its stream function: across its slope) and of the stream function itself */
vec3 wave(vec4 w, float a, vec2 q){ float ph = dot(w.xy, q) + w.z * t + w.w; return vec3(vec2(w.y, -w.x) * (a * cos(ph)), a * sin(ph)); }
float lum(vec2 uv){ return dot(texture2D(tex, uv).rgb, vec3(.3, .59, .11)); }
void main(){
  vec2 p = vec2(gl_FragCoord.x, res.y - gl_FragCoord.y) * px;
  vec2 q = p * k;
  vec3 s = wave(w0, a4.x, q) + wave(w1, a4.y, q) + wave(w2, a4.z, q) + wave(w3, a4.w, q);
  vec2 uv = (p + s.xy * amp - img.xy) / img.zw;
  vec3 c = texture2D(tex, uv).rgb;
  if (relief > 0.0){
    /* the sheen: the picture's slopes (light against dark, over a few of its pixels) catch a light going slowly round */
    vec2 e = texel * 3.0;
    vec2 g = vec2(lum(uv + vec2(e.x, 0.)) - lum(uv - vec2(e.x, 0.)), lum(uv + vec2(0., e.y)) - lum(uv - vec2(0., e.y)));
    float h = clamp(dot(g, vec2(cos(lit), sin(lit))) * gain, 0.0, 1.0);
    c += relief * h * h * (vec3(1.0) - c * .35);
  }
  c *= 1.0 + glow * s.z;         // and a broad, slow brightening that drifts with the flow
  gl_FragColor = vec4(c, 1.0);
}`;
/* each page's flow: its reach and its waves' base length (shares of the window's height); the sheen's strength and how much
   of a slope catches it; the broad brightening. The liquid's bands are fine, so a little flow shows plainly there and its
   sharp slopes need little gain; the field's streaks are broad and soft and take a little more of both. After dark the
   sheen is fainter (light on black shows more). */
const FLOW = { field:{ amp:.016, len:.85, relief:.05, gain:12, glow:.025 }, liquid:{ amp:.010, len:.75, relief:.07, gain:3, glow:.015 } };
const DARK_SHEEN = .7;

function makeField(canvas){
  let G = null, tex = null, img = null, url = '', live = false, T = 0, gen = 0, box = null, texW = 1, texH = 1;
  const kind = PG === 'timetable' ? 'liquid' : 'field';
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
  };
  const hide = () => { live = false; canvas.classList.add('ac-wait'); root.classList.remove('ac-live'); };
  /* the context is made once and kept while the canvas is (Animation off and on again reuses it: a canvas whose context has
     been let go can't have another); the picture's texture only while it flows */
  function gl(){
    if (!G){
      try { G = FX.gl(canvas, FRAG); } catch (e) { G = null; }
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
    const g = G.gl, f = FLOW[kind], dk = FX.dark(), H = canvas.clientHeight || innerHeight;
    const e = smooth(0, 6, T);                                       // the flow and the sheen ease in from nothing over six seconds
    g.uniform2f(G.u('res'), canvas.width, canvas.height);
    g.uniform2f(G.u('px'), (canvas.clientWidth || innerWidth) / canvas.width, H / canvas.height);
    g.uniform4f(G.u('img'), box[0], box[1], box[2], box[3]);
    g.uniform2f(G.u('texel'), 1 / texW, 1 / texH);
    g.uniform1f(G.u('t'), T);
    g.uniform1f(G.u('amp'), f.amp * H * e);
    g.uniform1f(G.u('k'), 2 * Math.PI / (f.len * H));
    g.uniform1f(G.u('relief'), f.relief * (dk ? DARK_SHEEN : 1) * e);
    g.uniform1f(G.u('gain'), f.gain);
    g.uniform1f(G.u('glow'), f.glow * (dk ? DARK_SHEEN : 1) * e);
    g.uniform1f(G.u('lit'), 2.2 + T * .05);
    G.draw();
  }
  return {
    start(){ load(); },
    frame(dt){ if (!url) return; if (live) T += dt; if (img) draw(); },
    resize(){ if (img) measure(); if (G) draw(); },
    env(){ load(); },
    stop(){ gen++; hide(); url = ''; img = null; if (G && tex){ try { G.gl.deleteTexture(tex); } catch {} } tex = null; },
    dispose(){ this.stop(); if (G){ try { G.lose(); } catch {} } G = null; },
    info: () => ({ live, url, canvas:[canvas.width, canvas.height], tex:[texW, texH] })
  };
}

/* ═══════════════ the object: rendered frames, chosen and blended ═══════════════ */
/* the moves (seconds; degrees; shares of the object's height) */
const MOVE = {
  beat:  { period:1.45, first:.8, lub:[0, .11, .24, 1], dub:[.27, .09, .26, .55] },      // a bump each: start, rise, fall, how far
  swing: { period:5.6 },                                                                   // a slow pendulum, as far as the frames go (render.py SWING)
  spin:  { turn:11, ease:4, bob:7, bobBy:.011 },                                           // a turn every 11 s; a bob every 7 s, about 1% of its height
  twirl: { turn:-120, ease:6 }                                                             // a turn every two minutes, anticlockwise
};
const bump = (u, b) => { const x = u - b[0]; if (x <= 0 || x >= b[1] + b[2]) return 0;
  return b[3] * (x < b[1] ? Math.pow(Math.sin(Math.PI / 2 * x / b[1]), 2) : Math.pow(Math.cos(Math.PI / 2 * (x - b[1]) / b[2]), 2)); };
/* how far round a turning thing has got at time T, starting from rest and reaching its speed over `ease` seconds */
const turned = (T, deg, secs, ease) => { const w = deg / secs; return w * (T < ease ? T * T / (2 * ease) : T - ease / 2); };

function makeObject(){
  let name = '', pack = null, cv = null, x = null, T = 0, live = false, gen = 0, place = null, lastKey = '', want = [];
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
    let r;
    if (H.kind === 'twirl'){ const cx = ix + (H.centre[0] - H.still[0]) * q, cy = iy + (H.centre[1] - H.still[1]) * qy, R = H.radius * q; r = [cx - R, cy - R, 2 * R, 2 * R]; }
    else { const ox = ix - H.still[0] * q, oy = iy - H.still[1] * qy, b = H.kind === 'spin' ? MOVE.spin.bobBy * ih * 1.2 : 0; r = [ox, oy - b, H.W * q, H.H * qy + 2 * b]; }
    /* the canvas on whole pixels, a whole number of its own to each (a canvas at a fraction is moved onto the pixels when it's
       shown, and the picture with it), and the frames drawn at the fraction inside it, where the still lies */
    const dpr = devicePixelRatio || 1, sd = Math.min(dpr, Math.max(1, 1 / q));      // never finer than the frames themselves
    const L = Math.floor(r[0]), Tp = Math.floor(r[1]), cssW = Math.ceil(r[0] + r[2]) - L, cssH = Math.ceil(r[1] + r[3]) - Tp;
    const cw = Math.max(1, Math.round(cssW * sd)), ch = Math.max(1, Math.round(cssH * sd));
    if (cv.width !== cw || cv.height !== ch){ cv.width = cw; cv.height = ch; }
    cv.style.left = L + 'px'; cv.style.top = Tp + 'px'; cv.style.width = cssW + 'px'; cv.style.height = cssH + 'px';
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
    const N = head.frames.length;
    const keep = head.kind === 'beat' || head.kind === 'swing' ? N : head.kind === 'spin' ? 12 : 4;   // the short ones all at once
    /* the frames of a swing in the order of their angles (the still, the middle one, is stored first) */
    const order = head.angles ? head.angles.map((a, i) => [a, i]).sort((a, b) => a[0] - b[0]).map(p => p[1]) : head.frames.map((f, i) => i);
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
  /* what to show at time T: two frames (by index), how much of the second, and a nudge (bob) or a turn (twirl) */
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
    if (H.kind === 'spin'){
      const deg = turned(T, 360, m.turn, m.ease), at = ((deg % H.turn) + H.turn) % H.turn / H.turn * N, i = Math.floor(at) % N;
      const bob = -m.bobBy * Math.sin(2 * Math.PI * T / m.bob) * smooth(0, m.bob / 2, T);
      return { a:i, b:(i + 1) % N, f:at - Math.floor(at), dy:bob, ahead:[1, 2, 3, 4, 5, 6, 7].map(k => (i + k) % N) };
    }
    const deg = turned(T, 360, Math.abs(m.turn), m.ease) * Math.sign(m.turn), at = ((deg % 360) + 360) % 360 / 360 * N, i = Math.floor(at) % N;
    const dir = m.turn < 0 ? -1 : 1;
    return { a:i, b:(i + 1) % N, f:at - Math.floor(at), rot:deg, ahead:[1, 2].map(k => ((i + (dir > 0 ? 1 + k : -k)) % N + N) % N) };
  }
  function draw(force){
    if (!pack || !cv || !place) return false;
    const P = pose(), A = (cache.get(P.a) || {}).bm, B = P.f > .002 ? (cache.get(P.b) || {}).bm : null;
    ask([P.a, P.b].concat(P.ahead));
    if (!A || (P.f > .002 && !B)) return false;                      // (not decoded yet: what's on the canvas stays a moment longer)
    const key = P.a + ':' + P.b + ':' + Math.round(P.f * 96) + ':' + Math.round((P.dy || 0) * 4000) + ':' + Math.round((P.rot || 0) * 40);
    if (!force && key === lastKey) return true;
    lastKey = key;
    const H = pack.head, k = place.q * place.s, ky = place.qy * place.s;
    x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over';
    x.clearRect(0, 0, cv.width, cv.height);
    x.translate(place.dx, place.dy);
    if (H.kind === 'twirl'){
      x.translate(place.w / 2, place.h / 2); x.rotate((P.rot || 0) * Math.PI / 180); x.scale(k, ky); x.translate(-H.centre[0], -H.centre[1]);
    } else {
      const bobY = H.kind === 'spin' ? MOVE.spin.bobBy * place.ih * 1.2 * place.s : 0;
      x.translate(0, bobY + (P.dy || 0) * place.ih * place.s); x.scale(k, ky);
    }
    const put = (bm, i) => { const f = H.frames[i]; x.drawImage(bm, f[2], f[3], f[4], f[5]); };
    /* two frames blended evenly: the first at (1 - f), the second added on at f (both premultiplied), so where they agree the
       picture is exactly either, and nothing goes thin or heavy at the edges halfway */
    x.globalAlpha = B ? 1 - P.f : 1; put(A, P.a);
    if (B){ x.globalCompositeOperation = 'lighter'; x.globalAlpha = P.f; put(B, P.b); }
    x.globalAlpha = 1; x.globalCompositeOperation = 'source-over';
    return true;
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
      const first = pack.keep >= pack.N ? pack.head.frames.map((f, i) => i) : pack.head.kind === 'spin' ? [0, 1, 2, 3, 4, 5, 6, 7] : [0, 1, pack.N - 1, pack.N - 2];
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
    cv = x = null; pack = null; place = null; lastKey = '';
    cache.forEach(close); cache.clear(); pending.clear();
  }
  return {
    start,
    frame(dt){ if (!live) return; T += dt; draw(false); },
    resize(){
      const s = still();
      if (!s){ if (name) stop(); return; }                           // (narrower than 1200 px the stylesheet leaves the heart, star and vine out)
      if (s.name !== name){ start(); return; }
      if (layout()) draw(true);
    },
    stop,
    info: () => ({ name, live, frames:pack && pack.N, decoded:cache.size,
                   decodedMB:+([...cache.values()].reduce((t, c) => t + (c.bm.width || 0) * (c.bm.height || 0) * 4, 0) / 1048576).toFixed(1),
                   canvas:cv ? [cv.width, cv.height] : null, packKB:pack ? Math.round(pack.buf.byteLength / 1024) : 0 })
  };
}

FX.scenes.acid = {
  /* the field is drawn at about its own picture's fineness (1600 × 900; the liquid's 1920 × 1080): finer would only blur the
     same pixels further, and a big window doesn't pay for pixels nobody sees */
  dpr:1, fps:30,
  get maxPx(){ return PG === 'timetable' ? 2.1e6 : 1.5e6; },
  create(canvas, env){
    canvas.classList.add('ac-wait');                                 // (hidden until it has drawn the still: the stylesheet's picture shows till then)
    const field = makeField(canvas), obj = makeObject();
    let on = false, rz = 0;
    const onResize = () => { clearTimeout(rz); rz = setTimeout(() => { if (on) obj.resize(); }, 160); };
    const go = e => {
      const want = !!(e && e.animate);
      if (want && !on){ on = true; field.start(); obj.start(); addEventListener('resize', onResize); }
      else if (!want && on){ on = false; field.stop(); obj.stop(); removeEventListener('resize', onResize); }
      else if (want){ field.env(); obj.resize(); }
    };
    go(env);
    FX.acidInfo = () => ({ field:field.info(), object:obj.info() });
    return {
      frame(t, dt){ if (!on) return; dt = Math.min(dt || 0, .1); field.frame(dt); obj.frame(dt); },
      resize(){ if (on) field.resize(); },
      env(e){ go(e); },
      dispose(){ on = false; field.dispose(); obj.stop(); removeEventListener('resize', onResize); canvas.classList.remove('ac-wait'); delete FX.acidInfo; }
    };
  }
};
})();
