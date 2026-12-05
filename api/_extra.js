/*
 * This week's extra on Home, beside the weekly poll: a doodle or a bracket (December 2026). Served through
 * /api/forum like the poll, so it costs no extra Vercel function; the underscore keeps this file from being a route.
 *
 * Home keeps one "This week" card. When a week has an extra, the poll card gets a small tab switch in its corner
 * ("Poll · Draw" or "Poll · Bracket"; poll.js draws it, extra.js the tab). A moderator picks the extra per week and
 * per audience in the poll planner (games.js renderPolls): none, a doodle (a prompt, a time limit) or a bracket (a
 * question, 8 or 16 entries). Once a week has opened its extra can't be changed or removed (lockedWeek, as polls).
 *
 * What it costs: Home's one request (/api/forum?withpoll=1) carries a short summary of this week's extra (one small
 * read, kept a minute per warm instance, and nothing per person). The gallery, the pairs to judge and the bracket
 * load only when the tab is opened (GET ?extra=doodle | bracket | gallery), and the page keeps them for a few minutes.
 * Votes on drawings go a batch of pairs at a time.
 *
 * ── The doodle (Sydney time; DRAW_ENDS, REVEAL_AT below) ──
 *   Monday 09:30 – Wednesday 15:15   draw. One prompt for everyone the week's audience covers. One drawing each,
 *                                    redrawn as often as you like until voting opens. An optional time limit
 *                                    (kept by the page only: the server doesn't time anyone).
 *   Wednesday 15:15 – Friday 12:00   vote: "Which is better?", two drawings at a time from your own year (per year,
 *                                    like student polls), never your own. PAIRS pairs a request, each with a signed
 *                                    token, so only pairs the server served can be judged; VOTE_MAX a week each.
 *   Friday 12:00 – Monday 09:30      the top three in each year are named, with their drawings. Everyone else stays
 *                                    anonymous for good (you're told your own place, nobody else is).
 *   A drawing is kept as strokes, never a picture: { v:1, s:[[colour, width, x0, y0, dx, dy, dx, dy, ...], ...] } on a
 *   400 × 300 grid, whole numbers only, colour and width as indexes into fixed lists. No storage bucket, no new host,
 *   rows of a few KB (MAX_BYTES at most), and the page can replay it.
 *   Anonymity is the poll's: doodle_voter says WHO has judged pairs and how many, never which or how; a drawing's
 *   `wins` and `games` are running counts with no names on them. Nothing stored links a voter to a choice.
 *   The ranking: wins + 1 over games + 2 (a win rate that doesn't crown one lucky win), more wins first on a tie;
 *   a drawing needs MIN_GAMES judgements to be on the podium.
 *   Reports: anyone who can see a drawing can report it. It's hidden at once (status 'held') until a moderator keeps
 *   it (status 'ok', `cleared`, so more reports don't hide it again) or takes it down ('removed'). Moderators see
 *   the artist's name; nobody else ever does, unless it makes the top three. Who reported is kept (one report each,
 *   and a brake on floods) but not shown. Staff can't draw, vote or see it (the forum's rule: it's students' own).
 *
 * ── The bracket ──
 *   8 or 16 entries (things, classes or subjects, never students), seeded in the order the moderator lists them:
 *   1 v 2, 3 v 4 … Matches by school day (SCHEDULE): 8 entries [2, 2, 1, 1, 1] (quarter-finals Monday and Tuesday,
 *   a semi Wednesday and Thursday, the final Friday); 16 entries [4, 4, 4, 2, 1]. Each day's matches close at 15:15
 *   (RESULTS_AT) and the next day's open then, so there's always one to vote on; Monday's open at 09:30. One tap a
 *   match; counts only (bracket_tally), and bracket_voter just to stop a second vote. A tie goes to the higher seed.
 *   Open matches' counts are never sent: results come at 15:15.
 *
 * Votes stop STOP_AHEAD before any close (no request lasts that long), so nothing lands after a result is out and
 * every server works out the same winners.
 *
 * Tables (Supabase → SQL editor; SETUP.md "Weekly extras"). RLS on with no policies: only the service-role key (this
 * server) can read or write them. Until they exist (hasExtras), nothing here is shown and Home is as it was.
 *
 *   -- Safe to run more than once: it only creates what's missing. No existing table is touched.
 *   create table if not exists weekly_extra (
 *     week       date not null,                    -- the Monday it opens (the poll's week)
 *     audience   text not null default 'all',      -- who it's for, as the poll: all, junior, senior, y12
 *     kind       text not null,                    -- 'doodle' or 'bracket'
 *     prompt     text not null,                    -- the doodle's prompt, or the bracket's question
 *     entries    jsonb,                            -- the bracket's 8 or 16 entries, in seed order
 *     time_limit int  not null default 0,          -- the doodle's drawing time in seconds (0: as long as you like)
 *     created_by text not null,
 *     created_at timestamptz not null default now(),
 *     primary key (week, audience)
 *   );
 *   create table if not exists doodle (
 *     id         text primary key,
 *     week       date not null,
 *     audience   text not null default 'all',
 *     scope      text not null,                    -- the artist's year ('11'), or 'senior:11' for a group's own prompt
 *     email      text not null,                    -- the artist: shown only for the top three, and to moderators
 *     strokes    jsonb not null,                   -- the drawing, as strokes (never an image)
 *     status     text not null default 'ok',       -- ok, held (reported, waiting for a moderator), removed
 *     cleared    boolean not null default false,   -- a moderator kept it: new reports don't hide it again
 *     wins       int not null default 0,           -- head-to-head wins
 *     games      int not null default 0,           -- head-to-head appearances
 *     created_at timestamptz not null default now(),
 *     updated_at timestamptz not null default now(),
 *     unique (week, email)
 *   );
 *   create index if not exists doodle_week_scope_idx on doodle (week, scope, status);
 *   create table if not exists doodle_voter (week date not null, email text not null, votes int not null default 0, primary key (week, email));
 *   create table if not exists doodle_report (doodle_id text not null, email text not null, created_at timestamptz not null default now(), primary key (doodle_id, email));
 *   create table if not exists bracket_tally (week date not null, audience text not null default 'all', match_no int not null, side int not null,
 *     votes int not null default 0, primary key (week, audience, match_no, side));
 *   create table if not exists bracket_voter (week date not null, email text not null, match_no int not null, primary key (week, email, match_no));
 *   (RLS on for all six; the functions doodle_count, doodle_bump and bracket_bump, service role only: see SETUP.md.)
 */

import { createHmac, randomBytes } from "node:crypto";
import { db, isAdmin } from "./_supabase.js";
import { withName } from "./_names.js";
import { limited, slowDown, safeEqual } from "./_limit.js";
import { isBanned, bannedFrom } from "./_settings.js";
import { pickFor, AUDIENCES, lockedWeek, isMonday, addDays, weekAt } from "./_poll.js";

const DAY = 86400;
const OPENS_AT = 9 * 3600 + 30 * 60;                   // Monday 09:30: the week (and its extra) opens, as the poll
const DRAW_ENDS = 2 * DAY + 15 * 3600 + 15 * 60;       // Wednesday 15:15: drawing closes, voting on drawings opens
const REVEAL_AT = 4 * DAY + 12 * 3600;                 // Friday 12:00: voting closes, the top three are named (the poll's results time)
const WEEK_ENDS = 7 * DAY + OPENS_AT;                  // next Monday 09:30
const RESULTS_AT = 15 * 3600 + 15 * 60;                // each school day's bracket matches close at 15:15
const STOP_AHEAD = 60e3;                               // votes stop a minute before any close
const SCHEDULE = { 8: [2, 2, 1, 1, 1], 16: [4, 4, 4, 2, 1] };   // bracket matches a school day, Monday to Friday

const W = 400, H = 300;                                // the drawing grid
const COLOURS = 12, SIZES = 3, RUBBER = 1;             // indexes into extra.js's PALETTE and SIZES (colour 1 is the paper's white)
const MAX_BYTES = 40000, MAX_STROKES = 1500, MAX_POINTS = 14000;
const PAIRS = 6;                                       // pairs to judge a request
const VOTE_MAX = 120;                                  // pairs one person can judge a week
const MIN_GAMES = 2;                                   // judgements a drawing needs to be on the podium
const TOKEN_TTL = 3 * 3600e3;                          // a served pair can be judged for three hours
const PAGE = 12;                                       // drawings a page of the gallery
const MAX_PROMPT = 80, MAX_QUESTION = 120, MAX_ENTRY = 40;

const userOf = e => String(e || "").toLowerCase().split("@")[0];
const cap = s => s ? s[0].toUpperCase() + s.slice(1).toLowerCase() : s;
const nameFrom = e => { const p = userOf(e).split(".").filter(Boolean); return p.length >= 2 ? cap(p[0]) + " " + cap(p[1].replace(/\d+$/, "")) : cap(userOf(e).replace(/\d+$/, "")) || "Someone"; };
const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
const clean = (s, n) => String(s || "").replace(/\s+/g, " ").trim().slice(0, n);
const audOf = x => (x && x.audience) || "all";

/* ── are the tables there? (looked at every ten minutes) ───────────────── */
let tables = { at: 0, ok: null };
export async function hasExtras() {
  if (!db) return false;
  if (tables.ok !== null && Date.now() - tables.at < 10 * 60e3) return tables.ok;
  const r = await Promise.all(["weekly_extra", "doodle", "doodle_voter", "doodle_report", "bracket_tally", "bracket_voter"]
    .map(t => db.from(t).select("*", { count: "exact", head: true }).limit(1).then(x => !x.error, () => false)));
  tables = { at: Date.now(), ok: r.every(Boolean) };
  return tables.ok;
}

/* a week's extras (one a week and audience), kept a minute per warm instance */
const rowsCache = new Map();
async function weekRows(week) {
  const hit = rowsCache.get(week);
  if (hit && Date.now() - hit.at < 60e3) return hit.rows;
  const { data, error } = await db.from("weekly_extra").select("week, audience, kind, prompt, entries, time_limit").eq("week", week);
  if (error) throw new Error("extras: " + error.message);
  if (rowsCache.size > 50) rowsCache.clear();
  rowsCache.set(week, { at: Date.now(), rows: data || [] });
  return data || [];
}
const forget = week => { if (week) rowsCache.delete(week); else rowsCache.clear(); };

/* this person's extra this week (the most particular one for them, as the poll's pickFor), or null */
async function mineThisWeek(clock, me, staff) {
  const x = pickFor(await weekRows(clock.week), me);
  if (!x || (x.kind === "doodle" && staff)) return null;
  return x;
}

/* ── the times ─────────────────────────────────────────────────────────── */
function doodleTimes(week, now) {
  const drawEnds = weekAt(week, DRAW_ENDS), revealAt = weekAt(week, REVEAL_AT), nextAt = weekAt(week, WEEK_ENDS);
  return { phase: now < drawEnds ? "draw" : now < revealAt ? "vote" : "reveal", drawEnds, revealAt, nextAt };
}
/* the bracket: its matches, in order (round by round), with the day each is on and where its two sides come from */
const ROUND_NAMES = ["Final", "Semi-final", "Quarter-final", "Round of 16"];
function bracketPlan(size) {
  const out = [], rounds = Math.log2(size);
  for (let r = 0, n = size / 2, start = 0, prev = 0; n >= 1; r++, n /= 2) {
    for (let i = 0; i < n; i++) out.push({ m: start + i, round: r, i, of: n, name: ROUND_NAMES[rounds - 1 - r] || "Round " + (r + 1),
      from: r ? [prev + 2 * i, prev + 2 * i + 1] : null });
    prev = start; start += n;
  }
  let k = 0;
  (SCHEDULE[size] || []).forEach((c, day) => { for (let j = 0; j < c; j++) if (out[k]) out[k++].day = day; });
  return out;
}
const dayOpens = (week, day) => weekAt(week, day ? (day - 1) * DAY + RESULTS_AT : OPENS_AT);
const dayCloses = (week, day) => weekAt(week, day * DAY + RESULTS_AT);
/* every match with its entries and, once closed, its result. counts: Map "m|side" → votes */
function bracketState(x, counts, now) {
  const size = (x.entries || []).length, plan = bracketPlan(size), won = new Map();
  return plan.map(p => {
    const opensAt = dayOpens(x.week, p.day), closesAt = dayCloses(x.week, p.day);
    const a = p.from ? won.get(p.from[0]) : 2 * p.i, b = p.from ? won.get(p.from[1]) : 2 * p.i + 1;
    const state = now < opensAt ? "later" : now < closesAt ? "open" : "closed";
    const o = { m: p.m, round: p.round, i: p.i, of: p.of, name: p.name, day: p.day, opensAt, closesAt, state,
      a: a == null ? null : a, b: b == null ? null : b };
    if (state === "closed" && a != null && b != null) {
      const va = counts.get(p.m + "|0") || 0, vb = counts.get(p.m + "|1") || 0;
      o.votes = [va, vb];
      o.win = va > vb ? 0 : vb > va ? 1 : a < b ? 0 : 1;              // a tie: the higher seed (listed first)
      won.set(p.m, o.win ? b : a);
    }
    return o;
  });
}

/* ── the short summary for Home's card (rides on the poll's answer: nothing per person is read) ── */
export async function extraFor(what, me, clock, NAMES, o) {
  o = o || {};
  if (!(await hasExtras())) return what === "admin" ? { extras: { on: false } } : {};
  if (what === "admin") return { extras: await adminExtras(clock, NAMES) };
  const x = await mineThisWeek(clock, me, o.staff);
  if (!x) return {};
  const now = Date.now(), off = me.email ? await bannedFrom(me.email).catch(() => []) : [];
  const out = { kind: x.kind, week: x.week, audience: audOf(x), prompt: x.prompt };
  if (x.kind === "doodle") {
    const t = doodleTimes(x.week, now);
    Object.assign(out, { timeLimit: x.time_limit || 0, phase: t.phase, until: t.phase === "draw" ? t.drawEnds : t.phase === "vote" ? t.revealAt : t.nextAt,
      stage: t.phase, drawEnds: t.drawEnds, revealAt: t.revealAt });
    if (!me.year) out.notFor = true;
  } else {
    const size = (x.entries || []).length, plan = bracketPlan(size), last = plan[plan.length - 1];
    const day = [0, 1, 2, 3, 4].find(d => now < dayCloses(x.week, d));
    Object.assign(out, { size, stage: day == null ? "done" : "day" + day, until: day == null ? weekAt(x.week, WEEK_ENDS) : dayCloses(x.week, day),
      finalAt: last ? dayCloses(x.week, last.day) : null });
  }
  if (off.includes(x.kind)) out.banned = true;
  return { extra: out };
}

/* ── strokes: checked and rebuilt, so nothing else is ever stored ──────── */
export function cleanStrokes(raw) {
  let d = raw;
  if (typeof d === "string") { if (d.length > MAX_BYTES) return { error: "big" }; try { d = JSON.parse(d); } catch { return { error: "bad" }; } }
  if (!d || typeof d !== "object" || !Array.isArray(d.s) || !d.s.length) return { error: "bad" };
  if (d.s.length > MAX_STROKES) return { error: "big" };
  const isInt = v => Number.isInteger(v);
  let points = 0, ink = false;
  const s = [];
  for (const st of d.s) {
    if (!Array.isArray(st) || st.length < 4 || st.length % 2) return { error: "bad" };
    const [c, w] = st;
    if (!isInt(c) || c < 0 || c >= COLOURS || !isInt(w) || w < 0 || w >= SIZES) return { error: "bad" };
    let x = st[2], y = st[3];
    if (!isInt(x) || !isInt(y) || x < 0 || x > W || y < 0 || y > H) return { error: "bad" };
    for (let i = 4; i < st.length; i += 2) {
      const dx = st[i], dy = st[i + 1];
      if (!isInt(dx) || !isInt(dy)) return { error: "bad" };
      x += dx; y += dy;
      if (x < 0 || x > W || y < 0 || y > H) return { error: "bad" };
    }
    points += (st.length - 2) / 2;
    if (points > MAX_POINTS) return { error: "big" };
    if (c !== RUBBER) ink = true;
    s.push(st.slice());
  }
  if (!ink) return { error: "empty" };
  const out = { v: 1, s };
  if (JSON.stringify(out).length > MAX_BYTES) return { error: "big" };
  return { strokes: out };
}

/* ── the pairs: signed, so only pairs the server served can be judged, and only by whoever they were served to ── */
const SECRET = () => "msc-doodle-pairs:" + (process.env.EXTRA_SECRET || process.env.SUPABASE_SERVICE_ROLE_KEY || "local");
const mac = s => createHmac("sha256", SECRET()).update(s).digest("base64url").slice(0, 24);
function sign(week, a, b, email) {
  const body = [week, a, b, Math.floor((Date.now() + TOKEN_TTL) / 1000).toString(36), randomBytes(6).toString("base64url")].join(".");
  return body + "." + mac(body + "|" + String(email).toLowerCase());
}
/* nonces already used, per warm instance (a second instance could take a token once more: VOTE_MAX still caps it) */
const usedNonces = new Map();
function verify(t, email) {
  const p = String(t || "").split(".");
  if (p.length !== 6) return null;
  const body = p.slice(0, 5).join(".");
  if (!safeEqual(p[5], mac(body + "|" + String(email).toLowerCase()))) return null;
  if (parseInt(p[3], 36) * 1000 < Date.now()) return null;
  if (usedNonces.has(p[4])) return null;
  return { week: p[0], a: p[1], b: p[2], nonce: p[4] };
}
const useNonce = n => { if (usedNonces.size > 50000) usedNonces.clear(); usedNonces.set(n, Date.now()); };

function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
/* a few pairs from this year's drawings, never your own, the least-judged first */
async function pairsFor(x, scope, me) {
  const { data, error } = await db.from("doodle").select("id, games, email").eq("week", x.week).eq("scope", scope).eq("status", "ok").limit(3000);
  if (error) throw new Error("doodle pairs: " + error.message);
  const pool = (data || []).filter(d => d.email !== me.email).map(d => ({ id: d.id, games: d.games || 0, r: Math.random() }));
  if (pool.length < 2) return { pairs: [], drawings: {} };
  pool.sort((a, b) => a.games - b.games || a.r - b.r);
  const take = shuffle(pool.slice(0, Math.min(pool.length, PAIRS * 2 + 4))), pairs = [], seen = new Set();
  const add = (a, b) => { const k = [a.id, b.id].sort().join("|"); if (a.id === b.id || seen.has(k)) return; seen.add(k);
    pairs.push(Math.random() < .5 ? [a, b] : [b, a]); };
  for (let i = 0; i + 1 < take.length && pairs.length < PAIRS; i += 2) add(take[i], take[i + 1]);
  const most = Math.min(PAIRS, take.length * (take.length - 1) / 2);
  for (let tries = 0; pairs.length < most && tries < 60; tries++) add(take[Math.floor(Math.random() * take.length)], take[Math.floor(Math.random() * take.length)]);
  const ids = [...new Set(pairs.flat().map(d => d.id))];
  const { data: rows, error: sErr } = await db.from("doodle").select("id, strokes").in("id", ids);
  if (sErr) throw new Error("doodle pairs: " + sErr.message);
  const drawings = Object.fromEntries((rows || []).map(r => [r.id, r.strokes]));
  return { pairs: pairs.filter(([a, b]) => drawings[a.id] && drawings[b.id]).map(([a, b]) => ({ t: sign(x.week, a.id, b.id, me.email), a: a.id, b: b.id })), drawings };
}

/* the ranking in one year (or group), best first; kept five minutes once voting has closed (it can't change then,
   except by a moderator, who clears it) */
const rankCache = new Map();
async function rankingOf(week, scope) {
  const k = week + "|" + scope, hit = rankCache.get(k);
  if (hit && Date.now() - hit.at < 5 * 60e3) return hit.list;
  const { data, error } = await db.from("doodle").select("id, email, wins, games, created_at").eq("week", week).eq("scope", scope).eq("status", "ok").limit(3000);
  if (error) throw new Error("doodle ranking: " + error.message);
  const score = d => ((d.wins || 0) + 1) / ((d.games || 0) + 2);
  const list = (data || []).slice().sort((a, b) => score(b) - score(a) || (b.wins || 0) - (a.wins || 0) || String(a.created_at).localeCompare(String(b.created_at)));
  if (rankCache.size > 200) rankCache.clear();
  rankCache.set(k, { at: Date.now(), list });
  return list;
}
const forgetRanks = () => rankCache.clear();
/* the named three: only drawings judged often enough */
const podiumOf = list => list.filter(d => (d.games || 0) >= MIN_GAMES).slice(0, 3);
const scopeFor = (x, me) => me.year ? (audOf(x) !== "all" ? audOf(x) + ":" + me.year : String(me.year)) : "";

/* ── GET ?extra=doodle | bracket | gallery ─────────────────────────────── */
export async function extraGet(req, res, me, NAMES, clock, o) {
  o = o || {};
  const what = String(req.query.extra || "");
  try {
    if (!(await hasExtras())) return res.status(404).json({ error: "Nothing extra this week." });
    const x = await mineThisWeek(clock, me, o.staff);
    if (!x || (what !== "gallery" && x.kind !== what) || (what === "gallery" && x.kind !== "doodle"))
      return res.status(404).json({ error: "Nothing extra this week." });
    if (what === "bracket") return res.status(200).json(await bracketGet(x, me));
    if (what === "gallery") return res.status(200).json(await galleryGet(x, me, NAMES, Math.max(0, parseInt(req.query.page, 10) || 0)));
    return res.status(200).json(await doodleGet(x, me, NAMES));
  } catch (e) {
    console.error("extra read:", e.message);
    return res.status(502).json({ error: "Couldn't load that. Try again soon." });
  }
}

async function doodleGet(x, me, NAMES) {
  const now = Date.now(), t = doodleTimes(x.week, now), scope = scopeFor(x, me);
  const banned = await isBanned(me.email, "doodle");
  const out = { kind: "doodle", week: x.week, audience: audOf(x), prompt: x.prompt, timeLimit: x.time_limit || 0, phase: t.phase,
    drawEnds: t.drawEnds, revealAt: t.revealAt, nextAt: t.nextAt, now, canDraw: false, canVote: false };
  if (banned) out.banned = true;
  if (!scope) { out.notFor = true; return out; }
  const [mineR, countR] = await Promise.all([
    db.from("doodle").select("id, strokes, status").eq("week", x.week).eq("email", me.email).maybeSingle(),
    db.from("doodle").select("id", { count: "exact", head: true }).eq("week", x.week).eq("scope", scope).eq("status", "ok")
  ]);
  if (mineR.error) throw new Error(mineR.error.message);
  const mine = mineR.data;
  out.mine = mine ? { status: mine.status, strokes: mine.status === "removed" ? null : mine.strokes } : null;
  out.count = countR.count || 0;
  if (t.phase === "draw") out.canDraw = !banned && !(mine && mine.status === "removed");
  if (t.phase === "vote") {
    const { data: v } = await db.from("doodle_voter").select("votes").eq("week", x.week).eq("email", me.email).maybeSingle();
    out.judged = v ? v.votes || 0 : 0; out.voteMax = VOTE_MAX;
    out.canVote = !banned && now < t.revealAt - STOP_AHEAD && out.judged < VOTE_MAX;
    if (out.canVote) Object.assign(out, await pairsFor(x, scope, me));
  }
  if (t.phase === "reveal") {
    const list = await rankingOf(x.week, scope), top = podiumOf(list);
    const { data: rows } = top.length ? await db.from("doodle").select("id, strokes").in("id", top.map(d => d.id)) : { data: [] };
    const s = new Map((rows || []).map(r => [r.id, r.strokes]));
    out.top = top.map((d, i) => ({ rank: i + 1, id: d.id, name: withName(NAMES, d.email, nameFrom(d.email)), strokes: s.get(d.id) || null, mine: d.email === me.email }));
    const at = list.findIndex(d => d.email === me.email);
    if (at >= 0) { out.myRank = at + 1; out.of = list.length; }
  }
  return out;
}

/* everyone's drawings in your year, a page at a time: anonymous while voting (in an order of your own), by rank once
   the top three are named (and only they have names) */
async function galleryGet(x, me, NAMES, page) {
  const t = doodleTimes(x.week, Date.now()), scope = scopeFor(x, me);
  if (!scope || t.phase === "draw") return { items: [], page: 0, pages: 0, total: 0 };
  let list;
  if (t.phase === "reveal") list = await rankingOf(x.week, scope);
  else {
    const { data, error } = await db.from("doodle").select("id, email").eq("week", x.week).eq("scope", scope).eq("status", "ok").limit(3000);
    if (error) throw new Error(error.message);
    /* the same order for you every time (so pages don't overlap), a different one for everyone else */
    const key = id => mac(x.week + "|" + me.email + "|" + id);
    list = (data || []).map(d => ({ ...d, k: key(d.id) })).sort((a, b) => a.k.localeCompare(b.k));
  }
  const podium = t.phase === "reveal" ? new Set(podiumOf(list).map(d => d.id)) : new Set();
  const pages = Math.ceil(list.length / PAGE), slice = list.slice(page * PAGE, page * PAGE + PAGE);
  const { data: rows, error } = slice.length ? await db.from("doodle").select("id, strokes").in("id", slice.map(d => d.id)) : { data: [] };
  if (error) throw new Error(error.message);
  const s = new Map((rows || []).map(r => [r.id, r.strokes]));
  return { page, pages, total: list.length, phase: t.phase, items: slice.filter(d => s.get(d.id)).map(d => {
    const i = list.indexOf(d), it = { id: d.id, strokes: s.get(d.id), mine: d.email === me.email || undefined };
    if (podium.has(d.id)) { it.rank = i + 1; it.name = withName(NAMES, d.email, nameFrom(d.email)); }
    return it;
  }) };
}

async function bracketGet(x, me) {
  const now = Date.now();
  const [{ data: tally, error: tErr }, { data: mine, error: vErr }, banned] = await Promise.all([
    db.from("bracket_tally").select("match_no, side, votes").eq("week", x.week).eq("audience", audOf(x)),
    me.email ? db.from("bracket_voter").select("match_no").eq("week", x.week).eq("email", me.email) : { data: [] },
    me.email ? isBanned(me.email, "bracket") : false
  ]);
  if (tErr || vErr) throw new Error((tErr || vErr).message);
  const counts = new Map((tally || []).map(r => [r.match_no + "|" + r.side, r.votes || 0])), voted = new Set((mine || []).map(r => r.match_no));
  const matches = bracketState(x, counts, now).map(m => Object.assign(m, { voted: voted.has(m.m) || undefined,
    canVote: m.state === "open" && now < m.closesAt - STOP_AHEAD && m.a != null && m.b != null && !voted.has(m.m) && !banned }));
  const fin = matches[matches.length - 1];
  return { kind: "bracket", week: x.week, audience: audOf(x), question: x.prompt, entries: x.entries || [], size: (x.entries || []).length, now,
    nextAt: weekAt(x.week, WEEK_ENDS), matches, champion: fin && fin.win != null ? (fin.win ? fin.b : fin.a) : null, banned: banned || undefined };
}

/* ── POST ──────────────────────────────────────────────────────────────── */
export async function extraPost(body, res, me, NAMES, clock, o) {
  o = o || {};
  const action = String(body.action || "");
  if (!(await hasExtras())) return res.status(409).json({ error: "This isn't set up yet." });
  /* moderators: the planner's save, and reported drawings */
  if (action === "extrabatch" || action === "doodlemod") {
    if (!isAdmin(me.email)) return res.status(403).json({ error: "Moderators only." });
    if (action === "doodlemod") return doodleMod(body, res);
    return extraBatch(body, res, me, clock);
  }
  let x;
  try { x = await mineThisWeek(clock, me, o.staff); }
  catch (e) { console.error("extra:", e.message); return res.status(502).json({ error: "Couldn't save that. Try again." }); }
  if (action.startsWith("doodle")) {
    if (o.staff) return res.status(403).json({ error: "The doodle is for students." });
    if (!x || x.kind !== "doodle" || (body.week && String(body.week) !== x.week)) return res.status(409).json({ error: "That doodle has finished. Reload for this week's." });
    const scope = scopeFor(x, me);
    if (!scope) return res.status(403).json({ error: "This one is for students." });
    if (await isBanned(me.email, "doodle")) return res.status(403).json({ error: "A moderator has taken you off the doodles.", banned: true });
    const t = doodleTimes(x.week, Date.now());
    if (action === "doodledraw") return doodleDraw(body, res, me, x, scope, t);
    if (action === "doodlevote") return doodleVote(body, res, me, x, scope, t);
    if (action === "doodlereport") return doodleReport(body, res, me, x, scope, t);
  }
  if (action === "bracketvote") {
    if (!x || x.kind !== "bracket" || String(body.week || "") !== x.week) return res.status(409).json({ error: "That bracket has finished. Reload for this week's." });
    return bracketVote(body, res, me, x);
  }
  return res.status(400).json({ error: "Unknown action." });
}

async function doodleDraw(body, res, me, x, scope, t) {
  if (t.phase !== "draw") return res.status(409).json({ error: "Drawing has closed. Voting is open now." });
  if (limited("doodledraw:" + me.email, 20, 3600e3)) return slowDown(res);
  const c = cleanStrokes(body.strokes);
  if (c.error) return res.status(400).json({ error: c.error === "big" ? "That drawing is too big to save. Try it with fewer strokes."
    : c.error === "empty" ? "Draw something first." : "That drawing couldn't be read." });
  const { data: had, error: rErr } = await db.from("doodle").select("id, status").eq("week", x.week).eq("email", me.email).maybeSingle();
  if (rErr) { console.error("doodle read:", rErr.message); return res.status(502).json({ error: "Couldn't save your drawing. Try again." }); }
  if (had && had.status === "removed") return res.status(403).json({ error: "A moderator took your drawing down." });
  const now = new Date().toISOString();
  let error;
  if (had) ({ error } = await db.from("doodle").update({ strokes: c.strokes, scope, audience: audOf(x), updated_at: now }).eq("id", had.id));
  else {
    ({ error } = await db.from("doodle").insert({ id: newId(), week: x.week, audience: audOf(x), scope, email: me.email, strokes: c.strokes }));
    /* two saves at once: the other made the row, so this one updates it */
    if (error && /duplicate|unique/i.test(error.message))
      ({ error } = await db.from("doodle").update({ strokes: c.strokes, scope, updated_at: now }).eq("week", x.week).eq("email", me.email).neq("status", "removed"));
  }
  if (error) { console.error("doodle save:", error.message); return res.status(502).json({ error: "Couldn't save your drawing. Try again." }); }
  return res.status(200).json({ ok: true });
}

async function doodleVote(body, res, me, x, scope, t) {
  if (t.phase === "draw") return res.status(409).json({ error: "Voting opens on Wednesday at 3:15pm." });
  if (t.phase !== "vote" || Date.now() >= t.revealAt - STOP_AHEAD) return res.status(409).json({ error: "Voting has closed. The top three are out at noon." });
  if (limited("doodlevote:" + me.email, 12, 60e3)) return slowDown(res);
  const wins = [], loses = [], nonces = new Set();
  for (const v of (Array.isArray(body.votes) ? body.votes : []).slice(0, PAIRS * 2)) {
    const tk = v && verify(v.t, me.email);
    if (!tk || tk.week !== x.week || nonces.has(tk.nonce)) continue;
    const w = String(v.w || "");
    if (w !== tk.a && w !== tk.b) continue;
    nonces.add(tk.nonce); wins.push(w); loses.push(w === tk.a ? tk.b : tk.a);
  }
  let accepted = 0;
  if (wins.length) {
    /* first, that you've judged this many (capped at VOTE_MAX)... */
    const { data: n, error } = await db.rpc("doodle_count", { p_week: x.week, p_email: me.email, p_n: wins.length, p_max: VOTE_MAX });
    if (error) { console.error("doodle voter:", error.message); return res.status(502).json({ error: "Couldn't save your votes. Try again." }); }
    accepted = Math.max(0, Number(n) || 0);
    /* ...then, separately and with no name on it, the wins and appearances */
    if (accepted) {
      const { error: bErr } = await db.rpc("doodle_bump", { p_win: wins.slice(0, accepted), p_lose: loses.slice(0, accepted) });
      if (bErr) {
        console.error("doodle count failed");                       // never log the choices
        await db.rpc("doodle_count", { p_week: x.week, p_email: me.email, p_n: -accepted, p_max: VOTE_MAX });
        return res.status(502).json({ error: "Couldn't save your votes. Try again." });
      }
      [...nonces].slice(0, accepted).forEach(useNonce);
    }
  }
  const capped = wins.length > accepted;
  let more = { pairs: [], drawings: {} };
  if (!capped && body.more !== false) try { more = await pairsFor(x, scope, me); } catch (e) { console.error(e.message); }
  return res.status(200).json({ ok: true, accepted, capped: capped || undefined, ...more });
}

async function doodleReport(body, res, me, x, scope, t) {
  if (t.phase === "draw") return res.status(409).json({ error: "There's nothing to report yet." });
  if (limited("doodlereport:" + me.email, 6, 3600e3)) return slowDown(res);
  const id = String(body.id || "");
  if (!/^[a-z0-9]{1,40}$/i.test(id)) return res.status(400).json({ error: "That isn't a drawing." });
  const { data: d, error } = await db.from("doodle").select("id, week, scope, email, status, cleared").eq("id", id).maybeSingle();
  if (error) { console.error("doodle report:", error.message); return res.status(502).json({ error: "Couldn't send that. Try again." }); }
  if (!d || d.week !== x.week || d.scope !== scope || d.status === "removed") return res.status(404).json({ error: "That drawing has gone already." });
  if (d.email === me.email) return res.status(400).json({ error: "That one's yours." });
  const { error: iErr } = await db.from("doodle_report").insert({ doodle_id: id, email: me.email });
  if (iErr && !/duplicate|unique/i.test(iErr.message)) { console.error("doodle report:", iErr.message); return res.status(502).json({ error: "Couldn't send that. Try again." }); }
  /* hidden at once, until a moderator looks (unless a moderator has already kept it) */
  if (!d.cleared && d.status === "ok") await db.from("doodle").update({ status: "held" }).eq("id", id).eq("status", "ok");
  forgetRanks();
  return res.status(200).json({ ok: true, hidden: !d.cleared });
}

async function doodleMod(body, res) {
  const id = String(body.id || ""), what = String(body.do || "");
  if (!/^[a-z0-9]{1,40}$/i.test(id) || !["keep", "remove"].includes(what)) return res.status(400).json({ error: "Keep or remove a drawing." });
  const { error } = await db.from("doodle").update(what === "keep" ? { status: "ok", cleared: true } : { status: "removed" }).eq("id", id);
  if (error) { console.error("doodle mod:", error.message); return res.status(502).json({ error: "Couldn't save that." }); }
  forgetRanks();
  return res.status(200).json({ ok: true });
}

async function bracketVote(body, res, me, x) {
  const m = parseInt(body.m, 10), side = body.side === 1 || body.side === "1" ? 1 : body.side === 0 || body.side === "0" ? 0 : -1;
  if (!Number.isInteger(m) || side < 0) return res.status(400).json({ error: "Pick one." });
  if (await isBanned(me.email, "bracket")) return res.status(403).json({ error: "A moderator has taken you off the bracket.", banned: true });
  if (limited("bracketvote:" + me.email, 30, 60e3)) return slowDown(res);
  const now = Date.now();
  const { data: tally, error: tErr } = await db.from("bracket_tally").select("match_no, side, votes").eq("week", x.week).eq("audience", audOf(x));
  if (tErr) { console.error("bracket read:", tErr.message); return res.status(502).json({ error: "Couldn't save your vote. Try again." }); }
  const match = bracketState(x, new Map((tally || []).map(r => [r.match_no + "|" + r.side, r.votes || 0])), now).find(z => z.m === m);
  if (!match || match.state !== "open" || now >= match.closesAt - STOP_AHEAD || match.a == null || match.b == null)
    return res.status(409).json({ error: match && match.state === "later" ? "That match hasn't started." : "That match has closed. The result is at 3:15pm." });
  /* that you've voted on this match (the key stops a second vote)... */
  const { error: vErr } = await db.from("bracket_voter").insert({ week: x.week, email: me.email, match_no: m });
  if (vErr) {
    if (/duplicate|unique/i.test(vErr.message)) return res.status(409).json({ error: "You've already voted on this one." });
    console.error("bracket voter:", vErr.message);
    return res.status(502).json({ error: "Couldn't save your vote. Try again." });
  }
  /* ...and, with no name on it, one more for that side */
  const { error: bErr } = await db.rpc("bracket_bump", { p_week: x.week, p_audience: audOf(x), p_match: m, p_side: side });
  if (bErr) {
    console.error("bracket count failed");
    await db.from("bracket_voter").delete().eq("week", x.week).eq("email", me.email).eq("match_no", m);
    return res.status(502).json({ error: "Couldn't save your vote. Try again." });
  }
  return res.status(200).json({ ok: true });
}

/* ── moderators: the planner ───────────────────────────────────────────── */
async function adminExtras(clock, NAMES) {
  const [{ data: rows, error }, { data: held, error: hErr }, { count: drawn }] = await Promise.all([
    db.from("weekly_extra").select("week, audience, kind, prompt, entries, time_limit, created_by").gte("week", addDays(clock.week, -7 * 20)).order("week").limit(500),
    db.from("doodle").select("id, week, audience, scope, email, strokes, created_at, updated_at").eq("status", "held").order("updated_at", { ascending: false }).limit(60),
    db.from("doodle").select("id", { count: "exact", head: true }).eq("week", clock.week)
  ]);
  if (error || hErr) throw new Error((error || hErr).message);
  const ids = (held || []).map(d => d.id);
  const { data: reps } = ids.length ? await db.from("doodle_report").select("doodle_id").in("doodle_id", ids).limit(5000) : { data: [] };
  const n = new Map(); for (const r of reps || []) n.set(r.doodle_id, (n.get(r.doodle_id) || 0) + 1);
  const prompt = new Map((rows || []).map(r => [r.week + "|" + audOf(r), r.prompt]));
  return {
    on: true, drawnThisWeek: drawn || 0,
    rows: (rows || []).map(r => ({ week: r.week, audience: audOf(r), kind: r.kind, prompt: r.prompt, timeLimit: r.time_limit || 0,
      entries: Array.isArray(r.entries) ? r.entries : [], by: withName(NAMES, r.created_by, nameFrom(r.created_by)) })),
    /* reported drawings waiting for a moderator: the artist by name (moderators only), never who reported */
    reports: (held || []).map(d => ({ id: d.id, week: d.week, prompt: prompt.get(d.week + "|" + audOf(d)) || "", year: String(d.scope).split(":").pop(),
      name: withName(NAMES, d.email, nameFrom(d.email)), email: d.email, strokes: d.strokes, reports: n.get(d.id) || 0 }))
  };
}

/* one week's extra (for one audience), checked and saved: { ok } or { status, error } */
async function extraSetOne(b, me, clock) {
  const week = String(b.week || ""), aud = AUDIENCES.includes(b.audience) ? b.audience : "all", kind = String(b.kind || "");
  if (!isMonday(week) || week < clock.week) return { status: 400, error: "Pick this week or a later Monday." };
  if (kind !== "doodle" && kind !== "bracket") return { status: 400, error: "Pick a doodle or a bracket." };
  const row = { week, audience: aud, kind, created_by: me.email, entries: null, time_limit: 0 };
  if (kind === "doodle") {
    row.prompt = clean(b.prompt, MAX_PROMPT);
    if (row.prompt.length < 3) return { status: 400, error: "Write the doodle's prompt." };
    const secs = Math.round(Number(b.timeLimit) || 0);
    if (!(secs >= 0 && secs <= 30 * 60)) return { status: 400, error: "A time limit is 0 to 30 minutes." };
    row.time_limit = secs;
  } else {
    row.prompt = clean(b.prompt, MAX_QUESTION);
    if (row.prompt.length < 5) return { status: 400, error: "Write the bracket's question." };
    const list = (Array.isArray(b.entries) ? b.entries : []).map(e => clean(e, MAX_ENTRY)).filter(Boolean);
    if (list.length !== 8 && list.length !== 16) return { status: 400, error: "A bracket needs exactly 8 or 16 entries (it has " + list.length + ")." };
    if (new Set(list.map(e => e.toLowerCase())).size !== list.length) return { status: 400, error: "Two entries are the same." };
    row.entries = list;
  }
  /* this week: only if it has none yet (a new row; nothing to change) */
  if (week === clock.week) {
    const { error } = await db.from("weekly_extra").insert(row);
    forget(week);
    if (error) return /duplicate|unique/i.test(error.message) ? { status: 409, error: "This week's extra is live, so it can't be changed." }
      : (console.error("extra set:", error.message), { status: 502, error: "Couldn't save that." });
    return { ok: true };
  }
  const why = lockedWeek(week, clock);
  if (why) return { status: 409, error: why.replace("question", "extra") };
  const { error } = await db.from("weekly_extra").upsert(row, { onConflict: "week,audience" });
  forget(week);
  if (error) { console.error("extra set:", error.message); return { status: 502, error: "Couldn't save that." }; }
  return { ok: true };
}
async function extraDelOne(b, clock) {
  const week = String(b.week || ""), aud = AUDIENCES.includes(b.audience) ? b.audience : "all";
  if (!isMonday(week)) return { status: 400, error: "That isn't a week." };
  const why = lockedWeek(week, clock);
  if (why) return { status: 409, error: why.replace("question", "extra") };
  const { error } = await db.from("weekly_extra").delete().eq("week", week).eq("audience", aud);
  forget(week);
  if (error) return { status: 502, error: "Couldn't remove that." };
  return { ok: true };
}
/* the planner's Save: { set: [...], remove: [{ week, audience }] }, each checked and saved on its own */
async function extraBatch(body, res, me, clock) {
  const keyOf = x => String(x.week || "") + "|" + (AUDIENCES.includes(x.audience) ? x.audience : "all");
  const sets = new Map((Array.isArray(body.set) ? body.set : []).filter(x => x && typeof x === "object").map(x => [keyOf(x), x]));
  const removes = new Map((Array.isArray(body.remove) ? body.remove : []).filter(x => x && typeof x === "object").map(x => [keyOf(x), x]));
  for (const k of sets.keys()) removes.delete(k);
  const jobs = [...sets.values()].slice(0, 80).map(x => ({ x, run: () => extraSetOne(x, me, clock) }))
    .concat([...removes.values()].slice(0, 80).map(x => ({ x, removed: true, run: () => extraDelOne(x, clock) })));
  if (!jobs.length) return res.status(400).json({ error: "Nothing to save." });
  const results = [];
  for (const j of jobs) {
    let r;
    try { r = await j.run(); } catch (e) { console.error("extra batch:", e.message); r = { error: "Couldn't save that." }; }
    results.push({ week: String(j.x.week || ""), audience: keyOf(j.x).split("|")[1], removed: !!j.removed, ok: !!r.ok, error: r.ok ? undefined : r.error });
  }
  return res.status(200).json({ results });
}

/* for the local tests */
export const _test = { bracketPlan, bracketState, doodleTimes, verify, sign, cleanStrokes, SCHEDULE };
