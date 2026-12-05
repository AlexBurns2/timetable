/* ═══════════════════════════════════════════════════════════════════
   This week's extra on Home: a doodle or a bracket, on the poll card's second tab
   (server: api/_extra.js via /api/forum; poll.js draws the tab switch and hands the tab to Extra).

   Extra.pane()             the tab's element (one, kept: poll.js moves it into each new card, so a
                            half-finished drawing survives the poll redrawing itself)
   Extra.open(x, ctx)       the tab was opened: x is the summary that came with the poll
                            ({ kind, week, audience, prompt, stage, until, … }); ctx.now() is the server's clock
   Extra.close()            the poll tab is back: votes waiting are sent
   Extra.when(x, now)       the line in the card's corner
   Extra.label(x)           the tab's name
   Extra.paint(cv, d, k)    a drawing (strokes) on a canvas, k of the way through (for replays)

   Nothing loads until the tab is opened. What it loads is kept in this tab (sessionStorage) for
   TTL, so going back and forth costs nothing; it's fetched again after that, or once a phase has
   changed. Drawings are strokes, never pictures (api/_extra.js says how they're kept).
   ═══════════════════════════════════════════════════════════════════ */
(function(){
"use strict";
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[c]));
const reduced = () => document.documentElement.getAttribute('data-motion') === 'reduced' ||
  (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
const lsGet = k => { try { return localStorage.getItem(k); } catch { return null; } };
const lsSet = (k, v) => { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch {} };
const ssGet = k => { try { return JSON.parse(sessionStorage.getItem(k) || 'null'); } catch { return null; } };
const ssSet = (k, v) => { try { if (v == null) sessionStorage.removeItem(k); else sessionStorage.setItem(k, JSON.stringify(v)); } catch {} };
const plural = (n, w) => n + ' ' + w + (n === 1 ? '' : 's');
const ic = n => window.Icon ? Icon.svg(n) : '';

/* the drawing: the same colours as Sketch (mp.js); colour 1 is the paper's white, which the rubber draws with */
const PALETTE = ['#111111', '#ffffff', '#8a8f98', '#e5484d', '#f76b15', '#ffcc1a', '#30a46c', '#12a594', '#0090ff', '#6e56cf', '#e93d82', '#8d5a3b'];
const NAMES = ['Black', 'White', 'Grey', 'Red', 'Orange', 'Yellow', 'Green', 'Teal', 'Blue', 'Purple', 'Pink', 'Brown'];
const SIZES = [3, 8, 20];                          // brush widths on the grid
const GW = 400, GH = 300, RUBBER = 1;              // the grid every drawing is kept on (api/_extra.js)
const MAX_BYTES = 40000;                           // as the server
const TTL = 5 * 60e3;                              // the tab's data, kept this long in this tab

let pane = null, x = null, ctx = { now: () => Date.now() }, st = null, loading = false, err = '', flash = '', timer = null;
const DRAFT = 'msc.doodledraft';                   // a drawing in progress, on this device only (not synced)
let ed = null;                                     // the editor: { strokes, undo, c, w, rub, open, startedAt }

const account = () => String(((window.TT && TT.get('tt.creds', null)) || {}).email || '').toLowerCase();
const keyOf = () => 'msc.x.' + x.kind + '.' + x.week + '.' + (x.audience || 'all') + '.' + account();
const fmtTime = t => { const d = new Date(t), h = d.getHours(), m = d.getMinutes();
  return ((h + 11) % 12 + 1) + (m ? ':' + String(m).padStart(2, '0') : '') + (h < 12 ? 'am' : 'pm'); };
const dayName = t => new Date(t).toLocaleDateString('en-AU', { weekday:'long' });
function dur(ms){
  const sec = Math.max(0, Math.round(ms / 1000)), d = Math.floor(sec / 86400), h = Math.floor(sec % 86400 / 3600), m = Math.max(1, Math.floor(sec % 3600 / 60));
  return d ? d + 'd ' + h + 'h' : h ? h + 'h ' + m + 'm' : m + 'm';
}

/* ── drawing a drawing ───────────────────────────────────────────────── */
function points(st){ const p = [[st[2], st[3]]]; let a = st[2], b = st[3]; for (let i = 4; i < st.length; i += 2){ a += st[i]; b += st[i + 1]; p.push([a, b]); } return p; }
function paint(cv, d, k){
  const g = cv.getContext('2d'), s = cv.width / GW;
  g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#fff'; g.fillRect(0, 0, cv.width, cv.height);
  if (!d || !Array.isArray(d.s)) return;
  g.lineCap = g.lineJoin = 'round';
  let budget = Infinity;
  if (k != null && k < 1){ const all = d.s.reduce((a, t) => a + Math.max(1, (t.length - 2) / 2), 0); budget = Math.ceil(all * Math.max(0, k)); }
  for (const t of d.s){
    if (budget <= 0) break;
    let p = points(t); if (p.length > budget) p = p.slice(0, budget); budget -= p.length;
    const col = PALETTE[t[0]] || '#111', w = (SIZES[t[1]] || 8) * s;
    strokePts(g, p.map(([a, b]) => [a * s, b * s]), col, w);
  }
}
function strokePts(g, p, col, w){
  if (p.length === 1 || (p.length === 2 && p[0][0] === p[1][0] && p[0][1] === p[1][1])){
    g.fillStyle = col; g.beginPath(); g.arc(p[0][0], p[0][1], w / 2, 0, 6.2832); g.fill(); return;
  }
  g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(p[0][0], p[0][1]);
  for (let i = 1; i < p.length - 1; i++) g.quadraticCurveTo(p[i][0], p[i][1], (p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2);
  g.lineTo(p[p.length - 1][0], p[p.length - 1][1]); g.stroke();
}
const canvasHtml = (w, cls, label) => '<canvas class="' + (cls || 'pxc') + '" width="' + w + '" height="' + Math.round(w * GH / GW) + '"' +
  (label ? ' role="img" aria-label="' + esc(label) + '"' : ' aria-hidden="true"') + '></canvas>';
/* fill every canvas that has a drawing waiting for it (data-d: an id into `pics`) */
let pics = new Map();
function fillPics(root){ (root || pane).querySelectorAll('canvas[data-d]').forEach(c => paint(c, pics.get(c.dataset.d))); }
function pic(id, d, w, label){ pics.set(id, d); return canvasHtml(w, 'pxc', label).replace('<canvas ', '<canvas data-d="' + esc(id) + '" '); }
/* a replay: the drawing put down stroke by stroke over a couple of seconds (none with reduced motion) */
function replay(cv, d){
  if (!d || reduced()) return paint(cv, d);
  const t0 = performance.now(), ms = 2400;
  (function f(){ const k = Math.min(1, (performance.now() - t0) / ms); paint(cv, d, k); if (k < 1 && cv.isConnected) requestAnimationFrame(f); })();
}

/* ── loading ─────────────────────────────────────────────────────────── */
/* a phase or a match has changed since this was loaded: ask again */
function stale(d){
  const now = ctx.now();
  if (!d || d.error) return true;
  if (d.kind === 'doodle') return phaseOf(d, d.now || 0) !== phaseOf(d, now);
  return (d.matches || []).some(m => stateOf(m, d.now || 0) !== stateOf(m, now));
}
const phaseOf = (d, now) => now < d.drawEnds ? 'draw' : now < d.revealAt ? 'vote' : 'reveal';
const stateOf = (m, now) => now < m.opensAt ? 'later' : now < m.closesAt ? 'open' : 'closed';
function keep(){ if (!st || st.error) return; const c = { at:Date.now(), d:st };
  try { sessionStorage.setItem(keyOf(), JSON.stringify(c)); } catch { /* a full store: it's just fetched again */ } }
async function load(force){
  if (!x) return;
  if (!force){
    if (st && st.week === x.week && st.kind === x.kind && !stale(st)){ render(); return; }
    const c = ssGet(keyOf());
    if (c && c.d && Date.now() - c.at < TTL && Date.now() >= c.at && !stale(c.d)){ st = c.d; render(); return; }
  }
  if (loading) return;
  loading = true; err = '';
  /* (votes still waiting go first, so a fresh batch of pairs doesn't lose them) */
  if (st && st.kind === 'doodle' && (st.queue || []).length) await send(false).catch(() => {});
  const had = st && st.week === x.week && st.kind === x.kind && !stale(st) ? st : null;
  if (!had){ st = null; render(); }
  const want = x.kind, wk = x.week;
  try {
    const d = await TT.api('/api/forum', { params:{ extra:want } });
    if (!x || x.kind !== want || x.week !== wk) return;
    d.now = ctx.now(); st = d; keep();
  } catch (e){ if (had) flash = e.message; else err = e.message || 'Couldn’t load that.'; }
  finally { loading = false; }
  render();
}
/* wake up when the next change is due (drawing closing, a match's result), while the tab is open */
function schedule(){
  clearTimeout(timer);
  if (!st || st.error || !pane || !pane.isConnected || pane.hidden) return;
  const now = ctx.now();
  const next = st.kind === 'doodle' ? [st.drawEnds, st.revealAt].filter(t => t > now)
    : (st.matches || []).flatMap(m => [m.opensAt, m.closesAt]).filter(t => t > now);
  if (!next.length) return;
  const ms = Math.min(...next) - now + 1500 + Math.random() * 4000;
  if (ms < 2147483000) timer = setTimeout(() => { if (pane && pane.isConnected && !pane.hidden && document.visibilityState === 'visible') load(true); }, ms);
}

/* ── the tab ─────────────────────────────────────────────────────────── */
function render(){
  if (!pane || !x) return;
  pics = new Map();
  let h;
  if (!st) h = head() + (err ? '<p class="pnote">' + esc(err) + '</p><div class="pxrow"><button type="button" class="btn" data-x="retry">Try again</button></div>'
    : '<div class="pxload">' + (TT.loader ? TT.loader('Loading…', '', { sm:true }) : '<p class="pnote">Loading…</p>') + '</div>');
  else h = st.kind === 'bracket' ? bracketHtml() : doodleHtml();
  pane.innerHTML = h + (flash ? '<p class="pmeta pxflash" role="status">' + esc(flash) + '</p>' : '');
  flash = '';
  fillPics();
  wireTab();
  if (st && st.kind === 'doodle' && ed && ed.open) mountEditor();
  schedule();
}
const draws = () => x && x.kind === 'doodle';
function title(){
  if (!draws()) return x.prompt;
  const p = String(x.prompt || '');
  return 'Draw: ' + (/^[A-Z][a-z]/.test(p) && !/^I\b/.test(p) ? p[0].toLowerCase() + p.slice(1) : p);
}
const head = sub => '<h2 class="pq pxq">' + esc(title()) + '</h2>' + (sub ? '<p class="pxsub">' + sub + '</p>' : '');

/* ═══ the doodle ═════════════════════════════════════════════════════ */
function doodleHtml(){
  const d = st, ph = phaseOf(d, ctx.now());
  const sub = ph === 'draw' ? 'Everyone gets the same prompt. Drawings are anonymous until Friday, when the top three in each year are named.'
    : ph === 'vote' ? 'Two drawings from your year at a time: pick the better one. Anonymous until the top three are named on Friday at noon.'
    : 'The top three in your year. Everyone else stays anonymous.';
  let body;
  if (d.notFor) body = '<p class="pnote">This one is for students.</p>';
  else if (d.banned) body = '<p class="pnote">A moderator has taken you off the doodles.</p>' + (ph === 'reveal' ? podiumHtml(d) : '');
  else if (ph === 'draw') body = drawPhaseHtml(d);
  else if (ph === 'vote') body = votePhaseHtml(d);
  else body = podiumHtml(d);
  return head(sub) + '<div class="pxbody">' + body + '</div>';
}
const countLine = d => d.count ? plural(d.count, 'drawing') + ' from your year so far.' : 'Nobody from your year has drawn one yet.';
function drawPhaseHtml(d){
  const mine = d.mine;
  if (mine && mine.status === 'removed') return '<p class="pnote">A moderator took your drawing down.</p>';
  if (ed && ed.open) return '<div class="pxedhost" id="pxedhost"></div>';
  const limit = d.timeLimit || 0, until = 'until voting opens, ' + dayName(d.drawEnds) + ' at ' + fmtTime(d.drawEnds);
  if (mine){
    return '<div class="pxmine"><div class="pxart sm">' + pic('mine', mine.strokes, 240, 'Your drawing') + '</div>' +
      '<div class="pxminet"><b>Yours is in.</b><span>' + (mine.status === 'held' ? 'Someone reported it, so it’s hidden until a moderator has looked at it.'
        : 'You can redraw it ' + until + '.') + '</span>' +
      (d.canDraw ? '<span class="pxbtns"><button type="button" class="btn" data-x="draw">' + (limit ? 'Redraw (' + esc(limitText(limit)) + ')' : 'Redraw') + '</button></span>' : '') + '</div></div>' +
      '<p class="pmeta">' + countLine(d) + '</p>';
  }
  if (!d.canDraw) return '<p class="pnote">Drawing has closed.</p>';
  return '<div class="pxstart"><p>' + (limit ? 'You’ll have <b>' + esc(limitText(limit)) + '</b> once you start. ' : 'Take as long as you like: you can redraw it ' + esc(until) + '. ') +
      '<span class="pxrule">No drawing real people, nothing rude.</span></p>' +
      '<button type="button" class="btn primary" data-x="draw">' + (limit ? 'Start drawing' : 'Draw yours') + '</button></div>' +
    '<p class="pmeta">' + countLine(d) + '</p>';
}
const limitText = s => s % 60 ? Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0') + ' minutes' : plural(s / 60, 'minute');

/* ── voting: pairs ── */
function votePhaseHtml(d){
  const mineNote = d.mine && d.mine.status !== 'removed' ? (d.mine.status === 'held' ? 'Yours was reported and is hidden until a moderator has looked at it.' : 'Yours is in the running.') : '';
  const pairs = d.pairs || [], i = d.cursor || 0, p = pairs[i];
  const foot = '<div class="pxrow"><p class="pmeta">' + (d.judged ? 'You’ve judged ' + plural(d.judged, 'pair') + '. ' : '') + esc(mineNote) + '</p>' +
    (d.count ? '<button type="button" class="btn" data-x="gallery">See all ' + d.count + '</button>' : '') + '</div>';
  if (d.canVote && !p && (d.queue || []).length)
    return '<p class="pnote">Your last ' + plural(d.queue.length, 'vote') + ' didn’t send.</p><div class="pxrow"><button type="button" class="btn primary" data-x="resend">Try again</button></div>' + foot;
  if (!d.canVote || !p){
    const why = !d.canVote && d.judged >= (d.voteMax || 1e9) ? 'That’s all the pairs you can judge this week. The top three are named on Friday at noon.'
      : !d.canVote ? 'Voting has closed. The top three are named at noon.'
      : (d.count || 0) < 3 ? 'Not enough drawings from your year to compare yet.' : 'No more pairs right now. Come back later for more.';
    return '<p class="pnote">' + why + '</p>' + foot;
  }
  const side = (k, id) => '<div class="pxside"><button type="button" class="pxpick" data-pick="' + k + '" aria-label="Pick drawing ' + (k === 'a' ? 'A' : 'B') + '">' +
      '<span class="pxart">' + pic(id, d.drawings[id], 600) + '</span></button>' +
    '<button type="button" class="pxrep" data-rep="' + esc(id) + '">Report</button></div>';
  return '<div class="pxjudge"><p class="pxask"><b>Which is better?</b><span class="pmeta">' + (i + 1) + ' of ' + pairs.length + '</span>' +
      '<button type="button" class="plink pxskip" data-x="skip">Skip</button></p>' +
    '<div class="pxpair">' + side('a', p.a) + side('b', p.b) + '</div></div>' + foot;
}
async function pick(k){
  const d = st, p = (d.pairs || [])[d.cursor || 0]; if (!p) return;
  d.queue = (d.queue || []).concat({ t:p.t, w:k === 'a' ? p.a : p.b });
  const b = pane.querySelector('[data-pick="' + k + '"]');
  if (b && !reduced()){ b.classList.add('on'); pane.querySelectorAll('.pxpick').forEach(z => z.disabled = true); await new Promise(r => setTimeout(r, 180)); }
  next();
}
function next(){
  const d = st; d.cursor = (d.cursor || 0) + 1;
  if (d.cursor >= (d.pairs || []).length) return send(true);
  keep(); render();
}
/* the votes waiting, in one request; `more`: and the next few pairs */
let sending = null;
async function send(more){
  const d = st; if (!d || d.kind !== 'doodle') return;
  while (sending) await sending;                    // one at a time
  const votes = (d.queue || []).slice();
  if (!votes.length && !more) return;
  if (more){ const j = pane.querySelector('.pxjudge'); if (j) j.innerHTML = TT.loader ? TT.loader('Saving…', '', { sm:true }) : 'Saving…'; }
  sending = (async () => {
    try {
      const r = await TT.api('/api/forum', { method:'POST', body:{ action:'doodlevote', week:d.week, votes, more } });
      d.queue = (d.queue || []).slice(votes.length);          // (any picked while this was on its way stay to go)
      d.judged = (d.judged || 0) + (r.accepted || 0);
      if (r.capped) d.canVote = false;
      if (more){ d.pairs = r.pairs || []; d.drawings = r.drawings || {}; d.cursor = 0; }
      d.failed = false;
    } catch (e){
      flash = e.message;
      if (e.status === 409 || e.status === 403){ d.queue = []; d.canVote = false; }
      else d.failed = true;                                   // kept, with a Try again
    } finally { sending = null; }
    keep(); if (pane && pane.isConnected && !pane.hidden) render();
  })();
  return sending;
}
/* leaving the page with votes waiting: sent anyway (a fetch that outlives the page) */
addEventListener('pagehide', () => {
  const d = st; if (!d || !d.queue || !d.queue.length) return;
  const c = window.TT && TT.get('tt.creds', null); if (!c || !c.email) return;
  try { fetch('/api/forum', { method:'POST', keepalive:true, headers:{ 'Content-Type':'application/json', 'X-School-Email':c.email, 'X-School-Password':c.password },
    body:JSON.stringify({ action:'doodlevote', week:d.week, votes:d.queue, more:false }) }); d.queue = []; keep(); } catch {}
});
async function report(id){
  if (!confirm('Report this drawing? It’s hidden straight away until a moderator has looked at it.')) return;
  try {
    await TT.api('/api/forum', { method:'POST', body:{ action:'doodlereport', week:x.week, id } });
    flash = 'Reported. Thanks: a moderator will look at it.';
    if (st.pairs){ const i = st.cursor || 0; st.pairs = st.pairs.slice(0, i).concat(st.pairs.slice(i).filter(p => p.a !== id && p.b !== id)); }
    st.count = Math.max(0, (st.count || 1) - 1);
    if (st.top) st.top = st.top.filter(t => t.id !== id);
    gal.clear();
    if (st.pairs && (st.cursor || 0) >= st.pairs.length) return send(true);
  } catch (e){ flash = e.message; }
  keep(); render();
}

/* ── Friday: the top three ── */
function podiumHtml(d){
  const top = d.top || [];
  const pod = top.length ? '<div class="pxpod">' + top.map(t => '<figure class="pxwin r' + t.rank + '">' +
      '<button type="button" class="pxart pxreplay" data-replay="' + esc(t.id) + '" title="' + (reduced() ? '' : 'Replay it') + '" aria-label="' + esc(t.name) + '’s drawing' + (reduced() ? '' : ', replay it') + '">' + pic(t.id, t.strokes, 480) + '</button>' +
      '<figcaption><i class="pxmed">' + ['1st', '2nd', '3rd'][t.rank - 1] + '</i><b>' + esc(t.name) + '</b>' + (t.mine ? '<span>You</span>' : '') + '</figcaption></figure>').join('') + '</div>'
    : '<p class="pnote">Not enough votes in your year to name anyone this time.</p>';
  const mine = d.myRank && !(top.some(t => t.mine)) ? '<p class="pmeta">Yours came ' + ordinal(d.myRank) + ' of ' + d.of + '. Only you can see that.</p>' : '';
  return pod + mine + (d.count ? '<div class="pxrow"><p class="pmeta">' + plural(d.count, 'drawing') + ' from your year.</p><button type="button" class="btn" data-x="gallery">See all ' + d.count + '</button></div>' : '');
}
const ordinal = n => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');

/* ── everyone's drawings, in a sheet ── */
const gal = new Map();                    // page → { at, d } (this page's life only)
async function galleryPage(n){
  const k = x.week + '|' + n, hit = gal.get(k);
  if (hit && Date.now() - hit.at < TTL) return hit.d;
  const d = await TT.api('/api/forum', { params:{ extra:'gallery', page:n } });
  gal.set(k, { at:Date.now(), d });
  return d;
}
function gallery(){
  if (!window.Poll || !Poll.sheet) return;
  Poll.sheet('Everyone’s drawings', async body => {
    const box = document.createElement('div'); box.className = 'pxgal';
    const more = document.createElement('button'); more.type = 'button'; more.className = 'btn pxgalmore'; more.textContent = 'Show more'; more.hidden = true;
    body.innerHTML = '<p class="pmeta pxgalnote"></p>'; body.append(box, more);
    let page = 0;
    const add = async () => {
      more.disabled = true; more.textContent = 'Loading…';
      try {
        const d = await galleryPage(page);
        body.querySelector('.pxgalnote').textContent = d.phase === 'reveal' ? 'The top three are named. Everyone else stays anonymous.' : 'Anonymous until the top three are named on Friday. Report anything that breaks the rules.';
        if (!d.items.length && !page) box.innerHTML = '<p class="pnote">No drawings yet.</p>';
        for (const it of d.items){
          const f = document.createElement('figure'); f.className = 'pxgi' + (it.mine ? ' mine' : '') + (it.rank ? ' r' + it.rank : '');
          f.innerHTML = '<span class="pxart">' + canvasHtml(400) + '</span><figcaption>' +
            (it.name ? '<i class="pxmed">' + ['1st', '2nd', '3rd'][it.rank - 1] + '</i><b>' + esc(it.name) + '</b>' : it.mine ? '<b>Yours</b>' : '') +
            (!it.mine && d.phase !== 'draw' ? '<button type="button" class="pxrep">Report</button>' : '') + '</figcaption>';
          paint(f.querySelector('canvas'), it.strokes);
          const r = f.querySelector('.pxrep'); if (r) r.onclick = async () => { await report(it.id); f.remove(); };
          box.appendChild(f);
        }
        page++; more.hidden = page >= d.pages; more.disabled = false; more.textContent = 'Show more';
      } catch (e){ more.hidden = false; more.disabled = false; more.textContent = 'Try again'; body.querySelector('.pxgalnote').textContent = e.message; }
    };
    more.onclick = add;
    await add();
  });
}

/* ── drawing: the editor ──────────────────────────────────────────────
   Points go down on the 400 × 300 grid as you draw; Send sends them rounded and as steps from the
   last point (api/_extra.js). Kept on this device as you go, so a reload doesn't lose it. */
function draftLoad(){
  let d = null; try { d = JSON.parse(lsGet(DRAFT) || 'null'); } catch {}
  return d && d.week === x.week && d.who === account() ? d : null;
}
function draftSave(){ if (!ed) return; lsSet(DRAFT, JSON.stringify({ week:x.week, who:account(), strokes:ed.strokes, startedAt:ed.startedAt || 0, c:ed.c, w:ed.w, open:!!ed.open })); }
function openEditor(){
  const dr = draftLoad();
  ed = { strokes: dr ? dr.strokes || [] : [], undo:[], c: dr && dr.c != null ? dr.c : 0, w: dr && dr.w != null ? dr.w : 1, rub:false, open:true,
         startedAt: dr ? dr.startedAt || 0 : 0 };
  if ((st.timeLimit || 0) && !ed.startedAt){ ed.startedAt = Date.now(); }
  draftSave(); render();
  const h = pane.querySelector('.pxed'); if (h) try { h.scrollIntoView({ block:'nearest', behavior: reduced() ? 'auto' : 'smooth' }); } catch {}
}
function left(){ const L = (st.timeLimit || 0) * 1000; return L ? Math.max(0, ed.startedAt + L - Date.now()) : Infinity; }
function mountEditor(){
  const host = pane.querySelector('#pxedhost'); if (!host) return;
  const limit = st.timeLimit || 0;
  host.innerHTML = '<div class="pxed">' +
    '<p class="pxrule">No drawing real people, nothing rude.</p>' +
    '<div class="pxcv"><canvas width="800" height="600" aria-label="Your drawing: draw with a mouse, a finger or a pen"></canvas>' +
      (limit ? '<span class="pxtime" aria-live="off"></span>' : '') + '</div>' +
    '<div class="pxtools">' +
      '<div class="pxpal" role="group" aria-label="Colour">' + PALETTE.map((c, i) => i === RUBBER ? '' :
        '<button type="button" data-col="' + i + '" style="--c:' + c + '" aria-label="' + NAMES[i] + '" aria-pressed="' + (!ed.rub && ed.c === i) + '"></button>').join('') + '</div>' +
      '<div class="pxsizes" role="group" aria-label="Brush">' + SIZES.map((s, i) => '<button type="button" data-w="' + i + '" aria-label="' + ['Thin', 'Medium', 'Thick'][i] + ' brush" aria-pressed="' + (ed.w === i) + '"><i style="--s:' + (4 + i * 5) + 'px"></i></button>').join('') + '</div>' +
      '<button type="button" class="btn pxtool" data-x="rub" aria-pressed="' + ed.rub + '">Rubber</button>' +
      '<button type="button" class="btn pxtool" data-x="undo">Undo</button>' +
      '<button type="button" class="btn pxtool" data-x="clear">Clear</button>' +
    '</div>' +
    '<div class="pxacts"><span class="pmeta pxedmsg" role="status"></span>' +
      (st.mine || !limit ? '<button type="button" class="btn" data-x="cancel">' + (st.mine ? 'Keep the one I sent' : 'Cancel') + '</button>' : '') +
      '<button type="button" class="btn primary" data-x="send">Send</button></div></div>';
  const cv = host.querySelector('canvas'), g = cv.getContext('2d'), k = cv.width / GW;
  const redraw = () => { paint(cv, { s:[] }); g.lineCap = g.lineJoin = 'round'; live().forEach(s => strokePts(g, s.p.map(([a, b]) => [a * k, b * k]), PALETTE[s.c], SIZES[s.w] * k)); };
  redraw();
  const say = t => { const m = host.querySelector('.pxedmsg'); if (m) m.textContent = t || ''; };
  const pt = e => { const r = cv.getBoundingClientRect();
    return [Math.max(0, Math.min(GW, (e.clientX - r.left) / r.width * GW)), Math.max(0, Math.min(GH, (e.clientY - r.top) / r.height * GH))]; };
  let cur = null;
  const over = () => left() <= 0;
  cv.addEventListener('pointerdown', e => {
    if (e.button > 0 || over() || cur) return;
    e.preventDefault(); try { cv.setPointerCapture(e.pointerId); } catch {}
    cur = { c: ed.rub ? RUBBER : ed.c, w: ed.w, p:[pt(e)], id:e.pointerId };
    ed.strokes.push(cur); ed.undo = [];
    strokePts(g, cur.p.map(([a, b]) => [a * k, b * k]), PALETTE[cur.c], SIZES[cur.w] * k);
  });
  cv.addEventListener('pointermove', e => {
    if (!cur || e.pointerId !== cur.id) return;
    const evs = e.getCoalescedEvents ? e.getCoalescedEvents() : [e];
    for (const ev of evs.length ? evs : [e]){
      const q = pt(ev), l = cur.p[cur.p.length - 1];
      if (Math.hypot(q[0] - l[0], q[1] - l[1]) < 1.2) continue;
      cur.p.push(q);
      g.strokeStyle = PALETTE[cur.c]; g.lineWidth = SIZES[cur.w] * k; g.lineCap = g.lineJoin = 'round';
      g.beginPath(); g.moveTo(l[0] * k, l[1] * k); g.lineTo(q[0] * k, q[1] * k); g.stroke();
    }
  });
  const up = e => { if (!cur || (e && e.pointerId !== cur.id)) return; cur = null; redraw(); draftSave(); };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up); cv.addEventListener('lostpointercapture', up);
  const press = (sel, on) => host.querySelectorAll(sel).forEach(b => b.setAttribute('aria-pressed', String(on(b))));
  host.querySelectorAll('[data-col]').forEach(b => b.onclick = () => { ed.c = +b.dataset.col; ed.rub = false; press('[data-col]', z => z === b); press('[data-x="rub"]', () => false); draftSave(); });
  host.querySelectorAll('[data-w]').forEach(b => b.onclick = () => { ed.w = +b.dataset.w; press('[data-w]', z => z === b); draftSave(); });
  host.querySelector('[data-x="rub"]').onclick = e => { ed.rub = !ed.rub; e.currentTarget.setAttribute('aria-pressed', String(ed.rub)); press('[data-col]', z => !ed.rub && +z.dataset.col === ed.c); };
  host.querySelector('[data-x="undo"]').onclick = () => { const s = ed.strokes.pop(); if (s && s.clear){ ed.strokes = s.clear; } redraw(); draftSave(); };
  host.querySelector('[data-x="clear"]').onclick = () => { if (!ed.strokes.length) return; ed.strokes = [{ clear:ed.strokes, c:RUBBER, w:0, p:[] }]; redraw(); draftSave(); };
  /* (a cleared canvas is one pretend stroke holding what was there, so Undo brings it back; it draws nothing) */
  const c = host.querySelector('[data-x="cancel"]');
  if (c) c.onclick = () => { ed.open = false; draftSave(); render(); };
  host.querySelector('[data-x="send"]').onclick = () => sendDrawing(say);
  /* the time limit, if there is one: at nought the canvas stops and what's there is sent */
  if (limit){
    const tm = host.querySelector('.pxtime');
    const tick = () => {
      if (!tm.isConnected) return clearInterval(iv);
      const ms = left(), s = Math.ceil(ms / 1000);
      tm.textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
      tm.classList.toggle('low', s <= 15);
      if (ms <= 0){
        clearInterval(iv); cv.classList.add('pxdone'); if (cur) up();
        if (inked()) sendDrawing(say, true);
        else { say('Time’s up, and nothing was drawn.'); ed.startedAt = 0; ed.strokes = []; ed.open = false; draftSave(); setTimeout(render, 1800); }   // back to Start
      }
    };
    const iv = setInterval(tick, 250); tick();
  }
}
const live = () => ed.strokes.filter(s => !s.clear && s.p && s.p.length);
const inked = () => live().some(s => s.c !== RUBBER);
/* the strokes as the server keeps them; thinned out if they come to more than it takes */
function encode(){
  const enc = list => ({ v:1, s:list.map(s => { let px = Math.round(s.p[0][0]), py = Math.round(s.p[0][1]); const a = [s.c, s.w, px, py];
    for (let i = 1; i < s.p.length; i++){ const q = Math.round(s.p[i][0]), r = Math.round(s.p[i][1]); if (q === px && r === py) continue; a.push(q - px, r - py); px = q; py = r; }
    return a; }) });
  let list = live(), out = enc(list);
  for (let pass = 0; pass < 4 && JSON.stringify(out).length > MAX_BYTES; pass++){
    list = list.map(s => s.p.length > 4 ? Object.assign({}, s, { p:s.p.filter((_, i) => i % 2 === 0 || i === s.p.length - 1) }) : s);
    out = enc(list);
  }
  return JSON.stringify(out).length > MAX_BYTES ? null : out;
}
let saving = false;
async function sendDrawing(say, auto){
  if (saving) return;
  if (!inked()){ say('Draw something first.'); return; }
  const strokes = encode();
  if (!strokes){ say('That’s more than can be saved. Undo a few strokes and try again.'); return; }
  saving = true; say(auto ? 'Time’s up. Sending…' : 'Sending…');
  pane.querySelectorAll('.pxacts button').forEach(b => b.disabled = true);
  try {
    await TT.api('/api/forum', { method:'POST', body:{ action:'doodledraw', week:x.week, strokes } });
    if (!st.mine) st.count = (st.count || 0) + 1;
    st.mine = { status:'ok', strokes };
    ed = null; lsSet(DRAFT, null);
    flash = 'Sent. You can redraw it until voting opens.';
    keep(); render();
  } catch (e){
    say(e.message);
    pane.querySelectorAll('.pxacts button').forEach(b => b.disabled = false);
    if (e.status === 409) { ed.open = false; load(true); }
  } finally { saving = false; }
}

/* ═══ the bracket ════════════════════════════════════════════════════ */
const mineKey = () => 'bracket.mine.' + x.week + '.' + (x.audience || 'all');        // device only, never synced
const mineOf = () => { try { return JSON.parse(lsGet(mineKey()) || '{}') || {}; } catch { return {}; } };
function bracketHtml(){
  const b = st, now = ctx.now(), E = b.entries || [], mine = mineOf();
  const ms = (b.matches || []).map(m => Object.assign({}, m, { state:stateOf(m, now) }));
  const open = ms.filter(m => m.state === 'open' && m.a != null && m.b != null);
  const closed = ms.filter(m => m.state === 'closed' && m.win != null);
  const fin = ms[ms.length - 1];
  const pct = (m, s) => { const t = (m.votes || [0, 0])[0] + (m.votes || [0, 0])[1]; return t ? Math.round(m.votes[s] / t * 100) : 50; };
  const beat = (m, s) => (s === m.win) ? E[s ? m.b : m.a] + ' beat ' + E[s ? m.a : m.b] + ((m.votes[0] + m.votes[1]) ? ', ' + pct(m, s) + '%' : ' (no votes: the higher seed goes through)') : '';
  /* how an entry got here: "Beat Art, 61%" */
  const via = e => { const m = closed.filter(z => (z.win ? z.b : z.a) === e).pop(); return m ? 'Beat ' + E[m.win ? m.a : m.b] + ((m.votes[0] + m.votes[1]) ? ', ' + pct(m, m.win) + '%' : '') : ''; };
  const resAt = open.length ? fmtTime(open[0].closesAt) : '';
  let sub, body = '';
  if (b.champion != null && fin.state === 'closed'){
    sub = 'The final is decided.';
    body = '<div class="pxchamp"><span class="pxchl">Winner</span><span class="pxchn">' + esc(E[b.champion]) + '</span>' +
      '<span class="pmeta">' + esc(beat(fin, fin.win)) + '</span></div>';
  } else {
    const r = open[0] || ms.find(m => m.state === 'later');
    sub = r ? esc(r.name === 'Final' ? 'The final' : open.length > 1 ? (r.round === 0 && r.of === 8 ? 'Round of 16, matches ' : roundsName(r.name) + ' ') + (open[0].i + 1) + (open.length === 2 ? ' and ' : ' to ') + (open[open.length - 1].i + 1) + ' of ' + r.of
      : (r.round === 0 && r.of === 8 ? 'Round of 16, match ' : r.name + ' ') + (r.i + 1) + ' of ' + r.of) +
      ' · results at ' + esc(fmtTime(r.closesAt)) + ' every school day, the final on Friday' : '';
    if (b.banned) body += '<p class="pnote">A moderator has taken you off the bracket.</p>';
    body += open.map(m => {
      const side = s => { const e = s ? m.b : m.a, sub = via(e), on = mine[m.m] === s;
        return '<button type="button" class="pxent" data-m="' + m.m + '" data-side="' + s + '" aria-pressed="' + on + '"' + (m.voted || b.banned || !m.canVote ? ' disabled' : '') + '>' +
          '<strong>' + esc(E[e]) + '</strong>' + (sub ? '<span>' + esc(sub) + '</span>' : '') + '</button>'; };
      return '<div class="pxvs' + (m.voted ? ' voted' : '') + (mine[m.m] != null ? ' picked' : '') + '" role="group" aria-label="' + esc(E[m.a] + ' or ' + E[m.b]) + '">' + side(0) + '<span class="pxx" aria-hidden="true">v</span>' + side(1) + '</div>' +
        (m.voted ? '<p class="pmeta pxvsm">Your vote is in. The result’s at ' + esc(fmtTime(m.closesAt)) + '.</p>' : '');
    }).join('');
    if (!open.length) body += '<p class="pnote">The next match opens ' + esc(r ? dayName(r.opensAt) + ' at ' + fmtTime(r.opensAt) : 'soon') + '.</p>';
  }
  /* the last results, under today's match */
  const lastAt = closed.length ? Math.max(...closed.map(m => m.closesAt)) : 0;
  const last = closed.filter(m => m.closesAt === lastAt && m !== fin);
  const lastLine = last.length ? '<p class="pmeta pxlast">' + esc(dayName(lastAt)) + ': ' + last.map(m => esc(beat(m, m.win))).join('. ') + '.</p>' : '';
  const tree = '<div class="pxtree" id="pxtree"' + (treeOpen ? '' : ' hidden') + '>' + roundsOf(ms).map(rd => '<div class="pxround"><span class="pxrh">' + esc(roundsName(rd[0].name)) + '</span>' +
      rd.map(m => { const nm = e => e == null ? '?' : E[e];
        if (m.state === 'closed' && m.win != null) return '<p class="pxtm done"><span class="' + (m.win ? '' : 'w') + '">' + esc(nm(m.a)) + '<i>' + pct(m, 0) + '%</i></span><span class="' + (m.win ? 'w' : '') + '">' + esc(nm(m.b)) + '<i>' + pct(m, 1) + '%</i></span></p>';
        return '<p class="pxtm' + (m.state === 'open' ? ' now' : '') + '"><span>' + esc(nm(m.a)) + '</span><span>' + esc(nm(m.b)) + '</span><i class="pxwhen2">' + (m.state === 'open' ? 'now' : esc(dayName(m.closesAt).slice(0, 3))) + '</i></p>';
      }).join('') + '</div>').join('') + '</div>';
  return head(sub) + '<div class="pxbody">' + body + lastLine +
    '<div class="pxrow"><p class="pmeta">' + (b.champion != null || !open.some(m => m.canVote && !m.voted) ? '' : 'Tap one to vote. Results at ' + esc(resAt) + '.') + '</p>' +
      '<button type="button" class="btn" data-x="tree" aria-expanded="' + treeOpen + '" aria-controls="pxtree">' + (treeOpen ? 'Hide the bracket' : 'See the bracket') + '</button></div>' + tree + '</div>';
}
let treeOpen = false;
const roundsName = n => /final$/i.test(n) && n !== 'Final' ? n + 's' : n;          // Quarter-finals, Semi-finals; Final, Round of 16
const roundsOf = ms => { const r = []; ms.forEach(m => (r[m.round] = r[m.round] || []).push(m)); return r; };
async function bracketVote(m, side){
  const z = (st.matches || []).find(q => q.m === m); if (!z || z.voted) return;
  const mine = mineOf(); mine[m] = side; lsSet(mineKey(), JSON.stringify(mine));
  z.voted = true; render();
  try { await TT.api('/api/forum', { method:'POST', body:{ action:'bracketvote', week:st.week, m, side } }); keep(); }
  catch (e){
    if (!/already/i.test(e.message)){ z.voted = false; delete mine[m]; lsSet(mineKey(), JSON.stringify(mine)); }
    flash = e.message; render();
  }
}

/* ── the tab's buttons ── */
function wireTab(){
  pane.querySelectorAll('[data-x]').forEach(b => { if (b.closest('.pxed')) return; b.onclick = () => {
    const a = b.dataset.x;
    if (a === 'retry') load(true);
    else if (a === 'draw') openEditor();
    else if (a === 'gallery') gallery();
    else if (a === 'skip') next();
    else if (a === 'resend') send(true);
    else if (a === 'tree'){ treeOpen = !treeOpen; render(); }
  }; });
  pane.querySelectorAll('[data-pick]').forEach(b => b.onclick = () => pick(b.dataset.pick));
  pane.querySelectorAll('[data-rep]').forEach(b => b.onclick = () => report(b.dataset.rep));
  pane.querySelectorAll('[data-replay]').forEach(b => b.onclick = () => { const c = b.querySelector('canvas'); if (c) replay(c, pics.get(b.dataset.replay)); });
  pane.querySelectorAll('.pxent').forEach(b => b.onclick = () => bracketVote(+b.dataset.m, +b.dataset.side));
}

/* ── for poll.js ─────────────────────────────────────────────────────── */
/* worked out from the summary's times, so a card left open across a change still says the right thing */
function when(s, now){
  if (!s) return '';
  if (s.kind === 'doodle'){
    if (now < s.drawEnds) return 'Drawing closes in <b>' + dur(s.drawEnds - now) + '</b>';
    if (now < s.revealAt) return 'Voting closes in <b>' + dur(s.revealAt - now) + '</b>';
    return 'Top three out';
  }
  let t = s.until;
  while (t && t < now && s.finalAt && t < s.finalAt) t += 864e5;           // the next school day's results (the same time each day)
  if (!t || s.stage === 'done' || now >= (s.finalAt || t)) return 'Final result';
  return (t >= s.finalAt ? 'Final result in <b>' : 'Next result in <b>') + dur(t - now) + '</b>';
}
window.Extra = {
  label: s => s && s.kind === 'bracket' ? 'Bracket' : 'Draw',
  pane(){ if (!pane){ pane = document.createElement('div'); pane.className = 'pxpane'; pane.id = 'pxpane'; pane.setAttribute('role', 'tabpanel'); pane.setAttribute('aria-labelledby', 'ptabx'); pane.hidden = true; } return pane; },
  open(s, c){
    const changed = !x || !s || x.week !== s.week || x.kind !== s.kind || x.audience !== s.audience;
    x = s; ctx = Object.assign({ now: () => Date.now() }, c || {});
    if (changed){ st = null; ed = null; treeOpen = false; }
    /* a drawing that was under way when the page was left: open again where it was */
    if (draws() && !ed){ const dr = draftLoad(); if (dr && dr.open) ed = { strokes:dr.strokes || [], undo:[], c:dr.c != null ? dr.c : 0, w:dr.w != null ? dr.w : 1, rub:false, open:true, startedAt:dr.startedAt || 0 }; }
    window.Extra.pane().hidden = false;
    load(false);
  },
  close(){ if (pane) pane.hidden = true; clearTimeout(timer); if (st && st.kind === 'doodle' && st.queue && st.queue.length) send(false); },
  when, paint, PALETTE
};
})();
