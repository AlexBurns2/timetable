/* ═══════════════════════════════════════════════════════════════════
   Synthwave's backgrounds (fx.js loads this for that theme only).

   Real 3D, drawn with Three.js (lib/three, MIT). The towers are CC0
   models by Kenney (models/synth/towers.glb, a lean vertex-coloured copy
   with no textures). The street's cinema is the owner's own model
   (models/synth/cinema.glb, made from their Blender file by
   tools/synth/cinema.py). Everything else is made here: the two cars (from
   their sections), the palms (seeded: trunk, fronds, leaflets), the street's
   shop, lobby, neon and signs, the grid, the crags, the sea, a pyramid, a
   planet, the sun. One light:
   a low sun, which also fills the sky the models reflect. Then fog and a
   soft bloom on what is brighter than white. No film grain.
   One idea a page, kept out at the sides:

     games                           drive    the car (a coupé of the nineties), from
                                              behind, on a lit grid that runs between
                                              faceted crags, their edges lit, to the
                                              banded sun; going by fast. The road, the
                                              sun and the car sit to the right on a
                                              wide screen, the page a little left;
                                              street lights now and then on the right
     timetable                       bay      towers across the water, their windows
                                              lit in strips, the sun going down behind
                                              them; palms on a spit to the right. The
                                              calm one, for the page with most to read
     calendar, free, revision,       pyramid  a pyramid of glass and lit edges in still
     finder                                   water, turning very slowly, a planet over it
     home                            street   a wet street corner at the end of the day,
     (and any page not listed)                built round the owner's model of a cinema:
                                              a round stepped canopy ringed in neon, its
                                              sign's letters outlined in neon tubes, a lit
                                              lobby; beside it a brick video shop (pink
                                              neon, shelves seen through its window, its
                                              name in blue script); a wedge parked at the
                                              kerb, a lamp over it. The street runs to a
                                              waterfront road and the sun; over the bay
                                              the city, one cluster under the sun. On the
                                              left a plaza of wet concrete slabs (low
                                              lights along its kerbs, a bench facing the
                                              bay); past it a park, for a wide screen
     notes, resources, mahjong       shoreB   the quiet one: the sun on the sea and one
                                              palm (shoreA, its mirror, is unused now)

   Dark only (theme.js both:false): a purple and pink sky, a haze rising from
   the horizon, a few stars; the sun a crisp disc, pink at its foot through
   orange to yellow, its glow outside it and fading outward. Dusk is kept in
   DAY for the record. The camera never
   follows the pointer and nothing shakes: the road comes toward us (fast,
   on Home) and the water moves, slowly, the palms' fronds sway a little, the
   sun's bands rise, and the car eases across
   its road after the pointer, a little behind it. That's all. Thirty frames a second at most, drawn at no more than
   the screen's own pixels (fewer on a phone); fx.js stops it while the
   tab is hidden.

   Three.js is fetched only here, only for this theme, and only when it
   will move: with Animation off, Reduce motion (the site's or the
   device's), a device that looks weak (2 GB or less, two cores or less,
   Data Saver) or no WebGL 2, nothing is fetched and the stylesheet's
   still picture of the same scene stays (images/synth, rendered from this
   file: see STILL below).
   ═══════════════════════════════════════════════════════════════════ */
(() => {
"use strict";
const FX = window.FX; if (!FX) return;
const root = document.documentElement;
const mm = q => { try { return matchMedia(q).matches; } catch { return false; } };
const SMALL = mm('(pointer:coarse)') || mm('(max-width:700px)');
/* STILL: the stills in images/synth are this file's own frames, taken with the page hidden (sessionStorage synth.still = 1,
   synth.t = the moment). Nothing else uses it. */
/* T_STILL: the moment the stills are taken at (stills.mjs --t, 40 by default). The live picture starts from that same moment
   on each page (render's clock, below), so the sun's bands, the road's grid, the water and the palms are where the still has
   them as the live picture fades in over it. */
const T_STILL = 40;
let STILL = false, STILL_T = T_STILL, ANCHOR = '';
try { STILL = sessionStorage.getItem('synth.still') === '1'; STILL_T = +sessionStorage.getItem('synth.t') || T_STILL; ANCHOR = sessionStorage.getItem('synth.anchor') || ''; } catch {}
/* ═══ one framing for the still and the live picture (December 2026, the owner: "the scene awkwardly rescales as the still is
   replaced by the actual image"). The still (images/synth/<scene>-night<suffix>.webp, laid in the window by skins/synth.css) is
   on the screen first and the live picture fades in over it, so the two must line up exactly. They didn't: the still was a 16 : 9
   (or a tall) picture cut to the window's shape, while the live camera took in more or less of the scene with the window's shape,
   and stood elsewhere for in-between shapes; on the owner's ultrawide the still was half as big again as the live picture.
   Now the stills are the framings (ANCHORS: a camera at a shape A, the still drawn at that shape), and for each window FRAMES says,
   by the window's shape (the stylesheet's own media queries, tried in order, the last that matches wins), which still it gets
   and how it is laid in the window: q, the least shape (width : height, as the media query's fraction); s, the still; size,
   'cover' or the still's width [a, b] = a x the window's width + b x its height (CSS background-size) or {h:[a, b]} its height;
   pos, for x and y, [p, a, b] = p x (window - still) + a x width + b x height (CSS background-position: calc(p% + a vw + b vh)).
   The live camera is then the still's camera, taking exactly that part of its view (setViewOffset). So whatever the window, the
   live picture is the still, moving. A shape between two stills sees a part of the nearer one, cut to fit (as a cover crop), not
   a view of its own any more.
   Keep in step: skins/synth.css (the same rules, in CSS) and tools/synth/stills.mjs (each still's size). ═══ */
const FR_STD = [      /* the bay, the road, the pyramid, the shore: a phone, a tablet upright, about square, a tablet on its side, a
                         computer (16 : 10 to 2.4 : 1, where the live camera's view only widens, so the 2.4 : 1 still holds it all),
                         an ultrawide. Each laid as a cover crop; the road's centred on its own lens shift (look.shift) */
  { q:null, s:'-p' }, { q:[67, 100], s:'-t' }, { q:[95, 100], s:'-s' }, { q:[127, 100], s:'-m' }, { q:[8, 5], s:'' }, { q:[12, 5], s:'-u' }];
const AN_STD = { '-p':.56, '-t':.81, '-s':1.1, '-m':1.46, '':2.4, '-u':3.6 };
const FR_STREET = [   /* the street: one camera from a phone to 16 : 9 (the 16 : 9 view from side to side, and more sky and ground the
                         taller the window; a phone takes in nine tenths of it, eased up to all of it at 3 : 4); wider, to 2.1 : 1 (a
                         laptop's window) the same, its upper part (it used to tilt up a touch, so the lamp's head stayed in); wider
                         still, the owner's wide view (WIDE, the shop and the plaza's far side) closed in on, until 2.78 : 1 and on it
                         is all there. -l and -u are the same view; the car in each is parked as for a laptop's window and for the
                         owner's ultrawide (STREET_REP) */
  { q:null, s:'-p', size:[1.1111, 0] }, { q:[1, 2], s:'-p', size:[.7778, .1667] }, { q:[3, 4], s:'-t', size:[1, 0] }, { q:[6, 5], s:'-m', size:[1, 0] },
  { q:[16, 9], s:'', size:[1, 0], pos:[[.5, 0, 0], [.275, 0, 0]] },
  { q:[21, 10], s:'-l', size:{ h:[-.2628, 1.7306] }, pos:[[.5, -.178, .4948], [.5, -.0612, .1701]] },
  { q:[49, 20], s:'-u', size:{ h:[-.2628, 1.7306] }, pos:[[.5, -.178, .4948], [.5, -.0612, .1701]] },
  { q:[139, 50], s:'-u' }];
const AN_STREET = { '-p':.4, '-t':.75, '-m':1.2, '':16 / 9, '-l':3.6, '-u':3.6 };
/* a still of the street holds the car parked as for one window, the one it is mostly seen in (a phone, an iPad upright and on its
   side, a 1080p screen, a laptop, the owner's ultrawide): see look.place */
const STREET_REP = { '-p':[390, 760], '-t':[768, 950], '-m':[1024, 700], '':[1920, 1000], '-l':[1536, 730], '-u':[3440, 1235] };
const FRAMES = kind => kind === 'street' ? FR_STREET : FR_STD, ANCHORS = kind => kind === 'street' ? AN_STREET : AN_STD;
const frMq = {}, frQ = q => q ? (frMq[q.join('/')] || (frMq[q.join('/')] = matchMedia('(min-aspect-ratio:' + q[0] + '/' + q[1] + ')'))) : null;
/* the rule for this window (the media queries, as the stylesheet sees them), or for a shape given as a number */
const frRule = (kind, a) => { let r = null; for (const f of FRAMES(kind)) if (!f.q || (a != null ? a >= f.q[0] / f.q[1] - 1e-9 : frQ(f.q).matches)) r = f; return r; };
/* where the still lies in a window w x h (CSS pixels): its size (sw, sh) and the window's top left corner in it (x, y). A still
   whose camera's lens is shifted (shift: the road's look.shift) is centred on its own centre of view by default: x at 50% + shift */
function frLay(f, A, w, h, shift){
  let sw, sh;
  if (!f.size || f.size === 'cover'){ const k = Math.max(w / A, h); sh = k; sw = k * A; }
  else if (f.size.h){ sh = f.size.h[0] * w + f.size.h[1] * h; sw = sh * A; }
  else { sw = f.size[0] * w + f.size[1] * h; sh = sw / A; }
  const P = (d, i, win, img) => d ? d[i][0] * (win - img) + d[i][1] * w + d[i][2] * h : (.5 + (i ? 0 : shift || 0)) * (win - img);
  return { sw, sh, x:-P(f.pos, 0, w, sw), y:-P(f.pos, 1, h, sh) };
}
const PAGE = { timetable:'bay', home:'street', games:'drive', finder:'pyramid',
               calendar:'pyramid', free:'pyramid', revision:'pyramid', notes:'shoreB', resources:'shoreB', mahjong:'shoreB', hkmahjong:'shoreB' };      // (2026-11-23, the owner: the cinema on Home, the road on Games, the pyramid moved on)
const MODELS = { bay:['towers'], street:['towers', 'cinema'] };      // the models a scene can't be drawn without (the road's car and the palms are built here)
const EXTRAS = { street:['car'] };                                   // and those it can: the street's parked car (without it, an empty kerb)
const LIB = '/lib/three/three.module.min.js', REFL = '/lib/three/addons/Reflector.js';

function weak(){
  try {
    const n = navigator, c = n.connection || {};
    if (c.saveData || mm('(prefers-reduced-data: reduce)')) return true;
    if (n.deviceMemory && n.deviceMemory <= 2) return true;
    if (n.hardwareConcurrency && n.hardwareConcurrency <= 2) return true;
  } catch {}
  return false;
}
const rnd = seed => { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mix3 = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];

/* ── smooth noise in three dimensions (value noise, a few octaves), for the road's terrain ── */
const hash3 = (x, y, z, s) => { let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 1440662683) + Math.imul(s, 1274126177)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
function vnoise3(x, y, z, s){
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z), u = x - xi, v = y - yi, w = z - zi;
  const f = t => t * t * (3 - 2 * t), a = f(u), b = f(v), c = f(w), h = (i, j, k) => hash3(xi + i, yi + j, zi + k, s);
  return lerp(lerp(lerp(h(0, 0, 0), h(1, 0, 0), a), lerp(h(0, 1, 0), h(1, 1, 0), a), b), lerp(lerp(h(0, 0, 1), h(1, 0, 1), a), lerp(h(0, 1, 1), h(1, 1, 1), a), b), c);
}
const fbm3 = (x, y, z, s, oct) => { let a = .5, t = 0, n = 0; for (let i = 0; i < oct; i++){ t += a * vnoise3(x, y, z, s + i * 17); n += a; x *= 2; y *= 2; z *= 2; a *= .5; } return t / n; };
/* bold lines a world-space grid draws: a core about two pixels wide whatever the distance (fwidth), a soft halo round it,
   and nothing where the cells get smaller than a few pixels (no moiré in the distance) */
const GLSL_GRID = 'float syGrid(vec2 q, float w, float f, float h){ vec2 fw = max(fwidth(q), vec2(1e-4)); vec2 d = abs(fract(q - .5) - .5) / fw;\n' +
  '  vec2 l = max(1. - smoothstep(vec2(w - .6), vec2(w + .6), d), exp(-d * .55) * h) * (1. - smoothstep(vec2(f * .2), vec2(f), fw)); return max(l.x, l.y); }\n';      // f: how small a cell (in cells a pixel) before its lines have gone; h: the halo

/* ── a palm, made here (seeded, so each variant is always the same palm). Seen mostly against the sky, so what counts is
   its outline: a slender trunk that tapers and curves, ringed where old fronds fell; a crown of 9 to 14 fronds, the young
   ones raised, the old ones hanging, each a curved stalk carrying 40 to 70 narrow leaflets a side that fall away from it in
   a shallow V, longest mid-frond, a few missing. Flat triangles (about 5,500), coloured per vertex: trunk or leaf. ── */
function palmArrays(seed){
  const r = rnd(seed), P = [], C = [], SW = [];
  const TRUNK = [.03, .012, .018], LEAF = [.009, .02, .016];
  /* the sway (SW, two numbers a vertex): how far it moves, by how far out from the crown it is (the trunk keeps still, a frond's
     tip moves most), and its frond's phase, so the fronds don't move as one */
  let crown = null, ph = 0;
  const sw = v => { const w = crown ? Math.min(1, Math.hypot(v[0] - crown[0], v[1] - crown[1], v[2] - crown[2]) / 4.5) : 0; SW.push(w * w, ph); };
  const tri = (a, b, c, k) => { P.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]); C.push(k[0], k[1], k[2], k[0], k[1], k[2], k[0], k[1], k[2]);
    if (k === TRUNK){ SW.push(0, 0, 0, 0, 0, 0); } else { sw(a); sw(b); sw(c); } };
  const quad = (a, b, c, d, k) => { tri(a, b, c, k); tri(a, c, d, k); };
  /* the trunk: leaning out along +x, more towards the top */
  const Ht = 9.6 + r() * 2.4, lean = .5 + r() * 1.9, bend = 1.4 + r() * .9, N = 48, S = 7;
  const at = t => [lean * Math.pow(t, bend), Ht * t, .25 * lean * Math.sin(t * 2.2)];
  let prev = null;
  for (let i = 0; i <= N; i++){
    const t = i / N, c = at(t), rad = (.19 * (1 - .45 * t) + .15 * Math.pow(1 - t, 9)) * (i % 3 === 0 ? 1.07 : 1), ring = [];
    for (let k = 0; k < S; k++){ const a = k / S * 6.2832; ring.push([c[0] + Math.cos(a) * rad, c[1], c[2] + Math.sin(a) * rad]); }
    if (prev) for (let k = 0; k < S; k++){ const k2 = (k + 1) % S; quad(prev[k], prev[k2], ring[k2], ring[k], TRUNK); }
    prev = ring;
  }
  /* the crown */
  const top = at(1); crown = top; const nF = 9 + Math.floor(r() * 6), rank = Array.from({ length:nF }, (_, i) => i / (nF - 1)).sort(() => r() - .5);
  for (let f = 0; f < nF; f++){
    const phi = f / nF * 6.2832 + (r() - .5) * .5, age = rank[f]; ph = r() * 6.2832;
    const el = lerp(.95, -.55, age) + (r() - .5) * .25, L = 3.3 + r() * 1.5 + age * .7, g = .32 + age * .55 + r() * .15;
    const h = [Math.cos(phi), 0, Math.sin(phi)], ce = Math.cos(el), se = Math.sin(el);
    const pt = u => [top[0] + h[0] * L * u * ce, top[1] + L * u * se - g * L * u * u, top[2] + h[2] * L * u * ce];
    const tint = mul(LEAF, .75 + .5 * r());
    /* the stalk */
    let pr = null;
    for (let i = 0; i <= 12; i++){
      const u = i / 12, p = pt(u), tg = norm(sub(pt(u + .01), p)), sd = norm(cross(tg, [0, 1, 0])), up = norm(cross(sd, tg)), rr = .05 * (1 - u) + .012, ring = [];
      for (let k = 0; k < 3; k++){ const a = k / 3 * 6.2832; ring.push(add(p, add(mul(sd, Math.cos(a) * rr), mul(up, Math.sin(a) * rr)))); }
      if (pr) for (let k = 0; k < 3; k++){ const k2 = (k + 1) % 3; quad(pr[k], pr[k2], ring[k2], ring[k], tint); }
      pr = ring;
    }
    /* the leaflets */
    const nl = 40 + Math.floor(r() * 31), lmax = .72 + r() * .38;
    for (const side of [-1, 1]) for (let j = 0; j < nl; j++){
      if (r() < .05) continue;
      const u = .1 + .88 * (j + r() * .6) / nl, p = pt(u), tg = norm(sub(pt(u + .01), p)), sd = norm(cross(tg, [0, 1, 0])), up = norm(cross(sd, tg));
      const len = lmax * Math.pow(Math.sin(Math.PI * (.12 + .86 * u)), .6) * (.78 + .44 * r());
      const d1 = norm(add(add(mul(sd, side * .82), mul(tg, .5)), mul(up, -.22 - .25 * age)));
      const d2 = norm(add(add(mul(sd, side * .5), mul(tg, .42)), mul(up, -.9)));
      const m = add(p, mul(d1, len * .5)), e = add(m, mul(d2, len * .55)), w = mul(tg, .03 + .012 * r());
      quad(sub(p, w), add(p, w), add(m, mul(w, .8)), sub(m, mul(w, .8)), tint);
      tri(sub(m, mul(w, .8)), add(m, mul(w, .8)), e, tint);
    }
  }
  return { pos:new Float32Array(P), col:new Float32Array(C), sw:new Float32Array(SW), h:Ht };
}
const PALM_SEEDS = [11, 23, 37];

/* ── the car: a coupé of the nineteen-nineties, made here from its sections, tail (-z) to nose (+z). Rounded where the old wedge
   was creased: a high soft tail, a short boot with a small wing on it, a fastback rear window, a low rounded nose, the wheels
   set into arches. 4.4 m long, 1.79 m wide, 1.27 m high. Each station below gives: z, the floor's height, the sill's half-width,
   the widest half-width, the belt line's height and half-width, and the height and half-width of the roof (or, where there is no
   cabin, the deck). Stations in between are eased from these, and each cross-section is rounded off, so nothing is flat-faced.
   No real car's lines. ── */
const CAR_ST = [
  [-2.20, .36, .66, .76,  .74,  .73,  .775, .66],
  [-2.13, .28, .76, .835, .80,  .80,  .83,  .72],
  [-1.90, .22, .83, .885, .845, .85,  .87,  .76],
  [-1.50, .19, .85, .895, .86,  .86,  .89,  .76],
  [-1.12, .18, .85, .89,  .87,  .855, .915, .72],      // the foot of the rear window
  [-0.55, .18, .85, .885, .88,  .85, 1.245, .57],      // its head: the roof
  [-0.10, .18, .85, .885, .88,  .85, 1.27,  .575],
  [ 0.35, .18, .85, .88,  .875, .845, 1.25, .57],      // the head of the windscreen
  [ 1.02, .18, .85, .88,  .86,  .845, .885, .70],      // its foot
  [ 1.45, .19, .84, .875, .80,  .84,  .835, .70],
  [ 1.90, .22, .80, .85,  .70,  .80,  .74,  .66],
  [ 2.12, .27, .72, .78,  .60,  .72,  .63,  .58],
  [ 2.20, .32, .58, .66,  .54,  .60,  .56,  .48]
];
const CAR_WHEELS = [[.775, 1.36], [-.775, 1.36], [.775, -1.32], [-.775, -1.32]], CAR_ARCH = .385;
function carArrays(D){
  const ST = D.st, WH = D.wheels, ARCH = D.arch, CU = D.cuts, GZ = D.glass;
  /* the stations eased (a cubic that never overshoots: the slope at each is the harmonic mean of the slopes either side) */
  const NK = ST.length, slope = (i, k) => { if (i <= 0 || i >= NK - 1) return 0;
    const a = (ST[i][k] - ST[i - 1][k]) / (ST[i][0] - ST[i - 1][0]), b = (ST[i + 1][k] - ST[i][k]) / (ST[i + 1][0] - ST[i][0]); return a * b <= 0 ? 0 : 2 * a * b / (a + b); };
  const at = z => { let i = 0; while (i < NK - 2 && z > ST[i + 1][0]) i++;
    const z0 = ST[i][0], h = ST[i + 1][0] - z0, t = clamp((z - z0) / h, 0, 1), t2 = t * t, t3 = t2 * t, out = [z];
    for (let k = 1; k < 8; k++) out.push((2 * t3 - 3 * t2 + 1) * ST[i][k] + (t3 - 2 * t2 + t) * h * slope(i, k) + (-2 * t3 + 3 * t2) * ST[i + 1][k] + (t3 - t2) * h * slope(i + 1, k));
    return out; };
  /* a cross-section, half of it, from the middle of the floor round to the middle of the roof: the body, the glass, the top, each rounded off (corners cut, twice) */
  const cut = (p, n) => { for (let it = 0; it < n; it++){ const q = [p[0]]; for (let i = 0; i < p.length - 1; i++){ const a = p[i], b = p[i + 1]; q.push([a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25], [a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75]); } q.push(p[p.length - 1]); p = q; } return p; };
  const half = st => { const [, yb, ws, wm, hb, wb, hr, wr] = st, he = hr - .022;
    const body = cut([[0, yb], [ws * .8, yb], [ws, yb + .05], [wm, yb + (hb - yb) * .42], [wb, hb]], CU[0]);
    const glass = cut([[wb, hb], [(wb + wr) / 2 + .012, (hb + he) / 2], [wr, he]], CU[1]), top = cut([[wr, he], [wr * .62, hr - .005], [0, hr]], CU[2]);
    return body.concat(glass.slice(1), top.slice(1)); };
  const NB = 5 << CU[0], NG = 3 << CU[1], NP = NB + NG - 1 + (3 << CU[2]) - 1, NR = 2 * NP - 2, ZS = [];      // (each cut doubles a run's points)           // points in the body, in the glass; in half a section; in the whole ring
  for (let z = ST[0][0]; z < ST[ST.length - 1][0] + .0001; z += .05) ZS.push(Math.round(z * 100) / 100);
  const NS = ZS.length, V = [], IN = [];
  for (let s = 0; s < NS; s++){ const h = half(at(ZS[s])), ring = [], ins = [];
    for (let r = 0; r < NR; r++){ const j = r < NP ? r : NR - r, sx = r < NP ? 1 : -1; let x = h[j][0] * sx; const y = h[j][1]; let inn = false;
      if (j < NB && Math.abs(x) > .5) for (const w of WH) if (Math.sign(w[0]) === sx && Math.hypot(ZS[s] - w[1], y - .33) < ARCH){ x -= sx * .22; inn = true; }     /* the arches: the side pushed in round each wheel */
      ring.push([x, y, ZS[s]]); ins.push(inn); }
    V.push(ring); IN.push(ins); }
  /* a normal at each point, from its neighbours along and round the body, so the paint shades as one curved surface */
  const N = V.map((ring, s) => ring.map((p, r) => { const a = V[Math.min(NS - 1, s + 1)][r], b = V[Math.max(0, s - 1)][r], c = ring[(r + 1) % NR], d = ring[(r + NR - 1) % NR];
    let n = norm(cross(sub(a, b), sub(c, d))); if (n[0] * p[0] + n[1] * (p[1] - .7) < 0) n = mul(n, -1); return n; }));
  const o = { body:[[], []], glass:[[], []], well:[[], []], flat:[], trim:[], tail:[], hot:[], amber:[], lamp:[], plate:[], rim:[[], []] };
  const quad = (t, s, r) => { const r1 = (r + 1) % NR, id = [[s, r], [s, r1], [s + 1, r1], [s, r], [s + 1, r1], [s + 1, r]];
    for (const [a, b] of id){ t[0].push(V[a][b][0], V[a][b][1], V[a][b][2]); t[1].push(N[a][b][0], N[a][b][1], N[a][b][2]); } };
  for (let s = 0; s < NS - 1; s++) for (let r = 0; r < NR; r++){
    const seg = r < NP - 1 ? r : NR - 1 - r, z = (ZS[s] + ZS[s + 1]) / 2, r1 = (r + 1) % NR;
    const inn = IN[s][r] + IN[s][r1] + IN[s + 1][r] + IN[s + 1][r1];
    let t = o.body;
    if (inn >= 3) t = o.well;
    else if (seg >= NB - 1 && seg < NB + NG - 3){ if (z > GZ.side[0] && z < GZ.side[1]) t = o.glass; }                      /* the side glass (its top edge left as the roof rail) */
    else if (seg >= NB + NG - 1 && ((z > GZ.rear[0] && z < GZ.rear[1]) || (z > GZ.front[0] && z < GZ.front[1]))) t = o.glass;         /* the rear window; the windscreen (their edges left as pillars) */
    quad(t, s, r);
  }
  const tri = (a, p, q, s) => a.push(p[0], p[1], p[2], q[0], q[1], q[2], s[0], s[1], s[2]);
  for (const s of [0, NS - 1]){                            /* the tail and the nose, closed */
    const ring = V[s], c = [0, ring.reduce((t, p) => t + p[1], 0) / NR, ZS[s]], nz = s ? 1 : -1;
    for (let r = 0; r < NR; r++){ for (const p of s ? [c, ring[r], ring[(r + 1) % NR]] : [c, ring[(r + 1) % NR], ring[r]]){ o.body[0].push(p[0], p[1], p[2]); o.body[1].push(0, 0, nz); } }      // each wound to face out (the tail's faced in, and the paint, two-sided, lit it as if it faced the sun: a flat white panel)
  }
  const box = (a, c, ax, ay, az) => {                    // a box from its centre and three half-axes
    const v = [];
    for (const i of [-1, 1]) for (const j of [-1, 1]) for (const k of [-1, 1]) v.push(add(c, add(mul(ax, i), add(mul(ay, j), mul(az, k)))));
    [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]].forEach(f => { tri(a, v[f[0]], v[f[1]], v[f[2]]); tri(a, v[f[0]], v[f[2]], v[f[3]]); });
  };
  const X = [1, 0, 0], Yv = [0, 1, 0], Zv = [0, 0, 1], T = ST[0][0] - .003;
  D.details(o, { box, X, Yv, Zv, T });
  return o;
}
/* the coupé's own parts: its lamps, plate, skirt and pipes; its wing; its mirrors */
const CAR1 = { st:CAR_ST, wheels:CAR_WHEELS, arch:CAR_ARCH, cuts:[2, 1, 2], glass:{ side:[-.9, .82], rear:[-1.06, -.6], front:[.4, .97] },
  details(o, { box, X, Yv, Zv, T }){
    /* the tail: a lamp each side (red, with an amber and a white part inboard), a dark strip between them, the plate in its recess,
       a black skirt and two pipes under the bumper */
    for (const sx of [-1, 1]){
      box(o.tail, [sx * .53, .628, T], mul(X, .165), mul(Yv, .052), mul(Zv, .006));
      box(o.hot, [sx * .53, .628, T - .004], mul(X, .14), mul(Yv, .027), mul(Zv, .004));      // the lamp's middle, far brighter: it reads as lit, and the bloom takes it
      box(o.amber, [sx * .315, .628, T], mul(X, .042), mul(Yv, .052), mul(Zv, .006));
      box(o.lamp, [sx * .242, .628, T], mul(X, .026), mul(Yv, .052), mul(Zv, .006));
    }
    box(o.trim, [0, .628, T + .002], mul(X, .21), mul(Yv, .046), mul(Zv, .004));
    box(o.trim, [0, .475, T + .002], mul(X, .275), mul(Yv, .064), mul(Zv, .004));
    box(o.plate, [0, .475, T - .003], mul(X, .2), mul(Yv, .044), mul(Zv, .003));
    box(o.trim, [0, .375, -2.17], mul(X, .6), mul(Yv, .028), mul(Zv, .04));
    for (const x of [-.47, -.38]) box(o.trim, [x, .345, -2.2], mul(X, .034), mul(Yv, .03), mul(Zv, .05));
    /* the wing on the boot: a blade on two posts, a thin brake light in its trailing edge */
    const wz = [0, -.105, .995], wy = [0, .995, .105];
    box(o.flat, [0, 1.005, -1.93], mul(X, .74), mul(wy, .013), mul(wz, .085));
    for (const sx of [-1, 1]) box(o.flat, [sx * .6, .935, -1.915], mul(X, .022), mul(Yv, .07), mul(Zv, .055));
    /* the rim light on the wing: a hair of light along the top of its trailing edge, magenta at the left end (+x here: the car is
       turned round in the scene) to cyan at the right, in twelve lengths. The blade's top is edge-on to the camera, so the paint's
       own rim light can't show there. */
    for (let k = 0; k < 12; k++){ const x = -.74 + (k + .5) * 1.48 / 12, u = ss(-.42, .42, x), c = [lerp(.1, 1.25, u), lerp(.92, .1, u), lerp(1.25, .92, u)];
      box(o.rim[0], [x, 1.0225, -2.0172], mul(X, .74 / 12), mul(wy, .0042), mul(wz, .003)); for (let q = 0; q < 36; q++) o.rim[1].push(c[0] * .8, c[1] * .8, c[2] * .8); }
    box(o.tail, [0, .999, -2.017], mul(X, .15), mul(Yv, .007), mul(Zv, .004));
    /* the door mirrors */
    for (const sx of [-1, 1]) box(o.flat, [sx * .93, .93, .74], mul(X, .055), mul(Yv, .04), mul(Zv, .05));
  } };
/* ── the two times of day. Colours are sRGB; light in arbitrary units (the picture is tone-mapped at the end).
   Synthwave is dark only now (theme.js: both:false), so only night is seen: a purple sky, orange at the horizon, and the orange
   sun of dusk, as in the owner's references. Dusk is kept for the record. ── */
const DAY = {
  dusk:  { top:'#23104a', mid:'#a8386f', hor:'#ff9a5a', fog:'#7a2a58', glow:'#ff9a6a', sunTop:'#ffc56a', sunBot:'#ff3a78', sunI:1.0,
           light:'#ffa27a', lightI:2.2, hemiTop:'#8a4a9a', hemiBot:'#14081a', hemiI:.4, stars:0, neon:'#ff3d9a', neonI:2.2, env:.55, exposure:1.0, bloom:.5 },
  night: { top:'#160a48', mid:'#5e1a8c', hor:'#ff3d88', fog:'#3a1252', glow:'#ff4f96', sunTop:'#ffe066', sunMid:'#ff8a2e', sunBot:'#ff2a78', sunRim:'#ff2a86', sunI:.95,
           light:'#ff8a9a', lightI:1.5, hemiTop:'#5a2aa0', hemiBot:'#08040e', hemiI:.4, stars:.55, haze:[12, .22, 6.5, .5], sunHalo:.55, neon:'#ff3d9a', neonI:2.6, env:.5, exposure:1.0, bloom:.62 }
};

/* ── a .glb from models/synth (the lean copies: positions as int16, KHR_mesh_quantization, or as plain floats; no textures
   inside): meshes, each split into its parts (paint, glass, leaf…), with normals worked out here unless the part brings its
   own. A node's scale and translation turn the int16 positions back into the model's units; extras.pivot is where a part turns
   about. A part with texture coordinates keeps them (the street's parked car: its picture is a file of its own,
   images/synth/car.webp). ── */
function parseGlb(T, buf){
  const dv = new DataView(buf), jl = dv.getUint32(12, true);
  const j = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, jl))), bo = 20 + jl + 8;
  const N = { SCALAR:1, VEC2:2, VEC3:3, VEC4:4 }, C = { 5126:Float32Array, 5123:Uint16Array, 5122:Int16Array, 5121:Uint8Array };
  const view = i => { const a = j.accessors[i], v = j.bufferViews[a.bufferView], K = C[a.componentType], s = (v.byteStride || 0) / K.BYTES_PER_ELEMENT || N[a.type];
    return { a, s, d:new K(buf, bo + (v.byteOffset || 0) + (a.byteOffset || 0), (a.count - 1) * s + N[a.type]) }; };
  const lin = x => { x /= 255; return x <= .04045 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4); };
  const out = {};
  for (const nd of j.nodes){
    const parts = {}, sc = nd.scale || [1, 1, 1], pv = (nd.extras && nd.extras.pivot) || [0, 0, 0], tr = nd.translation || [0, 0, 0];
    for (const p of j.meshes[nd.mesh].primitives){
      const g = new T.BufferGeometry(), P = view(p.attributes.POSITION), n = P.a.count, pos = new Float32Array(n * 3), q = P.a.componentType === 5122 ? 1 / 32767 : 1;
      for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) pos[i * 3 + k] = P.d[i * P.s + k] * q * sc[k] + tr[k] - pv[k];
      g.setAttribute('position', new T.BufferAttribute(pos, 3));
      g.setIndex(new T.BufferAttribute(view(p.indices).d.slice(), 1));
      if (p.attributes.TEXCOORD_0 != null){ const U = view(p.attributes.TEXCOORD_0), uv = new Float32Array(n * 2); for (let i = 0; i < n; i++){ uv[i * 2] = U.d[i * U.s]; uv[i * 2 + 1] = U.d[i * U.s + 1]; } g.setAttribute('uv', new T.BufferAttribute(uv, 2)); }
      /* the model's own shading (its colour map's gradients), kept as a light and dark around the part's average */
      const col = new Float32Array(n * 3).fill(1);
      if (p.attributes.COLOR_0 != null){
        const c = view(p.attributes.COLOR_0).d, lum = new Float32Array(n); let mean = 0;
        for (let i = 0; i < n; i++){ lum[i] = .2126 * lin(c[i * 4]) + .7152 * lin(c[i * 4 + 1]) + .0722 * lin(c[i * 4 + 2]); mean += lum[i]; }
        mean = mean / n || 1;
        for (let i = 0; i < n; i++){ const k = clamp(Math.pow(lum[i] / mean, .6), .6, 1.4); col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = k; }
      }
      g.setAttribute('color', new T.BufferAttribute(col, 3));
      if (p.attributes.NORMAL != null){ const Q = view(p.attributes.NORMAL), nr = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) nr[i * 3 + k] = Q.d[i * Q.s + k]; g.setAttribute('normal', new T.BufferAttribute(nr, 3)); }      // a model that brings its own normals keeps them (the parked car's)
      else g.computeVertexNormals();
      g.computeBoundingSphere();
      parts[j.materials[p.material].name] = g;
    }
    out[nd.name] = { parts, at:pv };
  }
  if (j.extras) out.$ = j.extras;                              // a model's own notes for the page (the street's: where things go; tools/synth/cinema.py)
  return out;
}

/* ═══════════════ the shaders ═══════════════ */
const GLSL_HASH = 'float h21(vec2 p){ p = fract(p * vec2(233.34, 851.73)); p += dot(p, p + 23.45); return fract(p.x * p.y); }\n' +
  'float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h21(i), h21(i + vec2(1., 0.)), f.x), mix(h21(i + vec2(0., 1.)), h21(i + vec2(1., 1.)), f.x), f.y); }\n';
/* ── the street's video shop (2026-11-29): the rooms behind its upstairs windows, the shop inside, and the shop's glass ──
   ROOM: interior mapping. Each window is one flat pane; for each point of it the shader follows the line from the eye on into a
   box of a room behind it (aO: the room's origin, the window's middle at floor level on the glass; aU: along the wall; aR: how far
   the room reaches left and right of that, how deep it is, how high; aK: a seed, the room's kind, its blind or curtains, how far
   drawn; aWin: the window's half width, its sill over the floor, its height), finds the wall, floor, ceiling or piece of furniture
   it meets, and lights that from the room's lamp. Then a blind or curtains just behind the glass, then the glass: what it gives
   back (the sky, the street lamp) by how slantwise it is seen. No textures, no lights: a few dozen sums a pixel. */
const ROOM_V = 'attribute vec3 aO; attribute vec3 aU; attribute vec4 aR; attribute vec4 aK; attribute vec3 aWin;\n' +
  'varying vec3 vW; varying vec3 vO; varying vec3 vU; varying vec4 vR; varying vec4 vK; varying vec3 vWin;\n' +
  'void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vO = aO; vU = aU; vR = aR; vK = aK; vWin = aWin; gl_Position = projectionMatrix * viewMatrix * w; }';
const ROOM_F = 'uniform vec3 uTV, uTVp, uLamp, uLo, uHi, uNeon; uniform float uK;\n' + GLSL_HASH +
  'varying vec3 vW; varying vec3 vO; varying vec3 vU; varying vec4 vR; varying vec4 vK; varying vec3 vWin;\n' +
  'float h1(float x){ return fract(sin(x * 127.1 + 31.7) * 43758.5453); }\n' +
  'float sqw(float x, float duty){ float w = fwidth(x) + 1e-4, a = x - w * .5, b = x + w * .5;\n' +       /* stripes, averaged over the pixel (so slats far off grey out instead of crawling) */
  '  return ((floor(b) * duty + min(fract(b), duty)) - (floor(a) * duty + min(fract(a), duty))) / w; }\n' +
  'vec2 boxHit(vec3 p, vec3 ri, vec3 a, vec3 b, out vec3 nb){ vec3 t0 = (a - p) * ri, t1 = (b - p) * ri, tn = min(t0, t1), tx = max(t0, t1);\n' +
  '  float n = max(max(tn.x, tn.y), tn.z), f = min(min(tx.x, tx.y), tx.z);\n' +
  '  nb = n == tn.x ? vec3(-sign(ri.x), 0., 0.) : n == tn.y ? vec3(0., -sign(ri.y), 0.) : vec3(0., 0., -sign(ri.z)); return vec2(n, f); }\n' +
  'void main(){\n' +
  '  vec3 U = normalize(vU), I = normalize(cross(vec3(0., 1., 0.), U)), rel = vW - vO, p = vec3(dot(rel, U), rel.y, dot(rel, I));\n' +      /* p: here, in the room\'s own terms (x along the wall, y up, z into the room) */
  '  vec3 dw = normalize(vW - cameraPosition), d = normalize(vec3(dot(dw, U), dw.y, max(dot(dw, I), .02)));\n' +
  '  vec3 dd = vec3(abs(d.x) < 1e-4 ? 1e-4 : d.x, abs(d.y) < 1e-4 ? 1e-4 : d.y, d.z), ri = 1. / dd;\n' +
  '  float sd = vK.x, kind = vK.y, cover = vK.z, amt = vK.w;\n' +
  '  vec3 lo = vec3(-vR.x, 0., 0.), hi = vec3(vR.y, vR.w, vR.z), tf = max((lo - p) * ri, (hi - p) * ri);\n' +
  '  float t = min(min(tf.x, tf.y), tf.z);\n' +
  '  vec3 n = t == tf.x ? vec3(-sign(d.x), 0., 0.) : t == tf.y ? vec3(0., -sign(d.y), 0.) : vec3(0., 0., -1.), h = p + d * t;\n' +
  /* its colours, by its seed: walls a muted rose or slate, a darker floor, a lighter ceiling */
  '  vec3 wallC = mix(vec3(.24, .17, .17), vec3(.2, .16, .14), h1(sd * 7.1)) * (.85 + .3 * h1(sd * 3.3));\n' +      /* (one warm family: the owner, 2026-11-29, "all the different colours are a bit chaotic") */
  '  vec3 alb = n.y > .5 ? mix(vec3(.11, .06, .04), vec3(.07, .055, .09), h1(sd * 5.7)) : n.y < -.5 ? wallC * 1.1 : wallC * (n.z < -.5 ? 1. : .86);\n' +
  '  if (abs(n.y) < .5 && h.y < .09) alb *= .45;\n' +      /* the skirting */
  '  float pu = mix(lo.x + .55, hi.x - .55, h1(sd * 9.3)), hall = 0.;\n' +
  '  if (n.z < -.5){ if (kind > 2.5 && kind < 3.5){ hall = step(abs(h.x - pu), .42) * step(h.y, 2.); }\n' +      /* the dim room: a way through, at the back, to a lit hall */
  '    else if (abs(h.x - pu) < .32 && abs(h.y - 1.55) < .24) alb = abs(h.x - pu) < .27 && abs(h.y - 1.55) < .19 ? mix(vec3(.3, .1, .17), vec3(.08, .17, .26), h1(sd * 2.9)) : vec3(.025); }\n' +      /* or a picture on the wall */
  /* furniture: something low against the back wall (a sofa, a bed, a sideboard), something tall against the side we see */
  '  vec3 nb; float fu = mix(lo.x + 1., hi.x - 1., h1(sd * 4.1));\n' +
  '  vec2 b1 = boxHit(p, ri, vec3(fu - .85, 0., hi.z - .8), vec3(fu + .85, .55 + .35 * h1(sd * 6.2), hi.z), nb);\n' +
  '  if (b1.x < b1.y && b1.x > 0. && b1.x < t){ t = b1.x; n = nb; h = p + d * t; alb = mix(vec3(.11, .06, .08), vec3(.05, .07, .09), h1(sd * 8.4)); hall = 0.; }\n' +
  '  vec2 b2 = boxHit(p, ri, vec3(lo.x, 0., hi.z * .3), vec3(lo.x + .42, 1.7 + .4 * h1(sd * 1.3), hi.z * .3 + .9), nb);\n' +
  '  if (h1(sd * 12.7) > .35 && b2.x < b2.y && b2.x > 0. && b2.x < t){ t = b2.x; n = nb; h = p + d * t; alb = vec3(.06, .045, .06); hall = 0.; }\n' +
  /* its light: 0 warm, from a lamp hanging from the ceiling; 1 cool, a lamp in the far corner; 2 pink; 3 only the hall\'s light; 4 none; 5 a television, in front of the sofa, its screen away from us */
  '  vec3 Lp = vec3(mix(lo.x + .6, hi.x - .6, h1(sd * 2.2)), hi.y - .42, hi.z * .55), Lc = vec3(1., .52, .25);\n' +
  '  if (kind > .5 && kind < 1.5){ Lp = vec3(hi.x - .5, 1.3, hi.z - .5); Lc = vec3(1., .58, .3); }\n' +      /* (a lamp in the far corner; it was a cool blue) */
  '  else if (kind > 1.5 && kind < 2.5){ Lc = vec3(1., .45, .2) * .85; }\n' +                            /* (a deeper amber; it was pink) */
  '  else if (kind > 2.5 && kind < 3.5){ Lp = vec3(pu, 1.1, hi.z + .3); Lc = vec3(1., .5, .26) * .3; }\n' +
  '  else if (kind > 3.5 && kind < 4.5){ Lc = vec3(0.); }\n' +
  '  else if (kind > 4.5){ Lp = vec3(lo.x + .25, .55, hi.z - .35); Lc = uTV * 3.2; }\n' +      /* a television in the far corner, low, its screen not in sight: only its light across the room */
  '  vec3 q = Lp - h; float d2 = dot(q, q), nl = max(dot(n, q * inversesqrt(d2 + 1e-4)), 0.);\n' +
  '  float tvp = kind > 4.5 ? .78 + .44 * mix(vnoise(h.xy * 1.7 + h.z + uTVp.x), vnoise(h.xy * 1.7 + h.z + uTVp.y), uTVp.z) : 1.;\n' +      /* the television's light falls in a pattern that changes with its picture: a little, softly (uTVp: the last pattern, the next, how far between) */
  '  vec3 col = alb * (Lc * ((.12 + .88 * nl) * 4. * tvp / (1. + d2 * 1.1) + .05) + vec3(.004, .003, .008) * (1. + 2. * exp(-h.z)));\n' +      /* the lamp; a little of its light about the room; a little of the night through the window, near it */
  '  col = mix(col, Lc * 1.6, hall);\n' +
  '  if (kind < 2.5){ vec3 lp = Lp - p; float tl = dot(lp, d), dl2 = dot(lp, lp) - tl * tl; if (tl > 0. && tl < t) col += Lc * .7 * exp(-dl2 / .01); }\n' +      /* the lamp itself, where it is in sight */
  /* a blind or curtains, just behind the glass, lit from behind by the room */
  '  vec3 hc = p + d * (.1 / d.z); float cx = (hc.x + vWin.x) / (2. * vWin.x), cy = (hc.y - vWin.y) / vWin.z, cv = 0., op = .95;\n' +
  '  vec3 fab = mix(vec3(.5, .4, .32), vec3(.46, .31, .26), h1(sd * 5.1));\n' +
  '  if (cover > .5 && cover < 1.5){ cv = step(1. - amt, cx) * sqw(hc.x / .085, .8); }\n' +                         /* vertical blinds, drawn to one side */
  '  else if (cover > 1.5 && cover < 2.5){ float e = amt * .5; cv = 1. - smoothstep(e - .02, e + .02, cx) + smoothstep(1. - e - .02, 1. - e + .02, cx);\n' +      /* curtains, one each side */
  '    float k = hc.x * 36., f = clamp(1. - fwidth(k) * .4, 0., 1.); fab *= .8 + .2 * sin(k) * f; }\n' +
  '  else if (cover > 2.5 && cover < 3.5){ cv = smoothstep(1. - amt - .01, 1. - amt + .01, cy); fab *= .9; }\n' +   /* a roller blind, part down */
  '  else if (cover > 3.5){ cv = step(1. - amt, cy) * sqw(hc.y / .05, .82); op = .9; }\n' +                        /* venetian blinds, part down */
  '  vec3 qc = Lp - vec3(hc.x, hc.y, .35); vec3 cc = fab * (Lc * 1.1 / (1. + dot(qc, qc) * .45) + uNeon * .012 + vec3(.005, .004, .009));\n' +
  '  col = mix(col, cc, clamp(cv, 0., 1.) * op);\n' +
  /* the glass: the sky in it, the street lamp, and the neon under the window caught low in it */
  '  float F = .04 + .96 * pow(1. - d.z, 5.); vec3 rw = reflect(dw, -I); float el = rw.y;\n' +
  '  vec3 env = el > 0. ? mix(uLo * .7, uHi, smoothstep(0., .12, el)) : mix(uLo * .18, vec3(.015, .008, .02), smoothstep(0., .1, -el));\n' +
  '  env += uLo * .45 * exp(-el * el / .0015);\n' +
  '  float ll = max(dot(rw, normalize(uLamp - vW)), 0.); env += vec3(1., .5, .22) * (8. * pow(ll, 1800.) + .3 * pow(ll, 60.));\n' +
  '  col = col * (1. - F) * .92 + env * min(F * 2.2, 1.) + uNeon * .025 * exp(-max(p.y - vWin.y, 0.) * 5.);\n' +
  '  gl_FragColor = vec4(col * uK, 1.); }';
/* SHOP: the shop's inside, real geometry (aC: its colour; aE: x how much it is its own light, y 1 for the chequered floor), lit by
   the strip lights (uL) in the shader: each light's falloff and the face's turn to it, and darker towards the floor */
const SHOP_V = 'attribute vec3 aC; attribute vec3 aE; varying vec3 vW; varying vec3 vN; varying vec3 vC; varying vec3 vE; varying vec2 vUv;\n' +
  'void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normal; vC = aC; vE = aE; vUv = uv; gl_Position = projectionMatrix * viewMatrix * w; }';
const SHOP_F = 'uniform vec3 uL[NL]; uniform vec3 uLC, uAmb; uniform float uK; uniform vec2 uTile; uniform sampler2D tMap;\n' +
  'varying vec3 vW; varying vec3 vN; varying vec3 vC; varying vec3 vE; varying vec2 vUv;\n' +
  'void main(){ vec3 n = normalize(vN), alb = vC;\n' +
  '#ifdef TEX\n  alb *= texture2D(tMap, vUv / uTile).rgb;\n#endif\n' +
  '  if (vE.y > .5){ vec2 c = floor(vW.xz / .5); alb *= mod(c.x + c.y, 2.) < .5 ? 1. : .5; }\n' +
  '  vec3 L = vec3(0.);\n' +
  '  for (int i = 0; i < NL; i++){ vec3 q = uL[i] - vW; float d2 = dot(q, q); L += (.15 + .85 * max(dot(n, q * inversesqrt(d2 + 1e-4)), 0.)) / (1. + d2 * .9); }\n' +
  '  float ao = .42 + .58 * smoothstep(0., 1.2, vW.y);\n' +
  '  gl_FragColor = vec4(alb * mix(uLC * L * ao + uAmb, vec3(1.), vE.x) * uK, 1.); }';
/* GLASS: the shop's window and door. What it gives back by how slantwise it is seen (Fresnel): the sky, the bright line of the
   horizon (the street's far end lies that way), the dark street below it, the cinema's neon; a little uneven, as glass is.
   Drawn over the room behind it with premultiplied blending: what it gives back, and a little darkening */
const GLASS_V = 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
const GLASS_F = 'uniform vec3 uN, uLo, uHi, uCin, uCinC; uniform float uK; varying vec3 vW;\n' + GLSL_HASH +
  'void main(){ vec3 dw = normalize(vW - cameraPosition); float c = max(dot(-dw, uN), 0.), F = .04 + .96 * pow(1. - c, 5.);\n' +
  '  vec3 r = reflect(dw, uN); float el = r.y;\n' +
  '  vec3 env = el > 0. ? mix(uLo * .7, uHi, smoothstep(0., .12, el)) : mix(uLo * .25, vec3(.012, .007, .018), smoothstep(0., .08, -el));\n' +
  '  env += uLo * .3 * exp(-el * el / .0012);\n' +
  '  vec3 qc = uCin - vW; float az = atan(r.x, -r.z) - atan(qc.x, -qc.z); az = atan(sin(az), cos(az)); float ec = qc.y * inversesqrt(dot(qc.xz, qc.xz)), de = el - ec;\n' +
  '  env += uCinC * exp(-az * az / .03 - de * de / .03) * .7;\n' +
  '  float k = min(F * 1.9 * (.75 + .5 * vnoise(vW.zy * 2.3 + vW.x)), 1.);\n' +
  '  gl_FragColor = vec4(env * k * uK, k + .08); }';
/* the sky: three colours top to horizon, a haze on the horizon, the sun's glow, stars at night */
const SKY_V = 'varying vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); gl_Position.z = gl_Position.w; }';
const SKY_F = 'uniform vec3 uTop, uMid, uHor, uGlow, uSun; uniform vec4 uHz; uniform float uStars, uSkyY;\nvarying vec3 vDir;\n' +
  'float h31(vec3 p){ p = fract(p * .1031); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }\n' +
  'void main(){\n' +
  '  vec3 d = normalize(vDir); float y = d.y * uSkyY;\n' +      /* uSkyY: how much nearer the horizon the sky's colours lie (look.skyY; 1 in most scenes) */
  '  vec3 c = mix(uHor, uMid, smoothstep(-.01, .12, y)); c = mix(c, uTop, smoothstep(.07, .34, y));\n' +
  '  c += uHor * .3 * exp(-abs(y) * 30.);\n' +
  '  float up = max(y, 0.), az = max(dot(normalize(d.xz + 1e-5), normalize(uSun.xz + 1e-5)), 0.);\n' +          /* the haze (uHz: fall-off and strength all round; fall-off and strength towards the sun). */
  '  c += uGlow * (exp(-up * uHz.x) * uHz.y + exp(-up * uHz.z) * pow(az, 5.) * uHz.w);\n' +                    /* It rises from the horizon and lies low under and beside the sun: there was a ball of glow round the sun, which the owner disliked */
  '  if (uStars > 0.){ vec3 q = d * 300.; vec3 id = floor(q); float h = h31(id);\n' +
  '    vec3 f = fract(q) - .5 - (vec3(h31(id + 1.7), h31(id + 3.1), h31(id + 5.3)) - .5) * .6;\n' +
  '    c += vec3(1., .86, 1.) * smoothstep(.24, .0, length(f)) * step(.986, h) * smoothstep(.03, .3, y) * uStars * (.35 + 1.6 * fract(h * 37.)); }\n' +
  '  gl_FragColor = vec4(c, 1.);\n}';
/* the sun: a disc, warm at the top and hot pink below, cut by bands that thicken towards the horizon */
const SUN_V = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }';
/* the sun: a crisp disc, yellow at its top through orange to pink at its foot, and a glow outside it that fades outward from its
   edge; its lower part cut by gaps that rise: each opens wide at its foot, thins as it climbs, and closes at .62 of its height
   (uT: how far the gaps have risen, in gap spacings; it only matters by its fraction) */
const SUN_GS = 1.4;                                        // the sun's quad reaches this far past its disc, for the glow
const SUN_F = 'uniform vec3 uTop, uMid, uBot, uRim; uniform float uI, uT, uHalo;\nvarying vec2 vUv;\n' +
  'void main(){\n' +
  '  vec2 p = (vUv * 2. - 1.) * ' + SUN_GS.toFixed(2) + '; float r = length(p), w = fwidth(r);\n' +           /* the disc is r < 1 */
  '  float disc = 1. - smoothstep(1. - w, 1., r), a = disc;\n' +                                              /* a crisp edge */
  '  float y = p.y * .5 + .5, g = fract(y * 13. + .35 - uT), th = clamp((.62 - y) * 1.15, 0., .9), gw = fwidth(y * 13.);\n' +
  '  a *= y < .62 ? smoothstep(th - gw, th + gw, g) : 1.;\n' +
  '  vec3 c = mix(mix(uBot, uMid, smoothstep(.16, .55, y)), uTop, smoothstep(.5, .96, y)) * uI;\n' +           /* three colours foot to top, clean to the edge */
  '  float o = clamp((r - 1.) / ' + (SUN_GS - 1).toFixed(2) + ', 0., 1.), halo = (1. - disc) * pow(1. - o, 2.6) * uHalo;\n' +   /* the glow: brightest at the edge, fading outward */
  '  gl_FragColor = vec4(c * a + uRim * halo, a);\n}';
/* the wet street. One mirror lies under the whole scene, but a wet road is no mirror (the owner: "too clean and perfect, it
   looks more like water or a mirror ... more of a rough look like real wet asphalt"; the concrete "a bit cleaner", with "real
   texture"). So what the mirror saw is never shown as it is:
   - It is smeared down the screen, the way rough wet ground draws a lamp out into a streak towards whoever is looking: eleven
     samples in a line, strongest at the mirror's own place with a long tail, each from a softened copy of the mirror's picture
     (its mipmaps; makeSea turns them on). How long the smear is, is how rough the ground is there: a fifth of the screen's
     height either way on the roughest road, next to nothing in a puddle. It never reaches past the horizon.
   - Each pixel takes its samples from a slightly different height (a fixed scatter, the same every frame), so a streak is made
     of grains, as a real one is, and a small bright thing gives a streak and not a row of copies.
   - The road is asphalt: a scan of a real one (tAsph, images/synth/ground-asphalt.webp, grey: its grain), drawn out along the
     street so that near us it is a speckle of a pixel or two. Its pores give little back, a few grains glint, and each grain
     mirrors from a little elsewhere. Rougher and wetter patches some metres across come from the concrete scan's dips, seen
     very large. (Patches must be soft and large: sharp ones a step apart made the road look like choppy water.)
   - Inside uPlaza (x0, z0, x1, z1; a scene that sets none has none) the ground is a plaza of concrete slabs: a scan of a real
     floor (tConc, ground-concrete.webp: r its tone, g how rough, b where it dips), each slab its own piece of it. Smoother
     than the road, so its reflections are cleaner; clearest where water stands in the dips. Each slab lies a little out of
     level (the reflection steps a touch from slab to slab), with dark joints between, averaged over the pixel (a box filter,
     after Quilez) so a row too far off to draw fades out instead of crawling.
   - Past the quay (z < uQuay) it is the bay's water, as it was: nearly a mirror.
   The scans come through their own mipmaps, so grain too far off to see is its average, and the picture holds still. */
const ST_N = SMALL ? 7 : 11;                                   // samples down a streak (fewer on a phone)
const STREET = {
  name:'SynthStreet',
  uniforms:{ color:{ value:null }, tDiffuse:{ value:null }, textureMatrix:{ value:null }, uDeep:{ value:null }, uFog:{ value:null }, uFogR:{ value:null }, uRip:{ value:1 }, uQuay:{ value:-1e6 }, uTime:{ value:0 },
             uPlaza:{ value:null }, uPave:{ value:null }, uTile:{ value:1.2 }, tAsph:{ value:null }, tConc:{ value:null }, uRT:{ value:null }, uCot:{ value:4.4 }, uEdge:{ value:null }, uShTex:{ value:null }, uShBox:{ value:null }, uShK:{ value:1 }, uSunC:{ value:null }, uSunL:{ value:null } },
  vertexShader:'uniform mat4 textureMatrix; varying vec4 vUv; varying vec3 vW;\n' +
    'void main(){ vUv = textureMatrix * vec4(position, 1.); vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader:'uniform vec3 color, uDeep, uFog, uPave; uniform sampler2D tDiffuse, tAsph, tConc; uniform vec2 uFogR, uRT; uniform float uQuay, uTile, uCot, uTime; uniform vec4 uPlaza;\nvarying vec4 vUv; varying vec3 vW;\n' + GLSL_HASH +
    'const float JN = 46.;\n' +                                                                   /* a slab is this many joints wide */
    'uniform vec4 uEdge[24]; uniform sampler2D uShTex; uniform vec4 uShBox; uniform float uShK; uniform vec3 uSunC, uSunL;\n' +
    'void main(){\n' +
    '  vec3 V = cameraPosition - vW; float d = length(V); V /= d; vec2 p = vW.xz;\n' +
    '  float water = 1. - step(uQuay, vW.z);\n' +                                                 /* beyond the quay (z < uQuay): water */
    '  vec2 pin = step(uPlaza.xy, p) * step(p, uPlaza.zw); float plaza = pin.x * pin.y, road = (1. - plaza) * (1. - water);\n' +      /* the plaza: its slabs counted from the corner by the street */
    '  vec2 q = (p - uPlaza.zy) / uTile + .5 / JN, qw = max(fwidth(q), vec2(1e-5)), qa = q + .5 * qw, qb = q - .5 * qw;\n' +
    '  vec2 jc = clamp((floor(qa) + min(fract(qa) * JN, 1.) - floor(qb) - min(fract(qb) * JN, 1.)) / (JN * qw), 0., 1.);\n' +
    '  float joint = plaza * (1. - (1. - jc.x) * (1. - jc.y));\n' +
    '  vec2 id = floor(q); float fine = plaza * (1. - smoothstep(.2, .7, max(qw.x, qw.y))), slab = (h21(id) - .5) * fine;\n' +      /* (slabs too small to tell apart are all alike) */
    '  float lowN = vnoise(p * .16 + 3.) * .65 + vnoise(p * .55) * .35;\n' +                      /* broad patches, wetter and drier */
    /* the road */
    '  float g1 = texture2D(tAsph, p * vec2(.33, .083)).r, g2 = texture2D(tAsph, p * vec2(.161, .04) + vec2(.371, .617)).r;\n' +     /* the grain, at two sizes. Drawn out along the street (a grain is a few millimetres: seen this low and this far off it would be far finer than a pixel in depth, so nothing), so that near us it is a speckle of a pixel or two, and gone further off */
    '  float g3 = texture2D(tConc, mat2(.6, .8, -.8, .6) * p / 23. + .37).b;\n' +                                                      /* the patches a road has, some metres across: rougher here, wetter there (the concrete scan's dips, seen very large: soft shapes from a real surface) */
    '  float grain = g1 * .5 + g2 * .5, roughA = clamp(.8 + (g3 - .5) * .55 + (.5 - lowN) * .3, .5, 1.);\n' +
    /* (round 2, the owner: "the road doesn't look much like asphalt at the moment, the roughness is incredibly subtle and looks two
       dimensional ... it looks perfectly uniform because there are no puddles ... more like a dirty mirror than a wet road".) Puddles
       (pud), where water stands: still, nearly a mirror, darker. Between them the asphalt only damp: rougher, giving back less and
       blurrier, the stones showing. And the stones' relief (an, a normal from the scan, only where a stone is bigger than a pixel),
       so their tops catch the low sun */
    '  float pn = vnoise(p * vec2(.2, .13) + 1.3) * .6 + vnoise(p * vec2(.6, .45) + 7.1) * .25 + (1. - g3) * .3 + (grain - .5) * .07;\n' +      /* (round 4: its edge broken by the stones, and soft) */
    '  float pud = road * smoothstep(.57, .65, pn), prim = road * smoothstep(.46, .6, pn) * (1. - pud);\n' +      /* prim: the rim round a puddle, asphalt soaked dark */
    '  float dry = road * (1. - smoothstep(.36, .5, pn)) * smoothstep(.62, .78, lowN);\n' +      /* the drier patches */
    '  float pf = length(fwidth(p)), relief = road * (1. - pud) * (1. - smoothstep(.015, .06, pf));\n' +
    '  vec2 ap = p * .7; float ah = texture2D(tAsph, ap).r, ahx = texture2D(tAsph, ap + vec2(.002, 0.)).r, ahz = texture2D(tAsph, ap + vec2(0., .002)).r;\n' +
    '  vec3 an = normalize(vec3((ah - ahx) * 9. * relief, 1., (ah - ahz) * 9. * relief));\n' +
    '  roughA = mix(clamp(roughA + .15, .5, 1.), .04, pud);\n' +
    /* the plaza */
    '  vec2 pc = p / 4.1; vec3 C = textureGrad(tConc, pc + vec2(h21(id + 1.3), h21(id + 5.1)) * plaza, dFdx(pc), dFdy(pc)).rgb;\n' +
    '  float pudC = smoothstep(.42, .8, (1. - C.b) * .6 + lowN * .5 + slab * .12);\n' +            /* water stands in its dips */
    '  float roughC = clamp(.28 + (C.g - .5) * .35 + slab * .1 - pudC * .2, .05, .45);\n' +
    '  float rough = mix(mix(roughA, roughC, plaza), .155, water);\n' +
    '  vec2 su = (p - uShBox.xy) / uShBox.zw; float sh = su.x > 0. && su.x < 1. && su.y > 0. && su.y < 1. ? texture2D(uShTex, su).r : 1.;\n' +      /* the low sun's shadow here (1: in the sun) */
    /* the gutter along each kerb (2026-11-29): a channel of smoother, darker stone some 30 cm wide where water stands, a joint at its
       edge, and every dozen metres a drain's grate (the kerbs: uEdge, the pavements' edges) */
    '  float ge = 1e4, gal = 0.; for (int i = 0; i < 24; i++){ vec4 s = uEdge[i]; vec2 ab = s.zw - s.xy, ap = p - s.xy; float L2 = max(dot(ab, ab), 1e-6), t = clamp(dot(ap, ab) / L2, 0., 1.), e = length(ap - ab * t); if (e < ge){ ge = e; gal = t * sqrt(L2); } }\n' +
    '  float gw = max(fwidth(ge), 1e-4), gut = road * (1. - smoothstep(.3 - gw, .3 + gw, ge)), gj = road * (1. - smoothstep(0., 1.5 * gw + .006, abs(ge - .31))) * (1. - smoothstep(.02, .06, gw));\n' +
    '  float ga = mod(gal + 4., 12.) - 6., grate = gut * step(abs(ga), .28) * step(ge, .26), slots = grate * smoothstep(.4, .6, fract(ga / .07)) * (1. - smoothstep(.02, .05, gw));\n' +
    '  rough = mix(rough, .12, gut * (1. - grate));\n' +
    /* what the mirror saw, smeared */
    /* the bay: a slow swell, so that it is water and not more wet concrete (the owner, 2026-11-23: "the ocean should have a slight
       wavy shimmer (not the flickering from before) like the timetable page bay scene so it looks distinguished from the wet
       concrete"). Four sizes of swell, each moving slowly, each LEFT OUT where it is finer than a pixel: this water is 40 m off
       and further, and seen this low a wave of a metre is a fraction of a pixel deep - drawn, it is a different noise every
       frame (that was "the flickering from before"). So near the quay the short swells show, further out only the long ones,
       and at the horizon none. What they do is shift where the mirror is read from, up and down and a little sideways. */
    '  vec4 uv = vUv; float fw = fwidth(p.y);\n' +
    '  if (water > .5){ float s = (vnoise(vec2(p.x * .05, p.y * .7 + uTime * .2)) - .5) * (1. - smoothstep(.15, .5, fw * .7))\n' +
    '      + (vnoise(vec2(p.x * .03 - uTime * .015, p.y * .22 + uTime * .16)) - .5) * (1. - smoothstep(.15, .5, fw * .22)) * .85\n' +
    '      + (vnoise(vec2(p.x * .017 + 3.1, p.y * .07 - uTime * .12)) - .5) * (1. - smoothstep(.15, .5, fw * .07)) * .7\n' +
    '      + (vnoise(vec2(p.x * .009 + 7.7, p.y * .024 + uTime * .09)) - .5) * (1. - smoothstep(.15, .5, fw * .024)) * .5;\n' +
    '    uv.y += s * .02 * uv.w; uv.x += s * .0012 * uv.w; }\n' +
    '  vec2 st = uv.xy / uv.w;\n' +
    '  st += (vec2(g1, g2) - .5) * vec2(.004, .02) * roughA * road * (1. - pud) + an.xz * vec2(.004, .016) * relief;\n' +                         /* each grain mirrors from a little elsewhere */                         /* each grain mirrors from a little elsewhere */
    '  st += (vec2(h21(id + 3.7), h21(id + 9.2)) - .5) * vec2(.0015, .0035) * fine;\n' +          /* each slab lies a little out of level */
    '  float Sv = mix(.004, .2, rough * rough);\n' +                                              /* the streak\'s half-length, in screen heights */
    '  float below = .5 * uCot * V.y / sqrt(max(1. - V.y * V.y, 1e-4)), up = min(1., below * .85 / Sv);\n' +      /* how far under the horizon this is (the streak stops short of it) */
    '  float stp = Sv * ' + (2 / (ST_N - 1)).toFixed(4) + ', lod0 = log2(max(stp * uRT.y, 1.)) - .9, lodMax = log2(max(below * uRT.y * .6, 1.));\n' +      /* each sample half as wide as the gap to the next... */
    '  float jit = (h21(gl_FragCoord.xy) - .5) * stp * (1. - .7 * plaza);\n' +                                        /* ...and every pixel takes its samples from a slightly different height, so the streak is made of grains (as a real one is), not of copies */
    '  vec3 refl = vec3(0.); float ws = 0.;\n' +
    '  for (int i = 0; i < ' + ST_N + '; i++){ float t = float(i) * ' + (2 / (ST_N - 1)).toFixed(4) + ' - 1., w = exp(-2.4 * abs(t)), o = t * Sv + jit;\n' +
    '    vec3 s = textureLod(tDiffuse, st + vec2(0., o * (o > 0. ? up : 1.)), min(lod0 + abs(t) * 1.3, lodMax)).rgb; float sum = s.r + s.g + s.b;\n' +
    '    if (sum > -1. && sum < 150.){ refl += s * w; ws += w; } }\n' +                            /* (a sample that is not a number is left out: one bad pixel would otherwise darken a whole patch for a frame) */
    '  refl /= max(ws, 1e-4);\n' +
    '  float fr = .05 + .95 * pow(1. - max(V.y, 0.), 5.);\n' +
    '  float wetA = mix(mix(.6, .28, roughA) * (.4 + 1.1 * grain + 7. * pow(max(grain - .6, 0.), 2.)), .97, pud);\n' +      /* damp asphalt gives back less; a puddle nearly all */      /* the pores give little back; a few grains glint */
    '  float wetC = mix(.6, .93, pudC) * (1. + .2 * slab) * (1. - .5 * joint) * (1.1 - .25 * C.g);\n' +
    '  float k = clamp(mix(mix(wetA, wetC, plaza), .9, water) * (fr * 1.1 + .25), 0., 1.);\n' +
    '  vec3 baseA = uDeep * (.3 + 1.4 * grain) * (.75 + .5 * g3) * (1. - .55 * pud) * (1. - .45 * prim), baseC = uPave * (.55 + .9 * C.r + .3 * slab) * (1. - .45 * joint);\n' +
    '  baseA += uSunC * 3. * sh * relief * pow(max(dot(reflect(-uSunL, an), V), 0.), 16.) * smoothstep(.5, .85, ah);\n' +      /* the low sun on the stones' tops */
    '  k *= 1. - grate * .85; baseA *= (1. - .35 * gut) * (1. - .5 * gj) * (1. - .6 * slots);\n' +
    '  vec3 c = mix(mix(mix(baseA, baseC, plaza), uDeep * .865, water), refl * color, k);\n' +
    /* the low sun's shadows (uShTex: a picture of the ground's shadow, drawn once; 1 is in the sun). In shadow the ground is darker,
       its reflection too (so a shadow reads across the sun's own reflection, as in the owner's picture); in the sun it takes a
       little warm light, the stones of the road most */
    '  { float land = 1. - water;\n' +
    /* (round 3 and 4: the shadows had to be seen at a glance, without lighting the ground beige: the sun is 3.4 degrees up, so on level
       ground it gives next to no diffuse light. What it gives is glare: the wet surface mirrors it, as the sea does its "sun road". So
       the warmth is in that glare only: where the mirrored ray from this point meets the sun, drawn out towards us (wider in height
       than across, by how rough the surface is), sharp and strong in a puddle, broader and dimmer and broken by the stones on damp
       asphalt, none on a dry patch; and a faint warm tint over the rest. In shadow it is gone, and the ground cool and darker: the
       shadows cross the glare as dark bands) */
    '    vec3 rv = vec3(-V.x, V.y, -V.z); float dA = atan(rv.x, -rv.z) - atan(uSunL.x, -uSunL.z), dE = asin(clamp(rv.y, -1., 1.)) - asin(uSunL.y);\n' +
    '    float gl = (exp(-dA * dA / .0009 - dE * dE / .0025) + .25 * exp(-dA * dA / .0036 - dE * dE / .005)) * 1.3;\n' +      /* glare as a puddle (or the bay) gives it: narrow, strong */
    '    float rgA = mix(clamp(roughA, .5, 1.), .35, plaza), wA = mix(.08, .26, rgA), wE = mix(.1, .34, rgA);\n' +      /* as damp asphalt or the plaza's slabs give it: broader and dimmer (the plaza one width for every slab: their own roughness made a chequer) */
    '    float gd = (exp(-dA * dA / (wA * wA) - dE * dE / (wE * wE)) + .25 * exp(-dA * dA / (4. * wA * wA) - dE * dE / (2. * wE * wE))) * mix(1.3, .5, rgA);\n' +
    '    gd *= mix(1., .12 + 2.6 * grain * grain * grain, road) * (1. - .55 * plaza) * (1. - .9 * prim);\n' +      /* (on damp asphalt only the stones' wet tops catch it, so it is broken; none on the soaked rim round a puddle; the plaza already mirrors the sun's disc itself) */
    '    float glare = mix(mix(gd, gl, pud * pud), gl, water) * (1. - dry);\n' +
    '    vec3 lit = uSunC * (.12 + 3.6 * glare);\n' +
    '    c = c * mix(vec3(1.), vec3(.62, .68, 1.) * uShK, (1. - sh) * land) + lit * sh * land; }\n' +
    '  c = mix(c, uFog, smoothstep(uFogR.x, uFogR.y, d) * .85);\n' +
    '  gl_FragColor = vec4(c, 1.);\n}'
};
/* the sea: what the mirror saw, broken up by long slow swells; deeper colour looking down into it; fog to the horizon */
const SEA = {
  name:'SynthSea',
  uniforms:{ color:{ value:null }, tDiffuse:{ value:null }, textureMatrix:{ value:null }, uTime:{ value:0 }, uDeep:{ value:null }, uFog:{ value:null },
             uFogR:{ value:null }, uRip:{ value:1 } },
  vertexShader:'uniform mat4 textureMatrix; varying vec4 vUv; varying vec3 vW;\n' +
    'void main(){ vUv = textureMatrix * vec4(position, 1.); vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
  fragmentShader:'uniform vec3 color, uDeep, uFog; uniform sampler2D tDiffuse; uniform float uTime, uRip; uniform vec2 uFogR;\nvarying vec4 vUv; varying vec3 vW;\n' + GLSL_HASH +
    'void main(){\n' +
    '  vec3 V = cameraPosition - vW; float d = length(V); V /= d;\n' +
    '  vec2 p = vW.xz;\n' +
    '  float a1 = 1. - smoothstep(.15, .5, fwidth(p.y * .9)), a2 = 1. - smoothstep(.15, .5, fwidth(p.y * 2.3)), a3 = 1. - smoothstep(.15, .5, fwidth(p.y * 5.7));\n' +      /* swell and ripples finer than a pixel, left out: towards the horizon they were noise, a different noise every frame, and the water flickered (worst along the waterline) */
    '  float n1 = mix(.5, vnoise(vec2(p.x * .035, p.y * .9 + uTime * .2)), a1);\n' +
    '  float n2 = mix(.5, vnoise(vec2(p.x * .09 - uTime * .02, p.y * 2.3 + uTime * .33)), a2);\n' +
    '  float n3 = mix(.5, vnoise(vec2(p.x * .3, p.y * 5.7 - uTime * .5)), a3);\n' +
    '  float k = uRip / (1. + d * .004);\n' +
    '  vec2 dis = vec2((n1 - .5) * .008, (n1 * .5 + n2 * .8 + n3 * .6 - .95) * .07) * k;\n' +
    '  vec4 uv = vUv; uv.xy += dis * uv.w;\n' +
    '  float sp = .0045 * k * uv.w; vec3 refl = vec3(0.);\n' +                                   /* four samples down the reflection, averaged: drawn out a little, as on water, and steadier */
    '  for (int i = 0; i < 4; i++) refl += texture2DProj(tDiffuse, uv + vec4(0., (float(i) - 1.5) * sp, 0., 0.)).rgb * .25;\n' +
    '  float fr = .02 + .98 * pow(1. - max(V.y, 0.), 5.);\n' +
    '  vec3 c = mix(uDeep, refl * color, clamp(fr * 1.15 + .08, 0., 1.));\n' +
    '  c = mix(c, uFog, smoothstep(uFogR.x, uFogR.y, d) * .85);\n' +
    '  gl_FragColor = vec4(c, 1.);\n}'
};
/* the bloom and the last pass */
const QUAD_V = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
/* A pixel of a tower's glass can come out as not a number, or as an absurd highlight, for one frame; blurred into the bloom that
   was a white flash over the city. So: a sample that isn't a sane number counts as black (SANE), and the four samples are
   averaged by how dim they are, so one wild one can't carry the average. */
const SANE = 'float sane1(float v){ return (v > -1e4 && v < 48.) ? max(v, 0.) : 0.; }\nvec3 sane(vec3 c){ return vec3(sane1(c.r), sane1(c.g), sane1(c.b)); }\n';
const PRE_F = 'uniform sampler2D tSrc; uniform vec2 uTx; uniform float uThr, uKnee; varying vec2 vUv;\n' + SANE +
  'vec4 tap(vec2 o){ vec3 c = sane(texture2D(tSrc, vUv + uTx * o).rgb); float w = 1. / (1. + max(c.r, max(c.g, c.b))); return vec4(c * w, w); }\n' +
  'void main(){ vec4 a = tap(vec2(-1., -1.)) + tap(vec2(1., -1.)) + tap(vec2(-1., 1.)) + tap(vec2(1., 1.)); vec3 c = a.rgb / max(a.a, 1e-4);\n' +
  '  float br = max(c.r, max(c.g, c.b)), so = clamp(br - uThr + uKnee, 0., 2. * uKnee); so = so * so / (4. * uKnee + 1e-4);\n' +
  '  gl_FragColor = vec4(min(c * max(so, br - uThr) / max(br, 1e-4), vec3(16.)), 1.); }';
const DOWN_F = 'uniform sampler2D tSrc; uniform vec2 uTx; varying vec2 vUv;\n' +
  'void main(){ vec3 c = texture2D(tSrc, vUv).rgb * 4. + texture2D(tSrc, vUv + uTx * vec2(-1., -1.)).rgb + texture2D(tSrc, vUv + uTx * vec2(1., -1.)).rgb + texture2D(tSrc, vUv + uTx * vec2(-1., 1.)).rgb + texture2D(tSrc, vUv + uTx).rgb;\n' +
  '  gl_FragColor = vec4(c / 8., 1.); }';
/* steadying (TAA_F): each frame is drawn a fraction of a pixel off from the last (a different place in sixteen), and folded into
   the frames before it, so what is finer than a pixel (a palm's leaflets, far off) is seen as the average of all sixteen and no
   longer twinkles as the camera drifts. Nothing is reprojected: the scenes it runs in hardly move (the bay's camera drifts a
   twenty-fifth of a pixel a frame). The history is held within the range of this frame's neighbours (widened by uCl of that
   range), so nothing that moves can leave a trail. */
/* the steadying (2026-11-29; the owner: "the TAA is causing some mild ghosting and the bands on the sun occasionally blurring
   together"). The history is clipped to what this frame's 3 x 3 neighbourhood allows: its mean, give or take uCl of its spread (one
   standard deviation), in luma and chroma (YCoCg), the colour pulled straight towards the mean until it fits. The old clamp
   widened the neighbourhood's range by all of itself each side, so it hardly held anything back, and what moved left a trail.
   Alpha too: the picture is drawn over nothing (the sky and the sun come after, see SEP in build), and its alpha is how much of a
   pixel the scene covers */
const TAA_F = 'uniform sampler2D tCur, tHist; uniform vec2 uTx; uniform float uK, uCl; varying vec2 vUv;\n' + SANE +
  'vec3 yc(vec3 c){ return vec3(.25 * c.r + .5 * c.g + .25 * c.b, .5 * c.r - .5 * c.b, -.25 * c.r + .5 * c.g - .25 * c.b); }\n' +
  'vec3 rgb(vec3 y){ return vec3(y.x + y.y - y.z, y.x + y.z, y.x - y.y - y.z); }\n' +
  'void main(){ vec4 c0 = texture2D(tCur, vUv); vec3 c = yc(sane(c0.rgb)), m1 = vec3(0.), m2 = vec3(0.), lo = c, hi = c; float alo = c0.a, ahi = c0.a;\n' +
  '  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++){ vec4 s = texture2D(tCur, vUv + uTx * vec2(float(x), float(y))); vec3 n = yc(sane(s.rgb)); m1 += n; m2 += n * n; lo = min(lo, n); hi = max(hi, n); alo = min(alo, s.a); ahi = max(ahi, s.a); }\n' +
  '  m1 /= 9.; vec3 sg = sqrt(max(m2 / 9. - m1 * m1, 0.)) * uCl, bl = m1 - sg, bh = m1 + sg;\n' +
  '  bl = min(bl, c); bh = max(bh, c);\n' +
  '  vec4 h0 = texture2D(tHist, vUv); vec3 h = yc(sane(h0.rgb)), cen = (bl + bh) * .5, ext = (bh - bl) * .5 + 1e-5, v = h - cen, u = abs(v / ext);\n' +
  '  float m = max(u.x, max(u.y, u.z)); if (m > 1.) h = cen + v / m;\n' +
  '  gl_FragColor = vec4(max(rgb(mix(h, c, uK)), 0.), mix(clamp(h0.a, alo, ahi), c0.a, uK)); }';
/* the steadied picture over the sky and the sun, which were drawn on their own, unshifted (SEP) */
const COMB_F = 'uniform sampler2D tA, tB; varying vec2 vUv;\n' +
  'void main(){ vec4 a = texture2D(tA, vUv); gl_FragColor = vec4(a.rgb + texture2D(tB, vUv).rgb * (1. - clamp(a.a, 0., 1.)), 1.); }';
/* the street's baked layer (BAKE in build): its picture, drawn once larger than the screen, brought down to the screen's size (an
   average of four readings), and its depth (the nearest of four, kept in eight-bit channels: half floats are too coarse for it);
   then laid into each frame where it is nearer than what moves */
const BAKE_C_F = 'uniform sampler2D tC; uniform vec2 uO; varying vec2 vUv;\n' +
  'void main(){ gl_FragColor = .25 * (texture2D(tC, vUv + uO) + texture2D(tC, vUv - uO) + texture2D(tC, vUv + vec2(uO.x, -uO.y)) + texture2D(tC, vUv + vec2(-uO.x, uO.y))); }';
const BAKE_D_F = '#include <packing>\nuniform sampler2D tD; uniform vec2 uO; varying vec2 vUv;\n' +
  'void main(){ float d = min(min(texture2D(tD, vUv + uO).x, texture2D(tD, vUv - uO).x), min(texture2D(tD, vUv + vec2(uO.x, -uO.y)).x, texture2D(tD, vUv + vec2(-uO.x, uO.y)).x));\n' +
  '  gl_FragColor = packDepthToRGBA(min(d, .9999999)); }';
const BAKE_F = '#include <packing>\nuniform sampler2D tC, tD; varying vec2 vUv;\n' +
  'void main(){ vec4 c = texture2D(tC, vUv); if (c.a < .002) discard; gl_FragColor = c; gl_FragDepth = unpackRGBAToDepth(texture2D(tD, vUv)); }';
const UP_F = 'uniform sampler2D tSrc; uniform vec2 uTx; uniform float uW; varying vec2 vUv;\n' +
  'void main(){ vec3 c = texture2D(tSrc, vUv + vec2(-2. * uTx.x, 0.)).rgb + texture2D(tSrc, vUv + vec2(2. * uTx.x, 0.)).rgb + texture2D(tSrc, vUv + vec2(0., -2. * uTx.y)).rgb + texture2D(tSrc, vUv + vec2(0., 2. * uTx.y)).rgb;\n' +
  '  c += (texture2D(tSrc, vUv + uTx * vec2(-1., 1.)).rgb + texture2D(tSrc, vUv + uTx).rgb + texture2D(tSrc, vUv - uTx).rgb + texture2D(tSrc, vUv + uTx * vec2(1., -1.)).rgb) * 2.;\n' +
  '  gl_FragColor = vec4(c * uW / 12., 1.); }';
const COMP_F = 'uniform sampler2D tScene, tBloom; uniform float uBloom, uExp, uGrain, uSeed, uVig; uniform vec2 uSide, uSideM; varying vec2 vUv;\n' + SANE +
  'vec3 aces(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }\n' +
  'void main(){\n' +
  '  vec3 c = sane(texture2D(tScene, vUv).rgb) + sane(texture2D(tBloom, vUv).rgb) * uBloom;\n' +
  '  c = aces(c * uExp);\n' +
  '  vec2 q = vUv - .5; c *= 1. - uVig * dot(q, q);\n' +
  '  c *= 1. - uSide.y * smoothstep(uSide.x, 1., abs(vUv.x * uSideM.x + uSideM.y - .5) * 2.);\n' +      /* a scene's own darkening of the far sides on a very wide window (look.sideA), across its still's picture (uSideM: where this window lies in it) */
  '  c = mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c));\n' +
  '  vec3 h3 = fract(vec3(gl_FragCoord.xy, uSeed) * .1031); h3 += dot(h3, h3.zyx + 31.32); c += (fract((h3.x + h3.y) * h3.z) - .5) * uGrain;\n' +
  '  gl_FragColor = vec4(c, 1.);\n}';

/* ═══════════════ building a scene ═══════════════ */
async function build(canvas, kind, dark){
  const want = MODELS[kind] || [], extra = EXTRAS[kind] || [];
  const water = kind !== 'drive';
  const [T, RF, ...bufs] = await Promise.all([import(LIB), water ? import(REFL) : null,
    ...want.map(n => fetch('/models/synth/' + n + '.glb').then(r => { if (!r.ok) throw new Error('model ' + n); return r.arrayBuffer(); })),
    ...extra.map(n => fetch('/models/synth/' + n + '.glb').then(r => r.ok ? r.arrayBuffer() : null).catch(() => null))]);
  const M = {}; want.forEach((n, i) => Object.assign(M, parseGlb(T, bufs[i])));
  extra.forEach((n, i) => { const buf = bufs[want.length + i]; if (buf) try { Object.assign(M, parseGlb(T, buf)); } catch {} });

  const renderer = new T.WebGLRenderer({ canvas, antialias:false, alpha:false, depth:true, stencil:false, powerPreference:'low-power' });
  renderer.setPixelRatio(1); renderer.autoClear = false; renderer.info.autoReset = false;      // counted per frame (all passes), not per render call
  /* the pictures it draws into: half-float (light brighter than white, for the bloom) and, on a computer, smoothed edges (four
     samples a pixel). Not every graphics chip and browser can make every one of these (some Macs: half-float that can be
     drawn into but not with four samples), and one that can't isn't an error: the picture just comes out black, or never
     comes. So each is tried on a small picture first (bufOk: does the framebuffer come out complete, with no error?), best
     first, and the first that works is used. */
  const glc = renderer.getContext(), ext = renderer.extensions;
  const bufOk = (type, samples) => { let rt = null; try { while (glc.getError()) {}
      rt = new T.WebGLRenderTarget(4, 4, { type, samples, depthBuffer:true }); renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 1); renderer.clear();
      return glc.checkFramebufferStatus(glc.FRAMEBUFFER) === glc.FRAMEBUFFER_COMPLETE && glc.getError() === glc.NO_ERROR; }
    catch { return false; } finally { renderer.setRenderTarget(null); if (rt) rt.dispose(); } };
  const floatOk = ext.has('EXT_color_buffer_float') || ext.has('EXT_color_buffer_half_float');
  const NS = SMALL ? 0 : 4, BUF = [[T.HalfFloatType, NS], [T.HalfFloatType, 0], [T.UnsignedByteType, NS], [T.UnsignedByteType, 0]].filter(([ty, n], i, all) => (ty !== T.HalfFloatType || floatOk) && all.findIndex(q => q[0] === ty && q[1] === n) === i).find(([ty, n]) => bufOk(ty, n)) || [T.UnsignedByteType, 0];
  const hdr = BUF[0] === T.HalfFloatType, RT_TYPE = BUF[0], RT_SAMPLES = BUF[1];
  const dispose = [];                                         // everything to give back at the end
  const keep = o => { dispose.push(o); return o; };

  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(36, 16 / 9, .5, 1400);
  const fog = new T.Fog(0x000000, 60, 900); scene.fog = fog;

  /* the sky: a sphere that goes where the camera goes */
  const skyU = { uTop:{ value:new T.Color() }, uMid:{ value:new T.Color() }, uHor:{ value:new T.Color() }, uGlow:{ value:new T.Color() }, uSun:{ value:new T.Vector3(0, .07, -1) }, uStars:{ value:0 }, uHz:{ value:new T.Vector4(14, .2, 7, .45) }, uSkyY:{ value:1 } };
  const skyMat = keep(new T.ShaderMaterial({ uniforms:skyU, vertexShader:SKY_V, fragmentShader:SKY_F, side:T.BackSide, depthWrite:false, fog:false }));
  const skyGeo = keep(new T.SphereGeometry(1000, 40, 20));
  const sky = new T.Mesh(skyGeo, skyMat); sky.renderOrder = -2; sky.frustumCulled = false; scene.add(sky);
  /* the sun */
  const sunU = { uTop:{ value:new T.Color() }, uMid:{ value:new T.Color() }, uBot:{ value:new T.Color() }, uRim:{ value:new T.Color() }, uI:{ value:2 }, uT:{ value:0 }, uHalo:{ value:.5 } };
  const sunMat = keep(new T.ShaderMaterial({ uniforms:sunU, vertexShader:SUN_V, fragmentShader:SUN_F, transparent:true, depthWrite:false, fog:false,
    blending:T.CustomBlending, blendSrc:T.OneFactor, blendDst:T.OneMinusSrcAlphaFactor }));
  const sunGeo = keep(new T.PlaneGeometry(2, 2));
  const sun = new T.Mesh(sunGeo, sunMat); sun.renderOrder = -1; sun.frustumCulled = false; scene.add(sun);
  const SUN_D = 900, SUN_RISE = .16;                          /* the gaps in the sun climb one spacing (a thirteenth of its height) in about six seconds: a few pixels a second */
  let sunDir = new T.Vector3(0, .07, -1).normalize(), sunR = 120;
  const placeSun = () => { sun.position.copy(camera.position).addScaledVector(sunDir, SUN_D); sun.scale.setScalar(sunR * SUN_GS); sun.lookAt(camera.position); sky.position.copy(camera.position); };

  /* the one light, and what the sky gives back */
  const light = new T.DirectionalLight(0xffffff, 2); scene.add(light); scene.add(light.target);
  const hemi = new T.HemisphereLight(0xffffff, 0x000000, .5); scene.add(hemi);
  const pmrem = new T.PMREMGenerator(renderer);
  let envRT = null;
  const envScene = new T.Scene();
  const envSky = new T.Mesh(skyGeo, skyMat); envSky.scale.setScalar(.04); envScene.add(envSky);
  const envSun = new T.Mesh(sunGeo, sunMat); envScene.add(envSun);
  const makeEnv = () => {
    envSun.position.copy(sunDir).multiplyScalar(30); envSun.scale.setScalar(sunR * 30 / SUN_D * SUN_GS); envSun.lookAt(0, 0, 0);
    const u = skyU.uStars.value; skyU.uStars.value = 0;
    const rt = pmrem.fromScene(envScene, 0, .1, 100);
    skyU.uStars.value = u;
    if (envRT) envRT.dispose(); envRT = rt; scene.environment = rt.texture;
    /* Three.js (r163 on) gives every material the scene's sky light at full strength, whatever its envMapIntensity says: that only
       counts for a material carrying the map itself. The scenes were tuned by eye with that, so they are left as they are; a
       material that sets userData.envK ([dusk, night]) carries the map, and gets that strength (see setMode). */
    scene.traverse(o => { const m = o.material; if (m && m.userData && m.userData.envK) m.envMap = rt.texture; });
  };

  /* materials */
  const std = o => keep(new T.MeshStandardMaterial(Object.assign({ roughness:.8, metalness:0 }, o)));
  const neonMats = [];                                        // lines and strips that glow in the theme's pink
  const neon = (k, o) => { const m = keep(new T.MeshBasicMaterial(Object.assign({ color:0xffffff }, o))); m.userData.k = k; neonMats.push(m); return m; };
  const neonLine = k => { const m = keep(new T.LineBasicMaterial({ color:0xffffff })); m.userData.k = k; neonMats.push(m); return m; };

  /* palms (palmArrays): a geometry per variant, made once and shared; dark against the sky, lit round the edges by the low sun */
  const palmMat = std({ color:'#ffffff', roughness:.8, vertexColors:true, side:T.DoubleSide, envMapIntensity:.35 }); palmMat.userData.dyn = true;
  /* the fronds sway, a little and slowly (the owner asked): about six seconds a swing, a frond's tip moving some fifteen
     centimetres either way, in a breeze that comes and goes; the trunk keeps still */
  const palmU = { value:0 };
  palmMat.onBeforeCompile = sh => { sh.uniforms.uSway = palmU;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 sway; uniform float uSway;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n{ float g = .65 + .35 * sin(uSway * .43 + sway.y * .2);\n' +
        '  transformed += vec3(sin(uSway * 1.05 + sway.y), .4 * sin(uSway * 1.7 + sway.y * 1.9), .8 * cos(uSway * .83 + sway.y * 1.3)) * sway.x * .16 * g; }'); };
  palmMat.customProgramCacheKey = () => 'sy-palm';
  const palmGeo = [];
  const palm = (v, x, z, s, ry) => {
    if (!palmGeo[v]){
      const a = palmArrays(PALM_SEEDS[v]), g = keep(new T.BufferGeometry());
      g.setAttribute('position', new T.BufferAttribute(a.pos, 3)); g.setAttribute('color', new T.BufferAttribute(a.col, 3)); g.setAttribute('sway', new T.BufferAttribute(a.sw, 2));
      g.computeVertexNormals(); g.computeBoundingSphere(); palmGeo[v] = g;
    }
    const m = new T.Mesh(palmGeo[v], palmMat); m.position.set(x, -.1, z); m.scale.setScalar(s); m.rotation.y = ry; scene.add(m); return m;
  };
  const _m = new T.Matrix4(), _q = new T.Quaternion(), _e = new T.Euler(), _s = new T.Vector3(), _p = new T.Vector3();
  /* the sea */
  let sea = null;
  const makeSea = (size, rip, shader) => {
    const g = keep(new T.PlaneGeometry(size, size));
    if (RF){      // (the mirror's own picture is ordinary 8-bit: it needs no half-float buffers, so it is there on a device that has none)
      sea = new RF.Reflector(g, { textureWidth:256, textureHeight:256, multisample:SMALL ? 0 : 4, clipBias:.002, shader:shader || SEA });      // smoothed edges in the reflection too (they were jagged, and sparkled as the water moved)
      const u = sea.material.uniforms; u.uDeep.value = new T.Color(); u.uFog.value = new T.Color(); u.uFogR.value = new T.Vector2(80, 900); u.uRip.value = rip || 1;
      u.color.value = new T.Color(.92, .9, .95);
      /* The mirror's own picture is drawn without the frame's fraction-of-a-pixel shift (the steadying's: see render). It is half
         the screen's size, so that shift moved every small bright thing in it (a lit window) on and off its pixels, a different
         way each frame: the reflections flickered. Drawn from the same place every frame it holds still, and the steadying
         still smooths how the water shows it. (The camera's own shift is put back before the main picture goes on.) */
      const drawMirror = sea.onBeforeRender;
      sea.onBeforeRender = function(r, s, cam){ if (!(jitX || jitY)) return drawMirror.call(this, r, s, cam);
        view(0, 0); drawMirror.call(this, r, s, cam); view(jitX, jitY); };
      if (u.uPlaza){ u.uPlaza.value = new T.Vector4(1, 1, 0, 0); u.uPave.value = new T.Color(0, 0, 0); }      // (no plaza, until a scene lays one)
      if (u.uShTex){ const wt = keep(new T.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1)); wt.needsUpdate = true; u.uShTex.value = wt; u.uShBox.value = new T.Vector4(0, 0, 1, 1); u.uSunC.value = new T.Color(0, 0, 0); u.uSunL.value = new T.Vector3(0, 1, 0); }      /* (no shadows until a scene draws them) */
      if (u.uRT){ u.uRT.value = new T.Vector2(256, 256);          /* the street: the mirror's picture with its softened copies (mipmaps), for smearing; and a flat grey until the ground's scans come */
        const rt = sea.getRenderTarget(); rt.texture.generateMipmaps = true; rt.texture.minFilter = T.LinearMipmapLinearFilter;
        const flat = keep(new T.DataTexture(new Uint8Array([128, 128, 128, 255]), 1, 1)); flat.needsUpdate = true; u.tAsph.value = u.tConc.value = flat; }
      dispose.push({ dispose:() => sea.dispose() });
    } else sea = new T.Mesh(g, std({ color:'#0c0716', roughness:.12, metalness:.9 }));
    sea.rotation.x = -Math.PI / 2; scene.add(sea); sea.userData.dyn = true;      /* (dyn: changes from frame to frame, so never baked: see BAKE) */
    return sea;
  };

  /* geometry from plain arrays (geo: its normals worked out; geoN: [positions, normals]) */
  const geo = a => { const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute(a, 3)); g.computeVertexNormals(); return g; };
  const geoN = a => { const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute(a[0], 3)); g.setAttribute('normal', new T.Float32BufferAttribute(a[1], 3)); return g; };
  /* a soft round glow (white, its alpha falling off through stops), for halos and pools of light */
  const glowTex = (w, h, stops) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.translate(w / 2, h / 2); x.scale(w / 2, h / 2);
    const gr = x.createRadialGradient(0, 0, 0, 0, 0, 1); stops.forEach(q => gr.addColorStop(q[0], 'rgba(255,255,255,' + q[1] + ')')); x.fillStyle = gr; x.fillRect(-1, -1, 2, 2); return keep(new T.CanvasTexture(c)); };
  /* the towers (models/synth/towers.glb), placed from a list [{ n, x, z, s, ry }]: their windows lit in strips by the shader, a
     fixed pattern (made from where each window is), the colour one uniform for all (pal.win) */
  let towerMat = null;
  const towers = list => {
    if (!towerMat){
      const win = { uWin:{ value:new T.Color() } };
      const wallMat = std({ color:'#0c0a12', roughness:.42, metalness:.35, envMapIntensity:.9, vertexColors:true });
      wallMat.onBeforeCompile = sh => {
        sh.uniforms.uWin = win.uWin;
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSyW; varying vec3 vSyN;')
          .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\n#ifdef USE_INSTANCING\n vSyW = (modelMatrix * instanceMatrix * vec4(transformed, 1.)).xyz; vSyN = mat3(modelMatrix) * mat3(instanceMatrix) * objectNormal;\n#else\n vSyW = (modelMatrix * vec4(transformed, 1.)).xyz; vSyN = mat3(modelMatrix) * objectNormal;\n#endif');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vSyW; varying vec3 vSyN; uniform vec3 uWin;\n' + GLSL_HASH)
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' +
            '{ vec3 n = normalize(vSyN); float side = step(.7, 1. - abs(n.y));\n' +
            '  vec2 td = normalize(vec2(-n.z, n.x) + 1e-5); float u = dot(vSyW.xz, td) / 3.2, fy = vSyW.y / 3.6;\n' +
            '  float row = floor(fy), cl = floor(u), fo = floor(dot(vSyW.xz, vec2(n.x, n.z)) * .05) * 17., wu = fwidth(u), wy = fwidth(fy), f = fract(u);\n' +
            /* Each window's edge is drawn a pixel soft, and where a lit window meets a dark one the two are blended across that
               pixel. With hard edges, each frame (drawn a fraction of a pixel off from the last, for the steadying) saw a window's
               edge as wholly lit or wholly dark, and the windows twinkled; so did their reflections in the water. Further off than
               a pixel a window, they are their average. */
            '  float cn = cl + (f > .5 ? 1. : -1.), h = h21(vec2(row, cl + fo)), hn = h21(vec2(row, cn + fo));\n' +
            '  float b0 = step(.42, h21(vec2(row * 1.3, floor(cl / 5.) + 3.))) * step(.18, h) * (.55 + .9 * fract(h * 7.));\n' +
            '  float b1 = step(.42, h21(vec2(row * 1.3, floor(cn / 5.) + 3.))) * step(.18, hn) * (.55 + .9 * fract(hn * 7.));\n' +
            '  float lit = mix(b0, b1, f > .5 ? .5 * smoothstep(1. - wu, 1., f) : .5 * (1. - smoothstep(0., wu, f)));\n' +
            '  lit = mix(lit, .476, smoothstep(.5, 1.5, wu));\n' +
            '  float e = max(.03, wy), inRow = smoothstep(.33 - e, .33 + e, fract(fy)) * (1. - smoothstep(.67 - e, .67 + e, fract(fy)));\n' +
            '  inRow = mix(inRow, .34, smoothstep(.35, .9, wy));\n' +
            '  totalEmissiveRadiance += uWin * lit * inRow * side * step(6., vSyW.y); }');
      };
      wallMat.customProgramCacheKey = () => 'sy-windows2';
      towerMat = { wall:wallMat, frame:std({ color:'#120e1a', roughness:.5, metalness:.4, envMapIntensity:.8 }), dark:std({ color:'#07050b', roughness:.7 }),
                   glass:std({ color:'#0a0812', roughness:.3, metalness:.75, envMapIntensity:1.1 }) };       // not a mirror: a mirror that small catches the sun for one frame at a time
      pal.win = win.uWin;
    }
    for (const n of ['tower-a', 'tower-c', 'tower-e']){
      const items = list.filter(t => t.n === n); if (!items.length || !M[n]) continue;
      for (const part in M[n].parts){
        const im = new T.InstancedMesh(M[n].parts[part], towerMat[part] || towerMat.dark, items.length);
        items.forEach((t, i) => { _e.set(0, t.ry, 0); _q.setFromEuler(_e); _s.set(t.s, t.s * (t.sy || 1.15), t.s); _p.set(t.x, t.y == null ? 2.5 : t.y, t.z); im.setMatrixAt(i, _m.compose(_p, _q, _s)); });
        im.computeBoundingSphere(); scene.add(im);
      }
    }
  };
  /* a street light: a slim dark pole, an arm out to -x, a hood and a warm glowing lens under it (its halo and pool are the scene's) */
  let lampParts = null;
  const lamp = () => {
    if (!lampParts){
      const pole = keep(new T.CylinderGeometry(.06, .09, 6.3, 10)); pole.translate(0, 3.15, 0);
      const arm = keep(new T.BoxGeometry(1.75, .07, .07)); arm.translate(-.82, 6.25, 0);
      const hood = keep(new T.BoxGeometry(.62, .12, .3)); hood.translate(-1.62, 6.24, 0);
      const lens = keep(new T.BoxGeometry(.52, .04, .22)); lens.translate(-1.62, 6.16, 0);
      lampParts = { pole, arm, hood, lens, metal:std({ color:'#140c1c', roughness:.45, metalness:.6 }), glow:keep(new T.MeshBasicMaterial({ color:new T.Color(4, 1.9, .9) })) };
    }
    const L = lampParts, g = new T.Group();
    g.add(new T.Mesh(L.pole, L.metal), new T.Mesh(L.arm, L.metal), new T.Mesh(L.hood, L.metal), new T.Mesh(L.lens, L.glow));
    return g;
  };
  /* a low island of sand: a flattened dome, its edge ragged and its top uneven, so it isn't a disc */
  const islet = (x, z, rx, rz, h, seed) => {
    const r = rnd(seed), ph = [r() * 6.3, r() * 6.3, r() * 6.3];
    const g = keep(new T.SphereGeometry(1, 28, 8, 0, Math.PI * 2, 0, Math.PI / 2)), p = g.attributes.position;
    for (let i = 0; i < p.count; i++){
      const a = Math.atan2(p.getZ(i), p.getX(i)), k = 1 + .16 * Math.sin(a * 3 + ph[0]) + .09 * Math.sin(a * 7 + ph[1]) + .05 * Math.sin(a * 13 + ph[2]);
      const y = p.getY(i);
      p.setXYZ(i, x + p.getX(i) * rx * k, Math.pow(y, 1.7) * h * (1 + .25 * Math.sin(a * 5 + ph[1])) - .3, z + p.getZ(i) * rz * k);
    }
    g.computeVertexNormals();
    scene.add(new T.Mesh(g, std({ color:'#0d0810', roughness:.95, flatShading:true, envMapIntensity:.3 })));
  };
  /* a range of hills: a strip of ground raised into peaks, flat-shaded, and (glow) a lit line along the crest */
  const range = o => {
    const r = rnd(o.seed), W = o.x1 - o.x0, D = o.depth;
    const peaks = Array.from({ length:o.n }, () => ({ x:o.x0 + r() * W, w:o.wMin + r() * (o.wMax - o.wMin), h:o.h * (.35 + .65 * r()) }));
    if (o.peaks) peaks.push(...o.peaks);
    const H = (x, fz) => { let h = 0; for (const p of peaks) h = Math.max(h, p.h * Math.pow(Math.max(0, 1 - Math.abs(x - p.x) / p.w), 1.25));
      h *= Math.pow(Math.sin(Math.PI * clamp(fz, 0, 1)), .75); if (o.valley) h *= ss(o.valley[0], o.valley[1], Math.abs(x));
      return h * (.92 + .16 * Math.sin(x * .37 + o.seed) * Math.sin(fz * 7.1)); };
    const g = keep(new T.PlaneGeometry(W, D, o.sx, o.sz)); g.rotateX(-Math.PI / 2); g.translate((o.x0 + o.x1) / 2, 0, o.z);
    const pos = g.attributes.position;
    for (let i = 0; i < pos.count; i++){ const x = pos.getX(i), fz = (pos.getZ(i) - (o.z - D / 2)) / D; pos.setY(i, H(x, fz)); }
    g.computeVertexNormals();
    const mesh = new T.Mesh(g, o.mat); scene.add(mesh);
    if (o.glow){
      const pts = []; for (let i = 0; i <= o.sx * 2; i++){ const x = o.x0 + W * i / (o.sx * 2); pts.push(new T.Vector3(x, H(x, .5) + .25, o.z + .4)); }
      const lg = keep(new T.BufferGeometry().setFromPoints(pts)); scene.add(new T.Line(lg, neonLine(o.glow)));
    }
    return mesh;
  };

  /* ═══ the scenes ═══ */
  let update = () => {}, cams = null, overlay = null, look = { bloom:1, exp:1, fogNear:60, fogFar:900, seaRip:1, sunEl:.07 };      // overlay: a scene drawn over the steadied picture, not into it (see render)
  const pal = { };                                         // per-scene colour changes, applied over DAY in setMode
  const DIR = (az, el) => new T.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).normalize();

  if (kind === 'drive'){
    /* the road runs into the screen (-z), straight at the sun, through a canyon of crags; the car in its right-hand lane */
    sunDir = DIR(0, .095); sunR = 170; look.fogNear = 40; look.fogFar = 950;      // the sun bigger (the owner asked; it was 128)
    /* the road's end, the sun and the car to the right of the picture on a wide screen (a shift of the lens: nothing turns), where
       Home's page, moved a little the other way (skins/synth.css), leaves them clear */
    look.shift = a => .09 * clamp((a - 1.2) / .4, 0, 1);
    const SPEED = 9;                                       /* m/s: nearly seven grid rows (4/3 m) a second. The owner asked for the road to go by fast (it was 1.4). Under 13, so a row never moves half a cell in a frame even at twenty frames a second (past that the lines seem to run backwards) */
    /* the road: two lanes, each two of the floor's 4/3 m cells wide (2.67 m: the car, 1.93 m, with a little room either side),
       so its edges (at ROAD, either side of the middle) fall on grid lines */
    const ROAD = 8 / 3, LANE = ROAD / 2;
    /* the floor: one bold lit grid in cells of 4/3 m, the road
       part of it (its lines a little quieter) and its two edges brightest, going by */
    const gridU = { uGrid:{ value:new T.Color() }, uRoad:{ value:new T.Color() }, uOff:{ value:0 } };
    const floorM = keep(new T.MeshLambertMaterial({ color:'#07030c' }));
    floorM.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, gridU);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSyW;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvSyW = (modelMatrix * vec4(transformed, 1.)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vSyW; uniform vec3 uGrid, uRoad; uniform float uOff;\n' + GLSL_GRID)
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' +
          '{ float road = 1. - step(' + (ROAD + .01).toFixed(3) + ', abs(vSyW.x)), fx = max(fwidth(vSyW.x), 1e-4);\n' +
          '  float de = abs(abs(vSyW.x) - ' + ROAD.toFixed(4) + ') / fx, edge = max(1. - smoothstep(1.1, 2.3, de), exp(-de * .4) * .4);\n' +
          '  float fd = length(cameraPosition - vSyW);\n' +                              /* brightest at our feet, fading with distance: the foreground leads */
          '  totalEmissiveRadiance += uGrid * syGrid(vec2(vSyW.x, vSyW.z - uOff) * .75, 1.05, .36, .32) * mix(1., .62, road) * mix(1., .24, smoothstep(12., 230., fd)) + uRoad * edge * mix(1., .5, smoothstep(40., 420., fd)); }');
    };
    floorM.customProgramCacheKey = () => 'sy-floor';
    const fg = keep(new T.PlaneGeometry(2400, 2400, 1, 1)); fg.rotateX(-Math.PI / 2); fg.translate(0, 0, -900);
    scene.add(new T.Mesh(fg, floorM));
    pal.floor = gridU;
    /* the hills either side: low and low-poly, big flat facets meeting at sharp ridges, a lit grid laid over them (measured
       along the surface, so the cells stay square on a slope, the same size as the floor's; the lines turn a little at each
       facet's edge). Their foot wanders: further back here, a spur of foothill nearly at the road's edge there; they stay
       low near the road and rise further out, so the sky and the sun stay open above them. Made of lengths that come
       round again and fade in from the haze; heights and jitter repeat once round the loop, so one length carries
       straight on into the next. */
    const terU = { value:new T.Color() }; pal.crag = terU;
    const terM = std({ color:'#1a0d30', roughness:.9, flatShading:true, envMapIntensity:.22, side:T.DoubleSide });      // light enough that each facet's angle to the light shows
    terM.onBeforeCompile = sh => {
      sh.uniforms.uTer = terU;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 gq; attribute vec3 bary; varying vec2 vGq; varying vec3 vBary;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGq = gq; vBary = bary;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vGq; varying vec3 vBary; uniform vec3 uTer;\n' + GLSL_GRID)
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ vec3 bd = vBary / max(fwidth(vBary), vec3(1e-4)); float e = 1. - smoothstep(.7, 1.9, min(min(bd.x, bd.y), bd.z));\n' +
          '  totalEmissiveRadiance += uTer * max(syGrid(vGq, .8, .2, .12), e * 1.15) * mix(1., .1, smoothstep(16., 260., length(vViewPosition))); }');      /* and the hills recede */
    };
    terM.customProgramCacheKey = () => 'sy-terrain';
    const CH = 120, NC = 9, LOOP = CH * NC, NX = 14, NZ = 10, R = LOOP / (2 * Math.PI), CELL_H = 4 / 3;      // a coarse mesh (facets 7 to 25 m), the floor's cell size
    const chunks = [];
    for (const sd of [-1, 1]){
      const S = sd > 0 ? 400 : 700;
      const ring = w => { const a = w / R; return [R * Math.cos(a), R * Math.sin(a)]; };       // round the loop, so the noise repeats with it
      const foot = w => { const [c, s] = ring(w); return ROAD + (sd > 0 ? 2.3 + 5 * clamp((fbm3(0, c / 75, s / 75, S + 1, 3) - .3) / .42, 0, 1) : .7 + 6 * clamp((fbm3(0, c / 75, s / 75, S + 1, 3) - .3) / .42, 0, 1)); };   /* nearer the road than they were (16 m at most), so less of the empty grid shows; the right keeps room for the street lights */ // where the hills start: never nearer the road's edge than 0.4 m
      const height = (x, w, d, dn) => {
        const [c, s] = ring(w);
        const big = (4 + 30 * dn) * (.3 + 1.05 * fbm3(x / 48, c / 48, s / 48, S + 2, 4));
        const rid = 1 - Math.abs(2 * vnoise3(x / 13, c / 13, s / 13, S + 3) - 1), jag = 6.5 * rid * rid * ss(0, 22, d);
        return .85 * ss(0, 8 + 6 * vnoise3(x / 30, c / 30, s / 30, S + 4), d) * (big + jag);
      };
      /* the whole loop's surface first (row g at distance w = g / NZ * CH along it), so the grid can be measured on it; each
         point nudged a little (seeded by its place in the loop, so the loop still closes) for facets that aren't in rows */
      const NG = NC * NZ, G = [], jit = (g, i, n) => hash3(g % NG, i, n, S) - .5;
      for (let g = 0; g <= NG; g++){
        const row = [];
        for (let i = 0; i <= NX; i++){
          const w = g / NZ * CH + (i ? jit(g, i, 1) * 7 : 0), x0 = foot(w), dn = i / NX;
          const x = x0 + Math.pow(dn, 1.25) * 175 + jit(g, i, 2) * (i ? 6 * (.4 + dn) : 1.2);
          row.push([x, i ? height(x, w, x - x0, dn) * (.78 + .44 * (jit(g, i, 3) + .5)) : 0, w]);
        }
        G.push(row);
      }
      /* the grid's coordinates are distances along the surface itself, in cells: across, from the hills' foot; along, down
         the loop. So a cell is about as wide as it is long on a steep face as on a gentle one (projected from above, the
         steep faces were long streaks). Along the loop each column's length is rounded to whole cells, so the lines meet
         themselves where the loop closes. */
      const dist3 = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
      const U = G.map(row => { let u = 0; return row.map((p, i) => (u += i ? dist3(p, row[i - 1]) : 0) / CELL_H); });
      const Vc = [];
      for (let i = 0; i <= NX; i++){
        const acc = [0]; for (let g = 1; g <= NG; g++) acc.push(acc[g - 1] + dist3(G[g][i], G[g - 1][i]));
        const k = Math.max(1, Math.round(acc[NG] / CELL_H)) / acc[NG]; Vc.push(acc.map(a => a * k));
      }
      for (let k = 0; k < NC; k++){
        const pos = [], gq = [], idx = [];
        for (let j = 0; j <= NZ; j++){
          const g = k * NZ + j;
          for (let i = 0; i <= NX; i++){ const p = G[g][i]; pos.push(sd * p[0], p[1], -(p[2] - k * CH)); gq.push(U[g][i], Vc[i][g]); }
        }
        for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++){
          const a = j * (NX + 1) + i, b = a + 1, c = a + NX + 2, d = a + NX + 1, q = (i + j) % 2 ? [a, b, c, a, c, d] : [a, b, d, b, c, d];      // the diagonals alternate, as on the old crags
          if (sd < 0) for (let t = 0; t < 6; t += 3){ const z = q[t + 1]; q[t + 1] = q[t + 2]; q[t + 2] = z; }
          idx.push(...q);
        }
        const P = [], Q = [], B = [];
        idx.forEach((v, n) => { P.push(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); Q.push(gq[v * 2], gq[v * 2 + 1]); B.push(n % 3 === 0 ? 1 : 0, n % 3 === 1 ? 1 : 0, n % 3 === 2 ? 1 : 0); });
        const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('gq', new T.Float32BufferAttribute(Q, 2)); g.setAttribute('bary', new T.Float32BufferAttribute(B, 3));
        g.computeVertexNormals();
        const m = new T.Mesh(g, terM); m.frustumCulled = false; scene.add(m); chunks.push({ m, k });
      }
    }
    /* the car (carArrays): pearl white, so it takes the dusk's colours; dark glass; red lamps that glow; wheels in their arches */
    const car = new T.Group(); car.position.set(LANE, 0, 0); car.rotation.y = Math.PI; scene.add(car);          // in the middle of the right-hand lane
    const ca = carArrays(CAR1);
    const paint = std({ color:'#e6e0f0', roughness:.46, metalness:.08, side:T.DoubleSide });      // not glossier: the low sun's glint on the roof bloomed into a white blob
    paint.userData.envK = [.6, 1];                            // the sky's light on it, [dusk, night]: the dusk's sky is many times the night's
    /* two things only the paint knows about (real lights lit the hills too).
       Shade: the sky lights the whole car evenly, from every side and from below, and at dusk that much light is past the top of
       the tone curve: the body was one flat pale tone. So what the paint gives back of it is turned down (uShade, by the time of
       day), and more so towards the road and on what doesn't face up (nothing comes back off a black road), and on what faces us
       (the sun is ahead: this side is the shaded one); and at dusk what doesn't face up leans cool (uTint: overhead the sky is
       violet, only its rim is orange, and an orange shade on a white car is brown). Its sheen is turned down where it mirrors
       the road: the sky's picture carries its orange rim on under the horizon, and the road is black.
       A rim light, as from lamps ahead of it and above: on the roof and the wing's blade (above 0.9 m, facing up, turning away
       from us), magenta on the left, cyan on the right. */
    const rimU = { uRimA:{ value:new T.Color(1.25, .1, .92) }, uRimB:{ value:new T.Color(.1, .92, 1.25) }, uRimK:{ value:1.75 }, uShade:{ value:1 }, uTint:{ value:new T.Color(1, 1, 1) } }; pal.paint = rimU;
    paint.onBeforeCompile = sh => { Object.assign(sh.uniforms, rimU);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vRim;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRim = position.xy;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uRimA, uRimB, uTint; uniform float uRimK, uShade; varying vec2 vRim;')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' +
          '{ vec3 wn = inverseTransformDirection(normal, viewMatrix), wv = inverseTransformDirection(normalize(vViewPosition), viewMatrix);\n' +
          '  float up = smoothstep(-.2, .9, wn.y);\n' +
          '  diffuseColor.rgb *= uShade * mix(.4, 1., smoothstep(.14, .86, vRim.y)) * mix(.3, 1., up) * mix(1., .4, smoothstep(-.1, .85, wn.z)) * mix(uTint, vec3(1.), up);\n' +
          '  float fr = pow(1. - clamp(dot(wn, wv), 0., 1.), 4.) * smoothstep(.1, .62, wn.y) * smoothstep(.9, 1., vRim.y);\n' +
          '  totalEmissiveRadiance += mix(uRimB, uRimA, smoothstep(-.42, .42, vRim.x)) * fr * uRimK; }')
        .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n' +
          '{ vec3 wn = inverseTransformDirection(normal, viewMatrix), wv = inverseTransformDirection(normalize(vViewPosition), viewMatrix);\n' +
          '  reflectedLight.indirectSpecular *= mix(.12, 1., smoothstep(-.45, .2, reflect(-wv, wn).y)); }'); };
    paint.customProgramCacheKey = () => 'sy-paint';
    const trimM = std({ color:'#08060b', roughness:.6, metalness:.3, envMapIntensity:.5, side:T.DoubleSide });
    car.add(new T.Mesh(geoN(ca.body), paint), new T.Mesh(geo(ca.flat), paint));
    car.add(new T.Mesh(geoN(ca.glass), std({ color:'#06040a', roughness:.16, metalness:.9, envMapIntensity:1.3, side:T.DoubleSide })));
    car.add(new T.Mesh(geoN(ca.well), trimM), new T.Mesh(geo(ca.trim), trimM));
    car.add(new T.Mesh(geo(ca.tail), keep(new T.MeshBasicMaterial({ color:new T.Color(1.75, .06, .14) }))));
    car.add(new T.Mesh(geo(ca.hot), keep(new T.MeshBasicMaterial({ color:new T.Color(3.6, .7, 1.25) }))));      // white-hot through the tone curve, pink in the bloom
    const pale = o => { const m = std(o); m.userData.envK = [.3, 1]; return m; };      // the small pale parts: at dusk they outshone the lamps
    car.add(new T.Mesh(geo(ca.amber), pale({ color:'#c46a1c', roughness:.3 })), new T.Mesh(geo(ca.lamp), pale({ color:'#dcdce6', roughness:.25 })), new T.Mesh(geo(ca.plate), pale({ color:'#ece6cf', roughness:.6 })));
    { const g = geo(ca.rim[0]); g.setAttribute('color', new T.Float32BufferAttribute(ca.rim[1], 3)); car.add(new T.Mesh(g, keep(new T.MeshBasicMaterial({ vertexColors:true })))); }      // the wing's rim light
    const tyre = keep(new T.CylinderGeometry(.325, .325, .25, 28)); tyre.rotateZ(Math.PI / 2);
    const hub = keep(new T.CylinderGeometry(.215, .215, .02, 28)); hub.rotateZ(Math.PI / 2);
    const lip = keep(new T.RingGeometry(.345, .43, 44)); lip.rotateY(Math.PI / 2);                             // a black lip round each arch
    const tyreM = std({ color:'#060508', roughness:.9 }), hubM = pale({ color:'#c8c4d2', roughness:.36, metalness:.9 });
    const wheels = [];
    for (const [x, z] of CAR_WHEELS){
      const sx = Math.sign(x), w = new T.Group(); w.position.set(x, .325, z);
      const hb = new T.Mesh(hub, hubM); hb.position.x = sx * .12; w.add(new T.Mesh(tyre, tyreM), hb); car.add(w); wheels.push(w);
      const lp = new T.Mesh(lip, trimM); lp.position.set(sx * (z < 0 ? .899 : .881), .33, z); car.add(lp);
    }
    car.traverse(o => { if (o.isMesh) o.renderOrder = 3; });      // the order on the floor: its shadows and its lamps' light (1 to 2), its reflection over them (2, drawn without a depth test), then the car itself (3)
    /* soft round glows, made once: for the lamps, and for their light on the road */
    const soft = glowTex(128, 128, [[0, 1], [.25, .55], [.55, .16], [1, 0]]);
    /* the lamps bloom: a halo over each, pink */
    for (const sx of [-1, 1]){ const h = new T.Sprite(keep(new T.SpriteMaterial({ map:soft, color:new T.Color(1., .1, .42), blending:T.AdditiveBlending, depthWrite:false, transparent:true, opacity:.44 })));
      h.scale.set(1.55, .95, 1); h.position.set(sx * .5, .63, -2.3); h.renderOrder = 5; car.add(h); }
    /* its reflection in the floor: the tail and its lamps again, upside down under it, faint, gone within a metre of the road. Only
       what faces back: the floor pan, mirrored, was a pale slab under the car, and the flank a smear under the near wheel. The
       lamps' is drawn out down the road (a gloss smears a light). */
    const reflM = (c, k, far) => keep(new T.ShaderMaterial({ uniforms:{ uC:{ value:new T.Color(c[0], c[1], c[2]) }, uK:{ value:k }, uF:{ value:far } }, blending:T.AdditiveBlending, depthTest:false, depthWrite:false,
      vertexShader:'varying float vY, vN; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vY = w.y; vN = -normal.z; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader:'uniform vec3 uC; uniform float uK, uF; varying float vY, vN; void main(){ gl_FragColor = vec4(uC * uK * (1. - smoothstep(uF * .15, uF, -vY)) * step(vY, 0.) * smoothstep(.25, .8, vN), 1.); }' }));
    const gBody = geoN(ca.body), gTail = geo(ca.tail);
    const mirror = (g, m, sy) => { const r = new T.Group(); r.scale.y = sy; const o = new T.Mesh(g, m); o.renderOrder = 2; o.frustumCulled = false; r.add(o); car.add(r); };
    mirror(gBody, reflM([.5, .36, .62], .12, .92), -1);
    [[-1, .7], [-1.13, .45], [-1.27, .28], [-1.42, .17], [-1.58, .1]].forEach(q => mirror(gTail, reflM([1.6, .16, .34], q[1], 1.5), q[0]));
    /* its shadows, multiplied onto the floor: a long soft one towards us (the sun is ahead), and a close dark one right under it, so it sits on the road */
    const shade = (w, h, cy, r, stops) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, w, h);
      x.translate(w / 2, cy); x.scale(w / 2, r); const gr = x.createRadialGradient(0, 0, 0, 0, 0, 1); stops.forEach(q => gr.addColorStop(q[0], 'rgba(0,0,0,' + q[1] + ')')); x.fillStyle = gr; x.fillRect(-1, -cy / r, 2, h / r); return keep(new T.CanvasTexture(c)); };
    const dark = (map, w, d, ro) => { const g = keep(new T.PlaneGeometry(w, d)); g.rotateX(-Math.PI / 2); const m = new T.Mesh(g, keep(new T.MeshBasicMaterial({ map, blending:T.MultiplyBlending, depthWrite:false }))); m.renderOrder = ro; scene.add(m); return m; };
    const sh = dark(shade(64, 128, 46, 62, [[0, .8], [.5, .45], [1, 0]]), 2.7, 7.4, 1); sh.position.set(LANE, .03, 2.6);
    /* the lamps' light on the road behind it: a soft round pink pool. Over the sun's shadow (light lands on a shadow too), under the
       dark beneath the car (it doesn't get in there): so the pool is cut off at the tail, and the car is seen to stand in it.
       (Not flagged transparent, or it would be drawn after everything else whatever its order; it adds all the same.) */
    const plg = keep(new T.PlaneGeometry(5.6, 5)); plg.rotateX(-Math.PI / 2);
    const pool = new T.Mesh(plg, keep(new T.MeshBasicMaterial({ map:soft, depthWrite:false, blending:T.AdditiveBlending, color:new T.Color(1., .1, .4), opacity:.62 })));
    pool.position.set(LANE, .032, 3.35); pool.renderOrder = 1.3; scene.add(pool);
    const cs = dark(shade(96, 192, 96, 96, [[0, 1], [.7, 1], [.88, .55], [1, 0]]), 2.25, 4.9, 1.6); cs.position.set(LANE, .034, 0);
    /* street lights, now and then (45 to 120 m apart), on the right of the road only: a dark pole, an arm over the road's edge, a
       warm lamp with a halo and its pool of light on the road. They come by with the road; far off they fade into the haze. */
    const lamps = [], lr = rnd(91), LX = ROAD + 1.35;
    for (let w = 30; w < LOOP - 40; w += 45 + lr() * 75){
      const g = new T.Group(); g.add(lamp());
      const halo = new T.Sprite(keep(new T.SpriteMaterial({ map:soft, color:new T.Color(1.4, .62, .3), blending:T.AdditiveBlending, depthWrite:false, transparent:true, opacity:.5, fog:false })));
      halo.scale.set(2.6, 2.6, 1); halo.position.set(-1.62, 6.12, 0); g.add(halo);
      const pm = keep(new T.MeshBasicMaterial({ map:soft, depthWrite:false, blending:T.AdditiveBlending, color:new T.Color(1., .46, .24), opacity:.5, fog:false }));
      const pg = keep(new T.PlaneGeometry(7, 7)); pg.rotateX(-Math.PI / 2); const pl = new T.Mesh(pg, pm); pl.position.set(-1.62, .03 - 0, 0); pl.renderOrder = 1.2; g.add(pl);
      g.position.x = LX; scene.add(g); lamps.push({ g, w, halo, pm });
    }
    /* the car follows the pointer across its road, a long way behind it. Where the pointer wants it is smoothed first, then a soft
       spring carries the car there: so it gathers way from nothing, takes about five seconds to cross, and settles as slowly; it
       turns only a little into the move (three degrees at most), and that comes on and goes as gradually. With no pointer about
       it keeps its lane. Only the car: the camera stays where it is, so the picture never swings. */
    const FOLLOW = !STILL && mm('(hover:hover) and (pointer:fine)'), REACH = ROAD - 1.12;
    let carX = LANE, carV = 0, carT = LANE, lastT = null;
    update = t => {
      const dist = t * SPEED;
      gridU.uOff.value = dist % (4 / 3);                      // the floor comes toward us, as the hills do (it ran the other way, into the picture)
      for (const c of chunks){ const zz = (((c.k * CH - dist) % LOOP) + LOOP) % LOOP; c.m.position.z = 14 + CH - zz; }
      for (const l of lamps){ const z = 24 - ((((l.w - dist) % LOOP) + LOOP) % LOOP), f = 1 - ss(70, 520, -z); l.g.position.z = z; l.halo.material.opacity = .5 * f; l.pm.opacity = .5 * f; }
      const a = (dist / .325) % (2 * Math.PI); wheels.forEach(w => { w.rotation.x = a; });
      const dt = lastT == null ? 0 : clamp(t - lastT, 0, .1); lastT = t;
      const p = FX.ptr, want = FOLLOW && p && p.on ? clamp((p.x - .5) * 2.4, -1, 1) * REACH : LANE;
      carT += (want - carT) * (1 - Math.exp(-dt / .5));
      const om = 1; carV += (om * om * (carT - carX) - 2 * om * carV) * dt; carX += carV * dt;       // critically damped: no overshoot, no snap
      car.position.x = sh.position.x = cs.position.x = pool.position.x = carX; car.rotation.y = Math.PI - carV * .055;
    };
    const cx = LANE - 2.05;                                   // the camera keeps its place behind the car (the road's end and the sun, at infinity, stay put)
    cams = { L:{ pos:[.3 + cx, 1.9, 10.4], at:[-3.6 + cx, 1.7, -60], fov:34 }, P:{ pos:[1.3 + cx, 2.7, 12.5], at:[1.1 + cx, 1.2, -40], fov:56 } };
  }

  if (kind === 'bay'){
    /* towers on the far shore, the sun just behind them; two palms in front, to the right */
    look.taaClip = 2.4;      /* (the bay: more room for the history, as the city's reflection in the water twinkled a little more at 1.6; nothing here moves fast enough to ghost, and the sun is no longer steadied) */
    sunDir = DIR(-.06, .15); sunR = 98; look.fogNear = 140; look.fogFar = 1100; look.seaRip = 1.1;
    makeSea(3000, 1);
    const shore = std({ color:'#0b0712', roughness:.9 });
    const sg = keep(new T.BoxGeometry(1600, 4, 90)); sg.translate(-100, 1, -360); scene.add(new T.Mesh(sg, shore));
    const r = rnd(5), list = [];
    const names = ['tower-a', 'tower-c', 'tower-e'];
    for (let x = -310; x < 50; x += 13 + r() * 15){
      const near = Math.exp(-Math.pow((x + 120) / 110, 2));     // the tallest round the middle of the cluster
      list.push({ n:names[(r() * names.length) | 0], x, z:-338 - r() * 40, s:7 + near * 16 + r() * 5, ry:((r() * 4) | 0) * Math.PI / 2 + (r() - .5) * .3 });
    }
    towers(list);
    /* the palms, and the low bank of sand they grow from */
    /* the palms: on a spit of sand on our side of the bay, off to the right */
    islet(44, -36, 34, 13, 2.4, 53);
    palm(1, 33, -34, 1.05, Math.PI); palm(0, 43, -40, 1.2, 2.2); palm(2, 55, -33, .95, -.5);
    cams = { L:{ pos:[0, 5, 60], at:[-10, 26, -300], fov:36 }, P:{ pos:[-50, 5, 70], at:[-95, 34, -300], fov:58 } };
    update = t => { const k = Math.sin(t * 2 * Math.PI / 140); camera.position.x += k * 2; };
  }

  if (kind === 'pyramid'){
    /* a pyramid standing in the sea off to the right, a planet low behind it, the sun off to the left */
    sunDir = DIR(-.9, .14); sunR = 0; look.fogNear = 140; look.fogFar = 1100;
    makeSea(3000, .8);
    const edgeU = { value:new T.Color() };
    const pyr = (() => {
      const n = 5, B = 34, Hh = 46, pos = [], bar = [];
      const apex = [0, Hh, 0], c = [[-B, 0, B], [B, 0, B], [B, 0, -B], [-B, 0, -B]];
      for (let f = 0; f < 4; f++){
        const A = c[f], Bv = c[(f + 1) % 4], P = (i, j) => { const u = i / n, v = j / n; return [A[0] + (Bv[0] - A[0]) * u + (apex[0] - A[0]) * v, A[1] + (Bv[1] - A[1]) * u + (apex[1] - A[1]) * v, A[2] + (Bv[2] - A[2]) * u + (apex[2] - A[2]) * v]; };
        for (let j = 0; j < n; j++) for (let i = 0; i < n - j; i++){
          pos.push(...P(i, j), ...P(i + 1, j), ...P(i, j + 1)); bar.push(1, 0, 0, 0, 1, 0, 0, 0, 1);
          if (i < n - j - 1){ pos.push(...P(i + 1, j), ...P(i + 1, j + 1), ...P(i, j + 1)); bar.push(1, 0, 0, 0, 1, 0, 0, 0, 1); }
        }
      }
      const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('bary', new T.Float32BufferAttribute(bar, 3)); g.computeVertexNormals();
      const m = std({ color:'#0a0614', roughness:.18, metalness:.75, envMapIntensity:1.1, flatShading:true, side:T.DoubleSide });
      m.onBeforeCompile = sh => {
        sh.uniforms.uEdge = edgeU;
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 bary; varying vec3 vBary;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBary = bary;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vBary; uniform vec3 uEdge;')
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ vec3 bw = fwidth(vBary); vec3 b = smoothstep(vec3(0.), bw * 1.3, vBary); totalEmissiveRadiance += uEdge * (1. - min(min(b.x, b.y), b.z)); }');
      };
      m.customProgramCacheKey = () => 'sy-bary';
      return new T.Mesh(g, m);
    })();
    pyr.position.set(62, -.5, -170); scene.add(pyr);
    /* the planet: a gas giant in bands, lit from the left */
    const pc = document.createElement('canvas'); pc.width = 8; pc.height = 256;
    { const x = pc.getContext('2d'), r = rnd(23), cs = ['#3a1450', '#6a2270', '#b2427e', '#f08a7a', '#5a1a66', '#2a0e40', '#c45a8a', '#7a2a6e'];
      for (let y = 0; y < 256;){ const h = 3 + (r() * 22) | 0; x.fillStyle = cs[(r() * cs.length) | 0]; x.fillRect(0, y, 8, h); y += h; }
      x.globalAlpha = .5; x.filter = 'blur(2px)'; x.drawImage(pc, 0, 0); }
    const ptex = keep(new T.CanvasTexture(pc)); ptex.colorSpace = T.SRGBColorSpace;
    const planet = new T.Mesh(keep(new T.SphereGeometry(1, 48, 32)), std({ map:ptex, roughness:.9, envMapIntensity:.25 }));
    planet.scale.setScalar(165); planet.position.set(330, 190, -820); planet.rotation.set(.35, 0, .28); scene.add(planet);
    /* low hills on the horizon behind, drawn as a lit grid */
    const gridU = { value:new T.Color() };
    const gm = std({ color:'#0b0614', roughness:.9 });
    gm.onBeforeCompile = sh => {
      sh.uniforms.uGrid = gridU;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSyW;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvSyW = (modelMatrix * vec4(transformed, 1.)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vSyW; uniform vec3 uGrid;')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ vec2 q = vSyW.xz / 14.; vec2 g = abs(fract(q - .5) - .5) / fwidth(q); totalEmissiveRadiance += uGrid * (1. - min(min(g.x, g.y), 1.)) * smoothstep(.5, 3., vSyW.y); }');
    };
    gm.customProgramCacheKey = () => 'sy-grid';
    range({ x0:-700, x1:760, z:-430, depth:150, sx:90, sz:10, n:12, h:34, wMin:40, wMax:120, seed:31, mat:gm });
    pal.grid = gridU; pal.edge = edgeU;
    /* two palms on a spit of sand, right of the pyramid */
    islet(128, -128, 22, 11, 2.2, 61);
    palm(1, 122, -126, 1.6, Math.PI + .2); palm(0, 134, -132, 1.8, 1.2);
    update = t => { pyr.rotation.y = t * 2 * Math.PI / 260; };
    cams = { L:{ pos:[0, 7, 40], at:[10, 28, -200], fov:38 }, P:{ pos:[40, 7, 60], at:[82, 34, -200], fov:60 } };      // (P: turned far enough right that a phone has most of the planet too, not half of it)
  }

  if (kind === 'street'){
    /* A street corner at the end of the day, wet after rain, built round a model the owner made in Blender (models/synth/cinema.glb,
       from tools/synth/cinema.py: their cinema, and boxes for the car and the video shop). The model is theirs and will change, so
       nothing here knows its shapes: its parts are dressed by what they are (parts: building, structure, glass, letters, neon by
       colour, sidewalk), and everything else is placed from its layout (M.$: the car's box, the shop's box, the glass, the sign's
       lines, where the neon is, the ground's extent).
       What we add, after the picture they are working from (its look, not its words): the wet ground, one mirror for road and
       forecourt alike; the cinema's look, its neon lighting the canopy round it, a lit lobby behind its glass, the sign's letters
       as black holders with tubes of neon bent round them; the video shop built on its box (brick, pink neon along it, a lit shop
       with shelves inside, its name in blue script: our wording); our wedge parked in the car's place; street lights; palms; inside
       the left-hand pavement's L a plaza of wet concrete slabs (low lights along its kerbs, a bench), and past it a park for a wide
       screen; the waterfront road across the street's end, the bay, and the city on its far shore under the sun, which stands at
       the street's vanishing point. Still: only the sun's bands, the palms' fronds, the steadying move. */
    const L = M.$ || {}, CP = (M.cinema || {}).parts || {}, GR = L.ground || { x0:-13, x1:29, z0:-14, z1:20 };
    sunDir = DIR(0, .06); sunR = 84; look.fogNear = 60; look.fogFar = 1100; look.deep = '#150a26';      // the sun dead ahead down the street
    /* the grade (the owner, 2026-11-23: "the cinema scene is definitely the most visually impressive, but at the moment its a bit
       washed out and there aren't enough dark tones. The timetable page is really good because the bright sun and city lights
       are contrasted with the dark island, silhouettes and sky ... the cinema scene has a ton of light pretty much everywhere ...
       I think the sun could be made a bit smaller so more of the darker night sky is visible"). Why it was so: this camera looks
       out level through a long lens (25.5 degrees from top to bottom), and the sky's colours change with height above the
       horizon: what it saw was only the bright band near the horizon, never the dark night above, which a scene that looks up
       (the bay's) has a great deal of. And the wet road, the plaza and the bay mirror that same bright band. So, for this scene:
       the sky's colours drawn SKY_Y times nearer the horizon (the dark night in view, and darker in every reflection); the haze
       on the horizon at HAZE of its strength; the sun smaller (sunR, 104 before); the purple fill from the sky that lifts every
       wall out of the dark (look.hemi) much less; a little less exposure. Measured on the bare picture at 1920 x 1080: see HANDOFF
       8.186. */
    look.skyY = 2.3; look.haze = .55; look.hemi = .45; look.exp = .9;
    makeSea(2400, 1, STREET);
    if (sea.material.uniforms && sea.material.uniforms.uQuay) sea.material.uniforms.uQuay.value = GR.z0 - .15;      // past the model's far edge the ground is water
    await Promise.race([document.fonts ? document.fonts.load('700 64px Saira') : null, new Promise(r => setTimeout(r, 1500))]).catch(() => {});
    /* the video shop's lettering (round 2, the owner: "I think it needs a different font too, the current one looks quite generic"): Damion,
       a bold retro script by Vernon Adams under the SIL Open Font License (PHOTO-LOG.md), from Google Fonts, which the site already loads its
       fonts from (no new host). Without it (offline, blocked), the shop's sign is drawn as it was, glowing letters in a system script */
    const SIGN_FONT = await (async () => { try {
        if (!document.querySelector('link[data-sy-font]')){ const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = 'https://fonts.googleapis.com/css2?family=Damion&display=block'; l.dataset.syFont = '1';
          await new Promise(res => { l.onload = l.onerror = res; setTimeout(res, 2500); document.head.appendChild(l); }); }
        await Promise.race([document.fonts.load('400 120px "Damion"'), new Promise(r => setTimeout(r, 2500))]);
        return document.fonts.check('400 120px "Damion"') ? '"Damion"' : null; } catch { return null; } })();
    /* the ground's two scans (tools/synth/ground.py). One that doesn't come leaves the flat grey in its place: smooth ground, but the scene still draws */
    const waits = [];
    if (sea.material.uniforms && sea.material.uniforms.tAsph){ const u = sea.material.uniforms;
      const scan = (n, slot) => new T.TextureLoader().loadAsync('/images/synth/ground-' + n + '.webp').then(t => { keep(t); t.wrapS = t.wrapT = T.RepeatWrapping; t.colorSpace = T.NoColorSpace; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; slot.value = t; }).catch(() => {});
      waits.push(scan('asphalt', u.tAsph), scan('concrete', u.tConc)); }
    /* the parked car's picture (tools/synth/car.py). Without it there is no car: one with no picture would be a pale blank shape */
    let carTex = null;
    if (M.car && M.car.parts.body) waits.push(new T.TextureLoader().loadAsync('/images/synth/car.webp').then(t => { keep(t); t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; carTex = t; }).catch(() => {}));
    await Promise.all(waits);
    const UI = '"Saira", "Arial Narrow", sans-serif', SCRIPT = '"Segoe Script", "Brush Script MT", "Snell Roundhand", "Apple Chancery", cursive';
    const PINK = '#ff3fa8', BLUE = '#3f8cff', V = (x, y, z) => new T.Vector3(x, y, z);
    const soft2 = glowTex(128, 128, [[0, 1], [.3, .5], [.62, .14], [1, 0]]);
    const tex = c => { const t = keep(new T.CanvasTexture(c)); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t; };
    const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
    /* a painted front: two canvases the same size (the colours, and what glows), drawn in metres with y up from the foot.
       R: a rectangle (its fill; and its glow, a colour, or '' for none there). W: a gradient down a rectangle (add: as light).
       spot: a round patch of light. hole: an opening (the material is then made with alphaTest) */
    const sheet = (w, h, K) => { const cw = Math.round(w * K), ch = Math.round(h * K), c = canvas(cw, ch), e = canvas(cw, ch), g = c.getContext('2d'), ge = e.getContext('2d');
      ge.fillStyle = '#000'; ge.fillRect(0, 0, cw, ch);
      const R = (x0, y0, ww, hh, fill, glow) => { const X = x0 * K, Y = ch - (y0 + hh) * K; if (fill){ g.fillStyle = fill; g.fillRect(X, Y, ww * K, hh * K); } if (glow != null){ ge.fillStyle = glow || '#000'; ge.fillRect(X, Y, ww * K, hh * K); } };
      const W = (ctx, x0, y0, ww, hh, top, bot, add) => { const Y = ch - (y0 + hh) * K, gr = ctx.createLinearGradient(0, Y, 0, Y + hh * K); gr.addColorStop(0, top); gr.addColorStop(1, bot);
        ctx.globalCompositeOperation = add ? 'lighter' : 'source-over'; ctx.fillStyle = gr; ctx.fillRect(x0 * K, Y, ww * K, hh * K); ctx.globalCompositeOperation = 'source-over'; };
      const spot = (ctx, cx, cy, r, col) => { const X = cx * K, Y = ch - cy * K, gr = ctx.createRadialGradient(X, Y, 0, X, Y, r * K); gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = gr; ctx.fillRect(X - r * K, Y - r * K, 2 * r * K, 2 * r * K); ctx.globalCompositeOperation = 'source-over'; };
      const hole = (x0, y0, ww, hh) => { g.clearRect(x0 * K, ch - (y0 + hh) * K, ww * K, hh * K); R(x0, y0, ww, hh, null, ''); };
      return { c, g, ge, K, ch, R, W, spot, hole, mat:o => std(Object.assign({ map:tex(c), emissiveMap:tex(e), emissive:'#ffffff', emissiveIntensity:1.5, roughness:.86 }, o || {})),
               lit:k => keep(new T.MeshBasicMaterial({ map:tex(c), color:new T.Color(k || 1, k || 1, k || 1), fog:false })) };      // lit: a surface that is its own light (a room seen through a window)
    };
    const bricks = (S, w, h, seed, light, dark) => { const r = rnd(seed), K = S.K; for (let y = 0, row = 0; y < h; y += .085, row++) for (let x0 = -(row % 2) * .115; x0 < w; x0 += .23){ const t = r();
      S.g.fillStyle = t < .5 ? 'rgba(' + light + ',' + (t * .2).toFixed(3) + ')' : 'rgba(' + dark + ',' + ((t - .5) * .4).toFixed(3) + ')'; S.g.fillRect(x0 * K, S.ch - (y + .075) * K, .22 * K - 1, .075 * K - 1); } };
    /* neon: a lit tube (a thin box from a to b), and a sign: words in light on a plane. A sign's rows: { t, size (m), y and x (m, from
       the plane's middle), font, style, color, spread (set the letters evenly across this much of the width), fill (script: filled, not outlined) } */
    const tube = (a, b, col, k, r) => { const Ln = a.distanceTo(b), g = keep(new T.BoxGeometry(r || .06, r || .06, Ln));
      const m = new T.Mesh(g, keep(new T.MeshBasicMaterial({ color:new T.Color(col).multiplyScalar(k || 2.6), fog:false }))); m.position.addVectors(a, b).multiplyScalar(.5); m.lookAt(b); scene.add(m); return m; };
    const lite = (hex, t, a) => { const n = parseInt(String(hex).slice(1), 16), c = [n >> 16 & 255, n >> 8 & 255, n & 255].map(v => Math.round(v + (255 - v) * t)); return 'rgba(' + c.join(',') + ',' + a + ')'; };      // a colour, part of the way to white
    const sign = (w, h, rows, o) => {
      const PX = o.px || 96, c = canvas(Math.round(w * PX), Math.round(h * PX)), x = c.getContext('2d');
      x.lineJoin = x.lineCap = 'round'; x.textAlign = 'center'; x.textBaseline = 'middle';
      for (const r of rows){
        const fs = r.size * PX, col = r.color || o.color, cy = c.height / 2 - (r.y || 0) * PX, cx = c.width / 2 + (r.x || 0) * PX; x.font = (r.style || '700') + ' ' + fs + 'px ' + (r.font || UI);
        const put = () => { const one = (ch, px) => r.fill ? x.fillText(ch, px, cy) : x.strokeText(ch, px, cy);
          if (r.spread){ const Lt = r.t.split(''), step = c.width * r.spread / Lt.length, x0 = cx - step * (Lt.length - 1) / 2; Lt.forEach((ch, i) => one(ch, x0 + i * step)); } else one(r.t, cx); };
        const lw = fs * (r.lw || .07);
        x.shadowColor = col; x.strokeStyle = x.fillStyle = col; x.lineWidth = lw; x.shadowBlur = fs * .3; put(); x.shadowBlur = fs * .1; put();
        if (r.fill){ x.lineWidth = fs * .035; x.shadowBlur = fs * .12; const f = r.fill; r.fill = false; put(); r.fill = f; }      // script: its strokes thickened
        x.shadowBlur = 0; x.strokeStyle = lite(col, .62, 1); x.fillStyle = lite(col, .5, .34); x.lineWidth = lw * .3; put();      // the bright middle: the sign's own colour, lighter (pure white, and a white wash over script, made a blue sign nearly white)
      }
      const k = o.k || 2, m = new T.Mesh(keep(new T.PlaneGeometry(w, h)), keep(new T.MeshBasicMaterial({ map:tex(c), transparent:true, blending:T.AdditiveBlending, depthWrite:false, color:new T.Color(k, k, k), fog:false })));
      m.renderOrder = 2; scene.add(m); return m;
    };
    /* light lying on the ground (a soft round patch, added), a real point of light, and a halo */
    const pool = (x, y, z, w, d, col, op) => { const g = keep(new T.PlaneGeometry(w, d)); g.rotateX(-Math.PI / 2);
      const m = new T.Mesh(g, keep(new T.MeshBasicMaterial({ map:soft2, depthWrite:false, blending:T.AdditiveBlending, color:new T.Color(col[0], col[1], col[2]), opacity:op, fog:false }))); m.position.set(x, y, z); m.renderOrder = 1.2; scene.add(m); return m; };
    /* many small patches of light on the ground at once (one mesh): pts [[x, z], ...], each s metres across */
    const pools = (pts, y, s, col, op) => { const pos = [], uv = [], idx = [], h = s / 2;
      pts.forEach(([x, z], i) => { pos.push(x - h, y, z - h, x + h, y, z - h, x + h, y, z + h, x - h, y, z + h); uv.push(0, 0, 1, 0, 1, 1, 0, 1); idx.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4, i * 4 + 3, i * 4 + 2); });
      const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
      const m = new T.Mesh(g, keep(new T.MeshBasicMaterial({ map:soft2, depthWrite:false, blending:T.AdditiveBlending, color:new T.Color(col[0], col[1], col[2]), opacity:op, fog:false }))); m.renderOrder = 1.2; scene.add(m); return m; };
    const lightAt = (col, I, p, dist) => { const l = new T.PointLight(col, I, dist, 2); l.position.copy(p); scene.add(l); return l; };
    const halo = (p, col, s, op) => { const h = new T.Sprite(keep(new T.SpriteMaterial({ map:soft2, color:new T.Color(col[0], col[1], col[2]), blending:T.AdditiveBlending, depthWrite:false, transparent:true, opacity:op, fog:false }))); h.scale.set(s, s, 1); h.position.copy(p); scene.add(h); return h; };
    const plain = std({ color:'#170d1e', roughness:.9 }), roofM = std({ color:'#0d0812', roughness:.9 });
    const boxAt = (w, h, d, x, y, z, m) => { const o = new T.Mesh(keep(new T.BoxGeometry(w, h, d)), m); o.position.set(x, y, z); scene.add(o); return o; };      // (m: one material, or six: +x, -x, +y, -y, +z, -z)
    const faceSt = m => { m.rotation.y = -Math.PI / 2; return m; };      // a plane turned to face the street (-x); its picture then runs from the far end (-z) to the near
    const wallAt = (w, h, x, y, z, m, ry) => { const o = new T.Mesh(keep(new T.PlaneGeometry(w, h)), m); o.position.set(x, y, z); o.rotation.y = ry; scene.add(o); return o; };
    /* a tube bent along a line of points (the sign's neon): a ring of six at each point, turned as little as may be from the last */
    const tubeAlong = (P, r, closed) => { const n = P.length, pos = [], idx = [], SD = 6, t = V(0, 0, 0), a = V(0, 1, 0), b = V(0, 0, 0);
      for (let i = 0; i < n; i++){ t.subVectors(P[closed ? (i + 1) % n : Math.min(n - 1, i + 1)], P[closed ? (i - 1 + n) % n : Math.max(0, i - 1)]).normalize();
        a.addScaledVector(t, -a.dot(t)); if (a.lengthSq() < 1e-6) a.set(1, 0, 0).addScaledVector(t, -t.x); a.normalize(); b.crossVectors(t, a);
        for (let k = 0; k < SD; k++){ const q = k / SD * Math.PI * 2, c = Math.cos(q) * r, s = Math.sin(q) * r; pos.push(P[i].x + a.x * c + b.x * s, P[i].y + a.y * c + b.y * s, P[i].z + a.z * c + b.z * s); } }
      for (let i = 0; i < (closed ? n : n - 1); i++){ const i1 = (i + 1) % n; for (let k = 0; k < SD; k++){ const k1 = (k + 1) % SD; idx.push(i * SD + k, i1 * SD + k, i1 * SD + k1, i * SD + k, i1 * SD + k1, i * SD + k1); } }
      const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); return g; };

    /* ── the model's neon: each colour its own light. And that light on what is near it: the canopy's rings, the fin and the wall are
       lit in the shader from where the neon is (rings of it, and points along the rest), since real lights for a dozen tubes
       would cost far too much. Each tube lights what is close to it, strongly, and little beyond half a metre: so each tier of the
       canopy takes its own ring's colour. (Every ring used to reach three metres, all four across every tier: blue, green, yellow
       and red together are a pale grey, and the whole canopy was that. The owner, 2026-11-23: "possibly too washed out? The neon
       looks a bit too pale".) ── */
    const NEON = { blue:[.05, .2, 1], cyan:[0, .72, 1], green:[.05, 1, .35], yellow:[1, .66, .04], red:[1, .03, .12], pink:[1, .06, .55], white:[1, .9, .95], orange:[1, .34, .03], purple:[.5, .1, 1] };
    /* a tube: its colour, brighter than white (so it blooms), and kept its colour. The last pass's tone curve lifts whatever is dim
       in a bright pixel, so a tube given even a little of the other two colours comes out pastel (it used to be mixed 7% towards
       white: the blue ring was sky blue, the green one mint). TUBE: each colour as the tube shows it, the lesser channels held down. */
    const TUBE = { blue:[.02, .1, 1], cyan:[0, .5, 1], green:[.02, 1, .16], yellow:[1, .5, .01], red:[1, .01, .04], pink:[1, .02, .42], white:[1, .82, .9], orange:[1, .2, .01], purple:[.36, .04, 1] };
    const hue = n => NEON[n] || NEON.pink, hot = (n, k) => { const c = TUBE[n] || TUBE.pink; return new T.Color(c[0] * k, c[1] * k, c[2] * k); };
    const flick = {}, ticks = [], LAMP1 = {}, CARM = {};      // (CARM: the parked car's mesh: what must not stand behind it can cast rays at it)
    // what moves (all of it run at the foot of this scene): flick, the neon that chases or falters and the television; ticks, each moving thing's work for a frame; LAMP1, the street lamp by the car (its glare breathes, moths circle it)
    const GL = L.glow || {}, rings = (GL.rings || []).slice(0, 8), gpts = (GL.pts || []).slice(0, 16);
    if (L.sign) for (const lp of (L.sign.loops || []).slice(0, 8)) if (gpts.length < 24) gpts.push({ p:[lp[0], lp[1], lp[2]], col:'pink', k:.6 });      // the sign's own tubes: a point a letter
    const NR = Math.max(1, rings.length), NP = Math.max(1, gpts.length);
    const glowU = { uRing:{ value:Array.from({ length:NR }, (_, i) => rings[i] ? new T.Vector4(rings[i].c[0], rings[i].c[1], rings[i].c[2], rings[i].r) : new T.Vector4(0, -99, 0, 1)) },
      uRingC:{ value:Array.from({ length:NR }, (_, i) => rings[i] ? new T.Color(...hue(rings[i].col)) : new T.Color(0, 0, 0)) },
      uPt:{ value:Array.from({ length:NP }, (_, i) => gpts[i] ? V(...gpts[i].p) : V(0, -99, 0)) },
      uPtC:{ value:Array.from({ length:NP }, (_, i) => gpts[i] ? new T.Color(...hue(gpts[i].col)).multiplyScalar(gpts[i].k || 1) : new T.Color(0, 0, 0)) }, uGlowK:{ value:1 } };
    const glowLit = (m, k) => { m.onBeforeCompile = sh => { Object.assign(sh.uniforms, glowU);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW; varying vec3 vGN;')
          .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\n vGW = (modelMatrix * vec4(transformed, 1.)).xyz; vGN = mat3(modelMatrix) * objectNormal;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGW; varying vec3 vGN; uniform vec4 uRing[' + NR + ']; uniform vec3 uRingC[' + NR + ']; uniform vec3 uPt[' + NP + ']; uniform vec3 uPtC[' + NP + ']; uniform float uGlowK;')
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' +
            '{ vec3 n = normalize(vGN) * (gl_FrontFacing ? 1. : -1.), gsum = vec3(0.);\n' +
            '  for (int i = 0; i < ' + NR + '; i++){ vec2 d2 = vGW.xz - uRing[i].xz; float rr = max(length(d2), 1e-4); vec3 q = vec3(uRing[i].x + d2.x / rr * uRing[i].w, uRing[i].y, uRing[i].z + d2.y / rr * uRing[i].w) - vGW;\n' +       /* towards the nearest point of the ring */
            '    float d = length(q); gsum += uRingC[i] * (.3 + .7 * max(dot(n, q / max(d, 1e-4)), 0.)) * (1.9 * exp(-d * d * 5.5) + .1 / (1. + d * d * 2.)); }\n' +
            '  for (int i = 0; i < ' + NP + '; i++){ vec3 q = uPt[i] - vGW; float d2 = dot(q, q); gsum += uPtC[i] * (.3 + .7 * max(dot(n, q * inversesqrt(d2 + 1e-5)), 0.)) * (1.5 * exp(-d2 * 2.6) + .1 / (1. + d2 * 1.2)); }\n' +
            '  totalEmissiveRadiance += gsum * (diffuseColor.rgb * .5 + .05) * uGlowK * ' + (k || 1).toFixed(2) + '; }'); };
      m.customProgramCacheKey = () => 'sy-glow2.' + NR + '.' + NP + '.' + (k || 1); m.userData.dyn = true; return m; };      /* (dyn: the marquee's colours change its light) */
    /* ── the pavements (2026-11-29; the owner: "the pavements look very flat and bland compared to everything else, might need a
       tiny bit more detailing like some chamfers, indents, texture etc."). Drawn in their own material's shader, no new geometry:
       flags of 60 cm with sunken joints (averaged over the pixel, so distant ones fade instead of crawling), each flag a shade of
       its own and the concrete scan's grain in it; along each kerb a band of longer kerb stones; the kerb's top edge bevelled, so it
       catches a thin line of the neon's light; wet patches, darker and glossier. Where the kerbs are: every edge of the model's
       pavements (EDGES; the ground's shader uses them too, for the gutter along each kerb). ── */
    /* ── the low sun as the key light (round 2, the owner: "the shadows should really be coming from the setting sun, I think thats why
       it looks so weird. In the reference, there are some gentle shadows from the neon, but the sun is casting long shadows, you can
       see it with the car and the person crossing"). Its light comes from exactly where the sun's disc is drawn (SH.L is sunDir: the
       owner, seeing the light from a little to the left of it, "make sure the shadows actually line up with the sun ... the shadows are
       at a nonsensical angle and the car's shadow is still straight down"), only a few degrees up, so every shadow is long and runs
       straight away from the sun: on the ground they all lead back to the sun and fan out towards us. Nothing here moves but the
       palms' fronds, so the shadows are drawn once (look.shadows: when the scene
       is first drawn, and after a resize, as the car is parked by the window): a depth picture from the sun (SH.rt), and from it a
       picture of the ground's shadow (SH.mask), which the ground's shader reads; the pavements read the depth picture themselves
       (paveM, sunLit). The palms' shadows are of them at rest. Also the sun's light (look.sunKey): warm, from SH.L. ── */
    const SH = { L:sunDir.clone().normalize(), box:new T.Vector4(-75, -16, 120, 54), C:V(-15, 0, 10), sunC:new T.Color(1, .42, .12) };
    SH.cam = new T.OrthographicCamera(-60, 60, 17, -6, 1, 240); SH.cam.position.copy(SH.C).addScaledVector(SH.L, 110); SH.cam.lookAt(SH.C); SH.cam.updateMatrixWorld(); SH.cam.updateProjectionMatrix();
    SH.M = new T.Matrix4().multiplyMatrices(SH.cam.projectionMatrix, SH.cam.matrixWorldInverse);
    SH.rt = keep(new T.WebGLRenderTarget(4096, 1024, { depthBuffer:true, depthTexture:new T.DepthTexture(4096, 1024) })); keep(SH.rt.depthTexture);      /* (3 cm a texel across: a bollard's or a pole's shadow is only a few texels wide) */
    SH.mask = keep(new T.WebGLRenderTarget(2048, 920, { depthBuffer:false }));
    SH.depthM = keep(new T.MeshBasicMaterial({ colorWrite:false, side:T.DoubleSide }));
    const SH_GLSL = 'uniform sampler2D uShD; uniform mat4 uShM;\n' +
      'float sunLit(vec3 w, float k){ vec4 c = uShM * vec4(w, 1.); vec3 n = c.xyz / c.w * .5 + .5; if (n.x < 0. || n.x > 1. || n.y < 0. || n.y > 1. || n.z > 1.) return 1.;\n' +
      '  float s = 0.; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) s += step(n.z - .0006, textureLod(uShD, n.xy + vec2(float(i), float(j)) * k * vec2(1. / 4096., 1. / 1024.), 0.).x); return s / 9.; }\n' +
      /* (round 3) the same, with an edge that is crisp at the foot of what casts it and softens the further the shadow runs from it
         (as the sun is not a point): the distance to what is in the way is found first (the depth picture is linear: 239 m deep),
         and the softening follows from it, in the light's own frame, so on the ground it is drawn out along the shadow */
      'float sunSoft(vec3 w){ vec4 c = uShM * vec4(w, 1.); vec3 n = c.xyz / c.w * .5 + .5; if (n.x < 0. || n.x > 1. || n.y < 0. || n.y > 1. || n.z > 1.) return 1.;\n' +
      '  vec2 m = vec2(1. / 120., 1. / 23.); float zb = 0., nb = 0.;\n' +
      '  for (int i = 0; i < 12; i++){ float a = float(i) * 2.39996, rr = sqrt((float(i) + .5) / 12.); float z = textureLod(uShD, n.xy + vec2(cos(a), sin(a)) * rr * .35 * m, 0.).x; if (z < n.z - .0006){ zb += z; nb += 1.; } }\n' +
      '  if (nb < .5) return 1.;\n' +
      '  float pen = clamp((n.z - zb / nb) * 239. * .006, .008, .18), s = 0.;\n' +
      '  for (int i = 0; i < 16; i++){ float a = float(i) * 2.39996 + .7, rr = sqrt((float(i) + .5) / 16.); s += step(n.z - .0006, textureLod(uShD, n.xy + vec2(cos(a), sin(a)) * rr * pen * m, 0.).x); }\n' +
      '  return s / 16.; }\n';
    SH.maskM = keep(new T.ShaderMaterial({ uniforms:{ uShD:{ value:SH.rt.depthTexture }, uShM:{ value:SH.M }, uBox:{ value:SH.box } }, vertexShader:QUAD_V, depthTest:false, depthWrite:false,
      fragmentShader:SH_GLSL + 'uniform vec4 uBox; varying vec2 vUv; void main(){ vec2 xz = uBox.xy + vUv * uBox.zw; float s = 0.; for (int k = 0; k < 4; k++){ vec2 o = vec2(float(k / 2), float(k - k / 2 * 2)) - .5; s += sunSoft(vec3(xz.x + o.x * .03, .03, xz.y + o.y * .1)); } gl_FragColor = vec4(vec3(s * .25), 1.); }' }));
    SH.qs = new T.Scene(); { const q = new T.Mesh(keep(new T.PlaneGeometry(2, 2)), SH.maskM); q.frustumCulled = false; SH.qs.add(q); }
    if (sea.material.uniforms && sea.material.uniforms.uShTex){ const u = sea.material.uniforms; u.uShTex.value = SH.mask.texture; u.uShBox.value = SH.box; u.uShK.value = .2; u.uSunC.value = SH.sunC.clone().multiplyScalar(.09); u.uSunL.value = SH.L; }
    look.sunKey = { L:SH.L, c:new T.Color(1, .56, .42), i:.7 };
    look.shadows = () => {      /* the depth picture: everything solid, and nothing else */
      const saved = []; scene.traverse(o => { saved.push([o, o.visible]); if (!(o.isMesh || o.isSprite || o.isPoints || o.isLine)) return; const ms = Array.isArray(o.material) ? o.material : [o.material];
        o.visible = !(o === sea || o === sky || o === sun || o.isSprite || o.isPoints || o.isLine || o.userData.noShadow || ms.some(m => m.transparent || m.blending !== T.NormalBlending || m.depthWrite === false)); });
      const ov = scene.overrideMaterial; scene.overrideMaterial = SH.depthM;
      renderer.setRenderTarget(SH.rt); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(scene, SH.cam);
      scene.overrideMaterial = ov; for (const [o, v] of saved) o.visible = v;
      renderer.setRenderTarget(SH.mask); renderer.render(SH.qs, SH.cam); };      /* (the quad ignores the camera) */
    const EDGES = []; for (const w of (L.walks || []).concat(L.pad ? [L.pad] : [])){ const lp = w.loop || []; for (let i = 0; i < lp.length; i++){ const a = lp[i], b = lp[(i + 1) % lp.length]; if (EDGES.length < 24) EDGES.push(new T.Vector4(a[0], a[1], b[0], b[1])); } }
    while (EDGES.length < 24) EDGES.push(new T.Vector4(1e4, 1e4, 1e4 + 1, 1e4));
    if (sea.material.uniforms && sea.material.uniforms.uEdge) sea.material.uniforms.uEdge.value = EDGES;
    const EDGE_GLSL = 'uniform vec4 uEdge[24];\n' +
      'float edgeD(vec2 p, out float along){ float best = 1e4; along = 0.; for (int i = 0; i < 24; i++){ vec4 s = uEdge[i]; vec2 ab = s.zw - s.xy, ap = p - s.xy; float L2 = max(dot(ab, ab), 1e-6), t = clamp(dot(ap, ab) / L2, 0., 1.), d = length(ap - ab * t); if (d < best){ best = d; along = t * sqrt(L2); } } return best; }\n';
    const paveM = std({ color:'#2b2236', roughness:.9, side:T.DoubleSide, envMapIntensity:.25 }), paveU = { uEdge:{ value:EDGES }, tConc:{ value:sea.material.uniforms && sea.material.uniforms.tConc ? sea.material.uniforms.tConc.value : null }, uShD:{ value:SH.rt.depthTexture }, uShM:{ value:SH.M }, uSunC:{ value:SH.sunC }, uSunL:{ value:SH.L } };
    paveM.onBeforeCompile = sh => { Object.assign(sh.uniforms, paveU);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPW; varying vec3 vPN;').replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\n vPW = (modelMatrix * vec4(transformed, 1.)).xyz; vPN = normalize(mat3(modelMatrix) * objectNormal);');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPW; varying vec3 vPN; uniform sampler2D tConc; uniform vec3 uSunC, uSunL;\n' + GLSL_HASH + EDGE_GLSL + SH_GLSL +
          'float pvJoint(vec2 q, float jn){ vec2 qw = max(fwidth(q), vec2(1e-5)), qa = q + .5 * qw, qb = q - .5 * qw; vec2 jc = clamp((floor(qa) + min(fract(qa) * jn, 1.) - floor(qb) - min(fract(qb) * jn, 1.)) / (jn * qw), 0., 1.); return (1. - (1. - jc.x) * (1. - jc.y)) * (1. - smoothstep(.15, .5, max(qw.x, qw.y))); }\n' +
          'float pvTop, pvEdge, pvWet, pvSun;\n')
        .replace('#include <color_fragment>', '#include <color_fragment>\n' +
          '{ vec2 p = vPW.xz; float along, ed = edgeD(p, along), top = step(.7, abs(normalize(cross(dFdx(vPW), dFdy(vPW))).y));\n' +      /* (the face's own normal: the model's are smoothed across its corners) */
          '  vec2 pc = p / 3.7; vec3 C = textureGrad(tConc, pc, dFdx(pc), dFdy(pc)).rgb;\n' +
          '  float kerb = 1. - smoothstep(.3, .32, ed), fl = pvJoint(p / .6 + .5, 40.), kj = pvJoint(vec2(along / 1., ed / .31), 60.);\n' +      /* flags of 60 cm; along the kerb, stones a metre long and 31 cm deep */
          '  vec2 id = floor(p / .6 + .5); float shade = mix(.75 + .5 * h21(id), 1. + .3 * h21(vec2(floor(along), 7.)), kerb);\n' +
          '  pvWet = smoothstep(.5, .72, vnoise(p * .35 + 4.) * .7 + (1. - C.b) * .3) * top;\n' +
          '  float j = mix(fl, kj, kerb) * top;\n' +
          '  diffuseColor.rgb *= shade * (.55 + .9 * C.r) * (1. - .75 * j) * (1. - .45 * pvWet) * mix(1., mix(.8, 1.45, kerb), top);\n' +
          '  if (top < .5) diffuseColor.rgb *= mix(.55, 1., smoothstep(0., .14, vPW.y));\n' +
          '  pvSun = sunSoft(vPW + vec3(0., .02, 0.) + uSunL * .6); diffuseColor.rgb *= mix(vec3(.42, .45, .62), vec3(1.), pvSun);\n' +      /* the low sun's shadows: cool and dark */      /* the low sun's shadows */      /* the kerb's face: grimy and wet towards the road */
          '  pvTop = top; pvEdge = top > .5 ? 1. - smoothstep(.012, .035, ed) : smoothstep(.128, .15, vPW.y) * (1. - smoothstep(.159, .166, vPW.y)); }')      /* the bevel: the top's last few centimetres, and the face's first few */
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = max(mix(roughnessFactor, .6, pvWet) - .1 * pvEdge, .6);')      /* (no glossier than this: the low sun is a real light, and wetter it glinted white on the quay) */
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += vec3(1., .3, .72) * .07 * pvEdge + diffuseColor.rgb * .25 * (1. - pvWet);\n' +
          '{ vec3 V = normalize(cameraPosition - vPW), fn = normalize(cross(dFdx(vPW), dFdy(vPW))); fn *= sign(dot(fn, V) + 1e-4);\n' +      /* the low sun\'s warm light where it reaches: a sheen on the wet tops, strongest towards the sun; full on what faces it (a kerb\'s face) */
          '  vec3 rv = vec3(-V.x, V.y, -V.z); float dA = atan(rv.x, -rv.z) - atan(uSunL.x, -uSunL.z), dE = asin(clamp(rv.y, -1., 1.)) - asin(uSunL.y), wA = mix(.3, .16, pvWet), wE = mix(.5, .3, pvWet);\n' +
          '  float glare = exp(-dA * dA / (wA * wA) - dE * dE / (wE * wE)) * (.3 + .9 * pvWet);\n' +      /* (round 4: on the flags, the sun as glare only, as on the road; and full on a face turned to it) */
          '  totalEmissiveRadiance += uSunC * .09 * pvSun * (pvTop * (.08 + 2.6 * glare) + (1. - pvTop) * 2.2 * max(dot(fn, uSunL), 0.)); }'); };      /* (the bevel's line fainter: round 2, a thin white glint along the quay's edge was the owner's to remove) */      /* the line of light along the bevel: the street's pink, faint */
    paveM.customProgramCacheKey = () => 'sy-pave'; paveM.userData.envK = [.35, .35];      /* (the sky's light held down: at full strength the wet bevel along the quay gave back the sun as a white streak) */
    const structM = glowLit(std({ color:'#221a33', roughness:.78, metalness:.08, side:T.DoubleSide }), 2.6), wallM = glowLit(std({ color:'#191536', roughness:.9, side:T.DoubleSide }), 2.2);      // (the canopy matt: half-glossy, the forecourt's two lights put a pale sheen on its rounded ends)
    structM.userData.envK = [.12, .12]; wallM.userData.envK = [.14, .14];            // the sky's light on them, held well down: they are lit by their neon (at .3 the canopy's rounded ends wore a pale pink sheen)
    const look1 = { building:wallM, structure:structM, letters:glowLit(std({ color:'#07050b', roughness:.55, side:T.DoubleSide }), 1.5),      // (the letters: black holders, catching a little of their own tubes' light)
      sidewalk:paveM,
      glass:std({ color:'#0c0a18', roughness:.24, metalness:.3, transparent:true, opacity:.3, side:T.DoubleSide, depthWrite:false }) };      // (not a mirror: a mirror showed the forecourt's lamp as a white dot in the middle of the window)
    /* the cinema's four bands of neon, and the three lines up its tower, each a material of its own so that they can light in turn
       (the chase, at the foot of this scene). The model has all its red in one part (the lowest band and the tower's three lines):
       it is split here, each triangle to the nearest of their heights */
    flick.chase = [];
    const chaseBit = (g, mat) => { mat.userData.dyn = true; scene.add(new T.Mesh(g, mat)); const pa = g.getAttribute('position'), ix = g.index.array; let y = 0; for (let i = 0; i < ix.length; i++) y += pa.getY(ix[i]); flick.chase.push({ mat, c0:mat.color.clone(), y:y / Math.max(1, ix.length) }); };
    const redYs = rings.filter(q => q.col === 'red').map(q => q.c[1]);
    for (const n in CP){ const neonN = /^neon /.test(n) ? n.slice(5) : null, mat = neonN ? keep(new T.MeshBasicMaterial({ color:hot(neonN, 2.2), fog:false })) : look1[n] || structM;
      if (neonN === 'red' && redYs.length > 1 && CP[n].index){ const g = CP[n], pa = g.getAttribute('position'), ix = g.index.array, groups = redYs.map(() => []);
        for (let i = 0; i < ix.length; i += 3){ const y = (pa.getY(ix[i]) + pa.getY(ix[i + 1]) + pa.getY(ix[i + 2])) / 3; let k = 0; for (let j = 1; j < redYs.length; j++) if (Math.abs(y - redYs[j]) < Math.abs(y - redYs[k])) k = j; groups[k].push(ix[i], ix[i + 1], ix[i + 2]); }
        for (const q of groups) if (q.length){ const g2 = keep(new T.BufferGeometry()); for (const a in g.attributes) g2.setAttribute(a, g.attributes[a]); g2.setIndex(q); g2.computeBoundingSphere(); chaseBit(g2, keep(mat.clone())); }
        continue; }
      if (neonN === 'red' || neonN === 'blue' || neonN === 'green' || neonN === 'yellow'){ chaseBit(CP[n], mat); continue; }
      const m = new T.Mesh(CP[n], mat); if (n === 'glass') m.renderOrder = 1.4; scene.add(m); }
    flick.chase.sort((a, c) => a.y - c.y);                     // from the lowest band up, and on up the tower
    /* the sign: tubes of neon bent round the letters (which are their black holders): round each heavy stroke, down each hairline */
    if (L.sign){ const sm = keep(new T.MeshBasicMaterial({ color:new T.Color(3.0, .08, 1.1), fog:false })), r = (L.sign.r || .022) * 1.5;      // hot pink (it was nearly white), half as thick again (at 2 cm a tube was under a pixel from where we stand)
      const all = (L.sign.loops || []).concat(L.sign.lines || []);
      const line = (a, closed) => { const P = []; for (let i = 0; i < a.length; i += 3) P.push(V(a[i], a[i + 1], a[i + 2])); if (P.length > 1) scene.add(new T.Mesh(tubeAlong(P, r, closed), sm)); };
      (L.sign.loops || []).forEach(a => line(a, true));
      (L.sign.lines || []).forEach(a => line(a, false));
      /* the haze round the sign: a faint wide glow, as the air has a little mist in it (the owner's second review: the haze
         "softens the neon signs into halos"). Faint on purpose: this side of the picture was once "too washed out", and a glow
         laid over dark walls is exactly what washes them out */
      { let x = 0, y = 0, z = 0, n = 0; for (const a of all) for (let i = 0; i < a.length; i += 3){ x += a[i]; y += a[i + 1]; z += a[i + 2]; n++; }
        if (n){ const h = halo(V(x / n - .3, y / n, z / n), [1, .08, .5], 1, .11); h.scale.set(11, 5.5, 1); } } }

    /* ── the cinema's lobby, behind its glass: a lit room (its own light, no lamps), set back inside the building; frames on the glass ── */
    const bb = n => { const g = CP[n]; if (!g) return null; g.computeBoundingBox(); return g.boundingBox; };
    const BB = bb('building'), GB = bb('glass'), FR = L.front && L.front.axis === 'x' ? L.front : null;      // FR: the building's front wall (it faces the street)
    if (BB && GB){
      const z0 = Math.max(BB.min.z + .25, GB.min.z - 1.3), z1 = Math.min(BB.max.z - .25, GB.max.z + 1.3), x0 = (FR ? FR.at : GB.max.x) + .03, x1 = Math.min(BB.max.x - .3, x0 + 4.4), hh = Math.min(3.1, GB.max.y + .35), w = z1 - z0, d = x1 - x0;
      /* (2026-11-29, the owner: "the interior of the cinema could have a tiny bit more detail and made darker so it sticks out less,
         the poster inside is a bit jarring and distracts from the focal point, maybe add more posters or another subtle reference to
         OPALINE and the other themes".) Darker and calmer: the walls a deep plum, the light low from small downlights, falling off
         down the walls. The one big bright poster is gone; a row of small framed ones instead, dim, none brighter than the wall
         round it: made-up films, each a quiet nod to another of the site's themes (Opaline Systems' opal tile and ring; a chrome ball
         over still water, for Surrealism; a pastel sunset over a chequered floor, for Vaporwave; a bubble over a green hill, for
         Frutiger Aero; a rolling green hill under a blue sky, for Windows XP, none of anyone's artwork). A ticket counter with a
         lit case, rope barriers on brass posts in front of it, a patterned carpet. */
      const poster = (S, x, y, pw, ph, kind) => { const K = S.K, g = S.g, X = x * K, Y = S.ch - (y + ph) * K, PW = pw * K, PH = ph * K, gr = (a, b, s) => { const q = g.createLinearGradient(0, Y, 0, Y + PH); s.forEach(t => q.addColorStop(t[0], t[1])); return q; };
        g.fillStyle = '#2e2214'; g.fillRect(X - .05 * K, Y - .05 * K, PW + .1 * K, PH + .1 * K); g.save(); g.beginPath(); g.rect(X, Y, PW, PH); g.clip();
        if (kind === 'opal'){ g.fillStyle = gr(0, 0, [[0, '#d6c6ff'], [1, '#ffc6e2']]); g.fillRect(X, Y, PW, PH);
          const T2 = PW * .46, tx = X + PW / 2 - T2 / 2, ty = Y + PH * .2, rr = T2 * .18, q = g.createLinearGradient(tx, ty, tx + T2, ty + T2); q.addColorStop(0, '#ffb3d9'); q.addColorStop(.5, '#a9ecf6'); q.addColorStop(1, '#cdb6f6');
          g.fillStyle = q; g.beginPath(); g.moveTo(tx + rr, ty); g.arcTo(tx + T2, ty, tx + T2, ty + T2, rr); g.arcTo(tx + T2, ty + T2, tx, ty + T2, rr); g.arcTo(tx, ty + T2, tx, ty, rr); g.arcTo(tx, ty, tx + T2, ty, rr); g.fill();
          g.strokeStyle = '#fff'; g.lineWidth = T2 * .1; g.beginPath(); g.arc(X + PW / 2, ty + T2 / 2, T2 * .27, 0, Math.PI * 2); g.stroke();
          const sx = X + PW / 2 + T2 * .3, sy = ty + T2 * .22, sr = T2 * .1; g.fillStyle = '#fff'; g.beginPath(); g.moveTo(sx, sy - sr); g.quadraticCurveTo(sx, sy, sx + sr, sy); g.quadraticCurveTo(sx, sy, sx, sy + sr); g.quadraticCurveTo(sx, sy, sx - sr, sy); g.quadraticCurveTo(sx, sy, sx, sy - sr); g.fill();
          g.fillStyle = '#6a4fa8'; g.textAlign = 'center'; g.font = '700 ' + Math.round(PH * .07) + 'px Verdana, sans-serif'; g.fillText('OPALINE', X + PW / 2, Y + PH * .72);
          g.font = 'italic ' + Math.max(5, Math.round(PH * .045)) + 'px Georgia, serif'; g.fillText('Thank you for choosing tomorrow.', X + PW / 2, Y + PH * .86); }
        else if (kind === 'sphere'){ g.fillStyle = gr(0, 0, [[0, '#1c2a44'], [.6, '#c9b2a4'], [.62, '#5a6a80'], [1, '#202a3a']]); g.fillRect(X, Y, PW, PH);
          const cx = X + PW / 2, cy = Y + PH * .42, r = PW * .26, q = g.createRadialGradient(cx - r * .35, cy - r * .4, r * .05, cx, cy, r); q.addColorStop(0, '#ffffff'); q.addColorStop(.35, '#9aa6b8'); q.addColorStop(.75, '#3a4252'); q.addColorStop(1, '#c8b8b0');
          g.fillStyle = q; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.fill(); g.globalAlpha = .35; g.beginPath(); g.ellipse(cx, Y + PH * .62 + r * .9, r * .9, r * .5, 0, 0, Math.PI * 2); g.fill(); g.globalAlpha = 1; }
        else if (kind === 'vapor'){ g.fillStyle = gr(0, 0, [[0, '#ffb8d8'], [.55, '#ffd8b8'], [.56, '#2a1a3a'], [1, '#2a1a3a']]); g.fillRect(X, Y, PW, PH);
          g.fillStyle = '#ffe8a8'; g.beginPath(); g.arc(X + PW / 2, Y + PH * .55, PW * .22, Math.PI, 0); g.fill();
          for (let j = 0; j < 7; j++) for (let i = -6; i < 7; i++) if ((i + j) % 2 === 0){ const y0 = Y + PH * (.56 + .44 * Math.pow(j / 7, 1.6)), y1 = Y + PH * (.56 + .44 * Math.pow((j + 1) / 7, 1.6)), s0 = .2 + .8 * j / 7, s1 = .2 + .8 * (j + 1) / 7;
            g.fillStyle = '#9ae6f0'; g.beginPath(); g.moveTo(X + PW / 2 + i * PW * .16 * s0, y0); g.lineTo(X + PW / 2 + (i + 1) * PW * .16 * s0, y0); g.lineTo(X + PW / 2 + (i + 1) * PW * .16 * s1, y1); g.lineTo(X + PW / 2 + i * PW * .16 * s1, y1); g.fill(); } }
        else if (kind === 'aero'){ g.fillStyle = gr(0, 0, [[0, '#2a8ad8'], [.7, '#bfe8ff'], [1, '#bfe8ff']]); g.fillRect(X, Y, PW, PH);
          g.fillStyle = '#3cb04a'; g.beginPath(); g.moveTo(X, Y + PH); g.quadraticCurveTo(X + PW * .5, Y + PH * .5, X + PW, Y + PH * .8); g.lineTo(X + PW, Y + PH); g.fill();
          const cx = X + PW * .55, cy = Y + PH * .36, r = PW * .22, q = g.createRadialGradient(cx - r * .3, cy - r * .35, r * .1, cx, cy, r); q.addColorStop(0, 'rgba(255,255,255,.9)'); q.addColorStop(.6, 'rgba(180,235,255,.25)'); q.addColorStop(1, 'rgba(120,220,255,.7)');
          g.fillStyle = q; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.fill(); }
        else { g.fillStyle = gr(0, 0, [[0, '#1e5ac8'], [.6, '#8ac0f0'], [1, '#8ac0f0']]); g.fillRect(X, Y, PW, PH);      /* 'hill': a rolling green hill, a cloud */
          g.fillStyle = 'rgba(255,255,255,.8)'; for (const [a, b, r] of [[.3, .22, .09], [.4, .2, .11], [.5, .23, .08]]){ g.beginPath(); g.arc(X + PW * a, Y + PH * b, PW * r, 0, Math.PI * 2); g.fill(); }
          g.fillStyle = '#4aa83a'; g.beginPath(); g.moveTo(X, Y + PH * .7); g.bezierCurveTo(X + PW * .35, Y + PH * .48, X + PW * .65, Y + PH * .55, X + PW, Y + PH * .66); g.lineTo(X + PW, Y + PH); g.lineTo(X, Y + PH); g.fill(); }
        g.restore(); g.fillStyle = 'rgba(24,8,22,.62)'; g.fillRect(X, Y, PW, PH); };      /* (each dimmed, so it is no brighter than the wall round it) */
      const bk = sheet(w, hh, 72);                                      /* the back wall: the counter's case and its boards, the posters either side */
      bk.W(bk.g, 0, 0, w, hh, '#3a1029', '#170612'); bk.W(bk.g, 0, hh - .6, w, .6, 'rgba(255,170,110,.18)', 'rgba(255,170,110,0)', true);
      for (let i = 0; i < 7; i++) bk.spot(bk.g, (i + .5) * w / 7, hh - .25, .9, 'rgba(255,170,110,.12)');      /* the downlights' light on the wall, falling off */
      const cw = Math.min(2.6, w * .36), cx0 = w * .5 - cw / 2;
      for (let i = 0; i < 3; i++){ const mx = cx0 + .08 + i * (cw - .16) / 3; bk.W(bk.g, mx, 1.8, (cw - .16) / 3 - .08, .5, '#6a5038', '#4a3424'); for (let k = 0; k < 3; k++) bk.R(mx + .08, 1.9 + k * .12, (cw - .16) / 3 - .3, .03, 'rgba(30,10,14,.6)'); }
      const PK = ['opal', 'sphere', 'vapor', 'aero', 'hill'], pw = .56, ph = .8, gap = .3, nl = Math.max(1, Math.floor((cx0 - .3) / (pw + gap)));
      const spots = []; for (let i = 0; i < nl; i++){ spots.push(cx0 - .3 - (i + 1) * (pw + gap) + gap); spots.push(cx0 + cw + .3 + i * (pw + gap)); }
      spots.slice(0, 5).forEach((x, i) => { poster(bk, x, 1.15, pw, ph, PK[i]); bk.spot(bk.g, x + pw / 2, 2.1, .55, 'rgba(255,190,140,.08)'); });
      const fl = sheet(d, w, 40); fl.R(0, 0, d, w, '#2a0a1a');      /* the carpet: a small repeating pattern, as a cinema's has */
      for (let ix = 0; ix < d / .3; ix++) for (let iz = 0; iz < w / .3; iz++){ const px = ix * .3 + .15, pz = iz * .3 + .15; fl.g.fillStyle = (ix + iz) % 2 ? 'rgba(160,110,40,.35)' : 'rgba(40,110,120,.3)';
        fl.g.beginPath(); fl.g.moveTo(px * 40, fl.ch - (pz - .06) * 40); fl.g.lineTo((px + .06) * 40, fl.ch - pz * 40); fl.g.lineTo(px * 40, fl.ch - (pz + .06) * 40); fl.g.lineTo((px - .06) * 40, fl.ch - pz * 40); fl.g.fill(); }
      fl.W(fl.g, 0, 0, d, w, 'rgba(0,0,0,.45)', 'rgba(0,0,0,0)');
      const cl = sheet(d, w, 24); cl.R(0, 0, d, w, '#120610'); for (let ix = .6; ix < d; ix += 1.1) for (let iz = .6; iz < w; iz += 1.1){ cl.spot(cl.g, ix, iz, .32, 'rgba(255,170,110,.25)'); cl.spot(cl.g, ix, iz, .07, 'rgba(255,220,170,1)'); }
      const sd = sheet(d, hh, 48); sd.W(sd.g, 0, 0, d, hh, '#341024', '#150510'); for (let i = 0; i < 3; i++) sd.spot(sd.g, (i + .5) * d / 3, hh - .25, .8, 'rgba(255,170,110,.1)');
      if (d > 2.2){ poster(sd, d * .25 - pw / 2, 1.15, pw, ph, 'hill'); poster(sd, d * .62 - pw / 2, 1.15, pw, ph, 'opal'); }
      faceSt(wallAt(w, hh, x1, hh / 2, (z0 + z1) / 2, bk.lit(.62), 0));
      wallAt(d, hh, (x0 + x1) / 2, hh / 2, z0, sd.lit(.6), 0); wallAt(d, hh, (x0 + x1) / 2, hh / 2, z1, sd.lit(.6), Math.PI);
      const fg = keep(new T.PlaneGeometry(d, w)); fg.rotateX(-Math.PI / 2); const fm = new T.Mesh(fg, fl.lit(.7)); fm.position.set((x0 + x1) / 2, .03, (z0 + z1) / 2); scene.add(fm);
      const cg = keep(new T.PlaneGeometry(d, w)); cg.rotateX(Math.PI / 2); const cm = new T.Mesh(cg, cl.lit(.8)); cm.position.set((x0 + x1) / 2, hh, (z0 + z1) / 2); scene.add(cm);
      /* the ticket counter (a dark front, a dim lit case along its top), and rope barriers on brass posts in front of it */
      { const zc = (z0 + z1) / 2, cm2 = std({ color:'#140810', roughness:.6 }), brass = std({ color:'#5a4020', roughness:.35, metalness:.8 }); brass.userData.envK = [.25, .25];
        boxAt(.62, 1.02, cw, x1 - .31, .51, zc, cm2); boxAt(.5, .14, cw - .1, x1 - .31, 1.09, zc, keep(new T.MeshBasicMaterial({ color:new T.Color(.32, .2, .12), fog:false })));
        const px = x1 - 1.55, posts = [-1.2, -.4, .4, 1.2].map(o => zc + o * Math.min(1, cw / 2.6));
        for (const z of posts){ boxAt(.05, .92, .05, px, .46, z, brass); boxAt(.1, .05, .1, px, .95, z, brass); boxAt(.26, .03, .26, px, .015, z, brass); }
        const rope = keep(new T.MeshBasicMaterial({ color:new T.Color(.16, .015, .03), fog:false }));
        for (let i = 0; i < posts.length - 1; i++){ const P2 = []; for (let k = 0; k <= 10; k++){ const u = k / 10; P2.push(V(px, .88 - .16 * 4 * u * (1 - u), lerp(posts[i], posts[i + 1], u))); } scene.add(new T.Mesh(tubeAlong(P2, .018, false), rope)); } }
      /* the glass's frames: an upright at each end of a pane and every metre or so along it, a rail across at door height */
      const fr = std({ color:'#0b0810', roughness:.4, metalness:.6 }), bar = keep(new T.BoxGeometry(1, 1, 1));
      for (const g of L.glass || []){ const nx = g.n[0], nz = g.n[2], tx = -nz, tz = nx, cx = (g.min[0] + g.max[0]) / 2, cz = (g.min[2] + g.max[2]) / 2, half = Math.hypot(g.max[0] - g.min[0], g.max[2] - g.min[2]) / 2, y0 = Math.max(0, g.min[1]), y1 = g.max[1];
        const nV = Math.max(1, Math.round(half * 2 / 1.0));
        for (let i = 0; i <= nV; i++){ const s = -half + 2 * half * i / nV, m = new T.Mesh(bar, fr); m.scale.set(.07, y1 - y0, .07); m.position.set(cx + tx * s, (y0 + y1) / 2, cz + tz * s); scene.add(m); }
        for (const yy of [y1 - .03, Math.min(y1 - .45, 2.12)]){ const m = new T.Mesh(bar, fr); m.scale.set(.06, .06, half * 2); m.position.set(cx, yy, cz); m.rotation.y = Math.atan2(tx, tz); scene.add(m); } }
      const gc = V((GB.min.x + GB.max.x) / 2, 0, (GB.min.z + GB.max.z) / 2);
      pool(GB.min.x - 2.4, .012, gc.z, 7.5, 8.5, [1, .6, .34], .36); lightAt('#ffb070', 15, V(GB.min.x - 1.2, 1.9, gc.z), 12);      /* (the lobby's light on the forecourt: less, as the lobby is darker) */
      /* two lines of blue along the building's front, as the picture's cinema has */
      if (FR) for (const y of [FR.max[1] - .2, FR.max[1] - 2.2]) tube(V(FR.at - .07, y, FR.min[2] + .1), V(FR.at - .07, y, FR.max[2] - .1), '#2a5cff', 2.3, .06);
    }
    /* the neon's light on the wet ground under the canopy, and one real light among the rings (for the car, the kerbs and the palms) */
    if (rings.length){ const c = rings[0].c, lowY = Math.min(...rings.map(q => q.c[1])), rad = Math.max(...rings.map(q => q.r));
      pool(c[0] - rad * .55, .012, c[2], rad * 2.6, rad * 2.9, [1, .2, .62], .42); pool(c[0] - rad * 1.2, .012, c[2] + rad * .5, rad * 2.2, rad * 2.2, [.25, .4, 1], .3);
      lightAt('#ff4fb0', 24, V(c[0] - rad * .9, lowY - 1.3, c[2]), 17); lightAt('#5f8cff', 14, V(c[0] - rad * 1.5, .55, c[2] + rad * 1.1), 15);
      /* (both out over the forecourt, and low. Up among the rings the pink one put a white glint on them, and half a metre under the
         lowest tier it bleached that tier. The blue one stood at head height just ahead of the car, and the car's roof showed it
         back to us as a white-blue dot at the windscreen's top: a light on the roof, like a police car's. Below the car's waist it
         still colours the kerb and the car's flank, and no part of the car that faces up can see it.) */
      /* small warm lamps set in the canopy's underside, round the entrance */
      const SB = bb('structure'), low = rings.reduce((a, q) => q.c[1] < a.c[1] ? q : a);
      if (SB){ const rr = low.r * .68, dot = keep(new T.CircleGeometry(.075, 12)), dm = keep(new T.MeshBasicMaterial({ color:new T.Color(3.4, 2.2, 1.2), fog:false }));
        for (let i = 0; i < 18; i++){ const a = i / 18 * Math.PI * 2, x = low.c[0] + Math.cos(a) * rr, z = low.c[2] + Math.sin(a) * rr; if (FR && x > FR.at - .3) continue;
          const d = new T.Mesh(dot, dm); d.rotation.x = Math.PI / 2; d.position.set(x, SB.min.y - .012, z); scene.add(d); } } }

    /* ── the video shop, built on the model's box for it. Rebuilt 2026-11-29 after the owner: "The video rental store is also probably
       the weakest element in the scene, the windows look flat and generally weird, the interior looks very odd. In the reference i
       sent earlier, the windows are balanced in the composition much better". (The windows were rectangles painted on the brick,
       the shop a lit board of book spines with a box in front.)
         · The front is laid out in bays: a pier at each end and nB equal bays between. Over the shop, flats: a window in the middle
           of each bay on each floor, an even grid. On the ground floor the door is in the far bay and the shop's window spans the
           rest, centred under its blue script.
         · An upstairs window is an opening in the brick: reveals DEEP deep, a stone sill, a frame with a mullion and a transom, and
           behind the glass a room (ROOM_F, interior mapping: from where the eye is, each point of the glass works out which wall,
           floor, ceiling or piece of furniture of a room behind it the line of sight meets, and lights it from the room's own lamp).
           Rooms lit warm or cool, one pink, some dim or dark, one lit only by a television; blinds and curtains part drawn. The glass
           gives back the sky and catches the street lamp.
         · The shop is a real room behind real glass: shelves of tapes round its walls, racks of them running back from the window,
           a counter by the door, lit genre boards, strip lights hanging from the ceiling, lit by those lights in its own shader
           (SHOP_F). Its glass (GLASS_F) gives back the pink horizon and the cinema's neon.
         · The owner the same day: "the right side of the image around the video rental is a bit too washed out, the focal point
           is meant to be the sun". So the brick is darker, the neon thinner and dimmer and its light on the brick kept close to the
           tube, no haze round the sign, the shop no brighter than its neon, its light on the pavement smaller. ── */
    const ST = L.store, SHOPX = {};      /* SHOPX: what the street lamp and the car (below) want of the shop: its sign's place, the windows' lamp */
    if (ST){
      const x0 = ST.x0, zA = ST.z0, BW = ST.z1 - ST.z0, BH = ST.y1, SD = ST.x1 - ST.x0;
      const GF = Math.min(4.2, BH * .44), PAR = .4, nF = Math.max(1, Math.round((BH - GF - PAR) / 2.75)), FH = (BH - GF - PAR) / nF;      /* the shop's storey; floors of flats over it */
      const PIER = .45, nB = Math.max(2, Math.round((BW - 2 * PIER) / 2.1)), BAY = (BW - 2 * PIER) / nB, bayC = i => PIER + BAY * (i + .5);
      const WW = Math.min(1.15, BAY * .56), SILL = .72, WH = Math.min(1.6, FH - 1.1), DEEP = .2, GW = DEEP - .03;      /* a window: width, its sill over the floor, height; its reveal's depth; where its glass stands */
      const NY = Array.from({ length:nF }, (_, k) => GF + k * FH + .26);      /* the neon: along each floor's line, under its windows (as the picture's) */
      const DOOR = [bayC(0) - .5, bayC(0) + .5], SHOP = [PIER + BAY + .2, BW - PIER - .2], shopC = (SHOP[0] + SHOP[1]) / 2, RISE = .5, GH = 2.8, GLW = .14;      /* the door; the shop's window, its glass from RISE to GH, set GLW back */
      const signY = (GH + .12 + NY[0] - .08) / 2;      /* (round 2: the window's top 20 cm lower, "the rental text and the top of the window being pushed down slightly") */
      SHOPX.sign = V(x0 - .2, signY, zA + shopC);
      SHOPX.signBox = [x0 - .1, signY, zA + shopC, 2.3, .95];      /* (for the car's reflections: the sign's plane, middle and half size; the shop's window's) */
      SHOPX.winBox = [x0 + .14, 1.65, zA + shopC, (BW - 2 * .45 - 2.06) / 2, 1.1];
      const P = (o, U, I) => (s, y, w) => [o[0] + U[0] * s + I[0] * w, y, o[2] + U[2] * s + I[2] * w];
      const FRONT = { o:[x0, 0, zA], U:[0, 0, 1], I:[1, 0, 0] }, END = { o:[x0, 0, zA + BW], U:[1, 0, 0], I:[0, 0, -1] };      /* the two walls we see: the front (to the street) and the end (towards us) */
      FRONT.P = P(FRONT.o, FRONT.U, FRONT.I); END.P = P(END.o, END.U, END.I);
      const TUBES = SHOPX.tubes = NY.flatMap(yn => [[[x0 - .14, yn, zA + .1], [x0 - .14, yn, zA + BW + .14]], [[x0 - .14, yn, zA + BW + .14], [x0 + SD - .1, yn, zA + BW + .14]]]);
      /* ── geometry from boxes and quads, gathered into arrays and made into one mesh a material ── */
      const bag = () => ({ P:[], N:[], C:[], E:[], UV:[] });
      const quadTo = (G, a, b, c, d, n, col, em, uv) => {
        const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], cr = cross(e1, e2);
        if (cr[0] * n[0] + cr[1] * n[1] + cr[2] * n[2] < 0){ const t = b; b = d; d = t; if (uv) uv = [uv[0], uv[3], uv[2], uv[1]]; }      /* wound to face where n points */
        const q4 = [a, b, c, d], u4 = uv || [[0, 0], [1, 0], [1, 1], [0, 1]];
        for (const i of [0, 1, 2, 0, 2, 3]){ const q = q4[i], cc = typeof col === 'function' ? col(q, n) : col, ee = typeof em === 'function' ? em(q, n) : em || [0, 0, 0];
          G.P.push(q[0], q[1], q[2]); G.N.push(n[0], n[1], n[2]); G.C.push(cc[0], cc[1], cc[2]); G.E.push(ee[0], ee[1], ee[2]); G.UV.push(u4[i][0], u4[i][1]); } };
      /* a box between two corners (world, axis-aligned); faces: which of +x -x +y -y +z -z to make (default all). Texture coordinates in metres */
      const boxTo = (G, a, b, col, em, faces) => { const [ax, ay, az] = a, [bx, by, bz] = b, f = faces || 'XxYyZz';
        if (f.includes('X')) quadTo(G, [bx, ay, az], [bx, ay, bz], [bx, by, bz], [bx, by, az], [1, 0, 0], col, em, [[az, ay], [bz, ay], [bz, by], [az, by]]);
        if (f.includes('x')) quadTo(G, [ax, ay, bz], [ax, ay, az], [ax, by, az], [ax, by, bz], [-1, 0, 0], col, em, [[bz, ay], [az, ay], [az, by], [bz, by]]);
        if (f.includes('Y')) quadTo(G, [ax, by, az], [bx, by, az], [bx, by, bz], [ax, by, bz], [0, 1, 0], col, em, [[ax, az], [bx, az], [bx, bz], [ax, bz]]);
        if (f.includes('y')) quadTo(G, [ax, ay, bz], [bx, ay, bz], [bx, ay, az], [ax, ay, az], [0, -1, 0], col, em, [[ax, bz], [bx, bz], [bx, az], [ax, az]]);
        if (f.includes('Z')) quadTo(G, [ax, ay, bz], [bx, ay, bz], [bx, by, bz], [ax, by, bz], [0, 0, 1], col, em, [[ax, ay], [bx, ay], [bx, by], [ax, by]]);
        if (f.includes('z')) quadTo(G, [bx, ay, az], [ax, ay, az], [ax, by, az], [bx, by, az], [0, 0, -1], col, em, [[bx, ay], [ax, ay], [ax, by], [bx, by]]); };
      const boxL = (G, W, s0, s1, y0, y1, w0, w1, col, em, faces) => { const a = W.P(s0, y0, w0), b = W.P(s1, y1, w1);      /* a box in a wall's own terms: along it, up, into it */
        boxTo(G, [Math.min(a[0], b[0]), y0, Math.min(a[2], b[2])], [Math.max(a[0], b[0]), y1, Math.max(a[2], b[2])], col, em, faces); };
      const mesh = (G, m, extra) => { const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute(G.P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(G.N, 3));
        g.setAttribute('aC', new T.Float32BufferAttribute(G.C, 3)); g.setAttribute('aE', new T.Float32BufferAttribute(G.E, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(G.UV, 2));
        if (extra) for (const k in extra) g.setAttribute(k, new T.Float32BufferAttribute(extra[k][0], extra[k][1]));
        g.computeBoundingSphere(); const o = new T.Mesh(g, m); scene.add(o); return o; };
      /* the light baked into what is built on the front (reveals, sills, frames, piers): the pink tubes', close to them, and the blue
         sign's. Real lights would cost too much for a dozen tubes; these do not move */
      const segD2 = (q, a, b) => { const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], aq = [q[0] - a[0], q[1] - a[1], q[2] - a[2]], t = clamp((ab[0] * aq[0] + ab[1] * aq[1] + ab[2] * aq[2]) / (ab[0] * ab[0] + ab[1] * ab[1] + ab[2] * ab[2]), 0, 1);
        const c = [a[0] + ab[0] * t - q[0], a[1] + ab[1] * t - q[1], a[2] + ab[2] * t - q[2]]; return c; };
      const bake = (q, n) => { let r = 0, g = 0, b = 0;
        for (const [a, b2] of TUBES){ const c = segD2(q, a, b2), d2 = c[0] * c[0] + c[1] * c[1] + c[2] * c[2], f = (.25 + .75 * Math.max(0, (c[0] * n[0] + c[1] * n[1] + c[2] * n[2]) / Math.sqrt(d2 + 1e-4))) * (1.1 * Math.exp(-d2 * 4.5) + .05 / (1 + d2 * 2)) * .2;
          r += f; g += f * .03; b += f * .4; }
        const s = SHOPX.sign, dx = s.x - q[0], dy = s.y - q[1], dz = s.z - q[2], d2 = dx * dx + dy * dy + dz * dz, f = Math.max(0, (dx * n[0] + dy * n[1] + dz * n[2]) / Math.sqrt(d2 + 1e-4)) * Math.exp(-d2 / 1.6) * .07;
        return [r + f * .1, g + f * .3, b + f]; };

      /* ── the brick: a painted front (sheet: the colours, and what glows) on the model's box, with openings cut for the windows ── */
      const fb = sheet(BW, BH, 44), fe = sheet(SD, BH, 44);
      for (const [S, w] of [[fb, BW], [fe, SD]]){
        S.R(0, 0, w, BH, '#1a0915'); bricks(S, w, BH, S === fb ? 5 : 9, '255,140,190', '0,0,0');      /* darker than it was (#2a0e20): the owner found this side washed out */
        for (const yn of NY){ S.W(S.g, 0, yn - .75, w, .75, 'rgba(255,40,150,.26)', 'rgba(255,40,150,0)', true); S.W(S.g, 0, yn, w, .4, 'rgba(255,40,150,0)', 'rgba(255,40,150,.14)', true);
          S.W(S.ge, 0, yn - .75, w, .75, 'rgba(255,30,140,.2)', 'rgba(255,30,140,0)', true); S.W(S.ge, 0, yn, w, .4, 'rgba(255,30,140,0)', 'rgba(255,30,140,.1)', true);
          S.R(0, yn - .08, w, .16, '#24101f', ''); }      /* (each tube's light kept within the floor it lights: it used to reach three metres down at full strength, and the whole wall was pale pink) */
        S.W(S.g, 0, BH - .9, w, .9, 'rgba(0,0,0,0)', 'rgba(0,0,0,.35)'); }      /* the parapet, out of the neon's reach, darker */
      const lintel = (S, cx, y) => { S.R(cx - WW / 2 - .1, y, WW + .2, .22, '#241019'); for (let x = cx - WW / 2 - .1; x < cx + WW / 2 + .1; x += .075) S.R(x, y, .012, .22, 'rgba(0,0,0,.45)'); };      /* a soldier course over each window */
      for (let k = 0; k < nF; k++){ const y0 = GF + k * FH + SILL;
        for (let i = 0; i < nB; i++){ lintel(fb, bayC(i), y0 + WH); fb.hole(bayC(i) - WW / 2, y0, WW, WH); }
        for (const s of [SD * .3, SD * .72]){ lintel(fe, s, y0 + WH); fe.hole(s - WW / 2, y0, WW, WH); } }
      fb.spot(fb.g, shopC, signY, 2.2, 'rgba(40,100,255,.2)'); fb.spot(fb.ge, shopC, signY, 2, 'rgba(40,100,255,.14)');      /* the blue of its sign on the brick round it, kept close */
      { const lc = L.car || { z:8, len:4.3 }, la = lc.z + lc.len / 2 + .4 - zA;      /* the street lamp across the pavement (below): its warmth on the brick */
        if (la > -2 && la < BW + 2){ fb.spot(fb.g, la, 5.6, 4.2, 'rgba(255,150,70,.15)'); fb.spot(fb.ge, la, 5.6, 4, 'rgba(255,140,60,.09)'); } }
      fb.hole(SHOP[0], 0, SHOP[1] - SHOP[0], GH + .12); fb.hole(DOOR[0], 0, DOOR[1] - DOOR[0], 2.62);
      fe.R(0, 0, SD, GF, '#130810', '');
      boxAt(SD, BH, BW, x0 + SD / 2, BH / 2, zA + BW / 2, [plain, fb.mat({ alphaTest:.5 }), roofM, roofM, fe.mat({ alphaTest:.5 }), plain]);
      for (const yn of NY){ tube(V(x0 - .14, yn, zA + .1), V(x0 - .14, yn, zA + BW + .14), PINK, 2.0, .055); tube(V(x0 - .14, yn, zA + BW + .14), V(x0 + SD - .1, yn, zA + BW + .14), PINK, 2.0, .055); }      /* (thinner and dimmer: 7 cm at 2.7) */

      /* ── what is built on the front: reveals, sills and frames of the windows, the shop's piers, stall riser and frames, the
         cornice. One mesh, its colours and its baked light per corner (trimM) ── */
      const FT = bag(), stone = [.1, .075, .11], brickR = [.085, .035, .06], frameC = [.035, .025, .04], WIN = { aO:[], aU:[], aR:[], aK:[], aWin:[] }, RG = bag();
      /* the windows' rooms: [kind, cover, how far drawn]. kind: 0 warm, 1 cool, 2 pink, 3 dim (only the hall's light), 4 dark, 5 a television.
         cover: 0 none, 1 vertical blinds, 2 curtains, 3 a roller blind, 4 venetian blinds. Floor by floor from the shop up, bay by bay from the far end */
      const ROOMS = [[[5, 0, 0], [0, 1, .55], [4, 2, .5], [1, 2, .35]], [[0, 3, .4], [3, 4, .45], [2, 1, .4], [4, 0, 0]], [[1, 2, .4], [0, 3, .3], [4, 2, .6], [3, 0, 0]]];
      const ENDR = [[[4, 2, .5], [0, 2, .45]], [[3, 0, 0], [1, 3, .3]], [[0, 4, .4], [4, 0, 0]]];
      const opening = (W, cx, fl, room, seed) => { const s0 = cx - WW / 2, s1 = cx + WW / 2, y0 = fl + SILL, y1 = y0 + WH, Q = W.P, U = W.U, I = W.I, nU = U, nD = [-U[0], 0, -U[2]];
        quadTo(FT, Q(s0, y0, 0), Q(s0, y0, DEEP), Q(s0, y1, DEEP), Q(s0, y1, 0), nU, brickR, bake);      /* the reveals: the two sides and the head */
        quadTo(FT, Q(s1, y0, 0), Q(s1, y0, DEEP), Q(s1, y1, DEEP), Q(s1, y1, 0), nD, brickR, bake);
        quadTo(FT, Q(s0, y1, 0), Q(s1, y1, 0), Q(s1, y1, DEEP), Q(s0, y1, DEEP), [0, -1, 0], brickR, bake);
        boxL(FT, W, s0 - .1, s1 + .1, y0 - .07, y0, -.07, DEEP, stone, bake);      /* the sill, standing a little proud of the wall */
        const fw = .055, fz0 = GW - .035, fz1 = GW + .03, ty = y0 + WH * .68;
        boxL(FT, W, s0, s0 + fw, y0, y1, fz0, fz1, frameC, bake); boxL(FT, W, s1 - fw, s1, y0, y1, fz0, fz1, frameC, bake);
        boxL(FT, W, s0, s1, y1 - fw, y1, fz0, fz1, frameC, bake); boxL(FT, W, s0, s1, y0, y0 + fw, fz0, fz1, frameC, bake);
        boxL(FT, W, cx - .022, cx + .022, y0, y1, fz0 - .01, fz1, frameC, bake); boxL(FT, W, s0, s1, ty - .022, ty + .022, fz0 - .01, fz1, frameC, bake);      /* a mullion and a transom */
        /* the glass, and the room behind it (ROOM_F): its origin (the window's middle, at the floor, on the glass), its size (to the
           left and right of the window's middle, how deep, how high), and what it is */
        const r = rnd(seed), uL = BAY * (.45 + r() * .55), uR = BAY * (.45 + r() * .55), rd = 3.1 + r() * 1.1, rh = FH - .3;
        const o = Q(cx, fl, GW), at = [[s0, y0], [s1, y0], [s1, y1], [s0, y1]];
        quadTo(RG, Q(s0, y0, GW), Q(s1, y0, GW), Q(s1, y1, GW), Q(s0, y1, GW), [-I[0], 0, -I[2]], [0, 0, 0], null);
        for (let i = 0; i < 6; i++){ WIN.aO.push(...o); WIN.aU.push(...U); WIN.aR.push(uL, uR, rd, rh); WIN.aK.push(r(), room[0], room[1], room[2]); WIN.aWin.push(WW / 2, SILL, WH); } };
      for (let k = 0; k < nF; k++){ const fl = GF + k * FH, rk = ROOMS[k % ROOMS.length], ek = ENDR[k % ENDR.length];
        for (let i = 0; i < nB; i++) opening(FRONT, bayC(i), fl, rk[i % rk.length], 31 + k * 7 + i);
        [SD * .3, SD * .72].forEach((s, i) => opening(END, s, fl, ek[i], 71 + k * 7 + i)); }
      /* the cornice: a dark band standing out along the top, front and end */
      boxTo(FT, [x0 - .16, BH - .34, zA - .02], [x0, BH, zA + BW + .16], [.04, .028, .045], bake); boxTo(FT, [x0 - .16, BH - .34, zA + BW], [x0 + SD, BH, zA + BW + .16], [.04, .028, .045], bake);
      boxTo(FT, [x0 - .1, BH - .42, zA - .02], [x0, BH - .34, zA + BW + .1], [.02, .014, .022], bake);
      /* the ground floor: a pier at each end, the shop's window (a stall riser under it, a frame, mullions under the upstairs piers, a
         transom), the door (recessed, glazed), the reveals of both */
      const piers = [[0, PIER], [BW - PIER, BW]], pierC = [.075, .05, .085];
      for (const [a, b] of piers) boxL(FT, FRONT, a, b, 0, GF - .1, -.09, 0, pierC, bake, 'xYZz');
      boxL(FT, FRONT, piers[0][0] - .04, piers[0][1] + .04, GF - .1, GF - .02, -.12, 0, stone, bake); boxL(FT, FRONT, piers[1][0] - .04, piers[1][1] + .04, GF - .1, GF - .02, -.12, 0, stone, bake);      /* their capitals */
      { const Q = FRONT.P, [s0, s1] = SHOP, top = GH + .12;
        quadTo(FT, Q(s0, 0, 0), Q(s0, 0, GLW), Q(s0, top, GLW), Q(s0, top, 0), [0, 0, 1], brickR, bake); quadTo(FT, Q(s1, 0, 0), Q(s1, 0, GLW), Q(s1, top, GLW), Q(s1, top, 0), [0, 0, -1], brickR, bake);
        quadTo(FT, Q(s0, top, 0), Q(s1, top, 0), Q(s1, top, GLW), Q(s0, top, GLW), [0, -1, 0], brickR, bake);
        boxL(FT, FRONT, s0, s1, 0, RISE, .03, GLW + .02, [.03, .018, .035], bake);                  /* the stall riser */
        boxL(FT, FRONT, s0 - .03, s1 + .03, RISE, RISE + .05, -.04, GLW + .02, stone, bake);           /* and its sill */
        const fz0 = GLW - .05, fz1 = GLW + .03;
        boxL(FT, FRONT, s0, s1, GH, top, fz0, fz1, frameC, bake); boxL(FT, FRONT, s0, s0 + .07, RISE, GH, fz0, fz1, frameC, bake); boxL(FT, FRONT, s1 - .07, s1, RISE, GH, fz0, fz1, frameC, bake);
        boxL(FT, FRONT, s0, s1, 2.36, 2.41, fz0, fz1, frameC, bake);                                     /* the transom */
        for (let i = 1; i < nB - 1; i++){ const m = PIER + BAY * (i + 1); boxL(FT, FRONT, m - .04, m + .04, RISE, GH, fz0, fz1, frameC, bake); } }      /* mullions, under the upstairs piers */
      { const Q = FRONT.P, [s0, s1] = DOOR, top = 2.62, dz = GLW + .1;
        quadTo(FT, Q(s0, 0, 0), Q(s0, 0, dz), Q(s0, top, dz), Q(s0, top, 0), [0, 0, 1], brickR, bake); quadTo(FT, Q(s1, 0, 0), Q(s1, 0, dz), Q(s1, top, dz), Q(s1, top, 0), [0, 0, -1], brickR, bake);
        quadTo(FT, Q(s0, top, 0), Q(s1, top, 0), Q(s1, top, dz), Q(s0, top, dz), [0, -1, 0], brickR, bake);
        boxL(FT, FRONT, s0, s1, 2.42, top, dz - .05, dz + .02, frameC, bake);                        /* the door's frame and the door: its stiles, a kick plate, a bar */
        boxL(FT, FRONT, s0, s0 + .1, 0, 2.42, dz - .05, dz + .02, frameC, bake); boxL(FT, FRONT, s1 - .1, s1, 0, 2.42, dz - .05, dz + .02, frameC, bake);
        boxL(FT, FRONT, s0, s1, 0, .32, dz - .05, dz + .02, frameC, bake); boxL(FT, FRONT, s0 + .16, s1 - .16, 1.02, 1.06, dz - .09, dz - .05, [.12, .1, .13], bake); }
      const trimM = std({ roughness:.8, side:T.DoubleSide }); trimM.userData.envK = [.08, .08];
      trimM.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aC; attribute vec3 aE; varying vec3 vTC; varying vec3 vTE;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vTC = aC; vTE = aE;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vTC; varying vec3 vTE;').replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb *= vTC;')
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += vTE;'); };
      trimM.customProgramCacheKey = () => 'sy-trim';
      mesh(FT, trimM);

      /* ── the rooms behind the upstairs windows: interior mapping (ROOM_F). One mesh for every window; the television's light is a
         uniform (flick.tv: changed at the foot of this scene) ── */
      const roomU = { uTV:{ value:new T.Color(.3, .4, .8) }, uTVp:{ value:new T.Vector3(0, 0, 1) }, uLamp:{ value:V(0, 7, 10) }, uLo:{ value:new T.Color(1, .2, .62) }, uHi:{ value:new T.Color(.045, .02, .13) }, uNeon:{ value:new T.Color(1, .03, .4) }, uK:{ value:1 } };
      flick.tv = roomU.uTV; flick.tvp = roomU.uTVp; SHOPX.lamp = roomU.uLamp;
      mesh(RG, keep(new T.ShaderMaterial({ uniforms:roomU, vertexShader:ROOM_V, fragmentShader:ROOM_F, fog:false, userData:{ dyn:true } })), { aO:[WIN.aO, 3], aU:[WIN.aU, 3], aR:[WIN.aR, 4], aK:[WIN.aK, 4], aWin:[WIN.aWin, 3] });

      /* ── the shop inside: a real room behind the glass, s along the front (from the far end), w back from it ── */
      const RD = Math.min(5.2, SD - .25), CH = 3.0, rs0 = .25, rs1 = BW - .25, w0 = GLW + .02, Q = FRONT.P;
      const IN = bag(), CV = bag(), SP = bag();      /* plain (colours), tapes face out (covers), tapes spine out (spines) */
      const wallIn = [.1, .08, .13], dark = [.04, .03, .05], self = k => [k, 0, 0];
      quadTo(IN, Q(rs0, 0, w0), Q(rs1, 0, w0), Q(rs1, 0, RD), Q(rs0, 0, RD), [0, 1, 0], [.11, .09, .13], [0, 1, 0]);      /* the floor (checked: aE.y) */
      quadTo(IN, Q(rs0, CH, w0), Q(rs1, CH, w0), Q(rs1, CH, RD), Q(rs0, CH, RD), [0, -1, 0], [.045, .038, .055], null);       /* the ceiling */
      quadTo(IN, Q(rs0, 0, RD), Q(rs1, 0, RD), Q(rs1, CH, RD), Q(rs0, CH, RD), [-1, 0, 0], wallIn, null);                  /* the back wall, and the far and near ends */
      quadTo(IN, Q(rs0, 0, w0), Q(rs0, 0, RD), Q(rs0, CH, RD), Q(rs0, CH, w0), [0, 0, 1], wallIn, null);
      quadTo(IN, Q(rs1, 0, w0), Q(rs1, 0, RD), Q(rs1, CH, RD), Q(rs1, CH, w0), [0, 0, -1], wallIn, null);
      /* shelves of tapes along a wall: its face (covers, facing out) and real shelf edges, uprights, a plinth and a top */
      const shelfRun = (a0, a1, along, at, n, top) => {      /* along: 's' (the back wall: a0..a1 along the front, at = its depth) or 'w' (the far end wall: a0..a1 deep, at = s) */
        const L4 = along === 's' ? (a, y, d) => Q(a, y, at - d) : (a, y, d) => Q(at + d, y, a), nrm = along === 's' ? [-1, 0, 0] : [0, 0, 1];
        const face = (a, y) => L4(a, y, .36);
        quadTo(CV, face(a0, .12), face(a1, .12), face(a1, top), face(a0, top), nrm, [1, 1, 1], null, along === 's' ? [[a0, .12], [a1, .12], [a1, top], [a0, top]] : [[a0, .12], [a1, .12], [a1, top], [a0, top]]);
        const bx = (a, b, y0, y1, d0, d1, col, em) => { const p = L4(a, y0, d0), q = L4(b, y1, d1); boxTo(IN, [Math.min(p[0], q[0]), y0, Math.min(p[2], q[2])], [Math.max(p[0], q[0]), y1, Math.max(p[2], q[2])], col, em); };
        for (let y = .12 + .36; y < top - .05; y += .36) bx(a0, a1, y - .015, y + .015, .36, .4, [.16, .13, .18]);      /* shelf edges */
        bx(a0, a1, 0, .12, .34, .4, dark); bx(a0, a1, top, top + .05, 0, .42, dark);
        for (let a = a0; a <= a1 + .01; a += (a1 - a0) / Math.max(1, Math.round((a1 - a0) / 1.0))) bx(a - .02, a + .02, 0, top, .36, .42, dark); };
      shelfRun(rs0 + .1, rs1 - .1, 's', RD, 6, 2.28);
      shelfRun(.55, RD - .45, 'w', rs0, 6, 2.28);
      /* lit boards over the back shelves, a colour each */
      { const BC = [[.28, .025, .13], [.02, .16, .25], [.26, .16, .02], [.12, .045, .28], [.28, .08, .02]], nb = Math.max(3, Math.round((rs1 - rs0 - .4) / 1.4)), bw = (rs1 - rs0 - .4) / nb;
        for (let i = 0; i < nb; i++){ const a = rs0 + .2 + i * bw + .08, b = a + bw - .16, p = Q(a, 2.42, RD - .06), q = Q(b, 2.8, RD - .02); boxTo(IN, [Math.min(p[0], q[0]), 2.42, Math.min(p[2], q[2])], [Math.max(p[0], q[0]), 2.8, Math.max(p[2], q[2])], BC[i % BC.length], self(1)); } }
      /* racks of tapes running back from the window, one behind each pane of the shop's window: spines along their sides, covers on
         their ends, a lit card on top */
      for (let i = 1; i < nB; i++){ const c = bayC(i) + (i === nB - 1 ? -.2 : 0), a = c - .27, b = c + .27, r0 = 1.35, r1 = RD - 1.2, top = 1.5;
        const p = Q(a, 0, r0), q = Q(b, top, r1);
        boxTo(SP, [Math.min(p[0], q[0]), .1, Math.min(p[2], q[2])], [Math.max(p[0], q[0]), top - .02, Math.max(p[2], q[2])], [1, 1, 1], null, 'Zz');
        boxTo(CV, [Math.min(p[0], q[0]), .1, Math.min(p[2], q[2])], [Math.max(p[0], q[0]), top - .02, Math.max(p[2], q[2])], [.85, .85, .85], null, 'Xx');
        boxTo(IN, [Math.min(p[0], q[0]) - .02, 0, Math.min(p[2], q[2]) - .02], [Math.max(p[0], q[0]) + .02, .1, Math.max(p[2], q[2]) + .02], dark);
        boxTo(IN, [Math.min(p[0], q[0]) - .02, top - .02, Math.min(p[2], q[2]) - .02], [Math.max(p[0], q[0]) + .02, top + .03, Math.max(p[2], q[2]) + .02], dark);
        for (let y = .1 + .35; y < top - .1; y += .35) boxTo(IN, [Math.min(p[0], q[0]) - .03, y - .012, Math.min(p[2], q[2])], [Math.max(p[0], q[0]) + .03, y + .012, Math.max(p[2], q[2])], [.14, .11, .16], null, 'YZz');
        const cc = Q(c, 0, r0 + .3); boxTo(IN, [cc[0] - .02, top + .03, cc[2] - .25], [cc[0] + .02, top + .13, cc[2] + .25], [[.2, .02, .1], [.015, .12, .18], [.18, .11, .015]][i % 3], self(1)); }
      /* the counter, by the door: a dark front, a lighter top, a till; the strip lights hanging from the ceiling */
      { const p = Q(.95, 0, 1.55), q = Q(2.25, 1.0, 2.15); boxTo(IN, [Math.min(p[0], q[0]), 0, Math.min(p[2], q[2])], [Math.max(p[0], q[0]), 1.0, Math.max(p[2], q[2])], [.07, .04, .09]);
        boxTo(IN, [Math.min(p[0], q[0]) - .03, 1.0, Math.min(p[2], q[2]) - .03], [Math.max(p[0], q[0]) + .03, 1.05, Math.max(p[2], q[2]) + .03], [.2, .15, .2]);
        const t = Q(1.5, 1.05, 1.85); boxTo(IN, [t[0] - .18, 1.05, t[2] - .2], [t[0] + .18, 1.3, t[2] + .2], [.05, .045, .06]); }
      const LITES = [];
      for (const w of [1.25, 3.1]){ const p = Q(rs0 + .5, 2.72, w - .07), q = Q(rs1 - .5, 2.78, w + .07); boxTo(IN, [Math.min(p[0], q[0]), 2.72, Math.min(p[2], q[2])], [Math.max(p[0], q[0]), 2.78, Math.max(p[2], q[2])], [.2, .14, .26], self(1));
        for (const s of [.2, .5, .8]){ const z = Q(rs0 + (rs1 - rs0) * s, 2.66, w); LITES.push(V(z[0], z[1], z[2])); } }
      /* two film posters on easels, facing the street from just inside the window */
      const PO = bag();
      [[SHOP[0] + .75, 0], [SHOP[1] - .75, .5]].forEach(([s, v]) => { const a = Q(s - .34, .62, .55), b = Q(s + .34, .62, .55), c = Q(s + .34, 1.6, .55), d = Q(s - .34, 1.6, .55);
        quadTo(PO, a, b, c, d, [-1, 0, 0], [1, 1, 1], null, [[v, 0], [v + .5, 0], [v + .5, 1], [v, 1]]); const e = Q(s, 0, .62); boxTo(IN, [e[0] - .02, 0, e[2] - .02], [e[0] + .02, .7, e[2] + .02], dark); });
      const shopU = (tx, tile) => ({ uL:{ value:LITES }, uLC:{ value:new T.Color(1, .78, 1).multiplyScalar(.95) }, uAmb:{ value:new T.Color(.05, .035, .07) }, uK:{ value:1 }, uTile:{ value:new T.Vector2(tile || 1, tile || 1) }, tMap:{ value:tx } });
      const shopM = (tx, tile) => keep(new T.ShaderMaterial({ uniforms:shopU(tx, tile), vertexShader:SHOP_V, fragmentShader:SHOP_F, defines:Object.assign({ NL:LITES.length }, tx ? { TEX:1 } : {}), fog:false }));
      /* the tapes: covers facing out (a picture 1.2 m across and four shelves high), and spines; a poster pair */
      const tapes = (face) => { const K = 400, w = 1.2, h = 1.44, c = canvas(Math.round(w * K), Math.round(h * K)), x = c.getContext('2d'), r = rnd(face ? 13 : 17);
        const COL = ['#7a1f4a', '#1f4f6e', '#8a6a1c', '#3c2470', '#8c2c22', '#1a1a2a', '#245a4c', '#5a2a6e', '#a43a6a', '#2a6a9a', '#6a1428', '#2c2c44'];
        x.fillStyle = '#120e18'; x.fillRect(0, 0, c.width, c.height);
        for (let row = 0; row < 4; row++){ const y1 = c.height - row * .36 * K, base = y1 - .02 * K;
          if (face){ for (let px = .03 * K; px < c.width - .14 * K;){ const cw = .13 * K, ch = .19 * K; if (r() < .9){ const c0 = COL[(r() * COL.length) | 0], c1 = COL[(r() * COL.length) | 0];
                x.fillStyle = c0; x.fillRect(px, base - ch, cw, ch); x.fillStyle = c1; x.fillRect(px + cw * .1, base - ch * (.35 + r() * .4), cw * .8, ch * (.12 + r() * .2));
                if (r() < .5){ x.fillStyle = 'rgba(255,230,240,.28)'; x.fillRect(px + cw * .15, base - ch * .88, cw * .7, ch * .07); } }
              px += cw + .02 * K; } }
          else for (let px = .01 * K; px < c.width - .03 * K;){ const sw = (.022 + r() * .012) * K, sh = (.19 + r() * .02) * K; if (r() < .93){ x.fillStyle = COL[(r() * COL.length) | 0]; x.fillRect(px, base - sh, sw - 1, sh);
                x.fillStyle = 'rgba(255,230,240,' + (.1 + r() * .2).toFixed(2) + ')'; x.fillRect(px + 1, base - sh * (.6 + r() * .2), sw - 3, sh * .08); } px += sw; }
          x.fillStyle = '#2a2232'; x.fillRect(0, y1 - .02 * K, c.width, .02 * K); }
        const t = tex(c); t.wrapS = t.wrapT = T.RepeatWrapping; return t; };
      const poster = () => { const c = canvas(256, 192), x = c.getContext('2d');
        let g = x.createLinearGradient(0, 0, 0, 192); g.addColorStop(0, '#1a0a3a'); g.addColorStop(.62, '#9a2a6a'); g.addColorStop(.63, '#140a20'); g.addColorStop(1, '#2a0a2a'); x.fillStyle = g; x.fillRect(0, 0, 128, 192);
        x.fillStyle = '#e0a040'; x.beginPath(); x.arc(64, 118, 30, Math.PI, 0); x.fill(); x.strokeStyle = '#ff4fa0'; x.lineWidth = 2; for (let i = 0; i < 6; i++){ x.beginPath(); x.moveTo(0, 122 + i * 12); x.lineTo(128, 122 + i * 12); x.stroke(); }
        g = x.createLinearGradient(128, 0, 256, 192); g.addColorStop(0, '#062a3a'); g.addColorStop(1, '#3a0a2a'); x.fillStyle = g; x.fillRect(128, 0, 128, 192);
        x.fillStyle = '#20e0ff'; x.globalAlpha = .7; x.beginPath(); x.moveTo(192, 40); x.lineTo(226, 130); x.lineTo(158, 130); x.closePath(); x.fill(); x.globalAlpha = 1;
        x.fillStyle = 'rgba(255,255,255,.25)'; x.fillRect(140, 150, 104, 6); x.fillRect(10, 20, 108, 8); return tex(c); };
      mesh(IN, shopM(null)); mesh(CV, shopM(tapes(true), 1.2)).material.uniforms.uTile.value.set(1.2, 1.44); mesh(SP, shopM(tapes(false), 1.2)).material.uniforms.uTile.value.set(1.2, 1.44);
      mesh(PO, shopM(poster(), 1));
      /* ── the glass of the shop's window and of its door: what it gives back (GLASS_F), over what is behind it ── */
      { const gl = { uN:{ value:V(-1, 0, 0) }, uLo:{ value:new T.Color(1, .2, .62) }, uHi:{ value:new T.Color(.045, .02, .13) }, uCin:{ value:rings.length ? V(rings[0].c[0], rings[0].c[1], rings[0].c[2]) : V(x0 - 2, 3.5, zA - 8) }, uCinC:{ value:new T.Color(1, .05, .5) }, uK:{ value:1 } };
        const GG = bag(); for (const [a, b, y0, y1, w] of [[SHOP[0], SHOP[1], RISE + .05, GH, GLW], [DOOR[0] + .1, DOOR[1] - .1, .32, 2.42, GLW + .085]]) quadTo(GG, Q(a, y0, w), Q(b, y0, w), Q(b, y1, w), Q(a, y1, w), [-1, 0, 0], [0, 0, 0], null);
        const m = mesh(GG, keep(new T.ShaderMaterial({ uniforms:gl, vertexShader:GLASS_V, fragmentShader:GLASS_F, transparent:true, depthWrite:false, fog:false, blending:T.CustomBlending, blendSrc:T.OneFactor, blendDst:T.OneMinusSrcAlphaFactor })));
        m.renderOrder = 1.4; }
      /* its name in blue script over the window (our wording), centred on it; OPEN in red, hung inside the glass */
      /* its name in blue neon over the window (our wording), centred on it. Round 2, the owner: "the Video text could be made larger and
         bolder ... Same as the cinema sign, the Video sign should look like actual neon with the tubes running around the outline
         instead of the entire text glowing". Each word is drawn on a canvas, eaten back from its edge by a few centimetres, and its
         outlines traced (marching squares), thinned out and smoothed; a tube is bent along each (tubeAlong), all in one mesh */
      if (SIGN_FONT){
        const contours = (A, w, h, th) => { const v = (x, y) => x < 0 || y < 0 || x >= w || y >= h ? 0 : A[y * w + x], pt = new Map(), adj = new Map();
          const ep = (x, y, hz) => { const k = ((y + 1) * (w + 2) + (x + 1)) * 2 + hz; if (!pt.has(k)){ const a = v(x, y), b = hz ? v(x, y + 1) : v(x + 1, y), t = (th - a) / (b - a); pt.set(k, hz ? [x, y + t] : [x + t, y]); } return k; };
          const link = (p, q) => { if (!adj.has(p)) adj.set(p, []); if (!adj.has(q)) adj.set(q, []); adj.get(p).push(q); adj.get(q).push(p); };
          for (let y = -1; y < h; y++) for (let x = -1; x < w; x++){ const i = (v(x, y) >= th) | (v(x + 1, y) >= th) << 1 | (v(x + 1, y + 1) >= th) << 2 | (v(x, y + 1) >= th) << 3;
            if (!i || i === 15) continue;
            const Tq = () => ep(x, y, 0), Rq = () => ep(x + 1, y, 1), Bq = () => ep(x, y + 1, 0), Lq = () => ep(x, y, 1);
            if (i === 1 || i === 14) link(Lq(), Tq()); else if (i === 2 || i === 13) link(Tq(), Rq()); else if (i === 3 || i === 12) link(Lq(), Rq());
            else if (i === 4 || i === 11) link(Rq(), Bq()); else if (i === 6 || i === 9) link(Tq(), Bq()); else if (i === 7 || i === 8) link(Lq(), Bq());
            else if (i === 5){ link(Lq(), Tq()); link(Rq(), Bq()); } else { link(Tq(), Rq()); link(Lq(), Bq()); } }
          const seen = new Set(), out = [];
          for (const k0 of adj.keys()){ if (seen.has(k0)) continue; const L2 = []; let prev = -1, k = k0;
            while (k != null && !seen.has(k)){ seen.add(k); L2.push(pt.get(k)); const n = adj.get(k), nx = n[0] !== prev ? n[0] : n[1]; prev = k; k = nx; }
            if (L2.length > 12) out.push(L2); }
          return out; };
        const simplify = (P, e) => { const keep = new Uint8Array(P.length); keep[0] = keep[P.length - 1] = 1; const st = [[0, P.length - 1]];
          while (st.length){ const [a, b] = st.pop(); let md = 0, mi = -1; const [ax, ay] = P[a], [bx, by] = P[b], dx = bx - ax, dy = by - ay, l = Math.hypot(dx, dy) || 1;
            for (let i = a + 1; i < b; i++){ const d = dx || dy ? Math.abs((P[i][0] - ax) * dy - (P[i][1] - ay) * dx) / l : Math.hypot(P[i][0] - ax, P[i][1] - ay); if (d > md){ md = d; mi = i; } }      /* (a closed loop starts and ends at one point: there, the distance from it) */
            if (md > e){ keep[mi] = 1; st.push([a, mi], [mi, b]); } }
          return P.filter((_, i) => keep[i]); };
        const chaikin = P => { const o = []; for (let i = 0; i < P.length; i++){ const p = P[i], q = P[(i + 1) % P.length]; o.push([.75 * p[0] + .25 * q[0], .75 * p[1] + .25 * q[1]], [.25 * p[0] + .75 * q[0], .25 * p[1] + .75 * q[1]]); } return o; };
        const PX = 220, word = (t, size, cx, cy, bold) => { const fs = size * PX, m = canvas(8, 8).getContext('2d'); m.font = fs + 'px ' + SIGN_FONT;      /* bold: how much thicker each stroke is drawn (the brush script's hairlines are a few centimetres: a tube's loop needs room) */
          const w = Math.ceil(m.measureText(t).width + fs * .8), h = Math.ceil(fs * 1.7), c = canvas(w, h), x = c.getContext('2d');
          x.font = fs + 'px ' + SIGN_FONT; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = x.strokeStyle = '#fff'; x.lineJoin = x.lineCap = 'round'; x.lineWidth = 2 * bold * PX; x.fillText(t, w / 2, h / 2); x.strokeText(t, w / 2, h / 2);
          const im = x.getImageData(0, 0, w, h).data, A = new Uint8Array(w * h); for (let i = 0; i < w * h; i++) A[i] = im[i * 4 + 3];
          return contours(A, w, h, 128).map(L2 => { let P = simplify(L2.concat([L2[0]]), 1.1); P.pop(); P = chaikin(P); return P.map(([px, py]) => [cx + (px - w / 2) / PX, cy + (h / 2 - py) / PX]); })
            .filter(P => P.reduce((s, p, i) => s + Math.hypot(p[0] - P[(i + 1) % P.length][0], p[1] - P[(i + 1) % P.length][1]), 0) > .3); };
        const pos = [], idx = [];
        const add = (loops, r) => { for (const L2 of loops){ const g = tubeAlong(L2.map(([u, v]) => V(x0 - .1, signY + v, zA + shopC + u)), r, true), p = g.getAttribute('position').array, base = pos.length / 3;
          for (const q of p) pos.push(q); for (const i of g.index.array) idx.push(base + i); g.dispose(); } };
        add(word('Video', 1.45, -.15, .02, .018), .024); add(word('rental', .86, 1.35, -.52, .003), .012);
        const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeBoundingSphere();
        scene.add(new T.Mesh(g, keep(new T.MeshBasicMaterial({ color:new T.Color(.05, .32, 2.4), fog:false })))); }      /* (the blue of the old sign, held to its own colour: see TUBE) */
      else faceSt(sign(Math.min(5.4, SHOP[1] - SHOP[0]), 1.7, [{ t:'Video', size:.98, y:.14, x:-.3, font:SCRIPT, style:'italic 700', fill:true }, { t:'rental', size:.44, y:-.5, x:1.15, font:SCRIPT, style:'italic 700', fill:true }], { color:'#1f72ff', k:1.25 })).position.set(x0 - .2, signY, zA + shopC);
      flick.open = faceSt(sign(1.0, .86, [{ t:'OPEN', size:.32, y:.15, lw:.09 }, { t:'late', size:.27, y:-.2, lw:.09 }], { color:'#ff4058', k:2.0 })); flick.open.position.set(x0 + GLW + .12, 2.05, zA + SHOP[0] + .62);
      /* its light on the pavement: lavender, smaller and fainter than it was, and one real light, low (it reaches the car's flank) */
      pool(x0 - 1.9, .012, zA + shopC, 4.2, (SHOP[1] - SHOP[0]) * 1.05, [.62, .55, 1], .22); lightAt('#b8a6ff', 11, V(x0 - 1.2, 1.4, zA + shopC), 10);
      /* a plain dark block beyond it, towards us: only there to close the right-hand edge of a wide screen */
      { const nb = sheet(16, 7.5, 24); nb.R(0, 0, 16, 7.5, '#160f26'); for (let i = 0; i < 5; i++) for (const y of [1.2, 4.3]){ const on = (i * 3 + y) % 7 < 2; nb.R(1 + i * 3.1, y, 1.5, 2, on ? '#3a2a30' : '#0b0814', on ? '#20140e' : ''); }
        boxAt(SD, 7.5, 16, x0 + SD / 2 + .6, 3.75, zA + BW + 8.4, [plain, nb.mat(), roofM, roofM, plain, plain]); tube(V(x0 + .46, 7.2, zA + BW + .5), V(x0 + .46, 7.2, zA + BW + 16.3), BLUE, 1.8, .05); }
    }

    /* ── the pavements are the model's (run on past its edges). The left-hand one is an L: a strip along the street, an arm along
       the waterfront road. Inside the L, where we stand, a plaza (the owner: "a wet, reflective concrete plaza ... some subtle
       tiling and bollards ... a simple bench"): the mirror's own shader paves it in slabs (STREET's uPlaza), so it stays the wet
       mirror the road is; low lights stand along its two kerbs; one bench faces the bay, where the sun lies on the slabs.
       Past the model's left-hand end, behind a low wall of the same concrete: a park, for a wide screen (the owner: "really just
       there to fill the space on widescreen monitors"). ── */
    const leftW = (L.walks || []).filter(w => w.loop.every(p => p[0] < 0)), mcam = (L.cam && L.cam.pos) || [-8.6, 3.7, 28];
    const walkX = Math.min(...leftW.map(w => Math.max(...w.loop.map(p => p[0]))), -3.4);      // the left-hand pavement's kerb
    const parkX = Math.min(...leftW.flatMap(w => w.loop.map(p => p[0])), GR.x0, mcam[0] - 4.5);      // the park's edge: the model's left-hand end (and never under where we stand)
    const zTop = w => Math.max(...w.loop.map(p => p[1])), xLow = w => Math.min(...w.loop.map(p => p[0]));
    const stripW = leftW.length ? leftW.reduce((a, w) => zTop(w) > zTop(a) ? w : a) : null, armW = leftW.length ? leftW.reduce((a, w) => xLow(w) < xLow(a) ? w : a) : null;
    const plX = stripW ? Math.min(...stripW.loop.filter(p => p[1] > zTop(stripW) - .05).map(p => p[0])) : walkX - 1.5;      // the plaza's two kerbs: the strip's inner edge,
    const parkZ = armW && (armW !== stripW || armW.loop.length > 4) ? Math.max(...armW.loop.filter(p => p[0] < xLow(armW) + .05).map(p => p[1])) : GR.z0 + 6;      // and the arm's near edge
    const TILE = 1.2;                                                                        // a slab, in metres
    /* (2026-11-29: the park is gone, the plaza runs on over where it was. The owner: "the park on the far left, it also looks a bit
       underbaked ... you could honestly just extend the plaza a bit more". Its palms stand in planters now, the low lights carry on
       along the waterfront kerb, a second bench; and past the owner's own screen's view the sides fade out, look.sideA) */
    look.sideA = 2.85;
    if (sea.material.uniforms && sea.material.uniforms.uPlaza){ const u = sea.material.uniforms; u.uPlaza.value.set(parkX - 130, parkZ, plX, 400); u.uPave.value.set('#3a2a48'); u.uTile.value = TILE; }
    { /* low lights along the plaza's two kerbs, half a slab in, every second slab: a dark post, a band of warm light under its cap */
      const post = keep(new T.LatheGeometry([[0, 0], [.085, 0], [.085, .76], [.066, .76], [.066, .83], [.095, .83], [.095, .9], [0, .9]].map(q => new T.Vector2(q[0], q[1])), 16));
      const band = keep(new T.CylinderGeometry(.07, .07, .062, 16, 1, true)); band.translate(0, .795, 0);
      const at = [], bx = plX - TILE / 2, bz = parkZ + TILE / 2;
      for (let x = bx; x > parkX - 46; x -= TILE * 2) at.push([x, bz]);
      for (let z = bz + TILE * 2; z < mcam[2] - 1; z += TILE * 2) at.push([bx, z]);
      const a = new T.InstancedMesh(post, std({ color:'#1b1424', roughness:.4, metalness:.7 }), at.length), b = new T.InstancedMesh(band, keep(new T.MeshBasicMaterial({ color:new T.Color(1.3, .62, .28), fog:false })), at.length);      /* (dimmer: their lights were bright dots in the wet plaza) */
      at.forEach((q, i) => { _m.makeTranslation(q[0], 0, q[1]); a.setMatrixAt(i, _m); b.setMatrixAt(i, _m); }); a.computeBoundingSphere(); b.computeBoundingSphere(); scene.add(a, b);
      pools(at, .012, 3.6, [1, .5, .26], .1); }      /* (round 2: a faint wide glow, not a bright spot) */
    { /* the bench: slats on two iron ends, facing the bay, its back to us (x along it; its back at +z) */
      const boxes = list => { const pos = []; for (const q of list){ const g = new T.BoxGeometry(q[0], q[1], q[2]); if (q[6]) g.rotateX(q[6]); g.translate(q[3], q[4], q[5]); const n = g.toNonIndexed(); for (const v of n.attributes.position.array) pos.push(v); g.dispose(); n.dispose(); } return geo(pos); };
      const LB = 1.9, lean = .16, wood = [], iron = [];
      for (const z of [-.16, -.02, .12]) wood.push([LB, .04, .12, 0, .45, z]);                                   // the seat
      for (const y of [.62, .77]) wood.push([LB, .11, .03, 0, y, .2 + (y - .45) * lean, -lean]);                   // the back
      for (const x of [-.74, .74]){ iron.push([.05, .43, .05, x, .215, -.19], [.05, .43, .05, x, .215, .17], [.05, .05, .46, x, .405, -.01], [.05, .4, .05, x, .625, .2 + .175 * lean, -lean]); }
      const g = new T.Group(); g.add(new T.Mesh(boxes(wood), std({ color:'#2c1b26', roughness:.7 })), new T.Mesh(boxes(iron), std({ color:'#120b18', roughness:.45, metalness:.6 })));
      g.position.set(plX - Math.round(4.8 / TILE) * TILE, 0, parkZ + (Math.round(12 / TILE) + .5) * TILE); scene.add(g);
      const g2 = g.clone(); g2.position.set(parkX - Math.round(15 / TILE) * TILE, 0, parkZ + (Math.round(5 / TILE) + .5) * TILE); scene.add(g2); }
    { /* planters for the palms that stood in the park: a low square of the paving's concrete, its edge bevelled, dark earth in it */
      const conc = std({ color:'#2a2034', roughness:.85 }), earth = std({ color:'#0d0a0c', roughness:.95 });
      for (const [x, z] of [[parkX - 9, 9], [parkX - 17, 22], [parkX - 24, 3], [parkX - 35, 15], [parkX - 48, 7]]){ boxAt(2, .42, 2, x, .21, z, conc); boxAt(1.7, .03, 1.7, x, .42, z, earth); } }

    /* ── street lights: one behind the car, its arm out over the roadway (as the picture's is), one further up the street, one across
       it by the park; a row along the waterfront.
       What each lamp does besides being a lit head on a pole (streetLamp; the owner's second review, 2026-11-23, in quotes):
         · its glare: "The glow is a flat disc. Each halo in the sky reads as a round sticker, not a falloff. A real bloom is
           brightest at the head and fades smoothly, perhaps with a slight streak." One picture of light (glare) that is brightest
           at its middle and falls away steeply, with a long faint skirt; and a thin level streak through the nearer heads.
           "All the halos are similar in size. Near lamps should have big, strong glare and far ones small and dim": by `near`.
         · "a low-density global volumetric haze under the streetlights ... gives each lamp a faint light cone": tried, and taken
           out the next day (the owner: the cones "narrow to a point" and are "way too thick"; "It makes the scene even more washed
           out"). What is left of the haze is the faint glow round the two neon signs.
         · "The lamps barely light anything ... The light should pool on the ground and catch nearby surfaces": a brighter pool
           straight under the head inside the wide one; light on the pavement from the kerb outwards (it is 12 cm above the road,
           so the road's pool never reached it); the pole lit down the side that faces the head (poleLit); and the lamp by the
           car paints its warmth on the shop's wall (the shop, above).
         · "The wet road under the lamps could show a stretched vertical reflection of the lamp head": a faint streak on the road
           from under the head towards where we stand. (The true mirror image of a head six metres up, seen from two and a half,
           lies below the foot of the picture for every lamp here. What rough wet asphalt shows instead is this: a streak of
           the lamp's light drawn out from under it towards the eye.) The same width on the screen all the way down, which on the
           ground is narrower the nearer us it comes.
       "The warm amber lamps against the magenta sky are a nice contrast, so keep that colour": kept. ── */
    const mc = (L.cam && L.cam.pos) || [-8.6, 3.7, 28], EYE0 = [mc[0], 2.5, mc[2] + .5];      // where we stand (the camera, below)
    const glare = glowTex(256, 256, [[0, 1], [.03, .82], [.07, .5], [.13, .26], [.22, .12], [.36, .05], [.55, .018], [.78, .005], [1, 0]]);
    const ramp = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'), im = x.createImageData(w, h);      // a picture of light: f(u, v) is how much, u across (0..1), v up (0 at the foot)
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) im.data.set([255, 255, 255, Math.round(clamp(f(i / (w - 1), 1 - j / (h - 1)), 0, 1) * 255)], (j * w + i) * 4);
      x.putImageData(im, 0, 0); return keep(new T.CanvasTexture(c)); };
    const bell = u => Math.exp(-(((u - .5) / .22) ** 2));
    const streakT = ramp(32, 128, (u, v) => bell(u) * clamp(v / .1, 0, 1) * (1 - v) ** 1.5), kerbT = ramp(64, 64, (u, v) => clamp(u / .05, 0, 1) * (1 - u) ** 1.5 * bell(v));
    const PAVE = ((L.pad && L.pad.y) || .12) + .014;
    const streetLamp = (hx, hy, hz, near, o) => { const t = clamp((near - .4) / .6, 0, 1), spr = (w, h, op) => { const q = new T.Sprite(keep(new T.SpriteMaterial({ map:glare, color:new T.Color(1.5, .68, .28), blending:T.AdditiveBlending, depthWrite:false, transparent:true, opacity:op, fog:false }))); q.scale.set(w, h, 1); q.position.set(hx, hy, hz); scene.add(q); return q; };
      const glare0 = spr(lerp(2.4, 8, t), lerp(2.4, 8, t), lerp(.45, .9, t)); if (near > .5) spr(lerp(1.6, 6.5, t), lerp(.07, .2, t), lerp(.14, .3, t));      // the glare, and the streak through it
      /* (no cone of light under the head: one stood here for a day. The owner: "it narrows to a point and its way too thick. It makes
         the scene even more washed out than it already is") */
      /* (no small bright pool straight under the head: round 2, the owner, "the streetlights and bollards shouldn't be creating such
         clean, bright spots of light on the ground around them, most of the reflections should be of the neon, the sun and the city.
         Streetlights cast a wider diffuse light in real life anyway". Each lamp's light on the ground is one wide, soft, dim pool, below) */
      if (o.streak){ const dx = EYE0[0] - hx, dz = EYE0[2] - hz, D = Math.hypot(dx, dz), ux = dx / D, uz = dz / D, px = -uz, pz = ux, len = D * .55, w = o.streak, w1 = w * (1 - len / D), y = .0125;
        const g = keep(new T.BufferGeometry()); g.setAttribute('position', new T.Float32BufferAttribute([hx - px * w / 2, y, hz - pz * w / 2, hx + px * w / 2, y, hz + pz * w / 2, hx + ux * len + px * w1 / 2, y, hz + uz * len + pz * w1 / 2, hx + ux * len - px * w1 / 2, y, hz + uz * len - pz * w1 / 2], 3));
        g.setAttribute('uv', new T.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2)); g.setIndex([0, 1, 2, 0, 2, 3]);
        const m = new T.Mesh(g, keep(new T.MeshBasicMaterial({ map:streakT, depthWrite:false, transparent:true, blending:T.AdditiveBlending, color:new T.Color(1, .5, .24), opacity:lerp(.05, .08, t), fog:false }))); m.renderOrder = 1.2; scene.add(m); }
      if (o.kerb){ const g = keep(new T.PlaneGeometry(6, 14)); g.rotateX(-Math.PI / 2); const m = new T.Mesh(g, keep(new T.MeshBasicMaterial({ map:kerbT, depthWrite:false, transparent:true, blending:T.AdditiveBlending, color:new T.Color(1, .5, .26), opacity:lerp(.08, .12, t), fog:false })));
        m.position.set(o.kerb[0] + o.kerb[1] * 2.4, PAVE, hz); if (o.kerb[1] < 0) m.rotation.y = Math.PI; m.renderOrder = 1.2; scene.add(m); } return glare0; };      // (kerb: [the kerb's x, which side the pavement is on])
    /* a pole lit by its own lamp: down the side that faces the head, falling off with distance; nothing above the lens */
    const poleLit = (m, hx, hy) => { m.onBeforeCompile = sh => {
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPL; varying vec3 vNL;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vPL = position; vNL = normal;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPL; varying vec3 vNL;')
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ vec3 q = vec3(' + hx.toFixed(2) + ', ' + hy.toFixed(2) + ', 0.) - vPL; float d2 = dot(q, q);\n' +
            '  totalEmissiveRadiance += vec3(1., .46, .17) * (.25 + .75 * max(dot(normalize(vNL), q * inversesqrt(d2 + 1e-4)), 0.)) * step(vPL.y, ' + (hy + .03).toFixed(2) + ') * .3 / (1. + d2 * .45); }'); };
      m.customProgramCacheKey = () => 'sy-pole.' + hx + '.' + hy; return m; };
    const kerbR = Math.min(...(L.walks || []).filter(w => w.loop.every(p => p[0] > 0)).flatMap(w => w.loop.map(p => p[0])), 3.25) + .45, CAR = L.car || { x:kerbR - 1.5, z:8, len:4.3, wid:1.9 };
    { const metal = std({ color:'#120b18', roughness:.45, metalness:.6 }), pole = keep(new T.CylinderGeometry(.075, .11, 5.7, 12)); pole.translate(0, 2.85, 0);
      const arm = keep(new T.TubeGeometry(new T.QuadraticBezierCurve3(V(0, 5.7, 0), V(0, 7.3, 0), V(-2.3, 7.3, 0)), 18, .065, 8));
      const head = keep(new T.BoxGeometry(.8, .16, .34)); head.translate(-2.6, 7.28, 0); const lens = keep(new T.BoxGeometry(.6, .05, .24)); lens.translate(-2.6, 7.18, 0);
      const g = new T.Group(); g.add(new T.Mesh(pole, metal), new T.Mesh(arm, metal), new T.Mesh(head, metal), new T.Mesh(lens, keep(new T.MeshBasicMaterial({ color:new T.Color(4.2, 2.3, 1.1), fog:false }))));
      const lz = CAR.z + CAR.len / 2 + .4;                        // by the tail of the car in the model's place for it, its arm over the roadway (as the picture's is): from where we stand it is then between the cinema and the shop's sign, not across either. (It stays there. The car itself is parked further towards us on a wide window: look.place)
      g.position.set(kerbR, 0, lz); scene.add(g);
      g.add(lightAt('#ffb070', 55, V(-2.6, 6.8, 0), 26)); pool(kerbR - 2.6, .012, lz, 16, 16, [1, .5, .26], .15); poleLit(metal, -2.6, 7.18);
      LAMP1.glare = streetLamp(kerbR - 2.6, 7.2, lz, 1, { kerb:[kerbR - .45, 1] }); LAMP1.head = V(kerbR - 2.6, 7.08, lz); if (SHOPX.lamp) SHOPX.lamp.value.copy(LAMP1.head); }      // (the nearest: the largest glare. A broad pale halo here was once "a patch of fog in the sky": this one is a small bright middle and a faint skirt)
    { const g = lamp(); poleLit(lampParts.metal, -1.62, 6.16); g.position.set(kerbR, 0, GR.z0 + 8.2); scene.add(g); streetLamp(kerbR - 1.62, 6.14, GR.z0 + 8.2, .62, { streak:1.5, kerb:[kerbR - .45, 1] }); pool(kerbR - 1.62, .012, GR.z0 + 8.2, 15, 15, [1, .46, .24], .14); }
    { const z = GR.z0 + 11; const g = lamp(); g.position.set(walkX - .5, 0, z); g.rotation.y = Math.PI; scene.add(g); streetLamp(walkX - .5 + 1.62, 6.14, z, .66, { streak:1.5, kerb:[walkX, -1] }); pool(walkX + 1.1, .012, z, 15, 15, [1, .46, .24], .14); }      // (well up the street: near us it stood in the middle of the picture)
    for (const x of [-74, -50, -26, -3, 20, 44, 68]){ const g = lamp(); g.position.set(x, 0, GR.z0 + .5); g.rotation.y = Math.PI / 2; scene.add(g); streetLamp(x, 6.14, GR.z0 + .5 + 1.62, .4, { streak:1.7 }); pool(x, .012, GR.z0 + .5 + 1.62, 12, 12, [1, .46, .24], .1); }      // (the far ones: small and dim, so the distance reads)
    /* a rail along the water's edge */
    { const iron = std({ color:'#0d0812', roughness:.5, metalness:.5 }), unit = keep(new T.BoxGeometry(1, 1, 1)), list = [[0, 1.05, GR.z0 + .12, 480, .06, .06], [0, .55, GR.z0 + .12, 480, .04, .04]];
      for (let x = -120; x <= 120; x += 2) list.push([x, .6, GR.z0 + .12, .06, 1.0, .06]);
      const im = new T.InstancedMesh(unit, iron, list.length); list.forEach((q, i) => { _p.set(q[0], q[1], q[2]); _q.identity(); _s.set(q[3], q[4], q[5]); im.setMatrixAt(i, _m.compose(_p, _q, _s)); }); im.computeBoundingSphere(); scene.add(im); }

    /* ── the car: a saloon of the late eighties, parked along the kerb, its nose towards the sun.
       The owner's choice of model (2026-11-23), not ours: Shotkey's "Alfa Romeo 164" (Sketchfab; CC BY-SA 4.0, credited in About),
       at its own size, 4.56 m. tools/synth/car.py makes models/synth/car.glb from it, and redraws its picture (photographs of a
       real car) in flat colours, as the rest of this scene is: bodywork, glass, lamps, plate, tyres, wheels, dark trim, and
       nothing else. No maker's badge and nothing written on its plates. (A wedge built in code stood here. The owner: "the car
       looks a bit awkward", "is that car a model from online or did you make that? If its the latter, replace it"; and of this
       model's own picture: "too dissonant from the art style of the rest of the scene ... Really all that needs to be clear is
       windows, lights, license plate, tyres, wheels".)
       It is parked: none of its lamps is lit, and it throws no light on the road. (The wedge's tail lamps were lit, their glow on
       the wet road behind it. The owner: "it could be the tail lights which kind of imply movement".)

       What a review of it in the scene asked for (the owner's, 2026-11-23), and what answers each point:
         · "The red is outside the scene's palette ... I think dark teal would be a good accent": its paint (car.py, --paint).
         · "The neon isn't touching it. The paint reads as lit by a neutral light. It needs magenta and cyan rim lights along the
           roof and trunk edge, soft streaks of the cinema's neon on the glass and paint, and the warm streetlamp glow on the roof":
           the material below. The cinema and the shop are ten metres and more from it, further than their real lights reach, so
           what they do to the car is worked out here, in its shader, from where they stand (uCin, uShop): their colour on its matt
           colour where it is turned to them; a rim of it where the car's skin turns away from us (the roof, the boot's edge, the
           pillars); and their glow mirrored in what is glossy, by where the mirrored ray goes (towards the cinema, towards the
           shop, along the horizon's haze). How glossy each part is comes from the picture's alpha (car.py's GLOSS): glass most,
           paint next, tyres not at all. The windows give back the sky (pink low down, purple above) and, in the rear one,
           the street lamp's glow. The street lamp is a real light as well, straight over it.
           Two traps, both met: (1) the shop's blue must light ONLY what is turned to the shop (wc). Let it wrap round onto the
           roof and it lies on top of the cinema's magenta, and the two make a pale lavender. (2) Keep every term weak enough
           that the tone curve leaves it its colour: magenta at twice this strength comes out pale pink.
         · "It isn't sitting in the wet road ... a darker contact patch under the wheels would anchor it": its shadow is drawn
           AFTER the light lying on the road (the lamp's pool, renderOrder 1.2: drawn before it, the pool lit the road under the
           car as brightly as beside it, and the car floated), and each tyre has a small dark patch of its own. And "a blurred
           reflection of the body": a puddle beside it that mirrors it (puddle, below).
         · "A parked car shouldn't have glowing brake lamps. Leave the lamps dark": they are unlit glass (car.py's colours).
           And, the same day: "make the taillights one straight beam going all the way across the rear like in the actual
           car": one bar, drawn by car.py.
         · "It's more detailed than its surroundings ...": NOT done, on purpose. The owner, straight after: "ignore the 4th point
           about grain, I think the crisp look is good for synthwave".
         · "On the ultrawide crop the car's front half sits behind the window ... move it further right or forward so it clears the
           window at 16:9, 16:10 and ultrawide": look.place, below. ── */
    if (M.car && M.car.parts.body && carTex){
      const car = new T.Group(); car.position.set(CAR.x, 0, CAR.z); car.rotation.y = CAR.along === 'x' ? Math.PI / 2 : Math.PI; scene.add(car);
      const c0 = rings.length ? rings[0].c : [CAR.x + 8.5, 3.5, CAR.z - 10];
      const carU = { uCin:{ value:V(c0[0], c0[1], c0[2]) }, uShop:{ value:SHOPX.sign || V(CAR.x + 8, 3.5, CAR.z) }, uShopK:{ value:ST ? 1 : 0 },
        uMag:{ value:new T.Color(1, .012, .45) }, uCy:{ value:new T.Color(.02, .6, 1) }, uHaze:{ value:new T.Color(1, .2, .62) }, uSunD:{ value:sunDir.clone().normalize() }, uSunL:{ value:SH.L }, uSunK:{ value:SH.sunC.clone().multiplyScalar(.22) },
        uLamp:{ value:V(kerbR - 2.6, 6.8, CAR.z + CAR.len / 2 + .4) }, uWarm:{ value:new T.Color(1, .46, .18) },
        uRing:glowU.uRing, uRingC:glowU.uRingC, uPt:glowU.uPt, uPtC:glowU.uPtC,      /* the cinema's rings and sign, as glowLit has them (the chase changes their colours) */
        uTA:{ value:Array.from({ length:4 }, (_, i) => SHOPX.tubes && SHOPX.tubes[i] ? V(...SHOPX.tubes[i][0]) : V(0, -99, 0)) }, uTB:{ value:Array.from({ length:4 }, (_, i) => SHOPX.tubes && SHOPX.tubes[i] ? V(...SHOPX.tubes[i][1]) : V(0, -99, .1)) },
        uSignB:{ value:SHOPX.signBox ? new T.Vector4(...SHOPX.signBox.slice(0, 4)) : new T.Vector4(0, -99, 0, 1) }, uSignH:{ value:SHOPX.signBox ? SHOPX.signBox[4] : 1 },
        uWinB:{ value:SHOPX.winBox ? new T.Vector4(...SHOPX.winBox.slice(0, 4)) : new T.Vector4(0, -99, 0, 1) }, uWinH:{ value:SHOPX.winBox ? SHOPX.winBox[4] : 1 },
        uBol:{ value:new T.Vector4(plX - TILE / 2, parkZ + TILE / 2, TILE * 2, .8) }, uWL:{ value:[-74, -50, -26, -3, 20, 44, 68].map(x => V(x, 6.1, GR.z0 + .5 + 1.62)) } };      /* (the plaza's low lights, and the waterfront's lamps: as placed above) */      // (uLamp: the street lamp's head, above)
      /* ── the car's cabin, seen through its glass (CABIN; the owner: "make the windows read more as glass, currently they are matte
         grey which reads more like plastic. A very simple mock interior might help"). The model has no inside: its windows are
         a picture on a closed shell. So the glass works out what is behind it: from this point of the glass, along the line
         from the eye, through a few boxes in the car's own space (metres; x across, y up, z to the nose; measured off the
         model's glass, 2026-11-23): two front seats (cushion, back, headrest), the back seat and its headrests, the parcel shelf
         under the rear window, the dashboard. What it meets is shaded dark, lit a little from above (the street lamp) and by
         the pink of the night through the windows; where it meets nothing it leaves through the glass on the far side, and
         there is the night outside again, dimmed. Then (above, in the material) the glass mirrors the street and the sky, more
         so the more slantwise it is seen (Fresnel), with a crisp horizon line, the street lamp as a sharp point, the neon. ── */
      const CABIN = 'vec3 cgCol = vec3(0.); float cgK = 0.;\n' +
        'const int NB = 13;\n' +
        'const vec3 BA[NB] = vec3[](vec3(-.6, .3, 0.), vec3(.12, .3, 0.), vec3(-.6, .58, -.14), vec3(.12, .58, -.14), vec3(-.49, 1.12, -.15), vec3(.23, 1.12, -.15),\n' +
        '  vec3(-.66, .3, -1.), vec3(-.66, .56, -1.2), vec3(-.53, 1., -1.22), vec3(.27, 1., -1.22), vec3(-.7, .96, -1.5), vec3(-.7, .62, .64), vec3(-.2, .86, .5));\n' +
        'const vec3 BB[NB] = vec3[](vec3(-.12, .6, .5), vec3(.6, .6, .5), vec3(-.12, 1.1, 0.), vec3(.6, 1.1, 0.), vec3(-.23, 1.3, -.04), vec3(.49, 1.3, -.04),\n' +
        '  vec3(.66, .58, -.42), vec3(.66, 1., -1.), vec3(-.27, 1.14, -1.1), vec3(.53, 1.14, -1.1), vec3(.7, 1., -1.2), vec3(.7, .92, 1.05), vec3(-.5, 1.02, .56));\n' +      /* the last: the steering wheel's rim, roughly */
        'vec3 cgBox(vec3 ro, vec3 ri, vec3 a, vec3 b){ vec3 t0 = (a - ro) * ri, t1 = (b - ro) * ri, tn = min(t0, t1), tf = max(t0, t1);\n' +
        '  float n = max(max(tn.x, tn.y), tn.z), f = min(min(tf.x, tf.y), tf.z); return vec3(n, f, n == tn.x ? 0. : n == tn.y ? 1. : 2.); }\n' +      /* where the ray goes in, where it comes out, and through which pair of faces it went in */
        'vec3 carCabin(vec3 ro, vec3 rd){ vec3 ri = 1. / mix(rd, vec3(1e-5), step(abs(rd), vec3(1e-5))), best = vec3(0.); float tb = 1e3; int id = -1;\n' +
        '  for (int i = 0; i < NB; i++){ vec3 h = cgBox(ro, ri, BA[i], BB[i]); if (h.x < h.y && h.y > .01 && h.x < tb){ tb = max(h.x, .01); best = h.z < .5 ? vec3(-sign(ri.x), 0., 0.) : h.z < 1.5 ? vec3(0., -sign(ri.y), 0.) : vec3(0., 0., -sign(ri.z)); id = i; } }\n' +
        '  vec3 night = mix(vec3(.02, .012, .03), vec3(.42, .1, .34), smoothstep(-.05, .2, rd.y));\n' +      /* what is outside, through the far windows: the street below, the pink night above */
        '  vec3 base = id == 11 || id == 12 ? vec3(.007, .006, .009) : id == 10 ? vec3(.01, .008, .012) : vec3(.014, .011, .017);\n' +      /* the dash and the wheel darkest; the seats a little lighter, so their shapes show */
        '  vec3 col = vec3(0.);\n' +
        '  if (id < 0){ vec3 h = cgBox(ro, ri, vec3(-.76, .26, -1.56), vec3(.76, 1.38, 1.08)); vec3 pe = ro + rd * h.y;\n' +      /* nothing inside in the way: out through the far side of the cabin */
        '    float win = smoothstep(.97, 1.03, pe.y) * (1. - smoothstep(1.3, 1.36, pe.y)) * step(pe.z, 1.) * step(-1.55, pe.z);\n' +
        '    col = mix(vec3(.006, .005, .008), night * .45, win); }\n' +      /* (one way out of the function, at its end: with a second, the D3D shader compiler warned of a value possibly not set) */
        '  else col = base * (.6 + .9 * max(best.y, 0.) + .3 * max(-best.z, 0.)) + vec3(.006, .002, .007) * max(best.y, 0.);\n' +
        '  return col; }\n';
      /* what the coat mirrors (round 3): the reflected ray from this point traced against the scene's lights, each as it is in the world */
      const CARENV = 'uniform vec4 uRing[' + NR + ']; uniform vec3 uRingC[' + NR + ']; uniform vec3 uPt[' + NP + ']; uniform vec3 uPtC[' + NP + ']; uniform vec3 uTA[4]; uniform vec3 uTB[4]; uniform vec4 uSignB, uWinB; uniform float uSignH, uWinH; uniform vec4 uBol; uniform vec3 uWL[7];\n' +
        'vec3 carEnv(vec3 P, vec3 r, float el, vec3 Ll, float fw, out vec3 lit){\n' +      /* (returns the sky and street; lit: the lights, given back more strongly, as lights are) */
        '  lit = vec3(0.);\n' +
        '  vec3 c = el > 0. ? mix(uHaze * .2, vec3(.03, .014, .09), smoothstep(0., .12, el)) : mix(uHaze * .035, vec3(.004, .003, .008), smoothstep(0., .08, -el));\n' +      /* the sky above, the dark wet street below */
        '  c += vec3(1., .42, .78) * .22 * exp(-el * el / .0003);\n' +
        '  if (r.y < 0.){ float sm = dot(vec3(r.x, -r.y, r.z), uSunD); c += vec3(1., .55, .2) * smoothstep(.992, .997, sm) * .3; }\n' +      /* the sun in the wet plaza */
        '  for (int i = 0; i < 7; i++){ vec3 v = uWL[i] - P; float t = dot(v, r); if (t > 0.){ float w0 = .08 + .007 * t, w = w0 + fw * t, d2 = max(dot(v, v) - t * t, 0.); lit += vec3(1., .5, .22) * exp(-d2 / (w * w)) * .8 * w0 / w; } }\n' +      /* the lamps along the waterfront */
        '  if (abs(r.z) > 1e-3){ float t = (uBol.y - P.z) / r.z; if (t > 0.){ vec3 Q = P + r * t; float dx = (fract((uBol.x - Q.x) / uBol.z + .5) - .5) * uBol.z, w0 = .05 + .006 * t, w = w0 + fw * t; lit += w0 / w * vec3(1., .5, .22) * exp(-(dx * dx + (Q.y - uBol.w) * (Q.y - uBol.w)) / (w * w)) * step(Q.x, uBol.x + .2) * .7; } }\n' +      /* the plaza's low lights, along the water */
        '  if (abs(r.x) > 1e-3){ float t = (uBol.x - P.x) / r.x; if (t > 0.){ vec3 Q = P + r * t; float dz = (fract((Q.z - uBol.y) / uBol.z + .5) - .5) * uBol.z, w0 = .05 + .006 * t, w = w0 + fw * t; lit += w0 / w * vec3(1., .5, .22) * exp(-(dz * dz + (Q.y - uBol.w) * (Q.y - uBol.w)) / (w * w)) * step(uBol.y + 1., Q.z) * .7; } }\n' +      /* and along the street */                                                                              /* the bright line of the horizon */
        '  float sa = dot(r, uSunD); c += vec3(1., .55, .2) * (smoothstep(.9965, .9985, sa) * .7 + pow(max(sa, 0.), 200.) * .25);\n' +            /* the sun */
        '  c += uWarm * (3. * pow(max(dot(r, Ll), 0.), 900. / (1. + 900. * fw * fw)) / (1. + 900. * fw * fw) + .12 * pow(max(dot(r, Ll), 0.), 40.));\n' +                                       /* the street lamp */
        '  if (abs(r.y) > 1e-3) for (int i = 0; i < ' + NR + '; i++){ float t = (uRing[i].y - P.y) / r.y; if (t > 0. && t < 80.){ vec3 Q = P + r * t; float d = abs(length(Q.xz - uRing[i].xz) - uRing[i].w), w0 = .07 + .02 * t, w = w0 + fw * t; lit += uRingC[i] * exp(-d * d / (w * w)) * .8 * w0 / w; } }\n' +      /* the cinema's rings */
        '  for (int i = 0; i < ' + NP + '; i++){ vec3 v = uPt[i] - P; float t = dot(v, r); if (t > 0.){ float w0 = .22 + .015 * t, w = w0 + fw * t, d2 = max(dot(v, v) - t * t, 0.); lit += uPtC[i] * exp(-d2 / (w * w)) * .35 * w0 / w; } }\n' +      /* its sign's letters */
        '  for (int i = 0; i < 4; i++){ vec3 a = uTA[i], v = uTB[i] - a; float vv = max(dot(v, v), 1e-4), b = dot(r, v), dd = dot(r, P - a), e = dot(v, P - a), den = max(vv - b * b, 1e-5), tc = clamp((e - b * dd) / den, 0., 1.); vec3 S = a + v * tc; float s = dot(S - P, r);\n' +
        '    if (s > 0.){ float d = length(P + r * s - S), w0 = .05 + .016 * s, w = w0 + fw * s; lit += vec3(1., .02, .42) * exp(-d * d / (w * w)) * .7 * w0 / w; } }\n' +      /* the shop's pink tubes */
        '  if (abs(r.x) > 1e-3){ float t = (uSignB.x - P.x) / r.x; if (t > 0.){ vec3 Q = P + r * t; vec2 q = abs(vec2(Q.z - uSignB.z, Q.y - uSignB.y)) / vec2(uSignB.w, uSignH); lit += vec3(.05, .28, 1.) * .3 * (1. - smoothstep(.6, 1., max(q.x, q.y))); }\n' +      /* its blue sign */
        '    t = (uWinB.x - P.x) / r.x; if (t > 0.){ vec3 Q = P + r * t; vec2 q = abs(vec2(Q.z - uWinB.z, Q.y - uWinB.y)) / vec2(uWinB.w, uWinH); c += vec3(.45, .36, .7) * .12 * (1. - smoothstep(.85, 1., max(q.x, q.y))); } }\n' +      /* its window */
        '  return c; }\n';
      const paint = std({ map:carTex, roughness:.4, metalness:.15 }); paint.userData.envK = [.06, .06];
      paint.onBeforeCompile = sh => { Object.assign(sh.uniforms, carU);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vCW; varying vec3 vCN; varying vec3 vCM; varying vec3 vCamM;')
          .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\n vCW = (modelMatrix * vec4(transformed, 1.)).xyz; vCN = mat3(modelMatrix) * objectNormal; vCM = transformed; vCamM = (inverse(modelMatrix) * vec4(cameraPosition, 1.)).xyz;');      /* (vCM, vCamM: this point and the eye in the car's own space, for its cabin) */
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vCW; varying vec3 vCN; varying vec3 vCM; varying vec3 vCamM; uniform vec3 uCin; uniform vec3 uShop; uniform vec3 uMag; uniform vec3 uCy; uniform vec3 uHaze; uniform vec3 uLamp; uniform vec3 uWarm; uniform vec3 uSunD; uniform vec3 uSunL; uniform vec3 uSunK; uniform float uShopK;\n' + GLSL_HASH + CARENV + CABIN)
          .replace('#include <map_fragment>', '#include <map_fragment>\n { float cg0 = clamp((sampledDiffuseColor.a - .5) * 2., 0., 1.); diffuseColor.rgb *= mix(1., .75, smoothstep(.6, .74, cg0) * (1. - smoothstep(.86, 1., cg0))); }')      /* (round 2: the paint darker, as wet paint is, so what it gives back shows: "its just grey now") */
          .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n float carGl = clamp((sampledDiffuseColor.a - .5) * 2., 0., 1.); roughnessFactor = mix(.92, .42, carGl) - .2 * smoothstep(.86, 1., carGl) - .24 * smoothstep(.6, .74, carGl) * (1. - smoothstep(.86, 1., carGl));')      /* (the picture's alpha: how glossy this part is) */
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' +
            '{ vec3 n = normalize(vCN), v = normalize(cameraPosition - vCW), r = reflect(-v, n); float rfw = 1.5 * length(fwidth(r));\n' +
            '  float nv = max(dot(n, v), 0.), fr = pow(1. - nv, 5.), glass = smoothstep(.86, 1., carGl), coat = smoothstep(.6, .74, carGl) * (1. - glass);\n' +      /* coat: the paint's clear coat (and the lamps' glass); not the tyres, the trim or the windows */
            '  vec3 Lm = normalize(uCin - vCW), Lc = normalize(uShop - vCW);\n' +
            '  float wm = smoothstep(-.1, .5, dot(n, Lm)), wc = smoothstep(.35, .8, dot(n, Lc)) * uShopK;\n' +                 /* the cinema is a whole lit front: its light wraps well round. The shop's sign lights only what is turned to it */
            '  vec3 e = diffuseColor.rgb * (vec3(.26, .29, .34) * (1. - .6 * coat) + uMag * (.10 * wm) + uCy * (.08 * wc));\n' +       /* its own colour: a little of it in the dark (or its far side is a black shape), and the neon on it */
            '  e += fr * mix(.2, 1., carGl) * (uMag * (wm * 1.4) + uCy * (wc * 2.4));\n' +                   /* the rim */
            '  float el = r.y * inversesqrt(max(dot(r.xz, r.xz), 1e-4)), az = atan(r.x, -r.z), dA = az - atan(Lm.x, -Lm.z), dS = az - atan(Lc.x, -Lc.z);\n' +
            '  dA = atan(sin(dA), cos(dA)); dS = atan(sin(dS), cos(dS));\n' +
            '  float cin = exp(-dA * dA / .2) * smoothstep(0., .1, el) * (1. - smoothstep(.22, .42, el));\n' +
            '  float shop = exp(-dS * dS / .3) * smoothstep(0., .12, el) * (1. - smoothstep(.4, .9, el)) * uShopK;\n' +
            '  e += (.05 + .95 * pow(1. - nv, 4.)) * carGl * (1. - coat) * (uMag * (cin * .8) + uCy * (shop * 1.1) + uHaze * (exp(-el * el / .03) * .06));\n' +      /* mirrored: the cinema, the shop, the haze along the horizon */
            '  vec3 Ll = normalize(uLamp - vCW);\n' +
            '  e += uWarm * carGl * (1. - glass) * .05 * pow(max(dot(n, Ll), 0.), 2.);\n' +
            /* the clear coat (the owner, 2026-11-29: "I think its maybe not reflective and smooth enough? In the reference, the car is
               very glossy and has reflections on the left side that make it look a bit more grounded in the scene"). A mirror over the
               paint, by how slantwise it is seen (Fresnel), of what is round the car: the dark violet sky, the bright line of the
               horizon down the street, the wet street below it, the sun, the cinema's and the shop's neon, the street lamp. Its side
               to the street gives back the far end of the street, so the horizon runs along it as a line. The paint is a middling
               grey (car.py): it is these that make it read as pale silver, not a light of its own */
            /* (round 2: "It still needs the gloss coat ... add fake reflections of the neon along the bodywork ... wet rather than a mirror
               finish"; round 3, the review: the streaks of round 2 "read as a painted rainbow livery", as they ran along every side
               whatever it faced.) Now each point of the coat gives back only what lies in its mirror direction: the reflected ray is
               traced against the scene's real lights (carEnv, CARENV): the cinema's rings and the letters of its sign, the shop's pink
               tubes, its blue sign and its window, the street lamp, the sun and the bright line of the horizon, a dark violet sky above
               and the dark wet street below. A tube shows only where the ray meets it: short, bent highlights on the curved parts, a
               darker rear (which faces the street behind us). Softer the further off what it meets (a wet coat, not a mirror), a
               little broken by water (wet), and less saturated at a slant */
            '  if (coat > .01){ float Fc = .08 + .92 * pow(1. - nv, 4.), Fl = .3 + .7 * pow(1. - nv, 3.);\n' +
            '    vec3 lit, env = carEnv(vCW, r, el, Ll, rfw, lit), all = env * Fc + lit * Fl * 2.6;\n' +
            '    all = mix(all, vec3(dot(all, vec3(.3, .5, .2))), .45 * pow(1. - nv, 2.));\n' +
            '    float wet = .55 + .45 * smoothstep(.25, .75, vnoise(vCM.xz * 5. + vCM.y * 3.));\n' +
            '    e += all * coat * 1.5 * wet + uSunK * coat * pow(max(dot(n, uSunL), 0.), 3.); }\n' +
            /* the glass (see CABIN): what it mirrors, and what is behind it, by how squarely we look at it */
            '  if (glass > .01){ float F = .05 + .95 * pow(1. - nv, 5.);\n' +
            '    vec3 sky = el > 0. ? mix(uHaze * .75, vec3(.16, .03, .32), smoothstep(0., .45, el)) : vec3(.018, .01, .026);\n' +      /* above the horizon the sky, pink low down and purple higher; below it the dark street and buildings */
            '    sky += vec3(1., .45, .8) * .55 * exp(-el * el / .0012);\n' +                     /* a crisp line where they meet: the bright horizon */
            '    sky += uMag * cin * .9 + uCy * shop * .9 + uWarm * (5. * pow(max(dot(r, Ll), 0.), 700.) + .35 * pow(max(dot(r, Ll), 0.), 24.));\n' +      /* the cinema's neon and the shop's sign in it; the street lamp, sharp, with a little glow round it */
            '    cgCol = carCabin(vCM, normalize(vCM - vCamM)) * vec3(.8, .9, .95) * (1. - F) + sky * F; cgK = glass; }\n' +
            '  totalEmissiveRadiance += e; }')
          .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directDiffuse *= 1. - .35 * smoothstep(.6, .74, carGl) * (1. - smoothstep(.86, 1., carGl));')      /* (the lamps' and the low sun's own light on the paint held down: it made the car beige; what it gives back makes it silver) */
          .replace('#include <opaque_fragment>', 'outgoingLight = mix(outgoingLight, cgCol, cgK);\n#include <opaque_fragment>'); };      /* the glass: what was worked out for it, in place of the paint's lighting */
      paint.customProgramCacheKey = () => 'sy-car3'; paint.userData.dyn = true;      /* (not baked: steadied with what moves, its thin chrome lines are smooth; baked they came out as dots) */
      const body = M.car.parts.body; CARM.mesh = new T.Mesh(body, paint); car.add(CARM.mesh);
      if (!body.getAttribute('normal')) body.computeVertexNormals();
      /* its shadow on the road, and a darker patch where each tyre stands (found from the model: its lowest corners, by quarter) */
      const dark = (w, d, x, z, op, tex) => { const m = new T.Mesh(keep(new T.PlaneGeometry(w, d)), keep(new T.MeshBasicMaterial({ map:tex, color:0x000000, transparent:true, opacity:op, depthWrite:false, fog:false })));
        m.rotation.x = -Math.PI / 2; m.position.set(x, .016, z); m.renderOrder = 1.3; car.add(m); return m; };
      /* (the owner, 2026-11-29: "It also casts a much deeper shadow".) Under the car the road gets next to no light: nearly black
         under the body, falling off within a few tens of centimetres of its edge, and a wider, fainter darkening round it (the
         light the car keeps off the road). Worked out from the footprint, a rounded rectangle a little inside the body */
      { const w = 128, h = 256, W2 = 3.4, D2 = 6.2, c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'), im = x.createImageData(w, h);
        /* (the owner, 30 November 2026: "I just dont like the hard rectangular shadow directly under the car". It was a near-black
           slab a little inside the body with 10 cm corners, so its straight edge showed past the sills. Now it is shaped like the
           light that gets under a car: darkest deep under the middle, easing out over about 80 cm to nothing just past the sills,
           tucked in under the overhangs front and back, its corners rounded by 55 cm; the tyre patches below still anchor it.) */
        body.computeBoundingBox(); const R = .55, hx = (body.boundingBox.max.x - body.boundingBox.min.x) / 2 - .15, hz = (body.boundingBox.max.z - body.boundingBox.min.z) / 2 - .6;
        for (let j = 0; j < h; j++) for (let i = 0; i < w; i++){ const px = ((i + .5) / w - .5) * W2, pz = ((j + .5) / h - .5) * D2, qx = Math.abs(px) - (hx - R), qz = Math.abs(pz) - (hz - R);
          const d = Math.hypot(Math.max(qx, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qz), 0) - R;
          const t = clamp((d + .5) / .8, 0, 1), core = 1 - t * t * (3 - 2 * t);
          const a = Math.min(.95, .82 * core ** 1.5 + .22 * Math.exp(-Math.max(d, 0) / .55));
          im.data.set([0, 0, 0, Math.round(a * 255 * clamp((Math.min(i, w - 1 - i, j, h - 1 - j)) / 4, 0, 1))], (j * w + i) * 4); }
        x.putImageData(im, 0, 0); dark(W2, D2, 0, 0, 1, keep(new T.CanvasTexture(c))); }
      const P = body.getAttribute('position'), N = P.count, tyre = [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]], patch = glowTex(64, 64, [[0, 1], [.45, .9], [1, 0]]);
      for (let i = 0; i < N; i++) if (P.getY(i) < .06){ const q = tyre[(P.getX(i) > 0 ? 1 : 0) + (P.getZ(i) > 0 ? 2 : 0)]; q[0] += P.getX(i); q[1] += P.getZ(i); q[2]++; }
      for (const q of tyre) if (q[2]){ dark(.7, 1.15, q[0] / q[2], q[1] / q[2], .9, patch); dark(.44, .82, q[0] / q[2], q[1] / q[2], .96, patch); }      // (a wide soft one, and a small one that is nearly black, where the tyre stands)
      /* and its reflection: a puddle on the road beside and behind it, which mirrors it. The road is rough asphalt, and smears a
         mirror image so far down the picture that a dark car shows as next to nothing in it; and the street lamp's light on the
         road lay over what was left. (The owner, twice: "the car has no real reflection ... A blurred reflection of the body
         ... would anchor it", then "the road under the car shows only faint reflections. A soft blurred reflection of the teal
         body and a darker contact shadow under the tyres would finish anchoring it". A soft dark streak stood here between the
         two: it darkened the road and reflected nothing.) Where water stands, a road is nearly a mirror: so this is a patch of
         standing water, ragged at its edge, drawn over the road and over the lamp's light on it, and what it shows is the
         mirror's own picture (the one the wet ground is made from: the car is in it, lit as it is lit), softened a little.
         It goes where the car goes (puddle.at). It is left out of the mirror's own picture, which it reads from. */
      let puddle = null;
      if (sea.getRenderTarget && sea.material.uniforms && sea.material.uniforms.textureMatrix){
        const pu = { tMirror:{ value:sea.getRenderTarget().texture }, uM:{ value:new T.Matrix4() }, uTint:{ value:sea.material.uniforms.color.value }, uK:{ value:.9 } };
        const pg = keep(new T.PlaneGeometry(1, 1)); pg.rotateX(-Math.PI / 2);
        puddle = new T.Mesh(pg, keep(new T.ShaderMaterial({ transparent:true, depthWrite:false, fog:false, uniforms:pu,
          vertexShader:'uniform mat4 uM; varying vec4 vUv; varying vec2 vQ; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vUv = uM * vec4(w.x, 0., w.z, 1.); vQ = uv * 2. - 1.; gl_Position = projectionMatrix * viewMatrix * w; }',
          fragmentShader:'uniform sampler2D tMirror; uniform vec3 uTint; uniform float uK; varying vec4 vUv; varying vec2 vQ;\n' + GLSL_HASH +
            'void main(){ float n = vnoise(vQ * 2.3 + 4.) * .6 + vnoise(vQ * 5.9 + 1.7) * .4, m = 1. - smoothstep(.5, .92, length(vQ) + (n - .5) * .5);\n' +      /* its ragged edge */
            '  vec2 st = vUv.xy / vUv.w; vec3 r = vec3(0.); float ws = 0.;\n' +
            '  for (int i = 0; i < 5; i++){ float k = float(i) - 2., w = 1. - abs(k) * .3; vec3 c = textureLod(tMirror, st + vec2(0., k * .005), 1.5).rgb; float sum = c.r + c.g + c.b; if (sum > -1. && sum < 150.){ r += c * w; ws += w; } }\n' +      /* five readings down the picture, from a softened copy: "a soft blurred reflection" */
            '  gl_FragColor = vec4(r / max(ws, 1e-4) * uTint, m * uK); }' })));
        puddle.renderOrder = 1.25; scene.add(puddle);                // (after the light lying on the road, before the car's shadow)
        const inv = new T.Matrix4(); puddle.onBeforeRender = () => { inv.copy(sea.matrixWorld).invert(); pu.uM.value.multiplyMatrices(sea.material.uniforms.textureMatrix.value, inv); };
        const draw = sea.onBeforeRender; sea.onBeforeRender = function(r, s2, c){ puddle.visible = false; draw.call(this, r, s2, c); puddle.visible = true; };
        puddle.at = () => { puddle.position.set(car.position.x - 1.7, .014, car.position.z + 1.4); puddle.scale.set(4.6, 1, 9.2); puddle.updateMatrixWorld(); };
      }
      /* where along the kerb it stands goes by the window. The model's place for it is right for a phone or a tablet, where the
         page fills the width. On anything wider the page is a column 960 px across in the middle, and at the model's place the
         car's front half was behind it (a 16 : 9 monitor, a 21 : 9 one), or all of it (a laptop). So it is parked further
         towards us, which on the screen is to the right and a little larger: as far as puts its nose clear of the column (GAP_L
         of the width), but never so far that its tail leaves the picture (GAP_R) - on a laptop there is not room for both, and
         the tail, with its lamps and its plate, is what says "a car". Nearer the kerb too (X), a hand's width off it.
         What it comes to (measured, 8.182): clear of the column from about 1850 px wide at 16 : 9 and 16 : 10 (at 1920 by
         23 px, with 23 px to spare at the right-hand edge: there is room for the car and no more), and at every ultrawide
         size, where it has room to spare and stays nearer the model's place; at 1680 px a tenth of the car is behind the
         column, at 1536 a fifth, at 1366 two fifths, at 1280 half. Worked out once a resize (every corner of the model
         through the camera, a couple of dozen times): nothing moves between resizes. */
      look.place = () => { if (puddle) puddle.at(); };
      if (CAR.along !== 'x'){
        /* across the street: parked along the kerb with a believable gap, about 25 cm from the tyres to the kerb's face (round 2, the
           owner: "the cars right tyres are clipping into the pavement": it was placed by the layout's box for it, not by the kerb, and
           its tyres stood a few centimetres into the kerb). The kerb's face is the right-hand pavement's edge (kerbR less its .45);
           the tyres' outer face is found from the model (its lowest corners) */
        let tyreOut = .8; for (let i = 0; i < N; i++) if (P.getY(i) < .3) tyreOut = Math.max(tyreOut, Math.abs(P.getX(i)));
        const X = Math.min(CAR.x + .5, kerbR - .45 - .25 - tyreOut), Z0 = CAR.z, Z1 = CAR.z + 3.4, GAP_L = .03, GAP_R = .012;
        const span = z => { let lo = 9, hi = -9; for (let i = 0; i < N; i++){ _p.set(X - P.getX(i), P.getY(i), z - P.getZ(i)).project(camera); if (_p.x < lo) lo = _p.x; if (_p.x > hi) hi = _p.x; } return [lo * .5 + .5, hi * .5 + .5]; };      // its left and right ends on the screen, as shares of the width
        const solve = f => { let a = Z0, b = Z1; for (let i = 0; i < 14; i++){ const m = (a + b) / 2; if (f(span(m)) < 0) a = m; else b = m; } return (a + b) / 2; };      // (both ends move right as it comes towards us)
        /* where along the kerb, for a window whose page column's right-hand edge is at edge (a share of the width), with the nose to
           clear L and the tail to stay within R (shares of this picture) */
        const zFor = (edge, L, R) => { const t = clamp((1 - edge) / .1, 0, 1); return t > 0 ? lerp(Z0, Math.min(solve(q => q[0] - L), solve(q => q[1] - R)), t) : Z0; };      /* (t: no margin beside the page, a phone or a tablet: the model's place) */
        look.place = () => {
          let edge = .5 + 480 / Math.max(1, innerWidth);            // the page column's right-hand edge, as a share of the width
          try { const w = document.querySelector('.wrap'); if (w){ const r = w.getBoundingClientRect(); if (r.width > 0) edge = (r.right - (parseFloat(getComputedStyle(w).paddingRight) || 0)) / Math.max(1, innerWidth); } } catch {}
          camera.updateMatrixWorld();
          /* The still holds the car parked as for the window it is made for (STREET_REP: a column 960 px wide, centred), carried into
             this picture (this window is a part of the still's). A still is drawn that way; and the live picture parks it there too
             whenever that is clear of this window's column and has the tail in the picture, so the car doesn't double as the live
             picture fades in over the still. Otherwise, the rule: as near the model's place as clears the column, tail in. */
          const rep = STREET_REP[FC.s]; let zs = null;
          if (rep){ const f = frRule(kind, rep[0] / rep[1]), g = frLay(f, ANCHORS(kind)[f.s], rep[0], rep[1]), G = FC.g;
            const win = s => ((g.x + s * rep[0]) / g.sw * G.sw - G.x) / FC.bw, e = (Math.min(rep[0], 1000) / 2 - 20 + rep[0] / 2) / rep[0];      /* (a share of the rep's window, into the still, into this window) */
            zs = zFor(e, win(e + GAP_L), win(1 - GAP_R)); }
          let z;
          if (STILL) z = zs == null ? Z0 : zs;
          else { z = zFor(edge, edge + GAP_L, 1 - GAP_R);
            if (zs != null && edge < 1 && zs >= z - 1e-3 && zs <= solve(q => q[1] - (1 - GAP_R)) + 1e-3) z = zs; }
          car.position.set(X, 0, z); car.updateMatrixWorld(); if (puddle) puddle.at(); taaN = 0;
        };
      }
    }

    /* ── moths round the street lamp by the car. The owner, 2026-11-23: "Bugs circling the lamp. A few tiny dots orbiting the
       light, plus a very slight 'breathing' in its bloom" (the breathing: at the foot of this scene). A few dots circling the
       lamp's head, each on its own tilted, wobbling round, brighter close to the lamp. Drawn over the steadied picture (overlay;
       see render). Where the page covers the lamp, none.
       NO STEAM, for now. Asked for the same day ("Steam from a street grate or vent, rising slowly and tinted by the neon"), tried
       three ways, and taken out: "I think you can remove the steam for now until the other fixes are in". What was learnt:
         · From a grate behind the parked car: "it reads like exhaust or smoke from a parked car". Its source must be SEEN.
         · As puffs of one colour each: "too uniform and too solid ... one flat, fairly opaque pink shape". Wanted: wispy, layered
           noise climbing at different speeds, 15-25% opaque, thin at the source and billowing, fading as it rises; lit point by
           point by what is near (magenta by the sign, the bands' colours, warm by the lamp); drifting with the breeze; in front
           of something dark, as against the bright horizon it disappears. (A shader doing all of that was written and worked:
           see HANDOFF 8.184.)
         · From a vent in the cinema's wall, beside its doors: "Definitely do NOT put the vent on the cinema wall, why on earth
           would a cinema have a vent spewing steam right in front of the entrance?" What the owner had in mind: "a manhole cover
           or some drain grille in the street".
         · The difficulty, for when it comes back: from where we stand, the street and forecourt that are neither behind the page
           nor behind the car (at 1920 wide, a strip in front of the far end of the cinema's glass) have the bright sea behind
           them, not a building. ── */
    const pageEdge = () => { let e = .5 + 480 / Math.max(1, innerWidth); try { const w = document.querySelector('.wrap'); if (w){ const r = w.getBoundingClientRect(); if (r.width > 0) e = (r.right - (parseFloat(getComputedStyle(w).paddingRight) || 0)) / Math.max(1, innerWidth); } } catch {} return e; };      // the page column's right-hand edge, as a share of the width
    const placers = []; { const p0 = look.place; look.place = () => { if (p0) p0(); for (const f of placers) f(); }; }
    {
      /* the moths */
      if (LAMP1.head && !STILL){
        const NB = 6, H0 = LAMP1.head, bp = new Float32Array(NB * 3), bc = new Float32Array(NB * 3), bg = keep(new T.BufferGeometry());
        bg.setAttribute('position', new T.BufferAttribute(bp, 3)); bg.setAttribute('color', new T.BufferAttribute(bc, 3));
        const bm = keep(new T.PointsMaterial({ size:3, sizeAttenuation:false, map:glowTex(32, 32, [[0, 1], [.4, .85], [1, 0]]), vertexColors:true, transparent:true, blending:T.AdditiveBlending, depthTest:false, depthWrite:false, fog:false }));
        const pts = new T.Points(bg, bm); pts.frustumCulled = false; overlay = new T.Scene(); overlay.add(pts);
        const rb = rnd(41), B = Array.from({ length:NB }, () => ({ r:.22 + rb() * .5, w:(1.3 + rb() * 1.9) * (rb() < .5 ? -1 : 1), p:rb() * 6.3, q:rb() * 6.3, tx:(rb() - .5) * .9, tz:(rb() - .5) * .9, yb:-.08 - rb() * .4 }));
        let bugsOn = true;
        ticks.push(t => { pts.visible = bugsOn; if (!bugsOn) return; bm.size = Math.max(2, H / 420);
          B.forEach((b, i) => { const a = b.w * t + b.p, rr = b.r * (1 + .3 * Math.sin(t * 1.7 * Math.abs(b.w) + b.q)), cx = Math.cos(a) * rr, cz = Math.sin(a) * rr, cy = b.yb + .12 * Math.sin(t * 2.3 + b.q) + .05 * Math.sin(t * 7.1 + b.p);
            const x = H0.x + cx, y = H0.y + cy + cx * b.tx * .5 + cz * b.tz * .5, z = H0.z + cz, d2 = (x - H0.x) ** 2 + (y - H0.y) ** 2 + (z - H0.z) ** 2, k = .7 + 1.4 * Math.exp(-d2 / .12);      // each on its own tilted round
            bp[i * 3] = x; bp[i * 3 + 1] = y; bp[i * 3 + 2] = z; bc[i * 3] = k; bc[i * 3 + 1] = .78 * k; bc[i * 3 + 2] = .5 * k; });
          bg.attributes.position.needsUpdate = true; bg.attributes.color.needsUpdate = true; });
        placers.push(() => { camera.updateMatrixWorld(); _p.copy(H0).project(camera); bugsOn = _p.x * .5 + .5 > pageEdge() + .01; });
      }
    }

    /* ── palms: in the park (one near us, its fronds hanging into the picture; a few further in, for a wide screen), by the corner where
       the street meets the waterfront, and along the water ── */
    palm(0, mcam[0] - 1.9, mcam[2] - 10, .95, .3);                            // the near one: its trunk just out of an ordinary screen's left, its fronds in the picture's top corner
    palm(2, parkX - 9, 9, 1.08, 2.4); palm(1, parkX - 17, 22, 1, 1.1); palm(0, parkX - 24, 3, 1.1, .4); palm(2, parkX - 35, 15, .95, 2.9); palm(1, parkX - 48, 7, 1.05, 4);      // in the park: a wide screen's
    for (const [x, v] of [[-61, 0], [-37, 1], [-15, 2], [8.5, 0], [32, 1], [56, 0]]) palm(v, x, GR.z0 + 1, .82, x);
    /* ── across the bay: a low shore, and on it the city round the foot of the sun. Its own city, not the timetable's (the owner,
       2026-11-29: "the city in the homepage scene should be reshuffled slightly compared to the timetable page so it reads as a
       different city, and lights should be yellow with the sky behind it slightly brighter. I like the sunset vibe, I just think
       it reads too close to the timetable"). The timetable's is one mound of big towers with pink windows; this one is two
       clusters with a gap between them where the sun shows down to the water, the taller to the left with one slim tower over
       it, a lower town round both; its windows a warm yellow (look.win), and the low sky behind it a little brighter
       (look.hazeSun: the haze towards the sun). ── */
    islet(0, -500, 300, 46, 3.2, 83); islet(-360, -540, 190, 40, 2.4, 85); islet(330, -545, 170, 38, 2.2, 87); islet(-215, -508, 150, 40, 2.8, 89);
    look.win = '#ffb238'; look.winK = .8; look.hazeSun = 1.7;
    /* (round 2, the owner: "the city isn't dense enough, it needs to extend out to the left too for wide screens and maybe the
       rightmost buildings in the city could be removed so the sun peaks out from the centre right". So: close-packed, a taller core
       left of the sun with its slim tower, the city carrying on to the left for a wide screen and dropping to low outskirts, a lower
       town towards the sun, and nothing right of RIGHT: the sun's right-hand side stands clear down to the water) */
    { const tr = rnd(43), names = ['tower-a', 'tower-c', 'tower-e'], tl = [], RIGHT = 5;
      const groups = [{ c:-50, w:40, h:6.6, n:60 }, { c:-122, w:52, h:3.6, n:48 }, { c:-205, w:62, h:2.1, n:36 }, { c:-16, w:22, h:2.4, n:26 }];      /* the core; the city to the left; its outskirts; the low town towards the sun */
      for (const g of groups) for (let k = 0; k < g.n; k++){ const x = g.c + (tr() + tr() - 1) * g.w;
        if (x > RIGHT - (g.h > 3 ? 14 : 0)) continue;
        const near = Math.exp(-Math.pow((x - g.c) / (g.w * .6), 2)), thin = clamp((x + 38) / 43, 0, 1);      /* (round 3: towards the sun the city thins out and comes down, instead of ending in a sheer wall) */
        if (thin > 0 && ((k * 7919 + g.n * 31) % 17) / 17 < thin * .45) continue;
        tl.push({ n:names[(tr() * 3) | 0], x, z:-480 - tr() * 40, s:(2 + near * g.h + tr() * 1.6) * (.75 + .5 * tr()), sy:1.15 * (1 - .68 * thin * thin * (3 - 2 * thin)), ry:((tr() * 4) | 0) * Math.PI / 2 + (tr() - .5) * .3, y:1.5 }); }
      tl.push({ n:'tower-c', x:-31, z:-486, s:5.2, sy:2.6, ry:.15, y:1.5 }, { n:'tower-a', x:-62, z:-492, s:6.4, sy:1.6, ry:1.7, y:1.5 }, { n:'tower-e', x:-104, z:-496, s:5.4, sy:1.9, ry:.6, y:1.5 });
      [[-1, 3, .95], [2.5, 2.8, .75], [5.5, 2.5, .55], [8.5, 2.2, .38]].forEach(([x, s, sy], i) => tl.push({ n:names[i % 3], x, z:-484 - i * 6, s, sy, ry:i * 1.3, y:1.5 }));      /* and a few low roofs trailing off towards the sun */      /* the slim tower over the core, and two others that stand out */
      towers(tl); }
    /* ── where we stand, and how much we take in. Always the one place: about where the model's own camera is (across the street
       from the buildings, well back, in the plaza: its slabs are the picture's bottom left, the bench in the sun's light on them),
       lower than the canopy, so its neon is seen from beneath. What changes with the shape of the screen is the lens, so that the two
       things the picture is about are in it on every screen: the far city under the sun, at the street's end, on the left; the
       cinema on the right. (The owner, 2026-11-23: "the cinema and distant city are the hero images, the video rental shop might be
       partially visible but is mainly for wide screens".)
         · 16 : 9 (FOV, YAW): the sun's edge at the picture's left edge, the cinema ending at its right, a sliver of the shop past it.
         · Anything narrower, down to a phone: that same view from side to side, and more sky and more wet ground the taller the
           screen. (It used to turn to the cinema and walk up to it as the screen narrowed: a tablet on its side lost half the sun, an
           upright one and a phone lost the city altogether.) A phone takes in a little less from side to side (PHONE): the sun's
           edge and the canopy's end are just cut, and the lens is no wider than looks right.
         · Wider, up to LAP (a laptop's browser window, about 2.1 : 1): still that view from side to side, a little less of the sky and
           of the foot (and looking up a touch, LAP_Y, or the street lamp's head would be off the top). So what stands in the page's
           margins on a laptop is the sun and the cinema's neon, not the shop's wall.
         · Wider than that the view opens out, mostly to the right, until at WIDE.a and beyond (the owner's own screen) the whole shop
           is in it, and the park's wall beyond the sun.
       These are fitted by eye to the model as it is: if the cinema moves or grows, YAW and FOV want looking at again.
       (December 2026: the shapes in between are now parts of the stills' views, FR_STREET at the top, so that the still and the live
       picture line up. There are two cameras: the 16 : 9 one, taller or shorter (the stills -p, -t, -m and the 16 : 9 one), and WIDE
       (-l, -u). The phone's nine tenths, the laptop's upper part and the opening out to WIDE are crops of those, fitted to the views
       described above: within a few pixels of them; a phone turns .3 of a degree less than it did.) ── */
    const yaw = (px, pz, deg, y) => { const a = deg * Math.PI / 180; return [px + Math.sin(a) * 30, y, pz - Math.cos(a) * 30]; };      // a point 30 m off, that many degrees right of the street's line
    const cx = EYE0[0], cz = EYE0[2], EYE = EYE0;
    const AT_Y = 3.55, FOV = 25.5, YAW = 14.5, WIDE = { a:2.78, yaw:17, fov:25.5 };
    const T0 = Math.tan(FOV * Math.PI / 360) * 16 / 9;                      // half the view from side to side at 16 : 9, as a tangent
    const fovFor = (a, k) => 2 * Math.atan(T0 * k / a) * 180 / Math.PI;      // the lens that gives k of that view on a screen of shape a
    look.cam = A => A >= WIDE.a ? { pos:EYE, at:yaw(cx, cz, WIDE.yaw, AT_Y), fov:WIDE.fov } : { pos:EYE, at:yaw(cx, cz, YAW, AT_Y), fov:fovFor(A, 1) };      /* (a still's camera, at the still's shape A) */
    cams = { L:{ pos:EYE, at:yaw(cx, cz, YAW, AT_Y), fov:FOV } }; cams.P = cams.L;      // (16 : 9, for anything that asks; frame() goes by look.cam)

    /* ── what moves on the cinema's side of the picture, besides the moths (above). The owner, 2026-11-23: "the
       right side is very static, maybe add some occasional flickering"; then "Chase the cinema's rainbow bands so they light in
       sequence like a marquee, instead of just flickering one letter", and "A flickering TV glow in an upstairs window".
         · The chase: the cinema's four bands light one after another from the bottom, and on up the three lines of its tower;
           all hold, then dim together; a round every CH.period seconds. Each change is eased (no blinks), and dimmed is CH.lo of
           full, not dark. Their light on the canopy (glowLit's rings) goes with them; the wet road's mirror shows it all.
         · The shop's OPEN falters about once in 29 seconds, for a second and a half: dips (to a quarter at the least), not
           blackouts, each change eased over a twentieth of a second.
           NOTE: the steadying does NOT soften changes like these. It holds each pixel's history within the range of that
           pixel's neighbours this frame, so a sign that drops out is gone in a frame. Easing must be done here. (8.183's notes
           said the steadying turned the drop-outs into dips; that was wrong.)
         · The television: its light changes at each cut of its picture, every third of a second to three seconds, in the cool
           colours of a screen, now and then a warm one; eased, never a blink.
         · The street lamp by the car: its glare swells and settles by a few per cent, slowly ("a very slight breathing").
       None of it is in the still pictures. ── */
    { const hsh = x => { const q = Math.sin(x * 127.1 + 31.7) * 43758.5453; return q - Math.floor(q); }, ease = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
      const CH = { lo:.58, step:.36, ramp:.3, hold:2.6, fade:.9, rest:.7 }, NC = flick.chase.length; CH.off = (NC - 1) * CH.step + CH.ramp + CH.hold; CH.period = CH.off + CH.fade + CH.rest;
      /* (the round is timed so the live picture starts with every band lit and holding, as in the still it fades in over) */
      flick.chase.forEach(e => { let k = -1, best = .4; rings.forEach((q, i) => { const d = Math.abs(q.c[1] - e.y); if (d < best){ best = d; k = i; } }); e.ri = k; if (k >= 0) e.g0 = glowU.uRingC.value[k].clone(); e.lv = 1; });
      const chaseAt = (t, i) => { const u = (((t - T_STILL + CH.off - CH.hold) % CH.period) + CH.period) % CH.period; return CH.lo + (1 - CH.lo) * ease((u - i * CH.step) / CH.ramp) * (1 - ease((u - CH.off) / CH.fade)); };
      const dip = (t, per, seed) => { const n = Math.floor(t / per), u = t - (n + hsh(n + seed) * (1 - 1.8 / per)) * per; return u < 0 || u > 1.5 ? 1 : u < .3 ? .3 : u < .48 ? 1 : u < .95 ? .25 : u < 1.08 ? .85 : u < 1.3 ? .4 : 1; };
      /* (2026-11-29, the owner: "you shouldn't be able to see much, just the light in window maybe periodically cycling through different
         noise patterns with random cuts. The light could also come from one corner ... quite subtle so its not distracting". The cuts
         are small now: a cool light that changes a little in strength and in the pattern it throws, every half second to four seconds,
         each change eased over a tenth of a second or so) */
      const TVK = .9, TV = (() => { const r = rnd(77), P = [[.42, .55, 1], [.5, .6, 1], [.38, .5, .95], [.55, .62, 1], [.46, .52, 1]], segs = []; let t0 = 0;
        for (let i = 0; i < 64; i++){ segs.push([t0, P[(r() * P.length) | 0], .75 + .25 * r(), r() * 60]); t0 += .5 + 3.5 * r() * r(); } return { segs, len:t0 }; })();
      const tvAt = t => { const u = ((t % TV.len) + TV.len) % TV.len, S = TV.segs; let lo = 0, hi = S.length - 1; while (lo < hi){ const m = (lo + hi + 1) >> 1; if (S[m][0] <= u) lo = m; else hi = m - 1; } return S[lo]; };
      const tvC = new T.Color(), tvT = new T.Color(), g0 = LAMP1.glare ? LAMP1.glare.material.opacity : 0; let lt = null, ob = 1;
      let tvSeg = null;
      if (flick.tv){ const q = tvAt(40); tvC.setRGB(q[1][0], q[1][1], q[1][2]).multiplyScalar(q[2] * TVK); flick.tv.value.copy(tvC); flick.tvp.value.set(q[3], q[3], 1); tvSeg = q; }
      ticks.push(t => { if (STILL) return; const dt = lt == null ? 1 : clamp(t - lt, 0, .5); lt = t;
        flick.chase.forEach((e, i) => { const v = chaseAt(t, i); if (Math.abs(v - e.lv) < 1e-3) return; e.lv = v; e.mat.color.copy(e.c0).multiplyScalar(v); if (e.ri >= 0) glowU.uRingC.value[e.ri].copy(e.g0).multiplyScalar(v); });
        if (flick.open){ ob += (dip(t, 29, 5.3) - ob) * (1 - Math.exp(-dt / .05)); flick.open.material.color.setScalar(2.3 * ob); }
        if (flick.tv){ const q = tvAt(t); tvT.setRGB(q[1][0], q[1][1], q[1][2]).multiplyScalar(q[2] * TVK); tvC.lerp(tvT, 1 - Math.exp(-dt / .12)); flick.tv.value.copy(tvC);
          const P3 = flick.tvp.value; if (q !== tvSeg){ tvSeg = q; P3.x = P3.z > .5 ? P3.y : P3.x; P3.y = q[3]; P3.z = 0; } P3.z += (1 - P3.z) * (1 - Math.exp(-dt / .12)); }
        if (LAMP1.glare) LAMP1.glare.material.opacity = g0 * (1 + .05 * Math.sin(t * 2 * Math.PI / 5.3) + .02 * Math.sin(t * 2 * Math.PI / 2.1 + 1.3)); });
      update = t => { for (const f of ticks) f(t); }; }
  }

  if (kind === 'shoreA' || kind === 'shoreB'){
    /* the quiet one: the sun on the sea to one side, one palm leaning in from the other */
    const sgn = kind === 'shoreA' ? -1 : 1;
    sunDir = DIR(sgn * .3, .055); sunR = 112; look.fogNear = 100; look.fogFar = 1000; look.seaRip = 1.15;
    makeSea(3000, 1.1);
    islet(-sgn * 13, -31, 11, 5.5, 1.3, kind === 'shoreA' ? 71 : 73);
    palm(2, -sgn * 11.3, -31, 1.02, sgn < 0 ? Math.PI : 0);          // leaning towards the sun; still (fine leaflets on the move would only shimmer)
    cams = { L:{ pos:[0, 3.4, 22], at:[sgn * 26, 9, -200], fov:36 }, P:{ pos:[-sgn * 14, 3.4, 30], at:[sgn * 32.4, 10, -200], fov:60 } };
  }

  /* ═══ the bloom, and the last pass: tone, a slight vignette, grain ═══ */
  const qg = keep(new T.BufferGeometry());
  qg.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); qg.setAttribute('uv', new T.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
  const quad = new T.Mesh(qg); quad.frustumCulled = false;
  const pscene = new T.Scene(); pscene.add(quad); const pcam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const pass = (frag, u, o) => keep(new T.ShaderMaterial(Object.assign({ uniforms:u, vertexShader:QUAD_V, fragmentShader:frag, depthTest:false, depthWrite:false }, o || {})));
  const mainRT = keep(new T.WebGLRenderTarget(2, 2, { type:RT_TYPE, samples:RT_SAMPLES, depthBuffer:true }));      // (RT_TYPE, RT_SAMPLES: what this device can draw into; see bufOk)
  const LV = [2, 4, 8, 16].map(() => keep(new T.WebGLRenderTarget(2, 2, { type:RT_TYPE, depthBuffer:false })));
  /* steadying (TAA_F), in every scene but the road (it moves too fast to fold frames together) and never in a still */
  /* each frame's share. On a computer .06: about the last sixteen frames are in the picture, one whole round of the sixteen places
     (at a tenth, a lit window's edge still twinkled). On a phone or tablet half that: there the picture is drawn smaller and
     without the smoothed edges a computer gets (SMALL: no multisampling), so everything small and lit (far windows, the sign, lamp
     heads, stars) is about a pixel across and twinkled twice as much. Measured on a phone-sized picture, 2026-11-23: the busiest
     parts of the street went from 0.70 to 0.42 levels a frame, of the bay from 0.77 to 0.41, for 3 to 6 per cent less crispness. */
  const TAA = !STILL && kind !== 'drive', TAA_K = SMALL ? .04 : .06;      /* (2026-11-29: the ghosting the owner saw came from the clamp, not from this: see TAA_F. Tried at .1 and .07: the palm's crown twinkled a fifth to a half more, measured with the scene held still) */
  let jitX = 0, jitY = 0;                                     // this frame's shift, for the mirror to undo
  const histRT = TAA ? [0, 1].map(() => keep(new T.WebGLRenderTarget(2, 2, { type:RT_TYPE, depthBuffer:false }))) : [];
  const halton = (i, b) => { let f = 1, r = 0; while (i > 0){ f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
  const JIT = Array.from({ length:16 }, (_, i) => [halton(i + 1, 2) - .5, halton(i + 1, 3) - .5]);
  let taaN = 0, taaI = 0;                                     // frames folded in since the last fresh start; which history is the latest
  const preM = pass(PRE_F, { tSrc:{ value:null }, uTx:{ value:new T.Vector2() }, uThr:{ value:hdr ? 1 : .8 }, uKnee:{ value:.5 } });
  const downM = pass(DOWN_F, { tSrc:{ value:null }, uTx:{ value:new T.Vector2() } });
  const upM = pass(UP_F, { tSrc:{ value:null }, uTx:{ value:new T.Vector2() }, uW:{ value:.75 } }, { blending:T.AdditiveBlending, transparent:true });       // uW < 1: the widest halo is the faintest
  const compU = { tScene:{ value:mainRT.texture }, tBloom:{ value:LV[0].texture }, uBloom:{ value:.6 }, uExp:{ value:1 }, uGrain:{ value:1.5 / 255 }, uSeed:{ value:0 }, uVig:{ value:STILL ? 0 : .55 }, uSide:{ value:new T.Vector2(1, 0) }, uSideM:{ value:new T.Vector2(1, 0) } };      /* (no vignette in a still: the stylesheet lays the same one over it, centred on the window, as the live picture's is) */
  const compM = pass(COMP_F, compU);
  const taaM = pass(TAA_F, { tCur:{ value:mainRT.texture }, tHist:{ value:null }, uTx:{ value:new T.Vector2() }, uK:{ value:1 }, uCl:{ value:look.taaClip || 1.6 } });      /* (uCl: how many standard deviations the history may stray. A scene can allow more: look.taaClip) */
  /* ═══ SEP: in a steadied scene the sky and the sun are drawn on their own, unshifted and not steadied, and the steadied picture
     goes over them by its alpha (the owner, 2026-11-29: "the bands on the sun occasionally blurring together"). The sun keeps its
     own smoothed edges, and its bands stay crisp as they rise; whatever stands in front of it (the city, the palms) is steadied as
     before and covers it by how much of each pixel it covers. The mirror still sees the sky and the sun (wrapMirror, below).
     What blends by adding light must then leave alpha alone (alphaKeep), or a glow over the sky would hide the sky.
     BAKE: the street's camera never moves, and most of it never changes. What does not (STAT: the buildings, the shop, the car,
     the lamps, the city, the plaza's furniture...) is drawn once, larger than the screen and brought down, with its depth; each
     frame draws only what moves or blends (DYN: the wet ground and its mirror, the palms, the cinema and its marquee, the
     television's window; TRANS: glows, pools of light, glass, signs), and lays the baked picture in where it is nearer. The baked
     layer holds still, crisp and unshifted, so it needs no steadying. Made again on a resize (and so on a step down in quality),
     and on a change of mode. ═══ */
  const SEP = TAA, BAKE = SEP && kind === 'street';
  const bgScene = new T.Scene(), bgSky = new T.Mesh(skyGeo, skyMat), bgSun = new T.Mesh(sunGeo, sunMat); bgSky.frustumCulled = bgSun.frustumCulled = false; bgSky.renderOrder = -2; bgSun.renderOrder = -1; bgScene.add(bgSky, bgSun);
  const flatRT = (o) => keep(new T.WebGLRenderTarget(2, 2, Object.assign({ type:RT_TYPE, depthBuffer:false }, o || {})));
  const bgRT = SEP ? flatRT() : null, combRT = SEP ? flatRT() : null, bakeC = BAKE ? flatRT() : null, bakeD = BAKE ? flatRT({ type:T.UnsignedByteType, minFilter:T.NearestFilter, magFilter:T.NearestFilter }) : null;
  const combM = pass(COMB_F, { tA:{ value:null }, tB:{ value:null } });
  const bakeCM = pass(BAKE_C_F, { tC:{ value:null }, uO:{ value:new T.Vector2() } }), bakeDM = pass(BAKE_D_F, { tD:{ value:null }, uO:{ value:new T.Vector2() } });
  const bakeM = pass(BAKE_F, { tC:{ value:bakeC && bakeC.texture }, tD:{ value:bakeD && bakeD.texture } }, { depthTest:true, depthWrite:true, transparent:true, blending:T.CustomBlending, blendSrc:T.OneFactor, blendDst:T.OneMinusSrcAlphaFactor });
  const STAT = [], DYN = [], TRANS = [];
  const showAll = on => { for (const o of STAT) o.visible = on; };
  let bakeDirty = true, shDirty = true; const bakeCam = [new T.Matrix4(), new T.Matrix4()];      /* (shDirty: a scene's shadows, look.shadows, to be drawn again: the street's car moves with the window) */      /* (the camera it was baked from: if it is not where it was, bake again) */
  if (SEP){
    scene.traverse(o => { if (!(o.isMesh || o.isSprite || o.isPoints || o.isLine) || o === sky || o === sun) return;
      const ms = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of ms) if (m.blending === T.AdditiveBlending){ m.blending = T.CustomBlending; m.blendEquation = T.AddEquation; m.blendSrc = T.SrcAlphaFactor; m.blendDst = T.OneFactor; m.blendSrcAlpha = T.ZeroFactor; m.blendDstAlpha = T.OneFactor; }      /* alphaKeep */
      if (!BAKE) return;
      if (ms.some(m => m.transparent || m.blending !== T.NormalBlending || m.depthWrite === false)){ TRANS.push(o); for (const m of ms) m.transparent = true; }      /* (all of them drawn after the baked layer: see bakeQuad) */
      else if (o.userData.dyn || ms.some(m => m.userData && m.userData.dyn)) DYN.push(o); else STAT.push(o); });
    /* the mirror (drawn from inside the frame's own drawing, when the wet ground's turn comes) sees everything: the sky and the sun,
       and in the street what is baked and what blends */
    if (sea && sea.isReflector){ const inner = sea.onBeforeRender;
      sea.onBeforeRender = function(r, s, c){ sky.visible = true; sun.visible = sunR > 0; showAll(true); if (bakeQuad) bakeQuad.visible = false;
        inner.call(this, r, s, c); sky.visible = sun.visible = false; showAll(false); if (bakeQuad) bakeQuad.visible = true; }; }
    if (BAKE) showAll(false);
  }
  /* the baked layer goes into the frame's own drawing: a quad over the whole picture, drawn after everything solid that moves and
     before everything that blends (the first of the transparent things), where the baked depth is nearer. One drawing a frame
     (three drawings into the same multisampled picture cost a resolve each) */
  const bakeQuad = BAKE ? new T.Mesh(qg, bakeM) : null;
  if (bakeQuad){ bakeQuad.frustumCulled = false; bakeQuad.renderOrder = -100; scene.add(bakeQuad); }
  /* the bake: drawn larger than the screen (up to twice each way), four times, each a quarter of a pixel off the last, and the four
     averaged (thin things, a kerb's bevel, a frame's edge, came out as dots from one drawing); its depth from the first; then
     brought down to the screen's size */
  const accM = pass('uniform sampler2D tC; varying vec2 vUv;\n' + SANE + 'void main(){ vec4 c = texture2D(tC, vUv); gl_FragColor = vec4(min(sane(c.rgb), vec3(3.)), c.a) * .25; }', { tC:{ value:null } }, { blending:T.CustomBlending, blendSrc:T.OneFactor, blendDst:T.OneFactor, transparent:true });      /* (each reading made sane and held under 3: a glint caught by one drawing, on a tower's edge, would otherwise stay in the picture for good) */
  const bakeIt = () => { bakeDirty = false;
    const k = Math.min(2, Math.sqrt(4.5e6 / Math.max(1, W * H))), bw = Math.max(2, Math.round(W * k)), bh = Math.max(2, Math.round(H * k));
    const rt = new T.WebGLRenderTarget(bw, bh, { type:RT_TYPE, depthBuffer:true, depthTexture:new T.DepthTexture(bw, bh) }), acc = new T.WebGLRenderTarget(bw, bh, { type:RT_TYPE, depthBuffer:false });
    sky.visible = sun.visible = bakeQuad.visible = false; for (const o of DYN) o.visible = false; for (const o of TRANS) o.visible = false; showAll(true);
    renderer.setRenderTarget(acc); renderer.setClearColor(0x000000, 0); renderer.clear();
    [[-.25, -.25], [.25, -.25], [-.25, .25], [.25, .25]].forEach(([jx, jy], i) => {
      view(jx / k, jy / k);
      renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(scene, camera);
      if (!i){ bakeDM.uniforms.tD.value = rt.depthTexture; bakeDM.uniforms.uO.value.set(.25 * k / bw, .25 * k / bh); blit(bakeDM, bakeD); }
      accM.uniforms.tC.value = rt.texture; blit(accM, acc); });
    view(0, 0);
    showAll(false); for (const o of DYN) o.visible = true; for (const o of TRANS) o.visible = true; sky.visible = bakeQuad.visible = true; sun.visible = sunR > 0;
    bakeCM.uniforms.tC.value = acc.texture; bakeCM.uniforms.uO.value.set(.25 * k / bw, .25 * k / bh); blit(bakeCM, bakeC);
    rt.depthTexture.dispose(); rt.dispose(); acc.dispose(); taaN = 0; bakeCam[0].copy(camera.matrixWorld); bakeCam[1].copy(camera.projectionMatrix); };
  const blit = (m, target) => { quad.material = m; renderer.setRenderTarget(target); renderer.render(pscene, pcam); };
  const bloom = src => {
    preM.uniforms.tSrc.value = src; preM.uniforms.uTx.value.set(.5 / mainRT.width, .5 / mainRT.height);
    renderer.setRenderTarget(LV[0]); renderer.clear(); blit(preM, LV[0]);
    for (let i = 1; i < LV.length; i++){ downM.uniforms.tSrc.value = LV[i - 1].texture; downM.uniforms.uTx.value.set(.5 / LV[i - 1].width, .5 / LV[i - 1].height); blit(downM, LV[i]); }
    for (let i = LV.length - 1; i > 0; i--){ upM.uniforms.tSrc.value = LV[i].texture; upM.uniforms.uTx.value.set(.5 / LV[i].width, .5 / LV[i].height); blit(upM, LV[i - 1]); }
  };

  /* ═══ the camera: one framing for a wide screen, one for a tall one, and in between; or, where a scene has to keep particular
     things in the picture whatever the screen's shape (the street), its own account of where to stand for each shape (look.cam) ═══ */
  let W = 2, H = 2;
  /* a still's camera, at its shape A (the stills are the framings: FRAMES at the top) */
  const anchorCam = A => {
    if (look.cam) return Object.assign({ shift:0 }, look.cam(A));
    const k = clamp((A - .56) / (1.6 - .56), 0, 1), L = cams.L, P = cams.P, Wc = cams.W || L, kw = cams.W ? clamp((A - 1.78) / (2.8 - 1.78), 0, 1) : 0;      // W: a framing for a very wide window, if the scene has one
    const f = i => [lerp(lerp(P.pos[i], L.pos[i], k), Wc.pos[i], kw), lerp(lerp(P.at[i], L.at[i], k), Wc.at[i], kw)];
    return { pos:[0, 1, 2].map(i => f(i)[0]), at:[0, 1, 2].map(i => f(i)[1]), fov:lerp(lerp(P.fov, L.fov, k), Wc.fov, kw), shift:look.shift ? look.shift(A) : 0 };      /* (look.shift: a scene moves its picture sideways, a share of its width, to the right) */
  };
  /* this window's part of its still's view (fit, on every resize): the still's camera (FC) and the part, in the canvas's pixels (FV) */
  let FC = null; const FV = { fw:2, fh:2, ox:0, oy:0 };
  const view = (jx, jy) => camera.setViewOffset(FV.fw, FV.fh, FV.ox + (jx || 0), FV.oy + (jy || 0), W, H);      /* (jx, jy: the steadying's fraction of a pixel) */
  const fit = () => {
    const bw = canvas.clientWidth || innerWidth, bh = canvas.clientHeight || innerHeight;      // the box the still is laid in (100vw x 100lvh, as the canvas)
    const f = STILL ? null : frRule(kind), s = STILL ? ANCHOR : f.s, A = ANCHORS(kind)[s] || bw / bh;
    const c = anchorCam(A), g = STILL ? { sw:bw, sh:bh, x:0, y:0 } : frLay(f, A, bw, bh, c.shift), kx = W / bw, ky = H / bh;
    FC = Object.assign(c, { A, s, g, bw });
    FV.fw = g.sw * kx; FV.fh = g.sh * ky; FV.ox = (g.x - FC.shift * g.sw) * kx; FV.oy = g.y * ky;
    /* the street's far sides fade to dark past the owner's own view (look.sideA): in the WIDE still's picture, from the edges of the
       2.85 : 1 view to its own edges, so the live picture fades just where its still does (uSide; uSideM: the window into the still) */
    if (look.sideA){ const on = A > 3; compU.uSide.value.set(Math.min(.999, look.sideA / A), on ? .95 : 0); compU.uSideM.value.set(bw / g.sw, g.x / g.sw); }
  };
  const frame = () => {
    if (!FC) fit();
    camera.position.set(FC.pos[0], FC.pos[1], FC.pos[2]); camera.fov = FC.fov; camera.aspect = FC.A;
    if (sea && sea.material.uniforms && sea.material.uniforms.uCot) sea.material.uniforms.uCot.value = (FV.fh / H) / Math.tan(camera.fov * Math.PI / 360);      /* (as for this window's part of the view) */
    view(0, 0);
    camera.lookAt(FC.at[0], FC.at[1], FC.at[2]);
  };

  /* ═══ dusk or night ═══ */
  const setMode = dk => {
    const d = dk ? DAY.night : DAY.dusk;
    skyU.uTop.value.set(d.top); skyU.uMid.value.set(d.mid); skyU.uHor.value.set(d.hor); skyU.uGlow.value.set(d.glow); skyU.uStars.value = d.stars; skyU.uHz.value.fromArray(d.haze || [14, .2, 7, .45]); skyU.uSkyY.value = look.skyY || 1; skyU.uHz.value.y *= look.haze == null ? 1 : look.haze; skyU.uHz.value.w *= (look.haze == null ? 1 : look.haze) * (look.hazeSun || 1);
    skyU.uSun.value.copy(sunDir);
    sunU.uTop.value.set(d.sunTop); sunU.uBot.value.set(d.sunBot); sunU.uMid.value.set(d.sunMid || d.sunTop).lerp(d.sunMid ? sunU.uMid.value : sunU.uBot.value, d.sunMid ? 0 : .5); sunU.uRim.value.set(d.sunRim || d.sunBot); sunU.uI.value = d.sunI; sunU.uHalo.value = d.sunHalo == null ? .5 : d.sunHalo; sun.visible = sunR > 0;
    fog.color.set(d.fog); fog.near = look.fogNear; fog.far = look.fogFar;
    light.color.set(d.light); light.intensity = d.lightI; light.position.copy(sunDir).multiplyScalar(200);
    if (look.sunKey){ light.color.copy(look.sunKey.c); light.intensity = look.sunKey.i; light.position.copy(look.sunKey.L).multiplyScalar(200); }      /* (a scene's own key light: the street's low sun, warm, from look.sunKey.L) */
    hemi.color.set(d.hemiTop); hemi.groundColor.set(d.hemiBot); hemi.intensity = d.hemiI * (look.hemi == null ? 1 : look.hemi);
    for (const m of neonMats){ m.color.set(d.neon).multiplyScalar(d.neonI * m.userData.k); }
    scene.traverse(o => { if (o.material && o.material.userData && o.material.userData.pale) o.material.color.set('#ffd9ec').multiplyScalar(dk ? .9 : 1.1); });
    if (pal.win) pal.win.value.set(look.win || (dk ? '#ff4fb4' : '#ffb27a')).multiplyScalar((dk ? 2.2 : 1.1) * (look.winK || 1));      /* (look.win: a scene's own colour for the city's windows; the street's are yellow) */
    if (pal.edge) pal.edge.value.set(d.neon).multiplyScalar(dk ? 2.4 : 1.8);
    if (pal.grid) pal.grid.value.set(dk ? '#9a3cff' : '#ff5fae').multiplyScalar(dk ? .9 : .6);
    if (pal.floor){ pal.floor.uGrid.value.set('#ff2a9c').multiplyScalar(dk ? 2.4 : 2.0); pal.floor.uRoad.value.set('#ff5fb8').multiplyScalar(dk ? 3.2 : 2.7); }
    if (pal.paint){ pal.paint.uShade.value = dk ? 1.9 : 1.4; pal.paint.uTint.value.setRGB(dk ? 1 : .72, dk ? 1 : .64, dk ? 1 : 1.3); }
    if (pal.crag) pal.crag.value.set(dk ? '#4d6dff' : '#6a78ff').multiplyScalar(dk ? .7 : .58);      // a third of what it was: the hills were as bright as the road
    if (sea && sea.material.uniforms && sea.material.uniforms.uDeep){
      const u = sea.material.uniforms; u.uDeep.value.set(look.deep || (dk ? '#07030e' : '#1a0a22')); u.uFog.value.set(d.fog); u.uFogR.value.set(look.fogNear, look.fogFar); u.uRip.value = look.seaRip;
    }
    scene.traverse(o => { const m = o.material; if (m && m.isMeshStandardMaterial && m.userData.env == null) m.userData.env = m.envMapIntensity; if (m && m.isMeshStandardMaterial) m.envMapIntensity = m.userData.envK ? m.userData.envK[dk ? 1 : 0] : m.userData.env * d.env; });
    compU.uBloom.value = d.bloom * look.bloom; compU.uExp.value = d.exposure * look.exp;
    placeSun(); makeEnv(); taaN = 0; bakeDirty = true;
  };
  const resize = (w, h) => {
    W = w; H = h; renderer.setSize(w, h, false);
    mainRT.setSize(w, h); histRT.forEach(rt => rt.setSize(w, h)); taaN = 0; bakeDirty = shDirty = true;
    for (const rt of [bgRT, combRT, bakeC, bakeD]) if (rt) rt.setSize(w, h);
    LV.forEach((rt, i) => rt.setSize(Math.max(1, Math.round(w / Math.pow(2, i + 1))), Math.max(1, Math.round(h / Math.pow(2, i + 1)))));
    if (sea && sea.getRenderTarget){ const rw = Math.max(64, Math.round(w * .5)), rh = Math.max(64, Math.round(h * .5)); sea.getRenderTarget().setSize(rw, rh); if (sea.material.uniforms.uRT) sea.material.uniforms.uRT.value.set(rw, rh); }
    fit(); frame(); if (look.place) look.place(); placeSun();
    /* (look.sideA: wider than this, the scene's far sides fade smoothly to dark: the street, what lies past the owner's own screen's
       view is not built for looking at; the owner, 2026-11-29: "add black bars (blended for a smooth vignette) if you go past
       3440x1440 resolution". Set in fit, in the WIDE still's own picture, so it comes on gradually as the window widens) */
  };
  const render = t => {
    renderer.info.reset();
    frame(); update(t); camera.updateMatrixWorld();
    placeSun();
    sunU.uT.value = Math.max(0, (t - T_STILL) * SUN_RISE) % 1; palmU.value = t % 3600;             /* the gaps in the sun rise (the owner asked): slowly, from where the still has them (t starts at T_STILL on each page: see create) */
    if (sea && sea.material.uniforms && sea.material.uniforms.uTime) sea.material.uniforms.uTime.value = t % 1000;
    if (look.shadows && shDirty){ shDirty = false; look.shadows(); bakeDirty = true; }
    if (BAKE && (bakeDirty || !bakeCam[0].equals(camera.matrixWorld) || !bakeCam[1].equals(camera.projectionMatrix))) bakeIt();      /* (from the unshifted camera) */
    if (SEP){ bgSky.position.copy(sky.position); bgSun.position.copy(sun.position); bgSun.quaternion.copy(sun.quaternion); bgSun.scale.copy(sun.scale); bgSun.visible = sunR > 0;
      renderer.setRenderTarget(bgRT); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(bgScene, camera); }      /* the sky and the sun, unshifted */
    if (TAA){ const j = JIT[taaN % 16]; jitX = j[0]; jitY = j[1]; view(j[0], j[1]); }      /* a fraction of a pixel off from the last frame */
    renderer.setRenderTarget(mainRT); renderer.setClearColor(0x000000, SEP ? 0 : 1); renderer.clear();
    if (SEP){ sky.visible = sun.visible = false;
      renderer.render(scene, camera);      /* (in the street: what moves and is solid, then the baked layer where it is nearer, then what blends: bakeQuad) */
      sky.visible = true; sun.visible = sunR > 0; }
    else renderer.render(scene, camera);
    let src = mainRT;
    if (TAA){ const a = histRT[taaI], b = histRT[1 - taaI], u = taaM.uniforms;
      u.tHist.value = a.texture; u.uK.value = taaN ? TAA_K : 1; u.uTx.value.set(1 / W, 1 / H); blit(taaM, b); taaI = 1 - taaI; taaN++; src = b; }
    if (SEP){ combM.uniforms.tA.value = src.texture; combM.uniforms.tB.value = bgRT.texture; blit(combM, combRT); src = combRT; }
    /* what is drawn over the steadied picture (the street's moths): small things that move a pixel or more a frame. Folded in with
       the rest, each would be held at a sixteenth of its brightness, i.e. not there. Drawn from the unshifted camera */
    if (overlay && TAA){ view(0, 0); renderer.setRenderTarget(src); renderer.render(overlay, camera); }
    compU.tScene.value = src.texture; bloom(src.texture);
    compU.uSeed.value = 0;                                      // no film grain (the owner found it noise, worst in the dark): only a still dither, a level and a half deep, so the night sky doesn't band
    blit(compM, null);
  };
  setMode(dark);
  frame();
  showAll(true); await (renderer.compileAsync ? renderer.compileAsync(scene, camera).catch(() => {}) : Promise.resolve()); if (BAKE) showAll(false);
  return {
    render, resize, mode:setMode,
    /* for measuring (STILL only): what one frame costs */
    stats(){ const i = renderer.info; return { calls:i.render.calls, triangles:i.render.triangles, lines:i.render.lines, programs:i.programs.length, geometries:i.memory.geometries, textures:i.memory.textures, size:[W, H], hdr, msaa:mainRT.samples }; },
    bench(n){ const gl = renderer.getContext(); gl.finish(); const t0 = performance.now(); for (let i = 0; i < n; i++) render(40 + i / 30); gl.finish(); return (performance.now() - t0) / n; },
    dispose(){
      try { dispose.forEach(o => o && o.dispose && o.dispose()); if (envRT) envRT.dispose(); pmrem.dispose();
        scene.traverse(o => { if (o.isInstancedMesh) o.dispose(); }); renderer.dispose(); renderer.forceContextLoss(); } catch {}
    }
  };
}

/* ═══════════════ the scene fx.js drives ═══════════════ */
FX.scenes.synth = {
  /* (29 November 2026, the owner: "it still just doesn't look good, I think it could be missing antialiasing". The edges were
     smoothed (four samples, and the steadying across frames), but on a computer the picture was capped at 1.35 million
     pixels at one per CSS pixel, so an ultrawide drew at about half size each way and was stretched up, soft and stepped,
     and a scaled display (125%, 150%) drew under its own pixels. Now up to 1.5 per CSS pixel and 3.7 million pixels; a
     computer that can't keep up still steps itself down (fx.js, BG.q).) */
  dpr:STILL ? 2 : SMALL ? .7 : 1.5, maxPx:STILL ? 4e6 : SMALL ? 5.5e5 : 3.7e6, fps:30,
  create(canvas, env){
    /* A device that asks to save data or is short of memory keeps the stylesheet's still picture, and Three.js is never fetched.
       Reduce motion is NOT checked here: theme.js already turns Animation off for it (html[data-fx="off"], and then nothing
       below starts), and someone who switches Animation back on in Settings has said they want it. (This line used to refuse
       Reduce motion as well, so on a Mac with Reduce motion on, Synthwave stayed still whatever Settings said: 2026-11-24.) */
    if (!STILL && weak()){ FX.why = 'weak'; return null; }
    /* in a frame (the Mahjong board inside Games, a page previewed in the Theme finder) the page around it has its own
       scene, or should: a second one would only double the cost. The frame keeps the still (or, Mahjong, plain colour). */
    try { if (!STILL && (window.top !== window || env.page === 'hkmahjong')) return null; } catch { return null; }
    const kind = PAGE[env.page] || 'street';
    let e = env, st = 'idle', R = null, W = canvas.width, H = canvas.height;
    canvas.classList.add('sy-wait');
    if (STILL){ root.classList.add('sy-still'); const s = document.createElement('style'); s.textContent = 'html.sy-still body{visibility:hidden}html.sy-still .fx-bg{transition:none!important;opacity:1!important}'; document.head.appendChild(s); }
    const fail = err => { st = 'failed'; if (R) try { R.dispose(); } catch {} R = null; canvas.classList.add('sy-wait'); root.classList.remove('synth-live'); if (err){ console.warn('synth:', err && err.message || err); FX.why = 'failed'; if (STILL) window.__synthErr = String(err && err.stack || err); } };      // (FX.why: Settings says the background couldn't start)
    canvas.addEventListener('webglcontextlost', ev => { ev.preventDefault(); fail('context lost'); }, { once:true });
    /* The scene's clock starts at the still's moment (T_STILL) when the live picture is first drawn, so it fades in over the still
       with everything where the still has it, and goes on from there. And it fades in only once a few frames are drawn: the first
       is not yet steadied (TAA), and its fine edges would shimmer as it came in. (fx.js's own clock, FX.now, runs on across
       pages, but this scene is made new on every page, over a still taken at T_STILL.) */
    let t0 = null, drawn = 0;
    const clock = t => STILL ? STILL_T : T_STILL + (t0 == null ? (t0 = t, 0) : t - t0);
    const shown = () => { if (++drawn !== (kind === 'drive' ? 2 : 8)) return; requestAnimationFrame(() => { if (R){ canvas.classList.remove('sy-wait'); root.classList.add('synth-live'); } }); };
    const start = () => {
      if (st !== 'idle') return; st = 'loading';
      build(canvas, kind, e.dark).then(r => {
        if (st !== 'loading'){ r.dispose(); return; }
        R = r; st = 'ready'; R.resize(W, H);
        R.render(clock(FX.now()));
        if (STILL){ window.__synthStats = () => R && R.stats(); window.__synthBench = n => R && R.bench(n || 20);
          requestAnimationFrame(() => { canvas.classList.remove('sy-wait'); root.classList.add('synth-live'); window.__synthReady = true; }); }
        else shown();
      }, fail);
    };
    if (e.animate || STILL) start();
    return {
      frame(t){ if (R) try { R.render(clock(t)); if (!STILL) shown(); } catch (err) { fail(err); } },
      resize(w, h){ W = w; H = h; if (R) R.resize(w, h); },
      env(n){ const was = e; e = n; if ((n.animate || STILL) && st === 'idle') start(); if (R && n.dark !== was.dark) R.mode(n.dark); },
      dispose(){ st = 'gone'; if (R) R.dispose(); R = null; root.classList.remove('synth-live'); }
    };
  }
};
})();
