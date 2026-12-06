/* Vectorheart's margins: writes each page's pictures into images/vh and the block of rules that points at them into
   skins/vector.css (between the markers ⟪vh-ground⟫ and ⟪/vh-ground⟫).
   The pictures are flat print, as the owner's references are: bundles of thick bars with rounded or square-cut ends
   sweeping across at the page's angle (45 or 60 degrees), some stepping sideways like circuit traces; thin rules and
   outline echoes riding alongside; a few lines crossing at the other angle; rows of solid and outline circles; halftone
   and hatched fields; a hex grid or an equaliser row on some pages; a big rounded wordmark along a bar on one side
   and the page's number, huge and solid, on the other; label plates
   with barcodes and serials. Volume comes from layering, overlap and scale (big bars over small, ink over colour over
   grey), never from shading.
   Each side is one composition 2000 x 2000 units: x = 0 is the window's edge for the left side (2000 for the right), x
   grows towards the column; y runs from -1000 to 1000 with the window's foot at 1000. The stylesheet draws it at the
   window's height for 1000 units (but no more than 1300px for 1000, so a tall window doesn't blow it up), anchored to the
   edge and the foot, and cuts it off where the column starts: a laptop sees the outer slice, an ultrawide nearly all of it,
   a tall window the part above. And a strip (1600 x 60 units) for narrow windows, along the top.
   usage: node tools/vector/gen.mjs [preview]
   ("preview" also writes vh-preview.html into the current folder: every page at six window sizes. Keep it out of the repo.)
   Change V below whenever the pictures change, so browsers fetch the new ones. */
import fs from 'node:fs';
const ROOT = new URL('../../', import.meta.url);
const CSS = new URL('skins/vector.css', ROOT);

/* colour roles: r signal, k ink, w paper (the panels' white), g the grey plane, d the halftone's dots, b the ground */
const PAL = {
  light: { r:'#e0262b', k:'#141414', w:'#fbfaf6', g:'#c9c4b8', d:'#6f6a60', b:'#e4e0d6' },
  dark:  { r:'#ff6b1c', k:'#f2ecdf', w:'#0a1031', g:'#2a44a6', d:'#8597de', b:'#142062' }
};
const f = n => +(+n).toFixed(1);
const rad = a => a * Math.PI / 180;
const rect = (x, y, w, h, c) => `<rect x='${f(x)}' y='${f(y)}' width='${f(w)}' height='${f(h)}' fill='${c}'/>`;
const poly = (pts, c) => `<path d='M${pts.map(p => f(p[0]) + ' ' + f(p[1])).join('L')}Z' fill='${c}'/>`;
/* concentric rings: centre, inner radius, count, step, stroke; dot: a solid centre of that radius */
const rings = (cx, cy, r0, n, step, sw, c, dot, dc) => { let s = `<g fill='none' stroke='${c}' stroke-width='${sw}'>`;
  for (let i = 0; i < n; i++) s += `<circle cx='${f(cx)}' cy='${f(cy)}' r='${f(r0 + i * step)}'/>`;
  s += '</g>'; if (dot) s += `<circle cx='${f(cx)}' cy='${f(cy)}' r='${dot}' fill='${dc || c}'/>`; return s; };
/* a stack of chevrons pointing along `dir` (0 right, -90 up), n of them, `size` across, `gap` apart, arm thickness t */
const chev = (cx, cy, dir, n, size, gap, t, c) => { let s = `<g transform='translate(${f(cx)} ${f(cy)}) rotate(${f(dir)})' fill='${c}'>`;
  const h = size / 2, d = h * .9;
  for (let i = 0; i < n; i++){ const x = i * gap - (n - 1) * gap / 2;
    s += `<path d='M${f(x - d)} ${f(-h)}L${f(x - d + t)} ${f(-h)}L${f(x + t)} 0L${f(x - d + t)} ${f(h)}L${f(x - d)} ${f(h)}L${f(x)} 0Z'/>`; }
  return s + '</g>'; };
/* a barcode: bars of 1 to 4 units from a fixed seed */
const barcode = (x, y, w, h, c, seed) => { let s = `<g fill='${c}'>`, xx = x, r = Math.abs(seed | 0) % 233280 || 7;
  const rnd = () => (r = (r * 9301 + 49297) % 233280) / 233280;
  while (xx < x + w){ const bw = 1 + Math.floor(rnd() * 4) * 1.6; if (xx + bw > x + w) break; s += `<rect x='${f(xx)}' y='${f(y)}' width='${f(bw)}' height='${f(h)}'/>`; xx += bw + 1.4 + Math.floor(rnd() * 3) * 1.4; }
  return s + '</g>'; };
/* a seven-segment readout: digits and dashes, each `h` tall */
const SEG = { 0:'abcdef', 1:'bc', 2:'abged', 3:'abgcd', 4:'fgbc', 5:'afgcd', 6:'afgedc', 7:'abc', 8:'abcdefg', 9:'abcdfg', '-':'g', ' ':'' };
const seven = (x, y, str, h, c) => { const w = h * .52, t = h * .13; let s = `<g fill='${c}'>`;
  [...String(str)].forEach((ch, i) => { const X = x + i * (w + t * 2.2), m = y + h / 2 - t / 2;
    const S = { a:[X + t, y, w - 2 * t, t], b:[X + w - t, y + t, t, h / 2 - t * 1.5], c:[X + w - t, m + t, t, h / 2 - t * 1.5], d:[X + t, y + h - t, w - 2 * t, t],
      e:[X, m + t, t, h / 2 - t * 1.5], f:[X, y + t, t, h / 2 - t * 1.5], g:[X + t, m, w - 2 * t, t] };
    [...(SEG[ch] || '')].forEach(k => { const q = S[k]; s += `<rect x='${f(q[0])}' y='${f(q[1])}' width='${f(q[2])}' height='${f(q[3])}'/>`; }); });
  return s + '</g>'; };
/* a label plate: a block with a barcode and a serial on it (x, y its top left) */
const plate = (x, y, w, h, c, ink, serial, seed) => rect(x, y, w, h, c) + barcode(x + 6, y + 6, w * .44, h - 12, ink, seed) + seven(x + w * .44 + 16, y + h * .22, serial, h * .56, ink);
const checker = (x, y, cols, rows, sz, c) => { let s = `<g fill='${c}'>`; for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) if ((i + j) % 2 === 0) s += `<rect x='${f(x + i * sz)}' y='${f(y + j * sz)}' width='${sz}' height='${sz}'/>`; return s + '</g>'; };

/* ── a display alphabet for the wordmarks: strokes on a 4 x 6 grid (no font: these are pictures, and a picture can't load a
      web font). Drawn with round ends and joins, a heavy ink stroke with a lighter one inside it, so the letters come out
      bold, rounded and outlined, like a flyer's custom wordmark. [advance width, ...polylines] ── */
const GLYPH = {
  A:[4, [[0,6],[0,1],[1,0],[3,0],[4,1],[4,6]], [[0,3.4],[4,3.4]]], B:[4, [[0,0],[3,0],[4,1],[4,2],[3,3],[4,4],[4,5],[3,6],[0,6],[0,0]], [[0,3],[3,3]]],
  C:[4, [[4,1],[3,0],[1,0],[0,1],[0,5],[1,6],[3,6],[4,5]]], D:[4, [[0,0],[3,0],[4,1],[4,5],[3,6],[0,6],[0,0]]],
  E:[4, [[4,0],[0,0],[0,6],[4,6]], [[0,3],[3,3]]], F:[4, [[4,0],[0,0],[0,6]], [[0,3],[3,3]]],
  G:[4, [[4,1],[3,0],[1,0],[0,1],[0,5],[1,6],[3,6],[4,5],[4,3],[2,3]]], H:[4, [[0,0],[0,6]], [[4,0],[4,6]], [[0,3],[4,3]]],
  I:[0, [[0,0],[0,6]]], K:[4, [[0,0],[0,6]], [[4,0],[4,1],[2,3],[0,3]], [[2,3],[4,5],[4,6]]], L:[4, [[0,0],[0,6],[4,6]]], M:[4, [[0,6],[0,0],[2,2],[4,0],[4,6]]], N:[4, [[0,6],[0,0],[4,4],[4,0],[4,6]]],
  O:[4, [[1,0],[3,0],[4,1],[4,5],[3,6],[1,6],[0,5],[0,1],[1,0]]], P:[4, [[0,6],[0,0],[3,0],[4,1],[4,2],[3,3],[0,3]]],
  R:[4, [[0,6],[0,0],[3,0],[4,1],[4,2],[3,3],[0,3]], [[2,3],[4,5],[4,6]]], S:[4, [[4,1],[3,0],[0,0],[0,3],[4,3],[4,6],[1,6],[0,5]]],
  T:[4, [[0,0],[4,0]], [[2,0],[2,6]]], U:[4, [[0,0],[0,5],[1,6],[3,6],[4,5],[4,0]]], V:[4, [[0,0],[0,4],[2,6],[4,4],[4,0]]],
  W:[4, [[0,0],[0,6],[2,4],[4,6],[4,0]]], Y:[4, [[0,0],[0,2],[2,4],[4,2],[4,0]], [[2,4],[2,6]]],
  0:[4, [[1,0],[3,0],[4,1],[4,5],[3,6],[1,6],[0,5],[0,1],[1,0]], [[1,5],[3,1]]], 1:[2, [[0,1],[1,0],[1,6]]],
  2:[4, [[0,1],[1,0],[3,0],[4,1],[4,2],[0,6],[4,6]]], 3:[4, [[0,0],[4,0],[2,2.6],[3,2.6],[4,3.6],[4,5],[3,6],[0,6]]],
  4:[4, [[3,6],[3,0],[0,4],[4,4]]], 5:[4, [[4,0],[0,0],[0,3],[3,3],[4,4],[4,5],[3,6],[0,6]]], 6:[4, [[4,0],[1,0],[0,1],[0,5],[1,6],[3,6],[4,5],[4,4],[3,3],[0,3]]],
  7:[4, [[0,0],[4,0],[4,1],[1,6]]], 8:[4, [[1,0],[3,0],[4,1],[4,2],[3,3],[4,4],[4,5],[3,6],[1,6],[0,5],[0,4],[1,3],[0,2],[0,1],[1,0]], [[1,3],[3,3]]],
  9:[4, [[0,6],[3,6],[4,5],[4,1],[3,0],[1,0],[0,1],[0,2],[1,3],[4,3]]], '-':[3, [[0,3],[3,3]]], '/':[3, [[0,6],[3,0]]]
};
function word(str, cx, cy, ang, u, p, code, measure){
  let d = '', w = 0;
  for (const ch of str){ const g = GLYPH[ch]; if (!g){ w += 3 * u; continue; }
    for (const pl of g.slice(1)) d += 'M' + pl.map(q => f(w + q[0] * u) + ' ' + f(q[1] * u - 3 * u)).join('L');
    w += (g[0] + 1.8) * u; }
  w -= 1.8 * u;
  let a = ((ang % 360) + 360) % 360; if (a > 90 && a <= 270) a -= 180;          // always readable
  const sw = u * 1.7, t = Math.max(4, u * .32);
  if (measure){ const x1 = w / 2 + (code ? u * 1.2 + code.length * u * 1.78 : 0) + sw / 2, y0 = -3 * u - sw / 2, y1 = 3 * u + sw / 2, c = Math.cos(rad(a)), s = Math.sin(rad(a));
    const box = [[-w / 2 - sw / 2, y0], [x1, y0], [-w / 2 - sw / 2, y1], [x1, y1]], xs = box.map(q => q[0] * c - q[1] * s), ys = box.map(q => q[0] * s + q[1] * c);
    return [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)]; }
  return `<g transform='translate(${f(cx)} ${f(cy)}) rotate(${f(a)}) translate(${f(-w / 2)} 0)'><g fill='none' stroke-linejoin='round' stroke-linecap='round'>` +
    `<path d='${d}' stroke='${p.k}' stroke-width='${f(sw)}'/><path d='${d}' stroke='${p.w}' stroke-width='${f(sw - 2 * t)}'/></g>` +
    (code ? seven(w + u * 1.2, -u * 3, code, u * 2.2, p.k) : '') + '</g>';
}

/* ── a side, in its own frame: x = 0 the window's edge, growing towards the column. M maps a point to the picture's
      frame (the right side is the left one's mirror image in placement), and A an angle. ── */
function frame(side){
  const X = x => side === 'l' ? x : 2000 - x;
  return { X, M:(x, y) => [X(x), y], A:a => side === 'l' ? a : 180 - a, side };
}
/* a seeded random */
const rng = seed => { let r = (seed * 7919) % 233280 || 1; return () => (r = (r * 9301 + 49297) % 233280) / 233280; };

/* ── the field: bundles of bars along one direction (the page's angle), placed side by side across the whole frame, with
      fields, crossings and marks between and over them ── */
function field(p, side, o){
  const F = frame(side), R = rng(o.seed);
  /* the local angle: drawn at o.ang on both sides (parallel) or mirrored (a V or a Λ round the page) */
  let al = side === 'l' || o.mirror ? o.ang : 180 - o.ang;
  if (Math.cos(rad(al)) < 0) al += 180;
  const ux = Math.cos(rad(al)), uy = Math.sin(rad(al)), nx = -uy, ny = ux;
  const P = (t, c) => F.M(ux * t + nx * c, uy * t + ny * c);                     // a point at t along, c across
  const corners = [[0, -1000], [2000, -1000], [0, 1000], [2000, 1000]];
  const cs = corners.map(q => q[0] * nx + q[1] * ny), ts = corners.map(q => q[0] * ux + q[1] * uy);
  const cmin = Math.min(...cs), cmax = Math.max(...cs), tmin = Math.min(...ts), tmax = Math.max(...ts);
  const A = F.A(al);
  const path = (pts, w, c, cap, join) => `<path d='M${pts.map(q => f(q[0]) + ' ' + f(q[1])).join('L')}' fill='none' stroke='${c}' stroke-width='${f(w)}' stroke-linecap='${cap}' stroke-linejoin='${join || (cap === 'round' ? 'round' : 'miter')}'/>`;
  /* a bar from t0 to t1, c across, w wide; jog: [t, shift] steps it sideways at 45 degrees to its line */
  const bar = (t0, t1, c, w, col, cap, jog) => {
    const pts = [[t0, c]];
    if (jog){ const [tj, dj] = jog; pts.push([tj, c], [tj + Math.abs(dj), c + dj], [t1, c + dj]); } else pts.push([t1, c]);
    return path(pts.map(q => P(q[0], q[1])), w, col, cap);
  };
  /* an outline echo of a straight bar (its shape drawn in a thin line) */
  const echo = (t0, t1, c, w, cap, sw, col) => { const [cx, cy] = P((t0 + t1) / 2, c), L = t1 - t0 + (cap === 'round' ? w : 0);
    return `<rect x='${f(cx - L / 2)}' y='${f(cy - w / 2)}' width='${f(L)}' height='${f(w)}' rx='${cap === 'round' ? f(w / 2) : 0}' transform='rotate(${f(A)} ${f(cx)} ${f(cy)})' fill='none' stroke='${col}' stroke-width='${sw}'/>`; };
  /* a band of the frame (t0..t1 along, c0..c1 across) filled with a colour or a pattern */
  const zone = (t0, t1, c0, c1, fill) => poly([P(t0, c0), P(t1, c0), P(t1, c1), P(t0, c1)], fill);
  /* an arrow riding a bar: tail at t0, head at t1 (its point), shaft w, the head a chevron of two arms */
  const arrowAt = (t0, t1, c, w, col, open) => { const hd = w * 2.6, [hx, hy] = P(t1, c), dir = F.A(al + (t1 < t0 ? 180 : 0));
    const sh = path([P(t0, c), P(t1 - Math.sign(t1 - t0) * w * 1.1, c)], w, col, 'butt');
    const head = open ? `<path d='M${f(-hd)} ${f(-hd)}L0 0L${f(-hd)} ${f(hd)}' fill='none' stroke='${col}' stroke-width='${f(w)}' stroke-linejoin='miter' stroke-linecap='butt'/>`
      : `<path d='M${f(-hd * 1.1)} ${f(-hd)}L${f(w * .3)} 0L${f(-hd * 1.1)} ${f(hd)}Z' fill='${col}'/>`;
    return sh + `<g transform='translate(${f(hx)} ${f(hy)}) rotate(${f(dir)})'>${head}</g>`; };
  /* a run of chevrons along the bars (pointing the way they travel), solid or outlined */
  const chevRun = (t, c, n, size, gap, th, col, outline, back) => { const [x, y] = P(t, c), dir = F.A(al + (back ? 180 : 0));
    if (!outline) return chev(x, y, dir, n, size, gap, th, col);
    let s = `<g transform='translate(${f(x)} ${f(y)}) rotate(${f(dir)})' fill='none' stroke='${col}' stroke-width='${f(Math.max(3, th * .28))}' stroke-linejoin='miter'>`;
    const h = size / 2, d = h * .9;
    for (let i = 0; i < n; i++){ const xx = i * gap - (n - 1) * gap / 2;
      s += `<path d='M${f(xx - d)} ${f(-h)}L${f(xx - d + th)} ${f(-h)}L${f(xx + th)} 0L${f(xx - d + th)} ${f(h)}L${f(xx - d)} ${f(h)}L${f(xx)} 0Z'/>`; }
    return s + '</g>'; };
  /* circles in a row along a bar: solid ink, paper with an ink ring, the signal */
  const dots = (t, c, n, r, gap) => { let s = ''; for (let i = 0; i < n; i++){ const [x, y] = P(t + i * gap, c), k = (i + (o.seed % 3)) % 3;
    s += k === 0 ? `<circle cx='${f(x)}' cy='${f(y)}' r='${f(r)}' fill='${p.k}'/>` : k === 1 ? `<circle cx='${f(x)}' cy='${f(y)}' r='${f(r - 3)}' fill='${p.w}' stroke='${p.k}' stroke-width='6'/>`
      : `<circle cx='${f(x)}' cy='${f(y)}' r='${f(r)}' fill='${p.r}'/>`; } return s; };

  const defs = `<defs><pattern id='h1' width='18' height='18' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'><circle cx='9' cy='9' r='3.2' fill='${p.d}'/></pattern>` +
    `<pattern id='h2' width='18' height='18' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'><circle cx='9' cy='9' r='5.6' fill='${p.d}'/></pattern>` +
    `<pattern id='h3' width='18' height='18' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'><circle cx='9' cy='9' r='7.8' fill='${p.d}'/></pattern>` +
    `<pattern id='hl' width='10' height='10' patternUnits='userSpaceOnUse' patternTransform='rotate(${f(A + 90)})'><rect width='10' height='2.6' fill='${p.k}'/></pattern></defs>`;

  /* the bundles: across the whole frame, a lane every ~400 units; each a few bars side by side, ends staggered */
  let back = '', mid = '', front = '', marks = '';
  const lanes = []; for (let c = cmin - 120; c < cmax + 200; c += 340 + R() * 120) lanes.push(c);
  const SIZES = [[120, 14, 56, 8, 30], [86, 86, 10, 40], [150, 24, 10, 64], [64, 12, 110, 6, 36], [100, 40, 8, 8, 70]];
  const COLS = ['k', 'w', 'r', 'g'];
  lanes.forEach((c0, li) => {
    const sizes = SIZES[(li + o.seed) % SIZES.length].slice(), n = sizes.length;
    let c = c0, ta = tmin - 300 + R() * 900, tb = tmax + 300 - R() * 1100;
    /* a quiet field in the gap before this lane: grey, or halftone graded in three steps, or hatching */
    const gap = (li + o.seed) % 4;
    if (gap === 0) back += zone(tmin - 400, tmax + 400, c0 - 150, c0 - 22, p.g);
    else if (gap === 1){ const L = (tmax - tmin) / 3; back += zone(tmin, tmin + L, c0 - 130, c0 - 20, 'url(#h1)') + zone(tmin + L, tmin + 2 * L, c0 - 130, c0 - 20, 'url(#h2)') + zone(tmin + 2 * L, tmax + 300, c0 - 130, c0 - 20, 'url(#h3)'); }
    else if (gap === 2) back += zone(ta, tb, c0 - 110, c0 - 30, 'url(#hl)');
    let prev = '';
    sizes.forEach((w, i) => {
      let col = w <= 10 ? 'k' : COLS[Math.floor(R() * COLS.length)]; if (col === prev && w > 10) col = COLS[(COLS.indexOf(col) + 1) % COLS.length]; prev = col;
      const cap = w > 30 && R() < .6 ? 'round' : 'butt';
      const t0 = ta + (R() - .3) * 420, t1 = tb - (R() - .3) * 520;
      const jog = w >= 40 && R() < .32 ? [t0 + (t1 - t0) * (.25 + R() * .5), (R() < .5 ? -1 : 1) * (w * .5 + 18)] : null;
      const cc = c + w / 2;
      const s = bar(t0, t1, cc, w, p[col], cap, jog);
      if (col === 'g') back += s; else if (w <= 10) front += s; else mid += s;
      /* an outline echo beside the lane's biggest bar */
      if (i === 0 && R() < .7) back += echo(t0 + 160, t1 - 220, cc - w - 16, w, cap, 4, p.k);
      /* circles riding a paper or ink bar */
      if (w >= 80 && (col === 'w' || col === 'k') && R() < .55) marks += dots(t0 + 200 + R() * 300, cc, 4 + Math.floor(R() * 3), w * .3, w * .78);
      /* an arrow riding a bar the way the lane travels; a few run backwards */
      if (w >= 40 && w < 90 && R() < .45){ const at = t0 + 120 + R() * 600; marks += arrowAt(at, at + 220 + R() * 260, cc + w / 2 + 30, 12, p[col === 'r' ? 'k' : 'r'], R() < .4); }
      c += w + 10 + (w <= 10 ? 4 : 0);
    });
    /* a run of chevrons along the lane: big ones on a few lanes, outlined or solid */
    if (R() < .55){ const big = R() < .3, sz = big ? 150 : 60, n2 = 3 + Math.floor(R() * 4);
      marks += chevRun(ta + 260 + R() * 700, c + (big ? 100 : 40), n2, sz, sz * .55, big ? 34 : 15, R() < .5 ? p.k : p.r, big && R() < .5, R() < .15); }
  });
  /* one line at the other angle (60 against 45, 45 against 60), crossing the bundles: a mid bar. There were three thin
     rules with arrow tips at that angle as well; among bars that all keep one line they read as strays, and are gone (the
     draws for them are still taken, so the rest of the picture is as it was) */
  const al2 = al + (Math.abs(Math.abs(al) % 90 - 45) < 1 ? 15 : -15) * (al > 0 ? 1 : -1);
  const vx = Math.cos(rad(al2)), vy = Math.sin(rad(al2));
  const Q = (t, c) => F.M(vx * t + -vy * c, vy * t + vx * c);
  for (let i = 0; i < 4; i++){ const c = (i - 1.5) * 260 + 400 + R() * 120, t0 = -400 + R() * 600, t1 = t0 + 900 + R() * 1400;
    if (i !== 2) continue;
    const pts = [Q(t0, c), Q(t1, c)];
    front += `<path d='M${f(pts[0][0])} ${f(pts[0][1])}L${f(pts[1][0])} ${f(pts[1][1])}' stroke='${p.k}' stroke-width='26' stroke-linecap='round'/>`; }

  /* ── marks of the page: a target, plates, a checker, the wordmark, a hex grid or an equaliser, a huge chevron ── */
  const at = (x, y) => F.M(x, y);
  if (o.target){ const [x, y] = at(o.target[0], o.target[1]); marks += `<circle cx='${f(x)}' cy='${f(y)}' r='${o.target[2] + 18}' fill='${p.w}'/>` + rings(x, y, o.target[2] * .3, 4, o.target[2] * .23, Math.max(5, o.target[2] * .07), p.k, o.target[2] * .16, p.r); }
  if (o.checker){ const [x, y] = at(o.checker[0], o.checker[1]); marks += checker(x - 30, y, 5, 3, 12, p.k); }
  if (o.hex){ const [hx, hy, cols, rows] = o.hex, r = 46; let s = '';
    for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++){ if (R() < .22) continue;
      const lx = hx + i * r * 1.5, ly = hy + j * r * 1.732 + (i % 2) * r * .866, [x, y] = at(lx, ly), k = R();
      const pts = Array.from({ length:6 }, (_, m) => [x + r * .92 * Math.cos(m * Math.PI / 3), y + r * .92 * Math.sin(m * Math.PI / 3)]);
      s += k < .2 ? poly(pts, p.r) : k < .38 ? poly(pts, p.k) : `<path d='M${pts.map(q => f(q[0]) + ' ' + f(q[1])).join('L')}Z' fill='${p.w}' stroke='${p.k}' stroke-width='4'/>`; }
    marks += s; }
  if (o.eq){ const [ex, ey, n] = o.eq; let s = '';
    for (let i = 0; i < n; i++){ const h = 30 + Math.abs(Math.sin(i * 1.7 + o.seed)) * 170 + R() * 50, [x] = at(ex + i * 30, ey);
      for (let k = 0; k * 22 < h; k++) s += rect(x - 11, ey - k * 22 - 18, 22, 16, k * 22 > h - 40 ? p.r : p.k); }
    marks += s; }
  /* the wordmark, kept inside the part of the margin a common ultrawide shows (wmax from the edge) and the part of the
     height every window shows (y 0 to 1000) */
  if (o.word){ const u = o.word[2] || 26, [lo, hi, ylo, yhi] = word(o.wtext, 0, 0, F.A(al), u, p, o.code, true);
    const near = side === 'l' ? lo : -hi, far = side === 'l' ? hi : -lo, wmax = o.wmax || 700;    // on the right the picture's x runs the other way
    let x0 = o.word[0], y0 = o.word[1]; if (x0 + far > wmax) x0 = wmax - far; if (x0 + near < 30) x0 = 30 - near;
    if (y0 + yhi > 975) y0 = 975 - yhi; if (y0 + ylo < 25) y0 = 25 - ylo;
    const [x, y] = at(x0, y0); marks += `<g>${word(o.wtext, x, y, F.A(al), u, p, o.code)}</g>`; }
  /* the page's number, huge: the wordmark's letters drawn solid and heavy in the signal colour, on a flat ink offset */
  if (o.num){ const [nx, ny, h] = o.num, u = h / 6, sw = u * 1.9, txt = o.code.slice(0, 2), off = Math.round(u * .55);
    let d = '', w = 0;
    for (const ch of txt){ const g = ch === '0' ? GLYPH.O : GLYPH[ch]; for (const pl of g.slice(1)) d += 'M' + pl.map(q => f(w + q[0] * u) + ' ' + f(q[1] * u)).join('L'); w += (g[0] + 2.6) * u; }
    w -= 2.6 * u; const wid = w + sw + off, wmax = o.wmax || 700;
    const x0 = Math.max(30, Math.min(nx, wmax - wid)), y0 = Math.max(25 + sw / 2, Math.min(ny, 975 - h - sw / 2 - off));
    const X = (side === 'l' ? x0 : 2000 - x0 - wid) + sw / 2;
    const stroke = (dx, c) => `<path d='${d}' transform='translate(${f(X + dx)} ${f(y0 + dx)})' fill='none' stroke='${c}' stroke-width='${f(sw)}' stroke-linecap='square' stroke-linejoin='miter'/>`;
    marks += stroke(off, p.k) + stroke(0, p.r); }
  if (o.huge){ const [x, y] = at(o.huge[0], o.huge[1]); marks += chev(x, y, F.A(al + (o.huge[2] || 0)), 3, 300, 170, 64, p.r); }
  /* label plates last, like stickers over everything (where: platesOf, below) */
  (o.plates || [[150, 330], [760, 620], [1450, 180]]).forEach(([x, y], i) => { const [X] = at(x, y); marks += plate(X - 95, y - 16, 190, 32, p.w, p.k, o.code, o.seed + i); });
  return defs + back + mid + front + marks;
}

/* ── each page: its angle, whether the right side mirrors the left (a V or a Λ round the page) or runs parallel, a seed
      per side; on one side the wordmark, on the other the page's number, huge; the code on the plates, a target,
      a hex grid or an equaliser, a huge chevron.
      Positions are in the side's own frame (x from the window's edge towards the column, y with the foot at 1000). ── */
const PG = {
  home:      { ang:-45, l:{ seed:11, wtext:'HOME', word:[560, 420, 30], code:'01-45', target:[110, 905, 95], huge:[260, 160] },
                         r:{ seed:12, num:[300, 120, 300], code:'01-46', checker:[150, 760], eq:[420, 990, 18] } },
  timetable: { ang:60, mirror:true, l:{ seed:21, num:[200, 120, 280], wmax:500, code:'02-60', eq:[60, 990, 16], target:[110, 620, 70] },
                         r:{ seed:22, wtext:'TIMETABLE', word:[300, 440, 18], wmax:500, code:'02-61', huge:[150, 760, 180] } },
  games:     { ang:-45, l:{ seed:31, wtext:'GAMES', word:[620, 520, 30], code:'03-45', hex:[30, 640, 7, 5] },
                         r:{ seed:32, num:[320, 330, 300], code:'03-46', target:[110, 150, 120], huge:[240, 870] } },
  calendar:  { ang:45, mirror:true, l:{ seed:41, num:[300, 160, 300], code:'04-45', eq:[40, 990, 20], checker:[160, 620] },
                         r:{ seed:42, wtext:'CALENDAR', word:[560, 560, 22], code:'04-46', target:[120, 760, 110] } },
  revision:  { ang:-60, l:{ seed:51, wtext:'REVISION', word:[700, 420, 22], code:'05-60', hex:[20, 120, 5, 5] },
                         r:{ seed:52, num:[300, 160, 300], code:'05-61', huge:[200, 700] } },
  free:      { ang:60, l:{ seed:61, num:[300, 540, 300], code:'06-60', target:[100, 165, 100] },
                         r:{ seed:62, wtext:'FREE', word:[520, 520, 32], code:'06-61', eq:[60, 990, 20] } },
  resources: { ang:45, l:{ seed:71, num:[300, 160, 300], code:'07-45', checker:[150, 560], huge:[220, 760] },
                         r:{ seed:72, wtext:'LIBRARY', word:[640, 520, 22], code:'07-46', hex:[40, 640, 6, 5] } },
  themes:    { ang:-45, mirror:true, l:{ seed:81, wtext:'THEMES', word:[600, 560, 28], code:'08-45', target:[110, 135, 100] },
                         r:{ seed:82, num:[300, 160, 300], code:'08-46', eq:[50, 990, 18], huge:[200, 780] } }
};
/* where a page's label plates go: three a side, by how far in from the window's edge (at the edge, where every window
   shows them; mid-margin, for wide windows; far in, for the widest), every one at its own height. Eight levels down the
   window: one side takes the even ones and the other the odd, dealt by the page's seed, so no two plates of a page are
   level (they were: both sides had the same three heights on every page, so each pair sat in a row across it), a side's
   own are at least two levels apart, the pair at the edges and the pair mid-margin at least three, and no two pages put
   theirs in the same places. A plate keeps off its side's target, equaliser and checker. The timetable's page is wider, so its mid-margin plates sit further out. */
function platesOf(g){
  const R = rng(g.l.seed * 131 + 17), wide = (g.l.wmax || 700) < 700;
  const deal = a => { for (let i = a.length - 1; i > 0; i--){ const j = Math.floor(R() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const hit = (o, x, y) => (o.target && Math.abs(x - o.target[0]) < o.target[2] + 125 && Math.abs(y - o.target[1]) < o.target[2] + 45) ||
    (o.eq && y > 730 && x > o.eq[0] - 110 && x < o.eq[0] + o.eq[2] * 30 + 110) || (o.checker && Math.abs(x - o.checker[0]) < 140 && Math.abs(y - o.checker[1] - 18) < 50);
  /* where across and how far off its level each sits, first; then levels are dealt until they suit */
  const at = [[120, 150], wide ? [560, 700] : [640, 820], [1380, 1540]].map(([a, b]) => ['l', 'r'].map(() => [Math.round(a + R() * (b - a)), (R() - .5) * 40]));
  const Y = (k, jit) => Math.round(150 + k * 100 + jit);
  let lv, n = 0, ok = false;
  while (!ok && n++ < 400){ const ev = R() < .5; lv = [deal(ev ? [0, 2, 4, 6] : [1, 3, 5, 7]), deal(ev ? [1, 3, 5, 7] : [0, 2, 4, 6])];
    ok = Math.abs(lv[0][0] - lv[1][0]) >= 3 && Math.abs(lv[0][1] - lv[1][1]) >= 3 &&
      at.every((pair, i) => pair.every(([x, jit], s) => !hit(g[s ? 'r' : 'l'], x, Y(lv[s][i], jit)))); }
  if (!ok) console.log('plates: no clean deal for seed', g.l.seed);
  return { l:at.map((pair, i) => [pair[0][0], Y(lv[0][i], pair[0][1])]), r:at.map((pair, i) => [pair[1][0], Y(lv[1][i], pair[1][1])]) };
}
const PAGES = { home:['home'], timetable:['timetable'], games:['games', 'mahjong'], calendar:['calendar'], revision:['revision', 'notes'],
  free:['free'], resources:['resources'], themes:['themes', 'finder'] };

/* the strip for narrow windows: a run of bars across it at the page's angle, a target or chevrons, a plate; repeats every
   1600 units */
function stripOf(p, ang, cols, mark){
  const H = 60, dx = H * Math.tan(rad(90 - Math.abs(ang))) * (ang < 0 ? 1 : -1);   // how far a band's top is from its foot
  let s = rect(0, 0, 1600, H, p.b), x = 0;
  const run = [[150, cols[0], 18], [44, cols[1], 30], [10, 'k', 12], [10, 'k', 150], [220, cols[3], 24], [16, cols[2], 40], [60, cols[1], 22], [10, 'k', 260], [120, cols[0], 30], [30, 'k', 0]];
  run.forEach(([w, c, g], i) => { s += poly([[x, H], [x + w, H], [x + w + dx, 0], [x + dx, 0]], p[c]); x += w + g; if (i === 3) x -= 130; });
  s += rect(470, 14, 120, 32, p.w) + barcode(476, 19, 54, 22, p.k, 31) + seven(536, 20, String(Math.abs(ang)), 20, p.k);           // the page's angle
  if (mark === 'ring') s += rings(392, 30, 8, 3, 7, 3, p.k, 4, p.r);
  s += chev(700, 30, 0, 5, 30, 18, 7, p.r);
  return s;
}
const STRIP = { home:[-45, ['w', 'r', 'k', 'g'], 'ring'], timetable:[60, ['k', 'w', 'r', 'g'], 'chev'], games:[-45, ['r', 'k', 'w', 'k'], 'chev'],
  calendar:[45, ['k', 'r', 'w', 'g'], 'ring'], revision:[-60, ['w', 'k', 'r', 'g'], 'chev'], free:[60, ['g', 'k', 'w', 'r'], 'ring'],
  resources:[45, ['k', 'k', 'r', 'w'], 'chev'], themes:[-45, ['r', 'w', 'k', 'g'], 'ring'] };

/* ── write: each piece to images/vh/<page>-<l|r|s>-<mode>.svg, and the block of rules that point at them ── */
const IMG = new URL('images/vh/', ROOT), V = '4';
fs.mkdirSync(IMG, { recursive:true });
for (const old of fs.readdirSync(IMG)) if (old.endsWith('.svg')) fs.unlinkSync(new URL(old, IMG));
const enc = s => "url(\"data:image/svg+xml," + s.replace(/"/g, "'").replace(/#/g, '%23').replace(/</g, '%3C').replace(/>/g, '%3E') + "\")";
const svg = (body, ar, vb) => `<svg xmlns='http://www.w3.org/2000/svg' viewBox='${vb}' preserveAspectRatio='${ar}'>${body}</svg>`;
let out = '/* ⟪vh-ground⟫ written by tools/vector/gen.mjs (see the note at the top); the pictures are /images/vh/*.svg, also written by it */\n';
const PIECES = {}; let bytes = 0;
for (const [id, pgs] of Object.entries(PAGES)){
  const sel = pgs.map(g => `[data-pg="${g}"]`), one = sel.length > 1 ? `:is(${sel.join(',')})` : sel[0];
  for (const mode of ['light', 'dark']){
    const p = PAL[mode], g = PG[id], u = {}, pl = platesOf(g), cl = (side) => Object.assign({ ang:g.ang, mirror:g.mirror, plates:pl[side] }, g[side]);
    for (const [k, body, ar, vb] of [['l', field(p, 'l', cl('l')), 'xMinYMax meet', '0 -1000 2000 2000'], ['r', field(p, 'r', cl('r')), 'xMaxYMax meet', '0 -1000 2000 2000'],
        ['s', stripOf(p, ...STRIP[id]), 'xMinYMid slice', '0 0 1600 60']]){
      const t = svg(body, ar, vb); fs.writeFileSync(new URL(`${id}-${k}-${mode}.svg`, IMG), t); bytes += t.length;
      u[k] = `url("/images/vh/${id}-${k}-${mode}.svg?v=${V}")`; PIECES[id + '-' + mode + '-' + k] = enc(t);
    }
    PIECES[id + '-' + mode] = { l:PIECES[id + '-' + mode + '-l'], r:PIECES[id + '-' + mode + '-r'], st:PIECES[id + '-' + mode + '-s'], b:p.b, w:p.w };
    /* and, once per page, the way up along the left side's bars (a unit vector, y down): the page slides that way as it is
       left and arrives from the other way (fx.js, the page change) */
    let up = '';
    if (mode === 'light'){ let al = g.ang; if (Math.cos(rad(al)) < 0) al += 180; let ux = Math.cos(rad(al)), uy = Math.sin(rad(al)); if (uy > 0){ ux = -ux; uy = -uy; }
      up = `;--vh-ux:${ux.toFixed(3)};--vh-uy:${uy.toFixed(3)}`; }
    out += `[data-skin="vector"]${mode === 'dark' ? '[data-mode="dark"]' : ''}${one}{--vh-l:${u.l};--vh-r:${u.r};--vh-strip:${u.s}${up}}\n`;
  }
}
for (const k of Object.keys(PIECES)) if (typeof PIECES[k] === 'string') delete PIECES[k];
out += '/* ⟪/vh-ground⟫ */';
const css = fs.readFileSync(CSS, 'utf8');
const a = css.indexOf('/* ⟪vh-ground⟫'), b = css.indexOf('/* ⟪/vh-ground⟫ */');
if (a < 0 || b < 0) { console.log('markers not found'); process.exit(1); }
fs.writeFileSync(CSS, css.slice(0, a) + (css.includes('\r\n') ? out.replace(/\r?\n/g, '\r\n') : out) + css.slice(b + '/* ⟪/vh-ground⟫ */'.length));      // (in the file's own line endings)
console.log('ground written', out.length, 'chars of css,', Math.round(bytes / 1024), 'KB of svg');

/* a contact sheet: each page's ground at six window sizes, a tenth of their size, with the column drawn in */
if (process.argv[2] === 'preview'){
  const only = process.argv[3], SZ = [[1366, 650], [2560, 1080], [3440, 1235], [3440, 1440], [5120, 1440], [1440, 2560]], K = .1;
  let h = `<!doctype html><meta charset=utf-8><style>body{margin:0;padding:10px;background:#888;font:12px monospace}.row{display:flex;gap:10px;align-items:flex-start;margin-bottom:10px}
  .w{position:relative;flex:none;outline:1px solid #000}.c{position:absolute;top:${26 * K}px;bottom:0}.c i{display:block;height:${100 * K}px;margin-bottom:${16 * K}px}</style>`;
  let css = '', n = 0;
  for (const [k, v] of Object.entries(PIECES)){
    if (only && !k.startsWith(only)) continue;
    h += `<div>${k}</div><div class=row>`;
    for (const [W, H] of SZ){
      const col = k.startsWith('timetable') ? 1400 : 1000, bw = Math.max(0, (W - col) / 2) + 20, S = Math.min(H, 1300) * 2 * K, id = 'p' + (n++);
      css += `#${id}{background:linear-gradient(${v.b},${v.b}) center/${(W - 2 * bw) * K}px 100% no-repeat,${v.l} left bottom/${S}px ${S}px no-repeat,${v.r} right bottom/${S}px ${S}px no-repeat,${v.b}}\n`;
      h += `<div class=w id=${id} style="width:${W * K}px;height:${H * K}px"><div class=c style="left:${bw * K}px;right:${bw * K}px"><i style="background:${v.w}"></i><i style="background:${v.w};height:${200 * K}px"></i><i style="background:${v.w}"></i></div></div>`;
    }
    const sid = 's' + (n++);
    css += `#${sid}{background:${v.st} left center/auto 100% repeat-x}\n`;
    h += `</div><div id=${sid} style="height:34px;width:390px;margin-bottom:14px;outline:1px solid #000"></div>`;
  }
  h = h.replace('</style>', css + '</style>');
  fs.writeFileSync('vh-preview.html', h);
  console.log('vh-preview.html written');
}
