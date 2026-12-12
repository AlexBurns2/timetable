# Handoff — adding a database (sync, daily Guess Who, realtime)

You're picking up an existing, working school-timetable web app. The owner (Alex)
wants to add server-side state in three phases. This doc is everything you need to
do it without the prior conversation. A visual version of the plan lives at
<https://claude.ai/code/artifact/6466d2e1-a842-4f5e-b19e-d59a33dfcf04>.

> **STATUS (2026-09-12):** Phases 0, 1 and 2 are **built** and browser-tested
> against mocks, and a lot has been added on top since. See
> **§8 "Built since the original handoff"** for everything newer — that section is
> the current picture; §§2–7 are still accurate as background and as the Phase 3 plan.
> - Phase 1 (settings sync): `api/_supabase.js`, `api/prefs.js`, exported auth
>   helpers in `api/timetable.js`, sync client in `theme.js` / `index.html`.
> - Phase 2 (daily Guess Who): `api/_daily.js`, `api/daily.js`,
>   `api/daily-generate.js`, `vercel.json` cron, `fetchAsOwner` in
>   `api/timetable.js`, and `BUILD.dailyguess` + `TT.api` on the client.
> - Shared weekly Tetris leaderboard: `api/tetris.js` + `BUILD.tetris` — the
>   same whoami-verified, service-role pattern (table `tetris_score`).
>
> **Tables to create** (SQL in SETUP.md): `prefs`, `daily_puzzle`, `daily_result`, `calendar_event`,
> `tetris_score`, `zen_score`, `game_score`, `game_state`, `sprint_best`,
> `zen_board`, `shared_deck` (public flashcards), `forum_post` (home-page forum),
> **`onboarding`** (first-run tutorials).
> Set `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY`, `OWNER_EMAIL` (owner-only admin
> tools), optionally `CRON_SECRET`, then redeploy.
> **Phase 3 (realtime boards/multiplayer) is still unbuilt**; §6 is its plan. The
> home-page forum (§8) is a plain request/response board, not the realtime one.

**Golden rules**
- The browser never gets a database key. All DB access goes through the Vercel
  serverless function in `api/`, which already authenticates the caller.
- Identity = the user's **school email**, proven by their school login. No new
  accounts, no passwords stored in your DB.
- Keep each phase shippable on its own. Do Phase 1 fully before touching Phase 2.
- After any change, verify: `node --check` the JS, and test the route locally.

---

## 1. The project as it stands

**Location:** `B:\Alex\timetable` (Windows; the shell is Git Bash / PowerShell).
Not currently a git repo unless Alex has since run `git init`.

**Deploy:** Vercel project, live at `https://timetable-iota-ten.vercel.app`
(custom domain `mscunofficial.com` may be in progress). Vercel serves **both** the
static pages and the `/api/*` function from the same origin.

**Files:**
| File | What it is |
|---|---|
| `index.html` | the timetable app (all its own JS/CSS inline) |
| `theme.js` | **shared** theme + settings + a small API helper; loaded by every page |
| `theme.css` | shared design tokens + all skins |
| `site.css` | shared furniture for the non-timetable pages |
| `home.html` `notes.html` | hub, scratchpad |
| `games.html` `revision.html` | two pages over the shared `games.css` + `games.js` (see 8.10) |
| `calendar.html` | shared calendar (see 8.9) |
| `tour.js` | first-run tutorials, loaded by every page that has one (see 8.11) |
| `api/timetable.js` | the Vercel serverless proxy (Node, ESM) — **all server code lives here today** |
| `package.json` | `{"type":"module","private":true}` — add deps here |
| `SETUP.md` | deploy + feature docs (read it for context) |

**Local testing pattern used throughout this project:** a tiny Node http server
that serves the files and mocks `/api/*`. Example that proxies the real school
API is unnecessary — mock the JSON. Start it with `node srv.mjs` in a scratch dir,
open `http://localhost:8790/`. Seed a login in the browser console:
```js
localStorage.setItem('tt.creds', JSON.stringify({email:'alex.burns6@education.nsw.gov.au', password:'x'}));
localStorage.setItem('tt.email', JSON.stringify('alex.burns6@education.nsw.gov.au'));
```

---

## 2. The auth model (critical — reuse it, don't reinvent)

Everyone signs in with **their own** school credentials, stored on-device:
- `localStorage['tt.creds']` = `{ email, password }`
- The browser sends them as **headers** `X-School-Email` / `X-School-Password`
  (never query params) on every API call.
- `api/timetable.js` reads those headers, calls `getToken(apiBase, email, password)`
  against the school API, and gets a **JWT**. That JWT's decoded payload is:
  ```json
  { "emailAddress": "alex.burns6@education.nsw.gov.au", "groups": ["student","yr11"], ... }
  ```
  So a valid token **proves** the caller owns that email, and tells you their year.

Helpers **already in `api/timetable.js`** you will reuse:
- `getToken(apiBase, email, password)` → cached JWT (per-account cache).
- `decodeJwtPayload(token)` → the claims object above.
- `normaliseEmail`, `listEnv`, CORS header logic at the top of `handler()`.

Existing query routes in `api/timetable.js` (all in one `handler`):
- `?email=<user>` → timetable + bellTimes + startDate + profile
- `?class=<ClassCode>` → class roster (`/api/timetable/class/{code}`)
- `?group=student|teacher` → whole-school directory (`/api/group/{g}`) — **already added**
- `?diag=1` → connectivity probe (moderators only since 8.115)

**Env vars on Vercel** (Settings → Environment Variables):
`SCHOOL_EMAIL`, `SCHOOL_PASSWORD`, `SCHOOL_API_BASE`
(`https://intranet.nbscmanlys-h.schools.nsw.edu.au`), `SCHOOL_TOKEN_PATH`
(`/api/token`), `ALLOWED_ORIGIN`, `ALLOWED_EMAILS` (optional), `EMAIL_DOMAIN`.

**Frontend API helper** — `theme.js` exposes `window.TT`:
- `TT.apiGet(params)` — GETs `/api/timetable` with `params` as query, adds the
  `X-School-*` headers from `tt.creds`, returns parsed JSON. **Use this** for new
  client calls (works same-origin; drops to a relative URL automatically).
- `TT.myEmail()` — the currently-viewed email.
- `TT.get(key, default)` / `TT.set(key, value)` — JSON-safe localStorage.

**localStorage keys** are all `tt.*`: `skin mode view header custom room weekletter
outline progress zen textscale zoom contrast motion email creds colours stats
notes gwdiff cache`. Phase 1 syncs exactly this set (minus `creds` and `cache`).

---

## 3. Phase 0 — provision Supabase (do this first)

Vercel's own KV/Postgres are retired; databases come from the **Vercel
Marketplace** now. Use **Supabase** (Postgres + Realtime + a JWT layer) — it's the
only option that carries all three phases without a rewrite.

1. Vercel project → **Storage** → **Browse Marketplace** → **Supabase** → Create.
   It injects env vars: `SUPABASE_URL`, `SUPABASE_ANON_KEY`,
   `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET` (names may vary slightly —
   check what the integration actually adds).
2. Add the dep: in `package.json` add `"dependencies": { "@supabase/supabase-js": "^2" }`
   (and `"jsonwebtoken": "^9"` for Phase 3). Vercel installs on deploy.
3. Create `api/_supabase.js`:
   ```js
   import { createClient } from "@supabase/supabase-js";
   import { getToken, decodeJwtPayload } from "./timetable.js"; // export these two if not already
   export const db = createClient(process.env.SUPABASE_URL,
     process.env.SUPABASE_SERVICE_ROLE_KEY, { auth: { persistSession: false } });
   export async function whoami(req){
     const email = req.headers["x-school-email"], pass = req.headers["x-school-password"];
     if (!email || !pass) return null;
     const apiBase = (process.env.SCHOOL_API_BASE||"").replace(/\/+$/,"");
     try {
       const auth = await getToken(apiBase, email, pass);
       const c = decodeJwtPayload(auth.token) || {};
       const year = (c.groups||[]).map(g => (String(g).match(/yr?(\d+)/i)||[])[1]).find(Boolean);
       return { email: String(c.emailAddress||email).toLowerCase(), year };
     } catch { return null; }
   }
   ```
   > `api/timetable.js` currently keeps `getToken`/`decodeJwtPayload` as module-local
   > functions. Add `export` to both (they have no side effects on import), or copy
   > the auth snippet into `_supabase.js`. Confirm importing `timetable.js` doesn't
   > run the handler at import time — it only exports `default`, so it's fine.

**GUARD:** `SUPABASE_SERVICE_ROLE_KEY` bypasses all row security. It may only ever
appear in `api/*`. Never put it in any `.html`, `theme.js`, or client bundle.

**CORS note:** new `api/*.js` files don't inherit the CORS headers that
`timetable.js` sets. Since the page and API share an origin on Vercel, same-origin
requests need no CORS. But if the app is *also* served from GitHub Pages, either
(a) serve only from Vercel, or (b) copy the `Access-Control-Allow-*` + `OPTIONS`
handling from the top of `timetable.js`'s `handler` into each new route.

---

## 4. Phase 1 — per-user settings sync

Mirror the `tt.*` bag to a row keyed by email. localStorage stays as the offline
cache + instant paint; the server copy wins on load.

**SQL** (Supabase → SQL editor):
```sql
create table prefs (
  email      text primary key,
  data       jsonb not null default '{}',
  updated_at timestamptz not null default now()
);
```

**Route** `api/prefs.js`:
```js
import { db, whoami } from "./_supabase.js";
export default async function handler(req, res){
  const me = await whoami(req);
  if (!me) return res.status(401).json({ error: "Sign in first." });
  if (req.method === "GET"){
    const { data } = await db.from("prefs").select("data,updated_at")
      .eq("email", me.email).maybeSingle();
    return res.json(data || { data: {} });
  }
  if (req.method === "PUT"){
    await db.from("prefs").upsert({ email: me.email, data: req.body,
      updated_at: new Date().toISOString() });
    return res.json({ ok: true });
  }
  res.status(405).end();
}
```

**Client wiring** in `theme.js` (it already has `get`/`set`/`apply` and reads
`tt.creds`). Add:
```js
function authHeaders(){
  const c = get('tt.creds', null), h = { 'Content-Type':'application/json' };
  if (c && c.email && c.password){ h['X-School-Email']=c.email; h['X-School-Password']=c.password; }
  return h;
}
async function syncPull(){
  try {
    const r = await fetch('/api/prefs', { headers: authHeaders(), cache:'no-store' });
    if (!r.ok) return;
    const { data } = await r.json();
    for (const [k,v] of Object.entries(data||{})) set(k, v);  // server wins
    apply();
  } catch {}
}
let pushT; function syncPush(){
  clearTimeout(pushT);
  pushT = setTimeout(() => {
    const blob = {};
    for (let i=0;i<localStorage.length;i++){ const k = localStorage.key(i);
      if (k.startsWith('tt.') && k!=='tt.creds' && k!=='tt.cache') blob[k]=get(k); }
    fetch('/api/prefs', { method:'PUT', headers: authHeaders(), body: JSON.stringify(blob) }).catch(()=>{});
  }, 800);
}
```
Call `syncPull()` once after a login exists; call `syncPush()` from wherever
settings are written (the `set()` helper is a good single choke point — but don't
push on *every* keystroke; the debounce handles that). **Test:** change a setting
on one browser profile, `syncPull()` in another, confirm it lands.

**Conflict policy:** last-write-wins on `updated_at`. Fine for one person, few
devices. Don't build per-key merge unless it becomes a real problem.

---

## 5. Phase 2 — daily Guess Who (Wordle-style)

The repo already has a Guess Who game in `games.html` with tiered hints and a
`?group=student` directory + `?class=` rosters. The daily version:
- picks the mystery person **on the server** so everyone in a year sees the **same**
  one, chosen **once per day**;
- **never sends the answer to the browser** — guesses are graded server-side.

Keep the pool to the **player's own year** (privacy — same footing as the existing
"grade" mode). A whole-school daily would surface strangers.

**SQL:**
```sql
create table daily_puzzle (
  date    date not null,
  year    text not null,
  target  jsonb not null,     -- {name, hints...} — server-held, never returned raw
  candidates jsonb not null,  -- the year's name list for the picker/datalist
  primary key (date, year)
);
create table daily_result (
  email   text not null,
  date    date not null,
  year    text not null,
  guesses int,
  won     boolean,
  primary key (email, date)
);
```

**Generation** — a Vercel Cron writes the day's puzzle for each year at midnight
Sydney. `vercel.json`:
```json
{ "crons": [ { "path": "/api/daily-generate", "schedule": "0 13 * * *" } ] }
```
(13:00 UTC ≈ 00:00 AEDT; adjust for DST if it matters.) Vercel sends
`Authorization: Bearer <CRON_SECRET>` if you set a `CRON_SECRET` env var — check it
in the route so only cron can trigger generation. `api/daily-generate.js`:
- fetch the student directory (reuse the `/api/group/student` logic or call it),
- for each year `7..12`: filter, pick a **date-seeded** index (`hash(date+':'+year) %
  n`) so it's deterministic, `upsert` into `daily_puzzle` with
  `onConflict:"date,year", ignoreDuplicates:true` (first write wins, so a re-run
  can't change today's answer),
- precompute the hint payload (reuse the hint tiers from the existing game).
- Add a **lazy fallback**: if `/api/daily` is asked for a (date,year) with no row,
  generate it on the spot then. Covers cold starts and missed crons.

**Play routes:**
- `GET /api/daily?year=11` → `{ attempt, hints:[…revealed so far], candidates:[…names], done }`
  (reads `daily_result` for this user to know their attempt count; returns hints up
  to that many; **omits the answer**).
- `POST /api/daily/guess` `{ guess }` → compares to `daily_puzzle.target.name`
  server-side, upserts `daily_result`, returns `{ correct, nextHint?, streak,
  answer? (only once finished) }`.

**Streak** = consecutive prior dates in `daily_result` where `won` — compute on read.

**Frontend:** add a "Daily" toggle/mode to the Guess Who game in `games.html`. It
should call `TT.apiGet` won't fit (that hits `/api/timetable`), so add a small
`TT.api(path, params, opts)` or just `fetch('/api/daily…', {headers: authHeaders})`.
Show the streak on the game card via the existing `tt.stats` pattern, or read it
from the server response.

---

## 6. Phase 3 — realtime multiplayer + message boards (later)

Only phase where the browser talks to Supabase **directly** (websockets can't be
proxied through serverless). Safe because the browser must first get a
short-lived Supabase JWT from your function, and Row-Level Security enforces
"act only as yourself".

**Token bridge** `api/realtime-token.js`:
```js
import jwt from "jsonwebtoken";
import { whoami } from "./_supabase.js";
export default async function handler(req, res){
  const me = await whoami(req);
  if (!me) return res.status(401).end();
  const token = jwt.sign(
    { sub: me.email, role: "authenticated", year: me.year,
      exp: Math.floor(Date.now()/1000) + 3600 },
    process.env.SUPABASE_JWT_SECRET);
  res.json({ token });   // browser: supabase.realtime.setAuth(token)
}
```

**Board table + RLS:**
```sql
create table messages (
  id bigint generated always as identity primary key,
  board text not null, email text not null, name text not null,
  body text not null check (length(body) between 1 and 500),
  created_at timestamptz default now()
);
alter table messages enable row level security;
create policy read  on messages for select using (true);
create policy write on messages for insert with check (email = auth.jwt() ->> 'sub');
```
Client: create a browser `supabase` client with `SUPABASE_ANON_KEY` (public,
fine), call `setAuth(token)`, then
`supabase.channel('board:general').on('postgres_changes', {event:'INSERT',
schema:'public', table:'messages'}, cb).subscribe()`. Insert via the same client
(RLS lets you insert only rows where `email` matches your token's `sub`).

Realtime primitives: **Postgres Changes** (boards, leaderboards), **Broadcast**
(ephemeral game moves), **Presence** (lobby/who's-online). A turn-based game =
a `rooms` row + Broadcast for moves + one final result write. **Build the board
first** — it exercises the whole auth bridge with the least game logic.

**Moderation:** every post carries a verified school email → real accountability.
Add a `hidden boolean` column + a report action before opening a board school-wide.

---

## 7. Build order & cautions

1. Provision Supabase; get `_supabase.js` + `whoami` working via a throwaway test route.
2. Ship **Phase 1** (sync). Once two devices agree, the identity plumbing is proven.
3. Add **Phase 2** (daily). Reuses existing directory + hint code; only new idea is
   server-side selection/grading + a cron.
4. **Phase 3**: token route is the hard 20%, the board is the easy 80%.

- **Never cache the whole-school directory publicly.** It's real personal data —
  every read behind a verified token, store only fields a game needs, use
  `Cache-Control: private, no-store` (the existing code already does this for
  own-login responses; match it).
- Confirm `package.json` deps deploy (Vercel installs them). ESM only (`type:module`).
- The owner's threat model is low-stakes (a school tool), but the school password
  still lives in `localStorage` in plain text — don't widen that exposure.

---

## 8. Built since the original handoff (current picture)

Everything below is **built and browser-tested against the mock** unless marked
otherwise. `home.html` is the hub. All of it is client-side plus the `api/`
routes listed.

> **Note on file layout (changed).** `games.html` used to be one self-contained
> file. Its CSS and JS now live in `games.css` and `games.js`, and **two pages
> share them**: `games.html` and `revision.html`. See 8.10.

### 8.1 New / changed API routes

| Route | What it does | Table |
|---|---|---|
| `api/decks.js` | Public flashcard decks — publish, browse by category, import, delete own | `shared_deck` |
| `api/forum.js` | **New.** Home-page forum: threads + one level of replies, delete own (or owner) | `forum_post` |
| `api/leaderboard.js` | Generic arcade boards **+ `?users=1`** (owner-only roster of everyone who has used the site) | `game_score` |
| `api/_daily.js` | Daily Guess Who engine — **hint generation rewritten** (below) | `daily_puzzle` |
| `api/calendar.js` | Shared calendar, Google iCal import | `calendar_event` |
| `api/onboarding.js` | **New.** Which first-run tutorials a person has been shown, **+ `?all=1`** (owner-only roster) | `onboarding` |

`forum_post` SQL:

```sql
create table forum_post (
  id         text primary key,
  email      text not null,
  body       text not null,
  parent     text,                       -- null = thread, else the thread id
  created_at timestamptz not null default now()
);
create index forum_post_parent_idx on forum_post (parent, created_at);
```

**`?users=1`** is the engagement view behind the Admin game's first tab. It unions
`prefs` (a row appears the first time someone's settings sync after login — the
closest thing to a sign-in log), `game_score` and `daily_result`, and returns
`{email, name, last, scores, days}` sorted by last-seen. Gated to `OWNER_EMAIL`;
read-only, it never writes.

### 8.2 Guess Who hints — randomised, and no longer name-only

The complaint was that the daily and "My grade" games always opened with the same
hints in the same order (letter counts, then first letters).

- **Tiered + shuffled.** Hints are grouped by how much they give away (vague →
  medium → strong → nearly the answer) and shuffled *within* each tier, so the
  order is fresh but the giveaways still land last. The full-name reveal
  (`Their name reads J o _ d a n L e _`) is kept out of the shuffle entirely and
  is **always the final hint**.
- **Much bigger vocabulary:** vowel counts, whole-name length, double letters,
  vowel/consonant start, alphabet half, name endings, initials — on top of the
  original lengths/first letters.
- **Daily (`api/_daily.js`)** seeds its shuffle from `date + ":" + year`, so the
  order varies day to day but is **identical for everyone in the year all day**
  and stable across reloads — the Wordle property is preserved.
- **Real content hints.** `studiesOf()` reads the target's own timetable via
  `fetchAsOwner('/api/timetable/<email>')` at generation time and stores
  `subjects` + `teachers` on the puzzle, giving hints like *"They take Drama"* and
  *"One of their teachers is Mr Nguyen"*. Viewer-independent, so the daily stays shared.
- **Existing puzzles keep working.** Hints are recomputed from the stored target on
  every read, and older `daily_puzzle` rows simply have no `subjects` — those
  hints are skipped and it falls back to name shapes. Nothing is regenerated and
  no target ever changes.
- **Infinite Guess Who** (`BUILD.guesswho`) got the same vocabulary, plus
  `withClassInfo()`, which folds the shared-class pool's subject data into the
  **My grade** and **Whole school** pools. That's why those modes can now say
  *"They take PDHPE"*, *"They are in 2 of your classes"* and *"They have a class
  with A Smith"* (via the new `gwData.subjTeacher` map) instead of only name shapes.
- A round is ~9 hints (was 7).

### 8.3 Revision games — content + spaced repetition

`revGame(host, opts)` drives every Revision game. A topic is either
`{id, name, gen}` (a procedural generator) or `{id, name, bank}` (a curated
array of `{q, a, w}` MC items). Games are either flat (`topics`) or modular
(`modules: [{id, name, topics}]`, with a module pill row + subtopic multi-select).

- **Subjects:** Maths, Chemistry (4 modules), Physics (4 modules), **Engineering**
  (5 modules), **Software** (renamed from Python; predict-output + write-code).
- **Engineering content** is drawn from the Year 11 *Materials & grain structure*
  study guide: steels, cast irons, heat treatment, structure & properties,
  mechanics — ~72 curated questions.
- **Microstructure diagrams** (`microSVG(kind)`): a **Voronoi grain tessellation**
  clipped to a circle, matching the study guide's drawing style. Hatching =
  pearlite (each colony gets its own lamellae angle, drawn as real clipped lines,
  not a `<pattern>`); solid fill = graphite. Kinds: `low`, `med`, `eutectoid`,
  `high` (pale cementite network), `grey` (flakes), `nodular`, `white`,
  `malleable` (rosettes). Grains come from a **seeded PRNG** (`mulberry32`) so each
  kind always looks the same. All theme tokens — works light and dark.
- **Spaced repetition** (the fix for "it asks the same question repeatedly"):
  `revGame` keeps `tt.rev_<key>_hist` = `{sig: [seen, wrong]}`, persisted and
  synced. `nextQ()` picks a **subtopic fairly** (so procedural subtopics aren't
  starved by a big unseen bank), then biases **which question within it** toward
  never-seen (big boost) and previously-wrong (revisit boost), decaying ones you
  keep getting right. A recent-window capped just below the pool size guarantees
  **no back-to-back repeats**. Curated questions carry a stable `key` (bank index,
  or an explicit `key:` on the chem/software generators); purely numeric
  generators stay fresh via new numbers and aren't tracked (which would bloat the
  history).

### 8.4 Home page

- Six tiles (Timetable, Revision, Calendar, Notes, Games, Resources), then a
  **forum** (post, reply, relative timestamps, delete your own). Styles live in
  `site.css` under "forum (home page)".
- Removed: the old footer ("Theme follows you across every page." + "Back to
  timetable →"), the "Your timetable, your notes…" lede, and the "What's new"
  list (its `.features` CSS went with it).
- Gotcha worth remembering: `.freplybox{display:flex}` beats the `[hidden]`
  attribute, so there is an explicit `.freplybox[hidden]{display:none}`. The same
  bug bit the Tetris undo/redo buttons earlier — if something won't hide, check
  for a `display` rule outranking `[hidden]`.

### 8.5 Cautions for the next person

- **Don't regenerate or mutate `daily_puzzle` rows.** Targets must stay put;
  change hints only through `buildHints`, which is recomputed on read.
- `studiesOf()` is best-effort and wrapped in try/catch — if the school API
  changes shape, the daily silently falls back to name-only hints rather than
  failing to build a puzzle. Keep it that way.
- `games.js` is now a plain `.js` file, so `node --check games.js` works. Pages
  still carry inline `<script>` blocks; syntax-check those by extracting them and
  running each through `new vm.Script(...)` (`node --check` won't take HTML). One
  script does both; keep using it, because it is what catches the classic
  own-goal of putting an apostrophe inside a single-quoted string while editing
  copy.
- The mock server used for all of this lives in the scratchpad
  (`gamesmock.mjs`, port 8792; `calmock.mjs`, port 8793) and mirrors every
  `/api/*` route including `/api/forum`, `/api/calendar`, `/api/onboarding` and
  `?users=1`. It is not part of the repo — rebuild it if needed.

### 8.6 Guess Who hints — the rollback, and why (read before touching hints)

The varied-hint rewrite in §8.2 shipped a real bug: hints described the **wrong
person**. Two causes, both now fixed, both worth remembering.

1. **`fetchAsOwner('/api/timetable/<someone-else>')` is not trustworthy.** Read as
   the server's own account it can return the *server account's* timetable rather
   than the person you asked about — so "They take Drama" described Alex, not the
   target. `studiesOf()` now proves ownership before believing the data: it takes a
   class code off the timetable it just read, fetches that class's roster, and
   checks the target's email is on it. Only then does it return `verified: true`,
   and `buildHints` ignores subjects/teachers without that flag. **If you add any
   other "what do they do" hint, verify it the same way or don't ship it.**
2. **Concatenating first+last invented letter patterns.** `/(.)/i` on
   `first + last` matched the join ("Ada"+"Adams" → "aA"), so the double-letter
   hint lied. Check name parts separately.

**`LEGACY_UNTIL = '2026-09-12'` in `api/_daily.js`.** Any puzzle dated on or before
it returns `legacyHints()` — the original seven hints, unchanged. Past days were
played against those, so they must keep reading the same way. **Do not edit
`legacyHints()`, and do not move the date backwards.** New hint work goes in
`buildHints` and only affects days after the cutoff.

### 8.7 Question volume — tables, not lists

Topics were looping after a handful of questions. The pattern now used everywhere:
keep a small **curated table** of rows, and write a generator that asks about one
field from several angles, in both directions, with distractors taken from the
same table (`fieldQ()` does exactly this, `bankQ()` wraps a plain `{q,a,w}` list).
Four steel rows × five fields × two directions = 40 questions from ~20 lines of
data. That is the cheapest way to add coverage without risking accuracy — the
facts are written once and checked once.

Measured distinct questions per subtopic: engineering 20–71, physics concepts
28–36, maths concepts 42, software paradigms/OOP 24/30, chemistry 13–30.
There is a browser check for this worth re-running after adding content — sample a
generator a few thousand times, count distinct `key`s, and assert the answer is
always among the choices.

### 8.8 Typed code answers

`revGame` supports a third answer mode beside multiple-choice and single-line
input: `typed: true` renders a **textarea** (Tab indents, Ctrl/Cmd+Enter submits,
plus a *Show answer* button) and grades with `cur.accept(text)`.

There is no Python interpreter in the browser, so `CODE_TASKS` entries carry a
`need: [regex]` list of the key parts a working answer must contain, matched
against `normCode(text)` — which strips comments, unifies quotes, collapses all
whitespace and tightens around punctuation, so the normalised form is one tight
line. Whitespace, quote style and most variable names are therefore free.

Two invariants to keep if you add tasks:
- every task's own `answer` must pass its own `need` (there's a browser check for
  this — it caught nothing last run, but it is the first thing to break), and
- test a wrong answer too; it is easy to write a `need` list so loose that
  `return True` passes.

### 8.9 Calendar

`calendar.html` + `api/calendar.js`, table `calendar_event`. Events are owned by a
verified school email and can be shared to other emails; repeats are stored as a
rule (`repeat` + `repeat_until`) and expanded client-side by `occursOn()` rather
than as rows, so a daily event is one row forever.

The Year 11 exam timetable is **client-side seed data** in `calendar.html`, not
rows — which exams you see is guessed from your timetable subjects and corrected
with tick boxes stored in `tt.calexams`.

**Google import:** no OAuth, no password. The user pastes the secret iCal address
from their own Google Calendar; the server fetches it once, parses the VEVENTs,
saves the events with `source='google'`, and **never stores the URL**. Two things
to preserve if you touch this:
- the host allowlist (`ICS_HOSTS`) — without it this endpoint is an SSRF hole,
  since it fetches a user-supplied URL from the server. Verified that internal
  IPs, localhost, other hosts and plain http are all refused.
- the re-import path deletes the previous `source='google'` rows first, so
  syncing again updates rather than duplicates.

**Time zones (do not "simplify" this).** Google writes almost every event as a
wall-clock time plus `TZID=Australia/Sydney`. The first version treated anything
with a TZID as UTC and converted it to Sydney, which silently added ten hours —
a 4pm event imported as 2am the next day. `parseICS` now resolves the wall clock
through `fromZone()`, which asks ICU for the zone's offset via `Intl` and does a
second pass so a DST changeover lands on the correct side. Handled and tested:
Sydney either side of the 4 Oct 2026 switch, explicit `Z`, floating times (no
zone — kept as written), foreign zones, quoted TZIDs, and a zone ICU doesn't
know (kept as written rather than shifted by a guess).

#### Views

A dropdown picks **day / weekdays / week / month / year**; the choice is stored
in `tt.calview`, so it syncs. Day, weekdays and week are a real time grid —
`HOUR` px per hour, each event absolutely positioned by its start and sized by
its duration, with a red "now" line on today. `layoutDay()` groups overlapping
events into clusters and assigns each a column, so two things at 4:30pm sit side
by side instead of on top of each other. Month is the 6×7 grid; year is twelve
mini-months with a coloured dot on any day that has something.

Cells are deliberately uniform: `grid-template-columns: repeat(7, minmax(0,1fr))`
(**`minmax(0,1fr)`, not `1fr`** — a bare `1fr` refuses to shrink below its
content and a long event title made one column wider than the rest) plus a fixed
`.day` height.

On phones (≤600px) month chips become 4px colour bars rather than text truncated
to "4p…", and a first visit with nothing stored opens on the day view.

#### Repeats

`repeat` is one of `none, daily, weekdays, weekly, fortnightly, bydays, monthly,
yearly`. `bydays` means "certain days each week" and reads its weekday list from
`by_day` (jsonb, JS weekday numbers, Sunday = 0, so `[1,2,5]` is Mon/Tue/Fri).
If you already created the table, `SETUP.md` has the `alter table … add column
if not exists` for it. `weekdays()` validates the list server-side and the
`typeof` guard in it is load-bearing: `Number(null)` is `0`, so without it a
stray null in the array becomes "every Sunday".

An RRULE like `FREQ=WEEKLY;BYDAY=MO,WE,FR` imports as `bydays`; a single BYDAY
stays plain `weekly`.

#### Other behaviour worth knowing

- **"Coming up" used to be empty.** `loadSubjects()` and `load()` are fired
  concurrently, and `loadSubjects()` only re-rendered the exam tick list — so
  whenever it resolved second, `renderUpcoming()` had already run with an empty
  `mySubjects`, every `examOn()` was false, and nothing refreshed it. It now
  calls `render()`. If you add another async source of `mySubjects`, it has to
  repaint too.
- The list caps any one repeating event at two rows, so a daily event can't
  crowd out the exams, and drops things that already finished earlier today.
- **"Next day" toggle** on the end time writes the end as the following date, so
  a 10pm–1:30am shift is stored as one event spanning midnight. `itemsOn()`
  clamps such an event to `24:00` on its start day; `fmtTime` takes `h % 24` so
  that renders as "12am", not "12pm".
- The Google instructions sit behind an **"i"** next to the heading: hover peeks,
  click pins it open. Both are needed — hover alone is useless on a phone, and
  an earlier version that toggled on click broke with a mouse, because the
  `mouseenter` fired first and the click then closed what hover had opened.

### 8.10 Revision split off the games page

`games.html` used to hold everything. Revision now has its own page, because
picking a subject to study is a different job from browsing for something to
play, and the side-scrolling shelves actively got in the way of it.

What actually changed is small: `games.html`'s inline `<style>` and `<script>`
were lifted out verbatim into **`games.css`** and **`games.js`**, and
**`revision.html`** loads the same two files. Nothing was duplicated and no game
code moved, so there is one implementation to maintain, not two. It also means
the 370 KB of JS is now cacheable across both pages instead of being re-parsed
inline on every visit.

The pages differ by one attribute:

```html
<body data-page="games">        <!-- games.html -->
<body data-page="revision">     <!-- revision.html -->
```

`games.js` reads it into `PAGE` / `REVISION_PAGE`, and `showGrid()` branches:
the revision page renders every `cat:'Revision'` game into one plain
`.gamegrid` (all subjects visible at once, no shelves, no leaderboard strip);
the games page renders `CAT_ORDER` (now just Timetable and Arcade) as
scrolling shelves. `gameCard()` is shared and only swaps "Play" for "Start".

If you add a page that reuses `games.js`, give it the same element ids
(`gamegrid`, `lbsum`, `gamestage`, `stage`, `back`, `sfx`, `volpop`, `volsl`,
`volwrap`, `themebtn`) — `admin` is optional and its absence is handled.

### 8.11 First-run tutorials (`tour.js` + `onboarding` table)

A tour is a list of steps; each spotlights one element and captions it. Steps
are shown **once ever per person, not per device** — progress lives in the
`onboarding` table with localStorage as the offline mirror, so signing in on a
school computer doesn't replay everything.

```sql
create table onboarding (
  email      text primary key,
  seen       jsonb not null default '[]',
  updated_at timestamptz not null default now()
);
```

Step ids are **merged, never replaced**. That is not a detail — it is what lets
one step be offered from two places. The Settings step is defined on both the
timetable and the home page; whichever you reach first retires it for both, and
opening Settings yourself (`Tour.mark('settings')` in both dialogs' open
handlers) retires it without any tutorial showing at all. Replacing instead of
merging would let two devices erase each other's progress.

The tours themselves live in `TOURS` at the bottom of `tour.js`, so a caption is
written once even when two pages can show it. `title` and `text` may each be a
function, which is how the Settings caption says "and the colour each subject
gets" on the timetable (where a Colours button exists) and not on the home page.

Things that are the way they are for a reason:

- **Nothing runs until the person is signed in.** `run()` bails on
  `TT.signedIn()` (which is `hasCreds`, *not* `myEmail()` — that one is whose
  timetable you are looking at and can be set without ever logging in). Without
  this the timetable tour captioned the sign-in gate, which is useless, and any
  progress recorded would belong to nobody, since the table is keyed by email.
  The guard lives in `tour.js` rather than at each call site so a new page
  can't forget it.
- On the timetable there is a second condition: `startTour()` also checks
  `gate.hidden`, so a *failed* load that put the gate back doesn't trigger it
  either. It is called from two places — after a successful boot load, and
  right after a first-time sign-in through the gate, which is the moment a new
  user most wants showing around.
- **Advance on a tap anywhere**, plus a Next button, Enter/Space/→, Escape to
  skip. Skip marks every remaining step seen, so it means "stop showing me this".
- **A missing target is skipped, not marked seen.** If the element isn't on the
  page yet, the step waits for a visit where it is, rather than being burned.
- **The veil is appended inside `dialog[open]` when the target is in one.** A
  modal `<dialog>` sits in the browser's top layer, so a veil parented to
  `<body>` renders *underneath* it and the settings tour would be invisible.
- `Tour.run` waits for the server copy (2.5s cap) before showing anything, so a
  step you finished on your phone doesn't replay on a slow connection here.
- The key is `onboard.seen`, deliberately **not** `tt.*`: it syncs through its
  own table and must not also ride the prefs blob.

The games page's step is a demonstration rather than a caption: `scrollDemo()`
glides a pointer across the real shelf and scrolls it out and back on a loop, so
the gesture is shown on the actual cards. It only runs when there is something
off the right-hand edge, and it restores `scrollLeft` on teardown.

The Admin game's "Signed-in users" tab merges `/api/onboarding?all=1` by email
and shows an `n/8` bar per person, green once they finish. That fetch is
optional — if it fails the roster still renders.

### 8.12 Text size actually works now

`theme.css` has always had `html{font-size:calc(16px * var(--text-scale,1))}`,
but **every size on the site was in px**, so the slider moved nothing. All 229
`font-size` declarations (plus five `clamp()` bounds and two `font:` shorthands)
were converted to `rem` at a 16px base, so rendering at 100% is byte-identical
and the slider now has something to scale.

One place needed more than CSS: the compact timetable positions and sizes every
card from JS (`PX` pixels per minute in `renderCompact`). Bigger text in a card
whose height never changed would just overflow, so `PX` is multiplied by
`tt.textscale` and the whole grid grows with the type.

If you add CSS, **use rem for font sizes.** A px one silently opts out of the
setting, which is exactly the bug this fixed.

### 8.13 Plain is the default theme again

`data-skin="plain"` on every page's `<html>`, `'plain'` as the fallback in
`theme.js` `readState()`, `index.html` and `settings.js`. Plain and Classic also
swapped places in `SKINS`, in `QUICK_SKINS`, and in the timetable's collapsed
picker, so Plain reads first. Anyone who has already chosen a theme is
unaffected: these are only defaults for someone with nothing stored.

### 8.14 Tests in every revision subject

Each revision game (Maths, Physics, Chemistry, Engineering, Software) has a
**Practice | Test** switch. Flashcards doesn't: it is decks, not modules, so
there is nothing for a test to cover.

A test is 30 to 50 questions (`testLength`: 12 + 1.6 per topic, clamped), covers
every topic, adapts as it goes, and ends in a report. Everything that decides
things is a **plain function outside `revGame`**, which is what made it
checkable: `testPick` (next topic), `testWeight`, `testEligible`,
`historyPrior`, `analyseTest` (the report), and `chooseQuestion` (which question
within a topic, shared with practice). `revGame` only draws the screens.

**How the next topic is chosen.** Hard rules first, then a score:
- Every topic is asked at least once. When the questions left equal the topics
  still unasked, only unasked ones are allowed.
- Never either of the last two topics, if that still leaves two to choose from.
- A topic stops at a cap (`ceil(n / topics) + 2`, and never more than its
  question pool). Write-code questions are capped at 3 per test, and `gate`
  means Medium waits for Easy to be right and Hard for Medium.

Then `testWeight` scores what's left: unasked topics score high, with pressure
rising as questions run out; a topic with a miss gets `7 × (1 − p)` (p is a
Beta(1,1) estimate of getting it right) plus a bump straight after the miss; a
topic answered right with no misses is pushed back; and time since it was last
asked pulls it forward. The pick is drawn from the top three, weighted, so two
tests don't run in the same order.

**Settled slips.** A topic answered right the last two times since a miss stops
being probed. Without that rule one early mistake kept a topic "in doubt" all
test and it was chased as hard as a real gap (both got 5 questions).

**Numbers it was tuned to** (`testsim.mjs` in the scratchpad, 61 checks, run
against the real `games.js` with every subject's real topics):
- every topic covered, full length, zero back-to-back, under 3% two apart, in
  200 runs per subject
- three weak topics get about 4.5 questions each against about 1.8 for the rest
- a perfect student never gets more than 3 on one topic
- a slip is let go at 3 questions, a gap is chased to the cap of 5
- 30 runs give 30 different openings
- about 45% of topics from the first third come back in the last third
- write-code never opens a test, never stacks, Hard never before Medium

**The report** (`analyseTest`) recomputes everything from the answer log, so a
saved report can be reopened later. It gives: score and verdict, a bar per
module, **Work on these** (sorted by estimated mastery, tagged Gap / Shaky /
Missed once, each with a Practise button that jumps straight into practising
that one topic), **Common mistakes**, **Strengths**, **Probably slips**,
**Since your last test**, and a review of every question with Wrong / Skipped /
All tabs showing your answer against the right one.

Common mistakes are detected, not written per question:
- the same two options confused at least twice (either way round)
- calculations against concept questions, if 25+ points apart
- numeric misses that were the wrong sign, out by a power of ten, exactly double
  or half, or within 10%
- three or more misses under 6 seconds when right answers took 12+
- late misses on topics already answered right earlier. **Not** "accuracy fell
  in the last third": the probing deliberately pushes weak topics later, so the
  end of an adaptive test is harder anyway and that comparison would always
  cry tiredness.
- three or more skips

**Where test data lives, and why it matters.**
- `revtest.<sk>.run` and `revtest.<sk>.report` are **localStorage, not `tt.*`**.
  They hold question text, which can include SVG diagrams. The settings sync
  refuses anything over 100 KB with a 413, and a 413 stops *all* settings from
  syncing, so these must never become `tt.*` keys.
- `tt.rev_<sk>_tests` does sync: the newest test's score and per-topic counts
  (a few hundred bytes), plus just the score for the two before. That is what
  lets "Last test: 70%" show on any device.
- A run is saved after every answer and can be resumed. A test ended with fewer
  than 10 answers still shows its report but isn't recorded as "last test".
- Test answers **do** go into the practice history, so what you miss in a test
  comes back in practice. Skips don't, same as practice.

### 8.15 Fixed questions (yellow) never came back in practice

Reported: with no red or grey left, practice only ever served greens.

It was real, and reproduced with the real picker before touching it: across 35
topics where a third of the questions were yellow, yellows were picked **0.2%**
of the time. `sigScore` took points off for every time a question had been
*seen*. A yellow has always been seen more than a green, because it went wrong
before it went right, so it lost to every green. The same penalty meant a
question you kept missing sank further with each miss.

History entries gained a fifth slot, `rightRun` (right answers in a row since
the last miss), and only that counts against a question now. For a green it
equals every view, so greens order exactly as before. A yellow gets a
consolidation bonus of 1.0, tuned by playing sessions forward: on a 30-question
topic, yellows fill nearly the first 15 picks and then settle to about their
share of the pool once each has been right twice more. Reds no longer take the
penalty at all. `lastOkOf`, `everWrongOf` and `rightRunOf` read older four-,
three- and two-slot saves the way they were meant; an old yellow is treated as
just fixed so it gets its turns.

The generator draw also went from 6 to 16 samples. A generator can only be
sampled, not asked for a specific question, so with 6 draws a handful of
yellows in a big topic were rarely even looked at. It still stops early only on
an unseen question. Stopping on a red too was tried and **broke grey-before-red**,
because whichever turned up first won; `yellowbug.mjs` checks that ordering
(grey, red, yellow, green) along with the migrations, 12 checks in all.

### 8.16 Chemistry Module 1: naming, and Lewis diagrams

**Naming (`genChemName`)** used to pick wrong options at random from its own
list of 15 compounds, so anyone who knew the symbols could rule them out. It is
now built from the rules: `CATIONS` and `ANIONS` with charges (criss-crossed by
`ionicFormula`), and `COVALENT` pairs with prefix counts (`covName`). 45 ionic +
24 covalent = 138 questions. The old 15 build the **exact same formula strings**,
so their `name-f:` / `name-n:` history keys still match and nobody's progress
was lost.

Wrong options come from `pickWrong` in pools, in this order of preference:
- `conv`: the wrong naming system (an ionic compound given prefixes,
  "dialuminium trioxide"; a covalent one without, "nitrogen oxide"; AlO for
  Al₂O₃ because no prefix was read as one of each; "zinc chlorine").
- `count`: the wrong numbers (Al₃O₂; iron(II) for Fe₂(SO₄)₃ because of the ₂;
  a charge numeral on a fixed-charge metal; the formula from copper's other
  charge).
- `ion`: similar ions only (sulfate/sulfite/sulfide, nitrate/nitrite/nitride,
  carbonate/hydrogen carbonate, hydroxide/oxide, ammonium/ammonia). Not the
  halides: chloride for bromide is a symbol question, which the brief said to
  take as known.
- `swap`: a similar-sounding element (`ELEMENT_KIN`: potassium/phosphorus,
  sodium/sulfur…), taken about 30% of the time, which lands at ~7% of options.
- `spare`: weaker count slips, only reached when a simple compound (NH₄Cl, ICl)
  runs out, so every question has four options.

Wrong **formulas are compared by composition** (`composition()` parses
subscripts and brackets), so a wrong option can never be the right compound
written another way. Non-reduced ratios (Mg₂O₂) are never offered, since they
would be "wrong" only on a technicality.

**Lewis diagrams (`LEWIS`, `lewisSVG`)** replace the ball-and-stick VSEPR
pictures (`vseprSVG` is gone). Molecules sit on a square grid; shared pairs are
dots between atoms, lone pairs dots on free sides. The shape question now says
"here is the Lewis diagram, what shape is it", which is how you actually work a
shape out. A new subtopic, **Lewis diagrams** (`c-lewis`, `genLewis`), asks you
to pick the right diagram from four.

Wrong diagrams (`lewisWrong`) are single mutations of the right one, and must
fail `lewisValid` (right electron total *and* every atom full, boron allowed 6
or 8). That rule is the guard against offering a genuinely valid resonance form
as "wrong", e.g. O≡C–O for CO₂ or a B=F form of BF₃. Mutations that keep the
electron total but break an atom's octet are taken first, because they make you
count per atom rather than just totting up dots. Each mutation also carries a
`kind` (what it did, to which elements) so the same slip mirrored onto an
identical atom isn't offered twice; before that, PCl₃ often showed the left and
right Cl=P double bond as two separate options.

Picture options are a general mechanism, not Lewis-specific: a question may
return `optHtml` (choice id → HTML), and the choices are ids. The option buttons
now keep their value in `data-val`, since matching on `textContent` (as before)
breaks as soon as an option is a picture. The test log keeps `pics` for the
review, and the mistake detector skips them (it would otherwise report "you
mixed up w1 and ok").

`chemcheck.mjs` (scratchpad, 36 checks): 47 compounds hand-written and compared;
no duplicate names or formulas; all 30 old keys still produced; 80,000 questions
with four distinct options, one right, no disguised duplicates; 84% of wrong
formulas use the right elements; every correct Lewis structure valid electron by
electron; no wrong diagram valid; never two wrong diagrams of the same kind.

### 8.17 Tests: no right/wrong until the end, clearer report, score history

**Correctness is hidden during a test.** Showing right or wrong after each
answer gave away later questions on the same topic. In a test, `finish()` and
`skipCur()` now log the answer and call `settleTestQuestion`, which shows
"Saved." or "Skipped.", marks the picked option with a neutral `.picked`, and
moves on by itself after 320 ms (450 ms for typed answers). The progress bar
marks segments answered or skipped (`i.a` / `i.s`), never green or red, and the
running score is blank. Enter does nothing while a question is settling, so a
held Enter can't skip one. Practice is unchanged.

**The questions still adapt.** Hiding the result from the screen doesn't hide it
from the engine. `testsim.mjs` checks this directly: two tests with the same
random seed and the same answers, except one answer flipped from right to wrong.
In 300 runs they were identical up to that answer 300/300, different after it
300/300, and the missed topic came back within 7 questions *only because of the
miss* in 283/300.

**Report wording.**
- Common mistakes are one line each, with a bold label (Mixed up, Calculations,
  Concepts, Wrong sign, Out by a power of ten, Double or half, Rounding, Rushed,
  Late slips, Skipped) and a plain sentence after it.
- Not enough data is said as such. Fewer than 10 answers: the hero reads "Too few
  answers to judge." Fewer than 12: common mistakes says there aren't enough
  answers to see patterns. No right answers at all: it says there's nothing to
  compare the mistakes against. Only with real data does it say "No repeated
  pattern in the mistakes." It used to say "Nothing systematic stood out" in all
  three cases, which read as a clean bill of health after an abandoned test.
- Strengths merges what used to be two lists (proven strengths, and "Also right
  first time, so it moved on") into one, each tagged "X of Y right", with a
  caption explaining why "1 of 1" is common: a topic answered right first time
  isn't asked again.
- Slips read "Wrong once, then right every time after". Since your last test
  reads "Better than last time" / "Weaker than last time".

**Score history.** `historyHTML()` draws an inline SVG line chart of the last
`TEST_HISTORY` (20) tests from `tt.rev_<sk>_tests`, on the test intro ("Your test
scores") and in the report under the score. It appears once there are 2 tests.
Single series, 0/50/100% gridlines, the latest value labelled, a hover and
keyboard-focus tooltip (`wireHistory()`), and a `<details>` table of the same
numbers. Width follows the container (`clientWidth − 28`, clamped 240 to 640)
with `overflow:hidden`, because a 1px overhang put scrollbars on the card.

Only the newest entry in `tt.rev_<sk>_tests` keeps per-topic counts (`t`); the
rest are slimmed to `{d, n, r, s, pct, ms}`, so 20 tests stay far under the
100 KB sync limit.

### 8.18 Yellow turns green after one more right answer

`stateOfHist(h)` is now the one place colour is decided: grey if unseen, red if
the last answer was wrong, yellow if it was ever wrong **and** `rightRun < 2`,
otherwise green. So wrong then right is yellow, and one more right makes it
green. Before, `everWrong` alone kept a question yellow forever. The
consolidation bonus in `sigScore` now applies only while a question is yellow, so
a question that has turned green competes as a green. The legend's tooltip says
this. `node yellowbug.mjs after` (12 checks) covers the ordering and old saves.

### 8.19 Empirical formula, and other giveaways

**Empirical formula (`genChemEmp`)** was a fixed list whose wrong options were
other compounds' formulas, so usually three of the four didn't even contain the
right elements. It now generates questions from `EMP_LEGACY` (the original 20,
still keyed `emp:0` to `emp:19`, so history carries over) plus `EMP_MORE` (18
more, including three-element compounds), with `ATOMIC_MASS` and `ELEMENT_NAME`.
Questions give either percentages or grams in a sample. Each is checked to be
solvable from the rounded numbers shown; if a sample size doesn't work it tries
others, then falls back to percentages to 2 dp.

Every wrong option uses the same elements and is a real slip: not dividing by the
smallest, the ratio flipped, rounding 1.5 or 1.33 instead of multiplying up, a
multiple of the right answer, two subscripts swapped, or one subscript out by one.
Subscripts are capped at 9 and multiples at 3, which stops absurd options such as
Fe₁₃O₅. The note after answering shows the working. `empcheck.mjs` (5 checks).

**Answer-is-the-longest giveaway.** An audit of the 206 hand-written bank
questions (BRAKES, PRODUCTS, BIOMED, ENERGY_C, ENG_CARBON, MIX_CONCEPT, PHYS_DYN,
RATE_C, PHYS_EM, EM_EXTRA, WAVE_EXTRA, PHYS_WAVE, PHYS_KIN, PARA_EXTRA,
DEV_EXTRA, MATH_CONCEPTS, MECH_EXTRA) found 98 where the right answer was at
least 1.6× the length of every wrong one (`banklen.mjs`). All 98 were rewritten
with tighter right answers and fuller, plausible wrong ones. **Items were edited
in place, never added, removed or reordered**, because bank keys are array
indices and moving one would hand someone's history to a different question. The
right answer is still the longest option 45% of the time (`longest.mjs`; it was
74%, and chance for four options is 25%), so this is better, not solved.

**Efficiency options over 100%.** `genMachines` could offer 117.6% or 836.6%.
`pctMC(value, wrongs)` now drops anything over 100% or under 3% and fills the gap
with near misses. Across 19,096 generated options none exceed 100%.

### 8.20 Engineering: harder mechanics, levers, pulleys and gears; cast irons moved

Built to match the HSC-style sheets supplied. Diagrams are deliberately plain
line drawings (`mechSVG`, `leverFig`, `pedalFig`, `twoArmFig`, `pulleyFig`,
`gearFig`). Their text is sized with a `font-size="13"` attribute, because CSS
must stay in `rem`.

- **Moments** (`genMomentsAll`, 20% the old simple ones): a force at an angle on
  a spanner (`M = F·L·sin θ`); a pedal with an angled force held by a horizontal
  cable (`T = F·a·cos θ / h`); two forces on a bent bracket, one vertical on an
  angled arm and one perpendicular to its arm, asking for the resultant moment
  and its sense.
- **Levers** (`genLevers`, new topic `e-lever`): classes from real examples
  (`LEVER_EXAMPLES`), what's in the middle, MA above or below 1, effort from
  moments, efficiency, compound lever VR.
- **Pulleys & gears** (`genPulleyGear`, new topic `e-gear`): pulley efficiency
  and effort (g = 10, see 8.26), gear train MA at an efficiency (`η·Tb/Ta`), output speed,
  compound gear VR, and bicycle drive efficiency with
  `VR = 2·crank·Tsprocket / (D·Tchainwheel)`.
- Ratio options always number four (`ratioMC`), and percentages go through
  `pctMC`.

Each generator returns `data`, and `mechcheck.mjs` (14 checks, see 8.26) recomputes 30,000
answers with independent physics and reproduces the sheets' own examples: gears
30/50 at 85% gives MA 1.42:1; bicycle 446 N, 72 N, 168 mm, Ø675, 49/17 gives
about 93.5%; pulley 120 kg, 400 N, 4 ropes gives 75% (g = 10); the bracket example gives 3.69 kN·m clockwise.

**Cast irons** (`e-iron`) moved from their own module into Steels. The topic id is
unchanged, so progress is kept. Engineering is now five modules and 15 topics,
and a test is 36 questions (was 33). Because the topic list changed, an
Engineering test that was in progress starts again: `resumeTest` discards a run
whose saved state lacks any current topic.

### 8.21 Moderator: override someone's display name

For people who go by something other than their email name. On the Signed-in
users tab each row has a **Rename** button; an empty name clears the override.
Renamed rows also show the email-derived name in brackets after the new one.

- `api/_names.js`: `nameOverrides()` reads the table into a Map, cached for 60 s
  per instance. If the table doesn't exist or the read fails it returns an empty
  Map and logs a warning, so every page keeps working exactly as before.
  Also `withName(map, email, fallback)` and `forgetNameOverrides()`.
- The write is `POST /api/leaderboard {action:'rename', email, name}`, owner only
  (`OWNER_EMAIL`), name trimmed, spaces collapsed, capped at 40 characters. It
  lives in `leaderboard.js` rather than its own route because the project uses 11
  of the 12 functions Vercel Hobby allows. Returns 502 with a hint if the table
  is missing.
- Names are applied **when read**, never written into other tables:
  leaderboards, Tetris, the forum, calendar, shared decks and Daily results all
  wrap their display name in `withName`. Stored rows keep the email name, so
  removing an override (or the whole table) puts everything back.
- Other server instances pick up a change within the 60 s cache.
- **Naming someone before their first visit.** The note above the roster ends
  with *Name someone who hasn't opened it yet*, which asks for a school email and
  a name and posts the same `rename` action. `siteUsers()` in `leaderboard.js`
  walks the override map after collecting activity and adds any email it hasn't
  already seen with `pending: true`; those rows show 0 scores, 0 days and
  "not yet" in the last-seen column, and the pending flag disappears by itself
  once the person turns up in prefs, scores, daily results or the forum. The
  email is checked against `/^[^@\s]+@[^@\s]+\.[^@\s]+$/` on both sides.

```sql
create table name_override (
  email      text primary key,
  name       text not null,
  updated_at timestamptz not null default now()
);
```

`namestest.mjs` (16 checks) runs the real routes against an in-memory database:
everything loads before the table exists, a student gets 403, the rename shows on
the roster, both boards and the forum, the score rows are untouched, clearing
restores the email name, and names cap at 40.

### 8.22 Phones and tablets

The brief was "mobile compatible without changing desktop". Two gates keep those
apart, and anything new should use one of them:

- **Narrow-screen CSS** in `max-width` queries (640, 600, 560, 520, 480px). All
  the new rules sit at the end of `games.css`, in the existing 640/560 blocks of
  `site.css`, a new 600px block in `index.html`, and the 600px block in
  `calendar.html`.
- **Touch** as `(hover: none) and (pointer: coarse)`: `TOUCH` and `tap(desktop,
  touch)` in `games.js`, `TOUCH` in `tour.js`, and the matching media query in
  `games.css`. A touchscreen laptop reports a fine primary pointer, so it keeps
  the desktop version. On-screen pads are only *rendered* when `TOUCH` is true,
  and the desktop strings are passed through `tap()` unchanged.

Shared helpers in `games.js`: `onSwipe(el, fn, {step, repeat, tapFn})` (ignores
mouse pointers) and `wirePad(pad, down, up)` (hold-able buttons with pointer
capture, so a slide off the button still releases it).

Per game:
- **Tetris:** the pad's handler mirrors `onKey`/`onKeyUp` rather than calling
  them, so key handling is untouched. Rotation doesn't auto-repeat on touch.
  Below 560px `.tgame` becomes a grid (Hold | board | Next, stats underneath)
  using `display:contents` on `.tleft`, which took the board from ~120px to
  ~183px wide at 375px. Start scrolls the board into view on touch.
- **2048:** tiles are placed in pixels, so `fit()` shrinks `CELL` when the
  wrapper is narrower than 320px (it was 74px tiles on a ~70px grid, visibly
  misaligned). At desktop widths it computes 74, the original value.
- **Minesweeper:** hold (380 ms) flags. The click that follows the lift, and
  Android's own long-press `contextmenu`, are ignored for a moment afterwards,
  or the flag would be dug or toggled straight back.
- **Revision:** options over 22 characters get `.rvlong`, which only has an
  effect below 520px. The score chart ignores `pointerleave` from touch, because
  a finger "leaves" the moment it lifts.
- `theme.css` forces text inputs to 16px on iOS only
  (`@supports (-webkit-touch-callout:none)`), since Safari zooms into anything
  smaller when tapped.

Checked at 320 and 375px with touch emulated (pads, swipes, hold-to-flag and
tap-to-rotate driven with real pointer events, no horizontal overflow on any
page), and at 1280px to confirm the desktop computed styles, strings, board
sizes and layouts match what was there before. `index2.html` isn't linked from
anywhere and was left alone.

### 8.23 Typed number answers

Before this, 13 typed questions graded with `Math.abs(Number(v) - x) < tol`, so
`180 g`, `180g`, `−92` (U+2212, which the notes themselves print) and `5,040` were
all `NaN` and marked wrong. Now:

- `readQuantity(raw)` → `{ value, rest, signed, extra }`. It handles:
  - thousands (`5,040`, `5 040`) and decimal commas (`0,5`)
  - `e`, `× 10^n` and superscript notation
  - simple fractions, a trailing charge sign (`3+`)
  - a prefix such as `n =` or `about`
  - `extra` flags a second number in the rest (`720 or 5040`), which is always rejected
- `qty(answer, { tol, dim, dir })` builds `accept`. `dim` picks a table in
  `UNIT_TABLES`, each scaled to the unit the questions use. Units are matched by
  `matchUnit`, longest run of words first, after `unitKey` normalises spellings
  (`mol·L⁻¹` → `mol/L`, `per`, `litres` → `L`). Matching is case-sensitive first,
  then case-insensitive only where that isn't ambiguous within the table.
  - A unit from the expected table is converted.
  - A unit found only in another table makes the answer wrong.
  - Unknown words (`of NaCl`, `ways`) are ignored.
  - Rounding to 3 s.f. is always within tolerance (`sfSlack`), except for exact (tol 0) answers.
- `oxAccept(ox)` adds Roman numerals. `normEq` (the default for questions with
  no `accept`, such as Maths counting) uses `readQuantity` for numeric answers.
- Each question now has a display `unit`. It is shown after "Answer:" and logged
  with the answer, which `TEST_NUMERIC` still matches. `accept.read` gives the
  typed value in the question's unit. The test log stores it as `gv`, so the
  report's wrong-sign and power-of-ten checks see `1.8 kg` for 180 g as ×10
  rather than as the number 1.8.

To add a typed-number question: `input:true, answer, unit:'mol', accept:qty(x, {tol, dim:'amount'})`.
Add units to `UNIT_TABLES` rather than special-casing a question.

`qtycheck.mjs` (scratchpad, 3,644 checks) covers:
- about 200 hand-written accept/reject cases across every table
- every real typed generator accepting its own shown answer written four ways,
  and rejecting a different number and the opposite sign (400 draws each)
- the report reading `gv`

### 8.24 Redox and galvanic cells: more question kinds

`genRedox` keeps its two original kinds, now 30% of draws. The oxidation state
question keeps the `ox:` key; the change question is still unkeyed. It adds:
- `rx-ox` / `rx-red`: which element is oxidised or reduced
- `rx-oa` / `rx-ra`: which reactant is the oxidising or reducing agent (two options)
- `isredox`: yes or no
- `half-red` / `half-ox`: pick the reduction or oxidation out of two half-equations
- `half-kind`: is this half-equation an oxidation or a reduction

The data:
- `REDOX_RX`: 22 reactions, each with `ox`/`red` as [element, before, after],
  the agents, and every element present. The wrong options come from `els`, and
  the other half of the reaction is always one of them.
- `NOT_REDOX`: the "no" cases.
- `HALF_EQ`: half-equations stored once as {oxidised form, electrons, reduced
  form} and written either way by `asReduction`/`asOxidation`, so the electrons
  can't end up on the wrong side.

`genGalvanic` keeps `galv-emf` and `galv-anode` (37% of draws, same keys). It
adds `cathode`, `redat`/`oxat`, `redsp`/`oxsp`, `cahalf`/`anhalf`, `eflow`,
`gain`/`lose`, `positive`, `anions`/`cations` and `overall`, all keyed
`galv-<kind>:<pair>`. `SRP` entries gained a third field, the ion's charge, used
to write half-equations and to balance the overall equation by the lowest common
multiple of the two charges. Al³⁺/Al (−1.68 V) and Ni²⁺/Ni (−0.24 V) were added
from the NSW data sheet. Mg stays at −2.37 V, as before; the data sheet says −2.36.

`redoxcheck.mjs` (scratchpad, ~42,500 checks) doesn't trust the data. It parses
every species (subscripts, brackets, charges), and checks that:
- every equation balances by atoms and charge
- each claimed oxidation number matches one it works out itself from the usual
  rules, only the named elements change, and nothing changes in `NOT_REDOX`
- each agent contains the right element
- half-equations balance their charge with the electrons
- over 20,000 draws of each generator, every kind appears and every answer
  matches an independent derivation (cathode = higher E°, and so on)
- options are 2 to 4 and distinct, exactly one overall equation is balanced in
  the right direction, and E° is printed signed to 2 dp

### 8.25 Site-wide settings, and turning weekly boards off

The first setting that belongs to the site rather than to a person. The pattern
to copy for the next one:

- `api/_settings.js` is a helper, not a route (the `_` prefix keeps it off
  Vercel's function count, which is at 11 of 12). `siteSettings()` reads the
  `site_setting` table into `{ weeklyBoards }`, cached 60 s per warm instance,
  and falls back to the defaults if the table is missing or the read fails, so
  the site behaves exactly as before until the table exists.
  `setSiteSetting(key, value)` upserts and clears the cache.
- Both ends live in `leaderboard.js`, again to avoid a new function:
  `GET ?settings=1` is readable by **anyone signed in** (every page needs it to
  decide whether to draw the weekly tab), while `POST {action:'settings',
  weeklyBoards:bool}` is owner-only and rejects a non-boolean. Values are
  stored as the strings `on` / `off` under the key `weekly_boards`.

Client side (`games.js`): `siteSettings()` fetches once per page load into
`siteCfg`, `weeklyOn()` reads it, and `forgetSiteSettings()` re-fetches (used by
the moderator tab). Anything that draws the week/all tabs awaits the fetch
first, so the tabs are never drawn and then removed:
- `mountLB` (the panel under a game) omits the tabs and starts on `all`. It also
  checks `lbSeq`, bumped by `openGame`/`showGrid`, so a slow settings fetch can't
  append a panel to a game the player has already left.
- Tetris `loadLB` skips the weekly request entirely and titles the board
  "Sprint, fastest times (all-time)".
- `BUILD.leaderboards` folds it into the existing `single` flag (survival and
  zen were already all-time only) and re-reads its "how" line after the fetch.
- `BUILD.admin` hides the period tabs, forces `period = 'all'`, and adds the
  `Site settings` category (`kind:'s'`). That category is gated on `isAdmin` for
  looks only — the server is what actually refuses a change.

**Scores keep being written to the weekly boards while it is off** (both in
`lbSubmit` and Tetris's `submitScore`), which is what makes turning it back on
lossless. The switch is display-only by design.

```sql
create table site_setting (
  key        text primary key,
  value      text not null,
  updated_at timestamptz not null default now()
);
```

`weeklytest.mjs` (scratchpad, 17 checks) runs the real route against an
in-memory database: defaults and boards before the table exists, the 502 hint,
a student refused (and nothing written), a non-boolean refused, the owner
toggling it, everyone else reading the new value, weekly rows surviving and new
scores still reaching both boards while off, the weekly board coming back
intact, and the rest of the route unchanged. `namestest.mjs` copies the new
helper into its temp API folder too.

### 8.26 Engineering uses g = 10

The NSW Engineering Studies course takes g = 10 m/s², so every Engineering
question does too. Physics is deliberately left at 9.8 (its gravitational PE
question) and so are the Physics concept cards that mention 9.8 m/s².

In Engineering, gravity only comes into the two pulley questions in
`genPulleyGear` (efficiency, and the effort needed). Both read `G_ACCEL`, now
`10`, for the arithmetic *and* for the "(g = … m/s²)" in the question and the
"mass × g" in the working, so the text can't disagree with the answer again. No
other Engineering generator or bank turns a mass into a weight: moments, levers,
stress, gears and machines are all given in newtons. The pulley efficiency
answers stay realistic, and 'forgot g' is still a wrong option, now out by a
factor of exactly 10.

`mechcheck.mjs` now does its independent physics with g = 10, expects the
sheet's 120 kg / 400 N / 4-rope example to give exactly 75%, and adds three
checks over 1,500 draws of every Engineering topic:
- nothing uses 9.8 as gravity (`g = 9.8`, `× 9.8)`, `9.8 m/s²`), while ordinary
  answers that happen to be 9.8 N·m don't trip it
- every "g =" says 10
- Physics still says g = 9.8

The checks were confirmed to fail against a copy with g put back to 9.8.

### 8.27 Bank cards that talked about a picture they didn't show

Reported: "In these microstructure schematics, the hatching represents…" came up
with no picture. It and the card after it (`ENG_CARBON` 18 and 19, the solid
dark shapes in a cast iron) were written to sit beside the microstructure
diagrams, but bank cards are plain text, so they turned up alone and couldn't
be answered. A White cast iron card also said "hatched pearlite".

- Card 18 now draws `microSVG('med')` and asks what the striped grains are
  (pearlite). Its note explains why pearlite looks striped: alternating layers of
  ferrite and cementite.
- Card 19 draws `microSVG('grey')` and asks what the solid dark shapes are
  (graphite).
- White cast iron's `micro` text now reads "pale cementite regions around
  pearlite, with no graphite".

They were **edited in place**. Bank history is keyed by position (`carb#18`), so
moving or removing a card would hand someone's progress to a different question.

`picturecheck.mjs` (scratchpad) samples 2,500 draws of every topic in every
subject. Any question whose wording only makes sense with something on screen
fails unless it actually carries a diagram, code block or picture options. That
means "schematic", "hatch", "striped", "this lever/pulley/circuit…", "shown
below" and the like. Definitions such as "a data flow diagram is…" and maths
questions like "the graph of y = x²…" deliberately don't count. It found only
these three, and it fails if the original wording is put back.

### 8.28 Deleted scores no longer lock a player out

Reported: once a moderator removed someone's score, they could never get back
on the board. It wasn't the server: `api/leaderboard.js` and `api/tetris.js`
both simply save the next score when there's no row. It was `recordStat`, which
only sent a score to the board when it beat the **personal best saved in the
player's settings** (`tt.stats`, synced across devices). Deleting the row on the
server didn't touch that saved best, so nothing below the removed score was ever
sent. If the removed score was bogus, that was effectively permanent. The same
rule also left the weekly board empty each week until you beat your all-time
best.

Now `recordStat` calls `lbConsider`, which sends a score when it is a new personal
best (as before) **or** when it beats what the server holds for you on either
board:
- `lbBest[game] = { wk, week, all }` is refreshed from every board response
  (`loadLBoard` each time the game opens, and each submit).
- If it's missing, `lbKnow` fetches the board once.
- A new week invalidates it, so this week's empty board is never judged by last
  week's score.
- `lbSubmit` sends one request at a time per game, and afterwards sends only the
  best score that came in meanwhile, so 2048 (every merge) and Odd One Out
  (every answer) don't fire a request each time.

The saved personal best in settings is untouched; it still drives the "best"
shown on game cards. Tetris was never affected: it sends every finished game and
lets the server keep the best.

`resubmitcheck.mjs` (scratchpad, 13 checks) runs the real
`recordStat`/`lbConsider`/`lbSubmit` against an in-memory server with the same
keep-the-best rules. It covers:
- a deleted player's lower score getting back on both boards
- worse scores not sent, better ones sent
- the server being asked when the game hadn't been opened
- the weekly board filling
- lower-is-better (Reaction)
- 5 rapid 2048 merges sending at most 2 requests and ending on the right score
- a week rollover

On the old code 8 of the 13 fail.

### 8.29 Tetris: a soft landing bump, and a readable board on see-through themes

**Landing.** The side-to-side `tshake` CSS animation is gone. `thud(px, ms)` in
`BUILD.tetris` animates the board wrapper (board, flash and overlay together)
straight down and back with the Web Animations API: 4 px for a hard drop, 1.5 px
for a piece that locks on its own (`commitLock(now, hard)`), and 8 px over 360 ms
on topping out. It is gated on `gameAnim()` like the flash, so reduced motion and
the game-animation setting still turn it off.

**Board background.** `draw()` used to fill the board with `--panel-2` over the
previous frame without clearing. Where that colour is see-through, which Glass is
at 5.5% white, every old frame showed through. Falling pieces left trails, and
within a couple of seconds the board had built up to near-solid white with thick
grey grid lines. That was the poor dark-mode visibility. Now `draw()` clears,
paints `--bg` (the theme's solid page colour), then `--panel-2`. Glass dark
becomes a dark navy board and Glass light a pale one. Blueprint and the other
tinted themes get the same solid base. Themes whose `--panel-2` is already
opaque draw pixel-for-pixel as before (checked on Plain).

### 8.30 Resetting one subtopic's progress

Practice history is `tt.rev_<sk>_hist`, one entry per keyed question, with
signatures `<topicId>:<key>` (older bank-style ones are `<topicId>#<index>`). So a
subtopic's share is every entry with its id plus a separator. Three plain
functions sit next to `historyPrior`, which uses the same prefix rule:
- `topicSigs(hist, id)` lists that subtopic's entries.
- `topicProgress(hist, id)` counts them by colour for the confirmation. It counts
  every saved entry, including any left from retired questions, so the number
  shown is exactly the number removed. The bar above the questions counts only
  current questions, so the two can differ slightly.
- `resetTopic(hist, id)` deletes them in place and returns what it removed.

In `revGame`, `resetUI()` adds a "Reset progress…" link to the bottom of both
practice screens (never during a test), wired in `wireSel`. `openReset()` builds
a fresh `<dialog class="setdlg rvresetdlg">` each time, reusing the settings
dialog styles, with two views:
- **List:** every subtopic, grouped by module where there are modules.
- **Confirm:** the exact counts, what is kept, the sync note, and Cancel focused
  by default.

Resetting saves with `TT.set`, and settings sync replaces the whole value, so
the deletion reaches other devices. The removed entries stay in memory for
**Undo** until the box closes. Closing with ✕ or the backdrop tidies up and
repaints the progress bar directly. The dialog's `close` event is only relied on
for Escape, because it is queued, and in the preview window it wasn't delivered
at all. `onEnter` now ignores Enter while any dialog is open, so Enter in the box
can't press Start or Next behind it.

Two caveats. Another open tab or device with the old history still in memory
could write it back the next time it saves (settings sync is last writer wins).
And the goal and tally for endless subjects are subject-wide, so they are left
alone and the confirmation says so.

`resetcheck.mjs` (scratchpad, 8 checks) covers:
- exact counts and exactly the right entries removed
- a neighbouring id that merely starts the same way left alone
- `historyPrior` seeing the subtopic as fresh, and undo restoring it
  byte-for-byte
- across all 79 real subtopics, no reset reaching into another's entries or
  missing any of its own

### 8.31 Revision progress moved out of the settings blob, and got a schedule

Measured before changing anything: the keyed question pools are 42 (Maths), 168
(Physics), 1,347 (Chemistry), 304 (Engineering) and 287 (Software), about 86 KB
of history once answered. `api/prefs.js` rejects a settings payload over 100 KB
with a 413, and that stops every other setting syncing, so Year 12 subjects
could not be added until this moved.

**Storage.** New table `revision_progress(email, subject, data, updated_at)`,
served by `api/prefs.js` under `?rev=` so Vercel's function count is unchanged:
`GET ?rev=<subject>`, `GET ?rev=*` (for the daily plan), `PUT ?rev=<subject>`.
Its own cap is 400 KB per subject. A missing table reads as "nothing saved"
rather than an error, and the PUT says so plainly.

Client side, `RV` in games.js:
- `RV.load(sk)` returns the subject's history synchronously from
  `localStorage['rev.<sk>']` — deliberately not a `tt.` key — then pulls the
  server copy in the background and merges.
- `RV.save(sk)` writes locally at once and uploads 2 s after you stop, plus on
  `pagehide` and when the browser comes back `online`.
- `merge` works per question: the entry with the later answered-on date wins,
  falling back to more attempts for entries saved before dates existed. Two
  devices combine instead of one overwriting the other, which was the caveat
  noted in 8.30.
- `migrate` folds any old `tt.rev_<sk>_hist` into the new store, removes it and
  pushes the smaller settings blob. Idempotent, so a stale copy arriving from
  another device is absorbed the same way.

**Scheduling.** History entries gained two slots:
`[seen, wrongness, lastOk, everWrong, rightRun, answeredOnDay, dueDay]`, whole
days since the epoch. `REST_DAYS = [0, 0, 3, 7, 16, 35, 60]` indexed by
`rightRun`: index 1 is deliberately 0 so a just-fixed (yellow) question still
comes back in the same session to be confirmed, which is what 8.18 is about.
`sigScore` keeps its old ordering — unseen, then wrong, then yellow — and adds
a term for due questions (`+1.5` plus `0.1` per day overdue, capped) against
`-2.5` for anything resting. Entries with no date, i.e. everything saved before
this, count as due now. `dueNow(hist, sigs, today)` is the counter the daily
plan will use.

`schedcheck.mjs` (25 checks): the interval ladder, the ranking (unseen > wrong >
yellow > due > resting, and more overdue ranks higher), a week of practice on a
real topic, that practice still serves something when everything is resting, and
the two-device merge. `prefscheck.mjs` (16 checks): the route before and after
the table exists, per-subject rows, `?rev=*`, the separate size caps, bad
subject names, and that settings never contain progress.

Scratchpad note: the earlier sessions' scripts were wiped when Windows cleaned
the temp folder. `gameharness.mjs`, `checkall.mjs` and `mock.mjs` were rewritten;
the older suites (testsim, chemcheck, redoxcheck, mechcheck, qtycheck,
picturecheck, resetcheck, resubmitcheck, weeklytest, namestest, colours,
empcheck, yellowbug) are gone and would need rewriting if something they cover
is changed again.

### 8.32 Year 12 content: hsc.js, and Maths Advanced

**Where it lives.** `hsc.js`, loaded after games.js on revision.html only. A
classic script shares the global lexical scope, so it uses games.js's helpers
(`mc`, `qty`, `ri`, `pk`, `rd`, `sup`, `gcd2`) and pushes into `GAMES`/`BUILD`
directly, then calls `showGrid()` because games.js has already drawn the page.
games.js was 440 KB before this; the HSC subjects would roughly double it.

**The year split.** Revision cards carry `year: 11 | 12`. `showGrid`'s revision
branch draws a year switch when both exist and filters by `yearShown()`, which
is `tt.rev_year` if set, else `defaultYear()`: Year 12 from Term 4 of the year
before the HSC (`HSC_YEAR = 2027`, `YEAR12_FROM`), Year 11 before that. Year 11
ids and `statKey`s are untouched, so progress carries over; Year 12 subjects use
new keys (`maths12`), which the per-subject storage in 8.31 keeps apart.

**Maths Advanced.** Seven modules, 17 topics, 56 question kinds, all generated.
Deliberately unkeyed: parameterised questions have no fixed identity to schedule
or store, which also keeps the new progress rows small. Conventions worth
keeping if more subjects are added:
- `fracStr` for exact coefficients (1/35, not 0.0286), `neg` for the typographic
  minus, `plusTerm`/`cubicStr` so a zero coefficient prints nothing, `pow` for
  exponents that are expressions (option buttons are plain text, so `e^(3x + 2)`
  rather than superscripts).
- Typed answers go through `qty` from 8.23, so units and `$1,234.56` are read
  properly; money uses `moneyQ`.
- Every computed question carries `data`, and the calculus ones also carry `fx`
  plus `dfx` as plain expressions.

`mathscheck.mjs` (13 checks) does not trust the generators. Over 400 draws of
each topic it checks the shape (four distinct options including the answer, or a
typed answer its own marker accepts, with and without its unit), re-derives
every numeric answer from `data` with independent maths (sums by loop, areas by
Simpson's rule, loan repayments by bisection rather than the formula), and
**reads the printed answer back as an expression** (`toJS` handles superscripts,
implicit multiplication, the typographic minus, ln/sin/cos) to differentiate or
integrate it numerically and compare it with the function asked about. That last
check is what caught the antiderivative coefficients being printed as rounded
decimals.

### 8.33 Maths Extension 1 (Year 12)

Nineteen topics in seven modules, `BUILD.maths12e1` / `GAMES` id `maths12e1`, all
in hsc.js under the conventions in 8.32. Topic names follow the labels NESA uses
to tag questions in its own sample HSC materials for the 2024 syllabus, which is
also where the paper's shape comes from (70 marks, 2 hours, Section I ten
multiple-choice marks, Section II 60 over four questions). Those materials were
read for structure only; no question, number or wording is taken from them.

- The **Year 11 in the HSC** module exists because the Extension 1 paper examines
  Year 11 Extension 1 content (polynomials, parametric and inverse functions,
  further trigonometry, the binomial theorem) and the Year 11 `maths` game is
  Advanced-only.
- Helpers added: `kOff` (writes k, k + 1, k + 2 so no option ever reads
  "k + 1 + 1"), `vecTerm`/`vecStr` (components with the typographic minus and no
  "+ 1j"), `E1_SERIES` (each identity carries `termFn` and `termExpr`/`sumExpr`
  so a checker can re-derive both sides), `E1_DIVS`, `E1_TRIP2`/`E1_TRIP3`
  (Pythagorean triples, so magnitudes and triangles stay exact), `E1_EXACT`,
  `E1_TRIGCOUNT`.
- `sup()` only knows digits. Letter exponents are written `e^(kt)`, never
  `'e' + sup('kt')`, which silently renders as "ekt".

**New unit tables.** `UNIT_TABLES` gained `length` (m, cm, mm, km and spellings)
and `time` (s, min, h and spellings). `ms` is deliberately absent — too easily
meant as m s⁻¹ — and so is `t`, which is tonnes under `mass`. The only behaviour
change for the eleven existing `dim:` call sites is that a length or time unit
typed on, say, a mass answer is now rejected as the wrong kind instead of being
ignored. `unitcheck.mjs` (31 checks) covers both the new dims and the old ones.

`ext1check.mjs` re-derives every numeric answer from the question's own `data`,
independently of the note: Simpson's rule for integrals, central differences for
derivatives (including checking a printed antiderivative differentiates back to
the integrand), stepping the cooling equation rather than solving it, finding the
roots of a cubic numerically to confirm the sum/product of roots, expanding
brackets term by term for binomial coefficients, and counting the solutions of
the trig equations by hunting roots on a fine grid. Every question is also fed
its own printed answer through its own `accept`. 3040 questions, 6080 checks.

Two bugs it caught in itself rather than the content are worth remembering: a
comparison tighter than the printed rounding (judge an answer at its own number
of decimals), and a flat root (tan x − sin x ≈ x³/2 near 0) registering as
hundreds of separate grid zeros unless roots are clustered.

### 8.34 Maths Extension 2 (Year 12)

Sixteen topics in five modules, `BUILD.maths12e2` / id `maths12e2`, matching the
2024 syllabus's Year 12 focus areas (the nature of proof, further work with
vectors, complex numbers, further integration, mechanics). Paper shape from
NESA's assessment page: 100 marks, 3 hours, Section I ten objective-response
marks, Section II 90.

- New helpers: `cx(a, b)` writes a complex number the way it is read (`3 − i`,
  `−2i`, `5`), `E2_CIS` holds the eight exact arguments, `sphTerm` keeps a
  sphere centred on an axis from printing `(x + 0)²`, `E2_IMPLY` and
  `E2_INDINEQ` carry the proof statements with the facts needed to mark them.
- Arguments are in degrees throughout, with the principal range quoted in the
  question — the alternative is parsing `−3π/4` out of a text box.
- Cross products are deliberately absent: the NSW course does not have them.

`ext2check.mjs` re-derives everything with maths written separately from the
generators: complex arithmetic component by component (so `dm-power` is checked
by repeated multiplication, not by de Moivre), minima by search over a grid plus
refinement rather than by calculus, Simpson's rule for the integrals, the
partial-fraction coefficient tested by making the identity hold at three
arbitrary points, the t-formulae checked numerically at three angles, the
counterexample questions checked against independently written predicates, and
**the mechanics by integrating the equation of motion with RK4** — the SHM
period is measured from zero crossings of the simulated path and the resisted
speed is stepped from v̇ = g − kv. 2560 questions, 5120 checks.

Two content bugs it caught: n² + n + 11 first fails at n = 10 (121 = 11²), not
11, and “every number of the form 4k + 1 is prime” is broken by 1 itself unless
the claim says k ≥ 1.

### 8.35 The mock HSC engine

`mock.js`, loaded after hsc.js on revision.html. It adds one card (`mockhsc`)
which opens a chooser rather than a practice game, and it needs hsc.js's module
lists, so those are now named constants (`MODULES_MA12`, `MODULES_ME1`,
`MODULES_ME2`) with `BUILD.maths12…` built from them.

**Building a paper** (`mockBuild`). Section I draws from the same generators as
practice, taking only multiple-choice questions with four options and going
round the modules so the ten are spread. Section II is built question by
question so each lands on exactly the marks the real paper gives it (15): each
starts with authored long-response questions from the subject's bank and is
topped up with two-mark parts made from typed practice questions. A bank
question may appear twice in a paper but only with different numbers, and one
`seen` set covers both sections so nothing is ever asked twice.

**Marking.** Every criterion in a `guide` is worth exactly one mark, so a part's
marks are `guide.length` and self-marking never needs a judgement about halves.
Section I is marked outright. `mockcheck.mjs` builds 90 papers and checks the
totals, the spread, that criteria add up to the marks, that the focus-area
breakdown adds back to the paper total, and that ticking everything gives
exactly full marks.

**Timing.** Reading time disables every input. The working clock starts when
reading ends or is skipped — `startWriting()` sets `endsAt` from that moment, so
skipping reading time cannot hand out extra working time. At zero the paper goes
to marking by itself. A run is saved to `mk.run` in localStorage (not synced —
it is too big and only matters on the machine you are sitting at) and the chooser
offers to carry on. Attempt history is twelve small rows in `tt.mock_hist`, which
does ride the settings sync.

**The minus-sign repair.** Writing `'y = ' + a + 'x'` with a negative `a` gives
an ASCII hyphen, which reads wrong next to the typographic minus everywhere
else. Rather than fixing dozens of call sites, `tidyQ` wraps every Year 12
generator (one line at the bottom of hsc.js) and `fixMinus` repairs a hyphen
sitting in front of a number; `x-axis` is left alone. It also de-duplicates
options, because two that differed only in which minus they used are the same
option once repaired — which is how a long-standing bug in the Maths Advanced
`ln(ax + b)` question was found, where the answer and one distractor were the
same number written two ways.

`typocheck.mjs` scans every Year 12 question, option, note, criterion and model
answer (about 15,000 a run) for ASCII minus signs, stray `undefined`/`NaN`,
doubled spaces and dangling operators. It is the permanent guard for this class
of bug; run it after adding content.

### 8.36 Physics (Year 12), and papers that are not all the same shape

`hsc2.js` holds the Year 12 sciences and loads between hsc.js and mock.js, so
the mock papers can see `MODULES_PH12` and `LONG_PH12`. Sixteen topics in the
four HSC modules of the **2017** syllabus — rechecked against NESA, because a
Physics 11–12 (2025) syllabus exists but is first examined in 2028 (Chemistry's
is 2029), both after this site's 2027 HSC.

- Constants live at the top (`PH_G`, `PH_LIGHT`, `PH_PLANCK`, `PH_Q`,
  `PH_MASS_E`, `PH_MU0`, `PH_GRAV`, `PH_M_EARTH`, `PH_R_EARTH`, `PH_WIEN`) with
  the values from the HSC data sheet. `phSci` prints 3.47 × 10⁵ when that reads
  better than a long decimal, and `readQuantity` already understands typed
  answers in that form.
- `UNIT_TABLES` gained **`work`**, a joule-based table including eV/keV/MeV/GeV.
  The older `energy` table is kJ-based for chemistry, so physics answers in
  joules use `dim:'work'` — passing `dim:'energy'` there would have divided by a
  thousand.
- Section II shapes are now per paper. `MOCK_PAPERS` entries may carry
  `shape: [2, 3, 3, …]`, the marks for each Section II question; maths papers
  keep `group`/`sect2` and get an even run of 15s. An authored bank question may
  fill a short question exactly rather than always leaving room for a two-mark
  part.

`physcheck.mjs` re-derives every numeric answer with constants and formulas
written out again in the test, and **steps projectiles through the air** rather
than using the range formula. 2400 questions, 4800 checks. It caught a real
physics bug: a diffraction-grating question could ask for an order where
sin θ = mλ/d exceeds 1, which does not exist — the generator now picks the order
from `floor(d/λ)`.

### 8.37 Chemistry (Year 12)

Fifteen topics in the four HSC modules of the 2017 syllabus, in hsc2.js beside
Physics, with `MODULES_CH12`, `BUILD.chem12` and a `LONG_CH12` bank of twelve
long-response questions. Its mock paper matches Physics: 100 marks, 20
multiple-choice marks, the same Section II shape.

`chemcheck.mjs` re-derives the numbers with the chemistry written out again —
K from the concentrations, K_sp from the ion ratio (checked by feeding the
printed solubility back through K_sp = (cat·s)^cat(an·s)^an), pH from a
logarithm, weak-acid pH from √(K_a c), titres from the mole ratio, and **molar
masses by parsing the formula in the question and adding atomic masses**. The
qualitative questions are checked where the answer follows from data: a Le
Chatelier shift must follow from the sign of ΔH or from counting gas molecules,
and a conjugate pair must differ by one proton. 2250 questions, 4500 checks.

Two things worth remembering:

- **`<` in a note is HTML.** "Q < K means too few products" was being swallowed
  by the browser's tag parser. Question and note text goes through `innerHTML`,
  so comparisons must be written `&lt;` and `&gt;`; options are `textContent`
  and need no escaping. `typocheck.mjs` catches this because the stripped text
  comes out mangled.
- **Section II now spreads across modules.** The short generated parts are drawn
  from whichever module has the fewest marks so far, and the draw tries the whole
  module rather than one topic. Organic chemistry exposed the need: it is mostly
  conceptual multiple choice, so before this it could get as little as 6 of the
  80 marks. Two more authored organic questions and the spread fix bring it to
  about 16, and every paper now covers all four modules.

### 8.38 Engineering Studies and English Advanced

**Engineering** (`hsc3.js`, `MODULES_EN12`, 17 topics) follows the 2011
syllabus: the four HSC modules plus a fifth group for drawing and the
profession, which the syllabus threads through all of them. `EN_G = 10` is
declared at the top of the file and `engcheck.mjs` has a test of its own that
re-derives a slope question with g = 10 and fails if 9.8 was used anywhere.
The beam questions are checked by equilibrium — reactions must sum to the load
*and* balance moments about the far support — rather than by repeating the
formula. 2550 questions, 5101 checks. Its paper is
`shape:[11, 11, 12, 11, 12, 11, 12]`, which is the seven longer questions the
specifications describe.

**English Advanced** (`hsc4.js`, `MODULES_EN_ADV`, 7 topics) deliberately has
**no mock paper** — there is no honest way to mark an essay here. It is
multiple choice throughout, which is what can be marked truthfully.

Two things are load-bearing:

- **Copyright.** Harwood and Ondaatje are in copyright, so nothing of theirs is
  quoted: `EN_HARWOOD` and `EN_WAR` ask about form, structure, concerns and
  context. `engadvcheck.mjs` enforces this — it pulls every quoted span out of
  those questions and fails if any runs past six words, so a future edit cannot
  quietly paste a stanza in. The unseen extracts in `EN_UNSEEN` are all out of
  copyright (Owen, Dickinson, Lawson, Rossetti, Arnold, Mansfield), which is why
  they can be printed in full, and the test checks every extract comes from that
  list and carries its attribution.
- **Option length was giving the answer away.** The correct option was the
  longest one 89% of the time, so the drill could be beaten without reading.
  `enOptions()` now builds each question's distractors from two of its own wrong
  options plus a correct answer borrowed from a *different* item in the same
  bank — same length and register, plainly wrong for the question asked — and
  the deliberately weak theses and sentences were rewritten to be wordy rather
  than short. That took it to 49%, and the test fails above 80%.

### 8.39 The timetable: what was actually wrong

Reported as "the timetable has stopped working". It was not the revision work
and it was not the school API. What was checked, in order:

- **The page.** `index.html` loads only `theme.js` and `tour.js`; neither was
  touched. `api/timetable.js` has not been modified since 31 August.
- **The school API.** Still healthy and unchanged. `POST /api/token` with
  `{emailAddress, password}` returns a JSON 401 for a bad login, and all four
  data paths (`/api/timetable/{email}`, `/api/timetable/bell-times`,
  `/api/timetable/settings/start-date`, `/api/user/{email}`) still answer JSON
  401 unauthenticated. A first probe that looked like a 404 was a GET on a
  POST-only route with the wrong field name — `emailAddress`, not `email`.
- **The deployment.** `timetable-iota-ten.vercel.app` is live and current: it
  serves the new revision files and `/api/timetable` returns a full payload (50
  entries, 130 bell times, profile). **`timetable-ivory-nine.vercel.app` is
  dead** — its root is a 3 KB stub and every other path, including
  `/api/timetable`, 404s. A bookmark or installed PWA pointing there would look
  exactly like "the timetable stopped working".

**The real bug: the A/B week drifts.** The school API still reports
`startDate: "2025-02-03"` — the start of the *2025* school year. `cycleDayFor`
counts every weekday from there, school holidays included, so the computed week
slides by roughly a week per two terms of holidays. It is not cosmetic: the
computed cycle day drives the NOW/NEXT panel and the "today" column, so a wrong
week means the whole page shows the wrong classes.

Fixed with a correction the student can set rather than by guessing at the
school's intent: **Settings → Cycle week → "Today is [Week A] [Week B]"**. It
stores `tt.cycleshift` (0 or 5 — half a cycle), which `cycleDayFor` adds before
the modulo, so it flips A↔B while keeping the weekday. It rides the `tt.*` sync,
calibrates against Monday when set at a weekend, and disables itself with an
explanation when the school sends no start date at all.

**Still open — a privacy hole.** `GET /api/timetable` with no credentials
returns the owner's full timetable, including teachers' email addresses and room
numbers. Passing a made-up `X-School-Email` and a wrong password returns the
same data: the route falls back to the server's own school login rather than
refusing. Not changed here, because tightening an auth path could lock the owner
out and that is the user's call. The fix is to require a signed-in site session
(the `whoami` check `prefs.js` and the others already use) or to set
`ALLOWED_EMAILS`.

### 8.40 Offline support

`sw.js`, registered from the end of theme.js (so every page gets it) on https
or a local host. Written to be hard to wedge, because a bad service worker can
break a site permanently:

- **Pages are network-first.** A deploy always wins; the cache answers only when
  the network does not. A stale shell can never stick.
- **Static files are stale-while-revalidate**, so a second visit is instant and
  never more than one visit behind.
- **Nothing under `/api` is touched**, and neither are writes or other origins.
  Timetables, marks and settings are personal and some are per-account; they
  stay in localStorage, which the pages already manage.
- The cache name carries `CACHE_VERSION`; `activate` deletes every other cache.
- **`/sw-off` is the escape hatch** — it unregisters the worker, deletes every
  cache and says so. Worth remembering if a release ever misbehaves.

The Year 12 question banks are deliberately *not* pre-cached: they are picked up
on first use, so a first visit is not held up by 400 KB of generators.

`swcheck.mjs` (17 checks) runs the real sw.js in a fake worker global with a
stub cache and network: that nothing under /api is ever handled or written,
that POSTs and other origins pass through, that a page comes from the network
when there is one and from the cache when there is not, that an unvisited page
offline answers 503 rather than hanging, that static files serve from cache and
refresh behind you, that /sw-off empties everything, and that activate removes
old versions. The browser pane refuses to register workers, so this suite is
how the routing is verified.


### 8.41 The 16 October outage, and the check that now guards against it

The timetable page went blank in production — header drawn, no grid, no
sign-in screen. Two bugs, both invisible to a syntax check:

- **Introduced in 8.39:** `cycleShift = …` was written on an earlier line than
  `let cycleShift`. A `let` cannot be touched before its declaration runs (the
  temporal dead zone), so the script threw at start-up and nothing after it ran.
  The saved value is now read on the declaration line itself.
- **Latent since the Friday message was added:** `render()` called
  `weekendCard()` on Friday afternoons, but the function was never written, so
  every Friday after the last lesson the render stopped before drawing the grid.
  The older GitHub Pages copy has the same call. It now shows "Enjoy the
  weekend" and what Monday opens with, built on `nowCard`'s existing weekend
  mode.

Hotfix `bd7224b` (index.html only) was pushed to main and was live about 30
seconds later; a fresh visitor gets the sign-in screen and the console is clean.

**How this folder deploys:** it *is* a git repo (`origin` is
aburns383/timetable, moved from AlexBurns2 on 12 December 2026), and Vercel deploys main on every push — commits are made
from GitHub Desktop. Anything committed here goes to production.

**`pagecheck.mjs`** runs over every page's inline script and fails on exactly
these two classes of mistake: a column-0 assignment to a name declared later
with let/const, and a call to a function defined nowhere the page can see (its
own scripts plus the shared ones it loads). Strings, comments and regex literals
are stripped first, so `/\bm(a|x)/` is not mistaken for a call. Run against the
broken commit it reports precisely `cycleShift` and `weekendCard()`; against the
current pages it is clean. **Run it before committing any page.**

The service worker shipped in the same 20:03 push. It fetches pages
network-first, so nobody online is served a cached copy of the broken page.

### 8.42 Study tools: dates, countdown, daily plan, focus mode, and the leftovers

**`study.js`** (loaded straight after theme.js on home, revision, games and
calendar — it only defines things) holds:

- `HSC_DATES` — **published dates only**: `year`, `start` (null until NESA
  publishes the 2027 written timetable), `milestones` (currently 3 Nov 2026,
  entries open) and `exams` (same shape the calendar used). `Study.countdown()`
  reports days to `start` once set, otherwise the next real milestone.
- `Study.plan(n)` — ranks every Year 12 topic: due-and-last-wrong (3), due (2),
  never started (1), done today or resting (0); one per subject first, then up to
  two; ties broken by a hash of the date so the list is stable for the day.
  `Study.practise(item)` sets `tt.rev_<sk>_mod`/`_excl` to that one topic and
  calls `openGame`.
- `Focus` — `tt.focus = {until}` (syncs). `showGrid()` on the games page renders
  `Focus.lockCard()` instead of the shelves, and `openGame()` refuses non-revision
  games while active, so there is no back door. Ending early is a three-second
  hold (`Focus.holdButton`), keyboard-operable.

**Cross-script reads go through `grab(() => NAME)`.** The module lists, `RV` and
`dayOf` are top-level consts in other files: not on `window`, and reading one
before its declaration has run throws *even under `typeof`*. The browser happens
to load the files in a safe order, but the test harness (one concatenated
script) did hit the dead zone — so every such read is wrapped in try and
degrades to "leave that subject out".

**Topic-level history.** Generated questions used to record nothing. `finish()`
in revGame now records `<topicId>:~topic` through the ordinary `recordAnswer`,
so topics get the same rest-and-return scheduling as saved questions.
`topicProgress` skips these entries (they are not questions, so reset counts are
unchanged); `resetTopic` still removes them.

**Leftovers done:**
- Tetris shows **Best** (all-time) instead of **Best (wk)** when weekly boards are
  off; `s.tetris.allBest` is kept alongside the weekly best and seeded from an
  older record's best.
- **Longest-option giveaway** in the Year 11 banks: six topics were at 43–55%
  (chance is ~25%). Parallel resistors offered whole-number distractors against
  a decimal answer — the distractors are now the real mistakes (series sum,
  forgetting to invert, doubling), mostly decimal too. 29 bank items had their
  wrong options rewritten **in place**, so index keys and saved progress are
  untouched. Worst topic is now 40%; overall 15%.
- **Accessibility**: an audit found every button and input named, but no live
  regions anywhere. `say()` writes into one persistent visually-hidden
  `role=status aria-live=polite` element, so screen readers hear each new
  question with its options and each result with its explanation. (A live region
  on the rebuilt question box would not work: one that arrives already full is
  not announced.)

`plancheck.mjs` (18 checks) covers the ranking rules, determinism, practise()
targeting, the countdown's published-dates-only rule and focus expiry. All
seventeen suites pass.

### 8.43 Student finder, and teachers out of class lists

**`?find=` on /api/timetable** (no new function — the project is at 11 of 12).
Requires the caller's own school login in the X-School headers and checks it
with `getToken`; without one it is 401. Two-letter minimum, at most 20 results,
`Cache-Control: private, no-store`, optional `year=7..12` applied before the cap.
The directory is `/api/group/student` read with the server's login
(`fetchAsOwner`), filtered by `isStudentRecord` and cached an hour per warm
instance. `searchStudents` needs every typed word to start a first name, a last
name or the email user name; results are `{name, email, year}` only. The page is
`finder.html`, linked from a home tile.

**Why the gate:** the directory is 771 students, Years 7–12 — mostly minors. The
finder is deliberately only for people who can sign in to the school's system,
and only ever hands back matches.

**Still open, worth deciding:** the older `?group=student` (used by Guess Who)
returns that whole list — names, school emails and years — to *anyone* who
requests it, with no sign-in and `Cache-Control: public`. Gating it the same way
as `?find=` would not break Guess Who for signed-in users.

**Class lists.** The school API marks people with `groups`: students carry
`student` and `yrNN`; the teacher carries `teacher`/`staff`/`executive` and a
`@det.nsw.edu.au` address. `rosterPeople` in index.html looked for a `Role` or
`Type` field that this API never sends, so the teacher was listed as a student.
It now checks `groups` and the staff domain (keeping Role/Type for any older
shape), drops staff from the list, and reads the year from `yrNN`. Guess Who's
`isStaff` checks `groups` too.

`findercheck.mjs` (19 checks) runs the real timetable.js against a fake school
API — refusals, a staff member named Sam who must never appear, the result
shape, the year filter, the cap, the cache — and lifts the real `rosterPeople`
out of index.html to check the teacher is dropped. Run against the previous
index.html, that same check lists the teacher.


### 8.44 Free periods, and no year in class lists

**`?free=<user>,<user>,…` on /api/timetable** (again no new function; still 11
of 12). It has the same gate as `?find=`: the caller's own school login, checked
with `getToken`, or 401. It takes at most `FREE_MAX` = 25 people per call and
sends `Cache-Control: private, no-store`. Each name goes through
`normaliseEmail`, so it is forced onto the student domain: path tricks are
dropped and a staff (`@det`) address is never fetched as staff. For each
person it reads `/api/timetable/{email}` with the caller's token, five at a
time (`eachLimited`). It returns only `busyKeys`: sorted `"mona|3"` strings,
with no subject, room, class code or teacher. A person who can't be read
comes back `null`. One person's error doesn't fail the call. Answers are kept
6 h per warm instance in `busyCache` (cleared at 3000 entries).

**`free.html`** has its own home tile.
- Your own timetable comes from `tt.cache` if it is yours and under 6 h old,
  otherwise from `TT.apiGet({})`.
- Lesson slots come from the bell table. Only `Type` `T` rows count, so P0, P7,
  assembly and the Tue/Thu P6 sport afternoon (`O`), and recess and lunch
  (`R`), are never "free periods". It falls back to periods 1–6 when the table
  has no types.
- Candidates are the students in your classes' rosters (`?class=`, staff
  dropped by groups or domain, yourself dropped), plus anyone added through
  `?find=`.
- Busy sets are fetched in batches of 25, two batches at a time, with a
  progress bar, and rendered as they arrive.
- An empty busy list means "no timetable" (someone who has left). It is shown
  as unknown, never as always free.
- The A/B week uses the same weekday count and `tt.cycleshift` as
  `cycleDayFor`.
- "Next time you're all free" looks six weeks ahead, so a once-a-fortnight slot
  still shows three dates.

**Storage.**
- `tt.freepick` (picked usernames), `tt.freeextra` (people added from search)
  and `tt.freeme` ("Include me") are normal settings and sync.
- Other people's busy periods and the rosters are cached under `msc.free`.
  Deliberately not a `tt.*` key, so theme.js never uploads them. The entry is
  tagged with the signed-in username and discarded if that changes.
- Busy sets are kept 24 h, unreadable people 1 h, rosters 24 h.

**Class lists.** The `<em>Year NN</em>` beside each name is gone, and so is
reading the year from `yrNN` in `rosterPeople`. Staff filtering is unchanged.

**Tests.**
- `freecheck.mjs` (18) runs the real timetable.js against a fake school API. It
  covers the refusals, path tricks, the 25 cap, duplicates folded, "P2" and
  "Period 3" normalised, unknown people as `null`, no field leaking, staff
  addresses, the cache, and at most 5 reads in flight.
- `freelogic.mjs` (30) lifts the page's logic block. It covers slots from a
  realistic typed bell table, roster filtering, group cells, the
  next-occurrence dates, and that `cycleDay` agrees with index.html's
  `cycleDayFor` on every date for two years at both shift settings.
- `findercheck` now asserts the year label is gone.
- The mock server serves the real flat bell-table shape with types, a timetable
  with gaps, a different roster per class, and a fake `?free=`.

### 8.45 Year filter, name search, and finder links

**Search** (`api/timetable.js`, shared by the finder and free periods):
- `queryWords` folds case and accents (NFD, combining marks stripped), turns
  commas and semicolons into spaces, and reduces a pasted email to its user
  name.
- `nameParts` adds the hyphen and apostrophe pieces of each name, plus a
  letters-only squash of first and last. `wordHits` tries each typed word raw
  and squashed.
- Ranking now also scores "last first" as a whole-name match.
- `closeStudents` is the fallback when nothing matches every word: people who
  match all but one word, needing two words or more.
- `?find=` returns `close: true` when it falls back. The finder page says "No
  exact match … The closest:".

**free.html.**
- **Year filter:** pills (All, 7–12), saved as `tt.freeyear`. `inYear`/`pool()`
  narrow the grid counts, the detail panel and the people list. `?find=` gets
  `year=`. Picked people are never filtered.
- **Years:** rosters now carry `year` (`yearOfGroups`), so the `msc.free` cache
  went to `v: 2` and older caches are discarded. Extras store `{id, name,
  year}`.
- **People box:**
  - `nameMatches` mirrors the server's rules, using squashed tails of the full
    name.
  - Classmates and school results are one list (`candidates()`). A school
    result who is a classmate keeps the classmate row.
  - Enter adds only an unambiguous match, never a lone close guess.
  - `summary()` restores the status line after a later add; it used to stay on
    "Checking… 0 of 1".

**index.html `?user=<username>`.** This block runs right after `let email` is
declared, before the first load.
- It validates the username like `viewUser`, sets `email` and `tt.email`, drops
  `tt.cache`, then `history.replaceState`s the parameter away.
- Anything invalid is ignored: the timetable shown and the cache are untouched.

Finder result names link there.

**Tests.**
- `findercheck` is now 40 checks: names typed every way, the close-match rules
  and the year filter, plus the `?user=` block lifted out of index.html (valid,
  a full address, a path trick, absent).
- `freelogic` is now 39 checks: name matching, years, and parity with the
  server's `searchStudents` over 16 queries.
- The mock's `?find=` imports the real `searchStudents`/`closeStudents` over a
  fake directory with mixed years and awkward names.

**Known flaky test, unrelated:** `mockcheck`'s "Section I is spread over at
least four focus areas" fails about 6 runs in 20. The Maths Advanced mock paper
sometimes draws Section I from three areas; that's a mock.js selection issue.

### 8.46 School outages, and the saved timetable

**What happened (23 October).** Every request to the intranet, the API and the
home page alike, came back as a 302 to
`education.nsw.gov.au/error/outage-notice.html` ("We're currently performing
maintenance…"). fetch follows the redirect, so `readJson` got HTML and reported
"returned a web page… check SCHOOL_API_BASE". The code was fine; the school
was down.

**Server (`api/timetable.js`).**
- `isOutage(res, body)` is true when the response was *redirected* to an
  outage/maintenance URL, or the page says "outage-notice" / "performing
  maintenance". The redirect is required so an address containing
  "maintenance" can't trip it.
- `getToken`, `apiGet` and `readJson` check it and throw 503 with hint
  `school-outage` and `OUTAGE_MESSAGE` ("The school's system is down for
  maintenance. Try again later.").
- "Could not reach" now says the school may be down, not to check a setting.
- `signInFailed` is used by `?find=` and `?free=`. Only a real refusal is 401
  "not accepted"; an outage or unreachable school is reported as such, so no
  one is told their password is wrong.
- `?free=` returns 503 on an outage instead of everyone as `null`.
- Class and directory errors pass the outage message through.

**Timetable page (`index.html`).**
- `load()` attaches `status`/`hint` to the error. On failure, if `tt.cache`
  holds a copy for the person being viewed (any age), it applies that copy
  and sets `staleNote`, e.g. "Saved copy from yesterday at 1:57 pm. The
  school's system is down…". The note shows amber in the header and in
  Settings.
- A wrong password (`check-credentials`) or an unknown person (404) still
  fails as before.
- The 15-minute refresh no longer wipes the timetable on screen when the
  school drops out.
- With no saved copy (a new device), the sign-in screen shows the outage
  message. Saved sign-ins are never cleared by an outage; they only clear by
  hand.

**Tests.**
- `outagecheck.mjs` (18): redirect-to-notice, the notice as a 503, an outage
  starting with a token cached, unreachable, and nothing changing when the
  school is up (a wrong password is still a wrong password).
- The mock server has `/__outage?on=1|0`.
- `swcheck` now reads `CACHE_VERSION` from sw.js; it had `msc-v2` hard-coded
  and broke when 412fc25 moved to v3.

### 8.47 Gallery or classic layout (a setting)

412fc25 (Pugmeowla) replaced three layouts with the packed `bento.js` gallery:
the home page's even tile grid, the games page's sideways-scrolling category
shelves, and the resources page's grid of one-line cards. This entry adds a
switch between the two.

**The setting.**
- `tt.layout` is `'gallery'` (the default) or `'classic'`. It syncs like other
  settings.
- `TT.layout()` in theme.js reads it. Pages redraw on the `tt:layout` event,
  which Settings fires on a change and theme.js fires when another tab
  changes it.
- It appears as "Home, games & resources: Gallery / Classic" in the shared
  Settings dialog (settings.js, so the home page and every subpage) and in the
  timetable page's own Settings.
- `Bento.clear(box)` undoes a layout: it stops the resize watcher, removes the
  fillers, and clears placements and the wide/tall classes.

**Per page.**
- **Home:** `layTiles()` adds or removes `.bento` on `#tiles`. Classic falls
  back to the existing `.tiles` CSS.
- **Games:**
  - In classic, `showGrid()` builds the old shelves again: `CAT_ORDER`
    (Timetable, Arcade), with `.cathd`, `.gamesecrow` and `.gamerow`.
  - `dragScroll` and `scrollHint`, plus the "games-scroll" tour step and the
    shelf CSS, are restored from before 412fc25.
  - Classic cards leave out the category tag, since the shelf already names
    it.
  - `showGrid()` now stops any previous gallery before drawing.
- **Resources:**
  - In classic, the grid gets `.classic` instead of `.bento`. The overrides
    scoped to `.subjgrid.classic` restore the one-line cards.
  - The "whole library" tile becomes the old link in the intro text
    (`#reslib`).

### 8.48 Cleanup after a new-user audit (Home, Games, headers, Settings)

**How it was decided.** A role-played Year 10 newcomer audited every page
except `/andre/`. They scored clarity, readability, friendliness and
aesthetics, and the changes follow their comments. The timetable page is the
design reference: a panel header, small-caps labels, Now/Next cards.

**Home (`home.html`).**
- `.hubbar` uses the timetable's header panel and honours `[data-header=split]`.
  It holds a greeting (the first name from the cached profile), the date and
  week, Now/Next cards built from `tt.cache`, and ⚙.
  - Only your own cache is used (its email must match `tt.creds`).
  - The cycle is counted the same way as `cycleDayFor`, with `tt.cycleshift`.
- Signed out, the panel shows what the site is and a Sign in button, and the
  forum composer is disabled.
- Tiles are in three `.hubsec` groups. Each `.tiles` gets its own `Bento.layout`
  in gallery mode, or the plain grid in classic. The `data-size` format is
  unchanged.
- The beta tile moved to `.hubfoot`. The Mahjong tile moved to Games, so
  mahjong.js is no longer loaded on Home. No home tour.
- In gallery mode the 2×2 Timetable tile lists the day's classes
  (`paintDay`, `.ttday`; hidden when the tile isn't tall).
- The HSC strip shows only for `yr11`/`yr12` profiles. `.hscstrip[hidden]`
  needed its own rule, because `display:flex` beat the attribute.

**Shared header (`site.css .pagehead`).**
- Every subpage now has `.phtitle` (an `a.sitename` link plus h1) and crumbs
  with `.bi` icon and `.bl` label spans.
- Under 600px only the icons show, so the header stays on one row.
- It's a panel like `.topbar`, and `[data-header=split]` removes the panel.
- `.btn[hidden]{display:none}` fixes the owner-only Admin button, which had
  been visible to everyone.

**Games (`games.js`).**
- `SECTIONS` (title plus one-line lede) replaces `CAT_ORDER`. Both layouts
  render a `.gsec` heading per section; gallery mode uses one bento per
  section, and `bentoStop` stops them all.
- Category tags are gone, and `.newbanner` is a small pill. The Jim Button is
  a normal 1×1 card.
- `gameCard` navigates for an entry with `href` (none at present), and `?play=`
  ignores such entries. The Mahjong scoreboard link lives in the leaderboard
  strip header (`.lbsumlinks`).
- In gallery cards `.go` is absolutely positioned (hidden on phones), so it
  never takes a line from the description. Wide cards clamp to 3 lines and
  phone rows are 156px.
- Classic shelves get `shelfArrows` (‹ ›, hidden on touch, disabled at the
  ends). `dragScroll`'s wheel handler lets the page scroll once the row is at
  its end.
- The card fade-in is 0.28s with a stagger capped at 180ms. The leaderboard
  strip shows the first 4 boards. Revision draws its subjects before
  `Study.render()`.

**Settings.**
- settings.js collapses the themes like the timetable does (Plain, Classic,
  More, Custom).
- Labels are now Gallery/**Grid**, **Panel**/Separated and **Accessibility**.
  Sign in is `.btn.primary`; Sign out is the new `.btn.danger`.
- `Tour.start('settings')` was removed from both dialogs; `Tour.mark` stays.

**Contrast.** Plain's `--muted` went from #8b8b93 (about 3.4:1) to #696972
(about 5.4:1).

**Cache busting.**
- Pages link site.css, games.css, settings.css, theme.css, games.js,
  settings.js and mahjong.js with `?v=20261104`. sw.js pre-caches the same
  URLs (`ASSET_V`), and CACHE_VERSION is v5.
- Bump `ASSET_V` and the `?v=` together whenever those files change in a way
  new HTML depends on.
- Pages are network-first but static files are stale-while-revalidate, so
  without this the first visit after a deploy pairs new HTML with old CSS.

**Not changed.**
- `/andre/` and Pugmeowla's game code (hkmahjong.html only had its links
  versioned).
- The timetable grid itself.
- The timetable page's separate Settings dialog. Merging it with settings.js
  is the next consistency step; it is larger and riskier.

### 8.49 Moderator page, hidden games, Mahjong club, name suggestions

**Moderators.** `isAdmin` in `api/_supabase.js` hard-codes
alex.burns6@education.nsw.gov.au and andre.kwok2@education.nsw.gov.au, plus
an optional `OWNER_EMAIL` env var.
- `GET /api/leaderboard?settings=1` now also returns `isMod`, which pages use
  only to show the way in. Every action is still checked on the server.
- Ways in: the 🛠️ "Moderator" button on Games (`initAdmin`, now called from
  the start-up block, because reading `siteCfg` earlier throws a TDZ error),
  a Moderator tile on Home (`#tileMod`, hidden until `isMod`), and
  `games.html?play=admin`.

**The moderator page (`BUILD.admin`).** New tabs:
- **Overview**: `GET /api/leaderboard?stats=1`, moderators only. These are
  read-only counts of users, forum, decks, calendar, players per board,
  Tetris, Daily Guess Who, saved games by mode, Mahjong club, Jim presses,
  revision and birthdays. A missing table reads as 0 or null.
- **Forum** and **Shared decks**: list everything with Delete, using the
  existing delete routes (moderators already had permission).
- **Site settings**: one Shown/Hidden switch per game, stored as
  `site_setting.hidden_games` (a comma list).
  - `_settings.js` defaults to `["jim"]`, so the Jim Button stays hidden until
    it's switched on.
  - `games.js` `gameHidden()` checks this and the `hidden:true` flag. `?play=`
    waits for the settings, so a hidden game can't be opened by link.
- The existing tabs (users, renames, weekly boards, every board) are
  unchanged.

**Mahjong club.** The tile is in Home → More, and the page is titled "Mahjong
club". The link was removed from the Games leaderboards.

**Layout default.** `TT.layout()` now defaults to `classic` (Grid).

**Timetable name box (index.html).**
- `<datalist id="whoamilist">` is filled from `?find=` as you type (2+ letters,
  250ms debounce, signed-in only). Picking a suggestion blurs the box, which
  runs `viewUser`.
- `#whoback` (‹) shows while the timetable on screen isn't yours, and takes
  you back to your own.

**Tests.** `modcheck.mjs` (21 checks, in the scratchpad) runs
leaderboard.js against a fake database. It covers who is a moderator, the
stats being moderator-only and read-only, and hiding games.

### 8.50 Forum reactions, Mahjong club moderation, animated mode, moderator button

**Forum reactions (`api/forum.js`, `home.html`).**
- New table `forum_reaction (post_id, email, emoji, created_at, primary key
  (post_id, email, emoji))`; the SQL is in the file's header comment. Until it
  exists, the forum works without reactions.
- `POST {action:'react', id, emoji}` toggles a reaction. It accepts exactly one
  emoji grapheme (checked with `\p{Extended_Pictographic}` and
  `Intl.Segmenter`), at most 6 different emoji per person per post.
- `GET` returns `reactions: [{emoji, count, mine}]` per post and reply, most
  used first, never emails.
- Deleting a thread removes its reactions and its replies' reactions.
- In the page: chips toggle, ♡ is a one-tap heart, and + opens a palette with
  "Other…" (any emoji). Changes show optimistically and roll back if the save
  fails.

**Mahjong club moderation (`api/gamestate.js` plus a moderator tab).**
- New moderator-only actions: `renamePlayer`, `removePlayer` (takes only that
  player's points; a game left empty goes) and `deleteRound` by its `t` (any
  game, not just the last).
- Add, record and undo stay open to everyone.

**Moderator button.**
- The Home tile is gone. settings.js adds a small 🛠️ before ⚙ on every page
  with the shared Settings when `isMod`; Games keeps `#admin`.
- The page layout is otherwise the same for moderators.
- "← All games" removes `?play=` from the address.

**Animated mode (index.html, off by default).**
- `tt.anim` is set in Settings → Display → Animations, on both dialogs.
- `turnWeek` is ported from andre/index.html, with the same MAZE timings,
  waves, lanes and `composite:'add'`. A week change clones the old `.lesson`
  cards into `.ttghost`, which slide off; the new ones slide on, middle days
  first. A lesson with the same `data-sig` in the same spot stays put.
- `laneShifts` also keeps a day's cards in order when one is pushed off the
  bottom of the page (the beta can overlap there).
- `growFrom` grows the detail sheet out of the pressed card.
- It is skipped on phones, with reduced motion, or when off.
- Checked by freezing every 25ms: no visible overlap in Compact or Full, in
  either direction.

**Tests (scratchpad):** `reactcheck.mjs` (25 checks: reactions and Mahjong
moderation against a fake database), `modcheck.mjs` (21) and `pagecheck.mjs`.

### 8.51 Daily Guess Who hints v3, results spotlight, archive calendar, name suggestions, card summaries, leaderboards sheet

**Hints by date (`api/_daily.js`).** Hints are still recomputed from the stored
`daily_puzzle.target` on every read, so the set is chosen by the puzzle's date:
- up to `LEGACY_UNTIL` (2026-09-12): `legacyHints`;
- up to `V2_UNTIL` (2026-11-09): `v2Hints`, a frozen copy of the previous
  engine. Don't edit it: past days must keep the hints people played with
  (checked by `hintcheck.mjs` against 3,000 old puzzles from git `HEAD`);
- from 2026-11-10: `v3Hints`.

**v3 engine.**
- A pool of candidate hints, each with a tier (1 vague … 4 near giveaway), a
  "fun" weight, `tags` (the facts it reveals) and a `kind`.
- Eight slots with tiers `[1,1,1,2,2,3,3,4]` and a weighted pick by fun².
  Only the gentle slots swap (p = 0.3, one place, no cascades); `fits()`
  keeps tier 3 (first letters, "share four classes") at hints 6–7 and tier 4
  (masks, initials) at hint 8, so a strong hint is never followed by a weaker
  one. "Their name reads …" is always 9th.
- A hint whose tags are all already known is skipped; `IMPLIES` covers the
  name masks. `fresh` lists facts that must still be unknown (initials only
  while neither letter is out; "both A and B" only while neither is named).
  `who:` tags stop the same classmate or teacher appearing twice. Soft caps
  per kind (`teacher:1, subject:3, trivia:2, ending:1`; every course hint is
  `subject`).
- A "sparse" round (fewer than 4 timetable hints: no verified timetable, or a
  junior who takes only the common subjects) relaxes a cap before giving more
  away, gets two extra gentle hints (surname length, "first name is shorter
  than their surname"), and may give a first letter at hint 5. Every round is
  9 hints.
- Removed as frustrating: vowel counts, "starts with a consonant", surname
  length (except sparse rounds), "no double letter", subject counts.
- Names: letters are counted with accents (`\p{L}`), "starts with" uses the
  plain letter (Élise → E). `maskV3` keeps hyphens, apostrophes and spaces,
  never shows a whole name, and the final reveal always shows more than the
  earlier mask; an em space separates first name and surname.
- Years 7–8 also treat music, visual arts, technology and languages as
  common subjects (`STAGE4_CORE`). Extension subjects are tier 2.
- Social hints: "They share four classes with X", "They're in Physics with X",
  "They have two classes with Mr Y", "One of their teachers is Mr Y". Course
  hints: sciences, no maths, extensions (Years 11–12 only), "They take X".
  Name hints come later. Timetable hints need `verified`, as before.
- New puzzles store `email`, `classes` (≤ 12) and `classmates` (top 60
  students by shared classes) in `target`. Classmates come from up to 10
  class rosters (real subjects first), count real subjects only, and are
  limited to the same year (a combined class can hold other years).
- The server's `tidyTeacher` now matches index.html's, so hints name teachers
  as the timetable shows them. The directory's own FirstName / LastName are
  used for the split when they make up the full name exactly.
- An independent audit (scratchpad `audit/`) checked every hint type for how
  knowable and how fun it is, plus ordering; its fixes are all in.
  `withV3Details` adds those fields once to a v3-era row made by older code
  (additive update of `target` only; nothing else in the row changes).

**Results and archive (`api/daily.js`, `games.js`).**
- `?summary=1` also returns `spotlight` (best guesser, first solver, stumped,
  longest recent streak, most improved: display names only) and `mine`
  (`{done, won, guesses}`, for the games-page card).
- `?archive=1` returns `{epoch, today, archive, mine}`; the page draws one
  month calendar (✓ won, ✗ lost, small player count), loaded once. This
  replaces the two lists that used to race each other.
- The results panel shows one spotlight line at a time (rotating every 4.5 s),
  "N played · X% solved" and the guess histogram.
- Buttons are plain words: Archive, Results, Unlimited →.

**Name suggestions (`suggest.js`).** `Suggest.attach(input, {source, onPick,
min, max, delay})`: its own list (bold match, optional second line), keyboard
and ARIA combobox. It sets `type=search`, `autocomplete=off`, a random `name`
and `data-lpignore` / `data-1p-ignore` / `data-bwignore` /
`data-form-type=other`, so browsers and password managers don't offer the
saved school login. Used by the timetable name box (`?find=` search), Daily
Guess Who and Guess Who. The finder and free-periods search boxes carry the
same ignore attributes.

**Games page.**
- Cards have no description. Under the name: the top two on that game's
  all-time board (Tetris: Sprint), today's Daily Guess Who ("N played today ·
  X% solved", then your result or one spotlight line), or your own best from
  this device. `fillSums` fills them after drawing; `localSum` is the instant
  fallback.
- The leaderboards strip is gone. A "Leaderboards" button on the first section
  heading opens `openLBSheet()`: a sheet that slides up from the bottom (✕,
  Escape, tap outside, or drag the top edge down to close; Tab stays inside).
  `lbBoard(box, focus)` draws the boards and is shared with
  `?play=leaderboards&embed=1`. A plain `?play=leaderboards` opens the sheet
  over the games.
- `head()` leaves out the "how" line when it is empty; each game's line is one
  short sentence.
- `#lbsum` stays in games.html and revision.html (hidden by CSS) only so a
  browser still running a cached older games.js doesn't throw.

**Site-wide.** No emojis in buttons or headings; emoji as icons (game and tile
icons, the streak flame, spotlight markers) are fine. Home tiles have no
descriptions (the span is kept for the focus-lock text) and are shorter; the
free periods, finder, resources and Settings descriptions are cut to a line.

**Tests (scratchpad):** `hintcheck.mjs` (12 checks plus sample rounds),
`pagecheck.mjs`, `modcheck.mjs` (21), `reactcheck.mjs` (25). The mock server
`mock.mjs` (port 8793) runs the real hint engine.

### 8.52 The weekly anonymous poll, Home and Games cleanup, revision spacing

**The poll (`api/_poll.js` via `/api/forum`, `poll.js`, `poll.css`).**
- Served through the forum route (`?poll=1|history|admin`, POST actions
  `pollvote`, `pollsuggest`, `pollset`, `polldel`, `suggestdel`), so it costs
  no Vercel function. `/poll` is a rewrite (vercel.json) to `/api/forum?og=1`:
  a page whose link preview shows the question (never results), which then
  sends you on to `home.html?poll=1`.
- The week, Sydney time: a moderator-set question opens Monday 00:00. Once
  you've voted you see the live results. Friday 12:00 voting closes and the
  winner is announced; the final results are then shown to everyone until the
  next Monday, when it moves to "Past polls".
- Kinds: `period` (0–7), `student` (your own year only; results are per year),
  `teacher` (school directory), `class` (your own subjects, from your
  timetable), `custom` (2–8 moderator answers). `pick` lets people choose up
  to 3; results are then the share of voters who picked each.
- Answers are always checked on the server against that list. The box on the
  page only accepts an answer from the list (Suggest), and a short list shows
  as buttons instead.
- **Anonymity is in the data model.** `poll_voter (week, email)` records that
  you voted and nothing else. `poll_tally (week, scope, choice, votes)` holds
  counts with no names or times, bumped by one `poll_bump()` call per vote
  (every pick plus a hidden `__n` voter count). Nothing links a voter to an
  answer, and the server never logs one. Results stay hidden until a scope has
  5 voters. Your own pick is kept only on your device (`poll.mine.<week>`, not
  a synced `tt.` key).
- Signed out (a friend's link): the card shows the question and a sign-in form
  (saves the same `tt.creds` as Settings), and Home shows only the poll until
  you vote or skip.
- The live "N votes" counter refreshes every 45 s (count only).
- A round button in the card's corner minimises it to one line (the question);
  clicking the card opens it again. Remembered per week (`tt.poll_min`), so a
  new question arrives open, and Friday's winner announcement opens it too.
- **The show.** Each week has an `anim`, chosen on the moderator Polls tab:
  The Drop, Explode (last week's card blows up, the new one rises out of the
  smoke), Spotlight, Countdown, Curtain, Slot machine, or Surprise me (picked
  from the week). It plays once per person (`tt.poll_seen`) when they first
  see the new question. Friday noon has one shared celebration (stage, chasing
  lights, drumroll, the winner in gold, fireworks, confetti), once per person
  (`tt.poll_revealed`).
- Shows play over the card (a stage just bigger than it); the page dims, but
  nothing else is covered or blocked. Click, Skip or Escape ends one, and
  reduced motion turns them off.
- `home.html?pollpreview=intro&anim=curtain` (or `=reveal`) replays one without
  marking it seen; the moderator tab's Preview buttons open these.
- Moderators: set a question per week (this week or later; kind, picks and
  answers lock once anyone has voted, but wording and show can still change),
  see voter counts, and use or dismiss student suggestions (3 per person a
  week).
- SQL: in the header of `api/_poll.js` and in SETUP.md. Until it's run, Home
  simply shows no poll.

**Home.** The HSC strip is gone. The poll sits under the header. The tiles are
eight small ones in a 4 × 2 grid on every screen (Notes removed; the page
still exists). The forum shows the newest thread with "Show N more", and the
composer is one line until clicked. The server now sends `mine` (yours) and
`canDelete` (yours, or a moderator's); a moderator's delete on other people's
posts shows only on hover.

**Games.** No sideways shelves: small cards (emoji, name, your own best). The
leaderboards are back at the bottom, as a card per board with its top three
that opens the sheet. `.sheet` styles now live in site.css (shared with the
poll's Past polls).

**Revision.** The study panel's margin was being overridden (it sat flush
against the subjects). It now has room, theme borders and shadow, and plan
items put the topic on its own line. The countdown and focus text is shorter.

**Assets.** `?v=` bumped to 20261109 and the service worker cache to v6, so the
new CSS loads on the first visit after deploy.

**Tests (scratchpad):** `pollcheck.mjs` (33 checks against a fake database:
one vote each, no answer in the voter row, no names in the tally, the 5-voter
minimum, per-year student polls, pick-several percentages, Friday noon
closing, history, suggestions limit, moderator locks, preview escaping).
`reactcheck.mjs` now stubs the poll imports.

### 8.53 Poll shows reworked, Monday 9:30 opening, traceability cleanup

**Timing.** Questions open **Monday 09:30** Sydney (not before school), voting
closes and the winner is announced **Friday 12:00**. `pollClock()` works in
wall-clock seconds and returns exact instants (`resultsAt`, `nextAt`, `now`;
correct across daylight-saving changes). Every open Home page sets a timer for
the next change, refreshes then (with a little jitter), and starts the moment 6
seconds after it by the server's clock, so everyone with Home open sees it at
the same time.

**What people see.** The vote count only shows once you've voted. The corner
says "Closes in …" (open) or "Opens in …" (closed). After voting there are just
"Your vote is in" and the live bars. Not voted and closed: the final results
with "Come back on Monday for the next question", and no show.

**Monday reveals (`anim`)** move the card itself, from exactly how it looked
last time (`tt.poll_view`: the question, state and top results) to the new
question:
- **drop:** falls onto the old card;
- **wreck:** swings in on a chain and knocks the old card away;
- **topple:** the old card tips over forwards;
- **explode:** jagged cracks, irregular shards, spark streaks, lumpy smoke, and
  the new card fades in with its question;
- **flip:** turns over like a sign;
- **slot:** the card spins like a reel.

A person's very first poll gets `first`, a drop that pushes the page down.

**Friday celebrations (`celebrate`)**, for people who voted:
- **spotlight:** smooth damped sweeps;
- **countdown:** a bright game-show set with a ring timer;
- **curtain:** velvet folds that draw up into swags with gold tie-backs;
- **envelope;**
- **slot:** a reel of the answers with a near miss.

Each builds up, says the reveal line (`reveal`, or one made from the question:
"The person most likely to … is…"), drumrolls, names the winner, then confetti,
and the leaderboard grows on the card.

**Rules for every show:** shows wait for the page to finish loading and to be
on screen. The rest of Home is locked while one plays (25 s safety release).
Skip, a click or Escape ends one. They're off with reduced motion. The page
behind a celebration is darkened by the stage's own shadow (`.pstage`
box-shadow), not an overlay.

**Moderator form:** "Monday reveal", "Friday celebration" and "Friday's line"
(its placeholder is the automatic line). The preview buttons pass the show,
question and line to `home.html?pollpreview=…`.

**Traceability.** `.vercelignore` keeps the `.md` docs, `index2.html`,
`backup` and `graphify-out` out of the deployment (they named the people
behind the site). Names are also out of the comments in served files (index.html,
jim.js). The GitHub repo is still public with author emails in its history:
make it private (GitHub → Settings → Change visibility); Vercel keeps
deploying from a private repo.

**Footer easter egg:** hovering "students" scrambles it into random characters.

### 8.54 Icons: Phosphor, inlined

`icons.js` holds the 24 Phosphor Icons (2.1.1, MIT) the site uses, as path
data. No icon font or CDN script loads on the live site.
- `Icon.svg(name)` returns an `<svg>`, and `<span data-icon="name">` is filled
  in on load (`Icon.fill(root)` after drawing new markup).
- Regular weight for small UI: the header's Home (house) and Timetable (table)
  buttons, now icon-only with aria-label and title on every page; Settings
  (gear); Moderator (wrench); sound (speaker-high/low/none/x); close (x); week
  and month arrows; back; the poll's minimise, Share and Copy link.
- Duotone for the eight Home tiles, a colour each. Settings → Home icons →
  "Theme colour" switches them to the accent (`tt.tileicons`, applied by
  theme.js as `html[data-tileicons]`). Focus mode swaps the Games tile to the
  duotone target.
- Emoji stay where they're fun: game icons, reactions, the crown, flame and
  trophy.
- To add an icon: copy its `<path>`s from
  `@phosphor-icons/core/assets/<weight>/<name>.svg` into `icons.js`.
- Base sizing is in theme.css (the timetable page doesn't load site.css).
- **Back.** theme.js adds a Back button (arrow-left, icon-only) at the start
  of every sub-page header (`.pagehead .crumbs`, so not Home or the
  timetable). It runs `history.back()` when the last page was this site,
  otherwise it goes to Home. A page can handle it first through
  `window.TTBack()`: games.js closes an open game. The timetable's "back to
  your timetable" button (`#whoback`) uses the same arrow.

### 8.55 Show polish (round 2)

- Explode: the cracks are now jagged rays from the centre with a few branches,
  each racing outwards.
- Wreck: the chain length is worked out from the card's position, so the
  swing always starts fully off the page, on any monitor.
- Topple: it rocks back, teeters, then falls with gravity and a small bounce
  (2.3 s).
- Flip: it lifts, winds back, spins and lands with a thud (about 2 s).
- Slot reel: 9 gibberish cards (made-up question and answers), a 3.6 s spin
  that slows right down, then a clunk.
- First poll: after landing, the question decodes letter by letter and the
  rest of the card fades in.
- Celebrations: the stage is exactly the card (not bigger). There's no
  percentage under the name. The winner gets a gold medal on the corner, and
  2nd and 3rd rise in with silver and bronze. The gold tie-backs are gone.
- Countdown: the background spin eases up and down (`rampRate` on the
  animation's playback rate); no sudden starts.
- Envelope: it starts hidden below, so it no longer appears, drops and rises
  again.
- Slot machine: the server sends `reel`, a shuffled set of up to 30 of the
  possible answers (people from the year for a student poll), on Fridays only.
  The reel slows and almost stops on the runner-up, then clicks onto the
  winner.
- Back only shows on the games and revision pages while a game or subject is
  open (`TTBackOn`). Other pages have Home.
- Game cards lift 2px on hover like the Home tiles. The entrance animation
  used to pin their transform.
- The sheet (leaderboards, past polls) always opens at `min(78vh, 700px)` and
  scrolls inside.
- Account vs device: voting, "seen", "revealed", the saved card view and the
  minimised state follow the account (server, or synced `tt.` keys). Only
  "You picked X" stays on the device, on purpose: syncing it would store your
  answer against your login.

### 8.56 Show polish (round 3), moderator page via Settings

- Topple: wobbles that start small and grow until it goes over. Flip: a quick
  spin, then a settling wobble.
- Winner medal: it now sits beside the gold name (`.pnamewrap`), not inside
  its background-clipped text, where it was invisible.
- Countdown: one long, smooth build to full speed, then it eases to a slow,
  steady turn as the winner appears.
- Envelope: rises; the seal lifts; the flap opens slowly to upright, then
  falls behind the card; the card (face down, a star) slides out; then the
  name. Layers, back to front: inside, card, pocket, flap.
- Moderator page: it's now a "Moderator" button in Settings (shared Settings
  and the timetable's), only for moderators. The header wrench buttons are
  gone, so the pages look exactly as everyone else sees them.
  `games.html?play=admin` still works.
- Poll load errors (tables missing, server hiccup) hide the card instead of
  showing an error on everyone's Home.

### 8.57 Exact picks, share image, Monday height easing

- `pickexact`: moderators choose "Up to two/three" or "Exactly two/three". The
  server refuses any other number, and Vote stays off until it's right. New
  column in the poll SQL; SETUP.md is regenerated from `_poll.js`.
- Share link: `images/poll-og.png` (1200 × 630, made for this) is the preview
  image, with `summary_large_image`. The question is the preview's title; the
  results are never in it. `.preview/share-preview.html` (git-ignored) mocks
  how it looks in iMessage, WhatsApp and Instagram.
- Monday reveals keep the card at the old card's height during the show, then
  ease to the new height, so the page below doesn't jump.
  `?pollpreview=intro` now ends on a fresh, unanswered question, like a real
  Monday.

### 8.58 Pre-push audit fixes
- Poll: after a Monday show, the click-to-skip listener is removed (it used to
  pin `#poll` to the old height on the next click). Skipping a Friday show also
  skips the confetti.
- Poll: if the noon/9:30 refresh fails, the card stays and retries in 15–30 s
  instead of disappearing. A draw error hides the card instead of leaving
  "from a link" visitors stuck.
- Poll: signed-out visitors after Friday noon see "Voting's closed". There's no
  Monday-style show over a final card that has too few votes, and no
  background polling once voting has closed.
- Server: "Opens in / Closes in" are right across daylight-saving changes.
  Moderator voter counts come from the `__n` tally rows (no 1,000-row cap). The
  signed-out count reads only `__n`. HEAD works on `/poll`. The suggestion limit
  counts from 9:30 Monday. Staff's missing year comes from the cached directory
  (`yearOf` in forum.js).
- Site: the signed-out forum "Sign in" button shows. "Show N more" hides
  properly. The timetable page's Home icons setting works. Icon-only buttons are
  centred again (`.btn:not(.icon) > .ph`).

### 8.59 Class polls: every subject in the year
- Class questions are now per year, like student ones (`scopeOf`). Voters pick
  from every subject taken in their year, not just their own; staff can't vote
  on them.
- No list of a year's subjects exists, so saving a class question in the
  moderator page builds one. The page calls `pollsubjects {week, year, from}`
  for Years 7–12, 24 timetables at a time, and the server merges the subjects
  into `poll.choices` as `{ years:{ "9":[…] }, done:["9"] }`. Years already
  done are skipped, and saving again finishes any that failed.
- Until a year is collected, its students pick from their own subjects. Your own
  subjects are always included either way. Re-saving keeps the collected
  lists. The moderator list shows which years are collected.

### 8.60 One tile height, no layout toggle, multiplayer Tetris and Snake
- **Layout setting removed.** The Grid / Gallery choice is gone from both
  Settings dialogs. `TT.layout()` always returns `'classic'`. The games page's
  gallery branch and the resources page's bento layout were removed;
  `bento.js` stays, but nothing uses it.
- **Tile height.** `--tile-h` is defined in theme.css:
  `clamp(96px,12vh,132px)`, or `clamp(92px,11.5vh,112px)` up to 560px wide.
  Home tiles, game cards, revision cards and resource cards all use it, so
  they're the same height on every page and grow a little on taller screens.
  Cards show the icon on top and the name at the bottom (two lines at most).
  Revision cards no longer show progress under the name.
- **Multiplayer tag.** The NEW pill is now MULTIPLAYER (`mp:true` in `GAMES`)
  on Hong Kong Mahjong, Tetris and Snake. The Jim Button lost its NEW tag.
- **Online rooms.** `rooms.js` is loaded only when someone opens Versus or
  Online. It uses the same Firebase Realtime Database as Hong Kong Mahjong's
  rooms, under `rooms/tt-<code>` and `rooms/sn-<code>`. It stores only the
  name each player types, messages delete themselves after 30 s, and a
  player's entry goes when they close the page.
  - `mpLobby()` in games.js is the shared lobby: your name, Make a room or Join
    by code, and the host starts a round. After the round, everyone returns to
    the room for a rematch.
- **Tetris Versus** (the 5th mode), for 2–4 players:
  - Everyone gets the same seeded piece order.
  - Clearing 2/3/4 lines sends 1/2/4 garbage rows, plus a bit more for combos
    and a clear board, to a random opponent who's still in. Your own clears
    cancel incoming garbage first, which shows as a red bar on the left edge.
  - Gravity speeds up every 30 s. Each placement sends your board for the mini
    views. The last one standing wins.
- **Snake Online** (Solo / Online switch), for 2–4 snakes on a 24×24 arena:
  - The host runs the game and sends the arena out every 140 ms; the others
    only send their turns.
  - Hitting any snake, or a head-on, puts you out, and your body becomes food.
    The last snake left wins.
  - Players other than the host see their own turns a moment late.
- **Testing without the real database:** `.preview/rooms-mock.js` is a stand-in
  `window.Rooms` that links two tabs locally. Load it on the page before
  opening Versus or Online.

### 8.61 Quartets, a daily four-groups-of-four puzzle
- **What it is.** Each day, everyone in a year gets the same sixteen people,
  split into four hidden groups of four, levels 1 to 4:
  1. a plain name theme (first names that are flowers, gems or months; surnames
     that are jobs, colours, animals, birds or places)
  2. a subject they take
  3. a class or a teacher they share
  4. wordplay (another name hidden in a first name, an animal hidden across the
     name, a first name that's an anagram of a word, a palindrome, matching or
     consecutive initials, initials that spell a chemical symbol)

  It's called Quartets, with its own colours. I didn't use the NYT game's name
  or look.
- **Files.**
  - `api/_conn.js` is the pure generator and its word lists (about 19 KB).
  - `api/_connroute.js` is the route, served by `api/daily.js` under `?conn=1`
    / `{conn:1}`, so there's no new function. `daily.js` now sets
    `config.maxDuration = 60`.
  - The client is `BUILD.quartets` in games.js, plus the `.qt*` styles in
    games.css.
- **How a puzzle is made** (`makeQuartets`):
  - It reads 24 sample timetables to find the common subjects. Subjects in more
    than 35% of the sample are skipped, as are English, plain Maths and
    Religion. Then it reads up to 8 class rosters.
  - It picks one category per level. Each person must fit only their own group
    among the four, checked against their own timetable. People in different
    groups can't share a first name or surname.
  - It rejects a puzzle if another name theme covers four of the sixteen, or the
    same first initial appears four times. It prefers 2 or 3 red herrings.
  - A second seed is tried if the first fails. It uses at most 120 school-API
    calls per try. If the sampled timetables look identical (the API giving one
    account's timetable for everyone), it stops.
  - A day that can't be made is stored as `groups: []`.
- **Storage.** Only display names, labels and the "how" text (e.g. "(emu)") are
  stored. Answers go to the page with the puzzle, the same as Daily Guess Who.
  Results (`found`, `log`, `mistakes`) are saved per person for the streak, the
  past days and the share grid. The server only lets mistakes and found groups
  go up.
- **Tables.** `conn_puzzle` and `conn_result`; the idempotent SQL is in
  SETUP.md under Quartets.
- **Tests.** Synthetic years (`.preview/synth.mjs`, from the side session's
  prototype) power the mock's `?conn=1`. Across 120 synthetic days, 115 made a
  puzzle, and an independent check found nobody fitting another group's
  category.
- **Also:** poll previews (`?pollpreview=…`) now play even when no poll has
  ever been set, or the poll table is missing. The mock's
  `/mock/poll?none=2` covers this.

### 8.62 Names as people go by, everywhere; Quartets on real-shaped data
- **One name source on the server.** `displayNames()` in `_names.js` merges:
  1. the moderator's override, if set
  2. otherwise the school directory's name, which already carries the name a
     student goes by (the directory says "Ari" where the email says arianna)
  3. a name made from the email only as a last resort (staff, or people who
     have left)

  Every route that shows names now loads `NAMES = await displayNames()`:
  forum, polls, daily, Quartets, calendar, subject events, decks, Tetris,
  leaderboards and birthdays. `nameOverrides()` is only the overrides now, for
  the moderator editor.
- **School data sent to pages** goes through `renamePerson` / `renameRoster` in
  `api/timetable.js`. That covers class lists (`?class=`), the directory
  (`?group=`), your own profile, and the student finder (`?find=`), which
  searches and shows by the override. Every page and game that reads these
  (Guess Who, Six Degrees, Odd One Out, timetable class lists, free periods,
  the Home greeting) therefore shows the override.
- **Search never matches an old name.** The finder (server) and free periods
  (client) only match the email username when the search looks like one
  (contains `.` or a digit, or is a pasted address). So typing an old name that
  appears only in an email finds no one.
- **Stored names are re-mapped when read.** Daily Guess Who's answer, its hints
  (worked out from the current name) and its name list (rebuilt from the
  directory) follow renames. Quartets stores emails beside names on the server
  and shows current names; a renamed person's "how" text is dropped, since it
  came from the old name. Free periods' cached class lists were bumped
  (`CACHE_V` 3).
- **Quartets is now random, with steady difficulty.**
  - Any four categories can be drawn (`pickFour`): at most two of a family
    (theme, wordplay or timetable), at most one teacher, and no two timetable
    groups about the same subject.
  - Each category has a `hardness` score. The four must total within `BAND`
    (9.25–11.5), and at least one must be easy (2.25 or under). Levels 1–4 are
    the four sorted by hardness.
  - Categories from the last 3 days are mostly skipped (85%).
  - New themes fit the real year: surnames that are everyday words, first names
    that are everyday words, and first names that could be surnames. Hidden
    names must be 4+ letters, and a name only counts as hidden at the start
    when 4+ letters are left over, so Christopher → Chris counts but Joshua →
    Josh doesn't.
- **Tested** on a real Year 11 name list with made-up timetables: 120/120 days
  made, every one correct, difficulty totals 9.25–11.5 (average 10.9). The name
  list was used in the scratchpad only, and deleted afterwards.

### 8.63 Quartets: fewer cheesy themes, nothing extra stored
- "First names that could be surnames" is gone; the user found it too cheesy.
- The per-person "why" text ("emu", "G.G.") is no longer stored. `conn_puzzle`
  keeps `{lv, id, label, kind, names, emails}`, and `howFor(id, name)` in
  `_conn.js` works the text out each time the puzzle is shown, from the name
  the person goes by then. If that name no longer fits the category, the text
  is left blank.

### 8.64 Quartets: whole-timetable groups, a Guess Who-style page, a share card
- **New groups from whole timetables** (Years 11–12 only, `PROFILES` in
  `_conn.js`):
  - Don't take any maths (2.5)
  - Don't take any science (2.5)
  - Take three sciences (3)
  - Take two or more extension subjects (3)
  - Take a language (2.25)

  Members come from every timetable read (the sample is now 36) and from the
  science, extension and language class lists, which are now always read for
  seniors. How common each one is comes from the timetables read, and it must
  be at most 45%.

  A whole-timetable group is never paired with one about the same thing (for
  example, "three sciences" with "Take Physics"). There are at most three
  non-name groups, and the fetch cap is now 150.

  Rare subjects such as Maths Extension 2 become plain subject groups once
  their class list is read.
- **Puzzles are kept** (like Daily Guess Who's) so past days can be played.
  There's no older-version handling: a puzzle is shown as it was made.
- **The page now matches Daily Guess Who:**
  - The streak, an **Archive** month calendar (✓/✗, played counts, any day
    playable) and a **Results** button. Results opens when you finish and
    closes again to show your board.
  - Results shows a spotlight line (first to solve with no mistakes, or first
    to solve), played and solved %, a bar per mistakes count (0–3 and missed)
    with names on hover, and the % who found each group.
  - Group labels appear in Results only once you've finished.
  - New route reads: `?conn=1&archive=1` and `?conn=1&summary=1&date=`.
- **Share card:** a drawn image (title, year and date, verdict, the colour grid
  of your guesses; no names or answers). **Share** sends the image where the
  device can, or copies it, or falls back to text. **Copy as text** gives the
  emoji grid and a link.

### 8.65 Quartets: generator versions, 6 chances, more groups
- **Versions.** `QUARTETS_VERSION` (currently 4) in `_conn.js`. Puzzles and
  results are stored under `year` = `"11#v4"`. On a year's first request per
  warm instance, `dropOldVersions` deletes that year's puzzles and results
  from any other version, including the unversioned ones made by the first
  generator, and each day is made again on demand. Bump the version whenever
  categories or rules change. This was the user's explicit request: games from
  older generators are not kept.
- **6 chances** (`MAX_MISTAKES` = 6). Results bars run 0–5 plus missed.
  The description is now "Find the four similar groups of four from your year."
- **Teachers** are named from the staff directory ("Ms Kubo"), with any
  override, never an email address (`staffNames`, `tidyTeacher`).
- **Not subjects:** band, choir, ensembles, clubs, co-curricular, and anything
  named after a weekday ("Friday Band").
- **New groups:**
  - A body part hidden in their name (Victoria Pearson: ear)
  - First name ends with the letter their surname starts with
  - Initials spell a word (O.H., A.S.)
  - Take an arts subject
  - Take a technology subject
- **The name.** Still "Quartets": I won't name it after the NYT game. It's
  just the title in the `GAMES` entry and `head()` in games.js.

### 8.66 An email address is never shown as a name
- `stripEmails(text)` in `_names.js` turns any address into a name: everything
  from the @ on goes, and the rest is tidied ("kiyoka.kubo@det.nsw.edu.au" →
  "Kiyoka Kubo").
- `withName()` now runs every name it returns through it, so every route that
  shows a name has the guard.
- Quartets labels and Daily Guess Who hints are also run through it when
  they're sent.
- The pages already tidied teacher emails (index.html `tidyTeacher`, games.js
  `tidyName`). The email in the user's screenshot came from the first Quartets
  generator, whose puzzles version 4 deletes.

### 8.67 Reaction: autoclickers can't score
- Anything under 100 ms doesn't count: the page refuses it ("faster than anyone
  can react"), and `api/leaderboard.js` refuses a `react:fastest` score under
  `MIN_REACTION_MS`.
- Rapid clicking (4 presses inside 400 ms), or 6 presses at a machine-steady
  rhythm (gaps within 4 ms of each other), stops the round, wipes the run of
  five and locks the box for 3 s.
- Scripted clicks (`!e.isTrusted`) are ignored.
- Existing leaderboard scores under 100 ms aren't removed automatically; the
  moderator page can delete them.

### 8.68 Quartets hints
- 3 wrong guesses in a row highlight two people from the easiest group still
  unsolved; a 4th in a row highlights a third from that group. That's all:
  two hints per puzzle at most, and if the hinted group is solved first, the
  second hint is used up.
- `hintNames()` works the hints out from the saved guess log, so nothing new is
  stored and they survive a reload. The people are picked by the date, so
  everyone gets the same hint.
- Highlighted tiles are `.qttile.hint` (gold outline), and a message says when
  a hint unlocks.

### 8.69 Poll: results from the first vote; a loading placeholder
- `MIN_SHOW` is now 1 in `_poll.js`, so results show from the first vote. This
  was the owner's choice; the anonymity threshold of 5 is gone. The "Only N
  votes so far…" note went with it; with no votes it just says "No votes yet."
- **Loading placeholder.** While the poll loads, Home shows an empty card with
  soft shimmering bars, at the height the card had on this device last time
  (`localStorage` `msc.pollh`), so the tiles below don't jump.
  - The height is saved after each draw, after minimising, and as 0 when
    there's no card, so then nothing is held open.
  - `/mock/poll?slow=3000` slows the mock to show it.

### 8.70 Poll shows never cover the widgets below
- **Measured, not guessed:** `.preview/clipcheck.js` steps every animation
  forward by hand (8 ms at a time) and reports how far anything visible of the
  poll reaches below the top of `#hubrest`. Run it on a page opened with
  `&rafshim=1`, which the mock uses to drive frames from a timer so shows run
  in a hidden pane. It follows shard triangles through their 3D transforms and
  ignores anything inside a container that clips its contents.
- **Every Monday reveal** (first, drop, wreck, topple, explode, flip, slot),
  starting from a short card and from a tall one, and **every Friday
  celebration** were measured at desktop width, and the risky ones at 375 px
  too. Nothing reaches the widgets any more; the closest is about 9 px above
  them.
- **Fixes:**
  - When the new card is taller than the old one, the widgets slide down to
    make room before the show starts. A shorter new card still closes the gap
    afterwards.
  - Wrecking ball: the widgets are pushed down ahead of the swinging card's low
    corner, jolt on impact, stay clear through the wobble, then settle. The
    knocked-off old card now flies sideways and up instead of down over the
    widgets.
  - Explode: shards spin about their own middles and burst outwards and up,
    fading before they could come down. (They used to fall more than 1,000 px
    over the page.)
  - Flip: a deeper perspective (3000 px) and a slight shrink mid-turn
    (`scale(.84)`) keep the looming near edge inside its space.

### 8.71 Quartets v5: more name groups, rescored difficulty
- `QUARTETS_VERSION` = 5, so older puzzles are deleted and made again.
- **New name groups** (checked against a real Year 11 list; most have 5+
  people, though the prime-minister one may be thin in some years):
  - First name shared with a famous singer (Taylor, Billie, Ariana, Sia, Ed…)
  - First name shared with a Harry Potter character
  - Shares a name with an Australian prime minister (first name or surname)
  - Three-letter first names
  - Two-letter surnames
  - First name starts and ends with the same letter
  - A double letter in the first name

  The "how" text names the singer, character or PM.
- **Mostly name groups:** usually 2 timetable-type groups per puzzle, 3 about
  15% of the time, and at most one "same class" or "same teacher" group.
- **Difficulty (hardness):**
  - Easy, about 1–1.5: matching initials (was 2.5), short names, double
    letters, surnames that are everyday words, and a kind of subject (arts,
    technology, language, no maths, no science).
  - Middling, 2–2.5: one subject, Harry Potter, PM.
  - Hard, 3+: wordplay, same teacher (3.5), same class (3.75).
  - The four must total 8.5–11, the easiest at most 1.75 and the hardest at
    least 3.
- **One answer:** class and teacher groups are still exclusive, so nobody in
  another group shares that class or teacher (checked against their own
  timetable). A stricter rule (no *other* class or teacher shared by four of
  the sixteen) was tried and dropped: it removed every class and teacher group.
- **Tested:** the real name list with made-up timetables made 120/120 days,
  every one correct. Timetable groups per puzzle: 2 in 104 days, 1 in 8, 3 in 8.

### 8.72 Daily Guess Who: name hints show at most two letters and never the length
- The current hint set (`v3Hints`, used from 10 Nov) no longer has:
  - "has N letters" (first name or surname)
  - "same length / shorter / longer than"
  - the "looks like E m _ _ y" patterns
  - the final "Their name reads…"
- The strongest name hints are now "starts with **Em**", via `startOf()`: the
  first two letters, or just the first letter for a name under 3 letters. Only
  one of first name and surname gets this before the last hint (kind
  `start2`, kept apart by `fresh`).
- The last hint is "Their name starts **Em… Ch…**".
- A round with no verified timetable now has about 6 hints instead of 9. Its
  padding was the letter counts, and the alternatives (double letters,
  alphabet halves) were banned earlier.
- The frozen earlier sets (`legacyHints`, `v2Hints`, for days before 10 Nov)
  are unchanged, so those past days read as they were played.
- `hintcheck.mjs` now bans lengths, masks and more than two letters
  (13/13 pass).

### 8.73 Follow-ups to 8.71 and 8.72
- **Quartets v6:**
  - The Harry Potter group is gone.
  - The prime-minister group now covers every PM's first name and its
    everyday forms: Billy, Bill and Billie for Billy Hughes; William for
    William McMahon; Ben for Ben Chifley; Chris and Christopher for Chris
    Watson; Edmund, Alfred, George, Andrew, Joseph, Stanley, James, Earle,
    Robert, Bob, Arthur, John, Frank, Harold, Gough, Malcolm, Paul, Kevin,
    Julia, Tony, Anthony and Scott. PM surnames still count too.
  - On the real Year 11 list that matches 8 people.
- **Daily Guess Who:** the letter-count hints are back. The user only wants
  hints that give several things at once removed, like the length plus three
  letters in "E m _ _ y". So "has N letters", "same length / shorter /
  longer", "starts with Em" and the final "Their name starts Em… Ch…" are all
  allowed. Rounds without a timetable have 9 hints again (8 if a name is too
  short for a two-letter hint).

### 8.74 Quartets v7: British monarchs and first names that are places
- **"Share a first name with a British king or queen"** (`MONARCH`, hardness
  2.25): Henry, William, James, Victoria, Charlie/Charles, George, Edward,
  Elizabeth, Mary, Anne… The "how" names the monarch. It matches 8 people on
  the real Year 11 list.
- **"First names that are also places"** (`FPLACE`, hardness 1.75): Georgia,
  Victoria, Jordan, Sydney, Florence, Brooklyn, Austin… The "how" says what
  the place is. It matches 4 people on that list, so it's only used in years
  with 5 or more.
- **Considered and not added:** Wiggles names, and surnames that could be first
  names (the user's call).

### 8.75 Quartets made overnight
- The nightly cron (`api/daily-generate.js`, 14:00 UTC, which is just after
  midnight in Sydney) now also makes each year's Quartets via
  `prebuildQuartets` in `_connroute.js`, after Daily Guess Who.
- It works on two years at a time, with a 45 s budget inside
  `maxDuration: 60`. Any year it doesn't reach is made by that year's first
  player, as before. The response lists each year as `ok`, `none`, `skip` or
  `later`.
- The cron needs `CRON_SECRET` set in Vercel, as it already did.

### 8.76 Faster loads: a student cache, and one request for Home
- **`student_cache`** is a copy of the school student directory: email, first
  name, surname, year. The SQL is in SETUP.md.
  - The nightly cron refreshes it first (`refreshRosterCache`). It adds and
    updates rows and never deletes.
  - `rosterList()` in `_names.js` reads it a page of 1,000 at a time, with a
    15 min in-memory cache. If the table is missing or more than 36 h old, it
    falls back to `studentDirectory()` (the school's system).
  - It's used by `displayNames()` (every route's names), the poll's year lists
    (`yearMates`), forum's `yearOf`, and Daily Guess Who's candidate list. A
    function waking up now reads one table instead of the school's whole
    directory.
- **Home's first load is one request:** `GET /api/forum?withpoll=1` returns the
  posts and the poll payload together. The poll part is worked out alongside
  the posts; if it fails, it's null and the card stays hidden.
  - home.html starts it straight away (`firstLoad`). `loadForum` takes the posts
    the first time, and `Poll.mount({ initial })` takes the poll, measuring the
    server's clock from when the shared request was sent.
  - Later refreshes are separate, as before, and so is the signed-out view.

### 8.77 Only students who have classes; Quartets icon
- **No-classes list:** `student_cache.has_classes` marks students the directory
  lists but whose timetable comes back empty (left, or an old second account,
  e.g. william.logan3). `null` means not checked yet and counts as having
  classes. Two more columns are needed; the SQL is in SETUP.md.
- **How it fills:**
  - Every night `checkSomeClasses(10 s)` checks a batch: never-checked students
    first, then anyone not checked in 14 days.
  - It also learns from Quartets generation (every timetable it reads) and from
    Daily Guess Who's pick.
  - `markClasses()` saves results; `hasClassesIn(raw)` decides (an empty array
    means no classes; an error or odd shape means unknown).
- **Left out wherever people are picked:**
  - Quartets: people are filtered, and members need a timetable with real
    subjects.
  - Daily Guess Who: the mystery person is checked; if they have no classes,
    the next in a fixed order is used, up to 6 tries. Their name list is
    filtered too.
  - The poll's student options.
  - `?group=student` (the Guess Who games) and the student finder.
  - `QUARTETS_VERSION` is now 8.
- **Icon:** Quartets uses 🍀 (2048 has 🧩).

### 8.78 Quartets: easier-to-read hints
- **Solved and missed rows:** each person is a chip (dark text on a pale
  backing, `.qtp`). The "why" (emu, Mg, Kevin Rudd) is a small dark label
  inside the chip (`.qtp em`), instead of 70%-opacity grey text in brackets.
- **Missed groups** stay at full strength, marked by a dashed edge (they used to
  be faded to 80%).
- **Hinted tiles** get a solid gold outline and a gold dot in the corner. The
  tile's own background and text are unchanged, so it reads in every theme.
  The old version was a faint gold tint behind the text.

### 8.79 Quartets: friendlier for newcomers
- 7 mistakes allowed (`MAX_MISTAKES` = 7; the page's fallback is 7 too).
  Results bars run 0–6 plus missed.
- Hints come sooner: 2 wrong guesses in a row highlight two people from the
  easiest group still unsolved, and a 3rd in a row highlights a third. It's
  still two hints at most per puzzle.

### 8.80 Quartets: a last-chance hint; results always shown
- **Last-chance hint.** With one mistake left (after the 6th), two people from
  another group still unsolved, the easiest one not already hinted, are
  outlined in blue (`.qttile.hint2`). The message says "Last chance: the two
  people outlined in blue are in the same group."
  - `hints()` works out both kinds from the guess log and returns
    `{ gold, blue, n }`.
  - The gold hints are unchanged: two people after 2 wrong in a row, a third
    after 3 in a row.
- **No Results button.** How the year went is shown under your board once
  you've finished, and isn't shown before.

### 8.81 Loading indicators everywhere
- One loader for the whole site: `TT.loader(text, late, { sm })` in theme.js writes it, styles `.ld*` at the end of theme.css. A spinner and what's loading; after 6 s a "still loading" line (or the `late` text); after 20 s "This is taking much longer than usual… wait a little, or reload". Pure CSS timing, so it keeps going while the page is busy. `.ldinline` puts a small spinner in front of a line or button (index's subtitle and Now/Next cards, Home's "more posts", the class-list button, free periods' status line).
- Used in games.js (`LD()`, hoisted; leaderboard cards, Quartets "Loading today's puzzle…", Guess Who, admin, flashcards), poll.js history, jim.js, mahjong.js, home.html forum, calendar.html. home.html and calendar.html write the same markup statically.
- `TT.api` now gives up after 70 s (AbortController; `opts.timeout` to change) with "The server took too long to answer", and a failed fetch says "Couldn't reach the server". index.html's timetable fetch does the same, so a stall falls back to the saved copy like any other failure; its subtitle turns to "Still loading. The school's system is slow right now…" after 8 s, and Now/Next say "Loading…" instead of "Nothing scheduled" while there's nothing yet.
- Preview: `/mock/lag?ms=…&match=…` delays every /api/ answer (or those whose URL contains `match`).

### 8.82 Quartets: a puzzle every day
- Why "No Quartets for this day" showed: the search gave up after 160 draws (most rejected by the difficulty band, especially with the "skip recent categories" rule) or when its 200-timetable allowance ran out, and the route then **kept the failure** (`groups: []`), so that day stayed empty for good.
- `_conn.js` now searches tier by tier (`TIERS`): the proper band; the same band ignoring recent categories; two looser bands; any four that work together; name themes only; and name themes trusting the roster when timetables can't be read (school system down, or one timetable for everyone). Each tier keeps the fairness rules (each person fits only their own group, no overlapping groups, no fifth theme in the sixteen). `deadline` (default 40 s) bounds the timetable reading; the last tier reads nothing and always runs. `made.tier` says which tier was used (logged when > 0).
- Synthetic years: 120/120 made (119 in the proper band, 0 wrong); school API down, half the timetables failing, one timetable for everyone: 20/20 each. Only a year under ~40 people can still fail.
- `_connroute.js` never keeps a failure: it answers `{ none, retry }` and the page shows "This puzzle couldn't be made just now" with Try again. A day kept empty by the old code is remade when opened (only that empty row is replaced: `update … filter groups eq []`, falling back to its key if the filter doesn't match), is listed in the archive, and the nightly job repairs up to 3 such days per year. `QUARTETS_VERSION` is unchanged, so existing puzzles and results stay.
- Preview: `/mock/connnone?on=1` makes the mock answer `none`.

### 8.83 Quartets "from 0 people", and nothing is deleted any more
- Cause: `markClasses` **upserted** `{email, has_classes}` rows into `student_cache` before the nightly job had filled it, and `rosterList()` took any fresh rows as the whole school, so every year came out empty (Quartets made from 0 people; the poll's names and the forum's year lookups were affected too).
- `rosterList()` now uses only complete rows (name and year), needs at least 50 and a recent `updated_at`; otherwise the school directory, with any `has_classes` known merged in. `markClasses()` only **updates** existing rows (never inserts), and won't save "no classes" when most of a batch came back empty. `noClassesSet()` ignores a list covering over 30% of the school. The stray email-only rows are harmless: they're ignored, and the nightly roster refresh fills in their names.
- `ensureConn` falls back to the school directory if the roster gives under 40 people in the year.
- Nothing in Quartets deletes any more (`dropOldVersions` is gone). A day that already has a puzzle, from this version of the generator or an older one, is played as it was made, and its results are read and saved under that day's own key (`pickDay`: a real puzzle, newest version first). The archive, summary and POST all use the day's key. New days are made under the current `QUARTETS_VERSION`.
- The page never shows a button: if the puzzle isn't there (or the request fails) it asks again by itself, every 2.5 s, then 5 s, and so on up to every 30 s, with the loader showing.

### 8.85 Quartets results: how hard the day was
- Results has a folded section (`<details class="qtdiff">`) under "N played · X% solved": "Today's challenge was **hard** on average", which opens to a note and each group with 4 pips and a word (Easy / Medium / Hard / Very hard).
- With 5 or more finished in the year it's from how they went: the day from solve rate + average mistakes (`(1 - solved) + avg/7`), each group from the share who found it. With fewer, from the design (so it never points at one or two people): `summaryFor` sends `rated` (1–4) per group from `hardness()` and `design` (-1 / 0 / 1) for the day against the usual band. Only these words go out: no scores, ids or kinds. Group names show only once you've finished, as before.
- Preview: `/mock/connsum?few=1` gives a 3-player summary.

### 8.84 More Quartets name groups
- Ten new name categories in `api/_conn.js` (word lists, `nameFeatures`, `HARD`); `howFor` picks up their reasons automatically. `QUARTETS_VERSION` unchanged, so they show up on days made from now on.
  - Easy: `n:long` First names with eight or more letters (1.25), `n:ie` First names ending in -ie (1.5), `n:yend` First names ending in -y (1.5; a deliberate red herring for -ie), `n:son` Surnames ending in -son (1.5).
  - Knowledge: `n:f1` Share a name with a 2026 F1 driver (2.5). `F1_FIRST`/`F1_LAST` is the 2026 grid: update it (and the label's year) each season.
  - Wordplay, found anywhere in first + surname: `n:food` A food or drink in their name (3.5), `n:monthhid` A month (Jan, Feb…) hidden in their name (3.5; not for someone actually named a month), `n:schoolhid` A school subject hidden in their name (art, geo, maths…, 3.5), `n:trig` sin, cos, tan or log in their name (3.75), `n:backwards` A name that spells a word backwards (3.75; curated `BACKWARDS` list, e.g. Leon/noel, Reed/deer).
- Then `n:country` Initials are a country code (3), from `COUNTRY_INIT`: 34 codes that look like the country's English name (AU, NZ, JP, IT, BR...; no DE or CH). The reason shown is e.g. "JP (Japan)". With it: synthetic 120/120, wrong 0, tier 0 85; real year 120/120 in tier 0, wrong 0; names-only 60/60.
- Checked: synthetic years 120/120, wrong 0, tier 0 unchanged (88); a real year's names 120/120 all in tier 0, wrong 0; names-only fallback 60/60, wrong 0.
- Tried and left out: four-letter first names (too common, so the "no fifth theme" rule pushed synthetic tier-0 days from 88 to 70); hidden Aussie slang, Aussie animals, Gen Z slang, car brands, numbers, Greek letters; Matildas, Bluey, award, Aussie suburb and brand names (too few matches, or too fuzzy to be exact).

### 8.86 Getting people to new things: Today strip, NEW tags, What's new, Credits, a faster poll
- **Today strip** (home.html `#hubtoday`, under the tiles): Daily Guess Who and Quartets, each "Play today's" or "Solved · 🔥 n" / "Done for today". No request: games.js `markDay(game, s, {done, won, streak})` keeps `tt.day_<game>` (today's only; tt. so it follows the account). Signed in only; hidden in focus mode.
- **What's new + NEW tags**: one list, `NEWS` in theme.js (newest first; add a line to announce something). An entry with `key:'game:<id>'` puts a NEW tag on that game's card (games.js `gameCard`) and on its Today chip until you open it (`openGame` → `TT.newsSeen`) or `NEWS_DAYS` (21) pass; `tt.news_seen` remembers the day you opened each. Multiplayer games keep their Multiplayer banner. The Home Games tile gets a tag only for a new game not already in the Today strip. Footer "What's new" opens a `<dialog>` with the list; a dot shows until you've opened it since the newest entry (`tt.news_read`).
- **Credits**: the footer line is now "Not run by the school or the Department." + What's new · Credits · the /andre/ link (the "students" scramble egg went with the old line). Credits opens a frosted full-screen `<dialog>`: "Made by" in the middle, the names going round it on an ellipse, opposite each other, always the same size (26 s a turn; still with reduced motion; kept on screen on phones). The names come from `GET /api/forum?credits=1` and only for a signed-in request (`whoami`); signed out, it says to sign in. They're in api/forum.js, so they are in the repository.
- **Poll speed**: `pollGet` asks for voted / total / answers / results at once (`settle`d, unused ones dropped) instead of one after another, and logs `poll slow:` over 1.5 s; forum.js logs `home load slow:` over 2.5 s. poll.js keeps this week's card as it last came from the server (`msc.pollsnap`, this device only, per account) and draws it at once on the next visit, only while nothing can have changed (same account, over a minute before the next Friday-noon / Monday-9:30 change, no Monday or Friday show due). The server's answer then replaces it; if it's the same vote card it's kept as is (typing isn't lost) and only the numbers are taken; a vote cast on the saved copy wins over the older answer. If the request fails, the saved card stays and it asks again shortly. Voting updates the saved copy.

### 8.87 Big text, Home's header shape, livelier Credits
- **Footer**: What's new and Credits on the left, the beta link on the right. "Not run by the school or the Department." now sits at the bottom of the Credits overlay (and in its accessible label).
- **Home's header** (`.hubbar > .hubin`, a CSS grid; `.hubbar` is a size container): the greeting, one class box of a fixed height (5rem), and Settings. One row when the header is ≥ 44em wide, else two rows (greeting + Settings, then the box). em, not px: bigger Text size gets the two-row layout sooner instead of squashing. The box always has the same shape: Now and Next side by side (`.hubnow.pair`), one card, "Open your timetable", or signing in (button beside the words). Under 26em (phones with big text) Now and Next become two lines in one card, with just the times. The greeting stays on one line: `fitHello()` shrinks it to a floor, then uses the short form ("Afternoon, Demo"), then cuts it; the date line switches to "Thu 12 Nov · Week B" when the long one won't fit.
- **Tiles with big text**: `--tile-h` is in rem now (the same px at 100%), so tiles grow with the text. `.hubnav` (tiles + Today) is a container: under 19em the tiles become a two-column list (icon beside the name, whole words only), under 20em Today stacks.
- **Other pages' header** (`.pagehead`, a container): under 19em the buttons go to their own row under the title; the site name is cut with "…" rather than running under the buttons. Games' compact cards shrink a long one-word name a little (`12.5cqi`) rather than cut it.
- **Credits** moved to `credits.js`: aurora blobs drifting (CSS), a canvas sky of twinkling stars drifting up, the orbit drawn as a faint moving dashed track, each name trailing a comet in its own colour (the theme accent and one 150° round the wheel) that streams out from behind it, the names spiralling out from the middle on open, "Made by" coming in letter by letter then gently glowing, a burst of sparks from both names every few seconds, a bigger burst when you tap a name, and a few sparkles following the mouse with a slight tilt. Click anywhere else, ×, or Esc closes. Reduced motion: still. Dark mode uses additive glow.

### 8.88 Names only in Credits, /beta/, the poll note, and things for those who look
- **No names in the pages.** The creators' names exist only in `api/forum.js` (`?credits=1`, signed in). Server-only references stay (admin emails, the birthday anchor). `api/timetable.js` no longer sends `Access-Control-Allow-Origin` with the old GitHub Pages address on every response; it only echoes an allowed origin. The beta integration in games.html / hkmahjong.html is now `betaLook()`, `html.beta`, and spots the beta page by its frame (`#gmframe`) or `?beta`. **One alias remains in each file: `window.andreLook`**, because the beta page (/andre/index.html, not ours to edit) calls that name. Once it calls `betaLook()` (and loads frames with `?beta=1` or no flag), delete the two alias lines.
- **/beta/** (vercel.json): a rewrite to the beta's folder, files untouched; `/beta` → `/beta/`. Home's link goes there. The old /andre/ address still works (no redirect, to avoid any rewrite/redirect loop).
- **Poll note on the timetable** (index.html `#pollnote`, under Home): "New poll this week" while there's an open poll you haven't voted on or seen on Home; × hides it for that week (`tt.pollnote_off`, synced). Asks `/api/forum?pollpeek=1` (has / open / voted only) 1.2 s after load.
- **Credits are an easter egg**: no footer link. Tap "MSC Unofficial" at the top of Home three times within ~1.3 s (`#sitemark`, styled not to look clickable, a faint tick on each tap) → `Credits.open()` (credits.js). The disclaimer is in the overlay, and still on the sign-in screen.
- **The vault**: `/vault` → vault.html (rewrite), `noindex`, linked from nowhere. Signed in: POST `/api/forum?vault=1` records your first visit (table `vault_visit`, SQL in SETUP.md) and returns everyone in order by display name: "You're the 13th person to find this." typed out, then the list. Signed out: "This door needs a key." No table yet: "The vault is sealed for now."
- **Clues, sparse on purpose**: (1) Home, about one load in eight (was thirty), 5–14 s in, "MSC Unofficial" scrambles into "/vault" and back; (2) in Credits, after 14 s, "/vault" fades in among the stars for ~3.5 s every ~28 s, away from the names; (3) the new 404.html ("Nothing here. Not everything is where you'd expect it.") has `title="/vault"` on its "· · ·"; (4) Home's console: "· · ·  not everything is on the map" (no path).
- **Greetings** (home.html `greeting()`): just "Good morning/afternoon/evening", "Welcome" (before 5am) or "Welcome back" (7+ days since the last visit, `tt.hello_last`). The playful variants were removed at the user's request (8.111).
- Cache stamps bumped to `?v=20261112`, sw.js `ASSET_V` 20261112 and `CACHE_VERSION` v7.

### 8.89 Suggest a feature
- Home's footer: What's new · **Suggest a feature** (signed in only), opening a one-line form under it like the poll's "Suggest next week's question" (shares its `.psug` styles). Also linked from the bottom of the What's new sheet ("Something missing?").
- `POST /api/forum {action:'featuresuggest', idea}` (api/_poll.js): up to 300 characters, three a week each. Stored in `poll_suggestion` with `kind = 'feature'`, so there's no new table; the weekly question-suggestion limit and the Polls tab's suggestion list leave them out.
- The moderator page has a **Feature ideas** tab (games.js `renderIdeas`): each idea, who sent it, when, and Dismiss (`suggestdel`).
- The social/groups idea was dropped.

### 8.90 A Timetable button on Home's header
- Home's header has Timetable (`#ttbtn`, the table icon, to `./`) under Settings, as the timetable page has Home under its Settings. Wide: the two stack and the class box stretches to their height, so the edges line up. Narrow (two-row layout): side by side beside the greeting.
- `fitHello()` now re-runs from a ResizeObserver on `.hubid` (after layout), not the window's resize event, so the greeting refits correctly when the space changes either way.

### 8.91 Glass background: noise, not three circles; an icon mockup
- **Glass skin** (theme.css): the three big radial gradients read as three circles on wide screens. Now `--glass-clouds` is an SVG of four fractal-noise fields (feTurbulence, one per colour: violet, cyan, pink, deep blue), each showing only its peaks in its colour, merged and softly blurred, drawn at 480×300 and stretched over the window on a fixed `body::before` (cheap to render, smooth when scaled). `--bg-img` is now a 160px grain tile on top. Light and dark have their own versions; Zen mode hides the layer. The scratchpad generator `glassbg.py [freq-scale] [strength-scale]` rewrote both values (current: 1.15, 1.9).
- **Icon mockup** (preview only, not on the site): `.preview/iconmock.js`, turned on with `/mock/iconmock?on=1`, swaps every game and subject card's emoji (and Home's Today strip) for a Phosphor duotone icon in a colour of its own, the same style as Home's tiles. Screenshots in `.preview/mockups/`. The 25 icons were downloaded (with the owner's OK) only for this; if it's adopted they go into icons.js as `d:<name>` and `ico` in GAMES becomes an icon name.

### 8.92 Glass: bigger clouds, a fresh pattern each visit, an animated option; game icons with a switch
- **Glass clouds** are made in theme.js (`glassClouds(mode, half)`) on every page open with random seeds and frequencies, so the static look differs each visit; theme.css keeps a fixed fallback. Lower frequency than 8.91 (0.0013–0.0021 at 480×300), so each cloud is bigger than the screen and runs off its edges: no centres or outlines. Two layers, `body::before` (`--glass-a`: violet, cyan) and `body::after` (`--glass-b`: pink, deep blue), each `inset:-14%`. Alpha is capped (`GLASS_CAP`: dark .5, light .62) so however the seeds fall the base shows through and text and icons stay readable.
- **Settings → Glass → Animated background** (only shown with Glass selected; settings.js and the timetable page's own Settings): `tt.glassanim` → `html[data-glassanim="on"]`; the two layers drift, turn and swell against each other (26 s / 33 s, alternating). Off with reduced motion. Off by default (moving glass re-blurs every card each frame, which is heavier on old phones).
- **Game icons**: the 25 duotone icons are in icons.js (`d:<name>`), with `Icon.GAMES` (game/subject id → [icon, colour]) and `Icon.game(id, emoji)`, which outputs both the icon (`.gi`) and the emoji (`.ie`). Used on every game and subject card (games.js `gameCard`) and Home's Today strip. **Settings → Game icons: Icons (default) / Emoji** (`tt.gameicons` → `html[data-gameicons]`), pure CSS, so it switches instantly. "Theme colour" under Home icons also colours these.
- **Contrast**: in dark mode, and in glass dark, game icons and Home's tile icons are mixed a third of the way to white (`color-mix`), so the deep blues and violets stay visible.
- The preview's `iconmock.js` is now redundant (the real icons are in).

### 8.93 The MSCU favicon (in the theme's colours), emoji on Home's tiles, a little type per theme
- **Favicon**: from images/MSCU.png (the owner's logo). New files: `favicon-32/48/192/512.png` (rounded corners, radius 22%, so the M and U stay clear; a circle would cut them), `apple-touch-icon.png` (square, iOS rounds it), `msc-letters.png` (the letters alone, white, 128 px). Every page links favicon-32, favicon-192 and the touch icon (the old icon.png and the logo's .ai/.svg sources are untouched; the SVGs use live text in Franklin Gothic, so they aren't used). theme.js `paintFavicon()` redraws it on a canvas in the theme's `--accent` with the letters in `--accent-ink` after every look change (Chrome, Edge, Firefox; Safari keeps the fixed one). vault.html and 404.html keep the fixed blue.
- **Icon style: Emoji now covers Home's tiles too** (`data-emoji` on each tile's `.ico`; `Icon.fill` adds the emoji beside the drawn icon and CSS shows one). Focus mode's target tile has 🎯. The two settings are renamed: Home icons → **Icon colour**, Game icons → **Icon style**.
- **Type per theme**: Glass's big headings (Home's greeting, page titles, the timetable's name, the poll question) have a light band through the letters and a faint cyan/pink fringe, like glass bending light (off with High contrast). Classic's headings are rounded (`ui-rounded`, so SF Pro Rounded on Apple devices, else Nunito, now in every page's font link). The other themes already have their own type.

### 8.94 Correction to 8.93: the favicon's letters change per theme, not the site's type
- The Glass heading effect and Classic's rounded headings from 8.93 are **removed** (theme.css back as it was, Nunito out of the font links). The site's theme fonts stay as they were.
- Instead the **favicon's letters** take on each theme (theme.js `FAV_STYLE`, drawn in `paintFavicon()` on a 64 px canvas from msc-letters.png): Classic rounded (blur then a soft alpha step); Glass a sheen across the pane, a cyan/pink fringe and a band where the letters thin out; Terminal and Retro pixels (drawn at 23 px, then scaled up unsmoothed); Blueprint outlined; Brutal a hard shadow; Sci-fi a white neon glow; Notebook tilted and rounded; the rest as the logo. Preview: `.preview/favtest.html?seed=0` shows every theme's icon side by side.

### 8.95 Clouds for custom themes
- Custom theme → Advanced → Backdrop has **Clouds**: the Glass background with its own options (shown only with Clouds chosen, in settings.js and the timetable page's Settings): **Cloud colours** (four), **Cloud strength** (15–90%: the most colour that shows), **Cloud size** (0.5–2×) and **Animated**. Stored in the custom theme (`cloud1`–`cloud4`, `cloudStrength`, `cloudSize`, `cloudAnim`; defaults in `CUSTOM_DEFAULTS`). Pairs well with Frosted glass.
- theme.js now has one maker, `cloudLayers(fields, cap, thr, size)`, for Glass and custom; the random seeds and stretches (`CLOUD_RND`) are picked once per page open, so changing a colour recolours the same clouds. The layers in theme.css follow `html[data-clouds]` (off / still / move), set by `apply()` for Glass (its Animated switch, `tt.glassanim`) and for a custom theme with Clouds. The Clouds backdrop's `--bg-img` is the fine grain (light or dark to suit the background).

### 8.96 Clouds that keep dark mode dark; no edge when moving
- **Picking a good draw** (theme.js `vetClouds`): before the clouds show, the page draws the two layers small (72 px wide, as they sit on screen: 14% over each edge, cover), measures the colour in the middle (the central 60% × 66%) against the edges, and rerolls the seeds (up to ten) until the middle is clear (dark ≤ .12, light ≤ .2 average alpha), there's some colour overall (≥ .08), and the edges have more than the middle (+.05); otherwise the best of the ten. The layers start hidden (`html[data-clouds-ready="0"]`) and fade in over .9 s once it's picked. Once per page open; if the browser won't let the page read the drawing back, the first draw is kept.
- The clouds are sparser: a field shows only where its noise is above .55 (dark), .52 (light), .53 (custom), so most draws leave the page mostly its own colour with clouds round the edges.
- **Moving without showing an edge**: the drift no longer turns (a few degrees tips a layer's edge into view on a wide screen); it drifts at most 8% of the layer (inside its 14% margin) and swells.
- A centre "veil" was tried and removed (it showed as a ring).

### 8.97 Credits: plainer, and a fade on the way out
- The coloured aurora blobs behind the credits are gone (it read as romantic), the names have no coloured glow, "Made by" only brightens, and the trails and sparks are in the page's text colour (fainter). What's left: the frosted page, a few stars, the faint orbit track, the two names.
- Closing (click away, ×, or Esc via the dialog's `cancel` event) fades the overlay and its backdrop out over .38 s (`.credits.out`, then `close()`); the backdrop also fades in on open. Instant with reduced motion.

### 8.98 Credits close as they opened, backwards
- Closing (click away, ×, Esc) plays the opening in reverse over 0.9 s (credits.js `close()`, `closingAt`, `CLOSE_MS`): the names keep orbiting while they spiral back into the middle, blurring and fading (the same spiral, slow at first then quicker); the track, trails and stars fade with them; "Made by" drops its letters from the end back (`.credits.closing`, `crletterout`); the note and any message fade. The overlay and its backdrop then fade (`.out`, .38 s) and it closes (about 1 s in all). Taps and sparkles are ignored while closing. Instant with reduced motion.

### 8.99 QR codes: /q/<name>
- Every printed QR code points at `mscunofficial.com/q/<name>` (vercel.json rewrites `/q/:code` and `/q` to **q.html**), e.g. `/q/library`, `/q/canteen`; any name (a–z, 0–9, hyphen, up to 32) works and is counted on its own. q.html shows the MSCU square for a moment, notes the scan (`navigator.sendBeacon` → `POST /api/forum?scan=<name>&device=phone|tablet|computer&first=0|1&signedin=0|1`, no sign-in needed, bots skipped) and goes to the timetable (`/`). Without JavaScript it goes straight there. Later it can show something first.
- Nothing about who: the code, the time, the kind of device, whether that device had scanned one before (`msc.qrseen` in its localStorage) and whether it's signed in to the site. Table **qr_scan** (SQL in SETUP.md); without it scans still go through, uncounted.
- Moderator page → **QR scans** (`GET /api/forum?scans=1`, moderators only): each code's scans, new devices, % already signed in, % on a phone, last scan, and the last 14 days as bars.
- (8.99, later) q.html now takes its time so it doesn't look like a flash of some redirect: the MSCU square comes in, at 0.9 s it lifts a touch and "Welcome to / MSC Unofficial" fades in under it with "mscunofficial.com" quietly at the bottom, at 2.7 s it all fades and the timetable opens (about 3.1 s in all). A tap or key skips ahead; without JavaScript it moves on after 2 s.

### 8.100 Reaction: the floor is 60 ms
- `MIN_REACTION_MS` (api/leaderboard.js) and the page's `MIN_MS` (games.js BUILD.react) are now 60 ms (were 100). Only checked when a score is saved; nothing on the board is filtered when it's read. What's new has an entry (`reactfix`): times under 100 ms were culled from the leaderboard to fix a bug, and from now on anything from 60 ms counts.
- (8.100, later) The Reaction game shows a small note above the box: "Missing a time? While fixing a bug we cleared every reaction time under 100 ms, so yours may have gone with them." with a × (`.gnote` in games.css). Closing it is remembered with the account (`tt.react_cullnote`); it stops showing by itself after 19 Dec 2026.

### 8.101 Moderator page → Themes
- `GET /api/leaderboard?themes=1` (moderators only) reads just the theme keys from everyone's synced settings (`prefs`: `data->>"tt.skin"`, `tt.mode`, `tt.glassanim`, `tt.gameicons`, `tt.tileicons`, `tt.zen`, and `tt.custom`'s backdrop), not whole settings, so it's one small query. If the database won't pick keys out that way it reads the settings whole instead (same answer, slower). "Active" = settings synced in the last 30 days; never having picked a theme counts as Plain.
- The tab: each theme with its colour swatch, a bar for active people, the count and share, and the all-time count; then Dark mode, Glass animated, Emoji icons, Icons in theme colour, Custom with clouds and Transparent background as shares of the active.

### 8.102 Themes, redrawn
- **Retired:** Newsprint and Retro. Anyone still on one reads as its successor (`RETIRED` in theme.js: newsprint → Editorial, retro → Vaporwave); their stored `tt.skin` isn't rewritten. Both old looks (and the old Sci-fi, Swiss and Brutal) are custom theme codes in What's new (`themes2`), each with a Use button.
- **New:** Skeuomorphism (`skeuo`), Y2K Futurism (`y2k`), Vaporwave (`vapor`), Editorial (`editorial`), Art Deco (`deco`), Maximalism (`maximal`). Art Nouveau was skipped: it depends on hand-drawn ornament that doesn't translate into a UI kit; Art Deco instead.
- **Renamed and redrawn:** Sci-fi → Cyberpunk (id stays `scifi`), Brutal → Neo Brutalism (`brutal`). Swiss, Notebook, Terminal and Blueprint were strengthened. **Plain, Classic and Glass are untouched.**
- **Terminal vs Blueprint:** Blueprint keeps its colours and type (it's popular) and gains drawing-sheet details (registration marks, a dimension line on section headings, "SCALE 1:1"). Terminal became a text-mode program: double-line frames, `[ bracketed ]` buttons that go inverse, a blinking cursor, glow. Blueprint stays dark-only, so nobody's look flipped to white.
- Each theme's look is in theme.css (structure, not only colours: headers, tiles, buttons, section headings, the timetable's cards). Shared selectors used: headers `.topbar/.hubbar/.pagehead` (skipped in Display → Header: Separated), tiles `.qtile/.tday/.gamecard/.tile/.game`, section headings `.sechd/.cathd`. Backgrounds: Y2K draws its chrome blobs on `body::before` (an SVG); Vaporwave uses `body::before` (grid floor) and `body::after` (sun); both hidden in Transparent background.
- **Fonts** a theme alone uses load only when it's picked: `SKINS[].font` → `skinFont()` adds a Google Fonts link (Michroma + Sora, VT323, Instrument Serif + Jost, Inter Tight, Big Shoulders Display + Josefin Sans, Bricolage Grotesque, Barlow + Barlow Condensed).
- **Icons follow the theme:** `SKINS[].ic` (tile = a colour each, accent = theme colour) and `.is` (icons / emoji). Plain colourful icons, Classic emoji, Glass theme colour; the rest as fits. Display → Icon colour / Icon style override them for every theme (`tt.iconcolour`, `tt.iconstyle`: auto | …). The old switches (`tt.tileicons`, `tt.gameicons`) count as an override only where someone had picked the non-default (accent / emoji), so nobody's choice was lost. A custom theme has its own icon choice (`custom.iconColour/iconStyle`).
- **Settings:** every theme shows (no More/Fewer). Icon colour/style moved from Settings to Display. Custom gained Icons and a **Theme code** row: Copy code / Enter a code. `TT.themeCode(custom)` → `MSC-…` (base64url: version, six colours, sizes, font by its index in `CUSTOM_FONTS` (**only ever add fonts at the end**), switches, cloud colours if Clouds, check byte); `TT.parseThemeCode`, `TT.useThemeCode` (sets the custom theme, keeping the replaced one in `tt.custom_prev`, offered back in Custom until used). Custom themes can't copy a built-in theme: the built-ins' structure isn't a custom option.
- Favicon styles for the new themes (`FAV_STYLE`: gloss, glitch). Moderator → Themes counts the new icon keys and names retired themes. Asset version 20261114.

### 8.103 Themes, rebuilt (supersedes the theme parts of 8.102)
8.102's first pass was judged skin-deep. Nine themes were rebuilt around what each style is for, with moving backgrounds, page transitions, the old looks kept, drawn thumbnails and a favicon each. Plain, Classic and Glass are untouched.

**Where things live**
- `theme.css`: base tokens, Plain, Glass, Classic, shared rules only. Every other theme has its own stylesheet, `/skins/<id>.css`, loaded by theme.js (`SKINS[].css`): written into the page while it is loading (so it is there before first paint), fetched when a theme is picked in Settings (the theme goes on once the file lands; Settings warms them all as it opens, `TT.warmSkins`). `ASSET_V` in theme.js is the version on those files and must match the pages' `?v=`; `theme.js` itself is now linked with `?v=` too.
- `skins/skeuo.css`, `skins/deco.css`, `skins/paper.css` were **built** (procedural SVG textures and drawings) from templates and scripts in the session scratchpad (`skeuo_tpl.css` + `tex.py`, `deco_tpl.css` + `deco.py`, `paper_tpl.css` + `paper.py`). Edit the built files by hand from now on. The other skins are plain files.
- `/skins/legacy.css`: **the originals**, each theme exactly as production had it, as real skins: `o-paper`, `o-swiss`, `o-brutal`, `o-scifi`, `o-terminal`, `o-blueprint`, `newsprint`, `retro` (`SKINS[].legacy`). Not in the picker; under Settings → Custom → Originals (`TT.origBox`). Not to be restyled. (8.102's `RETIRED` mapping and the What's new theme codes are gone; theme codes remain for sharing custom themes.)
- `fx.js` (loaded by theme.js on every page): the canvas background manager and all page transitions. `/fx/<skin>.js`: a theme's background scene, loaded only for that theme (`maximal`, `y2k`: WebGL fragment shaders; `vapor`, `scifi`: 2D canvas). No libraries.
- `html[data-pg]` (which page), `html[data-fx]` (on/off). **Animation** switch: Settings, right under Appearance (`tt.fx`; off with Reduce motion or when the device asks for less motion). Off: no transitions, backgrounds draw one still frame. Decorative CSS animation is only ever under `html[data-fx="on"]`. Display's old "Animations" is now labelled "Timetable animations".
- Power: frames stop while the tab is hidden and while a game is open (`TTBackOn`); 30 a second on battery or a phone; a slow device gets a smaller drawing (`BG.q`); WebGL asks for the low-power GPU; Vaporwave draws at about a third of the screen's pixels.

**Transitions** (fx.js `TR`): a click on an internal link plays `TR[skin].out`, notes it in `sessionStorage tt.nav`, navigates; theme.js sees the note before first paint (class `fx-in`, loads fx.js at once), `TR[skin].cover` puts the same cover up, `TR[skin].in` plays the way in. Everything has timer fallbacks, so nothing sticks (also cleared on `pageshow` from the page cache). Maximalism: bands of type naming the page ahead; Skeuomorphism: a metal shutter; Y2K: a chrome ripple; Vaporwave: tracking loss, static, tune-in; Art Deco: a fan; Swiss: squares on the grid; Cyberpunk: panels shift behind angles, interference, "LINK PAGE"; Notebook: a fresh sheet; Terminal: clear and redraw; Editorial and the rest: a short fade.

**The themes**
- **Maximalism**: a magazine over printed cloth. A shader per page (`fx/maximal.js` `PAGE`): home = rows of enormous MSCUNOFFICIAL type on rippling fabric (alternate directions, the pointer presses it down, visible weave); timetable = warped grid; calendar/finder = rings of type and rays; free = cut-out shapes; games/mahjong = a wall of flipping tiles; revision/resources = stripes. On top everything is square: cream sheets stacked on colour, wide headlines, flat colour blocks, a spine and page number on wide screens.
- **Cyberpunk** (`scifi`): equipment panel. Status strip `.cy-hud` with real readouts (time, online, battery, window), left rail, ruler, angled tabs, cut corners with **L-shaped calibration marks in the corners** (the user asked for these instead of tick rows), dot-matrix numerals, a turning wireframe structure, dither blocks, scan line, pointer crosshair. Interference only on a press (`.cy-hit`), a page change, and the title about once a minute.
- **Skeuomorphism**: a desk. Materials are SVG turbulence + lighting: maple/walnut desk, felt for games, cork board for free periods, brushed-aluminium unit with an LCD, leather planner for the timetable, legal-pad forum, clipboard poll, playing-card games, brass plates. Aqua controls: gel buttons that depress, sliding switches, grooved sliders, segmented controls, blue scrollbars, sheet dialogs with a red close button.
- **Y2K Futurism**: liquid chrome scene (blobs, spheres, ribbon, wire grid; a drop follows the pointer), chrome bars, black glass displays, lime primary with vermilion beside it, iridescent icon bubbles.
- **Vaporwave**: a drive toward a striped sun past palms and columns on worn tape (VHS readout, tracking band), bevelled windows with gradient title bars and the page's name in Japanese.
- **Editorial**: masthead, one very large serif headline, hanging page number, Home's pages as a table of contents, poll as a pull quote, timetable as a listing. No motion.
- **Swiss**: a visible twelve-column grid; Home in three label columns + nine content columns; lower case; index squares closed by a red block; black block = now, red bar = today.
- **Art Deco**: scalloped wall, sunburst, fan crest over every bar, stepped-corner frames and stepped-cut buttons, strict symmetry (a header button in each top corner). Home's icons sit in **diamonds** (the user preferred these to arches).
- **Notebook**: paper fibres, creases, punched holes, margin doodles on wide screens, torn-and-taped header, paperclipped poll, dog-eared cards, hover star and hand-drawn underlines, "today!" in red pen.
- Neo Brutalism, Terminal, Blueprint: as 8.102 (their originals are in Originals too).

**Also**: the picker's swatches are drawn miniatures of each theme (`THUMBS` in theme.js); each theme paints its own favicon (`FAV`, `FAV_STYLE`); What's new entry `themes2` rewritten; moderator Themes labels originals; offline shell caches `theme.js` and `fx.js` by version (`CACHE_VERSION` v8).

**Not checked here**: smoothness. The preview pane was hidden for most of the work, which pauses frames, so states and layouts were checked but frame rate on a real school laptop was not. If a background is heavy there, lower `maxPx` / `dpr` in that scene's file.

### 8.104 Themes, third pass (restraint)
Feedback on 8.103: Maximalism loved (left alone, apart from a two-line greeting on phones); most others had too much going on. What changed:
- **Plain, Classic, custom themes, the originals**: change page instantly again (`TR` in fx.js has no entry for them).
- **Cyberpunk**: rewritten as a few bold flat blocks (lime title block, grey Next block, panels turn lime under the pointer), one status strip (page, time, connection), no barcode. A different wireframe study per page (`fx/scifi.js` `PAGE`: structure, tunnel, globe, blocks, radar, ridges). A press only changes colour (`.cy-hit` is filter-only): the old one moved the element and lost clicks.
- **Y2K**: calm white/ice shader, no rainbow film, chrome kept to two corners; the page change is a CSS capsule wipe (`.yk-wipe`).
- **Vaporwave**: a scene per page (`fx/vapor.js`: drive with banded sun and 3D mesh hills, checker floor, sunrise, planets, clouds); no scanlines, tape or pointer effects.
- **Editorial**: one rule at the head of a page, hairlines only inside lists, no boxes on header buttons, more white space.
- **Notebook**: refined scrapbook. Margin doodles, punched holes, creases, hover star, "today!" and "where to?" are gone; tape, torn edge, highlighter, sticky notes, paperclip and hand underlines stay. Still built by `paper.py` from `paper_tpl.css` in the scratchpad.
- **Blueprint, Neo Brutalism, Terminal**: rewritten to the standard of the rest (see each file's header). Blueprint: title block with sheet number, hatching for now/hover, plotted in left to right. Neo Brutalism: flat blocks, hard shadows, pink swipe behind titles, blocks stamped in. Terminal: directory listing for Home, `./games`, frame legends, a status line along the bottom (CSS only, hidden on phones and over games), printed in from the top.
- **Skeuomorphism**: the shutter has a door handle rather than a slot; Free periods is a pinned sheet on the cork board.
- **Glass**: cloud seeds and phase are kept for the session (`sessionStorage tt.cloudrnd`), so the background does not jump between pages.
- **Settings**: Theme code sits under Animation; Originals is its own box at the top of the Custom panel. One-time notice (`themesNotice` in theme.js, `tt.themes2_note`) tells returning visitors where the originals are, with "Keep the original" when their theme was rebuilt.
- **A trap**: `--bg-img` is used as `background-image`, so it cannot carry a position or size. A sized pattern needs `background-size` on `body, .gate` (see blueprint.css, brutal.css). Maximalism's and Cyberpunk's fallback patterns still have the invalid form and so do not show; left that way on purpose (no flash before the canvas draws).
- On phones a tall font could be clipped in Home's Next card (fixed 5rem height); Notebook, Vaporwave and Neo Brutalism let that card grow.

**Checked** with headless Chrome screenshots (script `shot.mjs` in the scratchpad; the preview pane was hidden): every theme's Home at phone width, the reworked themes on Home / Timetable / Games, the arrival frames of each new transition, Settings, the notice. Regression scripts all pass. **Not checked**: frame rate on a school laptop.

### 8.105 Themes, fourth pass (motion sickness, Vaporwave again, Settings)
Feedback on 8.104 (deployed as `20261114`). Asset version is now `20261115`, `CACHE_VERSION` v9.
- **Vaporwave** (`fx/vapor.js`, rewritten; drawn at full resolution now, `maxPx` 2.1e6). The road, banded sun and skyline are on the **timetable** (`drive`; the hills are a mesh with each face lit from the sun). Home is `ruins` (marble columns in still water under a moon, with reflections). Calendar/notes `pyramids`; free/revision `stairs` (floating steps to a lit doorway above cloud); resources/mahjong `solids` (cube, cone, ball over a quieter chequered floor); games/finder `planets` unchanged (the one the user singled out as done well: bold solid things with light on them, kept to the sides of the page, is the standard for the rest). **Page change**: no more block of static. `TR.vapor` in fx.js puts an SVG filter (`#vp-tear`: `feImage` band map → `feDisplacementMap`, then red split from green/blue) on `.wrap` by inline style, so the page's own pixels tear and split, stepping worse on the way out and settling on the way in; scanlines, a tracking bar and a PLAY mark over it. Chromium and Firefox only (`VP_SVG`); elsewhere a CSS jitter (`.vp-jit`).
- **Skeuomorphism**: the metal shutter is gone. Things on the desk lift and fade, the next page's are set down in turn (`skup` / `skdown` on `.wrap > *`, or on `.wrap` itself for one-sheet pages). `TR.skeuo` is the plain `fade`. Edit `skeuo_tpl.css` + `tex.py` and rebuild, as before.
- **Maximalism**: the shader clock runs at 0.42 on Home, 0.38 on the timetable, 0.78 elsewhere (`pace`), and the pointer's dent is 0.38 of what it was: the user felt sick at full speed. The Home greeting may take two lines (three at most) instead of cutting the name off.
- **Cyberpunk**: no pointer lean except Home's structure (the timetable's tunnel made the user queasy). The barcode is back, once a page: foot of the rail on wide screens, corner of the page's name on narrow ones (`--cy-code`).
- **Editorial Home**: no Next panel (`.hubnow` hidden on Home), more space, and the poll's results set as a listing (winner in large italic, thin underline bars, no boxes or trophy).
- **Notebook**: hovering a card swipes its name with highlighter (was a scribbled underline).
- **Y2K**: the Now/Next card is ice-white glass in light mode, black only in dark. Page change: the old page fades, then one wave of chrome crosses the new one (`.yk-wave`, with `body` clipped to the wave's middle, same trick as Blueprint).
- **Swiss timetable**: its own grid. `--tcol` (58px, 86px in full view) for the times, then `--sw-n` columns (10; 4 on a phone), two to a day; the stripes behind the page, the header (a CSS grid on the same tracks), the week switch and the day columns all use it. Column gap is `--g` (10px under 1100px wide). Lesson names clamp to two lines; `.s` needs `flex:none` or short lessons lose their name.
- **Settings**: the Appearance heading folds the theme grid (`TT.skinFold`, `tt.skinsfold`); folded, it names the theme. **Originals** is its own box directly under Animation for every theme (`TT.origBox`; "Back to …" returns to `tt.skin_prev`). **Theme code** is inside the Custom panel only. No theme tile is pressed while an original is on. Wording elsewhere now says Settings → Originals.
- Headless screenshots: `shot.mjs` in the session scratchpad (blocks `/api/prefs`, which otherwise overrides the theme under test; `frames` / `jf` capture a transition mid-way).

### 8.106 Flicker fixes (asset version `20261115b`, `CACHE_VERSION` v10)
- **Settings sync was reloading pages.** `syncPull` (theme.js) reloaded whenever the server's `updated_at` differed from `tt.syncedat`. A change made just before leaving a page is pushed on `pagehide` with `keepalive`, and that page never reads the reply, so the stamp is lost and the next page saw a "new" stamp and reloaded; a reloading page writes keys of its own (Home writes `tt.poll_view` every load), so quick clicking could reload a page three or four times. Now it compares values (`canon()`: key order ignored, since jsonb doesn't keep it), skips keys the page has already written (`touched`), only writes and reloads for keys that really differ, and never reloads twice for one stamp in a tab (`sessionStorage tt.pullreload`).
- **Backgrounds dropped out between pages.** The canvas was only mounted at DOMContentLoaded, so a page arriving by a transition was first painted with the stylesheet's still picture and the scene popped back. For Y2K and Vaporwave (whose ways in show the background), fx.js now writes the scene script into the page as it loads and mounts the canvas before the first paint (`writeScene`, `EARLY`, `mountBg(true)`). Other themes keep the late mount (their covers are opaque) and the canvas fades in (`.fx-bg.fx-late`).
- **Y2K page change**: the wave is now a slanted (9°), curved body of chrome drawn once as an SVG (`ykWave` in fx.js: bands follow its front, its back fades out), put up under the cover before the page shows, moved by transform only and faded at the end; the page is clipped to a slanted line inside its solid part (`ykreveal`, `--yk-w`, `--yk-s` in y2k.css).
- Flicker checks: `flick.mjs` / `fdiff.py` in the session scratchpad record a page change as a run of screenshots and print the frame-to-frame difference; `diag.mjs` walks the site with a saved login and logs every load and reload. Run them with `MSYS_NO_PATHCONV=1` under Git Bash, or a path like `/games.html` gets rewritten.

### 8.107 Multiplayer rebuilt around a lobby; Settings tidied (asset version `20261115c`, `CACHE_VERSION` v11)
**Settings** (both dialogs: settings.js and index.html's own): Appearance folds by default once a theme has been picked (`TT.skinFold`); Dark mode and Animation are two switches in one row (`TT.lookRow`; the footer's Dark mode button is gone); Original themes is one row that opens (`TT.origBox`); signed in, Login is one line ("Signed in as … · Change · Sign out", fields only while changing); shorter hints. Theme codes only in the Custom panel.
**Y2K page change** uses a cross-document view transition where the browser has them (`CSSViewTransitionRule`; Chromium): theme.js writes `@view-transition{navigation:auto}` while Y2K and Animation are on (`vtOptIn`), the page being left stays on screen, and on the next one the wave (`.yk-wave.vt`, `view-transition-name:yk-wave`) and a slanted wipe of `::view-transition-new(root)` run over it (fx.js `pagereveal`, y2k.css). Elsewhere it falls back to fade-then-wave.
**Maximalism**: Home tiles' numbers in the top-right corner (they overlapped names). **Backgrounds keep moving while a game is open** (20 fps instead of stopping; fx.js `quiet`).
**Multiplayer** (`mp.js`, new; loaded by games.html after games.js and uses its globals):
- A lobby is a Firebase room `rooms/lb-<code>` (rooms.js, same database and rules as Mahjong's rooms; public lobbies announce in `rooms/lb-public`). The host's presence holds the lobby state (`ls`: game, every game's settings, the round in play, kicked ids, public). Rounds: the host writes `ls.r = {id, g, players, seed, at, o}`; every member's page mounts `BUILD[g](box, { lobby:S })` as player or watcher; the round's messages are prefixed `r.<id>.` (`scoped()`); `S.back()` returns everyone to the lobby. Host leaves → the longest-standing member takes over (the round ends). Leaving the hub keeps you in (a corner tab); reloading or coming back to the games page in the same tab rejoins (`sessionStorage mp.lobby`).
- Chat (`chat` events, 650 ms throttle, 200 chars, the same word filter as Mahjong's chat, now `MPF.censor`), quick lines that change with the moment, reactions; the host sends the last 40 lines to anyone who joins (`hist`). During a round the chat folds to a button with a count and new lines pop up beside it.
- Games (`LGAMES`): **Tetris** (host settings: first to N, board size, gravity and ramp, garbage multiplier/cap/messiness, targeting, T-spins and back-to-back; tetr.io attack table; aim by clicking a board or Even/Knockouts/Attackers/Random; knocked-out players and watchers get the other boards large; live boards at ~4 Hz only while someone is watching), **Snake** (arena: size, speed, fruit, walls, power-ups speed/ghost/shield/golden fruit, starting length, obstacles, first to N; host-authoritative, clients blend the last two steps), **Sketch** (new: write → draw → guess chains, host-timed steps, drawings sent as ~20–40 KB WebP, reveal at the end), **Chess** (the first two play peer to peer with the server's rules and clocks, the rest watch; no sign-in needed). Hong Kong Mahjong keeps its own rooms and is listed under Multiplayer.
- games.js: a Multiplayer section (`mp`, `mp-tetris`, `mp-snake`, `mp-relay`, `mp-chess`, `hkmj`); Tetris lost its Versus tab (`BUILD.tetris(host, {lobby})` plays it); Snake rewritten (`SNK` renderer: interpolated, rounded, eyes; solo settings, only Classic counts for the leaderboard; `snakeArena`); the old `mpLobby` is gone. icons.js: a pawn for chess; icons for the multiplayer cards.
- Testing: `/mock/rooms?on=1` on the preview server swaps in `.preview/rooms-mock.js` (BroadcastChannel between tabs, now with `lobby()`); `mpt.mjs` in the session scratchpad drives several headless tabs (scenarios tetris, snake, sketch, chess).
- Not checked against the real database: if making a lobby fails on the live site, check the Firebase rules allow `rooms/lb-*` (the rules aren't in the repo).

### 8.108 Snake modes and looks; Trails and Territory in the lobby (asset version `20261115d`, `CACHE_VERSION` v12)
- Solo Snake has two tabs. **Leaderboard** always plays the default rules (Classic, Normal speed that ramps, Medium 16×16, one fruit, wrap) and is the only thing that calls `recordStat('snake')`. **Custom** (`tt.snakecfg`, now with `tab` and `mode`) is never ranked; per-settings bests stay in `tt.snakebest` (key `mode.sp.sz.fr.ed`; old keys without a mode are simply ignored).
- Custom modes: Classic; **Bun** (a turn waits until you've gone two cells since the last one; drawn as a bun band under the snake); **Statues** (each fruit leaves a stone copy of up to 6 tail cells that blocks and crumbles over 70 steps); **Holey** (a piece laid on a step that's a multiple of three is a hole you can pass through; `s.n` counts steps so holes stay put; drawn with a dash pattern sized for the line caps); **Rubble** (each fruit drops a permanent rock); **Runaway** (fruit within 2 cells may hop away).
- Look (`tt.snakelook`, both tabs, cosmetic only): fruit (apple, grape, orange, cherry, banana, strawberry, watermelon, lemon, mixed; all drawn on the canvas), colour (theme, 9 colours, rainbow), pattern (plain, stripes, spots, fade), shape (round, blocky, slim), eyes (round, sleepy, sunglasses). In lobby games your own snake wears your pattern/shape/eyes on your screen and fruit is drawn as your choice; colours stay the lobby's.
- Any arrow now starts a solo game (before, pressing the way the snake already faced did nothing).
- Lobby Snake (`mp.js LGAMES.snake`) has a **Mode**: Classic, **Trails** (no fruit or power-ups, everyone grows every step, the ones that are out stay as walls; host sends the first 3 cells + length per step and whole bodies every 10 steps or on `sreq`), **Territory** (`snakeTerritory`: 5×5 starting land; off your land you draw a line, back on it you take the line and everything it encloses; crossing any line knocks its owner out; head to head, whoever is on their own land survives; edges and losing all land knock you out; most land at the time limit or last one left wins; host sends changed cells per step and an RLE of the whole board every 30 steps or on `treq`). Options carry a 5th entry listing the modes they apply to; `modeSets` resets size (24/40/40) and edges when the mode changes. New sizes: Giant 56; new option: Time limit (territory).
- Cells are now 3 base-36 characters on boards over 36×36 (the old 2-character encoding broke on the 40 board). The board also fits the window height.
- `window.__SNDBG`, if a test script sets it, receives the Territory state each step; nothing sets it on the site.
- Tested with `mpt.mjs trails`, `territory`, `terr1` against the fake rooms (identical boards across three tabs); not against the real database.

### 8.109 Impostor; pause, votes, nerfs, hand-over; free numbers; no word filter (asset version `20261115e`, `CACHE_VERSION` v13)
- **Impostor** (`mp.js BUILD.impostor`, 3–10 players, `mp-impostor` card, self-drawn `d:mask` icon): a secret picker chooses a word (3 suggestions from `WORDS` or typed), a secret impostor isn't told it, everyone gives clues in turn (`rounds` × players), then votes. Most votes on the impostor (no tie) = caught. Secrets: each page makes an ECDH P-256 key pair and sends the public half ('pk'); the host's page deals roles ('deal') and the word ('word') sealed per player with AES-GCM, padded to 192 bytes; the picker sends the word to the host the same way ('wd'). Only the host's page holds everything. 'pkreq' re-sends anything missed.
- **Pause** (host button in the round bar, or a vote): `ls.pz = {rid, on, at, tot}`. `S.paused()`, `S.clock()` (lobby time minus time paused) and `S.pauseFn(on)`. Every lobby game's timers now run on `S.clock()`: Tetris countdown/next round, Snake/Territory countdown, Territory time limit, Sketch steps, Chess clocks (paused: the side to move shows what it had), Impostor phases. A card covers the game while paused.
- **Leaving mid-round** no longer knocks anyone out: Snake/Trails/Territory snakes keep going straight; Chess clocks run on (no auto-resign); Tetris boards are run by the host's page (`vsGhost`: pieces fall at the round's gravity and lock, garbage still lands, top-out sends 'out' with `as`), also when someone goes back to the lobby ('lft'). The host gets a note offering to pause.
- **Votes** ('vote'/'ballot' in the lobby room, 30 s, more than half of the lobby, 10 s between calls by one person): remove someone, make someone host, pause/resume, nerf. Every page counts; the host's page applies. The host can do all of it directly (Make host, Nerf/Un-nerf, Remove; People menu in the round bar).
- **Hand-over**: `ls.hand = id` (ends the round); the named member takes `h:1`, the old host steps down when it sees that; two-hosts resolution prefers the named one.
- **Nerfs**: `ls.nerf = {id: 1..3}`, persists in the lobby. Tetris: one piece per 500/800/1200 ms at most (hard drop waits, soft drop = gravity). Snake/Trails/Territory: misses one step in 4/3/2. Not applied to Chess, Sketch, Impostor.
- **Numbers**: `LGAMES.*.num = {key: [min, max, step, unit]}` turns those settings into number boxes with the old values as suggestions (datalist); limits are only what the game can run (Tetris 4–40 × 8–60, Snake boards 8–200, fruit 0–500, length 1–100, times in seconds, etc.). The games' own clamps were widened to match.
- **No word filter**: removed from the lobby chat, names, Sketch and Hong Kong Mahjong's chat (`censor()` there now passes text through). Control characters and lengths are still trimmed.
- Tested with `mpt.mjs impostor`, `pause` (number entry, nerf vote, host pause, vote to resume, leaver note and board) plus the earlier scenarios, against the fake rooms.

### 8.110 Quartets repeats less; Maximalism tiles; Tetris Save visible again (asset version `20261115i`, `CACHE_VERSION` v17)
- **Quartets** (`QUARTETS_VERSION` unchanged at 8, so no stored puzzle is touched; only new days are picked differently):
  - `_connroute.js` reads the last 60 days of `conn_puzzle` (read only) into `avoid` (category → days ago) and `usedBy` (category → email → days ago).
  - `TIERS` now start: (0) nothing used in the last `AVOID_DAYS` = 10 days and no category with fewer than 4 people it hasn't used in `PEOPLE_DAYS` = 60 days; (1) the 10 days only; (2) 5 days; then the old tiers. Within a category, the people it used least lately are picked first; among candidate puzzles, each group that reuses 3+ recent people costs 2.5 points.
  - A simulated year on the real Year 11 name list (made-up timetables; the list was only in the scratchpad and deleted afterwards): categories back within a week 338 → 1, median gap 11 → 15 days, the exact same four in a category within 60 days 148 → 86. On the synthetic year: 403 → 181, 10 → 13, 55 → 50. Every day still made a puzzle.
- **Maximalism**: the games page's collage tiles turn about 2.5× less often (13–30 s each, from 5–13) and a little more gently.
- **Tetris**: Save (Zen, Survival) and Undo/Redo (Practice) were invisible since site.css's `.btn[hidden]{display:none}`; they're now shown by clearing `hidden`. Saving and resuming had kept working.
- **Mahjong frame**: Maximalism's spine and page number and Cyberpunk's rail and barcode no longer draw inside `hkmahjong.html` (`data-pg="hkmahjong"`). The 快/練 card tiles have their own ink colour. Home's `/vault` scramble: 1 load in 8.
- **Vaporwave**: the road's near hill rows fade out instead of popping; the sun's gaps rise.

## 8.111 Plainer greetings (asset version `20261116a`, `CACHE_VERSION` v18)

The home greeting is now only "Good morning", "Good afternoon", "Good evening", "Welcome" (midnight to 5am, and when signed out) or "Welcome back" after a week away. "Still up", "Early start", "New week", "Nearly the weekend", "Happy Saturday", "Good to see you" and the short "Morning"/"Afternoon"/"Evening" are gone.

## 8.112 Mahjong club: score calculator; the graph zooms (asset version `20261116b`, `CACHE_VERSION` v19)

**Score calculator** (mahjong.js `calcHTML`/`calcPay`/`wireCalc`, a collapsible box under "Record a game"):
- Winner, "Won by" (self-drawn or someone's discard), faan, then Half spicy / Full spicy, "Discarder pays all" / "Everyone pays a share", and a Unit multiplier (free number, suggestions 1–16). The last three are kept on the device (`localStorage` `mj.calc`).
- The tables and payments are the HK game's (`HALF_SPICY`, `FULL_SPICY`, `win()` in hkmahjong.html): self-drawn, everyone else at the table pays half; discard, either the discarder pays all, or half from the discarder and a quarter from the others. Over 13 faan counts as 13. Losers are rounded; the winner gets exactly what they pay, so a game always adds to 0.
- "At the table" chips pick who pays for a self-draw or a shared payment (all players by default when there are 4 or fewer; the winner and the discarder are always in).
- "Count the faan" is an optional checklist using the HK game's own faan values (dragon pungs counted separately from Small/Great Dragons, as in the game; a limit hand counts alone; 1 is added for self-drawn).
- "Fill in the game below" only fills the Record a game boxes; nothing is saved until Save game. After a save the winner and checklist reset.

**Graph** (`graph`/`drawGraph`/`wireGraph`): scroll wheel or pinch zooms around the pointer, dragging moves along, double-click / Show all / Esc / 0 shows everything, + and − buttons and keys, arrow keys move. The points scale fits the games in view. Hover (or tap on touch) shows that game's points and change for everyone. Dots appear once 24 or fewer games are in view. The wheel only zooms out until everything is shown, then the page scrolls as normal. The SVG is drawn at the page's own width now (it was a 640-wide picture scaled up or down, which made the text tiny on phones).

Preview: `/mock/mj?n=60` adds 60 made-up games to the mock Mahjong sheet (`n=0` to go back).

## 8.113 Studio, a macOS-style theme (asset version `20261117a`, `CACHE_VERSION` v20)

Everything here shows only while **Studio** (`tt.skin = 'studio'`) is on; other themes draw as before.
- **Look** (`skins/studio.css`, decisions at the top of the file): warm cream page, content on single grouped surfaces split by hairlines (Home's pages, games, forum, Now/Next) instead of grids of cards; violet accent for actions, selection, today and focus; peach for today's things; lavender for the poll. SF Pro Display/Text, SF Mono only for times and codes. No coloured bars down the side of anything (lessons, Resources' library card, revision answer marks, quotes, Mahjong notes): state is a tint.
- **Timetable** (index.html, the block after `const $`): `studioRender(ctx)` draws the beta's (/beta/, andre/index.html) layout from the page's own data. Header: Term · Week · dates (`#stterm`, `TERMS` copied from the beta), the user search in the middle (`.idglass`), buttons right. Day headings "Mon 16 Nov" between round arrows; no time column, the time is on each block; touching breaks and free periods merge ("Recess · Free"). A lesson opens in place with the beta's spring, room fly-in and FLIP glide; the class list is tinted in the lesson's colour. Week changes have no animation in Studio. **No scrolling, by layout not measurement**: on the Studio timetable `.wrap` is a window-high flex column; `#grid` takes the height that is left (`grid-template-rows:auto minmax(0,1fr)`), and every block is placed in percentages of its day column (`top:calc(P% + 4px)`), so the day always fits, at any zoom or window shape, with no JS sizing. `fit()` (rerun by a ResizeObserver on `#grid`) only does what needs real sizes: `--bw` (each block's width in px; container units placed the room badge wrongly in some browsers, clipping it), one-line breaks (`.gap.sm`), `.tight` / `.sm` lessons, and `.up`. The body's height is set by `fitHeight()`: Accessibility → Zoom is `body{zoom}`, and Firefox/Zen zooms a percentage height while Chromium doesn't (110% zoom put the last period off-screen in Zen), so it sets the body to the window height, measures `.wrap`, and corrects once (on render, resize and `tt:look`). The page is pinned to the top (`html,body{overflow:hidden}`, a scroll listener, `history.scrollRestoration='manual'`). The gap under the day equals the page's top padding (20px, 14px on phones). The lesson on now has the beta's veil and line (`--p`); Now card keeps its bar. Studio is second in the picker, shown as "Studio - Beta". Backdrop: a fixed peach→mauve wash in light, deep plum in dark; Transparent background clears it. Lessons in the lower half of a day open upwards (`.blk.up`, card anchored at its bottom), so an opened card stays inside the window. Shown in Settings as "Studio - Beta". The page is pinned to the top (a scroll listener resets it, `history.scrollRestoration='manual'`): a restored or focus-nudged scroll had hidden the last lesson. The gap under the day equals `.wrap`'s top padding. Light mode's page is plain white, dark mode plain `#1c1820` (no washes). Break bars stack name over time only when 72px+ tall. Lesson lines never shrink (`flex-shrink:0`), so a squeezed lesson overflows and `fit()` drops the teacher. **User search (Studio)**: the beta's bar (38px, filled, a glass, sized to its text via canvas measuring in `sizeWhoami`, violet ring on focus); suggestions span the whole bar, show the year, say "Searching…" / "No students match" / "needs your school login" (`suggest.js` gained `waiting` and `{hint}` rows, used only when Studio is on); a name with a space hides the domain, and leaving the box mid-name puts the current person back. `suggest.js` is now linked with `?v=` on the timetable page. **Pages under the timetable (Studio)**: the page scrolls again; the first screen is exactly the timetable (`fitHeight()` now sizes `.wrap`, not the body, with the same zoom correction), and below it `#sthome` (index.html) holds the beta's tiles for Calendar, Free periods, Revision, Resources, Games, Student finder and Mahjong club, linking straight to each page, on the day columns' grid (5 across, 4 under 1100px, 2 on phones). The timetable's Home button scrolls to them; on every other page theme.js `homeLinks()` points the Home button and the "MSC Unofficial" link at the timetable (`./`) while Studio is on, and back to home.html otherwise. No heading over the tiles (the beta's "MSC Unofficial" was left out on request). **No Home page in Studio**: theme.js `studioAway()` sends home.html to the timetable (`location.replace('./')`) on load and on `tt:look` (picking Studio there), except a moderator's poll preview (`?pollpreview=`). On the sign-in card "Look around first" closes the card and shows the tiles; the timetable's "New poll this week" note is hidden (the poll is only on Home). Forum and Poll tiles too (9 tiles): they open `home.html?show=forum` / `?show=poll`, which Studio lets through (`studioAway()` sets `html[data-show]`) and studio.css trims Home to just that section, titled "Forum" / "Poll" ("No poll is open right now." when poll.js leaves it hidden). **Mahjong club in Studio** (mahjong.js `studioHTML`, only while Studio is on): the beta's two columns: Standings as bars (fill by the beta's asinh `spread` scale, rank, name, points, a +/− box; Enter saves) with Save/Undo, Add a player and the score calculator under them; Over time: the award cards in one row, then a tall graph (same zoom/drag as before, the beta's spread scale and start ± powers-of-2 labels, no key). The History list is gone in Studio: hovering a game shows its date, who won or paid what, their new totals and place changes, and who leads (`gameTip`). When the order changes after a save, the bars slide to their new places (`reorder`, FLIP; nothing else animates; off with reduced motion). On a computer the sheet is one window high (mahjong.js `fitPage`, zoom-corrected like the timetable): Standings (bars share the column's height, max 60px), the graph taking the rest, and the awards in a column of their own (their text wraps instead of being cut). No score calculator in Studio (user's call). **Every menu page fits one window in Studio (computer widths)**: the header is one small line ("MSC Unofficial · Games", like the term line) with only Home and Settings (the Timetable button is hidden: both go to the same place; Forum/Poll's header button becomes Home). theme.js `studioFit()` adds `html.stfit` and sizes `.wrap` (zoom-corrected) on Calendar, Free periods, Resources, Student finder and Forum/Poll; games.js `fitGames()` does Games and Revision (and lets go while a game is open, so games scroll as before); mahjong.js `fitPage()` Mahjong. The page never scrolls; a long list scrolls inside its panel. Layouts: Calendar = month filling the height + side cards; Free = week + group/people panels; Finder = results in columns; Resources = subjects as coloured tiles; Revision = coloured subject tiles + the Year 12 study tools in a column; Forum = posts scrolling under the box; **Games** = three columns (Play with your year / Multiplayer / Arcade), tiles in each game's colour (`Icon.GAMES`), each game with a leaderboard listing every place inside its tile (`TILE_BOARDS`, `fetchBoardsFull`; Tetris shows Sprint, Survival and Zen); the bottom Leaderboards section is a header "Leaderboards" button (`#stlbbtn`) opening the full sheet. Games, second pass: wide tiles (Play with your year one column, the board beside the name; Multiplayer and Arcade two across, the board under the name), each board the top three plus your own place when lower (Tetris: each board's leader); no Leaderboards button (the sheet still opens from inside each game). Studio's tile colour (`--c`, `data-g`) and boards are only added while Studio is on, and games.js redraws the cards on a theme change (`lookSkin`), so other themes never see them. Settings' theme thumbnails have a fixed strip shape in Studio (a report of round, squashed thumbnails in Zen couldn't be reproduced). Games tiles, third pass: Plain's proportions (32px icon, 1.125rem name; without a board, icon top-left and name at the foot; with one, the board fills the tile). Asset version `20261118h`, `CACHE_VERSION` v41

### 8.116 Studio: smoother lessons opening, wider (asset `20261118n`, `CACHE_VERSION` v47)
- The Apple theme is out of the picker (`HIDDEN_SKINS` in theme.js; its files stay, a saved choice reads as Plain). Hiding a skin removes it from `SKINS`, so per-skin lines like `SKINS.find(...).border` must guard with `|| {}` (an unguarded one threw and stopped theme.js on every page).
- Opening a lesson: the details used `max-height: 0 → 900px`, which reaches the real ~110px almost at once, so the card snapped to full height (a lesson low in the day, which grows upwards, jumped its top edge, room number and time ~50px in one frame). Now `.open .blk-detail` is `max-height:none` and onClick animates the card's own height (`h0 → h1`, the width's spring, 550ms); `glide` measures each line relative to the card, so lines ride the card as it grows either way. Filmed with Playwright before/after: largest move per frame went from 55px to under 14px.
- Width: `--st-wide: max(1400px, 16:9 of the window height)` for the timetable, its tiles and Mahjong; day columns are `1fr` (were capped at 320px).

### 8.115 Apple theme (`skins/apple.css`, id `apple`, "Apple - Beta"; asset `20261118m`, `CACHE_VERSION` v46)
Written from scratch to look like a Mac app made by Apple (skills `.agents/skills/apple`, `apple-design`). Nothing in apple.css comes from Studio.
- **Window:** theme.js `appleShell()` adds `html.apshell` and a fixed translucent sidebar `#apside` on every page (computers only): the pages (`APNAV`, colours match the timetable's icons), Settings at the foot (clicks the page's own Settings button), and on the timetable `#apnow` (Now and Next). Each page's header becomes just its large title.
- **Timetable:** its own renderer in index.html (the "Apple theme" block after Studio's; `window.appleRender`, asked before `studioRender`). Toolbar in `#stterm` ("Week 6A", term and dates, ‹ Today ›), the search beside it. The week is Calendar-style: hour ruler, hairlines, lessons placed by real time (`.apev`), red now-line on today. A lesson opens a popover (`.appop`) beside it; clicking another lesson moves it from where it is (interruptible), Escape or a click outside closes. The class list reuses Studio's roster code through `ttRosterHtml` / `ttToggleRoster`. Under the week, `#sthome` is drawn as app icons.
- `studioOn()` is Studio only again; `studioLike()` (Studio or Apple) gates the shared behaviour: fitting `.wrap` to the window, the tiles below, no week animation, the search hints. theme.js (`studioHome`, `studioFit`), games.js and mahjong.js still treat both alike, so the menu pages fit one window in Apple too; apple.css lays them out its own way (Games as three shelves, Mahjong with the graph as the hero, Calendar month + side column, Revision subjects + study column).
- Width: the window (sidebar included) is capped at 16:9 of its height (`--ap-max`).
- Studio's expanding lessons (shared JS, both themes before the split): `onClick` clears a pending `closingTimer` on reopen; `flyRoom` starts from the badge's current transform; `glide` cancels running glides after measuring.
- Checked in the preview at 1440×900 (temporary `api/timetable` / `api/gamestate` files, removed): timetable light/dark, popover and rapid clicks, app icons, Games, Mahjong, Calendar, Free periods, Resources, Revision, Forum; Studio still draws and opens lessons. Not checked: phones, Finder with results, Poll, switching themes without a reload.

### 8.114 No more ghost lobbies (all themes)
A public lobby stayed listed when its host's browser never disconnected cleanly (a phone asleep, a dropped connection): Firebase's onDisconnect only removes a peer on a clean disconnect. rooms.js now re-writes each open room's own peer node every 30 s (`BEAT`), and anyone not heard from for 150 s (`STALE`, server time) is left out of `peers()` / `onPeers` (re-checked every beat, so a ghost drops off without any change in the room). Public lobbies, their members and Mahjong-style rooms all benefit. games.js loads `rooms.js?v=20261118h`. What's new entry `ghostlobbies`. Caution: a tab still running the old rooms.js (open since before the deploy) doesn't beat, so after 2½ minutes newer clients treat it as gone until it reloads. (a cached studio.css with the old 70px page padding was the likely cause of the live scroll). `weekOff` counts calendar weeks so the dates follow the arrows. Phones: the day strip, then that day's blocks under its date.
- **Display → Now and Next** (`tt.nownext`, all themes, default on): off hides the timetable's pair and Home's Next card (not Home's sign-in prompt); `html[data-nownext]` from theme.js.
- Libraries: `pick-ui-library` was run. Base UI, cmdk, Sonner and Vaul are React components; this site has no React or build step, so none were added.
- Checked in the preview (fake `/api/timetable`): timetable light/dark at 1440 and 375, opening a lesson and its class list, the Now and Next switch, Plain unchanged; Home and Games light/dark; Home filmed with Stageshow's `film.mjs`. Not checked: Calendar, Free periods, Finder, Revision, Resources, Notes and Mahjong in v2; the timetable with real class lists.

## 8.114 Credits removed; an open About on Home (asset version `20261117j`, `CACHE_VERSION` v29)

Supersedes the Credits parts of 8.86–8.88, 8.97 and 8.98.
- **Gone:** the Credits overlay (`credits.js` deleted, its `<dialog>` and the `.credits`/`.cr*` styles), the three-taps-on-"MSC Unofficial" trigger and its tick, and the names route in `api/forum.js` (`GET ?credits=1`) plus its mock. The creators' names are now in no page and no API response. Still in the repo but never deployed (`.vercelignore`): `index2.html`, `*.md`, `backup/`, `.preview/`. Server code still has the admin and birthday-anchor emails (`api/_supabase.js`, `api/_birthdays.js`); they are never sent to a page.
- **About** (Home's footer, between What's new and Suggest a feature; `#aboutdlg`, the same box as What's new): what the site is (free, unofficial, not the school or the Department, no ads, nothing sold); how it was made (nearly all by AI, Claude through Claude Code, from short plain-English requests, little written or checked by hand, "vibe coded"); why there are no names (little human work); what that means (mistakes possible, check official sources for anything that matters); AI while you use it (none: nothing is sent to an AI). **If a feature ever calls an AI at run time, update that last paragraph.**
- Vault clues: clue (2), "/vault" among the Credits stars, went with Credits. Left: the Home scramble (one load in eight), 404.html's title, and the console line.

## 8.115 Security and privacy pass (asset version `20261117k`, `CACHE_VERSION` v30)

A full review of the server routes, the browser code and what gets deployed. What was wrong, what changed, and what is still open. Tests: `authtest.mjs` (21 sign-in checks against a pretend school API, run against the old code too: it failed 12 of them), a headless run of every page and theme with the live headers switched on (nothing blocked), and the six older regression checks (all pass).

**Fixed on the server (`api/`)**
- **Any password worked while a token was cached** (`timetable.js` `getToken`). The token cache was keyed by address only and a hit skipped the password, so `X-School-Email: someone` with any password signed in as them for as long as their token was cached. The owner's token is nearly always cached, so this also gave moderator powers. Now a hit must carry the same password: the entry keeps an HMAC of it (key made fresh per server instance; the password itself is never kept) compared in constant time.
- **No sign-in was needed for other people's data.** Without a login the server used its own (`SCHOOL_EMAIL`) for anyone's timetable and profile, any class list and the whole student and teacher directory, with the answers cached publicly. Now: class lists, directories, the finder and free periods always need the caller's own school login; a timetable without a login is only given for an address listed in `ALLOWED_EMAILS` (**unset now means nobody**, it used to mean everybody). Nothing on the site or the beta used the open mode (both show a sign-in first).
- **Wrong passwords** are remembered for a minute per address (the same wrong one isn't sent to the school again: a stale saved password is sent by every request a page makes) and counted: 8 per address+network, 20 per address, 60 per network in 10 minutes, then `429`. In memory per instance, so a brake, not a guarantee.
- `?diag=1` is moderators only (it named the school's server to anyone).
- `scrub()` drops private-looking fields (date of birth, phone, address, guardians, password, token…) from class lists, directories and profiles passed on from the school, in case it ever sends them. Names, addresses of the email kind and groups are untouched.
- **Calendar:** the iCal reader checks the address (https, Google's calendar host, an `/calendar/ical/` path, no port or user), follows redirects by hand checking each, and limits time and size; the older `import` action used a plain `fetch` that followed redirects anywhere and now uses the same reader. `?ical=1` still needs no sign-in (the beta calls it without one) but only answers this site's own pages and is rate limited.
- **Subject events** need a sign-in to read as well as write (they carry what students wrote and who last changed them).
- `_limit.js` (new, private): `limited()` in-memory rate limits on forum posts and reactions, deck publishing, subject events, Google import, QR scans and Jim presses; `crossSite()` so the routes that need no sign-in (iCal, QR scan, Jim) refuse requests a browser says came from another site; `safeEqual()` for the cron secret.
- Daily Guess Who hints are text with `<b>` only: any other tag in a subject, teacher or classmate name is neutralised (server and page).

**Fixed in the browser**
- **Public lobby list (`mp.js`)**: a lobby's `max` came from another player's computer and was put into the page as HTML. Anyone could write a presence to the public room with markup in it and run code in the browser of everyone who opened Multiplayer (which could read the saved school password). It is a number now. `rooms.js` also makes every presence a plain object (a `null` one used to break the list for everyone).
- **Hong Kong Mahjong online (`hkmahjong.html`)**: a client drew whatever the host sent, and several fields weren't escaped. Everything a client receives now goes through `tame()` first: in every string the characters that can start a tag or end an attribute are swapped for look-alikes, except text made only of the tile alphabet (hands are sent that way, and it can't carry anything that runs) and the replay list `hx` (read one character at a time). Checked against 1,580 states of a real bot game: identical apart from straight apostrophes becoming curly.
- Guess Who hints and Free periods escape the school's strings; a `?pollpreview=` link only plays for moderators (it used to play for anyone, with a question and line taken from the link over the real results).

**Headers (`vercel.json` `headers`)**: a content-security policy (scripts only from the site, the three Firebase SDK addresses at their exact version and the regional database host; connections only to the site and the database; images, media and fonts from the site and Google Fonts; no plugins, no framing by other sites, forms only to the site), plus `nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, `Cross-Origin-Opener-Policy` and a `Permissions-Policy` turning off camera, microphone, location and the like. `pyworker.js` has its own (Pyodide needs `eval`; a worker can't reach the page or its storage). **Adding anything from a new outside host (a font host, a CDN, an image host) now needs that host added to the policy**, or the browser will block it. The local preview (`.preview/mock.mjs`) sends the same headers, so it shows up there first.

**Not deployed any more (`.vercelignore`)**: `.agents`, `.claude`, `skills-lock.json`, and `images/*.ai` (the two Illustrator files carry the name of the computer account that made them in their metadata; no page uses them).

**Checked and fine**: no secrets in the repo or its history; `npm audit` clean; the service worker never caches `/api`; the forum, polls, decks, calendar, leaderboards and moderator page escape everything they show; moderator actions are all checked on the server; the Firebase database refuses reads of its root and of the room list.

**Still open (decisions for the owner, not code I could safely change)**
1. **The school password is kept in the browser** (`tt.creds` in `localStorage`) and sent with every request. Any script that runs on the site can read it; the policy above makes that much harder to exploit and to send anywhere, but can't rule it out because the site's own code is inline. The real fix is a sign-in that swaps the password for an encrypted, `HttpOnly` cookie the page can't read. It wasn't done because the beta (`/andre/`, not ours to edit) reads `tt.creds.password` itself and would be signed out.
2. **Row-level security** is off on the older Supabase tables. Nothing reads them except the server's key, but turning it on (SQL in SETUP.md, "Security checklist") closes the door if the project's public key ever gets out. It changes no data and nothing the site does.
3. **The repository**: if it is public, everything in it is public whatever `.vercelignore` says: these notes, the moderators' addresses in `api/_supabase.js` and `api/_birthdays.js`, `index2.html`, the `.ai` files and their history.
4. **Firebase scripts** come from Google's CDN with two fallbacks (jsDelivr, unpkg), pinned to one version by the policy but not checked by hash. Keeping a copy of the two files on the site would remove the outside dependency (needs the files downloaded).
5. **Rooms trust the players in them**: a message says who sent it, and the sender writes that. Someone in a room can pretend to be its host and spoil a game (not run code). The database rules aren't in the repo, so they couldn't be reviewed.
6. The rate limits are per server instance. A determined flood wants a shared store (a small Supabase table) or Vercel's firewall.

## 8.116 Three photo themes: Frutiger Aero (Frutiger Evil in dark mode), Gen X Soft Club, Coquette (asset version `20261117l`, `CACHE_VERSION` v31)

The themes leaned blue and black; these three use **real stock photographs** (Gen Z spots AI imagery at once, so none is generated). Code draws only what looks right in code (bubbles, gloss, lace, pearls, frames). Photos: 37 from Wikimedia Commons (CC0, public domain, CC BY, CC BY-SA), cropped/recoloured/combined; credited in Home → About → Photo credits (required by the BY licences; BY-SA edits are shared under the same licence). Files: `images/th/*.webp`, each page background 1600×1000 plus a `-s` 900px version for phones (`@media (max-width:700px)`), sprites without `-s`. Built by `img/build.py` in the session scratchpad from `img/full/` (originals, `credits.json`); search/fetch scripts `commons.py`, `fetch.py` (Commons only serves thumbnails at standard widths: 960, 1280, 1920…).
- **Frutiger Aero** (`aero`, `skins/aero.css`, `fx/aero.js`): glossy frosted glass over nature photos, gel buttons (aqua; green for the primary), glossy app-tile icons. Photo per page via `--ae-ph`: hill (home, and the sky of it on the timetable under a white veil), coral (games), leaf (calendar, notes), reef (free, revision), drop (resources, finder), fish (mahjong). `fx/aero.js` is a transparent 2D canvas over the photo: bubbles positioned purely from the clock (continuous across pages; still frame with Animation off), mostly at the sides; slowest on Home and the timetable. Fonts: Segoe UI where present, else Hind.
- **Frutiger Evil** = Aero in dark mode (an easter egg; the What's new entry doesn't name it). Settings calls the theme "Frutiger Evil" while dark (`SKINS[].darkName`, `TT.skinName`; settings.js re-renders the grid on `tt:look`). Same layout, black-red glass, hot gradient headings; backgrounds `evil-*.webp` are the Aero photos folded into reds plus a deliberately cheap collage on Home (blood moon, half-sunk earth, burning monitor, skull, red water). The canvas adds red sinking bubbles, bats with a red outer glow and fish skeletons, all kept in the margins either side of the page (behind the glass on phones).
- **Gen X Soft Club** (`softclub`, `skins/softclub.css`): researched as the quiet, cold side of 1997–2004 (CARI's "urbane/gentrified image of club culture", chill-out sleeves, transit spaces, long-exposure crowds, terrestrial futurism; not Y2K). Washed-out cyan/teal photos of platforms, walkways, escalators, a glass lobby, the Barcelona Pavilion; a second, bluer view of the same photo in a hairline frame drifting very slowly (`body::after`, 90 s); a faint column of data text on the left (SVG in `--sc-data`); Lexend Giga lower case over Arimo; square hairline panels; Now/Next is the one deep-blue block; numbered Home tiles; page change slides away like a train (`TR.softclub` + `.fx-out`/`.fx-enter`). Dark mode multiplies the same photo to a cold night teal.
- **Coquette** (`coquette`, `skins/coquette.css`): cream paper header with a lace hem (`--cq-lacemask`, SVG mask) and a real satin bow photo tied at the hem (`cq-bow.webp`), pearl strings after section names and under today, Playfair Display italic headings, Pinyon Script site name, DM Sans for everything else, raspberry accent, soft-focus photos veiled in cream (peony, tulle, cherries, rose, pointe shoes, pearls, ribbons). Dark mode: wine, with the photos multiplied down.
- What's new: `themes3`. Favicons: `FAV.aero` (red in dark), `FAV.softclub`, `FAV.coquette`. Thumbnails in `THUMBS`.
- Checked with headless screenshots: every page type in light and dark for each theme, phone width Home, Settings names. Not checked: frame rate on a school laptop (the canvas is 30 fps, a few drawImage calls a frame; backdrop blur is on panels, not on timetable lessons).

## 8.117 The photo themes, second pass (asset version `20261117m`, `CACHE_VERSION` v32)

Feedback on 8.116: Coquette's photos were "a bit too tryhard"; Aero's pages were mostly washed-out nature stock photos without Aero's optimism (technology meets nature); Evil's Home was the best part but its other pages were just recolours, and its bats and fish moved too much; Soft Club felt like lightly recoloured photos. **Quality over quantity**: a few composed backgrounds, not one per page.
- **Coquette**: no photographs. Cream paper with the faintest blush in two corners (wine in dark mode). Bow, lace hem and pearls stay; the bow now hangs off the left end of the hem. Playfair gets lining figures (`font-feature-settings:"lnum"`; its default "1" read as "i").
- **Frutiger Aero**: one composed world, `images/th/aero-world.webp` (`img/build_aero.py` in the scratchpad): a cumulus sky, the rolling hill, a glossy wavy water line with real tropical fish (keyed off white, grey and blue grounds) over coral, the Earth in a bubble top right, a monitor on the grass showing the same sky, a big bubble with fish in it, a sun and soft flare. Same layout as Evil's Home on purpose (earth ↔ blood moon, clean monitor ↔ burning one, clear water ↔ red). The timetable gets `aero-calm` (sky and hill only) under a white veil. Section headings have a white halo so they read over the scene.
- **Frutiger Evil**: its Home scene (`evil-hill`) on every page, `evil-sky` behind the timetable; the recoloured photos are gone. Bats and fish skeletons hardly move now (a few pixels, very slowly, no flapping, fixed facing); the bubbles are the motion.
- **Gen X Soft Club**: five backgrounds instead of nine (`img/build_sc.py`): Home `sc-home` (the platform with a second and third view framed on the right and a block of dots, baked in), timetable `sc-calm` (the moving walkway), games and Mahjong club `sc-green` (the escalators, green like a club flyer), free/revision/notes `sc-lounge` (the pavilion), calendar/finder/resources `sc-crowd` (the long-exposure concourse). The grade is a blue/cyan/green gradient map with a little real colour kept, haze, strong bloom on the lights, horizontal motion blur and the fine screen of an LCD. Header and buttons are translucent plastic and brushed metal; the Now block glows. The drifting framed pane (`body::after`) shows on the other pages, not Home (baked in) or the timetable.
- **A bug this found**: games.css styles every `canvas` like a game board (background, border, `height:auto`), which put a pale sheet over Aero's see-through bubble canvas on Games and Mahjong club. `.fx-bg` in theme.css now resets those.
- Photo credits (Home → About) regenerated for the 28 photographs still in use (`credits_html.py`).

## 8.118 Aero and Evil simplified; page changes for Aero and Soft Club (asset version `20261117n`, `CACHE_VERSION` v33)

Feedback on 8.117: Soft Club liked; the Aero and Evil scenes were "a mess, no coherent composition or focus" (logic like coral inside a bubble and fish kept in bubbles; real Frutiger Aero is simple building blocks placed freely).
- **Scenes rebuilt** (`img/build_aero2.py` in the scratchpad, helpers in `build_aero.py`): bright cumulus sky with the sun top left, the lush hill, one glossy wavy waterline across the bottom (the ripple photo squashed into perspective and coloured tropical aqua), the Earth in a glass globe resting on the water at the right, a monitor on the left with its foot in the water (screen: the same water), a sergeant major leaping over the line (cut out by hand: a traced outline, `FISH_OUTLINE`), a betta and a cardinal in the water, one small fish in the sky, a few clean bubbles. **Evil** is the same frame gone wrong: red storm sky, the hill dead, red water, the blood moon in a red glass globe (round mask from the disc's area), the monitor on fire, a fish skeleton where the fish leaps, a skull in the water, red bubbles, dark corners. Evil's canvas no longer adds fish skeletons; two bats at most. `over(..., glow=)` pads the sprite so a glow no longer stops at a square.
- **Page changes**: **Aero** (`TR.aero`, `aeRise`): a rush of the background's own bubbles (`FX.aeBubble`, red in Evil) rises up the screen across the change, seeded from the nav note so both pages draw the same ones; the page fades under it; nothing covers the screen. `EARLY` includes `aero` so the bubble sprite exists when the next page draws. **Soft Club** (`TR.softclub`, `scStart`): an SVG filter on `.wrap` (horizontal Gaussian blur, a displacement map of horizontal bands from `vpMap`, red split from green/blue) with the page sliding sideways: smears out to the left, the next page smears in from the right and settles (≈0.3 s + 0.4 s). Chromium/Firefox only (`html.sc-svg`); elsewhere the old CSS slide (`softclub.css`).
- **games.css** gives every `canvas` a background and border; the transition layers' canvases (`.fx-layer canvas`) now reset that too (as `.fx-bg` did in 8.117).
- Credits regenerated (26 photographs).

## 8.119 Coquette and Frutiger Aero held back for now (asset version `20261118a`, `CACHE_VERSION` v34)
- Not finished, so hidden for a push. `HIDDEN_SKINS = ['coquette', 'aero']` in theme.js filters them out of `SKINS`, so they leave the picker (both Settings dialogs), `SKIN_IDS` and the CSS prefetch; a saved `tt.skin` of either reads as Plain (`readState`, and settings.js now checks `SKIN_IDS` too) without being overwritten, so anyone who had one gets it back when it returns. **To bring one back, take its id out of `HIDDEN_SKINS`** (and add a What's new entry for it).
- Their files stay as they are (`skins/aero.css`, `skins/coquette.css`, `fx/aero.js`, `TR.aero`/`TR.coquette` in fx.js, thumbnails and favicons in theme.js, `images/th/aero-*`, `evil-*`, `cq-bow`).
- What's new `themes3` now announces Gen X Soft Club only. The About's photo note no longer names themes ("Some of the themes use real photographs…"); the credit list still has all 26, since the held-back images are still deployed.

## 8.120 Frutiger Aero and Evil as the archetypal pictures; walls of bubbles and fire (asset version `20261119a`, `CACHE_VERSION` v47)
- Users asked for the two archetypal pictures themselves (the monitor in the sea with a butterflyfish bursting out of the screen, the glass globe with the world map, gulls, a clear splash along the waterline; and the Frutiger Evil meme: brown sky, bats, a pink globe, red water, a burning black screen, a fish skeleton, a skull). The originals weren't copied (one is an artist's own work); the layout is recreated from free-licensed photographs.
- **fx/aero.js** now puts the whole picture together in the browser from cut-outs (`images/th/ar-*.webp`, built by the scratchpad's `img/build_ar.py`: threadfin butterflyfish traced by hand and keyed, gulls and a starfish keyed, two water-drop crown photos turned into the clear splash (white light with alpha), the LCD monitor turned a little with a perspective warp and its screen filled with water (Evil: black), sand, Evil's sky/water/fire/skull). `layout(w, h)` gives a landscape arrangement and its own one for a tall screen (aspect < .9), so it fits any screen. Still layers (sky, sea, splash, monitor, fish, sand) are drawn once into two offscreen canvases (`back`, `front`) and copied each frame; per frame only: the globe (`Globe(D)`: `ar-map.webp`, land white, projected onto a tilted sphere into an ImageData, one turn per 160 s), the gulls/bats drifting a few px, the lower fish bobbing, Evil's flame flickering over the screen (`screen` blend), the composition's bubbles bobbing and a few rising (Evil: sinking). The timetable gets a light veil over the picture. Pictures arriving bump `gen`, which redraws the still layers (and a still frame with Animation off).
- The stylesheet's still (`ar-still*.webp`, a frame of the scene; `-p` tall ones for `max-aspect-ratio:4/5`) shows before the scene draws or without it. The old `aero-world`, `aero-calm`, `evil-hill`, `evil-sky` pictures are gone, and the timetable-only scene with them.
- **Page change** (`TR.aero` in fx.js, `aeWall`): asked for by name, so it is the one theme whose change covers the screen, briefly: a wall twice the screen tall rises from the bottom (out 0 → .5, cover at .5, in .5 → 1 eased), its middle opaque. Aero: a blue gradient with ~90–260 bubbles (`FX.aeBubble`, now defined in fx.js so the cover can draw them before fx/aero.js loads), each rising a little faster or slower. Evil: a fire photograph across the middle, tongues of flame along the top edge (`ar-flames`), sparks, on a red/orange gradient core (so the cover is solid even before the photographs arrive); its canvas is drawn at 0.6 scale. The fire photographs are light-on-black turned into colour with alpha (`lit()` in build_ar.py) so they lie over an empty canvas.
- Aero's timetable times, day names and week label have a white halo (Evil: dark).
- Credits regenerated (29 photographs; new: the butterflyfish, gulls, water drops, splash, sand, starfish, NASA's land/ocean map, the flames, the fire).

## 8.121 Gen X Soft Club, second UI pass (asset version `20261119a`)
- Feedback: poor contrast in places, transitions lag slightly, headings should be bolder and part of the composition, the images don't fit other screen sizes, the UI felt like a website on top of backdrops; keep the data column and the dots and squares.
- **Type**: Archivo at its widest (font-stretch 125%, loaded with Soft Club's fonts) for page names and the greeting (800, capitals) and section names (700, capitals, with a hairline running out); Lexend Giga stays for Home's tile names; Arimo for reading. The site's name (`.sitename`, `.eyebrow`) sits on a bar of signal blue in italic expanded capitals, like the strip across a sleeve.
- **Set into the picture** (laid out by CSS, not baked, so they fit any screen): `html::after` is the page's name, huge and expanded, overlay-blended into the photograph with a ghost of itself above (on a phone it stands on its side down the right edge); `html::before` is the block of dots and squares (an SVG in `--sc-dots`); `body::after` the framed second view (now on Home too); the data column stays on `body::before`. `sc-home.webp` no longer has frames or dots baked in. Each photograph has a tall crop (`sc-*-p.webp`, `max-aspect-ratio:4/5`) besides the landscape and its 900px copy.
- **UI**: the header has a hairline frame set 6px off it; the inner pages' sheet has a bar of signal blue along its top edge and a frame 8px off; rooms on the timetable are numbered like platforms (a dark plate tinted with the subject's colour); today's day name is a solid chip; times, day names and the week label are dark with a soft halo; break bars are frosted.
- **Page change**: the smear is lighter (the blur is less than half, four displacement maps are made once and reused), the next page's photograph is fetched while the page leaves, the way in waits up to 200 ms for its own photograph to be decoded, and every Soft Club photograph is fetched quietly 1.5 s after a page settles (`SC_PH`, `scPic`, `scReady` in fx.js).

## 8.122 Coquette redesigned (asset version `20261119a`)
- Feedback: "pinkwashed version of the default". One idea: a love letter on good stationery, laid on Marie Antoinette wallpaper, with what matters tied in satin ribbon. **Walls** (`--cq-wall`, `body::before`, a soft edge shade in `body::after`): blush/cream stripes on Home, Swiss dots on the timetable, a trellis with a pearl at each crossing on the inner pages, pink gingham on Games and Mahjong. Dark mode is a claret velvet boudoir: the same patterns tone on tone, antique-gold hairlines (`--cq-rule`, `--cq-edge`), blush text. **Paper**: Home, the timetable and Games open on a cream letter with an inner rule (`--cq-frame`), the lace hem, and the bow photo (`cq-bow.webp`) pinned at the top-left corner. Calendar, Free, Finder, Resources, Notes, Mahjong and Revision are one sheet (`.wrap`) with a centred letterhead, a satin band across the sheet (`--cq-band`) and the bow tied at its middle. **Ribbon**: the main button and the chosen tab are satin (`--cq-satin`) with notched ends (`--cq-notch`, clip-path; focus shows as an inner ring); NEW pills and poll result bars are ribbon too; each timetable class has a bookmark ribbon in its subject colour (`.lesson::after`), the current class wears the bow. **Pearls** (`--cq-pearl`): after section names, either side of break names, under today, as the progress bar, the round icon buttons (`--cq-pearlbtn`), a ring round Home's tile icons (`--cq-cameo`). **Type**: page titles in Pinyon Script, section names in Playfair italic, Playfair spaced capitals for the site name, DM Sans for everything else. Motion: only the page-change fade with an 8px lift. theme.js: new `THUMBS.coquette` and `FAV.coquette` (pearl ring). Built from the scratchpad's `cq/gen/`. No new photos.

## 8.123 Study tracker; Revision reshuffled into Study and Practice (asset version `20261119a`)
- `tracker.js` (revision page only, after study.js; in sw.js's SHELL) adds a study tracker: tasks per subject (your own timetable's, from the cached copy and remembered in the data; otherwise the year's revision subjects; or added by hand), one timer site-wide on a task or a whole subject, an optional typed target (25/45/60 as suggestions), totals per subject for today and this week. Data is one synced key, `tt.study` = `{v, at, n:{id:name}, y:[timetable names], k:[{i,s,x,d?,m?,t?}], r:{s,i?,a,e,m?,z?}, l:{yyyymmdd:{id:secs}}}`, written only on actions, never per tick; time comes from the start stamp, so it survives reloads and closed tabs. A target stops the timer exactly at the target (counted even if the page was closed): the card shows "N minutes done", the title says "Time's up", `say()` announces it and `SFX.win()` plays if sound is on. No target: it stops at 4 h. Pruned to 21 days of log, done tasks for 14 days, at most 200 tasks (the prefs blob limit is 100 KB in total). Not created until first used. Expanded subjects are device-only (`msc.trkopen`). The Revision tab re-reads `/api/prefs` when it becomes visible again (signed in, at most every 20 s) and takes a newer `tt.study` (by `at`), because syncPull only runs on page load.
- The page is now two `.gsec` sections: **Study** (`Study.area({hsc})` in study.js: tracker plus a side column of countdown, focus and plan; countdown and plan only for Year 12, tracker and focus for everyone; "Go to practice" jumps down) and **Practice** (`.rvyear` holds the heading and `.rvpills`, then the grid). Studio/Apple still place `.rvyear`/`.gamegrid`/`.rvstudy` by name; the section headings are hidden under `html.stfit`. While a quiz is open and a timer runs, `#trkmini` floats beside Back. The running card offers "Lock the games until it ends" (Focus mode for the rest of the target). Icons `play`, `pause`, `plus`, `stop` were added to icons.js.
- What's new: `study` and `themes4` (Frutiger Aero and Coquette back in the picker; `HIDDEN_SKINS` in theme.js is empty again).
- calendar.html's colour swatch rule is scoped to `.swatches .sw`: it was squashing Settings' theme thumbnails into 26px circles on the Calendar page.

## 8.124 Frutiger Aero's monitor redone (asset version `20261119b`, `CACHE_VERSION` v48)
- Feedback: the stand faced the wrong way and the picture on the screen didn't follow the monitor's shape. Cause: the LCD photograph faces a little right, and the screen alone had been bent to face left; the screen was also found by a brightness test that took in the bezel, so the picture was pasted as an upright rectangle.
- `ar-mon.webp` / `ar-mon-e.webp` are now built by the scratchpad's `img/build_mon.py`: the whole photograph is flipped (screen and stand face left together, towards the fish), the screen's four corners are traced by hand and the picture is warped into them with the recess's shadow and a glass sheen in the same perspective, the buttons (now bottom left) are cloned away and a power light put bottom right (blue; Evil red), and the matt grey plastic is glossy black with a cool cast (the neck stays silver).
- fx/aero.js `drawFront`: the monitor is drawn through its own canvas so that below the waterline it takes the water's colour (Evil: red), the surface's bright line crosses it, and a strip of the splash is drawn again in front of it, so it stands in the sea rather than in front of it. Phones: the monitor is larger (`h:520*s`), the fish moved left so it only overlaps the screen's edge, one gull moved off the corner.
- The four stills (`ar-still*.webp`) were taken again from the new scene.

## 8.125 Coquette held back again; "Beta" dropped (asset version `20261119c`, `CACHE_VERSION` v49)
- `HIDDEN_SKINS = ['coquette']` in theme.js (a saved choice reads as Plain; the files stay). What's new `themes4` now reads "A new theme / Frutiger Aero is in Settings".
- Studio and Apple are named plainly (no " - Beta").
- About → Photo credits starts "Some themes use real photographs…" so it holds whether or not Coquette is shown; the bow photograph's credit stays (the file is still served).
- Merged with Pugmeowla's "fixes" (2f011e3: Studio's lesson opening and width, the Apple theme held back). Version lines took ours (`20261119c`, v49); `HIDDEN_SKINS` is `['coquette', 'apple']` (Aero shown again by us, Apple hidden by them).

## 8.126 Frutiger Aero: picture to the edges, more gentle movement, a sweep for the page change (asset version `20261119d`, `CACHE_VERSION` v50)
- Feedback: the gulls and fish were hidden behind the page; the bubble-wall page change was ugly ("more like a moving ripple/sweep, like Y2K"); Evil's flames in the middle looked janky.
- fx/aero.js `layout` (landscape): the page's column is in the middle, so the globe stands at the left edge and the monitor at the right (measured in from the edges in `s` units, so a wide screen keeps them in its margins), with the fish bursting out of the screen towards the middle; gulls, fish, starfish, skull and bubbles moved out to the sides too. Phones keep their own arrangement.
- New movement, all slow: the clouds drift a little way and back (drawn once into their own canvases, then only moved), the rays under the water sway, a glint of sun shows on the surface now and then, the globe's rings sway and a light goes round the middle one, the fish out of the screen bobs. Evil: embers drift up off the monitor.
- Evil's monitor: the screen itself is on fire (`ar-mon-e.webp` rebuilt by `img/build_mon.py` with `ar-fire` warped into the screen), with a row of flames (`ar-flames`) along its top drawn in swaying slices (`flames()`), and its light flickering on the air round it. The old sideways flame (`ar-flame`) is no longer used.
- The canvas stays clear until its photographs have loaded (1.5s at most), so the stylesheet's still frame shows instead of a half-drawn sky; it then sets `html.ae-drawn`. The stills were retaken from the new layout.
- Page change (fx.js `TR.aero`, `aeSweep*`, `aeWallEngine`): a thick wall crossing the screen from the bottom, "literally just like the spongebob bubble transition". A thin waterline was too thin; pre-drawn layers that only slid looked "like a still image flying upward", so the wall is now drawn frame by frame.
  - Aero: cartoon bubbles (four variants: white outline, a little blue round it, a crescent of light) in a wall about 1.4 screens deep. Each rises at its own speed (big ones fastest), weaves, wobbles out of round, turns its highlight, swells a little, and about one in five pops with a few drops.
  - Evil: a wall of fire. The `ar-fire` photograph in cross-faded copies, its rows swaying with the sway running upward and the whole breathing; two rows of flames flickering inside it and tall ones on its leading edge (each flame swaying in slices, the tips most); loose flames and sparks flying ahead; smoke left behind. `ar-flames` is cleaned in the engine (faint haze taken out, edges feathered) so pieces of it never show as rectangles.
  - `aeWallEngine` is self-contained and runs in a worker made from its own source (blob URL; CSP `worker-src blob:` allows it) on a canvas handed over with `transferControlToOffscreen`, so a page busy loading can't make it stutter; without that it runs on the page. The wall keeps to the mask's curve (`AE_EASE`) and clock (`performance.timeOrigin` + the mask animation's `startTime`).
  - The next page shows through a soft-edged mask (`mask-position` animated by the browser) whose edge rides in the wall's thickest part, so the page being left is still there above the wall and the next one below it.
  - With cross-document view transitions (theme.js `vtOptIn` opts Aero in, as Y2K): `pagereveal` puts up the wall (named `ae-sweep`), adds `html.ae-vt` (theme.css turns the browser's own cross-fade off) and masks `::view-transition-new(root)`.
  - Without them (Firefox): the page fades as it is left and the body is masked on the way in (lengths divided by the body's zoom). Masking the body lifts aero.css's still frame (`body::before`) over the canvas, so it is hidden during the change once `ae-drawn` is set.

## 8.127 Gen X Soft Club's page change: a washed-out haze with light streaking past, smooth (asset version `20261119f`, `CACHE_VERSION` v52)
- Feedback, in turn: stuttery and laggy next to the others, with a red/blue split ("remove the redshift … more like a washed out smear, ideally with the background also transitioning"); then a first smear (the page stretched and slid sideways) looked "stiff and artificial" and "you can see the page scaling and moving side to side".
- Cause of the stutter: an SVG filter (blur, displacement, red/blue split) over the whole page, changed step by step on timers, so the browser redrew the page through it every step on the main thread. Removed (`scStart`, `scEnd`, `scReady`, `SC_MAPS`, `html.sc-svg`).
- Now nothing moves or changes size but light. The whole frame, photograph and all, washes out into a bright blur (blur, brightness up, saturation and contrast down); the two pages cross in the haze (their opacities always add up to one) and the next one comes clear. Over it, soft streaks of light run past like a platform's lights from a train pulling out (`scStreaks`: a haze and two layers of streaks drawn once on canvases twice the screen's width, far ones fainter and a third as fast; `scLightAt`/`scStreakRun` only move and fade them).
  - With a view transition (theme.js `vtOptIn` opts Soft Club in): fx.js `scSmear` animates the filter and opacity of `::view-transition-old/new(root)`, and the streaks are named `sc-light` so they are drawn over both. `html.sc-vt` turns the browser's own animations off (softclub.css). Only opacity, filters and the streaks' transforms change, which the browser animates by itself.
  - Without one: softclub.css washes `.wrap` and the photograph (`body::before`) out as the page is left (`fx-out`), the next page's photograph starts washed out (`fx-in`) and both come back (`fx-enter`, `scin`/`scbg`); the streaks run 0–40% of their way on the page being left and the rest on the next one (`TR.softclub.cover` puts them where they were).

## 8.128 Settings: the themes come first, the originals go quiet (asset version `20261120`, `CACHE_VERSION` v53)
Feedback: the original themes stood out more than the new ones, and many people never noticed the new ones were there. Folded (8.107), Appearance was a small heading ("APPEARANCE › Plain") while Original themes was a full-width box under Animation, so people opened the originals and took those for the whole set.
- **theme.js `skinPicker(field, after)`** now draws Appearance in both dialogs (settings.js, and index.html's own). `field` holds the `<label>`, the `.skins` grid and the `.origrow` box; `after()` runs once a picked theme is saved and on, so the page can redraw its own parts.
- **Folded** (still the default once a theme has been picked, `tt.skinsfold`): one row of pictures (`.skins.peek`). It shows the theme that's on, then the first two of `SHOWCASE` (Frutiger Aero, Y2K Futurism, … skipping the one that's on), then an **All 19 themes** tile with the next four in miniature (`.sw.mos`). On a phone (under 480px) the row holds three, and the third theme is hidden by CSS. While an original is on, there's no tile for the current theme, just three showcase ones, and the originals row shows open.
- **Open**: every theme plus a **Fewer** tile at the end; the heading still folds and unfolds too.
- **Original themes** (`origBox`) is now a quiet line under the full grid (`.origrow`, muted text and no box), shown only while every theme is shown or an original is on. Its tiles and "Back to …" are unchanged. It used to be `.origs`, so studio.css's and coquette.css's `.origs` rules no longer match anything (left alone).
- The picker redraws itself on `tt:look` while its dialog is open, so the timetable now also says "Frutiger Evil" in dark mode. Keyboard focus stays on the same tile across a redraw (More → first tile, Fewer → the All tile).
- `skinFold` is kept, unused, for old pages. Wording: the returning-visitor notice and the "Themes, rebuilt" news entry now say Settings → All themes → Original themes. The tour's `#skins, #s_skins` step can point at the row now, since the grid is never hidden.

## 8.129 Polls: locked once open, a planner to the HSC, one Save (asset version `20261120b`, `CACHE_VERSION` v54)
Asked for: no editing polls that have votes, and the owner stressed that live, voted polls and their votes must not be touchable at all; every Year 12 school week from now to the HSC; and a Save button so many changes go at once.
- **The lock (api/_poll.js `lockedWeek`)**: a question can't be changed, removed or have class subjects collected once it has opened, so this week's (live) and every past one, whether or not anyone has voted yet. That way no edit can land while votes are coming in.
  - Next week's locks 2 minutes before it opens (`LOCK_AHEAD`; no request runs that long), so a save can't land as the first votes do.
  - This week can still get a question if it has none: it's an insert, which fails if a row appeared meanwhile.
  - `votedOn` is checked as well, as a second guard.
  - The only other writes to the poll tables are voting itself and the existing undo of a voter's own record when their vote failed to count.
- **Optional database lock**: SQL in the header of api/_poll.js adds two triggers. `poll_locked` stops update or delete of a poll row that has voters; `poll_tally_up` stops tally rows being deleted or lowered. It adds rules only and changes no data. **Not run**; it's the owner's call. Drop the triggers if data ever has to be fixed by hand.
- **School weeks**: `TERMS` and `PLAN_END` (2027-09-24, the end of Term 3, Year 12's last term before the HSC; they sit the exams in Term 4) in api/_poll.js. `schoolWeeks(from)` gives every week with a student day in it: 35 weeks from Term 4 Week 6 2026. 2027 Term 1 Week 1 is staff days only, so the list starts at Week 2. The admin GET returns `schoolWeeks` and `planEnd`. To plan further, add terms and move `PLAN_END`.
- **Batch save**: the `pollbatch` action takes `{ set:[…pollset bodies], remove:[weeks] }` and checks each with `pollSetOne`/`pollDelOne`, up to 4 at a time. It returns `{ results:[{ week, ok, error, removed }] }`. `pollset`/`polldel` still work.
- **Moderator page** (games.js `renderPolls`, games.css "the planner"):
  - Week picker grouped by term.
  - The form saves into `pollDrafts` as you type; this module-level state survives switching tabs, and leaving the page warns.
  - The list shows every school week with tags (New/Changed, not saved; Removed when you save; Live/Voted on, locked). It has Set/Edit/Undo/Remove, and a sticky bar "N changes not saved yet · Discard · Save N changes".
  - One request saves everything, then the list refreshes once. A week that fails keeps its change and shows why.
  - Live and past weeks have no buttons and a disabled form.
- **Class questions**: subjects are collected after saving, but only for weeks that haven't opened and are in the current year. The next year's cohorts and classes aren't set yet, so the row gets a "Collect subjects" button to use once that year starts.
- The `.preview` mock (local only) now returns `schoolWeeks` and answers `pollbatch`; it needs a restart to pick that up. Tested in headless Chrome with a stand-in API in the page (scratchpad `pollfake.js`/`pollgen.mjs`).

## 8.130 The school holidays on Home: a greeting, when school's back, and the poll looking back (asset version `20261120c`, `CACHE_VERSION` v55)
- **theme.js `TT.schoolBreak(date)`**: the NSW Eastern-division terms (`TERM_DAYS`, the same dates as index.html's and api/_poll.js's tables). It returns `{ name, back, summer }` in the holidays; it returns null in term (weekends included) and past the table. The breaks are named after the term just ended: Autumn, Winter, Spring, Summer holidays. The days before students return, such as staff development days, count as holidays.
- **Home** (home.html `paintHub`):
  - Signed in: the greeting becomes "Happy holidays, …". Christmas Day says "Merry Christmas" and New Year's Day "Happy New Year".
  - The date line says "· Summer holidays" instead of the week letter.
  - The class card becomes "Summer holidays · Back Wednesday 3 Feb · In 5 weeks" (`breakCard`). The timetable's A/B count doesn't know about holidays and would otherwise name a class.
  - Signed out: the line under "Welcome" names the break and the day back.
- **The poll card** (api/_poll.js `breakOf`, `lookbackFor`; poll.js `lookbackHtml`): when there's no question this week and the week is in the holidays, the answer carries `lookback`.
  - It covers every question from the term just ended, or from the whole year over summer, newest first. Each comes with its top two answers for the reader's scope, plus how many of them the reader voted in (their own `poll_voter` rows only).
  - Closed weeks' results are cached for 6 hours per instance.
  - The card: chip "Summer holidays · looking back", title "2026 in polls" or "Term 2 in polls", a facts line, two moments (the closest call and the one with the most votes), and the list with "You picked …" where this device remembers it (`poll.mine.*`, never sent anywhere). It also has "Show all", when the polls are back, "Suggest a question for next term", and "Back in 5 weeks" in the header.
  - A question set for a holiday week still shows as normal. Signed-out visitors get no card in the holidays, as before when no question is set.
- api/_poll.js `TERMS` now includes Term 4 2027, for the spring holidays; the planner still stops at `PLAN_END`.
- Tested with the page's clock moved (scratchpad `holgen.mjs`). Not yet handled: the timetable page itself (and Studio, which opens it as Home) still shows classes and a Now card in the holidays.

## 8.131 Whose timetable? (a new daily game; asset version `20261120d`, `CACHE_VERSION` v56)
Asked for (passed on from a side session): one day of a student's timetable as blank tiles, guess a student from your year, one more thing revealed per wrong guess (about 8 hints, fast like Guess Who). The day must belong to exactly one person, and exactly one person must fit by about the 6th to 8th hint.
- **Server** (`api/_whose.js`, routed by `/api/daily?whose=1`, so no new function):
  - `buildYear` reads every timetable in the year (the roster from `rosterList`, `hasClasses !== false`; 12 at a time, cached per instance for 6 h so a retry carries on). Fewer than ~85% read means it tries again later, with nothing stored. One timetable shared by over a quarter of the year (the API handing back one for everyone) means no puzzle.
  - `makeWhose` is pure and testable offline. Each student's 10 days become a shape (`shapeOf`: periods 0–9, free, class, or the same class as before = a double) and tiles (`tilesOf`: doubles merged; a room or teacher that differs inside a double is dropped).
  - Only days whose full signature (day, shape, every tile's subject, teacher and room) nobody else has are tried, in seeded order, skipping anyone used in the last 40 days.
  - Facts are the weekday, the week, and each tile's subject, teacher and room. `planHints` tries 500 seeded orders of 8 and checks each against every same-shaped day in the year: someone fits if any one of their days fits everything shown so far.
  - It requires exactly one person after hint 8 and nobody uniquely fitting before hint 5, prefers hint 6 or 7, scores a steady narrowing, and prefers a subject or the weekday as the opener. It never ends on the day or week, nor opens with both.
  - The answer is proven theirs by finding them on the roster of one of that day's classes.
  - A year where no day can be made certain (whole roll classes sharing identical timetables) stores `{ none }` for the day, and the page says so.
- **Tables** `whose_puzzle` and `whose_result` (SQL in SETUP.md; **not created yet**: the user runs it). Until then the game says it isn't set up yet.
- **Nightly**: a second cron in vercel.json, `/api/daily-generate?whose=1` at 14:20 UTC, builds every year (`prebuildWhose`); a year it doesn't reach is built by its first player, which takes a few seconds.
- **Page** (games.js `BUILD.whose`, games.css "Whose timetable?"):
  - The day on the left, with "Which day? · Week ?" and blank tiles that fill in; hints, guess and Skip on the right. The newest fill is lit briefly (none with Reduce motion).
  - A name not in your year doesn't cost a guess. Guesses are marked locally and saved in the background, as in Daily Guess Who; also streak, Results (played, solved, guess histogram) and `markDay('whose')`.
  - Added to `GAMES` (Timetable, after Daily Guess Who), icons.js (`table`, teal), Home's Today strip (three games: three across, or two and one on a phone, via `--td` in site.css), and What's new.
- **Tested offline** (scratchpad `whose_test.mjs`, made-up years only):
  - Senior years on lines (150 and 220 students): 12 of 12 days made, unique first at hint 6 (mostly), 5 or 7; about 30–40 ms.
  - Junior with electives: 12 of 12.
  - Junior where classes share identical timetables: none, as it should be.
  - The page was tested in headless Chrome with a stand-in API. Never run on real timetables.
- Not done: an archive of past days (the route accepts `date` for the last 30 days, the page only plays today), a spotlight in Results, a share line.
- Results' bars show who's in each on hover, as Daily Guess Who's do: the summary returns `names` per guess count and `lost` (display names, 40 per bar). Asset version `20261120e`, v57.

## 8.132 Whose timetable?, redesigned: the whole fortnight, a plain count, easier (asset version `20261120f`, `CACHE_VERSION` v58)
The user found 8.131 much too hard and agreed a new design (through the side session). The first version's days needn't be kept. 8.131's server notes are replaced by these; the tables, routes, cron and Home strip are unchanged.
- **Board**: the answer's whole fortnight. Week A over Week B on wide screens, two tabs under 640px. A new hint's tiles light up, and on a phone the tab moves to them.
  - It starts as the school's grid: every period a grey rectangle at its bell time (`/api/timetable/bell-times`, `readBells`; Type O or R is not a teaching period). Breaks are gaps, and free periods look the same as the rest, so the first guess is blind.
  - The template (`templateOf`) is the same for everyone: a bell-time teaching period, or a period a sixth of the year has a class in (sport); times fall back to the commonest row times.
  - Shown tiles carry the subject in its colour (hashed into 12 colours) or an outlined "Free".
- **Count**: "N students still fit", plain. The guess box only suggests those who still fit and haven't been guessed (`Suggest` with a function source).
- **Hints** (`planFor`), in a fixed order of kinds, details picked per day. There are no room hints, and a board hint never re-shows a tile (the slot and day hints must show 3 or more new tiles).
  1. how many subjects they take
  2. the classes you share with them (each player's own, `whoseView`; never counted on for certainty)
  3. every lesson of their most common subject (juniors, median 9+ subjects: a pair of common ones)
  4. one period on every day
  5. a whole day
  6. every lesson of a rarer subject (rarest first)
  7. a teacher who has them more than once ("teaches two of their classes"), else a double on a day, else any teacher
  8. all their free periods
- **Certainty**: everyone is checked over the whole fortnight (`fits`, `profileOf`). Exactly one person must fit after hint 6 (the third from last), more than one after hint 1, and best is first fitting at hint 5 or 6 (4 fine, 3 at a push). Only people whose whole grid is unique are tried.
- **Stored puzzle (v2)**: `template`, the answer's `cells`, `hints`, `counts`, `fit` (who fits after each hint, as indices), `people` (emails, server-only), `codes`/`pc` (each person's class codes, for hint 2) and `classes` (the answer's code → subject).
  - The browser gets `whoseView`: names (never emails), the board, `fit`, `shareAt`/`shareFit` for the player, and the hint texts.
  - A first-version day for today is rebuilt and overwritten (`ensureWhose`, with `created_at` reset); a result saved before that counts as not started, and the day's results ignore it. Nothing is deleted.
- **Tested offline** (made-up years, scratchpad `whose_test.mjs`, `whose_fake2.mjs`): senior on lines (150 and 220 students) 12 of 12, one person first fitting at hint 4 mostly, otherwise 5; junior with electives 12 of 12 at hint 5; junior with identical class timetables: none. About 15 ms per day.
- The page was shot in headless Chrome with a stand-in API: wide, phone and dark. Never run on real timetables or bell times.

## 8.133 Whose Week: renamed, fairer hints, an archive; Triplets' icons (asset version `20261120g`, `CACHE_VERSION` v59)
- **Renamed** "Whose timetable?" → **Whose Week** everywhere people see it: the game card and page, Home's Today strip, What's new, and the server's messages. The id `whose`, the routes and the tables `whose_puzzle`/`whose_result` are unchanged.
- **No subject count and no shared-classes hint**: the owner found them unfair. Six hints, same fixed order:
  1. a common subject (a pair in junior years)
  2. a period on every day
  3. a whole day
  4. a rarer subject
  5. a teacher or a double
  6. the frees

  Certainty is required by hint 4, the third from last, with more than one person fitting after hint 1 (`planFor`). Puzzle `VERSION` 3, so today's earlier-version day is rebuilt. Everyone's class codes (`codes`/`pc`) are no longer stored; they were only for the shared-classes hint. `whoseView(p, nameOf)` now takes no player.
- **The guess box suggests anyone in the year again**, not just those who still fit. A name from outside the year still doesn't cost a guess. The "N students still fit" count stays.
- **Archive** (as in Daily Guess Who): `?whose=1&archive=1` (`archiveFor`) lists the year's days of this version with a puzzle in the last 30 (from `WHOSE_EPOCH`), with played and solved counts and your own result. Results saved before a day was remade don't count.
  - The page's Archive button opens a month calendar. Days without a puzzle are greyed; today can always be opened.
  - A past day loads with `?date=` and Results follow it. Guesses on a past day are saved for that date, and count in the streak as in Guess Who.
- **Triplets' icons**: the Phosphor duotone `circles-three` (three rings, added to icons.js) instead of `users-four`, and the emoji ☘️ (three leaves) instead of 🍀, in the games list and Home's strip. (`dots-nine` was tried first: its faded layer is the whole square, so it read as a grey box among outline icons; removed. Asset version `20261120h`, v60.) The share text's coloured squares are untouched.
- Tested offline (made-up years): senior on lines 12 of 12 days (one person first fits at hint 2 or 3), junior with electives 12 of 12 (hint 3), identical classes none. The page, the archive, all-names suggestions, the games list and Home were shot in headless Chrome with a stand-in API.

## 8.134 Back to "Whose timetable?" (asset version `20261120i`, `CACHE_VERSION` v61)
The owner preferred the first name after all (easier to say), so everything people see says "Whose timetable?" again: the game card and page, Home's Today strip, What's new, the server's messages and SETUP.md. Nothing else from 8.133 changes (the hints, the archive, suggestions for the whole year, Triplets' icons).

## 8.135 Quicker name suggestions, separate polls by year group, and a secret Saul theme (asset version `20261120j`, `CACHE_VERSION` v62)
- **Timetable name box** (index.html, the `whoami` Suggest): each answer from `?find=` is remembered (`findCache`). An answer under the cap of 20 holds everyone who could match, so later letters filter it in the browser (`findLocal`; same word rules as the server, and a username only counts once the query looks like one, as in `searchStudents`). Near-miss answers aren't reused, and a one-word query with nothing left stays empty without asking. The pause before asking is now 70 ms, down from 200. The first click or focus starts a search for your own username (`warmFind`), so the server's login check and directory are warm before the first letters. In the test, typing "ava o n" after "av" sent no further requests.
- **Polls by year group** (api/_poll.js `AUDIENCES`, `pickFor`, `hasAudience`; forum.js; games.js `renderPolls`; poll.js chip):
  - A week can have a question for everyone, or separate ones: juniors (7 to 10), seniors (11 and 12) or Year 12 alone.
  - Each student gets the most particular one: Year 12 their own, else the seniors', else everyone's; Year 11 the seniors', else everyone's; 7 to 10 the juniors', else everyone's.
  - Tallies for a group's question use scopes like `senior:12`; everyone's keep the old scopes, so past results are untouched. One vote a week still (`poll_voter`).
  - The planner keys questions by `week|audience`, with a "Who it's for" picker and one row per group under a week. Batch removes are `{week, audience}`, and `pollsubjects` takes the audience.
  - The poll card says "Year 12's poll" etc. The share preview and signed-out view use everyone's question; the timetable's poll note uses yours.
  - **Needs SQL** (SETUP.md, the weekly poll, "Separate questions"): an `audience` column and the key `(week, audience)`. Deploy first, then run it; the old code saves on `week` alone. Until then, `hasAudience()` is false: the picker is hidden with a note, and all reads and writes work as before.
- **Better Call Saul** (skins/saul.css, theme.js):
  - Typing "saul" alone in any text box (not a password box), after a 0.7 s pause or on Enter, switches to the hidden theme `saul` (`secret:true`, not in the picker). Doing it again restores the previous theme (`tt.skin_presaul`). There's a short note at the bottom, Settings says it's on and how to leave, and `tt:skin` keeps the timetable page's own copy of the look in step.
  - The look: navy with stars, a red/white/blue band on each page's top panel, headings in Anton in gold with a red drop, "S'all good, man." in the corner, and a favicon to match.
  - **The background is `images/th/saul.gif` (not in the repo yet)**, with `images/th/saul-still.webp` (a still frame) for Animation off or Reduce motion; both wait on the user.

## 8.136 Cheating patched: answers stay on the server, year-group boards, Six Degrees made fair (asset version `20261120k`, `CACHE_VERSION` v63)

People had been cheating high scores. What was open, and what changed:

**The games the server now runs (`api/_runs.js`, served by `/api/leaderboard` POST `{action:"run", game, op}`)**: Six Degrees, Odd One Out and Classroom used to hold the class lists, pick the questions and know the answers in the page (Odd One Out even marked the outsider with `data-odd` on its button), then post whatever score they liked. Now the server reads the player's timetable and class lists with their own login, asks each question, keeps the answer, marks the pick, runs the clock (with 1.5 s for the network) and records the score itself when the run ends (or when the next one starts, if the page was closed). The page only gets the question in front of it, and the answer once it's been marked. Each pick is checked against the question last handed out: a conditional write on `state->>seq`, so two picks sent at once can't both count. Runs live in `game_state` under `mode = "run:<game>"` (new rows only; `run:pool` caches your classes for 6 hours, `run:tickets` holds tickets). A score posted straight to the board for these three is refused.
- **Six Degrees**: the map is now everyone's real classes (each classmate's own timetable is read, 8 at a time, cached 12 hours, 35 s budget, falling back to the classes they share with you), so someone who shares a class with the target always has the target among their tiles; before, only the classes *you* take counted, so the target could be one class away and not offered. The target is never put on the tile just pressed (`chainBoard(…, avoid)`), so an autoclicker on one spot never reaches anyone; nothing limits how fast you click. The first open says "Mapping your classes…" while the map is made.
- **Tickets** for the games played in the page (Snake, 2048, Typing, Reaction, Tetris): `POST {action:"ticket", game}` when a game starts (`lbTicket()` in games.js); a score must carry it and fit the time since (`scoreFits`: Snake ≤ 4 a second, 2048 ≤ 300 a second, Typing ≤ 250 wpm, a Sprint clear no shorter than the time since). Survival and Zen can be saved and resumed, so only the ticket is checked there. This stops posting a score from the console; it is not proof against someone faking a plausible one (that would need the server to replay each game).
- **Reaction**: the 60 ms floor is gone, in the page and on the server (owner's request). What's New has an entry.

**Answers no longer sent to the page**
- **Daily Guess Who** (`api/daily.js`): the GET used to send every hint and the answer "so the browser can grade instantly". Now only the hints unlocked so far, and the answer once you're done; guesses are marked by the POST (which already did), and two guesses sent at once count as one (conditional write on `guesses`).
- **Whose timetable?** (`api/_whose.js` `whoseView(p, nameOf, n, done)`): it used to send the whole timetable (`cells`), the answer's index and who still fits after each hint (the last list *is* the answer). Now: the hints so far, the tiles each filled in (`tiles`, and only those cells), and how many fit (`counts`); the rest of the board and the answer once you're done. The page waits for the server on each guess.
- **Triplets / Quartets** (`api/_connroute.js` `boardView`): it used to send every group with its label and people. Now the page gets the people still to place and the groups found (all once you're done); `POST {conn:1, date, pick:[names]}` marks a guess (`right`, `oneAway`), `POST {conn:1, hint:true}` uses Triplets' hint (kept with the result as a log row of zeros, not on the device). The old hints (two wrong in a row, etc.) are worked out on the server (`hintsFor`). Results no longer name the groups before you've finished.

**Year groups**: every board is your own year's unless you pick another year or Everyone (the menu beside each board, kept in `tt.lbyear`). The year comes from the school directory (`rosterList`) when a board is read, so nothing about the stored scores changed and someone moving up a year moves boards with them. `?year=7…12 | all` on `/api/leaderboard` and `/api/tetris`; the moderator page always asks for everyone.

**Tests** (scratchpad): `fakes.mjs` (a pretend school and an in-memory Supabase behind `fetch`), `gametest.mjs` (27 checks: runs, tickets, year boards, the Six Degrees map, the tile rule, an autoclicker reaching nothing in 400 presses), `daytest.mjs` (21: nothing given away before you're done), and `e2e.mjs` + `e2edrive.mjs` (the real routes behind the real page in headless Chrome: every changed game played through).

**Not done**: the local preview (`.preview/mock.mjs`) still answers Triplets, Whose and the run games in the old shapes, so those pages won't play there; use `e2e.mjs` instead. Not tested against the real Supabase: the conditional writes use a filter on a JSON field (`state->>seq`), which PostgREST supports but the fake can only imitate.

## 8.137 Saul's video, one suggestion box, forum posts for a year or a class, replies from the moderators, how far it has spread (asset version `20261120l`, `CACHE_VERSION` v64)
- **Saul's background** (theme.js `saulBg()`, skins/saul.css): it's Tenor's "3D Saul" (by adamghik), as `images/th/saul.webm` (168 KB) with `saul.mp4` (499 KB) as the fallback, 640×488, not a GIF (Tenor's GIF is only 220×168, and the video is smaller). A muted, looping `video.saulbg` is added behind the page only while the theme is on and Animation is on; otherwise the still frame (`saul-still.webp`, its first frame) shows through `body::before`. sw.js leaves `.webm`/`.mp4` to the browser (ranged requests).
- **"Whose Timetable?"**, capitalised like the other games (card, Home, What's new, server messages).
- **Send a suggestion** (home.html footer, was "Suggest a feature"): a picker for "Suggest a feature", "Submit a poll idea" or "Request a name change", then one line. They post `featuresuggest`, `pollsuggest` or `requestname` (the last is new: kept in `poll_suggestion` with kind `name`, two a week). `openIdea(kind)` opens it on one.
- **Forum: who a thread is for** (api/forum.js, home.html `scopeChoices`): Everyone, your year, or one of your classes (from your own timetable; the server checks it against your classes, `classesOf`, cached 6 hours). Replies inherit the thread's. Only people it's for see it; moderators see all, with "for X" on the Forum tab. A thread that isn't for everyone shows a small tag ("Year 12", "Physics class").
  - **Needs SQL** (SETUP.md, "Forum: posts for a year or a class"): two columns on `forum_post`. Until they're there (`hasScope()`), the picker stays hidden and everything is for everyone, as before.
- **Replies from the moderators** (api/_notice.js, served by `/api/forum`; theme.js; games.js `wireReplies`): every request (feature idea, poll idea, name change) has a Reply on the moderator page. The server finds who sent it, so the moderator never sees their address, and stores a `notice`. It pops up on their next page, signed "MSC Unofficial" with what it answers, until they press Got it (checked at most every 3 minutes).
  - The moderator page's "Feature ideas" tab is now **Requests**: name changes (Apply sets `name_override` and tells them it's done, Reply, Dismiss) and feature ideas (Reply, Dismiss). Poll ideas stay under Polls, now with Reply too.
  - **Needs SQL** (SETUP.md, "Replies from the moderators"): the `notice` table. Until then, Reply says so, Apply still sets the name but can't tell them, and the pop-up check returns nothing.
- **How far it has spread** (api/leaderboard.js `?reach=1`, owner only; games.js `reachHtml`): on the moderator Overview, for each year (students with classes here), a pie for each of: signed in, played a game, voted in a poll, posted on the forum. Hover a pie for the counts; "As a table" lists the same numbers. Read live from the tables each time (page by page), nothing new stored.
- **Tested** in headless Chrome with stand-in answers in the page (scratchpad `reqgen.mjs`): the three kinds of suggestion, the forum picker and tag, the pop-up, Requests' Reply and Apply, and the pies in light, dark and phone width. Not run against the real database.
- **Backing up the database** (`tools/backup-db.ps1`, kept out of the deploy by `.vercelignore`): run by the owner on their own computer. It needs pg_dump (PostgreSQL 17+ command-line tools). It asks for the Session pooler connection line and the database password (neither is saved), and writes a read-only `pg_dump` of the `public` schema (custom format) to a new dated folder in `..\msc-backups\`. It refuses any folder inside the repo. A failed run removes only its own folder. Supabase's free plan keeps no backups you can download, so this is the backup. Firebase isn't included: it only holds live multiplayer rooms.

## 8.138 The forum by year, moving threads, messaging anyone; Reaction's New tag gone (asset version `20261120m`, `CACHE_VERSION` v65)
- **"Only Year N" on Home's forum** (home.html `yearToggle`, `tt.forumyear`, synced like other settings; api/forum.js `?only=year`): hides threads *started* by people in other years (the year comes from the cached directory, `yearsByEmail`). Threads from people with no year (staff) stay, as do threads aimed at a year or a class, and a thread that's kept keeps all its replies, so no conversation is cut in half. The server filters, so the 60 threads you get are your year's. The forum's answer now always carries `year` (it used to only once the scope columns existed), and `only` when the filter was used. The button only shows once your year is known.
- **Who a thread is for, from the moderator Forum tab** (games.js `scopeSel`; forum.js POST `{action:'scopeset', id, scope:'all'|'year:N'}`): a menu on each thread, Whole school or the poster's year (`pyear`, sent to moderators only, with the exact `scope`). Its replies follow it. Only the scope columns change; the words, poster, time and reactions don't. It needs the forum SQL (8.137); until then the tab says so and no menu shows.
- **Message someone** (Requests tab; games.js `msgHtml`/`wireMsg`; `_notice.js` `noticeto`, `noticeSent`; forum.js `GET ?notices=sent`): a message to anyone, picked by name from everyone who has used the site (`/api/leaderboard?users=1`, fetched once) or by typing a school email. The server checks the address is in the directory or has saved settings, so a typo can't send into nowhere. It pops up from "MSC Unofficial" like a reply. "Sent recently" lists the last 40 messages (replies too) with "Seen …" or "Not seen yet". A half-written message survives the tab redrawing (`msgDraft`).
- **Reaction**: the What's new entry "Reaction time patch" no longer has `key:'game:react'`, so the Reaction card has no New tag. The entry itself stays.
- Tested in headless Chrome with stand-in answers in the page (scratchpad `yeargen.mjs`). Not run against the real database.

## 8.139 Reaction: the average of three (asset version `20261120n`, `CACHE_VERSION` v66)
- **The score is the average of three tries in a row** (games.js `BUILD.react`, `ROUND = 3`), so one lucky click can't top the board. A start too soon wipes the tries so far ("The three start again"), so guessing when it'll turn green doesn't pay. Each try still updates your own "Fastest" (not sent anywhere); the average goes in as `avg3` and is what's sent.
- **A new board**: `LB_GAMES.react` and `LB_CAT` use the metric `avg3` (lower is better; `DIRS["react:avg3"]` in api/leaderboard.js). The old single-click board (`react:fastest`) is untouched in the database and still allowed by `DIRS`, just no longer shown or sent, because mixing single clicks with averages wouldn't be fair. A note in the game says the board started again (closable, `tt.react_avgnote`, until 19 Dec 2026). It replaces the old "times under 80 ms were cleared" note.
- **The ticket check** (api/_runs.js `scoreFits`): an `avg3` score needs at least 4 s since the ticket (three waits of at least 0.9 s, 0.7 s apart). `fastest` keeps its 1 s.
- Tested with real (trusted) mouse presses through Chrome's DevTools protocol (scratchpad `reacttest.mjs`): three tries send one `avg3` score, the right average; an early press restarts the three and sends nothing; `scoreFits` refuses an average after 3 s and takes it after 5.

## 8.140 An "Updated" tag (asset version `20261120o`, `CACHE_VERSION` v67)
- **What's new entries can say what their tag says** (theme.js NEWS `tag`, `TT.newsTag(key)`): 'New' unless given. Reaction has one: `reactavg`, `key:'game:react'`, `tag:'Updated'`, about the average of three (the owner may reword it). The games page card, Home's daily strip and Home's Games tile all use it. The tile says New if any game behind it is new, Updated if they're all changes.
- `reactavg` is dated 2026-11-21 so it shows for people who opened Reaction on the 20th (the old `reactfast` key had marked it seen that day). **`newsSeen` now records the newest entry's date when that's later than today**, so opening a game clears its tag even when its entry is dated ahead (before, it would have stayed until the next day).

## 8.141 Theme finder, Settings shortcuts, no more week toggle, Saul everywhere, moderators see the forum as it is (asset version `20261120p`, `CACHE_VERSION` v68)
- **Theme finder** (new page, `themes.html`; Home's Student finder tile is now "Theme finder" with Phosphor's palette, `d:palette` in icons.js). `finder.html` still exists, and Studio's page menu and Apple's sidebar (Pugmeowla's themes) still link to it.
  - **Popular**: a sideways strip of the newer themes (never the basics), most used first. The order comes from `/api/leaderboard?themepop=1`, which returns the order only, no counts, worked out once an hour from synced settings; signed out, it's theme.js `SHOWCASE` order.
  - **Groups** (the current themes only; new ones go in `GROUPS` in the page; anything unlisted lands in "More"):
    - Basics: Plain, Classic, Glass, Custom
    - 2000s tech: Aero, Skeuomorphism, Y2K, Soft Club
    - Analogue: Vaporwave, Terminal, Blueprint, Cyberpunk
    - Post-modernism: Maximalism, Neo Brutalism
    - Cozy: Notebook, Art Deco
    - Modernism: Editorial, Studio, Swiss
    - Then the originals, folded and quiet.
  - **Preview**: pressing a theme opens a dialog with the real Home, Timetable or Games in a frame (`?ttpreview=<id>&ttpmode=`), drawn at 1280 × 800 (390 wide on a phone) and scaled.
    - theme.js `PREVIEW`, only inside a frame: readState answers with that theme and nothing is saved. Sync, notes, the Saul trigger and the tour are off, and clicks, submits and right-clicks are stopped, but it scrolls. `html[data-preview]` is set.
    - Changing the theme, the mode or the previous/next arrows posts a message, so the frame switches without reloading. Only the page buttons reload it. The frame is blanked on close.
    - "Use this theme" saves `tt.skin`, plus `tt.mode` as previewed for a theme with both palettes. For Custom, it then opens Settings (`window.openSettings`, exported by settings.js).
- **Settings → Appearance** (theme.js `skinPicker`, `FINDER = true`; both dialogs): the theme that's on and a "Theme finder" tile, both links to the page. The old grid code is still there behind `FINDER`. The Saul note stays.
- **Quick settings** (theme.js `quickRow`; index.html `#quickset`, settings.js `#s_quick`): Layout, Text size, Now and Next, Game sounds. They read and write the same keys as Display and Accessibility, so both places agree. On the timetable it takes the place of the old Cycle week field.
- **The week is the school's**: the Cycle week correction is gone. index.html `cycleShift` is a constant 0 (`setCycleWeek`, `cycleRefDay` and `paintCycleRow` are removed), and home.html and free.html no longer read `tt.cycleshift`. A saved value is left alone, just unread. Checked with the timetable's own `cycleDayFor`: start 2025-02-03 gives `frib` on Fri 20 Nov 2026 (the owner confirmed it's Week B Friday) and `mona` on Mon 23 Nov.
- **Better Call Saul, cheaper** (skins/saul.css): the original 220 × 168 GIF (`images/th/saul.gif`; still: `saul-small.png`, its first frame) squashed to fill every panel and tiled behind the page, pixelated, under a light wash. Meme text: Impact, white, black outline. Square, black-bordered panels. The video is no longer used: `saulBg` only removes an old one. `saul.webm`/`.mp4`/`saul-still.webp` are still in the repo, unused now; they can be deleted.
- **Moderators see the forum as everyone does** (api/forum.js `seeAll`): only with `?all=1` do they get every thread. Home has an "All posts" button for moderators (this visit only, sessionStorage `tt.forumall`; "Only Year N" is off while it's on). The moderator page's Forum tab always asks with `all=1`. The response says `mod` and `all`.
- Tested in headless Chrome:
  - the finder's groups and Popular order;
  - the preview: the frame's skin and mode, next/previous, the page switch, a click in the frame not navigating, nothing saved until Use;
  - both Settings dialogs; the timetable's quick Layout;
  - Saul on Home and the timetable;
  - the moderators' All posts asking `all=1`;
  - phone width.

## 8.142 Seven themes in the making, for moderators only; every Student finder link is the Theme finder (asset version `20261120q`, `CACHE_VERSION` v69)
- **Links**: Studio's page menu (index.html `#sthome`) and Apple's sidebar (theme.js `APNAV`, id `themes`) now go to the Theme finder, as Home's tile does. `finder.html` still exists, linked from nowhere.
- **Moderators only** (theme.js `mod:true` on a SKINS entry):
  - They are left out of `QUICK_SKINS`, Settings' picker and Popular.
  - The Theme finder shows them in their own group, "In progress · moderators only", once `/api/leaderboard?settings=1` says `isMod`.
  - A saved choice of one still works for anyone. To release a theme, take `mod` off: it then appears in its group, where it's already listed in `GROUPS`:
    - 2000s tech: `xp`, `dorfic`, `eco`
    - Post-modernism: `decon`
    - Cozy: `coquette`
    - Modernism: `bauhaus`, `destijl`
  - Coquette is no longer in `HIDDEN_SKINS`; it's `mod:true`.
- **The themes** (each designed by a separate agent on its own stylesheet from one brief, scratchpad `theme-brief.md`; thumbnails in `THUMBS`; page changes are short fades in fx.js `TR`). All are CSS/SVG only (no photos), with nothing moving except Eco's turbines on Home.
  - **DORFic** (`dorfic.css`, Nunito): see-through tangerine plastic in sunshine.
    - Panels are clamshells: a white glossy middle in an orange translucent rim.
    - Candy-ball icons; timetable classes come in "flavours"; aqua only for liquid things.
    - Background: a sunburst with speed lines and one vector swirl. Dark is dusk.
    - Its sheet is generated: scratchpad `agent-a/build-dorfic.mjs` with `dorfic.tpl.css` and `swirl.mjs`.
  - **Frutiger Eco** (`eco.css`, Cabin): dew on clean glass in green light.
    - Leaf-cut glass panels (two round corners, two square), water drops, drop icons, a leaf-green main button.
    - Home: sky and swoosh hill with two slow turbines (`html::before/after`). Dark: moon and fireflies.
    - Generated too: `agent-a/build-eco.mjs`, `ecoart.mjs`.
  - **Windows XP** (`xp.css`, Tahoma/Trebuchet):
    - The header is a taskbar with a green start-style pill (no logos); panels are blue-titled windows with beige bodies.
    - Home's tiles are desktop shortcuts; the daily games are balloon tips.
    - XP controls; a CSS hill and sky (not Bliss); Royale-Noir-style dark.
  - **Coquette** (`coquette.css`, reworked): a love letter on good stationery with satin ribbon markers.
    - Lace hems, pearls only on round things, still wallpapers per page, no photos and no drawn bow.
    - `images/th/cq-bow.webp` and its About credit are now unused; removing them waits for the owner.
  - **Bauhaus** (`bauhaus.css`, Jost):
    - Kandinsky's yellow triangle / red square / blue circle with heavy black bars; lowercase headings.
    - Icons in coloured forms; poster compositions in the margins; Now is a yellow plane.
  - **De Stijl** (`destijl.css`, Work Sans):
    - A Mondrian composition: white, thick black lines, a few red/yellow/blue planes, no curves.
    - The head's lines run to both window edges (border-image outset, no sideways scroll); things that belong together share one grid.
  - **Deconstructivism** (`decon.css`, Syne with lining figures): the frame taken apart, the content never.
    - Plaster planes with a cut corner on concrete; the page name a steel block across the header edge; an offset red outline.
    - Tschumi's surfaces, lines and points as per-page backgrounds.
- **Photo candidates** listed by the agents (none downloaded; the owner decides):
  - Eco: dew on a leaf; Rabich's wind turbines.
  - XP: green hill under blue sky (CC BY / CC0).
  - Decon: La Villette follies.
- **Also fixed:** at phone width, Quick settings' two switches cut their labels off, in every theme; they now stack.

## 8.143 Moderators' themes read as Plain for everyone else; Popular shows four (asset version `20261120r`, `CACHE_VERSION` v70)
- **A saved `mod:true` theme reads as Plain unless you're a moderator** (theme.js `MOD_SKINS`, `isModHere`, `setMod`, in `readState`). The saved choice (`tt.skin`) is left as it is.
  - Whether you're a moderator is the server's `isMod` (`/api/leaderboard?settings=1`), remembered on the device as `msc.ismod`. It isn't a `tt.` key, so it doesn't sync.
  - Every page that already asks passes the answer in with `TT.setMod`: settings.js, the timetable's Settings, games.js `siteSettings`, the Theme finder. `setMod` repaints (and fires `tt:skin`) when the answer changes what you'd see. Signing out clears it.
  - On a new device a moderator sees Plain for the moment until the first answer comes back. It's a convenience on the device, not security: moderator powers are still checked on the server.
  - Preview frames aren't affected.
- **Popular** in the Theme finder shows the four most used (`POP_SHOWN = 4`).
- Tested: a non-moderator with DORFic saved sees Plain and keeps the choice; a moderator sees DORFic and gets `msc.ismod`; Popular shows four.

## 8.144 Moderators see the Theme finder as it will be; Popular wraps (asset version `20261120s`, `CACHE_VERSION` v71)
- **Moderators** see the themes being made (`mod:true`) in the groups they'll be in, with no "In progress" group and no tag, so the page looks as it will once they're released. They can also reach Popular if they're among the most used. Everyone else never sees them (themes.html `shown()`).
- **Popular** wraps onto rows like the groups do (grid auto-fill; two columns on a phone) instead of scrolling sideways. Checked: no sideways scroll at 1280 or 390.
- The Cities collection (see the owner's concept) hasn't been started; it waits for the owner's go.

## 8.145 Theme finder grid; the Cities Collection's engine (asset version `20261120t`, `CACHE_VERSION` v72)
- **Theme finder**: Popular is the same size as every other group. Every row is four across at most (three from 561 to 820px, two on a phone). The pictures keep the thumbnails' own shape (`aspect-ratio:120/46`), so none is cropped any more; Settings' Appearance tiles too (theme.css `.skins.skinnow .skinbtn .sw`).
- **Cities Collection** (in progress, moderators only, its own group "Cities Collection" in the Theme finder):
  - **Registered**: Sydney, Tokyo, Hong Kong and Chongqing (theme.js SKINS, `css:'cities'`, `city:{ tz, locale, local }`, `mod:true`). Their thumbnails are their own photos (`images/city/<id>-t.webp`) over a tint until those exist.
  - **One engine for all** (skins/cities.css): theme.js marks the page `html[data-city="<id>"]`, and each city sets only its photos (`--ct-day`, `--ct-night`, `-p` for phones held upright), its name (`--ct-name`: Sydney, 東京, 香港, 重庆 — Chongqing in the simplified characters it uses itself), the face for it (Unbounded, Shippori Mincho B1, Noto Serif TC, Ma Shan Zheng) and its accent.
  - **The postcard**: the photo fills the window inside a narrow paper border, washed and with still film grain. The city's name is huge, low on the left, standing up the right edge on a phone. Panels are frosted glass. The timetable is quieter; games and the inner pages use nearer crops of the same photo. Nothing moves.
  - **Clock** (theme.js `cityClock`): the city's own time under the site's name in the header, written its own way (Intl with the city's locale and time zone), every 20 s.
  - **Photos**: not downloaded yet. Candidates are being found on Commons and wait for the owner's OK. Until then, a tint shows instead.

## 8.146 Cities Collection: the photographs (asset version `20261120u`, `CACHE_VERSION` v73)
- **Eight Commons photos**, a day and a night for each city. The owner approved the list. The 1920px Commons thumbnails were downloaded; Commons only serves standard widths, so 2560 was refused.
  - Each was made into three webp files in `images/city/` (camera data stripped):
    - `<id>-<day|night>.webp`: 1920 wide;
    - `-p.webp`: an upright crop for phones, centred on the landmark;
    - `<id>-t.webp`: the Theme finder thumbnail, 480 × 184, from the day photo.
  - About 2.9 MB for all 20; a page loads one photo.
  - Credited in Home → About → Photo credits.
- **The photos**:
  - Sydney: north view of the Opera House, the Rocks and the CBD (DXR); the Opera House and Bridge at dusk (Benh LIEU SONG).
  - Tokyo: Shibuya and Mount Fuji from Roppongi Hills (Syced, CC0); Tokyo Tower at blue hour (David Kernan).
  - Hong Kong: Victoria Harbour from Kowloon (Diego Delso); the harbour at night from the Peak (Benh LIEU SONG).
  - Chongqing: Raffles City from the Yangtze (Junyi Lou); the skyline at night (Maple Doctor).
  - The research agent's ranked list of 73 candidates for all eight cities, including Los Angeles, Singapore, Taipei and London, is in scratchpad `cities/candidates.json`. That folder is temporary.
- **cities.css**:
  - Each city now has its focus points (`--ct-pos`, `--ct-pos-n` for night) and an accent taken from its photos:
    - Sydney: harbour blue / dusk lilac;
    - Tokyo: the tower's red / its lit amber;
    - Hong Kong: the city's red / the harbour's neon pink;
    - Chongqing: river clay / the bridge's red.
  - The wash is lighter and the panels a little clearer, so more of the city shows.
- Still moderators only, in the Theme finder's "Cities Collection" group.

## 8.147 Cities: the photo always fills the frame and stays put; pages blur in and out (asset version `20261120v`, `CACHE_VERSION` v74)
- **Clipping fixed**: inner pages and Games used to see the photo nearer with `background-size:125%/140% auto`. On a tall or large window a wide panorama (Sydney at night) then left dark bands above and below. The photo's box can now be grown past the window and clipped back to the frame (`--ct-zoom`, `clip-path:inset(... round 6px)`), so a nearer view still fills it.
- **No zoom at all now**: at the owner's request, the postcard is the same on every page and never changes (no nearer crops, no quieter timetable). The different zoom per page looked like the background scaling on every page change. `--ct-zoom` stays 0.
- **Page change** (fx.js `TR.city`, used for any `html[data-city]`): only the page (`.wrap`) blurs out (0.16 s) and back in (0.34 s); the postcard behind doesn't move. The blur runs with `animation-fill-mode: backwards`, so no filter is left on `.wrap` afterwards, where it would stop the panels' frosted glass seeing the photo. It is off with Animation off.
- Tested at 1964 × 1216, at a tall 1100 × 1300 and at 390, plus leaving (blur on, background still `cover`) and arriving (no filter left).

## 8.148 Cities: no box round an open game (asset version `20261120w`, `CACHE_VERSION` v75)
- With a game open, the holder round it (`.gamestage`, holding the "All games" button and `.stage`) used to get the frosted glass too, so a pale box rose behind the back button. It's clear now; the game's own card (`.stage`) is the glass.

## 8.149 The lag in Daily Guess Who, Whose timetable? and Triplets (asset version `20261120x`, `CACHE_VERSION` v76)

Since 8.136 these mark every guess on the server, and every guess felt slow. The cause was mostly distance: the functions ran in Washington (`iad1`, Vercel's default; see the `X-Vercel-Id` header, `syd1::iad1::…`), while the players, the database and the school's system are all in Australia, and each guess made 4 database trips one after another. A request that touched the database took 1.3–1.6 s.
- **`vercel.json` `"regions": ["syd1"]`**: every function now runs in Sydney. This speeds up every API call on the site, not just these games.
- **Two trips per guess instead of four, done side by side**: the day's puzzle and your result are read together, and your streak is read while the guess is saved (today is counted in if the guess won it). Daily (`api/daily.js`), Whose (`api/_whose.js`) and Triplets (`api/_connroute.js`). After a guess, Whose sends only what changed, not the year's names and the empty board again.
- **No wait for a wrong guess**: the server sends the next hint ahead (`peek`, one hint early; for Whose its tiles, cells and count), and the page shows it the moment you press Guess or Skip. The guess shows as "… name" until it's marked (`.gwguessrow.pend`). If it was right, the early hint is taken back and the win shows. A guess typed while the last is still being marked waits its turn instead of being dropped. The trade (owner's choice: smoothness over security): a script can read one hint ahead of where you are. The answer itself still only comes once you're done.
- Triplets has no hint to send ahead (its answer is the groups), so it just waits for the quicker server.
- `home.html` had been left on `?v=20261120l` by an earlier bump; it's on `20261120x` with the rest now.

Checked with the fake database slowed to 300 ms a trip (`e2eslow.mjs`): the next hint shows about 0.1 s after pressing Guess, and the marking arrives about 0.6 s after. In Sydney, a trip to the database should take a few milliseconds.

## 8.150 Cities: a duotone print, and the name burned in (asset version `20261120y`, `CACHE_VERSION` v77)
- **Duotone** (cities.css, one element, no SVG filter): the photo in greys (a black layer, `saturation`), multiplied by `--ct-m`, then screened with the dark ink. That gives dark ink + grey × (light ink − dark ink): black prints in the dark ink, white in the light one, every grey evenly between. `--ct-m = (light − dark) / (1 − dark)` per channel, worked out for each city and written next to its inks. An earlier try (lighten + multiply) left Sydney's mid-tones grey.
  - Inks, day / night:

    | City | Day | Night |
    |---|---|---|
    | Sydney | teal `#0b5560` and white `#f5f2ea` | deep teal and aqua |
    | Tokyo | charcoal `#28262c` and red `#ef5340` | black and the tower's orange |
    | Hong Kong | navy `#1c2654` and coral pink `#f7b4b6` | navy and neon pink |
    | Chongqing | chili brown `#351a18` and hotpot amber `#f3a866` | black and the bridge's red |

  - `contrast(1.12)` over it. The old wash and desaturating filter are gone.
- **Printed**: a fine halftone screen (4px dots) with the film grain, overlay-blended over the photo, under the page.
- **The name**: much bigger (`--ct-size`: 30vw for the two-character names, 20vw for SYDNEY, up to 30rem) and cropped off the bottom-left corner like a poster; on a phone it stands up the right edge, bigger too.
  - By day it's burned into the print (`color-burn`, a light tint of the dark ink, .85). At night it's a soft light screen (a light tint of the light ink, `screen`, .32). A first try with `color-dodge` and a dark ink left three of the four night names invisible.
- The owner asked to "try it and see": this is a trial, open to change.

## 8.151 Cities: the name is always whole (asset version `20261120z`, `CACHE_VERSION` v78)
- The city's name is never cut off now. It sits inside the frame (`left`/`bottom` = the paper border + 2vw/2vh, `line-height:1`). Its size is the smallest of:
  - `--ct-size`;
  - 30rem;
  - the frame's width ÷ `--ct-em`;
  - 60vh.

  `--ct-em` is the name's width in ems, measured in its own face: SYDNEY 5.12 (set to 5.2), 東京/香港 2.04, 重庆 2.0 (2.1). On a phone, standing up the right edge, its length is held to the frame's height the same way.
- The two-character names are now about the height of SYDNEY's capitals (`--ct-size` 15vw against 20vw; 22vw on a phone). Sized only by the width they could take, they were twice as tall and looked like a bug.
- Checked by measurement for each city at nine window sizes (1964 × 1216 down to 320 × 568, wide and tall): the name ends inside the frame in all 36.

## 8.152 Cities: the big cropped name back; the pictures printed like the theme (asset version `20261121a`, `CACHE_VERSION` v79)
- **The name** is big and run off the bottom-left corner again (as in 8.150: 30vw for the two-character names, 20vw for SYDNEY, `bottom: border − .2em`; on a phone, standing up the right edge, slightly off it). The owner tried the whole-inside-the-frame version (8.151) and preferred the cropped poster. `--ct-em` is kept in case a fit is wanted later.
- **The pictures** (Theme finder cards, Settings → Appearance and its minis; theme.js `CITY_DUO`): each city's thumbnail is now printed the way its page is.
  - The layers are a fine halftone, then the photo in greys (`saturation`), multiplied by the scale colour and screened with the dark ink (day pair).
  - The `background-blend-mode` rides in the swatch string after a `;`, because every place that draws a swatch writes `style="background:…"`.

## 8.153 Round 2 on the moderator-only themes (asset version `20261121b`, `CACHE_VERSION` v80)
The owner reviewed the seven new themes and the Cities Collection and gave feedback with reference images (scratchpad `images/49–62`, briefs `theme-brief.md` and `theme-brief-r2.md`). Five agents each revised their own files; shared changes were done centrally.
- **Shared**:
  - theme.js `skinJs`: a SKINS entry can name a script (`js:'xp'`, `js:'cities'`), loaded from `/skins/<js>.js` the first time that theme is on. The script watches `html[data-skin]`/`tt:look` itself and undoes everything when another theme is picked.
  - api/leaderboard.js `?weather=<city>`: Open-Meteo for the city's coordinates only (no key, nothing about the user), cached 15 min, codes put into words (`CITY_AT`, `WX_TEXT`).
  - The cities' clock element is `data-clock` now (it was `data-city`, which matched the page's own `[data-city]` rules).
  - Thumbnails updated for Bauhaus, De Stijl, Deconstructivism, Windows XP and Eco.
  - Seven photo credits added to About.
- **Downloads**: the owner allowed downloads without asking while away, on condition of a log. Every file is in `PHOTO-LOG.md` (repo root, not deployed):
  - XP's hill (Collina verde del Valdarno superiore);
  - Eco's leaf, sunflower, turbine, tree and solar panel;
  - DORFic's orange slice.

  Two agents rightly wouldn't take the go-ahead second-hand. Eco's and DORFic's photos were fetched by the coordinator with the agent's own script (scratchpad `agent-a/fetch-photos.py`, which cuts them out and logs each).
- **Bauhaus** (bauhaus.css): one designed column of square tiles (quarter and half circles, triangles, squares, stripes, a few spanning four) on a strict grid down the left. It's arranged differently per page from a list in scratchpad `agent-c/bh-gen.mjs`. The page stands to its right; it's one tile wide under 1100px and a band along the top on phones.
- **De Stijl** (destijl.css): the page is one grid of thick black lines; every panel, tile and button is a cell packed edge to edge, with some rows' lines running out to the window edges where colour planes sit. Home is a start screen of mixed-size cells (Timetable a big red 2×2); the full-view timetable reads as a Mondrian table.
- **Deconstructivism** (decon.css):
  - The greeting wraps on purpose (the hello small on a steel beam, the name large and light) and never triggers Home's shortening.
  - Every button, tile and card is a shard with its own cut, tilt and displaced second edge.
  - Type is mixed: torn page titles, a heavy-then-light poll question, alternating heading weights, a vertical "Forum" at 1100px and up.
  - Body text and the timetable are unchanged.
- **DORFic** (dorfic.css): Home's speed lines are lower. The timetable has a quiet honeycomb. One idea per page: the orange-slice sun with orbs and bubbles (games), a wireframe globe with line meshes (calendar/free), rings of light (revision/resources/notes), retro circles (Theme finder).
- **Frutiger Eco** (eco.css): a clip-art landscape built like Aero's: sky, cloud bank, a glossy green globe (from the existing map), glossy grass hills and path, cut-out turbines, tree, solar panel, sunflower and a leaf with dew. Arranged per page; at night with moon and fireflies. Nothing moves now.
- **Windows XP** (xp.css + xp.js): a real Luna desktop:
  - The taskbar is at the bottom; "start" is the Settings button and opens a Start menu. The page's buttons sit in the tray by a clock.
  - Home's page tiles are desktop icons. Its widgets are windows you can drag by the title bar on a computer with a mouse. Positions are kept in `msc.xpwin` (not synced); "Reset windows" is in the Start menu.
  - The timetable is one maximised window with an Address bar. The wallpaper is the hill photo.
- **Cities Collection** (cities.css + cities.js): the transit-line timetable was asked for and then withdrawn ("too tryhard"); none was built. Instead:
  - a weather postage stamp in Home's header, in the city's own weather words;
  - one print mark per city: Sydney's series line, Tokyo's crop marks, Hong Kong's postmark, Chongqing's barcode label;
  - small local details: a date stamp in the local style, the page's name in the local language, Tokyo's station-number box;
  - the CJK names raised onto the bottom edge;
  - paper labels under every line of text that sat on the photo.

  The coordinator also made the greeting fit again once the city's face and the stamp arrive (cities.js calls `fitHello`; it had been cut to "Welcome back, …").

## 8.154 Launched: the Cities Collection, Bauhaus, Deconstructivism; round 3 on the rest (asset version `20261121c`, `CACHE_VERSION` v81)
- **Released to everyone** (their `mod:true` removed): Sydney, Tokyo, Hong Kong, Chongqing, Bauhaus, Deconstructivism. Still moderators only: Coquette, DORFic, Frutiger Eco, Windows XP, De Stijl.
- **Theme finder**: the group "Analogue" is now "Retro-digital".
- **Cities**: the white haze over neighbouring tiles on hover. It couldn't be reproduced here, but its likely cause is gone:
  - the name and the grain were `mix-blend-mode` layers under the page, which Chrome's `backdrop-filter` doesn't always see blended, so a hover could show the name's pale tint through cards;
  - all blending is now inside the photo's own background: grain as its top layers, the day name as a darkened copy of the photo shown through the letters, the night name as a plain light wash.

  Checked pixel for pixel on hover on a GPU and in software: nothing changes outside the hovered tile. Ask the owner to confirm on their machine.
- **Bauhaus**: no flash between pages. The tile column was hidden and faded back in on arrival; now it's there from the first paint (in that page's arrangement) and only the contents fade (`TR.bauhaus` unchanged).
- **De Stijl**: the timetable is closed by a thick rule under the last period, which the time column and day lines end on (out to the window edges). The day's end time sits inside above it, and the space below is one empty cell (on wide windows the right margin cell holds the yellow plane).
- **Frutiger Eco**:
  - Every page composed like Home.
  - The flat solar clip-art replaced by a real photo (`eco-panel.webp`); `eco-solar.webp` deleted and its credit removed.
  - Gentle motion in a new canvas scene (`fx/eco.js`, `SCENES.eco`): clouds drift over two minutes, the turbine blades turn (the turbine photo split into `eco-turbine-tower`/`-rotor`), the leaf sways ~1.5° and dew glints. All off with Animation off or reduced motion. The scene reads its layout from eco.css.
- **DORFic**:
  - Patterns no longer clipped (the Theme finder circles, bubbles and globe sit whole in the margins and drop out where there's no room).
  - Page change: a 0.11 s fade out, then the next page fades in with an 8px rise.
  - Slow motion: the sunburst turns once in 12 minutes, the bubbles rise over 96 s, the rings breathe, the meshes drift.
  - The agent also offered a full-window view-transition version (fx.js and theme.js changes); not applied.
- **Windows XP (option B, chosen by the owner)**: every page is a window on the same desktop.
  - The wallpaper and the desktop icons (Home first, the current page selected) stay down the left from 1000px. One click opens a page; on Home a single click still selects and a double-click opens, as in XP.
  - Windows aren't maximised to begin with. Maximise is remembered in `msc.xpmax`, and theme.js now sets `xpmaxed` at first paint so a maximised page doesn't jump.
  - A Quick Launch "Desktop" button sits next to start (labelled on phones). The taskbar is 38px.
  - A small title bar flies from the clicked icon to the window as the page opens (off with Animation off).
- **Photos**: `eco-panel.webp` downloaded (logged in PHOTO-LOG.md, credited in About).

## 8.155 Everything but Windows XP launched; the cities' inks made consistent; Eco finished (asset version `20261121d`, `CACHE_VERSION` v82)
- **Released to everyone** (`mod:true` removed): Coquette, DORFic, De Stijl, Frutiger Eco (after 8.154's Bauhaus, Deconstructivism and the cities). Only **Windows XP** is still moderators-only. The owner writes the What's new entry.
- **Cities: one identity each, day and night** (cities.css). Tokyo's night was orange/amber against a red/charcoal day; Chongqing's night was red against an amber day. Now:
  - Tokyo is red and charcoal both times (night `#100e12`/`#ff5a44`, `--ct-m-n #ff5036`, night accent `#ff6f5a`);
  - Chongqing is amber and dark brown both times (night `#140c06`/`#ffa94e`, `--ct-m-n #ffa54a`, night accent `#ffaa52`);
  - Sydney (teal) and Hong Kong (navy/pink) were already consistent.
- **Frutiger Eco**:
  - The turbine is three layers (tower, turning blades, fixed nose `eco-turbine-nose.webp`), so the hub no longer swings round backwards.
  - New, larger, softer cloud banks (`eco-clouds-a/b.webp`, made from Aero's credited cloud photo, with irregular feathered edges instead of the rectangular fade).
  - The solar panel is now a dual-axis tracker, one tilted panel on a post (`eco-tracker.webp`, downloaded and logged, credited); `eco-panel.webp` was deleted and its credit removed.

## 8.156 Windows XP made to feel like a real XP PC; Coquette's bow credit removed (asset version `20261121e`, `CACHE_VERSION` v83)
Windows XP is **still moderators-only** (`mod:true`) until the owner releases it. Everything is in `skins/xp.css` and `skins/xp.js`; no shared files changed and the thumbnail is unchanged.
- **Single click** opens Home's desktop icons (the owner's request). Enter opens one too, and the arrow keys move between icons on every page.
- **Fake multitasking**: each page visited in this browser tab stays on the taskbar as a minimised window (`sessionStorage` `msc.xpopen`, six at most, never synced). The current page is the pressed button. Right-click a taskbar button for Restore / Close; a window's X closes it and goes to the desktop.
- **Feels instant**: hovering an icon, taskbar button, menu link or the Desktop button prefetches that page (same site, once each); pressing prefetches immediately. No new open animation.
- **Menu bar** under each title bar: File (Desktop, Close), View (Maximise/Restore, Refresh, Dark mode), Favorites (every page), Tools (Settings, Display, Accessibility), Help (What's new, About; from other pages these go Home and open there). Works by keyboard.
- **Explorer toolbar** on every page but the timetable: Back, Forward, Up (desktop), and an Address bar `C:\MSC Unofficial\<Page>` with a drop-down. The timetable keeps its own address bar and gains the menu bar.
- **Start → All Programs** cascades every page. **Ctrl+Esc** opens Start; Escape closes menus.
- **Desktop right-click** (wallpaper only): Refresh, Properties (Display settings); Home also has Arrange windows / Show the desktop.
- **XP tooltips** (taskbar, tray, caption buttons, toolbar; the clock shows the full date), **notices as a yellow balloon** above the tray, and **XP tab controls** for Resources' Year 11/12 and Revision's practice/test.
- **Left out on purpose**: Explorer's blue side pane (costs ~200px), XP cursors (blurry on high-DPI, override people's own), styled message boxes (alerts are the browser's), the Windows key (the OS takes it), a logon screen (full-screen cover), sounds, a status bar.
- **Cost**: menus and tooltips are built only when opened; nothing runs on scroll. Phones and touch screens get no menu bar, toolbar, tooltips or right-click menu. The only motion is the existing open effect, still off with Animation off or reduced motion.
- **Coquette**: the Pink Bow photo credit is removed from About and `images/th/cq-bow.webp` is deleted (Coquette uses no photos). Logged in PHOTO-LOG.md.

## 8.157 Synthwave: a new 3D theme, moderators only (asset version `20261121f`, `CACHE_VERSION` v84)
Owner's concept: split Vaporwave and Synthwave. Synthwave takes the 80s car, sun and neon look; Vaporwave goes pastel and surreal (8.158). Skin `synth`, `mod:true`, in the Theme finder's Retro-digital group after Cyberpunk.
- **Real-time three.js** (r170, self-hosted at `lib/three/three.module.min.js` plus `addons/Reflector.js`; MIT, LICENSE alongside). It is loaded by a dynamic `import()` from `fx/synth.js`, and only for Synthwave with Animation on. No new CSP hosts; sw.js precaches nothing new.
- **Scenes:**
  - timetable: a code-built 80s wedge car on a magenta grid road between low-poly crags with violet-blue lit edges, toward a banded sun;
  - Home: a skyline across a bay with lit windows and reflections, plus procedural palms (towers from Kenney City Kit Commercial, `models/synth/towers.glb`);
  - games/finder: a glass pyramid with lit edges and a banded planet over water;
  - calendar/free/revision and notes/resources/mahjong: quiet shore scenes, the sun on the sea with one palm.
  - Dusk in light mode, night in dark.
- **Round 2 (owner feedback):** the Kenney car and palms looked blocky. They were replaced by a car and palms built in code, and their GLBs deleted. The road went back to grid terrain with no palms.
- **Round 3 (owner feedback):** the road scene now follows the owner's reference.
  - The grid is bold: 4/3 m cells with a 2px core and glow.
  - The hills are low and low-poly, with an irregular edge along the road, a surface-measured grid at road density, and brighter facet ridges.
  - The road has two lanes (5⅓ m), with the car centred in the right lane.
  - `SPEED` is 1.4 m/s, so a grid row passes the foot of the screen about once a second (motion comfort).
  - The drive stills are WebP q58, about 102 KB desktop and 38 KB phone.
- **Comfort and cost:**
  - 30 fps cap (20 while a game is open), DPR ≤1 (0.7 on phones), MSAA on desktop only;
  - half-resolution reflection and bloom; paused when hidden (fx.js); never pointer-driven.
  - Pre-rendered stills (`images/synth/*.webp`, 20 files) show while loading. They show instead of 3D, and three.js is never fetched, with Animation off, reduced motion (site or OS), weak devices (deviceMemory ≤2, ≤2 cores, Save-Data), no WebGL 2, or inside iframes (Mahjong in Games, Theme finder preview).
  - The battery note is in the theme's new `note` field (theme.js), shown in the Settings / Theme finder row.
- **UI:** dark smoked glass panels, a lit horizon line on the header, page titles in Syncopate with a chrome gradient, Saira for text, a sunset-gradient primary button. `TR.synth`: the page sinks 8px out and rises 12px in; no cover.
- **Tools:** `tools/synth/` (not deployed): conv.py rebuilds towers.glb; stills.mjs re-captures the stills; README.md.
- **Credits:** About gets a new "3D credits" list (Kenney City Kit Commercial, three.js, Poly Haven). Downloads are logged in PHOTO-LOG.md.
- **Open for the owner:**
  - light panels in light mode?
  - the battery note in the finder's preview dialog?

## 8.158 Vaporwave reworked for moderators: pastel, surreal, offline-rendered 3D (same version)
Gated in `fx/vapor.js` by `NEXT` (localStorage `msc.ismod === '1'`). Non-moderators get exactly the old Vaporwave: the agent verified 264 frames byte-identical across pages, modes and sizes.
- **Direction:** pastel daylight (light) and dusky lavender-teal twilight (dark), checkerboards, marble, CRT, Win95 windows; the satire of digital tech. The neon violet and the car scene are gone, now Synthwave's.
- **Round 1:** code-drawn still lifes. The owner said it felt like "AI slop... because of the 2D generated sprites".
- **Round 2 (current):** every solid object is rendered offline in three.js (headless Chrome) with soft shadows, a glossy reflective floor and iridescent physical materials. They ship as webp: a floor plate plus subject groups placed beside the measured page column, and one portrait image per scene for phones. That is `images/th/vw-*.webp`, 58 files, 1.9 MB total; a page loads 60–190 KB.
- **Sky:** a real cloud photo (Poly Haven Kloofendal pure sky, tinted) drifting about 1.5 px/s. Only the sun/moon haze and the Win95 windows are still drawn in code.
- **Scenes:**
  - timetable: a bust on an Ionic column, a CRT with our own light burst, a glass pyramid, a plant;
  - calendar/notes: iridescent busts on pedestals;
  - Home: columns standing in still water;
  - games/finder: the ringed planet, moons and gem;
  - free/revision: marble steps to a glowing doorway over clouds;
  - resources/mahjong: a cube, cone and ball.
- **Win95 windows (code):**
  - the drifting Sunrise/Sunset window;
  - dialogs with the owner's lines: "This memory is read-only." [OK], "It's over" [OK], "An alternative environment has been detected." [View] [Dismiss], "Would you like to leave this place?" [Stay] [Escape];
  - an explorer window at `C:\<FIRSTNAME>\CONSCIOUSNESS\` (name from Home's greeting source, drawn only, never stored or sent).
  - At most one per page. The lines copied from the reference ("Do you want to escape?", "Burn the files?") were removed at the owner's request.
- **Next:** these fixed windows become the "entity" (owner's idea): rare DOM popups that dodge when closed and call back a few periods later. See 8.159 when built.
- **Render sources:** Poly Haven CC0 (Marble Bust 01, Television 02, Potted Plant 01, Marble 01 texture, the Kloofendal HDRI). The re-render scripts were in the session scratchpad (`vw3d/`) and are temporary.
- **Still to do at release:** the Vaporwave swatch and favicon colours in theme.js (around the THUMBS `vapor` entry and `FAV_STYLE`/favicon `vapor`) are the old violet; update them when NEXT becomes everyone's. Keep the old look reachable as an Original (see 8.x on legacy) if the owner wants.

## 8.159 Vaporwave round 3: the entity (visitor windows) and a scene audit, moderators only (asset version `20261121g`, `CACHE_VERSION` v85)
- **Scene audit:** the owner wanted 1–3 clear motifs per page and photos for busts. Each page against the references:
  - timetable: one photo head (Cleveland Museum of Art, Portrait Head of a Youth) on one Ionic column, against the sun;
  - calendar: one CRT showing the boot screen of our fictional 90s company, Opaline Systems;
  - notes: the Apollo photo (CMA 2023.108) in our own paint-program window, purple duotone with one glitch slice. This is the only photo treatment;
  - Home: two columns in still water and the moon;
  - games/finder: the planet and one moon;
  - free/revision: stairs and a doorway over a cloud floor made from the sky photo;
  - resources/mahjong: a magenta sphere and a glass pyramid.
  - Light-mode floors are crisp black and white. No rendered busts remain, and there are no palms.
  - `images/th/vw-*.webp` is now 48 files, 1.8 MB.
- **The entity** (`fx/vapor-entity.js`, loaded by fx/vapor.js for mods only): Win95 windows in a DOM layer (z 40, under toasts and sheets), draggable, never over the page column. On narrow screens only small dialogs appear, in a bottom corner, and never on the timetable.
  - **Behaviours:**
    - fade: leaves after 75 s, not while hovered or focused;
    - persist: e.g. Sunrise stays across pages until closed;
    - evade: the X makes it jump, twice, then it leaves with a last word.
  - **Pacing** (owner-editable constants at the top):
    - none in the first 2 sessions (a session resets after 30 min away);
    - at least 100 min between visitors, 20% per page load (about 7% on phones), at most 4 a day, one at a time;
    - call-backs 1–20 h later, 60% per load when due;
    - name events only after 5 visitors, at most once per 72 h.
  - **Content:**
    - the owner's lines;
    - threads ("It's over" then "It wasn't, actually."; Stay or Escape; "Do you wonder what's beyond this screen?");
    - the rare explorer `C:\{NAME}\CONSCIOUSNESS\` and "{NAME} is attempting to delete memories. Allow?";
    - Task Manager (thoughts.exe 99%), Recycle Bin (summer.zip, 0 bytes), Sunrise;
    - Opaline Systems ("Thank you for choosing tomorrow.");
    - one 90s web page (welcome.htm, hit counter).
    - "There is nowhere you can go" is held back pending the owner (mood guardrail).
  - **State:** per device in `msc.vwent`, never synced. The name is drawn only, never stored. The off switch is "Don't show these" in each window's system menu (`msc.vwent.off`).
  - **Moderator preview:** `?vwent=<id>`, `?vwent=next`, `?vwent=reset`, `?vwent=on`.
  - **Accessibility:** non-modal, never takes focus, Escape closes; `role="dialog"` with a label.
- **Synthwave road (8.157 round 3)** is in this version too.
- **Tools:** `tools/vapor/` holds the render pipeline (README, server, scene files, pack/ship, cut-out and grading). The sources are not in the repo; the README says where to get them.
- **Credits:** About → Photo credits adds the two CMA photos. About → 3D credits lists Poly Haven Television 02, Marble 01 and the Kloofendal sky (Marble Bust 01 and Potted Plant 01 are no longer used). PHOTO-LOG.md is updated.
- **Open for the owner:**
  - a Settings toggle for visitors (shared file);
  - "There is nowhere you can go";
  - the loud black-and-white floors under the full-width timetable;
  - whether the notes paint window could be mistaken for a real window.
  - The Opaline Systems name: no company by that name was found; an unrelated "Opaline Labs" exists.

## 8.160 Vaporwave timetable: the head rests on the floor, moderators only (asset version `20261121h`, `CACHE_VERSION` v86)
- **Why:** the owner found the head-on-a-column proportions "a bit weird". The CMA photo was taken straight on at eye level. On a 1.95 m column the head sat above the camera (1.35 m), so we looked up at the capital but straight at the face. It also read as a head on a stick, with no shoulders and no base to carry it.
- **Now:** the same photo at 2.43 m (about eight times life), resting on the checkerboard so its eyes sit on the horizon. That is the camera's height, so the photo's own perspective is right. It sits in front of the setting sun.
  - The size and distance are chosen to fit the timetable's left gutter at 1920 × 1080. On a phone it sits a little inward so it isn't cut in half.
  - An unseen body (`headBulk` in `tools/vapor/scenes.js`) gives it a round shadow and a contact shade, so it doesn't look like a cardboard sliver.
- **Files:** `images/th/vw-tt-left-{l,d}.webp`, `vw-tt-phone-{l,d}.webp` and the `tt` rows of `META` in fx/vapor.js. No other image changed (md5 checked).
- **Also tried:** a gallery pedestal with a socle, and a big head on a low plinth. The pedestal made the head small, and the marble blocks showed texture seams.
- Non-moderators still see the old Vaporwave (checked with `msc.ismod` blocked). Credits are unchanged (same photo).
- **Eyes (same day):** the owner found the head's direct stare uncomfortable, so its eyes are now behind a still glitch band. `tools/vapor/eyes.py` corrupts the band: smeared and slipped rows, pink and cyan channel split, a missing line. Run with band 538–668, span 150–700, seed 11. The scene loads `photo/youth-g-{l,d}.png`, and the README has the step. Nothing animates.
- **Fill-out mockups shown to the owner (not built):**
  - A: big vertical Japanese type (時間割) in the right margin;
  - B: VHS on-screen text (PLAY, time, a 1998 date);
  - C: a resident media-player window;
  - D: Win95 desktop icons.
  - They were made by injecting HTML in screenshots only; no site code exists for them.

## 8.161 Vaporwave timetable: a turned head, pale palms, the word 時間割, moderators only (same version `20261121h`, `CACHE_VERSION` v86)
- **Why:** the owner found the head-on stare uncanny ("one looking slightly off to the side could be better"), and asked for washed-out pale palm silhouettes and bright iridescent Japanese type (mockup A), after two reference images. Nothing since `20261121c` is committed and the Vaporwave images were never deployed, so the version stays at `h`.
- **The head:** the same object, Portrait Head of a Youth (CMA 1947.188), in the museum's alternate view 2, three-quarters on and looking to the right, into the page. Cut out with `cutout.py` (new fifth argument: drops the studio floor's grey shadow), graded as before, eyes at camera height (2.32 m). Its eyes are hidden by a glitched panel. The owner asked first for the glitch to "follow the perspective instead of being a 2D horizontal bar" (tried: `eyes.py wrap`, a band wrapped round the head as a cylinder), then for "a rectangle in 3d space rather than a flowing ribbon" and stronger, "so the eyes don't read at all". Now `eyes.py plane`: a flat rectangle just in front of the eyes, square to the face's turn, in perspective (long edges along the eye line, 12% shorter at the far end, which stands out past the profile in the air); inside, a coarse mosaic laid out on the panel, rows smeared and slipped along it, a few blocks of the theme's colours, the colour channels parted along it; solid; a soft shadow on the face under it. The cut-out is padded 80 px each side (the head stays centred), so the card is wider and casts the panel's shadow too. Seed 7. The flat and wrap modes are unchanged. `scenes.js` takes `head=` (`youth34-g`, the default; `youth34`, no glitch; `youth-g`, the head-on glitched one).
- **The palms:** `tools/vapor/palms.py` reduces CC0 photographs of palms against a sunset to their silhouettes (white, shape in the alpha). `fx/vapor.js` draws them far off at the horizon, after the sun and under the haze and floor, tinted pale (light: white to pale pink, about half there; dark: pale lilac to dusk pink). `ARR.tt.palms`: tall Washingtonias (Venice Beach) at the left edge, a Canary palm (Ballina) flipped at the right. Not on phones (the tall layout is one rendered picture).
- **The word:** `tools/vapor/word.py` sets 時間割 vertically in Yu Gothic Bold (rendered into the picture; no font shipped), filled with the photograph Soap Film 1 (CC BY 4.0) recoloured onto the theme's pastels, with a bevel, a pale line, a violet outline and three slipped rows. `images/th/vw-tt-word.webp` (472 × 1100). Drawn into the still layer, centred in the right margin, up to 0.95 of the margin's width and 0.78 of the horizon's height; hidden when the margin is under 170 px (so at 1366 and on phones). Static.
- **Files:** `images/th/vw-tt-left-{l,d}.webp`, `vw-tt-phone-{l,d}.webp` (re-rendered; md5 checked, no other render changed), new `vw-tt-word.webp` (the palm images came and went, see below); `fx/vapor.js` (META tt rows, `ARR.tt`, the palm and word drawing, the scene notes); `tools/vapor/` (`palms.py`, `word.py` new; `cutout.py`, `scenes.js`, README); `home.html` (the Soap Film 1 credit); `PHOTO-LOG.md`.
- **Checked:** 1920 × 1080 light, 2560 × 1440 dark, 1366 × 768, phone light and dark; a non-moderator still sees the old Vaporwave.
- **The word is the timetable's alone:** the owner said the other pages don't need it.

- **Later the same day:** the owner found the alt2 head "looking too far away from the camera", and the palms "too much".
  - The head is now the museum's view alt4, mirrored so it looks right, into the page: turned about 25 degrees (alt2 was about 50). Eyes at camera height (2.27 m), the same glitched panel fitted to it (`eyes.py plane 300 850 541 548 -.028 125 .07 80 7`). `scenes.js` default `head=youth4-g`. `eyes.py plane` now carries colours further past the outline (a slip off the end of the panel had drawn a black block).
  - The palms are out for now: `ARR.tt` has no `palms` (the entry is left in a comment; the drawing code stays). `vw-palm-*.webp` taken out of `images/th` (copies kept in the work folder, `palms-shipped/`), and their two credits taken out of About. Soap Film 1 stays credited (the word).

## 8.162 Vaporwave: a Windows 95 desktop (taskbar, chrome, a word a page, visitors about), big screens; Synthwave fixes; Theme finder pictures (asset version `20261121i`, `CACHE_VERSION` v87)
All of the Vaporwave and Synthwave work is still **moderators only**. The Theme finder pictures are for everyone. Nothing in this section is committed; everything up to 8.161 went out in the owner's push of 2026-11-22 (at `20261121h`), which is why this round takes a new version.

**Why:** the owner's notes on an ultrawide window (about 3440 × 1235), plus a design review they passed on ("See how this goes first"), plus two messages while it was being built (the Theme finder's icons "a bit ugly and out of date"; the labels' characters "vary in size massively").

**Synthwave (`fx/synth.js`)**
- The road's grid ran away from the camera (the hills came toward it). `uOff`'s sign was wrong; the wheels turned backwards too. Both fixed; checked by measuring the lines between frames.
- The car eases across its road after the pointer, a little behind it (time constant 0.55 s, turning slightly into the move), and goes back to its lane when the pointer leaves. Only the car: the camera never follows the pointer. Fine pointers only; not in the still.
- The film grain's hash was `fract(sin(dot(xy + seed…)))` fed large numbers, which can draw drifting streaks (the owner saw "a very subtle noisy scanning effect, almost like a digital rain", said of Vaporwave, though only Synthwave has grain). Replaced by a sine-free hash with a small frame counter.

**Vaporwave on big screens (`fx/vapor.js`, `tools/vapor`)**
- The plate (2880 × 1200) didn't reach the sides of a window wider than 2.4 : 1. New part `platew` (5280 × 1200, the same lens, so its middle is the plate exactly; `scenes.js`, `pack.py`), rendered for tt, cal, home, planets, solids in both modes, used only in such windows; wider still (over 4.4 : 1), it is enlarged about the horizon.
- `maxPx` for the reworked scenes 2.6e6 → 6.2e6: the canvas was being drawn small and stretched 1.3× on that window.
- The sky photograph is scaled once and moved a whole pixel at a time (drawn afresh at a new sub-pixel each frame, its grain shimmered); the haze no longer swells and fades (its colour bands crept as it did).

**The chrome (`skins/vapor.css`, the block "The reworked Vaporwave's chrome")**
- Windows 95 all the way, in lilac greys (`--w-face`, `--w-hl`, `--w-lt`, `--w-sh`, `--w-dk`, `--w-field`, `--w-ink`; dark mode a slate set). Every edge is the four-line bevel as an inset box-shadow (`--bev-out`, `--bev-in`, `--bev-down`, `--bev-thin`); `--shadow`, `--shadow-hi` and `--card-border` are set to it, so the site's own cards pick it up. Panels opaque. No offset shadows, nothing round (a blanket `border-radius:0` inside `.wrap`, dialogs and sheets, sparing dots, rings, spinners).
- Buttons raised, pressed in; the default one has a dark line round it; chosen toggles stay in over a two-colour dither (`--dither`); fields sunk and white; a drawn tick box; square switches; a select with its arrow button; dotted focus lines; 16 px scrollbars with arrows and a dithered track (WebKit; Firefox gets colours only).
- `:is(#_, …)` in the button and field rules is deliberate: an id in the list lifts the whole rule above the pages' own `#id` rules without `!important`.

**The desktop (`fx/vapor.js` `desk()`, `PAGE_LAY`; the CSS block "The reworked Vaporwave's desktop")**
- A taskbar along the foot of the screen (`.vw-task`, 38 px, `html.vw-desk` while it's there): Start (the Opaline tile, never a real logo), a button a page with this page's pressed in, a clock. Start opens a menu: the pages, the Theme finder, Settings (it presses `#themebtn`), and Visitors on/off (`msc.vwent.off`). Only pages the site already links to: **Notes and Student finder are linked from nowhere, so they aren't in it.** Hidden under 761 px, in zen, and while a game is open (`fx-quiet`). The site's own notes at the foot of the screen (`.ttnote`, `.mscnote`, `.mppill`…) are lifted above it. Not in frames.
- Twenty 16 × 16 pixel icons in `ICONS` (validated: 16 rows of 16, every letter in its palette).
- From 1500 px wide, each page's window stands off centre to the left (`html[data-vw-shift]`, done with body padding so nothing fixed is disturbed; set before first paint) and the scene's main thing takes the bigger right margin. The timetable is too wide to move. Notes' paint window moved to the right margin; the planet and its moon are anchored to the right margin.
- **A word a page** (the owner had said the other pages didn't need one; the review asked for one each, and this is the later instruction): `images/th/vw-word-<page>.webp` for the ten pages and the Theme finder (テーマ; `vw-tt-word.webp`, which was in the last push, is replaced by `vw-word-timetable.webp` and deleted), made by `word.py` (the long-vowel bar now stands upright; one slip a glyph). **All shown at one scale** (about 13.5% of the screen's height a character, less if カレンダー wouldn't fit), so a short word is shorter, not bigger. In the left margin (the timetable's in the right; Home's just right of its window), near the window on a very wide screen. A pale glint passes down it every eleven seconds (not with Animation off).
- A faint still grain over everything (`.vw-grain`, a 128 px tile made in code); every 13 s a heading's colour split widens for a moment (`vwca`; not with Animation off or Reduce motion).
- **Not done, on purpose:** scrolling the floor. The floors are rendered stills (their gloss and reflections are the point), and a perspective floor moving under half the screen is the kind of motion the owner finds queasy. Clouds already drift and the planets already bob.

**The visitors (`fx/vapor.js` `visitors()` rewritten; `fx/vapor-entity.js`; the CSS block "The visitors, reworked")**
- Places, not corners at random: each margin offers its corners and middle (`ORDER`); a place must clear the page's column, the scene's things and the word (`FX.vwStage.keep`, which the scene writes each frame), the taskbar and any other window; the best three are the page's places.
- On a screen with margins somebody is usually about: first after 2–5 s once the pointer has been still 2 s; passing windows stay 24–44 s; 5–12 s between the last going and the next; a second joins half the time; never more than two; none while a site dialog is open. On a narrow screen the old rare pacing, unchanged. All in `pace`.
- Two sorts of event: `ambient: true` (22 passing windows, repeatable, not one of the last seven) and the conversations (as before, once each, with follow-ups). New kinds: `notepad` (types itself), `player` (made-up track titles, no sound), `progress`. `stay:'shy'` goes when the pointer comes within 70 px. `smear: true` is a hung program: dragged, it leaves copies.
- They arrive and leave in a stepped glitch (`vwin`, `vwout`, scanlines over them while they do). Words type themselves (the full text is there for screen readers from the start). When a window's time is up **another pointer** (`.vw-cur`) comes and presses its X; a hung one it drags off, leaving a cascade.
- In the page's greys, so they belong in light and dark.
- Preview: `?vwent=a,b` shows two; `&vwlife=3` has the other pointer come for it after three seconds.
- With Animation off or Reduce motion: no glitch, typing, other pointer or moving bars.

**Theme finder pictures (for everyone)**
- The tiles' drawings (`THUMBS` in `theme.js`, hand-written SVG) had drifted from the themes. Thirty themes now show a real corner of their Home page: `images/tf/<id>.webp` (240 × 92, 144 KB in all), made by `tools/thumbs.py` from 1280 × 720 screenshots as the demo student. `SHOTS` in `theme.js` lists them; the drawing's ground colour shows until the picture loads. Vaporwave has two (`vapor`, reworked, for moderators; `vapor-old` for everyone else): **at release, drop the `vapor-old` branch.** The cities keep their photographs, Custom its drawing. Studio's is its timetable (its Home).
- **Redo them when a theme's look changes** (the script's header says how).

**Checked:** every page at 1920 × 1080 light and dark; 3440 × 1235; 5120 × 1235; 1366 × 768; phone; the Settings sheet; a game open; a non-moderator (old Vaporwave, no taskbar); visitors called up on eight pages; frames of the other pointer, the cascade and the dissolve. No page errors.

**Open for the owner:** whether the visitors are now too many (every number is in `pace`); the grain's strength (`.vw-grain` opacity); whether the windows should move off centre at all; the floor scroll, if they want to try it despite the above; whether Notes and Student finder should be linked (then add them to `TASKS`); Synthwave's drawing size on a big window (still capped at 1.35 MP, so it is stretched 1.8× at 3440 wide: raising it costs frame rate).

## 8.163 Theme finder icons drawn again; Synthwave: no grain, no flashes, a fast road, a 90s car; Vaporwave's grain off the page (asset version `20261121j`, `CACHE_VERSION` v88)
The owner's notes on 8.162, which went out in their push at `20261121i`. Nothing in this section is committed.

**Theme finder icons (for everyone)**
- The real captures of 8.162 were "a bit too cluttered"; the owner "quite liked how the old ones kind of summarised the general look of the theme". The `SHOTS` override is out of `theme.js`, and `images/tf` and `tools/thumbs.py` are deleted (they were in the last push, so they show as deletions). The drawn `THUMBS` are back.
- One new drawing, `vapornext`: the reworked Vaporwave (pastel sky, the sun, a chequered floor to the horizon, one Windows 95 window, the taskbar). Moderators see it for Vaporwave; everyone else keeps `vapor`. **At release, make `vapornext` the drawing for `vapor`.**
- Which other drawings the owner finds ugly or stale is not known yet; ask before redrawing more.

**Synthwave (`fx/synth.js`), moderators only**
- **No film grain.** The owner still saw noise, "especially noticeable in dark spots": that was the grain itself, added after the tone curve, so on black only its bright half showed and it flickered every frame. `uGrain` is now a still dither a level and a half deep (the seed never changes), only to keep the night sky from banding. Measured: a dark patch of sky changed 0.80 levels a frame before, 0.00 now.
- **White flashes in the city scene.** Reproduced: for one frame a pixel of a tower's glass came out as not a number (a black dot) and the bloom spread it into a white burst. `SANE` (in `PRE_F` and `COMP_F`) counts anything that isn't a sane number as black; the bloom's first pass averages its four samples by how dim they are, so one wild one can't carry it; the towers' glass is rougher (0.1 → 0.3). 3 flashes in 40 frames before, none in 70 after.
- **The road goes by fast:** `SPEED` 1.4 → 9 m/s. Keep it under 13 (past half a cell a frame at twenty frames a second the rows seem to run backwards).
- **A 90s car** in place of the wedge ("a bit too scifi"): `CAR_ST` (thirteen stations) eased into 89, each cross-section rounded, with a normal at every point so the paint shades as one curved surface; arches pushed in round the wheels; a flat tail with a lamp each side (red, amber, white), a plate, a skirt, two pipes; a small wing with a brake light; door mirrors. Pearl white, dark glass, no lit outline. Paint roughness 0.46: glossier, the sun's glint on the roof bloomed white.
- All twenty stills in `images/synth` regenerated (`tools/synth/stills.mjs`; the drive ones at `--quality 58`).

**Vaporwave (`fx/vapor.js`, `skins/vapor.css`), moderators only**
- The grain over everything was "a bit hard on the eyes" on the windows. `.vw-grain` is gone; the same grain is drawn into the scene's canvas only (`grain()` in `makeNext`, under the page's word), so the windows, their text, the taskbar and the visitors are clean.

**Checked:** the city scene frame by frame; the drive scene at 1600 × 900, 3440 × 1235 and on a phone; the stills; the Theme finder; a Vaporwave page at full size.

**Open for the owner:** which other Theme finder drawings to redo; whether the car's shape and colour are right; whether 9 m/s is the right speed.

## 8.164 Synthwave: the car lit, the hills stood back, a slow turn; Home's columns; the labels' glitch moves (asset version `20261121k`, `CACHE_VERSION` v89)
The owner's notes on 8.163, which went out in their push `e2b98a7` at `20261121j`. Nothing in this section is committed.

**Synthwave's road scene (`fx/synth.js`), moderators only**
- **Why the car looked unlit: two faults.**
  1. The tail's end cap was wound facing into the car. The paint is two-sided, so the shader turned its normal round and lit it as if it faced the sun: a flat white panel. `carArrays` now winds each end to face out.
  2. Three.js r170 ignores a material's `envMapIntensity` when the sky light comes from `scene.environment` (it uses `scene.environmentIntensity`, which is 1). So **every `envMapIntensity` in the file, and `DAY.*.env`, does nothing**: everything takes the sky's light at full strength, and the dusk's sky is many times the night's. The scenes were tuned by eye with that, so they are left alone. A material that sets `userData.envK = [dusk, night]` now carries the map itself (`makeEnv`) and gets that strength (`setMode`): the paint (`[.6, 1]`) and the small pale parts (the amber and white lamp parts, the plate, the hubs: `[.3, 1]`, the `pale()` helper).
- **The paint's shader** (`paint.onBeforeCompile`, uniforms in `rimU`, also `pal.paint`):
  - Shade on what it gives back of the sky: `uShade` (dusk 1.15, night 1.5) times three terms: darker towards the road, darker on what doesn't face up, darker on what faces us (the sun is ahead). At dusk what doesn't face up leans cool (`uTint`), or the shade on a white car is brown.
  - Its sheen is turned down where it mirrors the road (the sky's picture carries its orange rim on under the horizon).
  - The rim light: on what faces up above 0.9 m and turns away from us (the roof), magenta on the left to cyan on the right (`uRimA`, `uRimB`, `uRimK`). The wing's blade is edge-on to the camera, so its rim is a hair of light along the top of its trailing edge: twelve unlit boxes with vertex colours (`o.rim` in `carArrays`).
  - Real lights for the rim were tried first: they lit the hills too.
- **The lamps:** a halo sprite over each, and a round pink pool on the road behind the car (5 × 4.4 m, centred a metre behind the tail).
- **On the road, in this order** (`renderOrder`): the sun's long shadow 1, the lamps' pool 1.3, the dark right under the car 1.6, the reflection 2, the car 3, the halos 5. The shadows are multiplied onto the floor (`dark()`). The pool is not flagged transparent, or it would be drawn after everything else; it adds all the same. So the pool is cut off at the tail and the car is seen to stand in it.
- **The reflection:** the body again, upside down, additive, no depth test, fading out within 0.92 m of the road; only what faces back (the floor pan, mirrored, was a pale slab under the car, and the flank a smear under the near wheel). The lamps' is drawn five times, longer each time, so it runs down the road.
- **Depth:** the floor's grid fades with distance to a quarter (its edges to a half); the hills' lines are a third of what they were (`pal.crag` × 0.7 at night, 0.58 at dusk; were 1.85 and 1.5) and fade to a tenth between 16 and 260 m.
- **The turn:** where the pointer wants the car is smoothed first (half a second), then a critically damped spring (ω 1) carries it. A full crossing (2.9 m) is half done at 2.2 s and nine tenths at 4.5 s (was 1.3 s); the car turns 2.9° into it at most (was 5°, reached in a tenth of a second).
- The four `images/synth/drive-*.webp` stills are regenerated. The other scenes' stills are unchanged (checked by checksum), and the city, sea and pyramid scenes look as they did.

**Vaporwave's Home (`tools/vapor/props.js`), moderators only**
- "The column normals seem to be flipped": `shaftGeo` wound the shafts facing in, so the near side was culled and the far side's inside showed, lit the wrong way. Fixed.
- (The cut was made a little ragged again in 8.165; what follows is the clean one.) "I don't like how messy the cut is": `breakTop` (a jagged, open rim) is gone. `shaftGeo(…, cut)` slices the shaft on a slant, cleanly (`sl` 0.8 m a metre, towards `phi` -1.1, so the face is turned a little to the camera and the middle), each point above the slice brought down onto it at the shaft's width there, and returns the slice's face (`userData.cap`; its edge follows the flutes). `column({ broken:true })`, or `broken:{ sl, phi }`.
- `home` left, right and phone re-rendered in both modes: those six `images/th/vw-home-*.webp` changed and nothing else (checksums before and after); `META` rewritten by `ship.py`.

**Vaporwave's labels (`fx/vapor.js`, `word()`), moderators only**
- "The glitch effect on the katakana should be animated a little bit" (the review's "make it shimmer slightly" meant this; the pale glint of 8.162 is out). Time runs in spells of 3.7 s; four in five have one slip: a row of the type (3.5 to 10.5% of a character high) moves sideways by 5 to 13% of a character, overshoots for 60 ms, holds 0.3 to 1.4 s, sometimes jumps across once, and snaps back. The same sizes as the slips baked into the pictures (`tools/vapor/word.py`). A step, never a slide. None with Animation off.
- The word is drawn on a canvas of its own, padded either side, so a slipped row is never cut off.

**Asked for as suggestions only, nothing built: the car hidden by the timetable.** At 1920 × 1080 the car's roof is behind the last rows of Thursday and Friday; at 1366 × 768 all of it is behind the grid; on an ultrawide it is clear. What I put to the owner:
1. On wide windows, turn the camera so the road's end sits about three quarters across, and keep the car between the grid's edge and the road's end (the sun comes out from behind the grid too). Narrow windows stay as they are. My recommendation.
2. Bring the car nearer and lower, so its tail sits under the grid's last row. Only helps when the page is shorter than the window.
3. Let the car answer the page: hold the lane whose side has more open margin, or drop back when the pointer is over the grid.
4. Thin the glass of the cells over the car. Costs legibility; not recommended.

**Checked:** the car close up and at 1600 × 900 in both modes, after every change; the timetable page at 1920 × 1080, 1366 × 768, 3440 × 1235 and on a phone; the other three Synthwave scenes; the stills; Home in Vaporwave in both modes; fourteen seconds of frames for the label's slips (two seen, each about a second).

**Open for the owner:** which way to free the car from the timetable; whether the rim should be one colour, not two; whether the label's slips come too often or too seldom.

## 8.165 The column's break a little ragged; the sun's gaps rise; the car stands out more (same version `20261121k`, `CACHE_VERSION` v89)
The owner's notes on 8.164, which had not been committed (HEAD was still `e2b98a7` at `20261121j`), so this goes out with it under the same version. Nothing in this section is committed.

**Vaporwave's Home: the broken column (`tools/vapor/props.js`), moderators only**
- "Make the cut on the column a little bit more ragged": the dead flat slice of 8.164 was too clean; the jagged open rim before it was "messy". This sits between. `shaftGeo`'s `cut` takes `rag` (0 is the saw cut; `column({ broken:true })` now gives 1.3) and `seed`:
  - the face is a little uneven (a slow unevenness of 1.6 cm × rag and a finer one of 0.6 cm × rag);
  - one shallow step runs across it (2.6 cm × rag), its line wandering;
  - five flakes are off its edge, each a flat facet: a somewhat steeper plane that takes a wide, shallow sliver off the rim, three of them on the low edge where they show.
- Two things tried and dropped, so nobody tries them again: round scoops out of the edge looked melted, not broken; steep flakes, falling fast across the flutes, left a row of teeth down their ridges, like icing.
- The break's face (`userData.cap`) is now rings of facets (flat shaded) and not one fan, so the step and the flakes are crisp.
- `home` right and phone re-rendered in both modes: those four `images/th/vw-home-*.webp` changed since 8.164 and nothing else (checksums); `META` rewritten.

**Synthwave (`fx/synth.js`), moderators only**
- "Animate the gaps in the sun rising upward": the sun's shader takes `uT`; the gaps climb one spacing (a thirteenth of the sun's height) in about six seconds (`SUN_RISE` 0.16), thinning as they go and closing at 0.62 of its height, new ones opening at its foot. Measured on screen at 1600 × 900: 4.9 px a second, upward. Every scene with the sun has it (the road, the city, the sea and its reflection). Not in the stills (`uT` is 0 there, so the stills of the other scenes are unchanged, by checksum), and so not with Animation off or Reduce motion.
- "Make the car a little bit more salient, maybe by making the tail lights brighter": left to me. What I did:
  - each lamp has a far brighter middle (`o.hot`, colour 3.6, 0.7, 1.25: white-hot through the tone curve, pink in the bloom) inside the red bar (now 1.75, 0.06, 0.14);
  - more of the lamps' glow: the halo sprites (opacity 0.32 → 0.44, a little bigger), the pool on the road (0.45 → 0.62, 5.6 × 5 m), the lamps' reflection down the road (× 1.4);
  - a little more light on the body (`uShade` dusk 1.15 → 1.4, night 1.5 → 1.9) and a stronger rim (`uRimK` 1.3 → 1.75).
  The car is the same size and in the same place.
- The four `images/synth/drive-*.webp` stills are regenerated again.

**Checked:** the break close up and on the Home page at 1920 × 1080 in both modes, and on a phone; twelve frames of the sun over eight seconds (the gaps' edges tracked: upward, steady); the car close up, at 1600 × 900, and behind the timetable at 1920 × 1080 in both modes; the city, sea and pyramid scenes; the stills.

**Open for the owner:** whether the break is ragged enough (`rag`, one number); whether the sun's gaps should go faster or slower (`SUN_RISE`); the car and the timetable (8.164's four options, still unanswered).

## 8.166 Synthwave: the road and the bay change pages (asset version `20261121l`, `CACHE_VERSION` v90)
The owner was "concerned its too bright and cluttered" on the timetable and agreed to the swap. Moderators only, as the theme still is. Not committed.

- **Timetable now has the bay** (towers across the water, the sun behind them, palms to the right): the calm scene behind the page with the most to read. **Home now has the road and the car.**
- Three places hold the pairing and all three changed: `PAGE` in `fx/synth.js`, the still pictures' rules in `skins/synth.css` (computer and phone, dusk and night), and `SCENES` in `tools/synth/stills.mjs` (which page it opens for each scene).
- The stills in `images/synth` are named by scene, not by page, so none were regenerated.
- Nothing in either scene changed: the road's speed, the car, the camera and the towers are as in 8.165.

**Checked:** both pages live at 1600 × 900 in dusk and night, Home at 3440 × 1235 and on a phone.

**Open for the owner:** on Home at 1600 wide the car still sits half behind the tiles (its right half and lamp show past the column); on an ultrawide window it is clear. The camera turn suggested in 8.164 would still help here.

## 8.167 Synthwave: the palm leaves no longer shimmer (asset version `20261121m`, `CACHE_VERSION` v91)
The owner, after the swap of 8.166 put the bay behind the timetable: "is there a way to fix the shimmering of the palm trees leaves?" Nothing in this section is committed.

- **Why they shimmered:** at the bay's distance (about 95 m) a palm's leaflets are thinner than a pixel, and the bay's camera drifts (2 m either way over 140 s). Each leaflet crawls a twenty-fifth of a pixel a frame across the pixels' sample points, so it blinks in and out. The other scenes' palms stand still (their cameras don't move), so they didn't shimmer, but they were just as jagged.
- **The fix, `TAA_F` in `fx/synth.js`:** each frame is drawn a fraction of a pixel off from the last (sixteen places, a Halton sequence, by `camera.setViewOffset`) and folded into the frames before it (`TAA_K` 0.1: about the last ten frames are in the picture). So anything finer than a pixel is seen as its average and holds still. Nothing is reprojected; the scenes it runs in hardly move. The history is held within the range of the frame's 3 × 3 neighbours (`uCl` 1), so nothing that moves can leave a trail. It starts afresh on a resize and on a change of mode. Two render targets at the picture's size and one full-screen pass; the bloom and the final picture are made from the steadied frame.
- **Where:** every Synthwave scene but the road (Home's, which moves too fast to fold frames together), and never in a still (`STILL`), so the stills in `images/synth` are unchanged and need no re-render.
- **Measured** at 1920 × 1080 on the bay, 24 frames 120 ms apart: pixels in the palms' crowns that jump more than 24 levels from one frame to the next, 1.73% → 0.10%; the sky unchanged; the towers' window edges 0.77% → 0.25%; the reflection under the palms 3.0% → 0.8%. The sea's ripples are a little smoother; its reflections still break up as before. A looser hold on the history (`uCl` 3) gained almost nothing (0.07%), so it stays at 1.
- **Checked:** the bay (timetable) at 1920 × 1080 and on a phone; the sea scenes, light and dark; the pyramid scene over three seconds; the road (unchanged).

## 8.168 Synthwave: dark only, a pink and purple sky, Home's road to the right, a new street scene, the fronds sway, calmer reflections (asset version `20261121n`, `CACHE_VERSION` v92)
The owner on 8.167 ("I'm loving synthwave, looks incredible"), with five reference pictures. Nothing in this section is committed.

**Dark only, one look** (`theme.js` synth `both:false`)
- "I think this might work better if its locked to dark mode with the orange sun and purple sky like all the references", then "the sky should be more pink and purple and the sun kind of pinkish to orange to yellow so it stands out better".
- `DAY.night` is now a purple and pink sky (violet top, magenta-purple middle, hot pink at the horizon, a few stars) with the sun's glow held close (`wide` 0.6: wider, the orange mixed with the purple into brown).
- The sun has three colours foot to top (`uBot` pink, `uMid` orange, `uTop` yellow) and a pink rim (`uRim`): `SUN_F`, `DAY.*.sunMid` and `sunRim`. `DAY.dusk` is kept for the record but is never used.
- `skins/synth.css`: every `[data-mode="dark"]` rule is now `:is([data-mode])`, so the dark styles hold even when the saved mode is light (a `both:false` skin still gets `data-mode` from the saved setting; only `color-scheme` is forced). The base (light) values are dead but harmless.
- Stills: one a scene (`<scene>-night`, `-night-p`). The twelve `-dusk` stills and the two `shore-a` ones are deleted.

**Home (the road)**
- The road's end, the sun and the car sit to the right on a wide screen: `look.shift` (a lens shift by `camera.setViewOffset`, 9% of the width from 1.2:1 up to 1.6:1; nothing turns), and Home's `.wrap` moves left by up to 8vw (never more than its margin) in `skins/synth.css`.
- The hills start nearer the road (16 m at most from its edge, was 16 m more), so less empty grid shows; the right side keeps room for the street lights.
- Street lights now and then (45 to 120 m apart), on the right only: `lamp()` (a pole, an arm, a hood, a warm lens), a halo and a pool of light on the road each, coming by with the road, fading into the haze.
- The sun is bigger (`sunR` 128 → 170).
- At 1920 × 1080 the car is clear of the page; at 1366 × 768 the poll still covers part of it.

**The new street scene** (`kind === 'street'`: calendar, free periods, revision, and any page not listed; `shoreA` is unused now)
- "a hotel/shop front out on a wet street with a car parked out front and a city in the distance ... a very cozy, almost nostalgic feel. Keep it fairly simple". The owner thinks the palms and water are overused, so this scene has neither.
- On the right a hotel with a video shop on its ground floor, then blocks down the street: brick fronts drawn on canvases (`facade()`: colours, and what glows, so the lit windows light up and the brick doesn't), warm windows with blinds or a curtain drawn, cyan neon along the floors, a canopy with a pink edge and lights under it, `HOTEL` down a blade (cyan, framed pink), `VIDEO` over the shop, `OPEN` in its window (`sign()`: words stroked in light on a plane, in Saira).
- A second car, `CAR2`: an eighties wedge (no real car's lines), silver, one tail lamp across its back with brighter parts, slats over the rear window, crisper creases. `carArrays` now takes a definition (`CAR1`, `CAR2`: stations, wheels, glass zones, how many times the sections are rounded, and the car's own parts); the point counts follow the rounding.
- The street is wet: `STREET`, a Reflector shader like the sea's but still, the reflections drawn out down the street on damp asphalt and clear in the puddles. Street lights on the right. On the left a low wall with a pink tube, low buildings beyond, and the city (the same towers as the bay, `towers()` now shared) far off in the haze under the sun.
- The camera is still; only the sun's bands and the steadying move.

**The palms and the reflections** (mid-round notes)
- "give the palm leaves some subtle animation": the fronds sway (about six seconds a swing, a tip moving some 15 cm, in a breeze that comes and goes), the trunk still. A weight a vertex (`sway`, how far out from the crown) in `palmArrays`, the motion in `palmMat`'s vertex shader.
- "now the reflections shimmer": the sea's ripples finer than a pixel are left out (`a2`, `a3` by `fwidth`), each reflection is four samples drawn out down the water, and the Reflector has 4× MSAA off phones. Measured on the bay: the sea's pixels jumping more than 24 levels a frame 8.6% → 1.4%; under the palms 0.8% → 0%.

**Checked:** every scene at 1600 × 900; Home at 1920, 1366 and 3440 wide; the street at 1920 bare and under the Calendar, and on a phone; all ten stills.

**Open for the owner:** whether the street's car and hotel are close to what they pictured; whether Home's road should go further right at 1366 wide. (The Theme finder's Synthwave drawing has the new sky and sun colours; its shapes are unchanged.)

## 8.169 Synthwave: the sun crisp with its glow outside it, a haze from the horizon; the hotel scene rebuilt after the owner's picture (same version `20261121n`, `CACHE_VERSION` v92)
The owner on 8.168, which had not been committed (HEAD was still `bb04193` at `20261121m`), so this goes out with it under the same version. Nothing in this section is committed.

**The sun and the sky (every scene)**
- "The sun should be crispier with the fade radiating outward rather than inward": `SUN_F` no longer tints the disc towards its rim (that read as a soft edge). The disc is clean to a crisp edge; its glow is outside it, brightest at the edge and fading outward (`uHalo`, `DAY.*.sunHalo`). The sun's quad is `SUN_GS` (1.4) times the disc, to hold the glow. More of the disc's foot is pink.
- "The haze should fade up from the horizon and low around the sun, currently there's this big ball of glow around the sun": `SKY_F`'s two round glows (`pow(s, 6.)`, `pow(s, 60.)`) are gone. In their place a haze that rises from the horizon all round and lies deeper under and beside the sun (`uHz`, `DAY.*.haze`: fall-off and strength all round, fall-off and strength towards the sun). `uWide` and `DAY.*.wide` are gone.

**The hotel scene (`kind === 'street'`), rebuilt twice in this round**
- The owner was "really not keen on" the first street (8.168) and asked to "recreate this shot basically one for one, car and hotel on the right side, city and sun in the left". Their picture: a brick building with pink neon and a blue script shop sign, a lettered marquee beside it, a silver wedge parked in front, palms, a street light, the water and a skyline on the left.
- First rebuild: the entrance was a box of its own, with the brick building bent away from it at 42 degrees. The owner: "in the reference, the hotel sign is attached to an overhanging roof that protrudes from the actual store front, and the building is parallel to the one beside it. Yours looks weird because it awkwardly curves and doesn't architecturally make sense."
- **(Superseded by 8.170: the whole layout was redone round a street that runs to the sun.) Then: one straight frontage.** Two buildings side by side, their fronts in one plane (`O`, `BU`, `BN`, `onB(a, y, n)`: metres along the frontage, up, and out towards the street; `turned()` sets a thing on it), seen at 40 degrees:
  - the brick hotel (to +a): a painted front (`sheet()`: two canvases, the colours and what glows) with bricks, three floors of tall windows with curtains and balconies, pink neon tubes along its floors with their light painted on the brick, a ground floor of shop fronts; the shop's lit window with shelves, its name in blue script (`Video rental`), `OPEN late` in red;
  - the wing beside it (to -a), darker brick lined in blue, with the hotel's entrance on its ground floor (doors, `LOBBY`);
  - the canopy: a roof standing 4.6 m out from the entrance's wall over the pavement, on two white columns at its outer corners; `HOTEL` in outlined pink neon letters on its front and on its near end, its edges lined in blue and pink; a lit box on top of it against the wall;
  - the pavement a straight strip, its kerb parallel to the fronts; a tall street light with a curved arm; the wedge (`CAR2`) parked at an angle before the shop, seen from behind and to one side.
  - On the left: the quay's low wall, water beyond it (`STREET`'s `uQuay`: past it the ground is a clear mirror, not asphalt), palms (one at the picture's edge with its fronds hanging in from above, two against the sun), the city low and far off, the sun over it.
- Five real point lights (the doors, under the canopy, the shop's sign, the street light), so the car and the columns take the neon's colours; pools of light on the pavement and the road are added planes.
- The camera is three metres up and looks a little upward. `cams.W` is new: a third framing for a very wide window (`frame()` goes from L to W between 16:9 and 2.8:1).
- **Kept ours, on purpose:** the signs' words (the picture's are not copied: see the memory rule on reference text), the car (our wedge, not the picture's), and no person in the street.
- The script sign uses whatever script face the device has (`Segoe Script`, `Brush Script MT`, `Snell Roundhand`, `cursive`), so it differs a little between devices; the stills show this machine's.

**Stills:** all ten regenerated (the sun changed in every scene).

**Checked:** the hotel scene bare at 1920 x 1080 and 3440 x 1235, on a phone, behind the Calendar and Revision; the other four scenes for the sun and the haze.

**Open for the owner:** whether the canopy and its letters should be bigger; whether to keep the two palms (they called palms overused, but the picture has them); the sign wording.

## 8.170 Synthwave's hotel scene laid out again: the street runs to the sun (same version `20261121n`, `CACHE_VERSION` v92)
The owner on 8.169, still uncommitted (HEAD `bb04193` at `20261121m`): "The hotel scene still looks very sloppy." Their list, and what answers each. Nothing in this section is committed.

- "The original also has the vanishing point of the street scene at the sun, so the leading lines guide your eyes to the focal point": the street now runs straight away from the camera (-z) and the sun stands dead ahead down it (`sunDir = DIR(0, .06)`). The fronts are parallel to the street (one plane, `x = FX`), so the kerbs, the neon along the floors and the balconies all converge on the sun. The camera stands in the roadway near its left kerb, three metres up, turned 25 degrees right of the street's line, so the sun and the city are on the left and the hotel on the right (`yaw()` in `cams`).
- "Make the distant city much denser, and more of a cluster rather than a spread": 96 towers within about 150 m either side of the sun's line (a triangular spread, tallest in the middle), 480 to 520 m off. It was 25 strung along 470 m.
- "the buildings are on a landmass, maybe the other side of the bay": three low `islet()`s make a far shore under the city.
- "the road ends at a T intersection with a road running along the waterfront": the street ends at `ZT`; a cross road nine metres wide, its far kerb, a promenade with a row of lamps and palms, a low wall at `ZQ`, then the bay (`STREET`'s `uQuay`).
- "the streetlamp faces over the street": the lamps stand at the right-hand kerb with their arms out over the roadway; the tall one is beside the car's tail.
- "the car is parked parallel": at the right-hand kerb before the shop, its nose towards the sun; darker paint (it was a pale pink shape under the neon).
- The canopy is unchanged in idea (8.169): a roof standing out from the entrance's wall, now right across the pavement to two white columns at the kerb, `HOTEL` on its end (facing us down the street) and on its street side; its fascia is lit magenta and the tier on top blue, as the picture's are.
- **The ground is one wet surface now** (the reflecting plane), pavement and roadway alike, with low stone kerbs on it. Raised slabs of pavement, seen nearly edge-on against the low sun, took its sheen and came out as flat pale shapes; and the wet pavement mirrors the shop and the canopy, which is most of the picture's charm.
- The balconies are real (instanced slabs and iron bars standing 0.75 m out); painted on, they were flat at this angle.
- The palms: a short row down the left-hand pavement set well left, so the sun and the city stand clear; one near us whose fronds hang into the top of the picture; two beyond the entrance; a few along the waterfront.
- `cams.P` (phones) stands further back and turns only six degrees, so a tall screen has the sun, the canopy and the car.

**The owner's offer:** "If its easier, I could model the hotel myself." Told them it would help (my fronts are boxes with painted faces; a model would give real depth) and what the loader needs: one `.glb`, no Draco or meshopt, materials named by what they are (textures are dropped; the look is given per material name), metres, the front towards one axis, origin on the ground at a front corner, under about 30,000 triangles. `parseGlb` in `fx/synth.js` expects every node to carry a mesh, so a model from Blender needs a pass like `tools/synth/conv.py` first. Not started; waiting on them.

**Stills:** `street-night` and `street-night-p` regenerated. **Checked:** bare at 1920 x 1080 and 3440 x 1235, on a phone, behind the Calendar and Revision.

## 8.171 Vaporwave (moderators only): messages rare and rewritten, the word clean, the seams out of the renders, content in windows (same version `20261121n`, `CACHE_VERSION` v92)
The owner on the reworked Vaporwave, 2026-11-22. HEAD is still `bb04193` at `20261121m`; 8.168 to 8.170 are uncommitted under `n`, and this goes out with them. Nothing in this section is committed. Everything here is behind `html.vw-next` (moderators): the Vaporwave everybody else has was checked and is as it was.

**The messages (`fx/vapor-entity.js`, and `visitors()` in `fx/vapor.js`)**
- "Dramatically lower the chance of popups in vaporwave, right now there are WAYYY too many." 8.162 had made them the company on a wide screen (one or two about most of the time). That is gone. The passing windows (`ambient`), the second window, the short gaps: all removed.
- Their numbers: "A user should max see maybe 3 or 4 messages a day if they use the website a lot, logging in once or twice they might only see one. Most should appear when the user comes back to the website after a while and the message appears when they were away, but sometimes a message can appear right in front of them."
- How it works now (every number is in `pace`, at the top of `fx/vapor-entity.js`):
  - never more than `maxPerDay` (4) in a day, nor two within `minGapMinutes` (120);
  - **found waiting:** coming back after `awayMinutes` (20) or more with the site not looked at (its tab hidden, or closed), there is an `awayChance` (0.5) that one is there: no arrival, its words already written (`how: 'away'`, the class `vw-there`). Both a page opened after a while and a tab come back to count (`visibilitychange`, and `msc.vwent.active`, touched each minute and on `pagehide`);
  - **in front of you:** on any other page opened, a `liveChance` (0.04) that one arrives 20 to 90 s in, once the pointer and keys have been still 2 s: the glitch, the words typing;
  - one that isn't answered stays `stayMinutes` (3 to 7), then the other pointer closes it; meanwhile it is remembered (`msc.vwent.wins`: id, until, x, y) and is there again on the next page, in the same place if that is clear there;
  - one that has been seen can come again after `repeatAfterDays` (14); follow-ups as before; the rare ones (with the name) as before; a phone: half as often, 75 s, never on the timetable.
  - A simulation of these numbers: opening the site once in a day, one message a little over half the time; twice, 1.1 on average; five visits, 2.7; a school day and an evening of coming and going, 3.5; open all day, 4.
- **The words.** "Use only these text message popups" (their nineteen, in four groups: theirs, existential system messages, satire, absurd), "keep some of the original messages, and remove the corny ones", and "I like the playlist thing too, but the names are a bit corny. Make the names a bit more abstract and surreal, like indigo woman or lawnchairs."
  - Their nineteen are in as written (lower case, their buttons). `good morning` only between 5 and 12 (`hours`, new).
  - Kept from the first set: `readonly`, `over` (and `over-2`), `altenv` (and the Sunrise, now `hidden`: only its button opens it), `leave` (and `leave-back`), `wonder` (and `wonder-no`), `saved`, `renew`, `frozen` (now `thoughts.exe`, "This program is not responding."), `delete` (and `delete-allow`), `drive`, `taskmgr`, `bin`.
  - Removed as corny: the five notes that typed themselves, the three jobs (defragmenter, copying, dialling), the old web page, the shy window, `opaline`, `opaline-2`, `thanks`, `anyone`, `mild`, `forgot`, `nothing`, and the follow-ups `leave-stay`, `wonder-yes`, `delete-deny`. Trimmed: the task manager's `daydream.exe` and `opaline_update.exe` rows, the bin's `summer.zip` (now `New Folder`; Restore says "The original location no longer exists."), the explorer's "It was not always."
  - What they have in common, and the rule now at the top of the file: short, lower case, deadpan, a notification that says a little too much; nobody speaking as "I".
  - The player's six tracks: lawnchairs, indigo woman, glass fruit, soft appliances, pale escalator, second ocean (each with its Japanese). Made up; no real songs.
  - The drawer still knows `notepad`, `progress`, `web` and `stay: 'shy'`; nothing uses them.
- For moderators: `?vwent=<id>`, `?vwent=next` (arriving), `?vwent=away` (found waiting, new), `?vwent=reset`, `?vwent=on`, `&vwlife=`. Start's switch is now called Messages.
- **For the owner to decide:** `privacy` ("your data has been shared with 157 licensed partners") is satire, but on a site that holds real sign-ins somebody could take it as a notice about this site. It is in, as asked; flagged to them.
- Tested in headless Chrome with a made-up history: found waiting on a page after 30 minutes away; arriving after 23 s; nothing inside the gap; nothing past the day's four; carried to the next page (in its place, or moved if that is under the page there) and its answer kept; a tab come back to after 26 minutes; a failed roll; a phone; a phone's timetable (none).

**The word (the katakana)**
- "The katakana should also be unglitched by default, and occasionally glitch out. Currently the two glitch effects stack and it just looks weird. I love the iridescent look of the characters." The pictures had slipped rows baked in, and a row slipped over them every 3.7 s besides.
- The eleven `images/th/vw-word-*.webp` are made again clean (`tools/vapor/word.py`: no slips unless a seventh argument asks; an output ending `.webp` is saved at half size). The fill, bevel and outline are untouched.
- `word()` in `fx/vapor.js`: clean; time in spells of 34 s, seven in ten with one glitch of 0.5 to 1.2 s, in steps of an eighth of a second, each with one to three rows slipped (one doubled, pink and cyan), one step in five clean. None in a visit's first 12 s; none with Animation off. Seeded from when the visit began. (This file's `rnd()` gives small first numbers from small seeds: seed it through `hash()`, as here, or the first draws all come out low.)

**The seams ("fix the weird seams around the pillars and some other rendered items")**. Three causes, all found by raising the contrast on the owner's two screenshots:
- **The marble.** Poly Haven's `marble_01` is a photograph of a wall of marble blocks: its joints drew a grid up the columns and across the steps, each block a different tone. `tools/vapor/marble.py` (new) makes one unbroken, repeating marble from the insides of the blocks; `props.js` `marble()` reads it. Home's columns and the staircase are rendered again.
- **The moon on the water** was a plain rectangle of light drawn in code: its sides stood on the water as upright lines beside the column. Now a soft path (`glint()` in `fx/vapor.js`).
- **Shadows cut off at the picture's edge.** A group is cut from the 2880-wide picture it was rendered in; where its shadow ran out of that picture it stopped dead, and on a wide screen the page stands the group away from the edge, so the cut showed (the broken column's shadow in light and dark, the pyramid's at dusk, a faint shade at the left of four more). `tools/vapor/pack.py` now feathers a group towards such a side. Every group's left and right edges now end at an alpha of 4 or less.
- **Files:** 18 of `images/th/vw-*.webp` changed (home left, right, phone; stairs right, phone; and, feathered only, cal right, solids left and right, tt left; each in l and d); the plates and the rest are byte-identical (md5 checked before and after). `META` in `fx/vapor.js` rewritten by `ship.py`.

**The staircase.** Mid-turn: "also the staircase top stair seems to be misaligned." The steps were placed in the world's frame from a point that was not the landing's, so the top one sat half a rise under the landing and off to one side of the line the others came down. `tools/vapor/scenes.js`: the flight is now set out from the landing in the doorway's own frame, the landing being its first step: every step one rise down, one run out and the same way along.

**Windows ("try putting the timetable and some other things inside their own windows 95 style window, instead of leaving them floating")**. CSS only, at the end of `skins/vapor.css`; no page's markup changed. Where a heading is followed by what it heads, the heading is drawn as the title bar and the next box as the body, each with its own part of the frame (`--win-top`, `--win-mid`, `--win-foot`).
- The timetable: a window of its own under the header's, titled Timetable; the week's switch is its toolbar; the grid stands on a sunk white ground (`.grid::before`); on a phone the day buttons are part of it.
- Games and Revision: a window a section, the section's name in the title bar (Play with your year, Multiplayer, Arcade, Study, Practice, Leaderboards); the year's buttons and the "Go to practice" link become a toolbar row.
- Home: the page tiles and today's games in a window (Programs), the forum in another. The poll is left as it is: it is a panel already, and it has too many states (minimised, staged, the reel of past polls) to restyle safely.
- The Theme finder: one window, as the Calendar and the rest already were.
- Checked at 1920 x 1080 in light and dark, 3440 x 1235, and a 390-wide phone.

**Their hotel.** "ok ill model the hotel myself in blender." `models/synth/cinema.blend` is in the working tree, untracked: theirs, in progress, not touched. What the loader needs is in 8.170.

**Seen, not fixed:** on a phone, a game tile whose name runs to two lines (Daily Guess Who, Whose Timetable?, Hong Kong Mahjong) has its second line cut off in Vaporwave. It was so before the windows (measured both ways) and is so in the released theme too. Flagged to the owner as a separate job.

## 8.172 Vaporwave's windows centred again, messages edited, the Theme finder in windows; Synthwave's street rebuilt round the owner's own model (version `20261121o`, `CACHE_VERSION` v93)
The owner on 8.171: "Much better, I'm very happy with vaporwave now. Only a few things, then a decent chunk of work for synthwave." Nothing here is committed. HEAD is still `bb04193` at `20261121m`; 8.168 to 8.172 all go out together.

**The version is bumped (`20261121o`, v93) although `n` was never committed.** The service worker serves scripts and styles from its cache and refreshes them in the background, so whoever reviews a local build sees each change one visit late. The owner had asked for a Theme finder window that 8.171 had already built: most likely they were shown the stylesheet from before it. A new version empties that cache. Both peer sessions were told; the next free version is `20261121p` / v94.

**Vaporwave (moderators only)**
- "It might be better to recentre the windows in vaporwave, its a bit jarring when you change pages and the window suddenly moves, and its generally uncomfortable to look at." 8.162's off-centre windows are gone: `PAGE_LAY` has no `shift`, and the `html[data-vw-shift]` rules are out of `skins/vapor.css`. Every page's window is in the middle.
  - Home has a column in each margin and its word beside the window. The right-hand column now stands out past the word (`ARR.home.clear`, and `wordPlan()` in `fx/vapor.js`, which works out where the word goes before anything is drawn). On a screen whose margin can't hold both (a 1536-wide laptop) the word gives way.
- The messages (`fx/vapor-entity.js`):
  - "Remove the 'your subscription to summer 1998 has expired' and replace it with your subscription to MSC Unofficial": `renew` now says "Your subscription to MSC Unofficial has expired." (title Subscription).
  - "Remove the 'it wasn't actually' and 'some of them came back anyway' follow ups": `over-2` and `delete-allow` are out. Two follow-ups are left (`leave-back`, `wonder-no`). The file's note on voice now says a follow-up that explains or softens the first message spoils it.
  - "Readd the notes that type themselves but make them less corny. I like the one where it says something along the lines of 'remember to' and then blank": four notes, each left unfinished: `remember to`; `things to remember: 1. 2. 3. where i put the`; `to do: 1. reply 2.`; `hey / hey, sorry / never mind`.
  - "The defragmenter, copying and dial up also works": back as they were. "'Opaline OS is still running' works ok": back, without its follow-up.
  - A job found waiting shows where it ended (its bar full, its last line), not its start.
  - 48 messages now.
- "The theme finder could maybe do with a window to match the other pages": it was one window for the whole page (8.171). Now as Games is: its heading, note and two switches are one window; each group of themes is a window with the group's name in the title bar; the original themes, folded, are a window that is only its title bar until opened.
- "The staircase could be moved slightly to be less obstructed": it ran off diagonally under the page's window. `tools/vapor/scenes.js` `ALONG` is 0: a straight flight, square to the doorway, coming down towards us inside the margin. `vw-stairs-right-{l,d}` and `vw-stairs-phone-{l,d}` rendered again (the only four images that changed; md5 checked).

**Synthwave's street (`kind === 'street'`: Calendar, Free periods, Revision), moderators only**
The owner modelled the scene themselves: `models/synth/cinema.blend` (theirs; untracked; not touched), open in Blender with the MCP add-on listening on localhost:9876. Their words: "its pretty bare bones": the cinema (a round stepped canopy with neon rings, a tower and fin, CINEMA in letters round the canopy), a block for the video store, a box where the car goes, raised blocks for pavements, a rough camera. "Use the second reference image strongly, that is the visual direction I'm going for" (the wet street with the cinema, the record shop and the parked car). "I'm changing the cinema and some other things later to keep it different."
- **How the model gets to the site.** `tools/synth/cinema.py` (new) reads a glTF export of it and writes `models/synth/cinema.glb` (175 KB): the parts by what they are (`building`, `structure`, `glass`, `letters`, `neon <colour>`, `sidewalk`), and a layout in the file's extras (`parseGlb` hands it over as `M.$`): the car's box, the shop's box, the ground's extent, each pane of glass, the building's front wall, where the neon is, the sign's lines, the model's camera. `tools/synth/README.md` has the table of names that matter and the three steps to update. I read and exported through the add-on only; their file was not saved or changed.
- **Nothing in the page knows the model's shapes**, so they can change it: `fx/synth.js` dresses the parts by name and places everything else from the layout.
- **The sign.** "I wanted the CINEMA sign to actually look like neon tubes wrapped in the shape of the letters ... with the current letters I have becoming a black holder." The letters are an Art Deco face: heavy blocks and hairlines. `cinema.py` unrolls them (they follow the canopy's curve), draws their faces, and traces two kinds of line: round each heavy stroke, set in 4.5 cm from its edge; down the middle of each hairline (thinned, then walked end to end). Corners become short bends. The page makes the tubes (`tubeAlong`). The letters are black.
- **The neon lights what is near it** in the shader (`glowLit`): rings of light and points, from the layout, so the canopy's steps each take their ring's colour. Real lights for a dozen tubes would cost too much; there are five real ones (lobby, under the canopy, forecourt, shop, the tall street light).
- **What the page adds:** the wet ground (one mirror: road, forecourt and paving alike; the model's raised strip of road is drawn flat); a lit lobby behind the glass, with frames on the panes; the video shop built on its box (brick, pink neon, tall windows, a lit shop with shelves of tapes, two stands and a counter seen through its window and door, "Video rental" in blue script, "OPEN late": our wording, as before); our wedge in the car's place; a tall street light by the car's tail and plain ones up the street and along the water; a rail at the water's edge; palms; the city and the sun as in 8.170. The sun stands at the street's vanishing point.
- **The park** ("some kind of park like/grassy area off to the left ... really just be there to fill the space on widescreen monitors"): it starts at the model's left-hand end, so an ordinary screen doesn't see it; between it and the street is the same wet paving.
- **The camera** ("definitely not final ... It needs to be below the roof of the cinema so the neon is visible"): where theirs is, but 2.5 m up (theirs is 3.7), turned 14.5 degrees right of the street (17 on a very wide screen; theirs is 26), a 25.5 degree lens. That puts the sun in the left margin and the cinema in the right, with the page's window between. A phone stands nearer and looks at the cinema.
- **Things the owner should know about their model:** several meshes are inside out (the building, the pavements, the glass); the converter doesn't mind. From the street only "EMA" of CINEMA faces us: the word runs round the far side of the canopy. `Cube.012` is a pavement but isn't named one (it is found by its shape).
- `.vercelignore` now keeps `models/**/*.blend` off the site: a `.blend` carries the folder paths of the computer it was made on.
- Stills: `street-night` and `street-night-p` made again.
- Checked: bare at 1920 x 1080, 3440 x 1235, 1536 x 864 and a phone; behind the Calendar and Revision; the other four Synthwave scenes still load (no errors).
- The 8.170 street (the brick hotel) is replaced. Its code is in the scratch folder only (`vw/street4-full.js.txt`); it was never committed.

## 8.173 Synthwave's street: a plaza inside the left-hand pavement's L (version `20261121p`, `CACHE_VERSION` v94)

The owner (2026-11-23), after 8.172: "Looks really good. Only one change: I think the left side looks a bit unfinished, could you make it look more like a wet, reflective concrete plaza? Add some subtle tiling and bollards to fill it out a bit more. A simple bench or something might also help. It would go inside that L shaped strip of pavement under the city in the composition". Not committed by Claude.

- **Where:** the left-hand pavement in the model is one L (a strip along the street, an arm along the waterfront road). The plaza is the ground inside it: from the strip's inner edge (`plX`) left to the model's end (`parkX`), and from the arm's near edge (`parkZ`) back past where we stand. All three come from `layout.walks`, so they follow the model if it changes.
- **The paving is in the ground's own shader** (`STREET` in `fx/synth.js`: uniforms `uPlaza` x0, z0, x1, z1; `uPave` the concrete's colour; `uTile` the slab, 1.2 m). The ground stays the one wet mirror. Inside `uPlaza` it is paler, wet all over, each slab slightly different (how wet, and how level: the reflection steps a little from slab to slab), with thin dark joints. The joints are averaged over the pixel (a box filter), so distant rows fade out instead of crawling. A scene that sets no `uPlaza` has no plaza.
- **Bollards:** dark posts with a band of warm light under the cap, half a slab in from each kerb, every second slab: four along the far kerb, a row along the street-side kerb. Two instanced meshes and one mesh of light patches (`pools`).
- **The bench:** slats on two iron ends, facing the bay with its back to us, placed where the sun lies on the slabs (in the left margin on both an ordinary and a very wide screen).
- **The park's edge:** a low wall of the plaza's concrete with the hedge behind it (it was a bare black hedge), and the path's small lights moved nearer so the first shows on a very wide screen.
- Tuned down after the first render: slab-to-slab variation, joint darkness and the bollards' brightness (the owner asked for subtle).
- Stills: `street-night` made again; `street-night-p` came out identical (a phone doesn't see the plaza).
- Checked: bare at 3440 x 1235, 2560 x 1305, 1920 x 1080, 1536 x 864, 1366 x 768, 1024 x 768, 820 x 1180 and a phone; behind the Calendar at 1920 and 3440; five live frames compared (the joints and bollards hold still; only the sun's bands and the fronds move, as before); the other Synthwave scenes, a Vaporwave page, Plain, and a non-moderator page load with no errors.
- **Seen, not changed:** on a tall tablet (820 x 1180) the far street lamp's lens mirrors in the road as six short dashes (the road's six-sample smear, there since 8.172; small bright things show the samples).

## 8.174 Synthwave: the scenes change pages (version `20261121q`, `CACHE_VERSION` v95)

The owner (2026-11-23): "make the new cinema scene the homepage and the road seen the games page. The current games page is really good so it can be moved somewhere else." Not committed by Claude.

- Home: the cinema's street (it is also what any unlisted page gets). Games: the road and the car. Calendar, Free periods, Revision and the Student finder: the pyramid. Timetable (bay) and Notes, Resources, Mahjong (shore) are as they were.
- Changed in the three places the pairing lives: `PAGE` in `fx/synth.js`, the stills' rules in `skins/synth.css`, `SCENES` in `tools/synth/stills.mjs`. The still pictures are named by scene, so none were remade.
- Home's page no longer moves left on a wide screen (that was to clear the road). Games is not moved: its page is wider than Home's and the old rule assumed Home's width. The road scene still sets its own picture to the right (`look.shift`).
- Checked: Home, Games and Calendar load their new scenes with no errors at 1920 x 1080.

## 8.175 Synthwave's street: the road is rough wet asphalt, the plaza real concrete (version `20261121r`, `CACHE_VERSION` v96)

The owner (2026-11-23), with seven photographs (four of wet asphalt at night, three of wet concrete): "I think the current reflections are too clean and perfect, it looks more like water or a mirror. Could you try to give the road more of a rough look like real wet asphalt (first four images). The concrete reflections can be a bit cleaner, you could maybe get a stock photo of concrete so it looks like it has real texture." Not committed by Claude.

- **What changed is one shader** (`STREET` in `fx/synth.js`) and what feeds it. The ground is still one mirror; its picture is no longer shown as it is.
- **Streaks:** the mirror's picture is smeared down the screen from its own mipmaps (`makeSea` switches them on for this scene only; the other scenes' water is untouched). Eleven samples in a line (seven on a phone), strongest in the middle with a long tail. The length follows how rough the ground is: up to a fifth of the screen's height either way on the road, about a fiftieth on the concrete, next to nothing in a puddle or on the bay. It is squeezed so it never crosses the horizon (`uCot`, set in `frame()`).
- **Grain:** each pixel takes its samples from a slightly different height (a fixed scatter from `gl_FragCoord`, the same every frame), so a streak is grainy and a small lamp gives a streak instead of six copies of itself (the dashes noted in 8.173 are gone).
- **Real surfaces:** two textures made by the new `tools/synth/ground.py` from Poly Haven's CC0 scans (logged in `PHOTO-LOG.md`, credited in About → 3D credits): `images/synth/ground-asphalt.webp` (the road's grain) and `images/synth/ground-concrete.webp` (the plaza's tone, gloss and dips). 200 KB together, fetched only when the street is drawn live. If one fails to load the ground is smooth and the scene still draws.
- **The road:** darker, no mirror puddles any more; pores give little back, a few grains glint; rougher and wetter patches some metres across.
- **The plaza:** the same slabs, joints and bollards as 8.173. Its reflections are softened but still readable (the sun, the city, the bench), with the concrete's own marks and patches of standing water.
- **A trap found on the way:** the first version looked like choppy water. The cause was roughness changing sharply every half metre (a noisy texture multiplied up and clipped). Roughness now changes slowly; the README and the comment over `STREET` say so.
- Stills: `street-night` and `street-night-p` made again.
- Checked: bare at 3440 x 1235, 2560 x 1305, 1920 x 1080, 1536 x 864, 1024 x 768, 820 x 1180 and a phone; behind Home at 1920 and 3440; five live frames compared (road and plaza hold still; only the sun's bands and the fronds move, as before); every Synthwave scene, a Vaporwave page, Plain and a non-moderator page load with no errors.
- Not measured on real hardware: the cost. The shader takes 11 samples of the mirror where it took 6, plus four small texture reads, and the mirror's mipmaps are remade each frame (at half the screen's size). Checks here ran in software rendering, which says nothing useful about a GPU.

## 8.176 Synthwave: the water's flicker (version `20261121s`, `CACHE_VERSION` v97)

The owner (2026-11-23): "Also theres still a lot of flickering where ever theres water". Not committed by Claude.

- **Measured first.** Forty consecutive frames of each scene on a steady thirtieth-of-a-second clock; each pixel's average change from one frame to the next. Freezing the scene's time changed almost nothing in the water, so it was flicker and not the swell. It sat along the waterline, in the reflections of small bright things (lit windows), and on the windows themselves.
- **Three causes, three fixes** (all in `fx/synth.js`; the README has them as traps):
  1. The water's long swell was finer than a pixel towards the horizon, so it was noise that changed every frame. It now fades out by its own footprint, like the finer ripples already did (`SEA`'s `a1`; the same for the street's bay in `STREET`). Far water is calmer; near water is as it was.
  2. The mirror's picture was drawn with each frame's fraction-of-a-pixel shift (the steadying's). At half the screen's size that moved every lit window on and off its pixels. The mirror is now drawn from the same place every frame (`makeSea`).
  3. The towers' windows had hard shader-drawn edges, which the steadying turns into twinkle. Their edges are now a pixel soft and blend into the neighbouring window (`towers`).
- **Steadying:** `TAA_K` .1 to .06. Measured cost: 1 to 2 per cent less crisp overall, about 5 per cent on what moves (fronds, the sun's bands, the near water).
- **Result** (average change per frame in levels of 255, and the share of pixels changing by more than 4 a frame):

  | where | before | after |
  |---|---|---|
  | bay scene, the water | 0.61, 3.1% | 0.12, 0.0% |
  | bay scene, the towers | 0.38, 1.5% | 0.21, 0.1% |
  | street, the bay | 0.85, 4.9% | 0.16, 0.4% |
  | street, the far city | 0.43, 2.1% | 0.27, 0.9% |
  | pyramid scene, the water | 0.45, 1.7% | 0.25, 0.6% (the turning pyramid's reflection is real motion) |
  | shore scene, the water | 0.11, 0.0% | 0.05, 0.0% |

- **Tried and left out:** softening the water's reflections (reading them from the mirror's mipmaps). With fixes 1 and 2 in, it added almost nothing (0.18 to 0.15), so the reflections stay as crisp as they were.
- **What is left:** the far city's windows in the street scene still twinkle a little (they are one or two pixels each), and the stars a very little.
- Stills: bay, pyramid, shore and street made again (the far water is calmer in them; window edges softer). The road's stills are unchanged.
- Checked: all five scenes draw with no errors; bay and pyramid compared by eye with before (same pictures).
- **Not seen on a real screen:** all of this was measured in software rendering at 1280 x 720. The causes don't depend on the graphics card, but how the result looks at the owner's size and refresh rate is for them to say.

## 8.177 Synthwave and Vaporwave on every size of screen; the messages placed loosely (committed by the owner in "synth again" while still stamped `20261121s`; it first ships as `20261123h`, v103: see 8.178)

The owner (2026-11-23): "Looks perfect I think, my only concern now is whether it holds up on different screen sizes. Same with vaporwave too, make sure the hero images are always visible for common screen sizes. In the cinema scene, the cinema and distant city are the hero images, the video rental shop might be partially visible but is mainly for wide screens. In vaporwave, make sure the katakana is visible. Also make the popup placements a bit more loose and random, just keep them out of the center of the screen." Not committed by Claude.

**Audited first.** Every page of both themes at fourteen browser-window sizes (1280 x 600, 1366 x 650, 1440 x 790, 1536 x 730, 1920 x 950, 2560 x 1300, 3440 x 1235; tablets 1024 x 700, 1180 x 750, 768 x 950, 820 x 1100; phones 360 x 700, 390 x 760, 430 x 850), with the page and without it. Both themes had only ever been composed on a very wide window. What turned up:

- Synthwave's street: a tablet on its side lost half the sun; an upright tablet and a phone lost the city altogether; on a laptop the shop's wall stood in the page's right margin and the cinema was behind the page. The other four scenes kept their things at every size (the pyramid's planet was half off a phone).
- Vaporwave: no katakana on any page at 1280 px; none on Home or the timetable on any laptop; the timetable's head and word both hidden on every laptop (its windows ran the whole width); other pages' things half under the window or off the screen's edge.

**Synthwave's street** (`fx/synth.js`; `tools/synth/README.md` has the table):

- The camera stands in one place on every screen; only the lens changes with the screen's shape (`look.cam`, which `frame()` uses when a scene has one). 16 : 9 is exactly as it was (its still came out identical), and so is 2.78 : 1 and wider (the owner's window).
- Narrower than 16 : 9, down to a phone: the same view from side to side, more sky and wet ground. A phone takes in nine tenths of it.
- Wider, to about 2.1 : 1 (a laptop's browser window): the same view from side to side, a little less sky and foot. The cinema's neon is then in the page's right margin, and the sun in its left. From there it opens out to the wide view.
- The pyramid's phone camera is turned a little further right, so most of the planet is in.
- Stills: a third for the street, `street-night-m` (1200 x 900), for a tablet on its side; `street-night-p` and `pyramid-night-p` made again. `skins/synth.css` now gives every upright screen the tall still (an upright tablet used to get the middle half of the wide one) and the street's `-m` up to 13 : 8. `tools/synth/stills.mjs` makes it.

**Vaporwave** (`fx/vapor.js`, `skins/vapor.css`; `tools/vapor/README.md` section 5):

- A scene's thing that would not stand whole in its margin is drawn smaller about its foot until it does, in the middle of the margin; never under 0.42 of its size. It goes by how far the thing itself reaches from its foot (`sl`, `sr`, `st` in `META`), measured from the pictures by the new `tools/vapor/reach.py` (and by `pack.py` for a fresh render). The planet's ball is what is fitted; its rings may run off.
- The page's word shows in any margin of 84 px or more (it needed 170). One size on every page still, unless the margin is narrower than the word.
- Home in a narrow margin: the word stands over the broken column, which is drawn short enough to end below it.
- **The timetable's windows now stop short of the screen's edges from 1280 px wide**, by about a fifth of the screen's height a side (never under 128 px nor over 200): at the full width there was nowhere for the head or the word. At 1366 x 650 they are 1080 px wide (they were 1346); at 1920 and wider nothing changes. This is Claude's call, one rule in `skins/vapor.css` after the timetable's grid, and the owner's to reverse.
- The margin is measured to where the page's windows begin, not to the column's padding (`wrapBox`).
- Not done: a tablet and a phone. There the page's windows fill the screen; the word is in each page's title bar only. Left alone rather than push the page's content down; offered to the owner.

**The messages** (`fx/vapor.js`, "the stage"): they stood in nine fixed places (the corners and middles of the margins). Now a random place anywhere down either side, a different one each time. Never over the page's column (a window may lean 24 px over its edge; not at all on the timetable), whole on the screen, above the taskbar, clear of another window. Claude's additions: one may stand partly in front of a scene's thing or the word but never hide more than half of it, and of the places it could stand one that hides less is the likelier. A fleeing one goes well away if it can. On a screen with no room at the sides (under about 1300 px wide on most pages) it is still one small window near a bottom corner, now a little in from it, and it no longer sits on the taskbar.
**Checked** (headless Chrome, software rendering; the owner has not yet seen these on real screens):

- Synthwave: all five scenes at the fourteen sizes, live, no errors or warnings; the street also at eight in-between shapes (square, 2 : 3, 16 : 10, 16 : 9, 2.3, 2.5, 2.7 : 1); the still fallback (Reduce motion) at six sizes for each scene, each choosing the right picture.
- Vaporwave: every page at the fourteen sizes, light, and six pages at six sizes, dark. On every page from 1280 px wide the scene's things stand whole and the word is there.
- The owner's window (3440 x 1235): Vaporwave's margins compared before and after, pixel for pixel: identical on every page. Synthwave's 16 : 9 still came out identical; its wide framing is the same numbers as before from 2.78 : 1.
- At 1920 px two things moved, both because they had been touching an edge: the staircase now stands clear of the window (it ran 2 px under it), 87 px further right; the glass pyramid moved 10 px in from the screen's edge. The word moved up to 10 px on Home, Games and the timetable (the margin is measured to the windows now).
- The messages: called up about 450 times over three runs, nine page-and-size pairs. In the last run, read from where each was put (125 of them): none over the page's column beyond the 24 px lean (none at all on the timetable), none off the screen or on the taskbar, both sides used. (The earlier runs read where each was drawn, and caught some a few pixels off in mid-arrival: that is the arrival's own jolt, not where they stand.)
- A harmless notice turned up while checking: on Home in Vaporwave the browser reports "ResizeObserver loop completed with undelivered notifications". It comes from Home's own greeting-fitter (`fitHello`), not from any of this, and nothing is wrong on the page.

## 8.178 The merge with origin/main, and the release of Synthwave and Vaporwave (version `20261123h`, `CACHE_VERSION` v103)

The owner (2026-11-23): "resolve merge conflicts and release both synthwave and vaporwave". Not committed by Claude: the merge is resolved and staged in the working tree, for the owner to finish in GitHub Desktop (Continue merge) and push.

**The merge.** The owner had committed the working tree ("synth again", 23c3504, still stamped `20261121s` / v97) and pulled origin/main: eight commits from another session (the Saul theme's tune, surfaces, favicon and card; Studio's tiles and poll note; the timetable header's buttons), stamped `20261123g` / v102.

- 29 conflicts in 16 files (the twelve pages, `vault.html`, `games.js`, `sw.js`, `theme.js`). Every one was the version stamp and nothing else: checked by masking the stamp on both sides of each.
- Resolved by taking the lines and setting one new stamp everywhere, later than both: `ASSET_V` `20261123h`, `CACHE_VERSION` v103. Neither old stamp is left in any file.
- Verified: with stamps masked, each of the 16 files is byte for byte what `git merge-file` makes of the two sides and their common ancestor. Line endings kept as they were.
- Nothing of either side was dropped: Home keeps the new credit line in About; `index.html`, `sw.js` and `theme.js` have the incoming changes.
- Versions from here on follow the other session's way: the day's date and a letter. Next free: `20261123i` / v104. Both other sessions were told.

**The release.**

- **Synthwave:** `mod:true` taken off it in `theme.js`. That is all it needed: the picker, the Theme finder (it was already in Retro-digital) and `readState` go by that flag. Its note about battery stays.
- **Vaporwave:** the reworked theme is Vaporwave now.
  - `fx/vapor.js`: `NEXT = true` (it was "is this a moderator"). The old scenes stay in the file, switched off.
  - `theme.js` `paint()` puts `vw-next` on `<html>` whenever the skin is Vaporwave. `skins/vapor.css` keys the whole new look off that class, and until now only `fx/vapor.js` set it, which on a reload arrives after the page is drawn: without this an ordinary visitor would have seen the old look for a moment on every reload. It comes off again when the theme changes.
  - The Theme finder's and picker's drawing of Vaporwave is the new one (`THUMBS.vapor`; the old dark one is gone).
  - The messages reach everyone on Vaporwave, as rarely as before. Calling one up (`?vwent=`, `&vwlife=`) is still for moderators.
- **Windows XP** is the only theme still `mod:true`. (The Cities Collection has no such flag: the Theme finder shows it to everyone, and did before this.)
- Not touched: `SHOWCASE` (the order the Popular strip falls back on), so Synthwave comes after the themes named there until its use is counted. What's new is the owner's to write.
- The credits both themes need were already in About (Photo credits, 3D credits). `.vercelignore` already keeps the `.blend` files and `tools/` off the site.

**Checked as an ordinary visitor** (no moderator flag on the device, and the call that would set one blocked, because the local mock answers that everyone is a moderator):

- Vaporwave on the timetable, Home, Calendar and Games, light and dark, 390 to 3440 px wide: the new look is on by the time the page's HTML has loaded (before the first paint), the taskbar is there, no errors.
- Synthwave on Home, the timetable and Games (a phone): the live scene draws, no errors.
- The Theme finder lists Synthwave and not Windows XP; a saved Windows XP still reads as Plain.
- `?vwent=checking` shows nothing to an ordinary visitor and a message to a moderator.
- Saul, Studio, Frutiger Aero, Cyberpunk and Plain load with no errors after the merge.
- After the merge and the release every Vaporwave page was shot again at the fourteen sizes as an ordinary visitor (and six pages dark): the margins match the shots taken before the merge.

**Phones and tablets twinkled more than a computer; steadied.** Releasing Synthwave puts it on phones, where its flicker had never been measured (8.176 measured a computer-sized picture only). Measured now on a phone-sized picture (273 x 532, as a phone draws it):

- A phone or tablet draws the picture smaller and without the smoothed edges a computer gets (`SMALL`: no multisampling), so everything small and lit (far windows, the sign's tubes, lamp heads, the bollards' lights, stars) is about a pixel across, and each frame's fraction-of-a-pixel shift moves it on and off its pixel.
- `TAA_K` is now .03 on those devices (it stays .06 on a computer): each frame counts for half as much.

  | where, on a phone | before | after |
  |---|---|---|
  | street, its busiest parts | 0.70 | 0.42 |
  | bay (the timetable), its busiest parts | 0.77 | 0.41 |
  | pyramid scene | 0.63 | 0.46 |
  | shore scene | 0.50 | 0.26 |

  (average change per pixel per frame, in levels of 255; what is left is partly real motion: the fronds, the sun's bands, the turning pyramid.) Cost: 3 to 6 per cent less crisp, and what moves is a little softer.
- Loosening the history's clamp instead was tried first and did little (about a tenth), so it is as it was.
- On a computer nothing changed: the bay, pyramid and shore measure the same as in 8.176 to two decimal places, and so does the street outside the palm's moving fronds. The street's new laptop and tablet framings measure like its 16 : 9 one.
- Not done, and worth trying on a real phone: multisampling on phones (twice or four times), which is the proper cure and costs the graphics chip more.

## 8.179 Synthwave's street: the cinema side, no longer washed out; the car (version `20261123i`, `CACHE_VERSION` v104)

The owner (2026-11-23), with a close view of the right-hand side of Home's scene: "I think its maybe the color grading or something, but the right side of the synthwave homepage scene just doesn't look good. It's possibly too washed out? The neon looks a bit too pale, and the car also looks a bit awkwards". Not committed by Claude.

It was not the colour grading (the last pass is untouched, and so is the left half of the picture: 0.02 levels of difference). It was what the right-hand side was made of. All in the street's block of `fx/synth.js`:

- **The canopy was grey because its four colours were added together.** Each neon ring lit everything within three metres, so every tier of the canopy got blue, green, yellow and red at once, which is a pale grey. Now a tube lights what is close to it, strongly, and little beyond half a metre (`glowLit`): each tier takes its own ring's colour. The same for the fin's and the sign's tubes.
- **The tubes were pastel because they were mixed towards white.** They had 7% of white in them "so they bloom", and the tone curve at the end lifts whatever is dim in a bright pixel: blue came out sky blue, green came out mint. `TUBE` now gives each colour with its two lesser channels held low. The car's lamps and the sign's tubes got the same treatment.
- **The sign:** its tubes hot pink (they were nearly white) and half as thick again (at 2 cm they were under a pixel from where we stand); the black letters catch a little of their own light.
- **The building:** the sky's reflection on it turned well down, and the canopy made matt. Half-glossy, it wore a pale sheen from the sky and from the two lamps in the forecourt. It is now a dark shape against the pink sky with its neon on it.
- **The shop:** darker brick; the neon's light on the wall kept close to the tube (it reached nearly three metres down at full strength: the whole wall was pale pink); no pale band behind the tubes; dimmer lit windows upstairs; a deeper blue sign whose bright middle is its own colour and not white (`sign`, `lite`).
- **The car:** dark and glossy (a black-violet paint that shows the sky along its top and creases) instead of silver, which under a pink sky is pink all over and shows every flat panel. Dark alloy wheels (silver discs were two pink plates), red lamps kept red, black door mirrors.
- **The "police light" on the car's roof** was the blue fill lamp in the forecourt, at head height just ahead of the car: the roof showed it back to us as a white-blue dot at the top of the windscreen. It now stands below the car's waist, where nothing that faces up can see it; it still colours the kerb, the car's flank and the cinema's wall.
- The white dots in the cinema's and the shop's windows were the same thing (a lamp in mirror-smooth glass); both panes are no longer mirrors.
- The street lamp's halo is smaller (the big pale one read as a patch of fog).

**Stills:** `street-night`, `-m` and `-p` made again.

**Checked:** stills at 16 : 9 and at the owner's 3440 x 1235, before and after; live with the page at 1366, 1920 and 3440 wide and bare on a tablet and a phone; all five scenes and four other themes load with no errors. Flicker measured again on a computer, a phone and the wide window: the right-hand side is the same or slightly steadier (0.11 to 0.10 on a computer; the sign's thicker tubes help).

**Not done:** the car's shape is unchanged. If it still looks awkward as a shape, that is the next thing to look at (it is drawn in code: `CAR2`).

## 8.180 Three small things, and the car left as it was for now (version `20261123j`, `CACHE_VERSION` v105)

Not committed by Claude.

- **Synthwave's card in the Theme finder, and its favicon:** the sun's dark bands ran out past the sun on both sides, as lines
  across the sky (the owner: "tiny bug in the icon, the sun bands extend past the sun"). They are cut to the sun now
  (`theme.js`: a clip path in the card's drawing, a clip in the favicon's).
- **Vaporwave: the three buttons at the right of every page window's title bar** are Windows 95's own three, the same as the
  messages' windows have: raised grey keys, Minimise and Maximise together and Close a little apart; a bar at the foot, a
  window with a thick top, a cross. They were three flat squares, and Maximise was only its top bar (the owner: "the windows
  should also use these symbols ... it currently just uses a straight line which doesn't read as anything"). One variable,
  `--v-caps` in `skins/vapor.css`, drawn with layered gradients so it keeps the theme's light and dark colours; the header
  window and every section window use it. The raised keys are Claude's reading of "use these symbols" (the request named the
  symbols, not the keys).
- **The street's parked car: nothing changed on the site.** The owner found it awkward ("it could be the tail lights which kind
  of imply movement"), learned it was built in code, and asked for "a CC0 model from online" instead. From a sheet of CC0
  candidates they picked the four-door saloon of GGBotNet's "PSX Style Cars" (OpenGameArt, CC0), which was converted and tried
  in the scene: parked, lamps unlit, no glow on the road. They then found its "pixelated textures stick out a bit", and stopped
  the swap: "I'm not sure if it really is the best car model. Before you continue, how many tris is the current and how many
  can I afford?" So the working tree has the old wedge again, and the trial is parked in the session scratchpad
  (`car/parked/`: the converter, the converted model, the page code). `PHOTO-LOG.md` lists what was downloaded.
- **Measured for that question** (the street, 1920 x 1080, one frame, every pass):

  | | triangles a frame |
  |---|---|
  | the street with no car | 346,654 |
  | with the wedge built in code (what is live) | 362,414: the wedge is 7,880 triangles |
  | with the saloon | 347,282: the saloon is 312 triangles (and one picture 128 px square) |
  | for comparison: the bay, the road, the pyramid, the shore | 79,054; 31,878; 24,304; 12,216 |

  Everything in the street is drawn twice a frame (the picture, and the wet ground's mirror), so a car costs twice its own count.
  What a car model may be, as told to the owner: up to about 20,000 triangles without a second thought (12% more than the
  street draws now), 50,000 at the outside; its file and pictures under about 500 KB together (the cinema's model is 179 KB,
  the two ground pictures 204 KB, three.js itself 692 KB); pictures 1024 px square, 2048 at most. At the size the car is
  seen (250 to 350 px long) nothing past about 15,000 triangles shows. These are judgements from the counts and the files'
  sizes, not from frame times on real hardware, which have never been measured for this theme.
- What the page needs of a model, whoever picks it: `.glb` or `.obj`, CC0, no maker's badge on it, its parts named by what
  they are if it has no picture (paint, glass, lamps, tyres, trim), or one picture with texture coordinates if it has.

## 8.181 The street's parked car: the owner's chosen model (still version `20261123j`, v105; not committed by Claude)

- The owner: "this model is what I'm going for" (Shotkey's Alfa Romeo 164, Sketchfab; they supplied the zip), "try it in the
  scene first ... Really all that needs to be clear is windows, lights, license plate, tyres, wheels".
- **Its licence is CC BY-SA 4.0, not the CC0 first asked for.** Told to the owner. Credited in About (3D credits), with the
  change and the same licence stated. The two files made from it are CC BY-SA 4.0.
- `tools/synth/car.py` (new) writes `models/synth/car.glb` (4,180 triangles, 131 KB, shape unchanged, real size 4.56 m) and
  `images/synth/car.webp` (1024 px, 16 KB): the model's photograph-based picture redrawn in flat colours by what each part is.
  The maker's badges, the chrome lettering and the real registration plate in the original picture are gone; plates are blank.
- `fx/synth.js`: the wedge built in code is removed (`CAR2`); the car is an optional model (`EXTRAS`: the scene still draws if
  it fails to load); `parseGlb` keeps a part's own normals and texture coordinates. Parked: no lit lamps, no halo, no light
  on the road.
- **Not done (usage limit reached mid-task):** the street's three stills still show the old wedge (run
  `node tools/synth/stills.mjs --base <preview> --only street`); `tools/synth/README.md` has no section for the car yet; no
  flicker measurement or phone and tablet shots with the new car; the Games road car is still built in code.
- Checked: the street renders with the car at 16 : 9 and 3440 x 1235 with no errors; the loader change was run on all five
  scenes earlier in the day with the trial model.

## 8.182 The parked car after the owner's review: teal, lit by the neon, standing on the road, clear of the page (version `20261123k`, `CACHE_VERSION` v106)

Not committed by Claude. Both other sessions were told that `k` / v106 are taken and `20261123l` / v107 are next.

The owner sent a review of the car in the Home scene (six points), then "ignore the 4th point about grain, I think the crisp
look is good for synthwave", then "also make the taillights one straight beam going all the way across the rear like in the
actual car". What was done, point by point:

| The review | What changed | Where |
|---|---|---|
| "The red is outside the scene's palette ... I think dark teal would be a good accent" | The bodywork is dark teal, `#0f5a66` | `tools/synth/car.py` (`--paint`), `images/synth/car.webp` |
| "The neon isn't touching it ... magenta and cyan rim lights along the roof and trunk edge, soft streaks of the cinema's neon on the glass and paint, and the warm streetlamp glow on the roof" | The car's material works the cinema's and the shop's light out for itself (they are too far off for their real lights to reach): magenta along the roof and at the foot of the rear window, blue on the side turned to the shop, the pink sky in the side windows, the street lamp's glow in the rear one | `fx/synth.js`, the car's block in the street scene |
| "It isn't sitting in the wet road ... a blurred reflection of the body and a darker contact patch under the wheels" | Its shadow is drawn after the street lamp's light on the road (before, that light lay on top of the shadow and wiped it out); a dark patch under each tyre; a soft dark streak on the road from the car towards the viewer | same |
| "It's more detailed than its surroundings ... apply the same grain, bloom and colour grade" | **Nothing, on purpose** (the owner withdrew it) | |
| "Leave the lamps dark" | The lamps are unlit glass: darker reds and ambers than before, which had read as lit | `car.py` |
| "one straight beam going all the way across the rear" | The rear lamps are one bar from corner to corner (the model's picture had it, but its dimmer middle lengths were being sorted as bodywork, leaving three lamps) | `car.py` |
| "move it further right or forward so it clears the window at 16:9, 16:10 and ultrawide" | The car is parked further towards the viewer, by an amount worked out from the window: `look.place` | `fx/synth.js` |

**Where the car lands** (the page column is always 960 px wide, centred; computed with the scene's own camera and checked
against screenshots):

| Window | Car against the column | To spare at the right-hand edge |
|---|---|---|
| 1920 x 1080 and 1920 x 1200 | clear by 23 px | 23 px |
| 2560 x 1440, 2560 x 1600 | clear by 88 px (it stays at the model's place) | 200 px |
| 2560 x 1080 | clear by 77 px | 216 px |
| 3440 x 1440 | clear by 103 px | 563 px |
| 1800 wide | 8 px behind | 22 px |
| 1680 x 1050 | 40 px behind (a tenth of the car) | 20 px |
| 1536 x 864 | 78 px behind (a fifth) | 18 px |
| 1440 x 900 | 103 px behind (a third) | 17 px |
| 1366 x 768 | 122 px behind (two fifths) | 16 px |
| 1280 wide | 145 px behind (half) | 15 px |
| a tablet, a phone | the page fills the width; the car is at the model's place, as before | |

- **Below about 1850 px wide there is not room** for the whole car between the column and the edge of the screen: at
  1920 px the margin is 480 px and the car is 434 px across. There the rule keeps the tail in the picture and lets the nose
  go behind the column. The only other ways to clear it at those sizes would be a smaller or further car on the pavement, or
  a narrower page column; neither was asked for.
- The street lamp did not move. It stood by the tail of the car in the model's place; the car is now parked under it.
- Checked: all five scenes load with no error or warning (Home also in light mode and as an ordinary visitor). Flicker
  (40 consecutive frames, 1280 x 720, a phone, an ultrawide): the car's cells read 0.07 to 0.22 on a 0 to 255 scale, against
  0.06 to 0.17 before; the rest of the picture is unchanged. The swaying palm, which is meant to move, reads about 1 to 2 on the same scale.
- The car's triangle count is unchanged (4,180); the shadow, patches and streak add 12. `car.webp` is 15 KB.
- The three street stills were remade (`street-night`, `-m`, `-p`): they showed the old code-built wedge until now.
- Not done, and said to the owner: no interior or parking-light glow (the review offered it as optional). The Games road
  scene's car is still built in code.
- About's credit line now says what was changed (repainted teal, rear lamps as one bar), as CC BY-SA asks.

## 8.183 The street after the owner's second review: nothing near white, lamps that light things, haze, a puddle, a little movement (version `20261123l`, `CACHE_VERSION` v107)

Not committed by Claude. The owner committed 8.182 as "car 2" (8a096ae) and sent a second review of the Home scene. The
popup-messages session was told `l` / v107 are taken and `m` / v108 are next; the fork session had been told beforehand and
is now archived. `fx/vapor-entity.js` shows as modified in the working tree: that is another session's work, untouched here.

| The review | What changed | Where |
|---|---|---|
| "The wheels ... pull your eye straight to them. Darken them to a muted silver or gunmetal and cut the specular" | The wheels are a kind of their own: gunmetal with the street's mauve in it, nearly matt | `tools/synth/car.py` (`WHEEL`) |
| "The licence plate ... Drop its brightness a lot and give it a slight tint" | The plates are a kind of their own: a dim lilac | `car.py` (`PLATE`) |
| "The shop window is the largest near-white area ... Tinting them toward pale pink or lavender, or lowering their exposure" | The shop's room is lavender and about a quarter less bright (walls, floor, ceiling, till); its light on the pavement is lavender too | `fx/synth.js`, the video shop |
| "Turn down the brightness of the cursive sign too" | The script sign is two thirds as bright (2.2 to 1.45), and its blue on the wall with it | same |
| "A soft blurred reflection of the teal body and a darker contact shadow under the tyres" | A puddle on the road beside and behind the car that mirrors it (it reads the scene's own mirror picture, softened); a second, nearly black patch under each tyre. The dark streak of 8.182 is gone: it darkened the road and reflected nothing | `fx/synth.js`, the car |
| "The glow is a flat disc ... brightest at the head and fades smoothly, perhaps with a slight streak" | One picture of light with a steep falloff and a long faint skirt, and a thin level streak through the nearer heads | `fx/synth.js`, `streetLamp` |
| "All the halos are similar in size. Near lamps should have big, strong glare and far ones small and dim" | The glare's size and strength go by how near the lamp is: 8 m across by the car, about 4.5 m for the two up the street, 2.4 m along the waterfront | same |
| "The lamps barely light anything ... warm spill on the pole, the wall behind it, or the pavement below" | A brighter pool straight under each head; light on the pavement from the kerb outwards; each pole lit down the side that faces its head; the lamp by the car paints its warmth on the shop's brick; the waterfront lamps have pools now (they had none) | same, and `poleLit` |
| "The wet road under the lamps could show a stretched vertical reflection of the lamp head" | A faint streak on the road from under each head towards the viewer (not the lamp by the car: the puddle is there) | same |
| "Add a low-density global volumetric haze under the streetlights ... gives each lamp a faint light cone ... softens the neon signs into halos ... Keep the density low" | A faint amber cone under each head, strongest by the head and gone by half way down; a faint wide glow round the cinema's sign and the shop's. No change to the fog itself, so the picture behind the page is no brighter | same |
| "the right side is very static, maybe add some occasional flickering" | Two neon signs falter now and then: the last letter of the cinema's sign about once in 17 s, the shop's OPEN about once in 29 s, a second and a half each | `fx/synth.js`, the foot of the street scene |
| "the ocean should have a slight wavy shimmer (not the flickering from before) like the timetable page bay scene" | The bay has a slow swell: four sizes, each left out where it would be finer than a pixel | `fx/synth.js`, the `STREET` ground shader |

- **The true mirror image of a lamp head is never in the picture** in this scene: the heads are 6 to 7 m up and the camera
  2.5 m, so each one's reflection lies below the foot of the frame. The streaks are what rough wet asphalt shows instead.
- **Haze strength was set against the cinema.** At the first strength tried, the cone of the lamp by the car lay over the
  cinema's tower like a veil and the cinema went pale again (the complaint of 8.179). It is weaker now, and gone by half way down.
- **The faltering is small on purpose**: the owner is sensitive to flicker. Two small signs, rarely. The scene's frame
  blending turns each drop-out into a dip to about half, not a blink. The stills have none, and reduced motion has no live
  scene. If it bothers them, the two periods (17, 29) are in one line at the foot of the street scene; `update` can be removed.
- Checked: all five scenes load with no error or warning (Home also in light mode and as an ordinary visitor). Frame-to-frame
  change over 40 frames at three sizes is as before everywhere except the cell holding a sign that was faltering during the
  sample (under 1 on a 0 to 255 scale). The bay's movement is too slow to register there: between two moments a second apart
  the water changes by 1.6 on that scale on average.
- Not measured: frame times on real hardware. The additions are ten small cones, about forty sprites and flat patches, one
  puddle that reads the mirror picture five times a pixel, and four noise readings a pixel of water.
- The three street stills were remade.

## 8.184 to 8.186 The street: a little life, the car's glass, and a darker grade (version `20261123m`, `CACHE_VERSION` v108)

Not committed by Claude. The owner committed `20261123l` / v107 as "vapor" (7de152e); this work took `m` / v108. The
popup-messages session was told `n` / v109 is next. **The fork session ("School HTML timetable (fork)") is archived and could not
be told: it last believed `m` / v108 was its own next stamp.** If it is opened again, it must use `n` / v109 or later.

### Corrections to 8.183 (both found this round)

- **The lamp cones of 8.183 were never in the scene.** A `//` comment added at the end of a line in `streetLamp` swallowed the
  three statements after it (`cone.position.set ...; scene.add(cone);`). 8.183's notes and its summary described cones that
  did not render. Once fixed, the owner saw them and rejected them: "it narrows to a point and its way too thick. It makes the
  scene even more washed out". They are now removed entirely. To catch this class of bug, scan for statements after `//` on
  one line (the scratch script `vw/swallow.py` did; nothing else turned up).
- **The steadying (TAA) does not soften sudden changes.** 8.183 said it turned the OPEN sign's drop-outs into "a dip to about
  half". It does not: it clamps each pixel's history to the range of its neighbours this frame, so a sign that drops is gone in
  one frame. The faltering is now eased in code (below), and its dips go no lower than a quarter.

### 8.184 What moves on the cinema's side ("the right side is very static")

- **The cinema's neon chases like a marquee** (the owner: "Chase the cinema's rainbow bands so they light in sequence like a
  marquee, instead of just flickering one letter"). The four bands light one after another from the bottom, then the three
  lines up the tower; all hold for 2.6 s, then dim together to 58%; a round every 6.7 s. Each change is eased over 0.3 s. Their
  light on the canopy goes with them (glowLit's ring colours), and the wet road mirrors it. The model's red part held both the
  lowest band and the tower lines; it is split by height in the page. The one-letter flicker of 8.183 is gone.
- **The shop's OPEN still falters** about once in 29 s, now eased (a twentieth of a second) and never below a quarter.
- **A television in an upstairs window**: the shop's first upstairs window (the one a 16 : 9 screen shows at its right edge) is
  a dark room lit by a TV, with its light changing at each cut (every 0.3 to 3 s), in cool screen colours with an occasional
  warm one, eased. (That window was lit and the second one dark: they swapped.)
- **Moths circle the street lamp by the car**: six dots, each on its own tilted, wobbling round, brighter near the lamp. They
  are drawn after the steadying (a new `overlay` pass in `render`), because steadied, a dot moving a pixel a frame is held at a
  sixteenth of its brightness. No moths where the page covers the lamp (phones, tablets, narrow windows).
- **The lamp's glare breathes**: a few per cent, over about five seconds.
- None of this is in the still pictures.
- **Steam: tried three ways, then removed on the owner's word** ("I think you can remove the steam for now until the other
  fixes are in"). What was learnt, for when it comes back:
  1. From a grate behind the car: "it reads like exhaust or smoke from a parked car". The source must be seen.
  2. As puffs of one colour each: "too uniform and too solid". Wanted: wispy, layered noise rising at different speeds,
     15 to 25% opaque, thin at the source and billowing, fading as it rises; lit point by point by what is near; drifting with
     the breeze; in front of something dark (against the bright horizon it disappears). A shader that did all this was written
     and worked: two upright sheets facing the camera, a density built from three noise layers climbing at different speeds and
     bent by noise, thin at the source, widening, fading out by the top; lit per pixel by every lamp and neon near that point
     (point lights, the shop's tubes as segments, the cinema's bands as rings); premultiplied blending, at most about 22% alpha.
     It is in the transcript of this session, not in the code.
  3. From a vent in the cinema's front wall, beside the doors: **rejected**. "Definitely do NOT put the vent on the cinema
     wall, why on earth would a cinema have a vent spewing steam right in front of the entrance?" The owner wants "a manhole
     cover or some drain grille in the street".
  - The difficulty: from the street camera, the street and forecourt that are neither behind the page nor behind the car have
    the bright sea behind them, never a building, at 16 : 9 and 16 : 10. Measured by projecting a grid of grate spots through
    the camera and casting rays at the car's mesh: at 1920 wide only a strip in front of the far end of the cinema's glass is
    clear; at 1680 x 1050 and smaller desktop windows nothing is. Ultrawide screens have more room.

### 8.185 The car: an emblem, glass that reads as glass, a cabin

- **Emblem** (the owner: "add a small circle or something to the back of the car above the tail light as an emblem"): a plain
  round badge on the boot lid, centred, 7.5 cm above the lamp bar, about 7 cm across. A muted silver ring, a dark band, a small
  silver middle; no maker's mark. `tools/synth/car.py` places it from the mesh (a straight-line fit from points on the tail to
  places in the picture), so it is round on the car.
- **Glass** (the owner: "make the windows read more as glass, currently they are matte grey which reads more like plastic. A
  very simple mock interior might help"): the windows now mirror the street and the sky by how slantwise they are seen
  (Fresnel). The dark street lies below a crisp horizon line, the sky above it; the street lamp shows as a sharp point with a
  little glow round it; the cinema's neon and the shop's sign show in them too. What is not mirrored shows what is behind the
  glass.
- **The cabin**: the model is a closed shell, so the glass works out what is behind it. From each point of the glass, along the
  line from the eye, it traces through boxes in the car's own space (two front seats with headrests, the back seat and its
  headrests, the parcel shelf, the dashboard, a rough steering wheel), measured off the model's glass. Seats are shaded dark,
  lit a little from above. Where the line meets nothing it leaves through the far windows, which show the night outside,
  dimmed. Very subtle on purpose: shapes, not detail. (A first try with lighter seats looked like cardboard boxes.)
- The About credit says what changed, including the emblem (CC BY-SA asks for that).

### 8.186 The grade (the owner: "a bit washed out and there aren't enough dark tones ... the sun could be made a bit smaller so more of the darker night sky is visible")

- **Why the street was so light:** its camera looks out level through a long lens (25.5 degrees from top to bottom), and the
  sky's colours change with height above the horizon. So it only ever saw the bright band near the horizon, never the dark night
  above, which the bay scene (looking up) has plenty of. The wet road, the plaza and the bay mirror that same bright band.
- **What changed, for the street only** (new per-scene settings in `look`, read by `setMode`; every other scene keeps 1):
  `look.skyY = 2.3`, the sky's colours drawn 2.3 times nearer the horizon (sky shader `uSkyY`); `look.haze = .55`, the
  horizon haze at 55%; `look.hemi = .45`, the purple fill light that lifted every wall out of the dark at 45%; `look.exp = .9`;
  the sun smaller, radius 104 to 84.
- **Measured** (the bare picture, 1920 x 1080, luminance 0 to 1):

  | | mean | median | share below 0.10 | share above 0.5 |
  |---|---|---|---|---|
  | the street before | 0.283 | 0.237 | 25% | 18% |
  | the street now | 0.182 | 0.107 | 48% | 8% |
  | the bay (the owner's model of it) | 0.175 | 0.117 | 43% | 8% |

- Flicker (40 frames, three sizes): as before everywhere except the cell where the near palm's fronds sway across the edge of the
  sun at 1280 x 720. It went from about 1.5 to 4 levels a frame, because a dark frond now moves against a dark sky and a bright
  sun edge instead of a pink sky. That is the slow sway the owner asked for, not shimmer, but it is the busiest cell now.
- All five scenes load with no error or warning (the checks now catch `console.error` too: a shader that fails to compile is
  logged as an error, and the earlier hooks only caught warnings). The three street stills were remade.

## 8.187 Moving backgrounds on Macs (version `20261124h`, `CACHE_VERSION` v115)

Not committed by Claude. The tree is still based on 7de152e while origin/main has moved on to `20261124g` / v114 (Leaderboards,
Beta timetable, Jim Together). The only files changed on both sides are the stamped ones, on their stamp lines. This work is
stamped `h` / v115, above origin's, so the merge resolves to one stamp above both. The popup-messages session was told `i` /
v116 is next; the fork session is archived.

The owner: "The synthwave animations and possibly others don't work on macs". No Mac or WebKit was available to test on. Found
and fixed, in the order most likely to matter:

- **Reduce motion overrode the site's own Animation switch.** theme.js turns Animation off by default when the system asks for
  reduced motion (macOS: Accessibility, Display, Reduce motion), and Settings, Animation turns it back on (`tt.fx = on`). But
  `fx/synth.js` checked the system setting itself and refused to start, so on such a Mac Synthwave stayed still whatever Settings
  said. Reproduced in Chrome with reduced motion emulated: `data-fx="on"`, Three.js never fetched. Now synth.js only refuses a
  device that asks to save data or is short of memory; reduced motion is left to the Animation switch. `fx/vapor.js` had the
  same check for how its pop-up windows arrive; it follows the switch too.
- **Settings now says why.** With the system's reduced motion on and Animation not switched on, the hint under the switch reads
  "Off because this device is set to reduce motion. Switch it on to see the moving background anyway." If a scene couldn't start
  (`FX.why`, set by synth.js), it says so ("This device is set to save data" / "couldn't start the moving background").
  Someone with a Mac that shows a still background can open Settings and read which it is.
- **Synthwave's drawing buffers fall back.** It draws into half-float, multisampled buffers. A device that can't make one doesn't
  raise an error: the picture comes out black or never comes. Each kind is now tried on a 4 x 4 picture first (framebuffer
  complete, no GL error), best first: half-float with smoothed edges, half-float without, 8-bit with, 8-bit without.
- **The wet road's mirror no longer needs half-float buffers.** It was skipped on any device without them (the road became plain
  glossy metal with white streaks); its own picture is 8-bit, so it is now always there. Tested by forcing the 8-bit path: the
  picture is nearly the same as the normal one (mean luminance 0.177 against 0.182).
- Ruled out: no script uses syntax older Safari can't parse (scanned all `.js` and `.html` for lookbehind, static blocks,
  `groupBy`, `toSorted`, `findLast`, `structuredClone` and others); `fx.js` uses `OffscreenCanvas` and `requestIdleCallback`
  only behind checks.
- Not changed: some stylesheets still stop small CSS animations under the system's reduced motion even when Animation is switched
  on (Vaporwave's title glitch and window arrivals, Glass's drifting clouds, page-change fades in Synthwave and Eco). If the
  owner wants the switch to win there too, those `@media (prefers-reduced-motion:reduce)` rules would key on `html[data-fx="off"]`
  instead.

## 8.188 Hints, period 1, and Quartets again (still `20261124h`, v115; not deployed, so the stamp stands)

Not committed by Claude. Every game change applies from **2026-11-25**; everything up to and including the 24th plays and
reads exactly as before (checked: old and new code give identical hints and puzzles for every day up to the 24th).

- **Daily Guess Who:** English Advanced is never a hint (the owner: "everyone takes it"). `api/_daily.js`: `V3_UNTIL`
  = 2026-11-24; from the 25th v3Hints treats English Advanced as a subject everyone takes (`noEngAdv`), so it is neither
  "They take English Advanced" nor "They're in English Advanced with ...".
- **Whose Timetable?, the Wednesday Extension 2 rule** (`api/_whose.js`, `X2_FROM`): someone with Maths Extension 2 on a
  Wednesday in period 4 or 5 has it as a double through 4 and 5 on both Wednesdays, so once any of those lessons shows, all four
  are known. From the 25th the puzzle never gives an Extension 2 hint after that (after Period 4 or 5, or the Wednesday, or
  Extension 2 itself), and never "a double on Wednesday" once their Wednesday Extension 2 has shown. Puzzles are stored, and
  VERSION is unchanged, so no day already made (today's included) is remade. Tested on 60 made-up senior years: with the old
  rules 47 such hints in 126 puzzles with Wednesday Extension 2, with the new none, and every year still gets a puzzle.
- **The timetable starts at period 1** (`index.html`): a free period 1 is kept as a row, so the full layout has it, the compact
  layout starts at its bell, and Studio and Apple show it as "Free" at the top of the day.
- **Quartets is back**, an eighth Timetable game on the games page (`fours`; Triplets keeps the id `quartets`), not on Home:
  four groups of four, seven mistakes and the old hints, a new puzzle every second day from the 25th (on the days between, the
  last one, and when the next comes). Its old days (10 to 20 November) moved from Triplets' calendar to its own: their puzzles
  and results stay where they are, read by date. Triplets' calendar starts on the 21st. Triplets' streak is unchanged.
  Server: `quartRoute` in `api/_connroute.js` (requests with `q=1`); new puzzles in `conn_puzzle` under `"<year>#q1"`.
- **The owner must run one piece of SQL** (SETUP.md, Quartets): a new table `quart_result`, because `conn_result` keeps one row
  a person a day and Triplets has every day. Until then the new Quartets days say "Quartets isn't set up yet"; the old ones play.
- The nightly job makes a Quartets day after each year's Triplets when there's time; otherwise its first player makes it.
- Tested: the route against in-memory tables (old days, new days, both games on one day for one person, the calendars, the
  streak, a missing table; no row dated before the 24th changed); the games page in the local mock (both boards, both calendars).
- Not done (the owner's to write): a What's-new entry for Quartets.

## 8.189 Merge with origin (version `20261124i`, `CACHE_VERSION` v116)
The owner committed 8.182 to 8.188 as `goop` and pulled `origin/main` (`2e2311b`: Leaderboards, Beta timetable, The Jim Button:
Together). Every conflict was a version stamp except `icons.js` `GAMES`, which now holds both `fours` (Quartets) and `jimall`.
`games.html` keeps origin's stamped `jim.js`. All pages were restamped `i` / v116, above both sides; the next free stamp is `j` /
v117. Checked: no markers left, scripts parse, the games page loads both new games, the timetable page loads. Staged, not committed.

## 8.190 Less server CPU (version `20261124j`, `CACHE_VERSION` v117)
Fluid Active CPU was at 3h 4m of the Hobby plan's 4h. In one day's Observability, `/api/leaderboard` used 2m over 3.9K calls,
`/api/jim` 35s over 2.5K calls, and the rest about 30s each.
- **Site settings** (`/api/leaderboard?settings=1`, which says whether you're a moderator) were asked by `settings.js` on every
  page, and again by `games.js`, `index.html`, `poll.js` and `themes.html`. Now there's one `TT.siteCfg()` in `theme.js`: one
  call a page, remembered in the tab for 10 minutes (`sessionStorage` `msc.site`, for whoever is signed in).
  `TT.forgetSite()` drops it; the moderator page calls it after changing a site setting. Checked: the games page makes one call,
  not two, and Home opened afterwards in the same tab makes none.
- **The Jim Button:** the open board refreshes every 15 s (Together was 2 s, solo 4 s). `api/jim.js` keeps the full count for
  15 s on each server instance and adds the presses it saves on top, rather than adding every row up on each call.
- **Calendar:** signed out, `calendar.html` no longer calls `/api/calendar`, which could only answer 401. It says "Sign in to
  see and save your events." instead. `/api/calendar` showed a 51% error rate on 45 calls, cause unknown: the 401s might be all
  of it, or not, if Vercel counts only 5xx. Its logs (Observability, then the route) would say; `andre/` (left alone) also
  calls `?ical=1`. Next free stamp: `k` / v118.

## 8.191 Button Pushers, Triplets' hint, NEW tags (version `20261124k`, `CACHE_VERSION` v118)
The owner committed 8.190 as `cpu`.
- **Button Pushers** (was The Jim Button: Together, id `jimall`) keeps the page's own width. The old `fitWide` made it wider than
  the column, which spilled out of the Vaporwave window. Checked in Vaporwave at 1877 and 1280 wide, in Plain, and on a phone.
- **Triplets from 25 November** (`AUTO_HINT_FROM` in `api/_connroute.js`): no Hint button, and a sent `hint` is ignored. With one
  mistake left (3 of 4), the board sends `hint: { gold: [two people], label }` for the easiest unsolved group while two or more
  are left. The page outlines the two and keeps a note under the lives. With two groups left, a wrong pick says "Not quite. With
  two groups left, every wrong pick is one away." instead of "One away…" (always true there). Days before the 25th keep the
  button and the old hint; Quartets is unchanged. Tested against in-memory tables, and in the mock with `MOCK_TODAY=2026-11-25`.
- **NEW tags** (`theme.js`): the games' hard-coded `isNew:true` never cleared. Tags without a What's-new entry are now `TAGS`
  (key and date). `liveTags()` shows only things dated after your last visit before today (`msc.lastvisit` / `msc.prevvisit`,
  on the device and not synced, to save calls), and up to today. A first visit sees none, more than `TAG_MAX` (4) shows none,
  and opening a thing clears its tag (`newsSeen`). A device with older site data and no visit keys counts from 2026-11-23.
  Home's Games-tile pill uses `TT.tagKeys()`. Next free stamp: `l` / v119.

## 8.192 Triplets' hint without the group's name (version `20261124l`, `CACHE_VERSION` v119)
The owner committed 8.191 as `br`, then asked for the group name to come out of the hint. The board no longer sends `label`, and
the note reads "Last chance hint: the two outlined people are in the same group." Next free stamp: `m` / v120.

## 8.193 Los Angeles, Edinburgh, EDinburgh, Surrealism, Windows XP's desktop (version `20261124m`, `CACHE_VERSION` v120)
The owner committed 8.192 as `hint`. Photos: PHOTO-LOG.md (2026-11-24); credits in About.

**Cities Collection: Los Angeles and Edinburgh.** Both are visible to everyone, as the other cities are.
- Wired into `skins/cities.css` (each city's block, page words, date stamp, print mark) and `skins/cities.js` (the date, the
  weather words, the range, units, the print mark). Also theme.js SKINS and `CITY_DUO`, themes.html GROUPS, and
  `api/leaderboard.js` `CITY_AT` (weather coordinates).
- **Los Angeles:** downtown and the snowy San Gabriels by day; the grid from Griffith Park at night. The name is set in
  Overpass (the freeway signs' Highway Gothic). Page words are in Spanish, the weather in the National Weather Service's
  words in °F (converted on the page), the date like a US postmark (NOV 24 2026), and an airmail label ("Via Air Mail / Por
  Avión") as its print mark.
- **Edinburgh:** Calton Hill's cannon over the Old Town by day; the castle over Princes Street at dusk. The name is set in
  Cormorant Garamond. Page words are in Scottish Gaelic, the weather in the Met Office's words, the date written "24th November
  2026", and a printer's colour bar with "Printed in Edinburgh" as its print mark.

**EDinburgh** (a secret theme, `ed`). Ed asked for it himself; the owner confirmed this.
- **Trigger:** switching the timetable to his (index.html `viewUser` then `edCheck`; only a SHA-256 of his username is in
  the code) calls `TT.edinburgh()`, which picks the theme and saves it. Merely loading a timetable never triggers it.
- **Look:** Edinburgh with `cityAs:'edinburgh'`, with his photo stretched over the card (`html[data-ed][data-edimg]` in
  cities.css). Picking any theme leaves it.
- **The photo is not in the repo, which is public.** `GET /api/leaderboard?edphoto=1` (signed in) returns it from the
  `ED_PHOTO` environment variable (base64 webp). The page keeps it in `msc.edimg`.
- **Until the owner sets ED_PHOTO,** EDinburgh looks like plain Edinburgh. The base64 was written to the session scratchpad
  (`ED_PHOTO.txt`, 13.7 KB).

**Surrealism** (`surreal`, `mod:true`: moderators only until the owner releases it; in the Modernism group).
- **Backgrounds:** offline renders by `tools/surreal/render.py` from four photos:
  - Home: a ray-traced chrome sphere over the flooded Bonneville Salt Flats, with its reflection in the water;
  - Calendar, Free periods, Revision and Notes: mirrors on the Uyuni salt crust;
  - other pages: a disc of misty mountain displaced;
  - Timetable: the dark Great Sand Dunes.
- **Live parts:** `skins/surreal.js` draws the timetable's square of light (in the photo's coordinates). It glitches to a
  far dune after 9 s and back after 6.5 s; it stays put with Animation off and is hidden in portrait. It also draws the
  dot notation top left, a different pattern on each page.
- **UI:** frosted panes with long, low shadows, square corners, Fraunces 300 titles and IBM Plex Mono captions. Dark mode is
  a CSS filter on the same photos. Page change: `TR.surreal` blurs only the page.
- **Checked:** heroes kept to the right margin at 1280, 1536 and 3440 wide.

**Windows XP's desktop stays put.** The owner asked for authenticity: pages used to vanish and the wallpaper changed.
- One wallpaper (the hill photo) on every page. The per-page walls are gone.
- XP always opts into cross-page view transitions (theme.js `vtOptIn`). The root swaps with no cross-fade.
- `fx.js` `pageswap` names the window being left `xp-prev`, and its start button and tray `xp-fix1…4`, so they stay out
  of the window's picture. `pagereveal` (`xpReveal`) holds the old page until xp.js has built the new desktop
  (`html.xpjs`, at most 1.2 s). Then, with Animation on, the old window shrinks into its taskbar button (230 ms), and the
  new one opens with xp.js's title-bar zoom.
- The taskbar strip moved from `.wrap::after` to `body::after`. The window element is no longer a layer of its own
  (`.wrap{z-index:auto}`), so the start button stays on top of the bar.
- Filmed frame by frame (scratchpad `navtest.mjs`): the desktop, icons and taskbar never blink. XP is still
  moderators only.

Next free stamp: `n` / v121.

## 8.194 EDinburgh's name, city colours, Surrealism reworked (version `20261124n`, `CACHE_VERSION` v121)
The owner committed 8.193 as `surreal`.

**EDinburgh** says EDinburgh everywhere: the big name (cities.css `:root[data-city="edinburgh"][data-ed]`), the clock
(theme.js `cityClock` uses the `ed` entry, whose `local` is EDinburgh), and Home's weather stamp and the print line
(cities.js `CITY.ed`, which `look()` picks when `html[data-ed]`).

**City colours.** LA and Edinburgh had been too close to Chongqing and to black and white. Each city's night duotone is
now the same pair as its day one, only deeper; Sydney is untouched (the owner: "don't touch sydney").
- **LA:** swimming-pool ultramarine and sunset coral, day and night.
- **Edinburgh:** bottle green and whisky gold, day and night, with a tartan red accent by day and gold at night.

**Surrealism reworked** after the owner's notes: bland; the dunes lost the reference's scale; panes should be glassier;
more life behind.
- **Timetable:** now the Great Sand Dunes under the Milky Way. The square of light is large and high, with a
  smaller one over a far dune for the glitch.
- **Its light follows the terrain.** render.py `glows()` works it out from the photo: below a hand-traced skyline,
  falling off across and in depth, shaded by the sand's own moonlight, with a rim along the crest under the square. It
  is saved as pale light whose opacity is its strength (`glow-a`, `glow-b`). A screen blend can't reach the photo from
  the live layer.
- **The objects are live layers** on wide screens (surreal.js `SCENE`, in photo pixels, kept in step with the CSS
  background positions):
  - Home: the sphere (`orb.webp`) floats slowly, its reflection moving the other way;
  - planners: the mirrors' skies drift (`sky-rose`, `sky-pale`, seamless strips);
  - other pages: the disc's mountain drifts;
  - timetable: stars twinkle and the square's glow breathes.

  All of it holds still with Animation off. An upright phone gets everything baked into the -p pictures.
- **Glass panes:** clear (about 20% white), blurred and saturated, with a bright top and left edge, a faint red and blue
  split along the rims, a sheen, and a long shadow far below. The timetable uses dark glass on the night.

Next free stamp: `o` / v122.

## 8.195 Surrealism's new scenes; EDinburgh only while it's Ed's timetable (version `20261124o`, `CACHE_VERSION` v122)
The owner committed 8.194 as `ed`. Next free stamp: `p` / v123.
- **EDinburgh** (the owner: "should go away whenever you leave eds timetable").
  - `TT.edinburgh(false)` puts back the theme you had (`tt.skin_preed`).
  - index.html `edCheck(email, atLoad)` runs on every successful load (`apply`) and on every switch (`viewUser`).
  - Not Ed: back to your theme. Ed: EDinburgh, except opening the page on your own timetable while signed in as Ed.
  - Checked in the mock: edinburgh → ed → edinburgh.
- **Surrealism.** The owner: the sphere and the dunes are the strong ones; the mirrors and the mountain disc are weak.
  - **Planners:** a line of identical concrete gateways across the Uyuni crust to the horizon (`tools/surreal/gates.py`).
    A pinhole camera is matched to the photo. The concrete is board-formed, texture-mapped in perspective, darker toward
    the ground. A low sun ahead and to the right throws long, soft shadows toward us. Nothing is live.
  - **Every other page** (games, resources, finder, themes, mahjong): a Dutch sailing ship (Poly Haven, CC0) driven
    bow-first into the Mesquite Flat dunes at dusk. The photo is mirrored so its branch and the glow go left.
    - The ship is rendered offline by `tools/surreal/ship.html`, three.js in headless Chrome via `ship-shoot.mjs`
      (needs `three.module.min.js` and the model in an `m/` folder beside it; neither is in the repo). It uses the same
      camera match, is cut away below the ground and lit by the dusk, and is rendered in two passes, ship and shadow.
    - `tools/surreal/wreck.py` composites it: a drift of the photo's own sand over the hull's foot, haze and grain, the
      shadow baked into `wreck.webp`, and a seamless dusk cloud strip (`wreck-clouds.webp`).
    - surreal.js puts the clouds (rolling over 260 s) behind the ship (`wreck-ship.webp`).
  - Removed: the mirrors' live skies, the mountain disc (`mist*.webp`), and `sky-rose`/`sky-pale`.
  - **Waiting:** the owner's idea of a black monolith half-sunk in the surf, with real moving waves as low-res found
    footage. The clip ("Groyne and sea waves at Curonian Spit", CC BY 3.0) couldn't be downloaded: Wikimedia
    rate-limited this machine. The games page would get that scene.
  - Not taken up: the mountain slice (hard to make convincing) and the eye (too uncomfortable for daily pages).

## 8.196 Surrealism: a slot cut through a mountain (still `20261124o`, v122: not committed since 8.195)
The owner asked for a try at "a huge slice taken out of the mountain where its just raw earth", with distant rockfall,
"it does need to pass as a real photo".
- **The picture:** `tools/surreal/slot.py` takes Factory Butte (Commons, 3840 px) and traces each pixel of the cut
  through a simple model of the butte matched to the photo's camera:
  - a long lens, f 9000 px, horizon at row 1235;
  - a body of revolution from the photo's silhouette, deeper behind than in front;
  - a slot 47 m wide running straight away from us, from the caprock to the plain.
- **The far wall** takes:
  - the butte's colours by height (lit and shaded, from the photo's own slopes);
  - the bedding read off the photo's sheer faces;
  - grain high-passed from the photo's caprock and shale;
  - mottling, and the low sun from the front left with the near wall's shadow.

  Where a ray goes straight through, it shows the sky and far country beyond, from the photo's right-hand edge matched to
  the sky above the notch. A little rubble is spilled at the foot.
- **Crops:** wide screens see x 0–2450, y 0–1900 at 0.8 (`slot.webp`, 1960 × 1520), which puts the slot at 84%
  across, in the right margin from about 1500 px wide up. The phone picture (`slot-p.webp`) is cut round the slot.
- **Pages:** Games and Mahjong (surreal.js `sceneOf`); the ship moves to Resources, Finder and Themes.
- **Live:** every 9–25 s with Animation on, a few pieces break off the far wall's visible top edge (`lip`) and fall
  about 436 m, taking around 7 s at real gravity (2 image px to the metre), clipped to the slot's opening. They raise a
  dust puff that billows and settles over about 9 s. The canvas draws only while something moves.
- **Still waiting:** the monolith in the surf. Wikimedia still refuses the clip (and video stills) from this machine.

## 8.197 Surrealism: the slice redone, the monolith in the surf, phones' pictures (version `20261125a`, `CACHE_VERSION` v123)
The owner committed 8.195–8.196 ("surea"), so this round has a new stamp. They found the slot read as "a blue rectangle
placed over the original image": they wanted it wider, longer ("goes through the plain as well and theres no visible
start or end"), and turned "less perpendicular to camera" (walls still vertical) so more raw rock shows. They also
downloaded the surf clip themselves.
- **The slice (`tools/surreal/slot.py`, rewritten):** a ray tracer through a model of the scene matched to the photo
  (f 9000 px, horizon 1235, eye 1.7 m over the plain):
  - the slice is two vertical planes 120 m apart at 20° from the line of sight, running away to the left, through the
    plain, the butte and the ground below (no floor);
  - the far wall (the right side of the opening) faces us and the sun, so it is lit, with the near wall's shadow down
    its left side;
  - because the butte is a cone seen from the front, an oblique vertical cut shows as a band slanting down its right
    flank, from the cap to the plain and out of the picture's right edge. That is the geometry, not a choice. Through
    the flat plain the cut is only a line: from 1.7 m up the plain is seen almost edge-on, and the cut's run across it
    is off to the right of the frame.
- **Making it read as rock:**
  - its grain is the photo's own vertical faces: the cap's end wall, and the shale's cliff band (`ratio()` /
    `tile()`), with their sunlit flutes kept down;
  - colours come from the photo's slopes by height (smoothed; sky excluded), made a little darker and bluer (fresh
    shale) and buff on the cap;
  - the beds come from the photo's sheer faces (clipped so one strong bed can't make a step), with ledges catching the
    sun;
  - the ground the photo can't show (along the far wall, behind it, the near wall's top) is a height field with ridges
    and gullies and a blocky cap top (`hf()`);
  - the photo's front surface gets relief from its own light and shade, so the cut's edges follow its ridges;
  - where the cut opens to the sky over the cap, real sky is cloned from just right of the cap (`CLONE`), and the old
    cap's top edge is cleared.
- **Live:** rock breaks off the far wall's top edge across the cap (`lip`) and falls down the face. When it leaves the
  cut's outline (`open`, printed by slot.py), it has gone behind the near side's slopes, and 1.5–3.5 s later dust rises
  from there and thins. Checked: a fall of about 6.5 s, the dust at about 9 s.
- **The monolith (`tools/surreal/surf.py`, new), on Resources and Finder** (the ship keeps Themes and the rest):
  - **Clip:** "Groyne and sea waves at Curonian Spit" (Alexander Grebenkov, CC BY 3.0, credited in About as
    "steadied and added to"). Its first 11 s are steadied by the horizon (level and height) and the groyne's posts
    (sideways). Measured on the output: no movement at all, to the pixel.
  - **Slab:** 3.4 × 0.9 m, 12.5 m out of the water, 60 m out and to the right. Black, a faint rim, a wavy waterline
    with the clip's own whitecaps kept over it, broken wash, and a rippled dark reflection.
  - **Shadow:** it runs straight at us across the swell, the breaking waves and the sand (the low sun is hidden right
    behind the slab). It is much too long for the clip's own light, which is the unexplained part. It is soft far from
    the slab, and deeper on foam and sand than on water. A wider slab put the whole foreground in shadow, so nothing
    read as a shadow.
  - **Loop:** 306 frames at 30 fps. Its last second is faded into its first; the join is no bigger than a normal frame
    step.
  - **Files:** `surf.webm` (VP9, 3.2 MB) and `surf.mp4` (H.264, 2.6 MB), both 960 × 540 and silent; the stills
    `surf.webp` (the clip's first frame, so nothing jumps when it starts) and `surf-p.webp`.
  - **Playback (surreal.js `surf()`):** the sources are attached only once it is to play: Animation on, page visible,
    not an upright phone, not data-saver. Otherwise nothing is fetched (checked). Animation switched off mid-way pauses
    it where it is (checked). sw.js already leaves .webm/.mp4 to the browser. CSP `media-src 'self'` already allows it.
- **Phones (a fix to 8.193's CSS):** the upright-phone rule only swapped `--su-img`, and every page's own rule
  outranked it, so only the leftover pages ever got their `-p` picture. It now sets `background-image:
  var(--su-img-p)` on the backdrop itself. Checked on Resources, Games, the timetable, Home, Calendar and Themes.
- The popup session was told of the new stamp.

## 8.198: the slice through the butte, made to read as a split (2026-11-25)

Not committed since 8.197, so this rides on the same stamp (`20261125a` / v123). The owner liked the monolith and
passed on four notes for the slice: a notch in the skyline (or sky through the top of the cleft); the inside darker the
deeper it goes, with bright outer lips and a foreshortened side wall; the crack carried across the plain toward the
camera, which also fixes the abrupt base; and rubble where broken rock has fallen in.
- **Why there was no notch:** the photo's cap isn't round as the model has it. Its end (the grey wall facing us) is
  closest, and the long red left side runs back from it, so the cap's skyline left of the old cut was already as low as
  the far wall's top. The far wall even stood a little above it, which read as a slab laid on.
- **Notch:** the cut now starts just right of the tower at the end's left corner (`SLOT_NX` 2010, the near wall's place
  at the cap), so the tower stays as the near side of a notch.
  - **First try:** that alone left the far wall's top only about 65 px under the tower, still level with the red cap
    beside it. The owner: "looks like one uninterrupted profile at a glance".
  - **Other angles don't help:** narrower angles and wider cuts (11–15°, 125–150 m) gained only about 50 px. They also
    turned the near wall's shadow into a hard dark rectangle.
  - **The saddle:** behind the prow (the end wall's top) the caprock on the cut's far side now dips 60 m (`SAD_D`;
    `SAD_P` 60 m of flat prow, falling over `SAD_R` 160 m). It steps down bed by bed (about 8 m treads and risers).
    The photo can't show the cap's top there; only the cut does. The far wall's top falls away from the prow, and
    cloned sky comes about 180 px down into the cleft, between the tower and the prow.
  - **The live lip** is now a line of points along that edge (`lip`, a list), and surreal.js picks a place anywhere
    along it.
  - **Stray pixels:** a few pixels in the notch that the photo's relief put in front of the cut (keeping the old cap's
    orange rock) are filled from either side along the row.
  - **Cap corner:** the photo's cap reaches a little higher than the model's near its right corner. Those rays now meet
    the cap's front (`miss` in the trace); before, a sliver of the old corner was left floating in the sky.
- **Depth:** each point of the far wall gets a sky-view factor, worked out on a 4 m grid over the wall
  (`AO_V`/`sky_view`): from eleven directions out across the gap, the highest the near side and the butte stand against
  the sky. It darkens both the sunlit and the shaded rock, the shade much more.
- **Edges:** the arrises (the far wall's top edge, its front edge against the butte) and the sunlit near lip are
  brightened by 1–2 px.
- **Side wall:** a side wall can't be shown honestly. With parallel walls the near wall faces away from this camera
  everywhere. Seeing it would need the slot to open toward us (a wedge, which would dead-end inside the butte) or to
  pass round the camera. The far wall's bedding now converges more visibly instead.
- **Rubble (`talus()`):** half-cones at the angle of repose (34°) against the far wall's foot:
  - **Shape:** concave, rounded tops, lobed a little, every 45–95 m, each about a quarter of the wall above it, on a
    low apron;
  - **Blocks:** small domes of the shale with a few bigger boulders, 6% of them the cap's buff sandstone;
  - **Light:** lit by their own slope and shadowed by the near side, as the wall is;
  - **Tracing:** rays are marched through the gap (rays that can't reach it are skipped by an upper bound, `_T1`).
  The visible foot of the cut is only 50–90 m tall there (it cuts the butte's apron), so the cones are 10–25 m.
- **Fissure:** a straight crack across the plain, from the cut's foot toward us. It narrows from about a metre at the
  cut to 13 cm by us and passes 1.5 m to our left (`SLOT_FC`).
  - **Shading:** we look down its shaded side: a pale broken crust, darker topsoil, then silt. It is lit by sky and by
    the sunlit side opposite, so it is brown near the top and black only deep down.
  - **Edges:** its lips crumble in bites, it jogs a little and pinches nearly shut here and there, and the photo's own
    tussocks and pale grass blades stand over its edges.
  - **Why it can't be the slice itself:** a 120 m slice can't come at the camera and still meet the butte at 20°. Seen
    from 1.7 m, anything far off on the plain is a line; only something coming close shows.
- **Lower wall:** the shale band's runnels, tiled down the wall, read as drips, so its grain is now mostly smoothed
  across, keeping the layers.
- **Phone picture:** recentred on x 2300, so it runs from the cap's notch down to the foot and the crack across the
  plain. The wide picture still shows the cut from the cap down the flank and out of its right edge. The crack is in its
  bottom-right corner, seen on screens taller than 16:9.
- **Live rockfall:** `lip` and `open` are reprinted and copied into surreal.js.

## 8.199 Triplets: a different mix of groups each day (2026-11-25)

The owner noticed that for days Triplets had been one wordplay group and two timetable groups. This is a bias in how
`makeQuartets` picks categories, not chance:
- **The draw:** `pickFour` takes the first three compatible categories in random order and allows up to two from
  timetables. There are usually more timetable categories than name ones (subjects, classes and teachers, and for
  seniors the whole-timetable profiles), and the band needs one hard group.
- **Measured** on a typical year's categories: two timetable groups in 41% of valid draws for seniors (20% for juniors).
- **Two things push it further, more so as the days go by:**
  - the first tier's fresh-people rule drops small name categories once they've used their people, while big subjects
    never run out;
  - the red-herring ranking prefers nine people from timetable groups, who share more subjects.
- **The fix (`api/_conn.js`), Triplets only:** each day first picks its mix: how many of its three groups come from
  timetables (0, 1 or 2, weighted 0.3 / 0.4 / 0.3).
  - **Spacing:** never yesterday's mix, and the day before's at 0.4 of its weight.
  - **Fallback:** tiers 0–5 are tried with that mix (`tier.mix`: `pickFour` takes exactly that many timetable groups),
    then all the tiers again without it. A day is never left without a puzzle, and `mixKept: false` is logged as a
    warning if the fallback was needed.
  - **History:** `api/_connroute.js` passes the last three days' Triplets mixes (`recentMix`) from the puzzles it
    already reads (the same read-only query, plus the year column).
- **Checked:**
  - **Simulation:** every mix can be made; 26–45% of draws are valid for each, juniors and seniors.
  - **Made-up years** (150 invented names, twelve days each): the mix changed every day, was always kept, and every day
    made a puzzle in tier 0–2.
  - **Comparison:** the old code on the same years ran the same mix for four days at a time and almost never made an
    all-names day.
  - **Quartets:** puzzles are identical before and after (it never gets a mix).
- **Not changed:** `QUARTETS_VERSION` (bumping it would remake days that have been played). Days already made, today
  included, keep their puzzles. The first day with a chosen mix is the first one made after this is deployed (the
  nightly job runs at 1 am Sydney time).


## 8.200 Game bans, and Jim on a diet (version `20261125c`, `CACHE_VERSION` v124)
The owner committed 8.198 and 8.199 as `triplets rebalance`; others then merged anticheat and TAS (and used stamp `b` on four
files), so every page is restamped `c` / v124, above both. Asked: Jim used about 1m of server time and the leaderboards 4m; one
player had a script pressing Button Pushers around the clock. Jim stays (people use it).
- **Bans** (`api/_settings.js`): one new `site_setting` row, `game_bans`, JSON `{ email: { g:[game ids], at } }` (`*` is every
  game). Nothing else in the table changes, and no new table. It's read with the other settings (same query, cached a minute),
  so it costs no extra trip. `BAN_GAMES`: snake, g2048, typing, react, tetris, hkmj, chain, oddone, classroom, dailyguess, whose,
  quartets (Triplets), fours (Quartets), jimall (Button Pushers). The solo Jim Button can't be banned: it has no sign-in.
  - Enforced on the server: `/api/leaderboard` (scores and the run games), `/api/tetris`, `/api/daily` (POSTs for Daily Guess
    Who, Whose Timetable?, Triplets and Quartets), and `/api/jim` (Together presses; refused before the sign-in check when the
    email header already names a banned player). Answer: 403 `{ banned:true }`.
  - Banned players are left off that game's boards (game_score, the Tetris tables, Button Pushers' top list) and ranks close up.
    Their rows are never changed: lifting a ban brings everything back. Button Pushers' shared total still includes their old
    presses.
  - Each person is only ever told their own bans (`bannedFrom` in `?settings=1`); the games page shows a note instead of a game
    they're banned from. The list itself: moderators only (`?bans=1`, POST `{action:'ban', email, games}`; `[]` lifts).
  - Moderator page → **Bans**: an email box (suggests people from the roster), a pill per game plus "Every game", Ban / Save /
    Lift; the list shows each person's games, with an x to lift one.
  - The player the owner named isn't in the code (the repo is public): the owner bans them from Bans once this is deployed.
- **Jim** (`jim.js`, `api/jim.js`): both boards refresh every 5 minutes (was 15 s). Presses are counted on the page and sent at
  most every 5 minutes, straight away at 500 waiting, or when you leave or switch tabs (keepalive); your own count still moves
  with every press. A failed send retries after 30 s (was 3 s). Coming back to the tab refreshes at most once a minute. The
  server keeps the shared total a minute (was 15 s), and allows one player 20 sends a minute (a script is slowed before anything
  is read). A banned player's page stops sending and greys the button.
- `theme.js` `TT.api` errors now carry `status` and `data` (additive).
- Tested against `tools/local-db.mjs` (copied, with keys for jim_score and forum_reaction): 30 checks, including that no row
  changed and `hidden_games` was untouched. In the mock: the Bans tab at 1400 and on a phone in dark mode, banning and lifting,
  the banned note, and that four presses make no call until the tab closes, on both Jim games.

## 8.201 Forum: MSC Unofficial, folded replies, votes to hide
- **As MSC Unofficial:** moderators get an "As MSC Unofficial" box on new posts and replies (remembered on the device,
  `tt.forumas`). The row's email is just `~msc`: nothing on the page or in the database says which moderator wrote it, on
  purpose (the owner: it mustn't be traceable to the creators). Any moderator can delete one. Students get 403 for `as:'msc'`.
- **Replies** are folded under "Show N replies" until opened (kept while the page is open; opened after you reply).
- **Votes to hide** (the owner's design and wording): "Vote to hide" on anyone else's post (not your own, not MSC's) asks
  "Vote to hide this post? 8 votes are required and your name will be shown." and counts as the starter's YES. The post
  then shows "Vote by: NAME", "Hide post?" and YES / NO buttons with their counts. One vote each, never taken back.
  8 yeses (`HIDE_AT`) fold the post away (the same box, with "Show content"); 4 noes (`KEEP_AT`) and it stays ("The vote
  didn't go through."). Whichever count gets there first ends it; no votes after that. A vote is a `forum_reaction` row,
  emoji `~hide` (yes) or `~keep` (no): the react route only takes real emoji, so neither can be faked as a reaction, and they
  don't count toward the 6 reactions. Moderators: "Clear the votes" (Home, and the moderator page's Forum tab, which shows
  the tally), which also lets a new vote start. A thread folded by votes is never the one thread shown before the forum is
  opened. The wording is all in `home.html` (`voteBox()` and the vote handlers in `wireForum()`).
- No new tables or columns. `/andre/` (left alone) still shows hidden posts in full.
- Tested against the in-memory database (23 checks: the old post and reaction untouched, no moderator trace anywhere, 4 noes
  end it, 8 yeses hide it, no second votes, no votes after the end) and in the mock (open, ended, folded and shown votes,
  the start message, the composer box; desktop and phone).

## 8.202 Votes to hide: YES / NO (version `20261125d`, `CACHE_VERSION` v125)
The owner committed 8.200 and 8.201 as `banning`, then redesigned the votes to hide; 8.201's "Votes to hide" describes the new
YES / NO vote. Every page is restamped `d` / v125. Next free stamp: `e` / v126.

## 8.203 Forum: tags, notifications, folded replies, long messages (version `20261125e`, `CACHE_VERSION` v126)
The owner committed 8.202 as `voting`.
- **Tags** (the owner: "like instagram or discord"): a tag is `@` and someone's login name (`@alex.burns6`, the owner's
  example); MSC Unofficial's is `@msc`. Each post now carries its poster's `handle` (never the full email). Every post and
  reply has a Reply link; it opens the thread's reply box started with that person's tag (delete it if you like; none for
  yourself). Typing `@` suggests people: those already in the forum first (no server call), then, after three letters with
  fewer than three of them, the student finder (`/api/timetable?find=`, the same search as the timetable's). Arrow keys,
  Enter or Tab, Escape. Tags light up in posts; your own stands out.
- **Notifications** (top of Home's forum): replies in your threads and posts tagging you, from the last three weeks of what
  you can see. The server works them out from the posts it already reads (`notes`); nothing is stored. Seen is
  `tt.forumseen` (your settings: a time and the ones opened since); the first time, everything before counts as seen.
  Opening one goes to the post and outlines it. Moderators also hear about replies to MSC Unofficial's threads and `@msc`.
- **Replies:** the first reply and MSC Unofficial's always show; the rest wait for "Show N more replies".
- **Long messages** (more than about 360 characters or 7 lines) show their start and "Show full message".
- **Vote to hide** (and a moderator's Clear the votes) is at the bottom right of a post, shown only while the pointer is on
  that post (faint on touch screens), because the row was cramped.
- Tested against the in-memory database (33 checks, including that no full email reaches the page, a tag ending a sentence
  counts and an email address doesn't) and in the mock (tagging, picking a tag, Reply on a reply, notifications and jumping to
  one, long messages, first-time quiet start; desktop and phone). Next free stamp: `f` / v127.

## 8.204 Years on posts; Years 7 to 9 see only the timetable games; staff (version `20261125f`, `CACHE_VERSION` v127)
The owner committed 8.203 as `tags`. Asked to keep server time down: nothing here adds a request.
- **Who you are** (`/api/leaderboard?settings=1`, already asked once a page and kept 10 minutes in the tab): now also `year`
  (from your login's `yrNN` group, else the directory copy) and `staff` (a teacher/staff/executive/admin group, or a
  `@det.nsw.edu.au` address; never a moderator unless they're staff). `theme.js` keeps them on the device (`msc.who`, for
  whoever is signed in) as `TT.who()`, and marks `html[data-young]` (Years 7 to 9) and `html[data-staff]` before the page
  draws. A tab's copy of the settings from before this has no `staff`, so it's fetched again.
- **Years 7 to 9:** the Arcade and Multiplayer games aren't shown (`games.js` `gameHidden`, `YOUNG_HIDDEN`), nor reachable
  by `?play=`, and the leaderboards show only Six Degrees, Odd One Out and Classroom (fewer board requests for them too).
  Links to Mahjong club, Hong Kong Mahjong and TAS are hidden everywhere (`theme.css`), and those pages send them to Games.
  A first visit on a device waits up to 2.5 s for the year so the arcade never flashes up. Nothing is refused on the server.
- **Staff:** the forum is hidden (`theme.css`, Home), and `/api/forum` gives staff no posts and refuses their posting,
  reactions and votes, before reading anything (the weekly poll is unaffected; moderators are exempt). Staff also get "A note
  for staff" once (remembered in their settings, `tt.staffnote`): educational first and foremost, nothing more; everyone's
  data hidden, nothing personal allowed, the forum not shown to staff; Years 7 to 9 see only the timetable games.
- **Years on posts:** each post carries the poster's year (`yr`, from the directory copy), shown as a small number beside
  their name. Caution: the leaderboards' year labels were switched off on 24 November because some years looked wrong
  (`_names.js` `SHOW_YEARS`); the same years drive this, the year filters and now the Years 7 to 9 rule. If they look wrong,
  `SHOW_YEARS_ON_POSTS` in `api/forum.js` turns the numbers off.
- Tested: the in-memory database (13 checks: years, staff, a teacher gets no posts and can't post, react or vote, nothing
  written, moderators unaffected) plus the earlier suites; the mock as a Year 8 student (games, a `?play=snake` link, Home's
  Mahjong tile, mahjong.html), as a teacher (forum hidden, the note) and as Year 12 (everything, years on posts).
  Next free stamp: `g` / v128.

## 8.205 Merge with origin (version `20261126c`, `CACHE_VERSION` v128)
The owner committed 8.204 as `taecher` and pulled `origin/main` (13 commits: TAS random-seed mode and TAS boards on the
leaderboards, Mahjong beta landscape on phones). Every conflict was a version stamp except two: `games.js`, where origin's
TAS board formats (`tasRows`) and this side's Years 7 to 9 filter (`lbCats`) were added at the same place (both kept; the
TAS boards go through `lbCats`, so Years 7 to 9 don't see them), and `tas.html`, which takes origin's stamped `tas.js` tag.
Origin used `20261126a`/`b` and v127, as did this side's v127: everything is restamped `20261126c` / v128, above both.
8.203's heading had been changed to `20261126a` on origin's side; it's back to `20261125e`, the stamp that round used.
Checked: no conflict markers left, the scripts parse, one stamp everywhere. Staged, not committed. Next free stamp: `d` / v129.

## 8.206 No weekly cap on suggestions (server only, no restamp)
The owner removed the weekly cap on suggestions: poll questions ("Suggest next week's question") and ideas for the site were
3 a week each (`api/_poll.js`). Now there's no cap, only a flood brake of 10 a minute each, counted in memory (`limited`),
which also drops the database read each submission used to make. Name-change requests keep their own limit (2 a week,
`_notice.js`). Tested against the in-memory database: 10 suggestions and 6 ideas in a row saved, the 11th in a minute slowed.

## 8.207 Banned players stay on the boards, with a "!" (version `20261126d`, `CACHE_VERSION` v129)
The owner: people banned from a game should stay on its leaderboards until they're removed, mainly for Button Pushers, with
an exclamation mark by the name saying "User banned from this game" on hover.
- A ban now only refuses new results (as before). The boards no longer leave banned players off: `/api/leaderboard`,
  `/api/tetris` and Button Pushers' top list (`/api/jim?together=1`) mark their rows `banned: true` instead, from the ban
  list read with the settings (cached, no extra database trip). Ranks are the plain ones again.
- The pages draw `banMark()` (`games.js`, a red "!" with the hover text) on every board: the in-game panels, the Tetris
  boards, the leaderboards sheet, the board cards, Studio's tile boards, the moderator's board editor, and Button Pushers
  (`jim.js`). The Bans tab now says they stay on the boards until their scores are removed.
- Removing someone: the moderator page's board editor deletes a score (game boards and Tetris). Button Pushers has no
  remove button yet, so a banned presser stays on its top list (and in the shared count) until one is added.
- The refusal message is now "A moderator has stopped your scores counting in this game."
- Tested: the ban suite (29 checks: on the boards and marked, ranks unchanged, scores and presses still refused, no row
  changed, no mark once lifted) plus the forum and year suites; the mock (Button Pushers' board, the leaderboards sheet and
  cards). Next free stamp: `e` / v130.

## 8.208 Faster multiplayer: direct on the same network, and a Sydney relay (version `20261126e`, `CACHE_VERSION` v130)
The owner committed 8.207 as `boi`, and asked to cut multiplayer latency with direct connections and a relay in Sydney
(Firebase's rooms are in Singapore: about 110 ms for a request from Sydney, so Snake's non-host players waited roughly
0.25 to 0.3 s to see their own turn). `rooms.js` only; the games use it exactly as before.
- **The way each message goes:** straight to players on the same network (a WebRTC data channel), else through the Sydney
  relay when every other player has it, else Firebase for everyone, exactly as before. You hear your own message at once.
  Firebase stays for who's in a room, joining, the public lobby lists, anyone on an older copy, and when you're alone (so
  a player joining a moment later still hears it). Messages that came two ways are handed over once (an id on the fast
  paths; Firebase entries keep their old shape, since its rules aren't in the repo, so a message never goes by Firebase and
  a fast path both).
- **Direct, same network only** (the owner's choice): no STUN server, and only a browser's anonymous `.local` names are ever
  passed on, never an IP address (checked: the set-up messages carry `.local` names only). Set up through the room's own
  Firebase messages (topic `zsig`, which older copies ignore); the player with the smaller id offers; 12 s to connect, then
  another try after two minutes. School Wi-Fi often keeps devices apart, and then it just falls back.
- **The Sydney relay:** Supabase Realtime broadcast (protocol 2.0.0) on its own WebSocket, no library: `RELAY` at the top of
  `rooms.js`. **Off until the owner makes the project** (a separate free Supabase project in Sydney, only for game rooms,
  so game traffic can't touch the site's database quotas: free is 100 messages a second and 2 million a month; if it's
  over, its connections drop and games fall back to Firebase). Then: its URL and anon/publishable key go in `RELAY`, and
  `wss://<ref>.supabase.co` goes in the CSP's connect-src (`vercel.json`).
- Each player's abilities go in their presence as `_v` (2) and `_r` (relay up); `peers()` and `onPeers` strip them.
  `room.paths()` says how messages to each player go now (direct, relay, firebase).
- Tested in two headless Chrome tabs with a stand-in Firebase shared between them (`.preview/fakefb.js`, never the real
  one) and a stand-in relay (scratchpad `rtc/relay.mjs`): direct 0 ms, relay 1 ms, Firebase with a Singapore-like delay
  123 ms; with a player on the old `rooms.js`, Firebase for everyone; with both fast paths, direct wins; every message once,
  your own once; presence unchanged for the games. `hkmahjong.html` has its own copy of the room code (turn-based; not
  changed). Next free stamp: `f` / v131.

## 8.209 The Sydney relay is on
The owner made the relay's project (Supabase, Sydney: `https://vhtjhllzlytvrnophuhh.supabase.co`) and gave its publishable
key; both are in `rooms.js` `RELAY`, and `wss://vhtjhllzlytvrnophuhh.supabase.co` is in the CSP's connect-src (`vercel.json`).
Checked against the real project from Sydney: 20 broadcasts between two connections, median 15 ms one way (12 to 27); Firebase
in Singapore is about 110 ms. Committed by the owner as `multiplayer overhaul`.

## 8.210 Surrealism's gallery, matched pictures; fixes (version `20261126f`, `CACHE_VERSION` v131)
- **Gallery** (`theme.js` surScene/surShift, `surreal.js` gallery/swapTo, `surreal.css`): the six places rotate. Each page keeps
  its place today (the 26th) and every page moves on one at midnight (the device's time). At the left edge, halfway down: a
  chevron up, three dots, a chevron down; a press slides this page's place on or back (1.1 s, eased; with Animation off it just
  changes) for the rest of the day (`msc.su`, this device). Shown only where there's room beside the page. The place is
  `html[data-su]`, set with the theme so the first paint is right; `surreal.css` keys the places (and the night dunes' darker
  glass) on it instead of the page.
- **Light only:** SKINS `only:'light'` (Surrealism): `data-mode` and the colour scheme forced light, the Dark mode switch
  disabled, the Theme finder says "Light only" and previews it light.
- **The notation** is fixed at every width (its wide-screen rule had been outranked, so it scrolled).
- **Matched to the photographs** (the owner: things looked slapped on, and moving ones slid over the picture's pixels):
  `photoCanvas()` draws on a canvas at the photograph's own resolution, laid on its pixel grid and enlarged with it. The sphere
  (redrawn as it rises and sinks, its reflection too), the square of light, its glow and the stars, the rockfall and the birds
  all use it. (A site-wide canvas style had put a faint box and border on these; `.sulive canvas` clears it.)
- **Rockfall:** small irregular rocks, lit on one side, tumbling, knocking off ledges with a little spray, a faint trail of
  dust, and fine dust coming up later; **birds** now and then, far off. All tiny.
- **Boat scene:** the pale streak on the hull's lower edge (a rim of half-transparent, glinting pixels) evened out in
  `wreck-ship.webp`; the branch at the left and the bush on the crest sway a pixel or two (`tools/surreal/brush.py` makes the
  cut-out and the painted-out sand; `surreal.js` sway()).
- **Monolith:** foam above the waterline (out at sea, behind the slab) no longer shows through it (`surf.py`; 14 frames had it,
  now none); the video was rebuilt from the owner's clip.
- **Salt pan:** `gates.py` rewritten: concrete made on each face in metres from noise (no tiling; uneven pours, tie holes,
  rain streaks, salt crust at the foot), warm sun, cool sky, warm bounce off the salt, ambient occlusion, worn edges, shadows
  that multiply the salt, drawn at 3x, softened to the photo's sharpness and given its grain, haze with distance.
- **Salt pan, chipped** (the owner: "Chipping on the frames... They need to look like real objects"): each edge is broken
  back by an amount worked out along the edge itself, so both faces that share it break in the same places. It's mostly a
  straight edge, with now and then a nick, a steep-sided chip or a bigger piece, and some of the lintel's top corners knocked
  off at a slant.
  - Where the edge is the outline, the chip is cut away and what's behind shows through, with a thin rim of broken concrete.
  - Where both faces are in view, the chip shows broken concrete: faceted (lit by its own angle), rough with aggregate,
    lighter, darker deep in, and with a crack where it stops. The crack is about a centimetre wide, so it fades with distance
    rather than becoming a pixel-wide line.
  - Edges on the ground, and where a pier meets the lintel, stay whole.
  - A few shallow flakes off the faces.
  - Only faces turned to the camera are drawn now, since a chip must show what's behind, not the box's own back.
  - The first try was far too dense and read as a ruin; keep it sparse. Rounded corner breaks read as erosion, so they're
    slanted. Before-pictures: `plan-prechip.webp` in the session scratchpad.
- Pictures and the clip are fetched with the site's version now (`IMG()`).
- **Dropdowns** (`suggest.js`): the suggestion list opens in the browser's top layer (a popover), placed under its box, so the
  timetable's own labels can't sit over it; and `TT.solidBg()` gives it (and the forum's emoji and tag pickers) a solid backing
  when the theme's panel colour is see-through.
- **Guess Who** with no timetable of one's own (Year 12 once they've finished): it carries on from the directory, starts on My
  grade, and says why My classes can't be played (it had stopped at "No timetable was found").
- **Skeuomorphism's close button** stays red on hover and press (the general button hover had turned it white).
- **Thumbs up or down** on a theme, in the Theme finder's preview (quiet, by the note; signed in). Kept in synced settings
  (`tt.themevotes`); the hourly theme order adds `liked`. The strip's heading is now a choice: Popular, Most liked, New (New by
  each theme's date, `ADDED` in themes.html). Counts only on the moderator page (Themes, `votes`).
- Next free stamp: `g` / v132.

## 8.211 Merge with the time limit and bot boards (version `20261127a`, `CACHE_VERSION` v132)
- origin/main brought the daily time limit for one person (`api/_usage.js`, kept as a hash) and the bot boards. They clashed
  with this round only on version stamps (`20261126f` / v131 here, `20261126e` / v130 there). Everything now carries
  `20261127a` / v132; pushed as `bea6e35`.
- Next free stamp: `20261127b` / v133.

## 8.212 Mahjong beta: a calmer home, the theme off, discards that never overlap (version `20261127b`, `CACHE_VERSION` v133)
- **Home** (`betaHomeHTML`): the sign in the middle, my card and portrait top right as one button that opens a menu of tile buttons (Profile, Settings, Stats, Rules, Beta look). The rack is two groups: **Singleplayer** (Choose bots, Quick turns, Practice) and **Multiplayer** (Open a room, Join a room, and the public rooms list beside them). Play now, Daily deal, the Daily board button and the dice are gone from the beta home (the classic home keeps them).
- **The table stays behind** bot setup and the lobby: `show()` keeps `#home` up as `.bgonly` (its menu hidden) under those screens. Bot setup shows everyone's picture; level buttons are tiles in the beta look.
- **The theme is off with the beta look**: `window.TT_NOSKIN` (set before theme.js loads from `hkmj.betaTable`, and by `setBeta`) makes theme.js's `readState` return plain defaults (reduced motion still holds) and `fxOn` false. Also: Studio's card rules for `.tile`/`.game` no longer reach `data-pg="hkmahjong"`, which flattened tiles on hover.
- **Wall**: still turned -11deg, now a closed pinwheel, squashed to .78 top to bottom (seen from my seat). Each stack's edge is counter-turned so it shows straight down the screen on every side, and on the near and right sides nearer stacks are drawn over farther ones (`wallHTML`).
- **Discards** (`betaCells`/`betaSpot`): 85 cells of a grid wholly inside the wall, nearest the middle first, a ±5deg turn and nudge kept inside the cell, so no two ever overlap. The last discard is no longer enlarged; the ring is smaller.
- **No hover where there's nothing to click**: table tiles carry `aria-label` instead of `title`, the pool ignores the pointer, and a claim box reacts as one button (its tiles don't). The top-right table info sits on a dark plate.
- **Hand end**: all four portraits come up once and stay until Next hand; the winner's and discarder's words show beside them, then the score counts fade in.

## 8.213 Mahjong beta: the wall as before, tossed discards, a real break (version `20261127c`, `CACHE_VERSION` v134)
- **Wall** back to the long, overhanging pinwheel turned -11deg (no squash). Each stack shows its two tiles' sides towards the
  bottom left of the screen on every side (`--ex/--ey`: the screen's (-.42, 1) counter-turned into each side's axes); the near
  and right walls draw each stack over the next one along.
- **Discards** are tossed again (any spot, ±35deg, near the middle first) but never overlap: `betaSpot` tries random spots
  against every discard still on the table with a turned-rectangle test (`poolHit`) inside the wall's inner square
  (`poolInside`), then sweeps spots and turns. A claimed discard's spot is freed. Pool tiles are 3.1cqmin: in 65 simulated
  full hands (up to 83 discards on the table) none overlapped; at 3.2 some tables jammed.
- **The wall's two ends**, as in Hong Kong rules (checked against mahjongtime.com and mahjong4friends.com): the dice total
  is counted anticlockwise from the dealer to pick a wall and that many stacks in from its owner's right end
  (`Beta.breakAt`). Ordinary draws come off clockwise from the break; flower and kong replacements (the engine's
  `wall.pop`) come off the tail on the other side, counted from the flowers and kongs on the table.
- Table info: as far from the top as from the right (3cqmin), padding set for the font's ink.

## 8.214 Surrealism: each place has its own mark, and nothing vanishes in the slide (version `20261127b`, `CACHE_VERSION` v133)
- **The notation is the place's ID** (the owner: "like IDs for the images, so they should move with the slides and each
  slide should have its own little abstract ID"). It's seeded by the place (`surreal-place:<place>`), not the page, so a
  place has the same mark on every page, and all six differ. In a slide the old mark leaves with its picture and the new one
  comes in with its own, at the same speed and easing. It's still fixed to the screen otherwise (`surreal.js` notation,
  noteSvg, setNote).
- **Live things ride with their pictures** (the owner: the sphere, the light and the ship vanished and the monolith's clip
  paused during the slide). `swapTo` now:
  - starts the coming place's live things before the slide, just out of view (`runScene(next)`);
  - waits, at most 1.5 s, for its picture and the pictures its things use (the ship, the clouds);
  - moves each place's `.sulive` layer with the same transform as its picture;
  - stops the going place only once it's off the screen.

  The slide's picture panes are now put under the live layers (`prepend`).
- Checked in the local preview (1600×900): mid-slide the two layers and the two marks are exactly a screen apart, the clip
  keeps playing, the ship and the sphere are there, and afterwards only the new place's layer and mark remain. No page errors.

## 8.215 Merge, rating, flagged scores, TAS copies, the strip cycling (version `20261127d`, `CACHE_VERSION` v135)
- **Merge**: the owner's "things" (8.214, `20261127b`) met the Mahjong beta (8.212–8.213, `20261127c`). Every clash was a
  stamp; everything now carries `20261127d` / v135 (checked by a stamp-masked `git merge-file`). HANDOFF: theirs first.
- **Rate this theme** (the owner: the thumbs in the preview's footer were too small to find): at the top of the Theme
  finder, to the right of Dark mode and Animation, "Rate this theme:" with thumbs up and down for the theme that's on
  (signed in, not Custom). The switches keep their own pair (`.tflookrow`: as a third grid cell it had cut them to "D."
  and "A.."); the box sits 22px to their right and goes under them where the three don't fit. Vaporwave's 420px cap now
  skips that row. The footer thumbs are gone.
- **The strip's first order is called Trending** (the owner: "Popular" muddled with "Most liked"; the value is still `pop`).
- **The strip cycles on its own** (the owner): Trending, Most liked (once there are thumbs), New, every 8 s with a 0.4 s
  fade (none with motion reduced). It waits under the pointer or keyboard focus, while a preview is open and while the tab
  is hidden; a pick from the heading stops it for the visit. The pick isn't kept any more (`tt.tfsort` unused).
- **The preview** gets a solid backing in see-through themes (`TT.solidBg`): Surrealism's cards had shown through it.
- **Anticheat loosened, then let through** (the owner: "its basically only catching legit players", then "let runs
  through by default and still send a ping, and the moderators decide"):
  - `_anticheat.js` keeps only what a person can't do: automation (`navigator.webdriver`), 20+ made-up key presses
    (games.js counts only keydown/keyup now: extensions send made-up clicks and typing), a score more than its own replay
    gives (Snake +3, 2048 ×1.25 + 200), impossible speed, a Sprint time well under its own last piece, Reaction under
    100 ms. Gone: the clock lock, "too even", within a frame, machine pace, near a full board, a replay that can't
    follow (the page's games aren't tasengine.js, so honest runs drift), the 200 wpm typing flag (scoreFits' 250 stays).
  - A flagged score goes on the boards at once and leaves a note (`_review.js` `noteFlag`, game_state
    `run:seen:<board>`) with what each board showed before. The moderator page's tab is **Flagged scores** (every
    moderator now, not just the reviewer): **Keep** drops the note; **Remove** puts each board back where the flagged
    score is still the one on it (a better score since is never touched; first-ever entries are taken off). Older held
    scores (`run:flag:`) still show with Let it on / Throw out.
  - The ping: settings answer moderators `flagged` (one count); the Moderator button (Settings, the timetable) shows it.
  - Tested against an in-memory stand-in for the database (scratchpad `flagtest/`): ten keep/remove cases.
- **TAS copies** (the owner: people sent other people's runs as their own; anyone could fetch a run with `?rank=N`):
  `_tas.js` compares what runs do in the game, not their letters (Snake the heading each step, 2048 the moves, Tetris
  each piece's resting place and holds, up to the last scoring point), so no-op padding doesn't hide a copy. A run whose
  start is at least half of someone else's (and at least 40 steps / 30 moves / 10 pieces) is refused (409), unless the
  sender's own earlier run already had that much of it and came first. Runs now keep `since` (when that line of your own
  work began). Bots: code whose shape (comments and spacing gone, names all alike) is 85% someone else's is refused,
  unless it's mostly a starter bot (`STARTER` moved into tasengine.js so the server knows them). Moderators: **Look for
  copies** under a TAS board marks pairs that share most of their start, with which was sent first (not a verdict: the
  one copied may have improved since). The copies already on the boards are the owner's to remove.
- **The preview's footer** (the owner): no "A preview of the real page…" line; a theme that's hard work for a computer
  shows a small amber ! and why (themes.html `HEAVY`: Synthwave, Windows XP, Surrealism); Custom keeps its pointer to
  Settings; any other theme shows nothing there.
- **Liked themes** (the owner): a theme you gave a thumbs up has a tiny thumb in its card's top right corner (`.tfliked`);
  voting redraws the cards.
- **Legibility audit** (the owner: "audit the entire site for any legibility problems … preserve the look"). Scratchpad
  `legib.mjs` measures every visible text against the real pixels behind it: it records each text's colour, makes all
  text transparent, screenshots each scroll step, and `legib.py` compares (WCAG ratio, median and the worst tenth). It
  ran every theme × mode × ten pages and two dialogs (900 pages); each flagged text was then looked at in a normal
  screenshot, since a text-shadow or outline (Saul, Synthwave's halos, Vaporwave's title bars) isn't in the number.
  Two harness traps, for next time: tabs in one Chrome profile share localStorage (the site follows a theme change made
  in another tab), so each page gets its own browser context; and a screenshot `clip` is in page coordinates (scrolled
  shots were captured off by the scroll). Headless Chrome also mis-paints heavy glass after a scroll: use a tall window.
  Fixed (small changes, each theme's look kept):
  - everywhere but Plain, Classic and Glass: empty fields' hints in the theme's own grey (theme.css, under any
    theme's own rule); the timetable's "@education.nsw.gov.au" a little stronger (.7 → .88);
  - Surrealism, light: the panes .2 → .36 white, the grey and the blue a shade deeper, Free periods' panels glass, the
    tracker's "Add a subject" and the forum's "Show more posts" on chips (the owner's screenshot: dark dunes under the
    forum);
  - the cities: Free periods' panels frosted (the print showed through their small grey lines); by day, words in the
    city's colour a shade deeper and Sign out's red deeper (not Sydney: its colours stay);
  - Softclub: the halo its section names had now on the other words on the photograph, in full ink; by day those words
    (and the footer, as a strip) sit on small sheets of its frosted acrylic, since a dark figure crosses the photograph
    and a dropdown (the strip's heading) draws no shadow;
  - Aero: the same halo on intros and hints (the Theme finder's on a phone); today's day name deeper by day;
  - Synthwave: its grey .68/.72 → .82/.84, hints .45 → .62; Vaporwave: title-bar text shadow .5 → .72;
  - Skeuomorphism: a soft shadow under the blue gel buttons' white, loose lines on the wood in full ink;
  - Maximalism: the Theme finder's loose words and Revision's "Go to practice" on outlined labels; at night today's day
    name black on the yellow (it was yellow on cream); DORFic dark: the footer's links white over the
    sunset; Eco: the footer's links and section names a deeper green;
  - the preview dialog gets a solid backing in see-through themes (above).
  - Glass (the owner: complaints about reading it, "Check the dropdowns", one of the most popular themes): the
    Leaderboards and Past polls sheets were see-through (`.sheet` is the panel colour, .09 / .42 white, no blur), so the
    game tiles showed through the boards: `openSheet` (games.js, poll.js) now gives them `TT.solidBg`, in every
    see-through theme. Also: grey .66 → .8 at night and #4a5170 → #3b4160 by day, a lesson's details at full strength,
    the clouds behind a pane dimmed a little at night (brightness .8), and the themed placeholders (it had been left out).
    Native selects and their option lists were already solid (theme.css `select option`). The games you type in
    (Daily Guess Who, Whose Timetable?, Guess Who, Typing race) were checked in both modes: their fields, hints and
    suggestion lists read; the Typing race's untyped words were the old faint grey and take the firmer one.
  Left alone: the legacy originals (as they were), Plain and Classic, things faded on purpose (days outside the
  month, past periods in Studio), and XP (being rebuilt; see below). Re-measured: the changed themes went from 271
  hard-to-read texts to about 140, and what's left is mostly text with a halo or outline (not in the number) or rows
  scrolled out of a list (the harness's visibility check lets an ancestor count as a hit; `hit.contains(el)` should go).
- **Surrealism's places, one per page** (the owner: "a lot of double up or some backgrounds are completely gone"): four
  pages had shared one place, and a place could spend a day only on pages hardly anyone opens (on the 27th the sphere was
  only on the Theme finder and TAS). theme.js `SU_SLOT`: the main pages one slot each (Home, Timetable, Games, Calendar,
  Free periods, Revision, Resources), the rest sharing with a page they aren't next to. With six places Resources shares
  Home's until the seventh (the forest) is in.
- **Windows XP, option A** (the owner: Home's windows vanished on opening a page, which "defeats the point of the windowed
  system"): Home stays the desktop and every other page opens on it as a window holding a framed copy of that page
  (`skins/xp.js`, `skins/xp.css` only; framed pages get `html.xpframed`, not `?embed=1`, which hides Games' "All games" and
  Mahjong's content). Icons, tiles, Start menu, All Programs and links inside a window open windows; taskbar switch,
  minimise (not drawn, animations paused), restore, close, drag, resize (right and bottom), maximise, Ctrl+Esc from a
  window; windows come back on reload (`msc.xpopen`); a page's address loaded directly (deep links too) shows the desktop
  with that window; six windows at most (four on phones; the longest-minimised closes); a phone shows one full-screen
  window. Which pages open as windows is worked out from the address: any top-level `name.html` (or `/`) except Home,
  Hong Kong Mahjong, the vault, `index2`, `q` and `404`, so a new page opens as a window by itself. Without the Navigation
  API, a window's own script navigation turns that window into the new page (the desktop stays); Home's own script
  navigation (forum Post while signed out, Settings' Moderator) reloads the desktop once, then the page opens as a window
  and the others come back. There's no clean catch for that (scripts can't intercept `location.href`). Plain checked
  pixel-identical. Originals: scratchpad `xpa-orig/`.
- **Surrealism's seventh place, `forest`** (the owner: a dark forest with a huge glowing billboard in a clearing,
  occasionally flickering, showing the time like their reference ad). Photo: "Karachay-Cherkessia, Arkhyz, Taulu forest
  clearings after dusk", Vyacheslav Argenberg, CC BY 4.0, Commons (credited in About, logged in `PHOTO-LOG.md`).
  `tools/surreal/forest.py` (numpy) darkens it to night and renders a two-sided billboard with a camera matched to the
  photo (`images/surreal/forest.webp`, `-p`, `-dim`). An original brand, "moonbun" (no real trademark): a neon crescent
  on a red "24 HOURS" plate, "It's [clock] We're open.", "for whoever's still up". surreal.js draws the red LED clock live
  (the visitor's local time, h:mm, on the minute) and a rare flicker (every 35–75 s: the backlight dips about 300 ms or a
  few clock rows drop, only around the board; none with Animation off). Night glass and light words like the dunes. With
  seven places the seven main pages never share a place. Second pass (the first looked pasted on: crisp, floating high in
  the treeline, little light on the mist, half hidden behind the page column at 1400 wide): a 7.2 × 3.2 m board on 6.4 m
  legs, 155 m out on the meadow, turned 30°, catwalk, ladder; its glow in the mist round and under it, a sheen on the wet
  grass; the face uneven, soft, grained and hazed like the trees, bloom on the neon and the digits (the live clock drawn
  in the board's perspective through the same haze). `--su-pos:100% 35%` keeps it clear of Home's column from 1280 to
  1440 wide. Third pass (the owner: "looks like its been super imposed", the surroundings not lit, "perfectly
  rectangular … no perspective distortion", "much smaller than a real world billboard … slightly oversized"): a 20 × 6.2 m
  board (a big real one is 14.6 × 4.3) on three 11 m legs with ties, X-braces, catwalk and back frame, 130 m out, turned
  67° so it's a clear trapezoid (the near end about 16% taller), its top at the treetops; the near end runs past the
  photo's right edge (`--su-pos:100% 8%`). Nearer didn't work: the photo's lens is long, and a board that size ran out of
  the frame. The face is the brightest light in the scene: its light fans through the mist (fading leftward, so the
  page side stays dark), lights the meadow and the grass tips, and the legs stand dark against the lit fog; the flicker
  dims all of it (`forest-dim` regenerated). The live clock puts each LED dot through the face's homography. Open for the
  owner: seen that steeply the clock is narrow (hard to read on a laptop; turning it less widens it but brings it over
  the page column), the legs still look a little computer-made, and "moonbun" / "for whoever's still up" are placeholders.
  Fourth pass (the owner: "looks a bit dead"): from 1800 px wide a second picture (`forest-n`) stands the board clear of
  the right edge (about 150 px at 2560); below that it keeps the edge so it clears the page column on laptops; the slide
  picks the right one. The sky drifts behind the pines (`forest-sky`, `-skym`: at most about 5 px a minute, redrawn every
  couple of seconds, the pines masked out and untouched). Seven moths, tiny dark specks, flit in the light in front of
  the face (a small canvas, about 25 fps). Swaying grass was left out (it would tear at night). The board is now an ad
  for **Opaline Systems**, Vaporwave's made-up 90s company (`tools/vapor/scenes.js` `screenTex`): the opal tile with its
  white ring and glint on an "ALWAYS ON" plate, a lilac-to-pink face with faint rays, "It's [clock]. Still running."
  (after the Vaporwave popup "Opaline OS is still running"), "OPALINE SYSTEMS" small and spaced, "Thank you for choosing
  tomorrow." in italic; pink LED dots; the mist lit in the face's pastels. All of it stops with Animation off or motion
  reduced and pauses in a hidden tab. Fifth pass (the owner: the clock and the moths were sharper than the photo, without
  its grain, and the digits didn't fill the window: round 7's rule again): the clock fills its window (a small margin,
  through the face's homography), drawn at 3× and brought down to the photo's pixels, softened by the board's 0.7 px,
  hazed and grained like the photo; the moths a pixel or two each, softened, smeared a little along their paths, grained.
  All the theme's live canvases now scale smoothly (games.css set every canvas pixelated, which had caught the slot's
  rockfall and birds on the Games page too). Sixth pass (the owner, with photos of insects swarming floodlights: "the
  moths are drawn in black. They should really be brighter since they are reflecting the light, and there should be more
  and they should be scattered more"): 130 moths in a 3D volume around the board (about 60% in front of the face, the
  rest behind, hidden by it; about 15 m along it, 8–9 m above and below, out past its edges, thinning with distance), lit
  by the face's light at each one's position (pale pink-white against the night, the fog and the trees; dark only in front
  of the bright face; fainter in the mist), each on its own loose orbit with a wing beat and a short smear when quick;
  drawn at the photo's resolution with its grain, about 22 fps, on one canvas over the light's region only.
  Seventh pass (the owner: the moths "jitter in place rapidly", the ones in front of the board were darker than it, and
  "the text also still doesn't fit the spot on the billboard, quite frankly I'm very disappointed"; the clock had laid out
  four digit places with a blank leading one, so short times sat against the right edge). The clock: a 25 × 9 dot panel
  on the face's homography; only the characters shown are laid out, centred (every time is 19 or 23 dots wide, so "1:00"
  and "9:01" get three dark columns each side, "10:10" and "12:59" one), the middle 7 rows lit, one dark row top and
  bottom, the same size for every time; checked at 4× at 2560 and 1400 for 1:00, 9:01, 10:10, 12:59 (a console-only
  test call `__suforest.timeAs('12:59')`). The moths: smooth loops and figure-eights round slowly drifting centres, some
  swooping in to the face and out, a few looping off into the dark; steady speeds under about 1.5 m/s; the wing beat a
  brightness flicker only; always pale, a touch brighter than the face in front of it, never dark.
  Eighth pass (the owner: the clock "somehow STILL isn't centred, it must have something to do with the screen
  resolution"; the moths "a bit too slow", "a bit like some kind of sparkling effect"). **The cause: the scrollbar.**
  surreal.js placed the photo by `innerWidth`, but the photo and the live layers are drawn in the window less the
  scrollbar (about 15 px on Windows), so everything live sat a scrollbar's width to the right; headless Chrome hides
  scrollbars, which is why the tests passed. Now every place's live layer takes the same box the CSS draws the photo in,
  and redraws when a scrollbar comes or goes (no resize event). Checked with real scrollbars at 13 widths (1280 to 3440),
  three heights and DPR 1, 1.25, 1.5 and 2, on Home and the Theme finder: 104 cases, every one within a dot of even
  (worst 0.79). The other places' live things (the light, the rockfall, the sphere's reflections) were off by the same
  amount before. Moths: 100 in five kinds (tight circlers, wide loopers, darters, slow drifters, a few that settle on the
  board's edge and fly off), 1.5 to 2 times faster (darters to about 2.8 m/s), about one in nine bigger with wings that
  open and shut a pixel or two, no flicker on the small ones, the tiniest over the face fainter.
- **Forum: votes to hide** (the owner, 29 November 2026): an open vote says "N more votes required" (`votesNeeded`: the
  hide count from the server less the YESes). At the top of the forum, under the notifications, a card for each open vote
  you can still answer (not your post, not one you've voted on: `renderVotes`, `#fvotes`): "Hide post? A vote by … on a
  post by …", how many more it needs, the start of the post; pressing it opens the forum and the thread, scrolls to the
  post and outlines it (`jumpToPost`, shared with the notifications), where YES and NO are. No new calls: it's drawn from
  the posts already loaded. Checked in the preview with a vote put in the page (the mock has none open). Then (the owner:
  "There should be notifications for each vote to hide and a button to dismiss"): a card for every open vote (no cap),
  each with a dismiss button (`.fvx`), and "Dismiss all"; dismissed ones are kept in your synced settings
  (`tt.votedismiss`, the last 100) and the vote still shows on the post.
- **Surrealism's forum spaced out** (the owner: "quite ugly … needs to be spaced out more"): the forum is one glass pane
  there and had no padding at its sides, so the heading, the box and the posts ran into its edges. Now 22–24 px inside,
  more room between the heading, the notifications, the box, the posts (14 px apart, 16–18 px inside each) and Show more.
- **Synthwave's resolution** (the owner: "it still just doesn't look good, I think it could be missing antialiasing"): the
  edges were smoothed already (four samples, and TAA), but on a computer the scene was capped at 1.35 million pixels at
  one per CSS pixel (`FX.scenes.synth` `maxPx`, `dpr`), so a 2560 × 1080 screen drew at 0.70 a side and an ultrawide at
  about half, stretched up soft and stepped, and a scaled display drew under its own pixels. Now `dpr` 1.5 and `maxPx`
  3.7e6: 2560 × 1080 draws at 2560 × 1080, a 1536 × 864 window at 125% at 1920 × 1080. A computer that can't keep up still
  steps itself down (fx.js `BG.q`). Phones are as before.
- **Vercel CPU** (the owner, 28 November 2026: Hobby's 4 hours of Fluid Active CPU a month 90% used, "A lot seems to be
  coming from leaderboards … it sends a call literally every time you open it"). Active CPU counts computing, not waiting,
  so the cost is mostly calls that needn't happen:
  - **Leaderboards**: opening them sent a call a board (about 19), every time, and Studio/Apple's game tiles did the same
    on every Games visit. Now one call, `GET /api/leaderboard?summary=1&boards=…&tetris=…&tas=…` (each board's all-time
    top 20 as the single calls give them, the year's when asked; Tetris's three boards read straight from their tables
    in tetris.js's shapes; TAS via `tasBoard`), and every board read in games.js goes through `lbGet`: kept 5 minutes,
    for the same person, in memory and sessionStorage (`msc.lbc`), so reopening and the next page cost nothing. Anything
    the tab sends to /api/leaderboard or /api/tetris (not tickets) clears it (a wrapper on `TT.api`), so your own score
    shows at once. If the summary fails it falls back to a call a board. The moderator page still reads live.
  - **Settings sync**: `syncPull` ran on every page for everyone; now once every 5 minutes a tab (`tt.pullat`; signing in
    forces it; pushes are unchanged). **Onboarding** (tour.js) once every 30 minutes a tab. **Poll live count** every
    2 minutes, not 45 s. **Timetable refresh** every 30 minutes and only while on screen (was 15, hidden tabs too). The
    Theme finder's Trending order is kept 30 minutes a tab.
  - Checked in the local preview: boards reopened, and on the next page, made no calls; a second settings pull within
    5 minutes made none; no page errors. The summary endpoint was run against an in-memory database (scratchpad
    `flagtest/sumtest.mjs`): every board in one answer, no emails. The local mock doesn't know `summary`, so there the
    boards fall back to a call each the first time.
  - Not changed: the forum and poll on Home (a call a visit), the weather (already 10 minutes), Six Degrees' maps and
    pools (already cached 6 and 12 hours), the one-person time limit's 30 s tick.
- Next free stamp: `20261127e` / v136.

## 8.216 TAS: watch a run, not its moves (version `20261127e`, `CACHE_VERSION` v136)

- `GET ?tas=<cat>&rank=N` gives the movie and the bot code only to the run's owner (and moderators). Everyone else gets
  `watch`, the movie XORed with `(i*131+7)&255` and base64'd; tas.js plays it with the Studio locked (the movie box stays
  empty, Download and Undo give nothing, the first key after it starts a fresh game). It only stops copy and paste:
  anyone reading tas.js can undo it, and anyone watching can see the moves, so `takenFrom` (8.215) is still what
  refuses a copy on send.
- The flagging from my branch (`flagScore`, notice to Alex) was dropped in the merge for 8.215's `noteFlag` /
  `settleFlag`, which does the same and also puts boards back.
- Next free stamp: `20261127f` / v137 (taken by 8.217).

## 8.217 Who's on each theme (version `20261127f`, `CACHE_VERSION` v137)

- **Moderator page → Themes** (the owner, 29 November 2026: "I should be able to see exactly who is using each theme"):
  each theme's row opens (a `<details>`, `.thdet`) to the people on it, by display name (with the year too if `SHOW_YEARS` is turned back on), the ones active
  in the last 30 days first, then the rest dimmed with when they last synced (`.thwho`, `seenAgo`). The server already
  read every synced row for the counts; `GET ?themes=1` (moderators only, `isAdmin`) now also reads `email` and answers
  `who: { skin: [{ name, active, at }] }`, names through `displayNames` / `yearTags` as the boards do. No emails go to the
  page and no extra call is made. Checked in the local preview (the mock now answers made-up "Test" names) in Plain,
  Glass dark and on a phone.
- Next free stamp: `20261127g` / v138 (taken by 8.218).

## 8.218 Synthwave's street: the shop, the car, the city, the lobby, the pavements, TAA, the bake (version `20261127g`, `CACHE_VERSION` v138)

- The owner's "lil tweaks" commit (8.217, `20261127f`) caught `fx/synth.js` part way through this work and was pushed; it was checked
  afterwards on Home, the timetable, Games and Calendar (renders, no page errors, no `console.error`). This section is the finished
  version, restamped so browsers holding `20261127f` take it. About's credit for the car now says silver-grey (`home.html`).
- **Also in this version: the timetable looks ahead at the weekend** (the owner, 30 November 2026: "the next box should show
  the first [period] of the next week on the weekends and the first day of the next week should be highlighted too so you
  know whats coming up on the next week"). Before, Saturday and Sunday had no cycle day, so Next said "Nothing scheduled"
  and the grid stayed on the week just gone. Now (`render()` in index.html: `ahead`, `refDay`, `refCycle`, `aheadKey`):
  - the coming week is on screen at the weekend, with its letter and dates; phones open on Monday;
  - Monday's heading is marked like today, in every layout (`dayHead`, Studio's `.dh`, Apple's `.apday`/`.apcol`, Apple's
    toolbar says "Coming week");
  - Now says "Enjoy the weekend"; Next is Monday's first class, "Monday" on Saturday and "Tomorrow" on Sunday;
  - `todayKey` stays null, so nothing is dimmed as past or shown as running;
  - a page left open from Friday into Saturday moves to the new week by itself (`viewBase`).
  Checked in the local preview with the clock set to Saturday 2 pm, Sunday 8 pm, Friday 4 pm and Monday 10 am, in Plain,
  Studio and on a phone. Friday after school and weekdays are unchanged. Apple is a hidden theme, so its layout was edited
  to match but not seen.
- **What changed** (`fx/synth.js`, `tools/synth/car.py`, `models/synth/car.glb`,
  `images/synth/car.webp`, the three `street-night*` stills made again with `tools/synth/stills.mjs --only street`). The owner, 29 November, in
  several messages; each point and what answers it:
  - **The video shop** ("the weakest element in the scene, the windows look flat and generally weird, the interior looks very odd. In the
    reference i sent earlier, the windows are balanced in the composition much better"). Rebuilt on the model's box (the shop's block in the
    street scene): a pier at each end and four equal bays; a shop storey (4.2 m) and two floors of flats over it, a window centred in each bay on
    each floor; the door in the far bay, the shop's window over the other three, its mullions under the upstairs piers, centred under "Video
    rental". Upstairs windows are openings: brick reveals 20 cm deep, a stone sill, a frame with mullion and transom, a soldier course over
    each, a cornice along the top. Behind each pane a room by interior mapping (`ROOM_V`/`ROOM_F`: walls, floor, ceiling, a low and a tall
    piece of furniture, a lamp; rooms warm, cool, pink, dim or dark, one lit only by the television, which is now that window's light, `flick.tv`
    = the uniform); blinds and curtains part drawn; the glass gives back the sky and the street lamp. The shop is real geometry behind real
    glass: shelves of tapes face-out round the walls, three racks of spines running back, a counter by the door, lit genre boards, hanging strip
    lights, two posters on easels, lit in its own shader (`SHOP_V`/`SHOP_F`); the glass (`GLASS_F`) gives back the horizon's pink and the
    cinema's neon. Its reveals, sills and frames carry the neon's light baked per corner (`trimM`). "OPEN late" hangs inside the glass.
  - **The right side washed out** ("the focal point is meant to be the sun"): darker brick, the pink tubes thinner and dimmer (7 cm at 2.7 to
    5.5 cm at 2.0), their light kept within the floor they light, no haze sprite round the sign, the sign at 1.25, the shop's pool and light
    smaller. Mean luminance of the right quarter at the owner's 3440 x 1235: 0.073 to 0.026; the left third (sun side) is a little brighter.
  - **The car** ("not reflective and smooth enough ... I prefer the white/grey too, the current cyan sticks out way too much ... a much deeper
    shadow"): `car.py --paint` default is now `#6e717d` (a middling silver-grey; picture and credit string remade; the mesh is unchanged). In
    the car's shader a clear coat: a Fresnel mirror of the sky, the horizon's line, the wet street, a soft sun, the cinema's and shop's neon,
    the street lamp; the paint's own light turned down so the reflections carry it. A new contact shadow worked out from the footprint (near
    black under the body, a wider faint skirt). **About's credit line in `home.html` still says "repainted teal": it should now say silver-grey
    (CC BY-SA asks the changes be stated).** The memory note `synth-car-cc0-model` says dark teal: now silver-grey.
  - **Home's city** ("should be reshuffled slightly compared to the timetable page so it reads as a different city, and lights should be yellow
    with the sky behind it slightly brighter"): two clusters with a gap where the sun shows to the water, a slim tower over the taller one
    (towers take `sy` now), windows yellow (`look.win`, `look.winK`), the haze towards the sun lifted (`look.hazeSun`). The bay is unchanged.
  - **The cinema's lobby** ("could have a tiny bit more detail and made darker ... the poster inside is a bit jarring"): darker plum walls and
    downlights, a patterned carpet, a ticket counter with a dim case, rope barriers on brass posts; the big poster gone, small dimmed framed
    ones instead, quiet nods to the other themes (Opaline Systems' tile, ring, glint and line; a chrome ball over still water; a pastel sunset
    over a chequered floor; a bubble over a green hill; a rolling green hill, none of anyone's artwork).
  - **Pavements** ("very flat and bland ... chamfers, indents, texture"): their material's shader (`paveM`) draws 60 cm flags with sunken joints,
    a band of kerb stones along every kerb, the concrete scan's grain, wet patches, a bevelled top edge catching a thin pink line; the ground's
    shader (`STREET`) a gutter along every kerb with a grate every 12 m. The kerbs are the model's pavement edges (`EDGES`, `uEdge`). The
    model's normals are smoothed across its corners, so the shader takes each face's own normal. Gloss is capped: wetter, the quay glinted the
    low sun white.
  - **The park** ("underbaked ... just extend the plaza"): gone; the plaza's paving runs on over it, its palms in planters, the low lights carry on
    along the waterfront, a second bench. Wider than 2.85 : 1 the sides fade smoothly to dark (`look.sideA`, `uSide` in `COMP_F`): checked at
    3440 x 1440, 3840 x 1600 (no fade at either) and 5120 x 1440.
  - **TAA** ("mild ghosting and the bands on the sun occasionally blurring together"): `TAA_F` now clips the history to the neighbourhood's mean
    give or take `uCl` standard deviations in YCoCg (1.6; the bay 2.4, `look.taaClip`); the old clamp let a whole range through each side. The
    sky and the sun are drawn on their own, unshifted and never steadied, and the steadied picture goes over them by its alpha (`SEP`; the
    mirror still sees them; additive materials leave alpha alone). The frame's share stays .06 (.04 on phones): at .1 the palm crown twinkled more.
  - **The bake** ("Could static parts of the scene be baked"): the street's camera never moves, so what never changes (`STAT`: buildings, shop,
    lamps, city, bollards, plaza furniture) is drawn once at up to twice the screen each way, four times a quarter pixel apart and averaged,
    with its depth; each frame draws only what moves or blends (`DYN`: the wet ground and its mirror, palms, cinema and marquee, the rooms,
    the car; `TRANS`) and lays the baked picture in by depth (`bakeQuad`, one drawing a frame). Made again on resize (so on a quality step down),
    mode change, or if the camera is not where it was baked. The car stays out of it: baked, its chrome lines came out as dots.
  - **Measured** (1920 x 1080, time held still): draw calls 331 to 224, triangles 355,000 to 209,000; a frame in SwiftShader 1,394 to 1,181 ms
    (about 15% less); on this machine's GPU unchanged (3.2 to 3.3 ms with a read-back each frame). The cost is mostly per pixel (the wet
    ground's smear, the mirror, which still draws everything, the passes), not geometry. Frame-to-frame change, street: mean 0.084 to 0.053,
    99th percentile of cells 0.53 to 0.40; bay: mean 0.092 to 0.081, 99th 0.49 to 0.50. The busiest cell in both is a palm's crown, as before.
  - Not done: baking the mirror's own picture (the biggest per-frame cost left); a lower redraw rate (the street always has something moving).
- **Round 2** (the owner's review of the above, 29 to 30 November; still `20261127g` / v138, not restamped). `fx/synth.js`,
  `tools/synth/car.py`, `images/synth/car.webp`, the three `street-night*` stills (remade), `PHOTO-LOG.md`.
  - **City** ("isn't dense enough, it needs to extend out to the left too for wide screens and maybe the rightmost buildings ... removed
    so the sun peaks out"): four groups (a tall core with its slim tower left of the sun, the city carrying on left, low outskirts, a low
    town towards the sun), nothing right of x = 5, a fourth low islet on the left. About 170 towers (was 90). The bay is unchanged.
  - **The sun as key light** ("the shadows should really be coming from the setting sun"; then "make sure the shadows actually line up
    with the sun"): `SH` in the street block. The light is `sunDir` itself (where the disc is drawn, 3.4 degrees up), so every shadow is
    long and runs straight away from the sun; on the ground they all lead back to the point on the horizon under it. One orthographic
    depth picture from the sun (4096 x 1024) and a ground mask from it (2048 x 920) are drawn once (`look.shadows`, called from `render`
    when `shDirty`: the first frame and every resize, as the car is parked by the window; that also re-bakes). The ground shader reads the
    mask (`uShTex`, `uShBox`, `uShK` .16: shadowed ground and its reflection darkened); the pavements read the depth picture (`sunLit`). In
    the sun, a little warm light on the stones. The scene's directional light takes the sun's direction and a warm colour (`look.sunKey`).
    Palms cast their shadow at rest. Checked by projecting the sun, the bollard tops and their computed shadow tips: collinear (scratchpad
    sheet). The car's shadow is a real cast shadow now, with the dark contact shadow kept under it.
  - **The car** ("its just grey now. It still needs the gloss coat ... fake reflections of the neon along the bodywork ... wet rather than a
    mirror finish"; "the front-left wing has dark blotches"; "the cars right tyres are clipping into the pavement"): the coat's reflections
    are faked along the body: the cinema's four ring colours as bands by the reflected ray's height (above the horizon, and their
    reflection in the street below it), the shop's pink and blue low, the sun as a warm line, darker wet paint between, a little broken
    (`wet`). Paint darkened, the direct light on it held down. The blotches were the photograph's grey seam taken for dark trim: `car.py`
    now paints thin dark streaks on the bodywork over (`streaks()`) and the front wing's seam box. Parked 25 cm from the kerb's face, by
    the tyres' outer face found from the model (`tyreOut`). Clears the page column as before: at 1920 x 1080 the car starts 13 px right
    of it; 2560 x 1080 77 px, 3440 x 1440 103 px, 3440 x 1235 30 px; laptops as before (the nose behind the column).
  - **Road** ("looks two dimensional ... no puddles ... more like a dirty mirror than a wet road"): `STREET` now has puddles (`pud`, from
    two noises and the scan's dips: smooth, nearly a mirror, darker) and between them damp asphalt (rougher, giving back less), and the
    stones' relief (a normal from the asphalt scan, only where a stone is bigger than a pixel) catching the low sun.
  - **Lamps and bollards** ("shouldn't be creating such clean, bright spots of light on the ground"): no small pool under each head; one
    wide dim pool a lamp (12 to 16 m, .1 to .15); streaks and kerb light a third; bollard bands dimmer and their pools faint and wide. The
    pavement bevel's pink line is halved and the pavement's gloss capped, so the quay edge no longer glints.
  - **The shop's sign** ("larger and bolder ... the rental text and the top of the window being pushed down slightly ... actual neon with the
    tubes running around the outline ... a different font"): Damion (Vernon Adams, OFL, PHOTO-LOG.md), loaded from Google Fonts (the site's
    existing host). The words are drawn emboldened on a canvas, their outlines traced (marching squares), simplified and smoothed, and a tube
    bent along each. "Video" 1.45 m, "rental" .86 m; the window's top 20 cm lower. Without the font, the old glowing sign.
  - **Windows** ("a bit brighter and more uniform"): every lit room in one warm family (no blue or pink rooms), lamps a little brighter;
    dark rooms stay dark.
  - **TV** ("just the light in window ... cycling through different noise patterns with random cuts ... from one corner ... subtle"): no
    screen; a cool light from the room's far corner, low, whose strength and the soft pattern it throws change every half second to four
    seconds, eased over about a tenth of a second.
  - Measured (1920 x 1080, time held still): calls 224 to 213, triangles 209,000 to 320,000 (the city's towers, drawn twice: picture and
    mirror); a frame on this machine's GPU 3.3 to 3.2 to 3.5 ms (unchanged within noise), in SwiftShader 1,181 to 1,316 ms. The shadow
    pictures cost nothing per frame. Frame-to-frame change (street): mean .053 to .043, 99th percentile of cells .40 to .41.
  - Checked: Home (also light mode and a phone), the timetable, Games and Calendar: renders, no page errors, no `console.error` or warnings;
    1920 x 1080, 1536 x 864 at 125%, 3440 x 1440, 3440 x 1235, 5120 x 1440.
- **Round 3** (the review of round 2, 30 November; still `20261127g` / v138). `fx/synth.js` and the three `street-night*` stills only.
  - **Sun shadows you can see** (revised after review: the first try lit the sunny ground with diffuse warmth, and it read as dry sand).
    The sun is 3.4 degrees up, so level ground gets next to no diffuse light from it; the warmth is now glare only (`STREET`): where
    the mirrored ray from a point meets the sun, drawn out towards us (narrow and strong in a puddle or the bay, `gl`; broader, dimmer and
    broken by the stones on damp asphalt, `gd`; none on drier patches, `dry`), plus a faint warm tint. The ground keeps round 2's colours.
    Each puddle has a soft rim of soaked, darker asphalt (`prim`) and an edge broken by the stones, so no hard cut-outs. The pavements
    (`paveM`) the same: glare on the tops, warm light full on a kerb face turned to the sun. In shadow the glare and tint are gone and
    the ground cool and darker (`uShK` .2). The shadow's edge is crisp at the caster's foot and softens with distance (`sunSoft` in
    `SH_GLSL`). Still drawn once. The glare runs from the sun towards us across the plaza, so the bollards', railing's, bench's and
    palms' shadows cross it as dark bands; the road is well off the sun's line from the page's camera, so there the car's shadow reads
    as a darker patch rather than a cut through glare. Ground colour at 1920 x 1080 (mean RGB): road 81,29,65 (round 2 81,31,66); the
    strip right of the bollards 84,41,47 (74,35,45); the plaza, which holds the glare, 143,91,69 (113,66,60).
  - **The car's reflections follow the geometry**: the round-2 bands (by the reflected ray's height alone) read as a painted rainbow
    livery. Now `carEnv` (`CARENV`) traces the reflected ray against the scene's real lights: the cinema's rings (`glowU`, so they chase
    with it) and the letters of its sign, the shop's pink tubes (`SHOPX.tubes`), its blue sign and window (`SHOPX.signBox`, `winBox`),
    the waterfront lamps, the plaza's low lights, the street lamp, the sun and the horizon; a dark violet sky above and the dark street
    below. Each is blurred by the distance travelled and by the ray's turn across the pixel (`rfw`, so nothing twinkles under the
    steadying), and is less saturated at a slant. The paint and its own light are back up a little, so the silver reads between them.
  - **City**: towards the sun the buildings thin out and step down (`thin`), with four low roofs trailing off; the sun's right side is
    still clear.
  - Measured (1920 x 1080, time held still, after the glare revision): a frame on this machine's GPU 3.3 ms (3.0 to 3.6 before), in
    SwiftShader about 1,280 ms (1,316 in round 2). Frame-to-frame change: mean .046, 99th percentile .43, busiest cell the palm's crown
    (round 2: .043, .41).
  - Checked: Home, the timetable, Games and Calendar: no page errors, no `console.error` or warnings; 1920 x 1080, 1536 x 864 at 125%,
    3440 x 1440, 3440 x 1235, 5120 x 1440.
- **The car's contact shadow** (the owner, 30 November: "I just dont like the hard rectangular shadow directly under the car"):
  it was a near-black slab a little inside the body with 10 cm corners, and its straight edge showed past the sills. Now it
  is darkest deep under the middle and eases out over about 80 cm to nothing just past the sills, tucked in under the
  overhangs, with corners rounded by 55 cm; the tyre patches still anchor it. Stills remade. Checked at 1920 x 1080 and
  3440 x 1440; no page errors on the four pages.
- Next free stamp: `20261127h` / v139 (taken by 8.219).

## 8.219 Forum: votes to hide are windows, hidden posts are just SHOW POST (version `20261127h`, `CACHE_VERSION` v139)

- The owner, 30 November 2026: "The vote shouldn't show under posts already hidden, so it literally just shows SHOW POST and
  then HIDE POST. Also, the votes should look like a different widget/window, it can be offset from the post itself possibly
  so it reads like a popup rather than an extension".
- **Hidden posts** (home.html `postCard`): one row, as tall as the SHOW POST button (`.fshow`, 28 px), with who and when inside
  the button; no card, no Reply (the owner, the same day: "literally just a show post button tall, currently they take about as
  much space as a one line message"). "Show N more replies" and a moderator's "Clear the votes" (on hover; not on phones) are
  small buttons on the same row. Measured in 21 themes: 28 px, 32 in De Stijl and Studio and 33 in XP (lists), 34 in Saul.
  Opened, it's the whole post with HIDE POST. No vote box, no counts.
- **A vote that's on, or ended as kept** (`voteBox`, `.fvbox` in `.fpost.fvoting`): a small opaque window (`TT.solidBg`, again
  on `tt:look`) with a title bar (Hide post? / Vote by: NAME), hanging about 13 px past the post's right edge and 21 px below
  it; the post keeps 24 px under itself for it. On a wide screen it comes up beside Reply; with the reply box open it goes
  under that. "Clear the votes" is in the window while there is one. XP and Vaporwave give it their own title bar and frame.
  Apple, Studio, XP and De Stijl (posts that touch, or lists that clip) keep it floating inside the post's corner; `--fvout`
  is how far it hangs out.
- De Stijl's hidden post was dark text on black, and Synthwave's name had nothing behind it: the button is opaque now.
- Checked in the local preview in 15 themes at 1300 px (Plain and Swiss at 400 px too; Swiss only there), and Studio’s forum page: no sideways scroll, clear of the
  next post, buttons reachable, YES still sends the same request. Apple is hidden, so not seen. No server change.
- Next free stamp: `20261127i` / v140 (taken by 8.220).

## 8.220 Forum: failed votes go away (version `20261127i`, `CACHE_VERSION` v140)

- The owner pushed 8.219 (`hide`) before this. **A vote that failed** (home.html `voting`, KEEP_AT noes) shows nothing any more (the owner: "votes should go away if they failed, no need to keep them there"):
  the post looks like any other. The server still has it, so a second vote on that post still can't be started (as before), and
  a moderator's "Clear the votes" is in the post's corner on hover.
- Checked in the local preview in Plain and XP: failed, live, hidden and never-voted posts. No server change.
- Next free stamp: `20261127j` / v141 (taken by 8.221).

## 8.221 Triplets: a hint after two mistakes, a second on the last (version `20261127j`, `CACHE_VERSION` v141)

- The owner, 1 December 2026: "maybe show the first hint after 2 mistakes, second hint on your last mistake and it only shows it
  if you already got one group, if you have no groups it just only shows the first group hint". (A few minutes before, they asked
  for the hints to go with six people left, then said to ignore that; the one-away wording at six is as it was.)
- **Days from 2 December** (`TWO_HINTS_FROM`, `hintsFor` in `api/_connroute.js`, worked out from the guesses, nothing stored):
  - after two mistakes, two people outlined (gold) from the easiest group unsolved at that moment, until that group's found;
  - with one mistake left and at least one group found, two more (blue) from another unsolved group. If the first group turns up
    after the last mistake, the second hint comes then. With no group found, only the first.
  - with one group left, none. The board sends `twoHints`; the note under the lives names one or both.
- Earlier days keep their hints (25 November to 1 December: one on the last mistake; before: the button). Quartets is unchanged.
- Checked: `hintsFor` run over every order of guesses in the scratchpad `twohint.mjs`, and played in the local preview.
- Next free stamp: `20261127k` / v142 (taken by 8.222).

## 8.222 Polls: a fake question first. Tetris: no endless spinning (version `20261127k`, `CACHE_VERSION` v142)

- **A fake question first** (the owner, 1 December 2026: a ridiculous suggestion appears on Monday "and then it gets rubbed off or
  wiped away to show the actual question"; "Make sure the text entry is greyed out ... only up for maybe 1 to 3 seconds. The
  animaiton can start slow so they have time to read it before it gets fully erased").
  - **The owner has to run one line of SQL first** (SETUP.md, the weekly poll): `alter table poll add column if not exists tease
    text, add column if not exists tease_years text;`. Until then (`hasTease` in `api/_poll.js`, looked at every ten minutes) the box is off and everything is as it was.
  - Moderator page, Polls: "Fake question first (optional)" (`#pffake`), saved as `poll.tease` (120 letters; the same as the real
    question or empty saves nothing; a page that doesn't send it leaves what's saved). Locked with the rest of a live question.
    "Preview Monday" plays it, with the words passed through `msc.pollpv` on the device, not the address.
  - **Years** (the owner, the same day: "make it so I can set which year groups they are visible to"): "Who sees it" under the box,
    everyone the poll is for or any of Years 7 to 12, saved as `tease_years` ("11,12"; empty is everyone). `teaseFor` in
    `api/_poll.js` decides, so the other years are never sent the words; someone whose year isn't known (staff) never gets one
    that's for some years. Years are the school directory's: those who start Year 12 work in Term 4 are still Year 11 there.
  - Sent only to someone who hasn't voted, while the poll's open. Never in the share preview, past polls or results.
  - poll.js `dressFake` swaps the question's text before the week's show, whatever it is, and greys out and disables the vote;
    `rubOut` then holds it for 0.3 to 0.7 s, rubs it out in 1.3 s (slow first; a mask over the question, a blurred smudge, crumbs),
    and writes the real one in 0.43 s. A screen reader is told the real one throughout. Reduced motion never sees it; a click or
    Escape goes straight to the real question; `undress` always puts everything back.
  - Never put an actual fake question in the code: the repo is public and some name people.
- **Tetris** (the owner, the same day: "you can just hold a key and it will keep spinning forever, needs a time limit after which it
  sets"): a turn that kicked the piece off the floor cleared its 15 resets, and landing again restarted the half second.
  Now (`updateGround`, `freshLock`, `LOCK_MAX` in games.js) only falling to a new lowest row starts them again, and a piece sets 4 s
  after it first lands on a row whatever is done to it. If it's in the air then, it drops and sets, unless that takes it lower than
  it's been (then its time starts again there). All modes, lobbies included; pausing no longer uses up the time. The TAS engine
  (`tasengine.js`) has its own rules and is unchanged, as are all saved scores.
- Checked: the reveal recorded frame by frame in the local preview (all six shows, the first-ever one, long questions both ways, a
  phone, Terminal, Synthwave, skipped, reduced motion, the live path); `pollSetOne` on a stub database; Tetris' old and new lock
  code side by side on a made-up clock (scratchpad `tetlock.mjs`): holding rotate never set in 74 of 105 set-ups before, 0 now.
- Next free stamp: `20261127l` / v143 (taken by 8.223).

## 8.223 Bans from polls and poll suggestions; "Suggestions are not anonymous" (version `20261127l`, `CACHE_VERSION` v143)

- The owner, 3 December 2026, after a run of racist, homophobic, transphobic and sexual poll suggestions, posted a reminder that
  suggestions aren't anonymous and that such suggestions will mean "a ban from participating in polls or sending suggestions".
- **Bans tab:** a second row of choices, "Polls" and "Poll suggestions" (`BAN_EXTRA` in `api/_settings.js`), kept in the same
  `game_bans` row. They're never part of "Every game" (`covers`), and picking Every game keeps them; existing bans are unchanged.
- **Polls:** a banned person's vote is refused (`pollvote`), and the card says "A moderator has taken you off the polls." with no
  answer box or "vote to see" bars. The final results on Friday still show, as they do for everyone.
- **Poll suggestions:** refused (`pollsuggest`), and "Suggest next week's question" is hidden for them (`noSuggest`). Feature
  ideas aren't affected.
- **The form** says "Suggestions are not anonymous." under the box (`.psugnote`), the owner's words.
- Checked: the ban rules on a stub database (scratchpad `bantest.mjs`), the Bans tab, and the poll card banned and not.
- **A hidden thread's replies are hidden too** (the owner, the same day: "Hidden posts should hide the replies too until you show
  the post"): home.html `renderForum` draws only the SHOW POST row, which says how many replies there are ("Gus Seven · 1h ago · 4
  replies"); SHOW POST brings the post and its replies (the first, then "Show N more replies"), HIDE POST folds them away again.
  Votes on replies inside a hidden thread get no card at the top of the forum until it's shown. A hidden reply in a shown thread
  folds on its own, as before.
- **Editing forum posts** (the owner, the same day: "Add an edit post button for the poster next to the delete button that shows a
  tag on the message that its been edited"). **Needs one line of SQL** (SETUP.md, the forum): `alter table forum_post add column if
  not exists edited_at timestamptz;`; until then there's no button (`hasEdited`). "edit" sits beside "delete" on your own posts (and
  on MSC Unofficial's for a moderator); the words open in a box where they were, with Save and Cancel (Esc cancels, Ctrl+Enter
  saves; what's typed survives a redraw, `editing`). The server (`action: "edit"`) checks it's yours, keeps the post length limit
  and the posting rate limit, and sets `edited_at`; the post then shows "edited" in italics after its time, with when on hover.
- Next free stamp: `20261127m` / v144 (taken by 8.224).

## 8.224 About: what's kept and who can see it (version `20261127m`, `CACHE_VERSION` v144)

- The owner rewrote About (committed as `update`) after someone asked about privacy, then asked for it to be checked and fixed in
  their own wording. Changed, and nothing else: the list of what's kept ("for example", plus reactions, birthdays and who has
  voted), "what you vote for in polls is completely private" (who has voted is recorded), what moderators can see by name (who
  sent each suggestion, who uses which theme, who has signed in and when, forum posts in every year and class), Google Fonts in
  Technical, and two typos. The staff note (theme.js) no longer says "nothing personal is allowed on the site".
- Keep About true when adding anything that stores data or shows moderators something by name.
- **MSC Unofficial's posts always show in full** (the owner: "it shouldn't have the show more button"): home.html `bodyHtml` skips
  the "Show full message" fold for `p.official`. Everyone else's long posts fold as before.
- Next free stamp: `20261127n` / v145 (taken by 8.225).

## 8.225 Calendar: birthdays gone, class events only for their class, shared events can be removed (version `20261127n`, `CACHE_VERSION` v145)

The owner, 3 December 2026, after asking how secure the calendar is: "remove birthdays entirely and resolve the problems".
- **Birthdays removed.** `api/_birthdays.js` is deleted; `/api/calendar?birthdays=1` answers 410 "The birthday register has been
  removed." (its page is on `/andre/`, which is left alone: its button now gets that message). The moderator Overview no longer
  counts them, and About no longer lists them. **The `birthday` table and its rows are still in Supabase**: SETUP.md has
  `drop table if exists birthday;` for the owner to run if they want the data gone too (not run by us; it can't be undone). The
  real student address the register used to find its year (`ANCHOR`) went with the file.
- **Subject (class) events** (`api/_subjectcal.js`): only someone whose school timetable has the course can add, change, move or
  remove its events (`coursesOf`, read as the server account, kept 6 hours; moderators can do any). If the school can't be
  reached, the change is refused with "Try again soon", never let through. Removals are kept (`deleted_at`, `deleted_by`) once
  the owner runs `alter table subject_event add column if not exists deleted_at timestamptz, add column if not exists deleted_by
  text;` (SETUP.md); until then a removal deletes the row as before. Reading is unchanged.
- **Shared events** (`api/calendar.js`, calendar.html): someone an event is shared with can take it off their calendar (tap it:
  the details, then "Remove this from your calendar?"; `action: "leave"`). They're kept in its list as "!" + their address,
  never shown or counted, so its owner can't add them back to that event. (A new event could still be shared with them: a
  per-person block would be the next step if that's abused.)
- Checked: the real `_subjectcal.js` and `calendar.js` against a stand-in database (scratchpad `caltest/`), and the calendar page's
  new prompt in the local preview (the mock now answers `/api/calendar` with two made-up events).
- Next free stamp: `20261127o` / v146 (taken by 8.226).

## 8.226 Theme finder: a line on what inspired each theme (version `20261127o`, `CACHE_VERSION` v146)

- The owner, 5 December 2026: a short description of each theme, "to express my personal references and inspiration", written by
  them. In the preview only (not under the cards, which stay easy to scan): a muted line under the theme's name, `#tfpvabout`,
  from `ABOUT` near the top of themes.html's script (every theme listed, all empty; an empty one shows nothing). The graphically
  intensive warning stays where it is, in the footer.
- The preview now fits the window's height as well as its width (`fit()`: the page shrinks and centres when the dialog would be
  taller than the window), and refits when moving between themes, since lines differ in length. Before, at 900 px tall the
  footer's buttons were already cut off; checked at 1200x900, 1366x700, 1920x1080 and a phone with a sample line.
- Next free stamp: `20261127p` / v147 (taken by 8.233; 8.227 to 8.232 went out under 8.226's `20261127o`).

## 8.227 The owner's commits `acid` and `acid graphix` (5 December, under `20261127o` / v146)

- The owner committed and pushed the work of 8.228 to 8.232 as it stood that evening, under 8.226's stamp, before these notes
  were written up. The notes below are for what went out then. Two things were still moving and are finished in 8.233: the
  Acid animation (that commit had an earlier `fx/acid.js` and a 120-frame star pack), and the Dystopia prototype's scripts.
- Four agents worked in parallel that day; each section below is one of them (the doodle and bracket framework; the Synthwave
  and Notebook transitions and the XP taskbar; Vectorheart; Acid Graphics), plus 8.232's small fixes.

## 8.228 This week: a doodle or a bracket beside the poll (framework, off until the SQL is run)

The owner's design (mockup of 2 December 2026, scratchpad `this-week-mockup.png`): Home keeps one "This week" card. A week
with an extra gets a small tab switch where the poll's chip was, "Poll · Draw" or "Poll · Bracket", with a "New" pill on the
extra until it's opened. Home always opens on the poll. Nothing changes until the owner runs the SQL (SETUP.md, "Weekly
extras") and sets a week's extra in the planner; until then Home is exactly as before (checked: chip, no tabs, no pane).

**Run the SQL first** (SETUP.md, new section "Weekly extras: a doodle or a bracket beside the poll", safe to run more than
once, creates six tables and three functions, touches no existing table). Then Games → Moderator → Polls → pick next week →
"This week's extra" → Doodle or Bracket → Save. It opens with the poll at 9:30 Monday and locks then.

### Files
- `api/_extra.js` (new): everything server-side. Constants at the top (times, limits). Served through `/api/forum`, so no
  new function. Header comment has the design, anonymity model and table list.
- `api/forum.js`: imports it; `extraAlong` hands the summary to the poll's answer (`?withpoll=1` and `?poll=1`, so Home's
  one request carries it); `GET ?extra=doodle|bracket|gallery`; POST actions `doodledraw | doodlevote | doodlereport |
  bracketvote | doodlemod | extrabatch`. Staff (`isStaff`) get no doodle at all (as the forum); the bracket is open to them
  (as the poll).
- `api/_poll.js`: `addDays`, `isMonday`, `lockedWeek` exported; new `weekAt(week, seconds)` (a Sydney wall-clock moment as
  an instant, DST-safe); `pollGet(req, res, me, NAMES, more)` takes an optional `more(kind, clock)` and merges its fields
  into the card's answers and the planner's (`plus`). Nothing else changed; polls, votes and locks untouched.
- `api/_settings.js`: `BAN_EXTRA` gains `doodle` (no drawing, judging or reporting) and `bracket` (no voting). Like Polls,
  never part of "Every game".
- `extra.js` (new, loaded on Home after poll.js): the tab bodies (editor, pairs, podium, gallery sheet, bracket).
- `poll.js`: `tabsHtml`, `xAttach`, `setTab`, `xOf` (the switch; the tab chosen is kept in sessionStorage `msc.xtab` for that
  browser tab only, so a fresh visit, Monday's question and Friday's show are on the poll); the shows switch to the Poll tab
  before playing; `whenText` fills `#pxwhen`; the saved copy (`msc.pollsnap`) carries `extra`; `rememberHeight` skips the
  extra tab; `Poll.sheet` exported for the gallery. The old card a Monday show draws has no tabs (`notabs`).
- `poll.css`: the switch and both tabs at the end (tokens only), phone tweaks, reduced motion.
- `home.html`: one line, `<script src="extra.js?v=20261127o">` after poll.js. **Include extra.js in the version bump.**
- `games.js`: the planner (`renderPolls`) gets "This week's extra" under the question (own drafts `extraDrafts`/`extraErr`,
  same keys, same lock rule; Save sends `pollbatch` then `extrabatch`; the list shows "Extra: doodle, …" per week);
  "Reported drawings" above Suggestions (Keep / Remove / Ban…, Ban opens Bans with Doodle picked, merged with what they
  have, `banForm.merge`); `paintDoodle` (a small renderer for those thumbnails); the Bans note mentions Doodle and Bracket.
- `SETUP.md`: the section above.
- `.preview/extra-mock.mjs` (new) and three small hooks in `.preview/mock.mjs`. `/mock/extra?kind=doodle|bracket|none&phase=
  draw|vote|reveal&limit=180&mine=1&day=0..5&size=8|16&banned=1&staff=1&reset=1`. **Defaults to `none`** so other Home
  screenshots look as before.

### The doodle
- Times (Sydney, `api/_extra.js`): draw Mon 09:30 → Wed 15:15 (`DRAW_ENDS`); judge pairs → Fri 12:00 (`REVEAL_AT`, the
  poll's results time); top three named Fri 12:00 → Mon 09:30. Votes stop a minute before noon (`STOP_AHEAD`), so no late
  vote lands after the podium is out and every server agrees.
- Per year, like student polls (`scope` = the year, or `senior:11` for a group's own prompt). Audiences as the poll's
  (`pickFor`). No year (not staff) → "This one is for students."
- Strokes, not pictures: `{ v:1, s:[[colour, width, x0, y0, dx, dy, …]] }` on a 400 × 300 grid, whole numbers, colour and
  width as indexes (Sketch's 12 colours; 1 = paper white = the rubber). The server rebuilds and checks it (`cleanStrokes`:
  ranges, ints, 1500 strokes / 14000 points / 40 KB, not rubber only); the page thins long strokes if it's over 40 KB.
  Typical drawing ~1-6 KB. The draft is kept on the device (`msc.doodledraft`, not synced) so a reload doesn't lose it.
- One drawing each a week, redrawn until voting opens. Others' drawings aren't shown during drawing (nobody can copy).
- Time limit per week (seconds; the form takes minutes, "3 minutes" button, 0 = as long as they like, max 30). **Kept by
  the page only**: the server doesn't time anyone. At 0 it sends what's there; nothing drawn → back to Start.
- Judging: `PAIRS` (6) pairs a request, least-judged first, never your own, each with an HMAC token (signed with
  `EXTRA_SECRET` or the service-role key; bound to the voter, 3 h, single use per warm instance). The page sends the six
  votes in one request, which brings the next six. `VOTE_MAX` 120 a week each. Skip and Report on every pair.
- Anonymity as the poll: `doodle_voter` (who, how many), `doodle.wins/games` (counts, no names); `doodle_count` then
  `doodle_bump`, separate statements; a failed bump gives the count back; the choices are never logged.
- Ranking: (wins + 1) / (games + 2), more wins first on a tie; a podium spot needs `MIN_GAMES` (2). Everyone else is never
  named; you're told your own place ("Yours came 17th of 41. Only you can see that.").
- Reports: anyone who can see it; hidden at once (`held`); the artist sees "Someone reported it…". Moderators: Keep (→ ok,
  `cleared`, more reports don't hide it) / Remove (→ `removed`, never deleted; the artist sees "A moderator took your
  drawing down", and can't redraw that week). Moderators see the artist's name; **who reported is stored (one each, flood
  brake) but shown to nobody**, only the count. 6 reports an hour each.

### The bracket
- 8 or 16 entries, seeded in listed order (1 v 2, 3 v 4…). Matches a school day (`SCHEDULE`): 8 → 2, 2, 1, 1, 1;
  16 → 4, 4, 4, 2, 1. Each day closes at 15:15 (`RESULTS_AT`); the next day's open then (Monday's at 09:30), so there's
  always one open in the evening. Ties go to the higher seed. Open matches' counts are never sent.
- One tap; `bracket_voter` (week, email, match) stops a second vote, `bracket_tally` counts. The device remembers your pick
  (`bracket.mine.<week>.<aud>`, not synced). "See the bracket" opens the tree in the card.

### CPU
- Home: no new request (the summary rides on `?withpoll=1`; one small read cached a minute per instance; nothing per
  person). Measured in the preview: on load `withpoll` + `notices` as before; opening the tab: one `?extra=doodle`;
  closing and reopening: none (sessionStorage, 5 minutes, or until a phase/match changes). Judging: one request per six
  pairs. Table check (`hasExtras`): six HEAD reads once per ten minutes per instance.

### Tested
- Server: the real `api/forum.js` + `_poll.js` + `_extra.js` on a stand-in database at made-up Sydney times
  (scratchpad `agentA/xtest/`, `node --import ./register.mjs test.mjs`, 80+ checks, all pass): tables missing → Home as
  before and saving refused; planner rules (past week, this week once only, locked, removal locked, 8/16 entries,
  duplicates, students refused); draw validation (off-grid, non-integers, junk, rubber only, too big, extra fields
  dropped), redraw, staff/no-year refused; pairs never your own, only your year, no emails sent; votes counted, token
  replay / another voter's token / forged pair / winner not in pair all ignored; failed count rolled back; the 120 cap;
  gallery order stable and anonymous; reports hide, not your own, not another year's, moderator view (name, count, no
  reporter), keep/remove, report after keep; bans (card and tab say so, refused); 11:59:30 Friday closed; podium,
  own place, gallery names only on the top three, nobody named without judgements; bracket days, double vote, later match,
  a minute before results, results and ties, champion; plans for 8 and 16; `weekAt` on four weeks incl. both DST changes.
- Page: headless Chrome against the mock (`agentA/audit.mjs`, port 9411): drawing with synthetic pointer events (mouse and
  touch), undo/clear/undo, rubber, colours, sizes, send; the time limit; pairs, skip, a batch sent; gallery sheet; podium;
  bracket vote and tree (8 and 16, done); minimised on the extra tab; Friday's show switches to the poll; the tab kept
  within a browser tab; the planner (set, save via extrabatch, list lines), reported drawings, Ban hand-off. Looks: Plain,
  Glass dark, Synthwave, XP, Vaporwave, Terminal, Aero (tablet); 390 px phone, 768 tablet, 1366×700 laptop, 1400 desktop.

### Not verified
- **The SQL has not been run against a real Postgres** (none here); checked by eye. If anything errors, it's most likely
  `doodle_bump`'s `union all` of two `unnest`s (fine in PG 15).
- No real Supabase, school login or deployed function was used. Real phones' touch drawing (only synthetic events).
- The `pagehide` flush (votes waiting when the page closes, `fetch` keepalive) is untested.
- The ten-minute table check means up to ten minutes after the SQL before anything shows.

### Seen in passing (not mine)
- Synthwave on the preview logged `ReferenceError: view is not defined` at `fx/synth.js:2364` (`bakeIt`) during one run
  (agent B's work in progress; the finished synth.js defines `view()` and Synthwave's pages load with no errors).
- Restarting the mock collided with someone else's restart (EADDRINUSE); the server that's running has my module.

## 8.229 Synthwave's still-to-live swap, Notebook's page turn, the XP taskbar

- The owner (5 December): Synthwave's scene "awkwardly rescales as the still is replaced by the actual image"; Notebook should
  turn "like an actual physical piece of paper lifting up with the previous page on it", then, after a first version that
  rolled up from the corner: "bend like a book page, not roll. Who on earth rolls up the page to turn it over"; XP's taskbar
  should show which windows are open and which minimised, "find the actual equivalent".

Copies of the files as they were before these changes: agentB/orig-synth/ (synth.js, synth.css, paper.css, fx.js, theme.js, xp.css, xp.js and the 11 old stills).
Line endings: every edited file is LF, as the repo stores it (`git ls-files --eol`: i/lf w/lf). An earlier note here said CRLF; that was a misreading by grep.

### 1. Synthwave: the still and the live scene now line up

### Why it rescaled
- The 16:9 and tall stills were laid in with `cover`, but the live camera changed its framing with the window's shape: on the ultrawide the live street was about 1.56x the still, desktops were 10-15% off, and on laptops (21:10) the street's camera had its own pitch, 28-39 px away from the still.
- The fixed background box left out the scrollbar (and iOS does not fix backgrounds), so it was not the canvas's box.
- The vignette and the side fade were placed on the screen, not on the picture, so they moved at the swap.
- The live clock started at 0 and the still was rendered at 40 s, so the sun's bands, the sun's rise and the lamps' chase changed at the swap.
- Between two Synthwave pages the scene was cut, and the screen went dark for a frame while the still was decoded.
- DPR and the quality step-down do not change the framing (the camera now uses the CSS box's shape). They were not causes.

### What changed (the stills are the framings)
- fx/synth.js: `FRAMES` (per kind: aspect buckets, each with a still suffix, its size and its position, written as `p% + a*vw + b*vh`) and `ANCHORS` (the window shape each still is rendered at) are shared with synth.css. `frRule` picks the bucket the same way the CSS media queries do. `frLay` lays the still in the window the way the CSS does.
- The live camera is the still's camera at the still's shape. `camera.setViewOffset(full still frame, crop)` makes the window an exact crop of the still's frustum. All the old `setViewOffset` calls (bake jitter, TAA, overlay, mirror) go through `view(jx, jy)`, which adds jitter to that crop.
- Street: `look.cam` now has two framings, the normal one (fovFor) and WIDE. The laptop and phone special cases (LAP, LAP_Y, PHONE) are gone. A laptop at 21:10 to 49:20 now sees a crop of the wide still (`-l`, anchored at 3.6). The phone framing's yaw is 0.3 degrees different from before.
- Street car: where the car sits is taken from the still's own placement (STREET_REP: the window each still was framed for), mapped into this window. Live uses that placement when it still clears the page column and the tail, and otherwise its own rule. At sizes other than the representative ones this can still differ slightly (see Unverified).
- The side fade (uSide/uSideM) and the vignette are worked out in the still's space. The still has the vignette as a multiply layer in CSS (`--sy-vig`), and the live vignette (uVig) is 0 while a still is being rendered.
- Time: `T_STILL = 40`, and the live clock starts at 40 s, so the sun's bands, the sun's rise (`(t - T_STILL) * SUN_RISE`) and the chase (starting in its all-lit hold) match the still on the first frame.
- The swap waits for 2 drawn frames (drive) or 8 (other scenes), then a rAF, then adds `synth-live`. It is the existing crossfade, and only the opacity changes.
- skins/synth.css: rewrote the still block. `body::before` is now fixed at `100vw x 100lvh` (the canvas's box) with `background: var(--sy-vig), var(--sy-still) px py / size`. The media query buckets match FRAMES, there are per-scene stills for each bucket, and zen/hkmahjong are hidden as before. New: `html.sy-vt::view-transition-old/new(root)` set to 0.36 s ease.
- fx.js (small Edit): pagereveal has `if (skin() === 'synth' && on()) { root.classList.add('sy-vt'); ... }`. The previous page's scene dissolves into this page's still instead of cutting through a dark frame.
- theme.js (one line): vtOptIn now includes `'paper'` and `'synth'` (when Animation is on).
- images/synth/: regenerated the 11 night stills and added 19 new ones (30 in total, about 1.86 MB, up from 0.54 MB). A visitor loads only one per page, the one for their window. The 19 new files are untracked: add them when committing.
  New: bay/pyramid/shore-b/drive `-t -s -m -u` (drive has `-p` and `''` regenerated too), plus street `-t -l -u`.
- tools/synth/stills.mjs: new size tables (SIZES, STREET), sets `synth.anchor` and adds the `--suf` and `--gpu` options. tools/synth/README.md: rewrote the stills section.

### How it was tested
- Still vs first live frame, aligned with OpenCV ECC, at about 50 page/size combinations: home (street), index (bay), games (drive), calendar (pyramid) and notes (shore). Sizes: 3440x1440, 3440x1335, 3440x1235, 5120x1440, 2560x1300, 2560x1080, 1920x950, 1720x1335, 1536x864@1.25, 1536x730@1.25, 1440x790, 1366x650, 1280x800, 1280x600, 1180x746@2, 1024x700, 820x1106@2, 768x950, 390x760@3 and 390x664@3. Results are in agentB/after2-cmp.txt.
  - Home, index and notes: scale within 0.1-0.8%, shift within about 5 px.
  - Games (moving road and terrain) and calendar (rotating pyramid) show larger ECC numbers because the scene moves. The sun, planet, road, car and horizon line up within a few px (look at the sheets).
- Contact sheets (still | live | 50/50 | diff x3):
  - agentB/syn-before/sheets/*.jpg (before)
  - agentB/syn-after2/sheets/*.jpg (after)
- agentB/strip-home-3440x1235.jpg: the swap on the ultrawide, frame by frame.
- agentB/strip-synth-nav.jpg, cf-vt.jpg, cf-cache.jpg, cf-snap.jpg: Synthwave page to page (the VT dissolve, a cold cache, and no dark frame).
- Animation off: the still alone is correctly laid at 1920, 1536@1.25, 390 and 3440. Light mode and zen were also checked. Shots are in agentB/misc/.

### 2. Notebook: the page turns over like a book page

The first version (a sheet rolling up from the bottom-right corner, `ppCurl`, `pp-roll`) was rejected by the owner: "I meant for it to actually bend like a book page, not roll". It has been replaced. The roll code, its layer and its CSS are gone.

### What it does
- **Hinge (spine): the left edge.** The timetable keeps its red margin on the left, and a right-hand page turns leftwards over its spine as you read on. So the page you leave is hinged at the left edge of the window.
- **Motion, 720 ms:**
  - The free (right) edge lifts first and the sheet bends in one wide circular arc. The bend reaches 60 degrees between spine and edge by 35% of the time.
  - The sheet swings up towards the spine as the angle at the spine grows (95 x t^1.6 degrees). Its silhouette sweeps from the right edge to the spine fairly evenly and is gone at about 90% of the time.
  - Past upright the bend eases off. That part happens off screen, because the spine is the screen's left edge.
  - The motion is baked into 37 keyframes (linear between them). There is no bounce, and it sweeps across once.
- **The back:** near the crest, as the sheet passes upright, the plain back of the paper shows (a solid `--pp-back`, a shade darker than the page, with the paper grain). It appears from about 55% to 85% of the time, up to about 15% of the width.
- **Shading:**
  - Light comes from above, a little from the right. The front darkens as it turns away from the light (brightness down to 0.84), and the back is lit.
  - There is a soft highlight around the crest (+0.07 where the surface passes about 95 degrees).
  - A soft shadow (`pp-shade`, a left-to-right gradient on the new page) reaches a little past the sheet's silhouette. It shortens towards the spine as the sheet comes over, and fades out over the last 28%.
- **Camera:** perspective of 4 x the window width from the window's centre, so the lifted sheet grows by at most about 1.3x.

### How the bend is made
A view transition's picture of a page is one flat image and can't be sliced or warped. So:
- **ppStrips** runs as the page is left, in the old document. It copies the page (`body.cloneNode`) into n upright strips side by side: `n = clamp(round(W/160), 6, 12)`, which is 12 at 1920 and 6 on a phone.
  - Each strip is a fixed window onto its own copy, laid out exactly as the page was: the same width, the page's background fixed to the window, a box standing in for the initial containing block (scrolled as the page was) and one for the viewport (fixed elements).
  - Each strip has its own `view-transition-name` (`pp-s0` ... `pp-s11`, class `pp-s`), so each is its own picture.
- **Fix-ups to the copy:**
  - Scripts, styles and links are dropped (the page's own styles still apply).
  - Iframes, video, audio, object and embed become empty boxes of their size, so nothing loads again.
  - Inner scroll positions and canvas pixels are copied back.
  - CSS animations in the copy are shown as they ended (`animation-delay:-60s; paused`).
- **ppTurn and ppRun** run on the new page (pagereveal). They animate each strip's group with a 3D transform: one perspective around the window centre, positioned at the end of the previous strip and turned a little further than it, plus a brightness filter. Past upright, each strip's picture is hidden so the group's back colour shows.
  - Each strip after the first reaches f px back over the previous strip (f = min(18, 0.15w)) and fades in across that edge (a mask on the group). This makes the shading and the creases blend instead of stepping.
  - At 40 px the two copies parted and letters showed double, so f was reduced.
- **When the copies are made:** at the click (`TR.paper.out`, right after the navigation starts, so the work overlaps the wait for the next page), hidden (`opacity:0`).
  - pageswap shows them just before the browser takes its pictures.
  - A page left another way (a script setting `location.href`) makes them at pageswap.
  - If the change never happens, they are removed after 6 s. They are also removed on pageshow (back from the cache).
- **Cost** (copy plus layout, measured in Chromium on this PC):
  - 1920x950 at full speed: about 20 to 55 ms with 14 strips, so about 15 to 45 ms with 12.
  - 4x CPU throttle: about 150 to 400 ms with 14 strips.
  - 390x760 at 4x: about 90 to 250 ms with 6 strips.
  - The work mostly hides behind the network wait, but on a slow machine with a fast response it delays the change by about that much.
  - Pages with more than 6000 elements are not copied; they get the cross-fade.

### Kept as before
- **Animation off:** the page changes at once (theme.js doesn't opt in to view transitions).
  - theme.js `fxOn()` is false with the site's own Reduce motion setting (`tt.motion` = reduced), and by default when the system asks for reduced motion. So in practice both of those also change the page at once.
- **The system's reduce motion with Animation switched on by hand:** no strips, the browser's 0.2 s cross-fade (`pp-vt-calm`).
  - The brief asked for a 0.2 s cross-fade under reduced motion. It only appears in this case, because theme.js turns Animation off first. That was already so before this change. Making Reduce motion cross-fade instead of cut would be a theme.js change for every look, so I left it.
- **Going back or forward** (traverse) or a reload: no strips, the cross-fade.
- **No cross-document view transitions** (Firefox, Safari before 18.2, Chrome before 126): the old `.pp-sheet` transition, which is unchanged.

### Known small things
- The copies don't carry `:hover`/`:focus`. So the card you clicked loses its hover lift the moment the turn starts (one frame, then it turns over flat). Not fixed.
- Something in the middle of a CSS animation is shown settled in the copy (held 60 s in), which can differ slightly from the frame that was on screen. On the pages checked nothing jumped.

### Files
- fx.js: TR.paper.out calls `ppPrep()` after `done()`. The block after TR.paper is replaced: `PP_MS`, `ppCalm`, `ppStrips`, `ppKit`/`ppPrep`, a pageswap listener, `ppTurn`, `ppRun`. The pagereveal line now calls `ppTurn(vt)`. Edits were small and targeted; nothing outside these was touched.
- skins/paper.css: the header comment is updated. The old roll rules are replaced by `--pp-back` (light and dark), `.pp-strips`/`.pp-strip`/`.pp-cb`/`.pp-icb`, the pseudo-element rules (`group(*.pp-s)` with the back colour and the feather mask, `old(root)` hidden, the shade's z-order) and `.pp-shade` (light and dark).
- theme.js: only the comment on the vtOptIn line (ppCurl to ppTurn).

### Browser support
- **Where it runs:** Chrome and Edge 126+, Safari 18.2+. It needs cross-document view transitions, `view-transition-class`, pageswap/pagereveal, and WAAPI on view-transition pseudo-elements. theme.js turns them on only where `'CSSViewTransitionRule' in window`, the same test Y2K, Aero, Soft Club, Synthwave and Vectorheart use.
- **Safari before 26** has no Navigation API, so `e.activation` and `navigation.activation` are missing. Going back there gets the forward turn, not the cross-fade. Unverified.
- **Tested only in Chromium** (headless, GPU). Safari and real phones were not tested.

### How it was tested
- Frame grids and strips:
  - Slow-motion frame grid (x0.05, labelled in animation ms from the start): agentB/notebook-turn-slow-grid.jpg (1280x760, light, home to games).
  - Normal-speed strip, every 65 ms from the start of the change: agentB/notebook-turn-strip.jpg (rows: 1280x760 light home to games, 1920x950 dark timetable to games, 3440x1440 light calendar to notes).
  - Phone strip, normal speed: agentB/notebook-turn-phone-strip.jpg (390x760 at 3x; light home to calendar, dark games to home).
  - Single frames: agentB/turn3-pair.jpg (mid-turn at full size, 1280), agentB/turn-dark-300.jpg (the timetable bending, 1920 dark), agentB/turn-uw-260.jpg (ultrawide).
- No jump at the start: the first frames of the transition match the page as it was, including a page scrolled 420 px (agentB/turn/checks-grid.jpg).
- Other checks, home to games at 1280x760 unless noted (class on html while the transition runs):
  - agentB/turn/checks.mjs: a page scrolled 420 px turns (`pp-vt`); a page left by `location.href` turns (`pp-vt`).
  - agentB/turn/checks3.mjs (each case in a fresh tab; output in turn/checks3.out):
    - normal: `pp-vt`
    - system reduced motion: no view transition (instant)
    - system reduced motion plus Animation on: `pp-vt-calm`
    - site Reduce motion: instant
    - Animation off: instant
    - back: `pp-vt-calm`
  - agentB/turn/cancel.mjs: the next page answers 204, so the browser stays. The 8 hidden copies are there while waiting (opacity 0) and gone after 6 s, and the page is untouched (turn/cancel-after.png).
  - agentB/turn/regress.mjs (output in turn/regress.out): with fx.js as it now stands, including the Vectorheart agent's `TR.vector`, the page changes from home to games with no console errors in Y2K, Aero, Soft Club, Synthwave, Vectorheart, Vaporwave, Plain, Glass and Notebook. XP opens Games as a window on its desktop, as designed.
- Cost: agentB/turn/cost.mjs and exp.mjs.
- Earlier strips of the rejected roll remain for comparison: agentB/pp4d-grid.jpg, agentB/strip-notebook.jpg.

### 3. Windows XP taskbar

### What real XP (Luna) does
- Every open window has a button, whether it is on screen or minimised.
- The active window's button is pressed in (darker, sunk).
- Every other button, minimised or not, is raised. XP had **no marker for a minimised window**.
- Clicking the active button minimises its window. Clicking any other button restores it and brings it to the front.
- Clicking the desktop takes the focus away, so no button is pressed.
- When the taskbar is crowded, XP groups similar buttons. A button flashes orange when its window wants attention.

### What changed
xp.js already did all of the above except the desktop click, so I added no Win11-style dot.
- skins/xp.js: added a pointerdown on the desktop (the wallpaper, body, `.wrap.hub` or `.qtiles` icons) that calls `S.front(null)`. The focused window loses its lit title bar and its button pops out, as on XP.
- skins/xp.css: `#xptb .xptask:active` presses the button in while the mouse is held down, as XP's buttons did.
- Not added: grouping (only XP's crowded case) and orange flashing (the site has no "wants attention" event).

### How it was tested
agentB/xptest.mjs and xpshot.mjs, shots in agentB/strip-xp-taskbar.jpg (after) and agentB/xp-before/taskbar.png (before).

### Release
- The service worker serves images stale-while-revalidate, and the stills keep their old names with no ?v=. Any change to the
  stills needs a CACHE_VERSION bump, or a returning visitor gets the old still (the old framing) once and the swap jumps again.

### Unverified
- Safari: neither the Notebook page turn nor Synthwave's VT dissolve and stills were tested. Real iOS was not tested either (lvh vs the media query's aspect while the URL bar moves).
- Real mobile browsers with the URL bar showing or hidden. The still box is 100lvh, the canvas the same; the bucket follows the media query's viewport.
- Tablets in between buckets were checked only at 768x950, 820x1106 and 1180x746.
- The street car at window sizes far from STREET_REP. The live car may sit a little away from the still's car where the still's spot would cross the page column (it then fades between the two spots during the crossfade).
- The street at 21:10-49:20 (laptops) is now a crop of the wide framing, not the old laptop camera. The owner should look at it on their laptop and confirm it still reads well.
- The timetable page's `.gate` uses `--bg-img` unscaled, as it did before. Not reworked.
- Notebook page turn on Safari 18.2+: needs `view-transition-class` and WAAPI on view-transition pseudo-elements; untested. Safari before 26 has no Navigation API, so going back there may get the forward turn instead of the cross-fade.
- Notebook page turn on real phones and slow machines: the copies cost about 90 to 250 ms at 4x CPU throttle on a phone-sized page in Chromium; on a slow phone with a fast response that delays the change by about that much. Not measured on a real device.
- Notebook page turn on pages with heavy canvases or many elements: canvases are copied by drawImage (WebGL canvases may copy blank); pages over 6000 elements cross-fade instead. Only home, games, calendar, notes and the timetable were checked.

## 8.230 Vectorheart (new theme, moderators only)

The owner, in order: "add a vectorheart theme. Striking 45 and or 60 degree diagonal lines, futuristic fonts, flat high
contrast colours"; then "make sure the vectorheart theme really gets the density and volume of the aesthetic"; then fill the
margins on ultrawides; then, after the first build: "I can't say I'm completely satisfied with the 3D look ... looks like some
weird attempt at a low poly city with all the cuboids" (new refs: five flyers with bundles of thick 45/60 degree bars, a
shard collage with barcodes and huge numerals, a vector machine poster read as flat); and "arrows and chevrons are a big
motif". So the theme is now **flat**: no extruded blocks, no shaded sides anywhere.

**Research (what the style is made of):** CARI files Vectorheart (late 1990s to mid 2000s) under Y2K speed: 2D vector forms,
high-contrast type out of Swiss modernism, utilitarian industrial design; The Designers Republic and Bionic Systems.
Neo-Vectorheart (2010s) is the 45-degree angles and punchy colour. Eye's 1995 piece on TDR: parallel "go-faster" bands and
arrows, dense symbol systems on a hidden grid. The owner's flyers: bundles of capsule or square-cut bars, outline copies and
thin rules alongside, rings and circles, halftone and hatching, hex grids, equaliser rows, tiny text blocks, rounded blocky
wordmarks, chevrons and arrows everywhere.

**What it is**
- `skins/vector.css` (id `vector`, `mod:true`, light and dark). Fonts: Tektur (headings, labels, figures; corners cut at 45
  degrees) and Bai Jamjuree (body), Google Fonts / OFL (PHOTO-LOG.md). Day: warm paper, signal red, ink, a grey. Night: navy,
  orange, cream. No motion anywhere (no fx.js entry: page changes are instant).
- **The margins** (`images/vh/<page>-<l|r|s>-<light|dark>.svg`, 48 files, ~740 KB in all; a page loads two): each side is a
  2000 x 2000 flat composition drawn at the window's height for 1000 units (capped at 1300 px, so tall windows don't blow it
  up), anchored to the window's edge and foot, cut 9 px short of the column. Lanes of bar bundles cross the whole frame at the
  page's angle (some bars jog sideways like circuit traces), with outline echoes, thin rules, halftone/hatched/grey fields,
  rules at the other angle with arrow tips, rows of circles, arrows riding bars, chevron runs (a few huge, outlined or solid).
  Per page: a big outlined rounded wordmark on one side (HOME, TIMETABLE, GAMES, CALENDAR, REVISION, FREE, LIBRARY, THEMES)
  and the page's number huge and solid (01..08, red on a flat ink offset) on the other, plus a target, a hex grid, an
  equaliser, a checker or a huge chevron stack; label plates (barcode + seven-segment serial) on top. The wordmark and number
  are kept within ~700 units of the edge (500 on the timetable) so a 2560x1080 window shows them whole; a laptop sees the
  outer slice, a 5120 window nearly all of it. Below 1180 px the composition lies down as a 34 px strip across the top. The
  timetable's column is 1400 px, so its pictures show only from 1640 px.
- **The chrome**: panels are flat sheets cut at one corner, each with a thin outline echo offset below-right (a box-shadow
  pair: `7px 7px 0 -2px var(--bg), 7px 7px 0 0 var(--vh-echo)`); the page head has an ink label strip ("unit 01 > home >
  katakana > 45 deg > msc/un-26", `--vh-code` per page) opening with red chevrons and ending in a barcode; the site's name has
  a red block with chevrons cut out; section headings are numbered (CSS counter vhsec), an ink tab cut at 60 degrees with five
  red chevrons; Home's tiles, game/subject/Today/leaderboard/Theme finder cards are echoed sheets with a tiny 01, 02... that
  becomes a run of chevrons under the pointer (sheet to ink, echo to red). Buttons with words become a solid tag pointed like
  an arrow under the pointer. Now is a red block, Next ink, with chevrons in the label; the week switch has two runs of chevrons
  pointing in from each side; Home's foot rule and the poll's end in an arrowhead. Dialogs and the finder's preview sit on a
  flat red offset block; the class that's on sits on a flat ink offset.
- `tools/vector/gen.mjs` draws the margin pictures and rewrites the block between `⟪vh-ground⟫` and `⟪/vh-ground⟫` in
  vector.css (`node tools/vector/gen.mjs`; `preview` writes a contact sheet). Page parameters are in `PG`. Bump `V` (now 3)
  when the pictures change. `tools/` is in .vercelignore.
- Registered: theme.js `SKINS` (after Deconstructivism) and `THUMBS.vector` (redrawn flat: echoed head with its strip, a
  numbered tab with chevrons, three echoed tiles, capsule bars and a ring in the margins); themes.html `GROUPS` Millennium (8.232),
  `ADDED` 2026-12-05, `ABOUT.vector` left empty for the owner.

**Checked** (headless Chrome via the harness, one tab): every main page light and dark at 1440x900 (+ Notes, Settings, the
forum at full height); phone 390x844 (Home, timetable); Home at the ten sizes (390x760 to 3440x1235); Home, timetable and Games
at 2560x1080, 3440x1440, 3440x1235 and 5120x1440, light and dark; tall windows 1440x2560 and 1080x1920; hover on tiles and
buttons; the Theme finder card (shown for moderators, absent without). Legibility method (22 captures, 1044
texts): nothing theme-made below the bar. Remaining flags are not the theme's: calendar other-month days (faded on purpose),
the green event chip (shared event colours, 3.44:1), Resources' decorative arrow, and the room chip cut off at the foot of the
shortest (35 min) lessons, which the base layout clips the same way.

**Page transition** (owner: "slide upwards at 45 degrees along the vector lines")
- The page column slides along its margins' bars and the margins stay where they are. Each page's light ground rule carries
  `--vh-ux/--vh-uy`, a unit vector pointing up the left side's bars. gen.mjs writes it from `PG[page].ang`. The old page
  leaves along its own direction and the new page arrives along its own, from the opposite side. Home, Games, Notes, Themes
  and Mahjong go up and to the right (45). Calendar and Resources go up and to the left (45). Timetable and Free go up and to
  the left (60). Revision goes up and to the right (60).
- Chromium uses the cross-document view transition. theme.js `vtOptIn` now includes `vector` when fx is on. The fx.js
  `pageswap` listener names the old `.wrap` `vh-out` and keeps its direction in sessionStorage (`msc.vhout`); `vhReveal`
  names the new `.wrap` `vh-in` and animates the pseudo-elements. The old page moves 0.2 of the window diagonal over 220 ms
  (ease-in) and fades over 150 ms. The new page comes from 0.3 of the diagonal back, 100 ms later, over 360 ms with a strong
  ease-out (cubic-bezier(.16,1,.3,1)) and no overshoot. It fades in over 180 ms. The whole change is about 470 ms. The root
  (the margins) just crossfades, with `html.vh-vt` giving it 0.42 s.
- Without view transitions, `TR.vector` uses classes in vector.css (`.fx-out .wrap` slides up and fades; `.fx-enter .wrap`
  `vhin` slides in). There is a blank moment while the browser loads the next page, as other themes have. `overflow-x:clip` on
  html and body during the change, so nothing spills sideways.
- Reduced motion (site setting, or the system setting with fx forced on) gives a plain crossfade; Animation off gives
  instant (fx off). No accent added: the slide alone read as enough.
- Phones: a cross-document view transition is dropped if the viewport size changes as the new page arrives. Games was laying
  out 396 px wide in a 390 px window (a long leaderboard name in `.lbbr .v`), which killed the slide after 86 ms. vector.css
  now lets `.lbbr .v` shrink with an ellipsis, so Games stays 390. **Base site, not fixed**: Plain's Games page is 391 px wide
  at 390, a 1 px overflow that will cancel phone view transitions for every theme that uses them (Y2K, Aero, Soft Club,
  Paper, Synth, XP). Worth a shared fix.
- Filmed with the harness: film.mjs (CDP `Animation.setPlaybackRate` .2 plus screencast, and a check for sideways overflow)
  and filmgrid.py (frames over the change, labelled in real ms). Grids are in `shots-a/film-*-grid.jpg`.

**Not done / open**
- A greyscale halftone photo layer (industrial, Commons) was offered as optional; **held**: downloading needs the owner's
  OK. Candidates (not downloaded): `File:High voltage pylon from below.jpg` (Balise42, CC BY-SA 4.0, 6126x4258, 8.2 MB);
  `File:Pylon, power line Fortepan 78385.jpg` (Fortepan / Berkó Pál, CC BY-SA 3.0, 5529x3540, 14.3 MB);
  `File:2008-07-28 Mast radiator.jpg` (Ildar Sagdejev, CC BY-SA 4.0, 2553x3830, 2.8 MB). If approved: log in PHOTO-LOG.md,
  credit in About, render to halftone dots offline, and layer it under one page's bars.
- Release = remove `mod:true` (and check as a non-moderator). The owner writes What's new and ABOUT.
- Not checked: Safari / Firefox (`mask-composite` on the site mark falls back to a plain red block; the transition fallback
  was only simulated in Chrome by deleting `CSSViewTransitionRule`), real devices (all shots are headless Chrome at emulated
  sizes), every game in play (`.stage` is left alone).

## 8.231 Acid Graphics (new theme, moderators only)

The owner: "I feel like we need an acid graphics theme, should be tons online about it." Six references (torn photo
collage poster, lilac/acid-green field with chrome heart, chain, thorns and star, a dark grained album cover with liquid type,
violet line art, two liquid "acid" textures). Read as mood only: no text, logos, names or type copied.

**What it is** (`acid`, `mod:true`, light and dark, in the Post-modernism group; `skins/acid.css`, no script):
- One idea a page: a field (lilac with acid green dragged down through it in streaks, as a gradient pulled across a scanner;
  after dark the same nearly black) with grain over it, and one rendered chrome object in the right-hand margin:
  - Home: a puffy heart in black chrome, barbed wire wound round it;
  - Games, Mahjong, TAS: a heavy chain hanging in a deep sag from above the top edge, running off the right edge;
  - Calendar, Free periods, Themes: a four-point star;
  - Revision, Notes, Resources, Finder: a thorny vine in a loop;
  - Timetable: no object; the whole ground is liquid (poured bands: lilac, violet, acid green by day; violet, green and
    orange on black after dark). Lessons are solid there.
- In the left-hand margin (windows 1200 px and wider) the page's name, poured: Anybody at its widest, bent so letters swell
  and shrink, riding a slow wave, with drips running off their feet; on end, in a shade of the field's own colour.
- The page (round 1; replaced by round 2 below): paper sheets (ink after dark), 3 px corners, a hairline edge, a little grain; titles in Anybody 150% width 800,
  capitals; labels in Anybody 62% width; body Anybody 100%. Buttons are pills; acid green marks the chosen and the primary
  (and today's day and the current lesson); the site's name is a green sticker; section names follow a small four-point star.
  Now and Next is a strip of ink by day, lilac after dark. Pages that are one piece (calendar, free, finder, resources, notes,
  mahjong) are one sheet.
- Page change: `TR.acid = fade(110, 300)` in fx.js (only the page fades). The motion came after, in 8.233.

**How the pictures were made** (all in `images/acid/`, about 1.1 MB in the repo; a page loads about 75 to 230 KB of them):
- `tools/acid/render.py`: a headless Blender 4.2 (`blender -b --factory-startup -P ...`; a separate process, never the owner's
  Blender or its add-on on 9876, and it saves no settings). The shapes are built in code: the heart from metaballs (two
  tapering arms of a V and a column down the middle, one smooth surface), the wire wound on it by ray casts against its
  surface, barbs as curved cones; chain links as tubes swept round a stadium, hung on a catenary, each other one turned a
  quarter; the star as a surface over a four-pointed outline, ridged along its arms; the vine as a tapering tube with rose
  thorns. Lit by Poly Haven's Studio Small 03 (CC0; logged in PHOTO-LOG, listed in About's 3D credits) and four area
  lights (white key, lilac and acid-green soft boxes, a rim), rendered in Cycles (OptiX, 1600 px, 400 samples, denoised),
  transparent background.
- `tools/acid/pack.py`: crops each render to its alpha, resizes premultiplied (no fringe), adds a little grain, writes WebP
  with alpha; generates the fields (one per object, its green pooled where the object sits), the liquid (a height field
  domain-warped three times, cut into 26 bands, lit), the grain tile, and the warped names.
- `tools/acid/words.mjs`: sets each page's name in Anybody in headless Chrome (fetched from Google Fonts as the site does; no
  font file kept); pack.py `words` bends them into `word-*.webp` (alpha masks; CSS colours them).

**Files touched:** new `skins/acid.css`, `tools/acid/{render.py,pack.py,words.mjs}`, `images/acid/*`. Small edits: theme.js
(SKINS entry, THUMBS drawing, FAV favicon), themes.html (GROUPS Post-modernism, ABOUT empty line for the owner, ADDED date),
fx.js (`TR.acid`), home.html (About 3D credit), PHOTO-LOG.md.

**Checked:**
- Every page (Home, Timetable, Games, Calendar, Revision, Resources, Themes, Free, Notes, Finder, Mahjong; TAS by eye) light
  and dark at 1440 wide; Home, Games, Revision and the Timetable at the ten window sizes (1280x600 to 3440x1235, 1024x700,
  768x950, 390x760); Settings, the Theme finder (the card in Post-modernism, the preview), the forum, the split header,
  the timetable's Full view, phones.
- Legibility (legib.mjs/legib.py, 1033 texts): 26 under the bar, all left alone on purpose: the calendar's days outside
  the month (faded; the site's own .42 is fainter), the site's green event chip (white on #2f9e44, every theme), the
  half-faded arrow on Resources' cards. Fixed: Mahjong's green gains a shade deeper on the lilac paper.
- The renders at 100%: no fringes or halos on lilac or black (premultiplied resize), no banding (a touch of grain).
- Image weight a page: Home ~130 KB (field 18, heart 84, name 14, grain 14), Games ~125, Calendar ~75, Revision ~100,
  the Timetable ~210 (liquid 190-205, grain 14; phones ~65). The liquid's crowded bands fade to their own average colour
  before they would alias, and the warped height is smoothed so no fold leaves a sharp corner in the lines.
- A non-moderator with Acid saved gets Plain (checked with the moderator answer blocked).

**Not done / to know:**
- Below 1200 px wide (small laptops, tablets, phones) the sheets cover the margins: the heart, star and vine are left out
  (they only showed as a cut edge), the chain still hangs into the top right corner, the names are hidden; the field and
  the timetable's liquid show as everywhere. The page's layout is left alone (as with Vaporwave); a strip of field above
  the first sheet on phones would show the object, if the owner wants that.
- Laptops (1280 to 1536): the object stands in the right margin cut by the screen's edge (about half to two thirds of it
  shows); from 1920 it is whole.
- Release = remove `mod:true`; the owner writes the What's new and the finder's ABOUT line.

### Round 2 (5 December): the interface in the flyer's language

The owner said: "the UI doesn't feel like a part of it, its like an acid graphix background with a generic UI slapped on top".
References 142 to 146 were used as mood only. Corners stay round, because cut and notched corners belong to Cyberpunk and
Vectorheart (the coordinator's note).

**One system** (`skins/acid.css`, targeted edits; the objects, field, words and page-fade blocks are not moved; the end of
the file is left for agent E's animation block):
- **Sheets.**
  - The paper is solid (#f6f4fe by day, #110f17 after dark) with soft-light grain.
  - Every sheet has a 1.5 px ink outline (lilac #a898de after dark). Corners are 14 px, or 20 px for the big ones.
  - The big sheets also have a thin echo outline 5 px outside the edge: poll card, forum, game stage, dialogs, one-piece
    pages.
  - Cards, tiles, lesson cards, forum posts, the finder's cards and leaderboard cards share the same edge.
- **The page head** is a sheet whose bottom edge drips: four paper drips outlined like the sheet, toward the right. On
  phones only the right-hand drips show.
  - The site name is a green sticker. A rule runs from it and ends in an arrowhead.
  - The sub line is set in narrow capitals.
- **Names are black label bars** (lilac with ink after dark) in narrow capitals, led by a four-point star.
  - On the poll card and the forum, the bar sits on the sheet's top edge.
  - In the game sections and the finder, the bar leads a rule that ends in an arrowhead.
  - The Settings dialog head and the forum vote window head are bars too.
- **Pills.**
  - Buttons, chips, tabs, the week label, the days and the footer are pills with a 1.5 px edge.
  - Acid green marks what's chosen, the primary action, today and the current lesson.
  - Inputs are rounded and turn acid when focused.
  - "More" links end in a small rule and arrowhead.
- **Poll.**
  - The card carries a barcode in its foot, like a ballot.
  - The results bars are outlined pills: the leader acid, the rest lilac.
- **Now and Next.**
  - A screen of ink (lilac after dark) with a wireframe floor running to the horizon, faded to the left.
  - The floor is fainter on phones.
- **Timetable.**
  - The current lesson has an acid ring inside an ink ring.
  - Breaks are slanted lilac stripes in a pill, with the label on a chip.
- **Calendar.** A ruled grid with a + where the lines cross. Today is acid.
- **Hover** (mouse only): a tile lifts 2 px and gains the echo outline. There is no hover movement with Animation off.

**Files:**
- New `tools/acid/shapes.py`. It writes the line drawings (drips, floor, barcode, arrowheads, +) into the
  `/* shapes:begin */ ... /* shapes:end */` block of acid.css; edit the script, not the block.
- theme.js: the Acid comment and the THUMBS drawing (rounded sheets, a rule with an arrowhead, drips).
- themes.html is untouched in this round.

**Checked:**
- Pages: Home, Timetable, Games, Calendar and the other pages, light and dark, at 1440 and 1920. Also phones (390), the 3440
  ultrawide, Settings and the Theme finder.
- Things that could be cut off:
  - the forum vote window hangs whole off the post's corner;
  - folded SHOW POST rows;
  - past-poll results;
  - the Next box;
  - focus rings (outline-offset 4 px);
  - NEW badges.
  None are clipped.
- Legibility (same method, 1680 texts at 1440, phones and 3440): 6 below the bar, down from 26 in round 1. None needs
  fixing:
  - the site's green event chip (every theme);
  - the deliberately half-faded arrow on Resources;
  - room text clipped at the foot of a short lesson (as before).
  The calendar phone day view's date after dark was 2.2:1; it is now acid with ink text (15.3:1).

**Not verified:** hover (the harness has no mouse); Safari and Firefox; DPR 1.25 to 1.5 with real scrollbars.

**Shots:** before/after sheets `r2-sheet-light.jpg` and `r2-sheet-dark.jpg`; single shots in `shots-a/r2-*.jpg`.

## 8.232 Small fixes that went out with them

- Games, leaderboard cards (`games.css` `.lbbr .v`): a long value (a TAS run's "N in N frames, N lines") was `flex:none`,
  so the card grew past a 390 px phone and the page was 401 px wide. A page wider than the window cancels the cross-document
  page transitions (Y2K, Aero, Soft Club, Notebook, Synthwave, XP, Vectorheart) on phones. The value now shrinks with an
  ellipsis (at most 70% of the row, the name keeping the rest). Checked: Games is 390 / 360 wide at 390 / 360 in Plain and
  Synthwave.
- Theme finder: 2000s tech was getting crowded (the owner, 5 December: "2000s tech needs to be split into two categories ...
  someone else is also working on even more 2000s themes"). `GROUPS` in themes.html: **2000s tech** keeps the glossy consumer
  look (Frutiger Aero, Skeuomorphism, Windows XP, Frutiger Eco); **Millennium** (new, after it) has the turn of the
  millennium's futurism (Y2K Futurism, Gen X Soft Club, DORFic, Vectorheart). The owner can rename it there. New themes go in
  whichever fits, or they land in More.

## 8.233 Acid Graphics in motion (version `20261127p`, `CACHE_VERSION` v147)

The owner (5 Dec): "acid graphix has a lots of potential for animation. The backgrounds can shimmer or swirl, the metal heart
can beat and bulge around the chains, the chains can swing, the thorns can twirl, the star can spin and bob."

**What moves** (Animation on only; `fx/acid.js`, loaded by fx.js like the other scenes: `SCENES.acid`):
- The field (and on the timetable the liquid) turns slowly on itself and a faint sheen goes over it, as a light would going
  round. WebGL on fx.js's canvas, from the stylesheet's own picture: the flow is the curl of four slow waves (periods 25 to
  50 s), so it swirls in place without bunching or thinning; reach at most 15 px on a 1080 px window (liquid 9.5), speed at
  most 3 px/s (liquid 1.9; Vaporwave's moon bobs at up to about 3.4). The sheen's light goes round once in about two minutes,
  0.7 as strong after dark. Drawn at about the picture's own fineness (1.5 Mpx; the liquid 2.1), 30 frames a second. The grain
  stays the stylesheet's, laid over the canvas.
- Home, the heart beats: lub-dub then a rest, every 1.45 s. Its cushion swells between the turns of the wire (2.8% of its size
  at most), the wire stays put and bites in; the swell is a shape key, pushed along the metaball field's own gradient (the mesh's
  normals sparkled), held still right by the wire and eased in away from it (render.py SWELL_HOLD, SWELL_RISE). 8 frames at even steps of the swell, blended.
  The swell moves the reflections: each bulge gets its own highlight for a moment, which is what makes it read as a bulge.
- Games, Mahjong, TAS, the chain swings about the line through the two points it hangs from (both out of frame): ±7°, one
  swing in 5.6 s, a sine, easing in over the first 7 s. 15 frames at even angles, blended. Phones too (the stylesheet shows the
  chain there).
- Calendar, Free periods, Themes, the star turns about its own long axis, a turn every 11 s, easing in over 4 s; it looks the
  same from behind, so half a turn loops: 90 frames 2° apart, blended. It bobs ±1.1% of its height every 7 s (on the canvas).
- Revision, Notes, Resources, Finder, the vine twirls, a turn every two minutes, anticlockwise. The vine never moves in the
  renders: the studio (HDRI and lights) turns the other way about the camera's axis through the middle of the loop, and the
  page turns each picture back by its angle and blends the two nearest (36 frames, 10° apart), so the reflections stay with
  the lights. Checked against a render of the vine itself turned 60° and 120°: same picture (colour difference 1%).
- Nothing follows the pointer, nothing flashes, nothing covers the page.

**How** (`tools/acid/render.py` moving scenes: `heart-beat`, `chain-swing`, `star-spin`, `thorns-twirl`; `tools/acid/anim.py` packs):
- Each moving scene is the still's own scene, so frame 0 is the still: anim.py writes `images/acid/<object>.webp` from frame 0
  (replacing pack.py's; pack.py's `objects` now says so) and `<object>-anim.bin`: "ACF1", a JSON header (canvas size, where the
  still lies on it and its pixel size, the kind and its settings, the twirl's centre and reach, each frame's bytes and box),
  then every frame as its own small WebP cut to its own outline. One fixed grain over the frames' canvas, so it doesn't crawl.
- Why this format: the page decides what shows each frame (pause, ease in, the takeover, the twirl's turn, the blend), decodes
  a frame only when it's near (createImageBitmap from a slice of the pack, resized on decode in small windows), and lets it go
  after (star keeps 12, vine 4). Animated WebP/AVIF can't be paused, timed or partly decoded; video with alpha isn't safe in
  Safari; an atlas would hold every frame decoded at once (the star's 90 would be 64 MB). Needs nothing new in the CSP
  (fetch is 'self'; images are blobs, already allowed). vercel.json unchanged.
- The page: two frames blended in premultiplied space (the first at 1 - f, the second added with 'lighter' at f): no thin or
  heavy edges halfway. The canvas sits on whole pixels with the picture drawn at the still's fraction inside, sized as Chrome
  paints `contain` (edges snapped).
- Taking over: each canvas waits hidden until it shows the stylesheet's own picture. The field's takes over once fx.js's fade
  has finished (before that the page would show through); the object's fades in over the still in .4 s and then the still
  steps aside (`html.ac-live`, `html.ac-objlive`). Measured with the clock held at 0: frame 0 against the still is within
  0.15 px on Home, Calendar, Revision and at 1366; on Games within about 1 px at the far edge (Chrome's snapping), under the fade.
- Animation off, Reduce motion, or the device asking for less motion: fx.js still loads fx/acid.js (as for every theme with a
  scene, 9 KB gzipped) but nothing starts: no pack, no WebGL context, the stills as before. Turning it off mid-page drops back
  to the stills; on again picks up (the GL context is kept for that: a canvas whose context was let go can't have another).
- A hidden tab: fx.js stops asking for frames and the clock here only runs while they come; the first frame back has dt 0
  (no jump). Zen and the HK mahjong page show nothing (their pseudo-elements are display:none) and nothing runs.
- Narrower than 1200 px the stylesheet leaves the heart, star and vine out: their packs aren't fetched, and a window that
  narrows drops them (and picks them up again when it widens). A window that grows re-decodes frames at the new size as they
  come round, the small ones serving till then.
- The tuning is in `MOVE` and `FLOW` at the top of fx/acid.js (periods, strengths, the beat's shape, the flow's reach and
  sheen): no re-render needed. The swing's angle (`SWING`) and the swell (`SWELL`) are render.py's: changing them is a re-render.

**Weight** (added per page, over the stills that were already there; stills replaced like for like):
- Home 318 KB (heart, 8 frames) + fx/acid.js 24 KB (9 KB gzipped). Games/Mahjong/TAS 631 KB (chain, 15). Calendar/Free/Themes
  1503 KB (star, 90; 120 frames was 2 MB). Revision/Notes/Resources/Finder 1092 KB (vine, 36). Timetable only the script.
  Phones: only the chain pack (Games family); Home, Revision and the timetable load the script only.
- Decoded, the object's frames held at once at 1920: heart 10.8 MB (all 8), chain 20.6 MB (all 15), star 12.2 MB (12 of 90),
  vine 5.5 MB (4 of 36); at 1366 2.9 / 3.1 / 1.5 MB; the chain on a phone 1.9 MB. Besides: the field's texture 5.5 MB (liquid
  7.9), fx.js's canvas about 6 MB at 1.5 Mpx, the object's canvas about 1.2 MB. Heaviest page (Games) about 34 MB.

**Cost** (Chrome headless on the owner's machine, real GPU through ANGLE/D3D11, 10 s of steady running, fx.js's own loop):
- 0.4 to 0.6 ms of main thread per drawn frame (11 to 20 ms a second) at 1920 × 1080 and 3440 × 1440 alike (the field's canvas
  is capped, the object's doesn't grow past its box); the scene's frame() itself 0.02 to 0.13 ms (max 1.1 ms). Animation off: 0.
  Decoding keeps up: every frame drew both its frames (star and vine at 1920 and 1366). GPU time wasn't profiled: one texture
  read a pixel for the flow, six more for the sheen, at most 2.1 Mpx.

**Checked**: Home, Games, Calendar, Revision, Timetable light and dark at 1920 × 1080 and 3440 × 1440; Home, Calendar, Revision
at 1366 × 768; Home, Games, Revision, Timetable at 390 × 844 (the chain only, no other pack fetched); Mahjong, TAS, Free,
Themes, Notes, Resources, Finder; Animation off, prefers-reduced-motion and the site's Reduce motion (stills, no pack, no GL);
a hidden tab (no frames while hidden, dt 0 after); zen, look changes (the field reloads its picture), off then on, a narrowing
and widening window; no page errors or console errors or warnings anywhere. Seams frame by frame on lilac and black: no pop,
fringe or halo (strips). The twirl's sense against a ground-truth render.

**Not checked**: real Safari and Firefox (small windows decode with createImageBitmap's resize options; a browser that refuses
them gets the frame whole, which only costs memory; if a browser can't decode at all, the object never takes over and the
still stays; Firefox may snap `contain` differently, a sub-pixel difference under the fade), real
phones, a retina screen (the object's canvas there is drawn at the frames' own size, at most 600 px on the long side, so a
little softer than the 900 px still after the fade), GPU time, and the HK mahjong page itself (the test login is sent back to
Games; the logic was checked by switching the page's data-pg).

**For the owner to look at**:
- The heart's reflections pulse with each beat (the bulges catch the soft boxes). If it's too much, lower the lub's and dub's
  last numbers in `MOVE.beat` (how far each goes: 1 and .55).
- The owner's commit 2ca9439 ("acid graphix", 23:52) took this work part way: the star there is 120 frames (2 MB) and fx/acid.js is an
  earlier one (no fade-in, the GL context wasn't kept across Animation off and on, no re-decode on a growing window). The working
  tree has the finished files: fx/acid.js, skins/acid.css, images/acid/star.webp and star-anim.bin, tools/acid/{anim,pack,render}.py.
  This section's stamp carries the finished ones. The still and the pack of each object must always ship together (frame 0
  is the still).
- A stray folder from a first render with a relative path: `C:\t1\heart-beat\` (000 to 002.png, about 3 MB). Not the repo's;
  safe to delete; the agents' deletes were refused, so it's the owner's to remove.
- Nothing fetched: the HDRI is agent D's Studio Small 03 (already in PHOTO-LOG and About's credits).

**Films and strips** (scratch, agentE): `film-heart.mp4`, `film-chain.mp4`, `film-star.mp4`, `film-thorns.mp4` (Revision after
dark), `film-liquid.mp4` and `film-field-dark.mp4` (10 s each), all 1920 × 1080 with the page, from 7 to 8 s in (past the
ease-in), stepped at an exact 30 fps; `strips/strip-*.jpg` across each loop's seam (lilac, black, and the step-to-step change).
- Also in this stamp: `.gitignore` now leaves out Python's `__pycache__/` (two `.pyc` files from tools/dystopia had gone in
  with `acid graphix`; they are untracked again, the files stay on disk). `tools/dystopia/` is the Dystopia prototype's
  scripts (art only, nothing on the site loads them; the theme isn't built yet). Two blind reviews failed its Home poster
  (a plate, then hairline seams); `tools/dystopia/PLAN.md` has their findings, the sizes that read, and a by-hand plan.
- Next free stamp: `20261127q` / v148.

## 8.234 Acid Graphix: more motion, a louder interface (version `20261127q`, `CACHE_VERSION` v148)

The owner (6 Dec), three things: "rename acid graphics to Acid Graphix"; "Add more animation, mainly the backgrounds. The liquid
on the timetable page can swirl, the stylised text in the margins can dribble, the grainy background on the homepage and
whatnot can shimmer, the heart can slowly bob (the heart feels a bit dull at the moment because its only movement is the
beats, in between which theres nothing happening), the star should also bob up and down as it spins. Also, I meant that the
thorns should spin along their axis, maybe twist is a better word. Currently it seems that the sprite just literally spins.";
"Make the UI a bit more bombastic and fitting for the theme. I think the stuff in the margins could also move slightly with
the cursor, so the UI feels less detatched."

**The name**: Acid Graphix wherever it shows (theme.js `SKINS`, so the Theme finder and Settings) and in the comments of the
theme's own files. The id stays `acid`. Older sections here and PHOTO-LOG keep the old spelling.

**What moves now** (Animation on only, as 8.233; `fx/acid.js`, its numbers together at the top):
- The timetable's liquid swirls. A few broad eddies (6 at 1920 × 1080, 8 at most) each wind the bands about their own middle
  one way and back, a turn of up to 14° over 46 to 74 s, each at its own pace and never in step (`SWIRL`). A turn about a
  point keeps areas, so bands neither bunch nor tear. At 1920 × 1080 a band is carried at most 38 px from where it lies
  (about 27 each way on the main swing, 260 px from an eddy's middle), at 4 px a second at most; a phone gets about a third
  of that. The picture's edges are held still (the first version pulled the edge in and showed its mirror image). 8.233's
  slow flow and sheen carry on underneath.
- The other pages' field glitters (`GLINT`). Single grains (1.5 px) catch the light that goes round once in 43 s, each when
  the light reaches its own angle: one swells and fades over about 2.5 s. About a third of the grains can, most of them
  faintly, and they come in broad drifting bands. No random numbers per frame: every glint is a smooth curve of time.
  Measured over 12 s at ten shots a second: the most any pixel changed between two shots was 8 of 255 (99.9% of them 3 or less).
  After dark half as strong, toward lilac.
- The heart floats between beats (`FLOAT.heart`): a bob of ±1.3% of its height every 6.8 s (±7 px at 1920), a rock of ±1.5°
  every 10.3 s, a sway of ±3 px every 13.7 s; periods that share no beat, so the path never closes. The beat is as it was.
- The star's bob is ±3.5% of its height every 8 s (±20 px at 1920; it was ±1.1%), 16 px a second at most.
- The vine twists about its own stem. The loop stays where it is; the thorns travel round the stem and the stem's
  reflections slide along it. A turn every 40 s (`MOVE.twist`). The picture itself is never turned any more: every frame is
  a render of the vine built turned (render.py `thorns()` builds it at any angle; scene `thorns-twist`, which replaces
  `thorns-twirl`).
  - To loop on half a turn the vine had to be the same after 180°: its thorns now stand in opposite pairs, and the stem is a
    little oval (11%) and wound like a twisted bar (the winding is what makes the reflections slide; a round stem turning on
    itself shows nothing). So the still changed too: 34 thorns in 17 pairs for 23 single ones, and the wound stem.
  - 45 frames, 4° apart: the most that keeps the pack under the star's (1406 KB; the star's is 1503). As the page shows it a
    thorn's tip is 46 px from the stem's middle (the longest 65), so from one frame to the next it moves about 3 px across
    the field (the longest up to 4.5, and that only while it points at us and lies over the stem). Blended halfway the tip
    is drawn twice that far apart at half strength: at the page's size it reads as one tip, a little soft (looked at on the
    page at its own size and at 3×). 60 frames (3°) would be 1.9 MB; a whole turn at 4° 90 frames and 2.8 MB.
  - The seam: the step from the last frame to the first is the size of any other (mean change 1.99 of 255; the others 1.85 to
    2.13). Frame 0 is the still, within a pixel (the best fit of one over the other is no shift at all).
- The page's name in the left margin dribbles (`DRIP`). A canvas over the stylesheet's own mask, in its colour
  (`html.ac-namelive`; `html::before` hides while it shows). The places are found from the mask itself: undersides with a
  thick stroke above and clear air below, up to 6 a word, apart from each other. At each, after a wait of 2 to 8 s, a drip
  lengthens for 5 to 9.5 s (20 to 38 px, as wide as a share of the stroke it hangs from), its neck closes, a drop lets go
  and falls (it lands on the letter below, or fades out within 230 px), the stem draws back and it starts again. Each place
  has its own random sequence, so they never fall in step.
- The margins lean toward the mouse (`FOLLOW`): the chrome object by 12 px at most, the name by 8, with the mouse at the
  window's corner. Eased twice over, so it starts and stops softly: a third of the way after 0.3 s, 90% after 1.1 s. They
  return when the mouse leaves the window or the window loses focus. A mouse only (`pointerType`): a finger moves nothing.
  The field, the liquid and the page itself never follow. Both the float and the lean are the canvas moved by a transform,
  never redrawn for it.

**Louder** (skins/acid.css, the "louder" section; the shapes from tools/acid/shapes.py):
- Titles: a page's name is now up to 72 px (was 46), Anybody at its widest and heaviest (150%, 900), filled with the
  timetable's liquid, outlined (ink; near white after dark) and printed a second time off register behind (acid; violet
  after dark). The fill is a strip of the liquid, `images/acid/type-l.webp` and `type-d.webp` (960 × 264, 24 and 26 KB;
  `tools/acid/pack.py type`), cut to the letters with `background-clip:text`; a browser without it keeps ink letters. The
  size is what the longest single word (RESOURCES, 9.3 em) can have beside the buttons, so two-word names stand on two lines
  (Theme finder, Student finder, Mahjong club; Free periods fits on one). Home's greeting and the timetable's
  name have the same fill at about their old size (there is no room beside Now and Next). On a phone the size is the old one.
  With Accessibility's high contrast the titles are plain letters in the text's colour (as Synthwave's are).
- The head of each page stands on an acid slab (a hard offset, outlined), with a starburst seal stuck on its bottom left
  corner (smaller and further in where the page fills the window).
- Outlines are 2 px (were 1.5); the drips are redrawn to match.
- Names of things: bigger label bars with an acid edge. The site's name sticker has an outline and a hard shadow.
- NEW tags are tilted stickers: outlined, a hard shadow, bigger.
- Home's tiles have their names in wide capitals, as the games' cards have (not on a phone, where they must wrap).
- A tile pointed at lifts off an acid slab (in place of round 2's echo). Buttons have a hard shadow and go down onto it when
  pressed. With Animation on the lift has a little spring and a press squashes (2% wider, 5% flatter; a button 6% and 12%);
  with it off or with Reduce motion there is no spring and no squash.
- The calendar's numerals are big (17 px, today's 28).
- Unchanged: body text, the timetable's cells, the forms, the poll and forum sheets and their echo. Corners stay round.

**Weight**:
- Every Acid page: one title strip, 24 KB (26 after dark). fx/acid.js 47 KB (17 gzipped; was 24 and 9). skins/acid.css
  54 KB (13 gzipped; was 45 and 11).
- Revision, Notes, Resources, Finder: the vine's pack 1406 KB (was 1092), its still 58 KB (was 56); fetched as before only
  with Animation on and from 1200 px wide. Six of its 45 frames are held decoded at once (under 9 MB).
- Nothing else new is fetched: the dribbling name reads the mask the stylesheet already shows; the glitter, the swirl, the
  float and the lean are arithmetic. No request to the API, no new host; vercel.json untouched.

**Cost** (as 8.233: headless Chrome on the owner's machine, real GPU, 10 s of steady running; 8.233's own file measured again
the same way beside it):
- Main thread per drawn frame at 1920 × 1080: Home 0.7 ms (8.233: 0.5), Games 0.55 (0.5), Timetable 0.4 (0.4 to 0.7),
  Revision 0.7, Calendar 0.9 to 1.3 (0.7; the star's 90 frames decode as it turns, and now it is also carried and the name
  drawn). 3440 × 1440 the same. The scene's frame() 0.03 to 0.27 ms (max 0.8). About 2 ms a second of style work is the two
  transforms. Animation off: nothing.
- 28.7 to 28.8 frames a second everywhere, no long gaps (95th percentile 35 ms). GPU time not profiled: the swirl adds a
  loop of 8 small rotations a pixel, the glitter two hashes.

**Checked**: Home, Timetable, Games, Calendar, Revision, light and dark, at 1920 × 1080, 1366 × 768, 3440 × 1440 and
390 × 844: no sideways scroll, no page or console errors, every canvas live where it should be (a phone: the field only, and
the chain). Every page's head at 1366, 1024, 768 and 390 (title sizes, nothing over the buttons). Mahjong, TAS, Free, Themes,
Notes, Resources, Finder, the HK mahjong lobby, the Settings dialog, the forum, the "Separated" header. Animation off, Reduce
motion and prefers-reduced-motion on five pages: `data-fx` off, no pack fetched, no canvas shown, nothing live, and two loads
of a page give the same picture. Off mid-page: back to the stills. Resizing 1920 to 1366 to 1000 to 390 and back: the name
and the object go and return. The pointer with real mouse events (CDP): a touch drag leaves the lean at 0; the mouse to a
corner, the ease, the other corner, out of the window (back to 0 within 3 s); `body`, `.fx-bg` and `.wrap` never get a
transform. The dribble on all ten names. The swirl over 60 s, light, dark, phone and ultrawide: bands whole, edges still.
Legibility (the audit of 8.215: each text against the pixels behind it) over eight pages at 1920 and five on a phone, both modes:
nothing flagged but the filled titles, which that method can't measure (their fill is a picture; they read by their outline,
ink on paper or near white on the dark sheet, and were looked at one by one, at a phone's size too).

**Not checked**: real Safari and Firefox (`background-clip:text` with a stroke, `text-wrap:balance`, the `scale` and `rotate`
properties, container units; where one is missing the older rule or a plain title shows), real phones, a retina screen, a
weak GPU, a real hand on the mouse (the lean was driven by events, not felt).

**For the owner to look at**:
- The vine's still is a different picture now (pairs of thorns, the wound stem). If the old vine matters more than the
  weight, the same twist works for it as a whole turn: 90 frames, 2.8 MB.
- The drips hang straight down the screen, while the tongues already drawn on the names run sideways (the names stand on end).
- The seal on each head's corner, and the two-line titles (they make those heads 70 px taller). Either goes with one rule.
- Speeds, all in fx/acid.js: the vine's turn (`MOVE.twist.turn`, 40 s), the star's bob (`FLOAT.star`), the falling drop
  (`DRIP.gravity`, `DRIP.speed`: the fastest thing here, a few pixels wide), the swirl (`SWIRL.turn`, `SWIRL.periods`).
- The Theme finder's drawn icon for the theme still shows round 2's head (no slab, no seal).
- `images/acid/type-l.webp` and `type-d.webp` are new files: they go in with the commit.

**Shots and films** (scratch, agentG): `before\` and `after\` (the five pages, both modes, four sizes, same names);
`film-final-*.mp4` (Home, Timetable, Calendar after dark, Revision, and Home with the mouse crossing), 1920 × 1080 at their
real speed; sheets of frames: `liq-l-sheet.jpg`, `sw-d-sheet.jpg`, `glint2-l-sheet.png`, `drips-sheet.jpg`, `vine-l-sheet.jpg`,
`vine-seam-strip.jpg`.
- Next free stamp: `20261127r` / v149.

## 8.235 Notebook: scattered note colours, the turn hinged at the column, smooth shading (with 8.234 in `20261127q`, v148)

The owner (6 Dec): "make the colour of the sticky notes in the notebook theme not organised into columns, it should just be
random like an actual scrapbook. Also the page shouldn't always hinge from the left side of the screen, it should be relative
to the content not to the page. Would also be nice if you could subtly interpolate the shading so it looks less blocky".

**Sticky notes** (`skins/paper.css`, `.qtile`):
- Colour and tilt went by `nth-child(4n+k)`, which in Home's four columns is by column. They now go by the note's place in a
  run of eight: yellow, blue, pink, yellow / green, pink, yellow, blue, each with its own tilt (from -1.4 to 1.3 degrees). No
  two the same side by side or one above the other, in four columns or in two; uneven counts on purpose (three yellow, one
  green). Dark mode has the same order in its own four colours.
- It is a fixed order, not a new one each load: a scrapbook's notes keep their colours from one visit to the next.

**The page turn** (`fx.js` ppStrips, ppBox, ppTurn, ppRun; this replaces what 8.229 says about the hinge, the paper's back and
the `face` animations):
- The sheet is now the page's column, not the window: `.wrap`'s box and 8 px either side (`X0` to `X1` in ppStrips). On the
  owner's ultrawide the whole 3440 px window used to swing about its far left edge; now the 1016 px column turns where it is
  read and the margins either side lie still (what is in them changes at once; Notebook draws nothing there). Where a side
  would be left with under 48 px of margin (windows about 1110 px wide and under: tablets, phones) the sheet runs to the window's
  edge on that side, and a page with no `.wrap` (404, hkmahjong, q, vault) turns the whole window as before.
- `msc.ppturn` (sessionStorage) also carries `x0` and `L` (the spine's x and the sheet's width); ppTurn checks the numbers and
  falls back to the window if they are missing (a page left by the older script).
- The eye is straight above the spine (the perspective's origin is `x0`, mid height; distance 4 sheet widths). So an upright
  sheet is edge on. The curves in ppRun are the angle at the spine (`90 * t^1.6`) and at the free edge
  (`90 * (1 - (1 - t)^3)`, eased in over the first 12%): the edge lifts first, the sheet between is one even arc (up to about
  49 degrees of bend at half way), the edge waits just short of upright and the spine comes up to it, so the sheet straightens
  as it closes on the spine's line and ends at nothing, with no fade and no pop. The free edge never passes upright, so the
  back of the paper is never seen and nothing crosses to the left of the spine (the old turn went off the left of the
  window; with the spine in mid screen it would have flopped onto the left margin).
- Strips: `n = round(L / 110)`, 6 to 12 (it was `W / 160`): 9 across the column at 1366 and up, 12 on the timetable's wider
  column, 7 on a tablet, 6 on a phone. No more copies of the page than before on any of those but the tablet (one more), and
  each strip is at most 118 px wide where the ultrawide's were 287.
- Shading: a strip is flat, so one `brightness()` each stepped from strip to strip (softened only over the 18 px they
  overlap). Each strip now also has a ramp. ppTurn puts one empty box a strip on the next page (`.pp-ramps`), the strip's size
  and under the strip's own name (`pp-s<i>`), so each strip's group has a second, clear picture over the strip's; paper.css
  paints `linear-gradient(to right, transparent, #000)` on it (`::view-transition-new(*.pp-s)`). ppRun gives the group the
  brightness of the strip's lighter (spine) side and sets the ramp's opacity so the far side comes down to its own shade, both
  worked out from the sheet's angle at the strip's two sides and carried on to the ends of its box. The shade runs on from one
  strip into the next. The light is as it was (above, a little from the right) but eases down to .84 at upright instead of
  hitting a floor at about 68 degrees, which would have shown as a line part way across the sheet.
- The shadow (`.pp-shade`) is as wide as the sheet and starts at the spine.
- `skins/paper.css`: the one new rule, and the comments. `--pp-back` stays as plain paper under each strip's picture (seen only
  if a picture fails).

**Checked** (Chromium, the local preview; scratchpad `me/ppturn.mjs` slows the animations over CDP, then holds the turn at
set times and shoots each):
- Home to Calendar at 3440 x 1440, 1920 x 1080, 1366 x 768, 820 x 1180, 390 x 844, and 1920 dark; the timetable to Home at
  1920 (its column is 1400 wide); Home scrolled down 500 px to Games at 1366. The sheet is the column where there is room and
  the window where there isn't, the layers are gone afterwards, no page errors.
- Shading, measured: with the page's content hidden, the median brightness of each pixel column across the sheet falls
  evenly from spine to edge (about 1 level in 255 every 40 px, at 20% of the way through and at half way), and no column
  differs from the next by more than the paper's own grain (1.1) at any strip's join.
- `agentB/turn/regress.mjs` (the other looks' page changes) and `checks3.mjs` (Reduce motion, Animation off, going back) print
  what they printed before the change.

**Not checked:** Safari (as in 8.229: `view-transition-class`, and animations on the pseudo-elements; the ramp also needs a
background to paint on `::view-transition-new`, which Chromium does). Real phones.

- Next free stamp: `20261127r` / v149.

## 8.236 Vectorheart: the page change rides the bars, barcodes at their own heights, no thin off-angle rules (with 8.234 and 8.235 in `20261127q`, v148)

The owner (6 Dec, with a picture of Home): "the page transitions should follow the actual angle of the page and so should the
UI, so it clearly looks like its coming in at an angle. Also small irk but the barcodes shouldn't be aligned vertically,
looks too uniform. Also remove some of the random stray unaligned lines."

My reading of the first sentence, which the owner has not confirmed: both the change of the margins' pictures ("the page
transitions") and the interface's own parts ("the UI") should travel along the page's bars. Before this the column settled
a few pixels along them and everything else cross-faded, which read as a fade.

**The page change** (`fx.js` vhDir, vhParts, vhEnter, vhReveal, the `pageswap` listener, `TR.vector`; `skins/vector.css`, the
"changing page" block). This replaces what 8.230 says about the page change.
- The direction is each page's own: `--vh-ux` / `--vh-uy`, the way up the left side's bars, written into vector.css by
  `tools/vector/gen.mjs` (45 degrees up to the right on Home and Games, up to the left on Calendar and Resources; 60 degrees
  on the timetable, Free periods, Revision and Notes).
- **The parts.** `vhParts` takes the column's visible boxes (the head, each panel, each tile; a holder with no ground of its
  own is opened up to three deep, and more than 24 parts falls back a level) and places each along the bars, `q` from 0 (the
  furthest along, which leads) to 1.
- **Out.** The old page names its parts on `pageswap` (`vh-o0` ..., and the column `vh-ow` for what is in no part) and leaves
  the direction and each `q` in `sessionStorage` (`msc.vhout`). The new page slides the browser's pictures of them 110 to
  220 px up along the *old* page's bars: 160 ms each, the leaders first (up to 40 ms apart), solid for the first half.
- **In.** `vhEnter` moves the new page's parts themselves (WAAPI `translate` and `opacity`, nothing left on them after):
  each from 84 to 210 px back along the *new* page's bars, 340 ms, `cubic-bezier(.22,.6,.3,1)`, solid from 50 ms in (with
  over half its way still to go), the leaders first and the last up to 160 ms after. The first sets off 180 ms after the
  change begins, when the old parts are all but gone. Nothing overshoots.
- **Why the new page's parts are not named.** They were at first. A named element that the arriving page's script then takes
  away or draws again ends the whole view transition at once, with no error: Games re-renders its cards as it loads, and the
  timetable to Games change stopped after about 130 ms. So the new page names only its column (`vh-in`, always there); the
  browser's picture of it is live, so the parts moving inside it show. A `MutationObserver` on the column runs until the
  timetable has played out: a part that turns up late or is drawn again joins where it would be by then (a negative delay),
  or simply appears if its time has passed. Times are on `document.timeline`, the animations' own clock.
- **The margins and the column's ground.** With a view transition the new page's picture is let in along its own bars: a
  `linear-gradient` mask on `::view-transition-new(root)`, its edge square to the bars, slid from the corner the bars come
  from to the one they make for (400 ms from 40 ms in; the edge 12 to 24 px soft, so a clean cut as the pictures are). The
  old picture stays whole beneath (`html.vh-wipe`: no fade on either, no blend), so the two dense pictures are never seen
  through each other, which the cross-fade did. `html.vh-vt` keeps the old .42 s cross-fade for a browser where the mask
  does not take. On the three pages whose right side mirrors the left (timetable, Calendar, Theme finder) the front follows
  the left side's bars on both sides.
- **Without view transitions** (`TR.vector`): the old column slides out whole along its bars (`fx-out`, 180 ms), the new
  page's parts ride in the same way (`vhEnter` with no lead), the margins are simply there.
- **Reduce motion** (the setting or the system's): no travel; a plain fade, as before.
- **A phone fault found on the way.** Parts arriving from the right (the 60 degree pages) widened the page for a moment; a
  phone then changes its layout width, and the browser cancels a view transition whose viewport changed. `html.vh-vt body`
  now clips sideways as well as `html` (the rule was written `html.vh-vt:is(*,body)`, which is only `html`).
- It lasts 180 + 160 + 340 ms at the longest; clicks wait until it is over, as with Notebook's turn (720 ms).

**The margins' pictures** (`tools/vector/gen.mjs`, `V` 3 to 4; `images/vh/*-l-*.svg` and `*-r-*.svg` rewritten, the strips
unchanged):
- **Barcode plates.** Both sides of every page had the same three heights (330, 620, 180 of 1000), so each pair sat in a row
  across the page and the pair at the window's edges was in the same place on every page. `platesOf(g)` now deals them: eight
  levels down the window, one side takes the even ones and the other the odd, by the page's seed. No two plates of a page
  are level; a side's own are at least two levels apart; the pair at the edges and the pair mid-margin at least three; a
  plate keeps off its side's target, equaliser and checker; the timetable's mid-margin plates sit further out because its
  column is wider. A page can still give `plates:[[x, y], ...]` on a side to set them by hand.
- **Off-angle lines.** Each side had four lines 15 degrees off its bars: three thin rules with arrow tips and one 26-unit
  bar. The thin rules are gone (they are what read as strays among bars that all keep one line); the bar stays, as the one
  deliberate crossing. The random draws for the rules are still taken, so nothing else in a picture moved.

**Checked** (Chromium, the local preview; scratchpad `me/turn.mjs` slows the animations over CDP, holds every finite animation
at set times on one clock and shoots each; `me/probe.mjs` shoots a page as it stands):
- The change held at 60 ms steps: timetable to Games (the one that used to stop early), Home to Calendar and back, Games to
  the timetable, Revision to Home, Home scrolled 400 px to Games; at 3440 x 1440, 3440 x 1235, 1920 x 1080, 1920 x 950,
  1366 x 768, 1366 x 650 and 390 x 844; light and dark. In each the transition runs to its end, no name is left on any
  element, the page is no wider than the window, and there are no page errors.
- Without view transitions (`CSSViewTransitionRule` deleted): Home to Games rides in the same way.
- Reduce motion: no view transition, the page is simply there.
- `agentB/turn/regress.mjs` (ten looks, Home to Games) prints what it printed before.
- The pictures: all eight pages at 3440 x 1235, four at laptop sizes, before and after side by side on four; the plates'
  places read back from the SVGs (`me/plates.mjs`).

**Not checked:** in motion at full speed on the owner's screen (the frames are held stills; whether 340 ms and 84 to 210 px
read as "clearly" is the owner's call); Safari (the mask on a view-transition picture is what Aero's wall already uses, but
this one was not run there); real phones; the bfcache path beyond the code (`pageshow` clears the names).

**Open, the owner's to decide:** the wipe of the margins is new motion across the whole window (crisp, 400 ms, nothing covers
the screen). If it is too much, deleting the `try { ... vh-wipe ... }` block in vhReveal brings the cross-fade back and
leaves the parts' travel as it is. Whether the one off-angle bar a side should go too.

**Also, Acid Graphix (8.234), one phone fix found on review:** the timetable's two status cards are about 120 px wide on a
phone, and their titles (17 px, 800, `font-stretch:125%`, upper case) are clamped to two lines by index.html's own
`max-width:600px` rule. "ENGINEERING" did not fit a line and "Enjoy the weekend" lost a word ("ENJOY THE…"; it had fitted
before the header gained its offset frame). `skins/acid.css`: under 600 px the timetable's `.nowcard .subj` is
`font-stretch:88%` with a third line allowed. Measured at 390 x 844: both titles fit whole on two lines.

## 8.237 Cybergrunge (new theme, moderators only; version `20261127r`, `CACHE_VERSION` v149)

The owner: "add the cybergrunge theme as moderators only with unfinished scenes using placeholders". The direction, from the
Dystopia notes: "a grungier "dystopia" counterpart to the cyberpunk theme, mimicking state propaganda, warning labels,
underground zines, rigid authoritarian layout, distressed textures, halftone grain, harsh contrast, heavy fonts, mechanical
and imposing typography, huge eyes and cybernetics etc. Basically a grungy and harsh version of cyberpunk and swiss. It would
have a very distinguished UI, since the propaganda imagery takes the centerstage." and "No actual propaganda messages or
slogans." The pictures (one body dissected across the pages, the face on Home) are not made, so **every page's picture is a
placeholder**. This is the interface and the frame the pictures will go into; `tools/dystopia/` (the Home poster prototype)
was not touched.

**What it is**
- `skins/grunge.css` (id `grunge`, name Cybergrunge, `mod:true`, light and dark). CSS only: no fx.js entry, no script, no
  motion; it is the same with Animation off or reduced motion, and a page change is instant (no `TR.grunge`, not in theme.js
  `vtOptIn`). Fonts: Six Caps (the page names), Anton (headings), Sofia Sans Semi Condensed 400-800 (body; DIN-like, not
  Barlow), the system's monospace for labels and figures; Google Fonts / OFL through theme.js `font:` (PHOTO-LOG.md). Night: a
  near-black sheet `#0c0b0a`, one pale yellow ink `#ecec9a`, one red `#d21c36`. Day: a sickly pale sheet `#e6e3c4`, black
  ink, the same red. Red is only for plates, Now, today and large type (3.70:1 on the dark sheet, 4.08:1 on the light one);
  small words on red are `#fff3e6` (4.86:1).
- **The plate** (the theme's one idea): each page is a sheet with a rounded picture plate across its head (`body::before`),
  and the page's name in giant Six Caps capitals cut into the plate's lower edge (`.wrap::before`; the cut is a nine-layer CSS
  mask made from the name's measured width, `--gr-em` per page), plus a chip "SHEET 02 / TIMETABLE" (`.wrap::after`). The
  giant name is the page's heading: on the ten pages with a `.pagehead h1` that h1 is hidden visually and kept for screen
  readers (the pseudo-elements carry empty alt text). Zen, embedded and beta frames get no plate and show their own heading.
  Twelve pages are listed (`--gr-on`, `--gr-n`, `--gr-name`, `--gr-em`): Home, Timetable, Games, Calendar, Free periods,
  Revision, Resources, Notes, Theme finder, Student finder, Mahjong club, TAS. A page not listed (the Hong Kong Mahjong frame)
  gets no plate; /vault is left alone.
- **Plate heights**: Home is the tall poster plate, `clamp(260px,46vh,600px)` from 1100 px wide (363 px at 1440x790, 568 px
  at 3440x1235), with HOME hanging below it beside the greeting and the Now card; `clamp(200px,32vh,320px)` under 1100 px and
  `clamp(150px,26vh,220px)` on a phone. The other pages get a band, `clamp(112px,18vh,190px)` (142 px at 790 high; phone
  `clamp(76px,12vh,104px)`). The timetable's is slimmer, `clamp(96px,14vh,150px)` (phone `clamp(64px,10vh,84px)`), so Now and
  the top of the week stay on the first screen. With a game open (Games, Revision) it shrinks to a strip,
  `clamp(58px,9vh,80px)`.
- **Wide and narrow, with no breakpoints**: one set of `calc()` formulas ("x * 9999" switches) picks the layout, so it holds
  under the Accessibility Zoom setting. Less than 100 px of sheet beside the column's text: the plate is exactly the column's
  width and the name is cut from its corner. More: the plate runs to 40 px from each window edge, the name's space is a bite
  where the column starts, and the sheet's marks appear in the margins (`body::after`, fixed: a registration cross in each
  corner, a strip of bars, a slug "MSC/UN-26 · SHEET 03 · GAMES · PROOF" up the left). With 300 px or more of sheet each side
  (from 1600 px wide; Home 1840, timetable 2000) a tint plate is printed down each margin (`html::before/::after`, fixed, a
  coarse screen of the sheet's own tone), so the column is not alone on an ultrawide. Home's column is 1240 px.
- **The chrome** is a form set on the sheet: square corners everywhere (a blanket `border-radius:0!important`, except the
  plate, the Now card, round things, game stages and the Mahjong frame), open ruled boxes, a crosshair rule under each head,
  section headings in Anton on a 1.5 px rule with a CSS counter at the far end, Home's tiles as a numbered ruled table that
  inverts under the pointer, buttons as 1.5 px ink boxes in capitals (inverse on hover, primary solid, danger dashed), dialog
  heads as a solid ink bar, switches red when on, the current lesson and today's day head solid red, Now a red plate with a
  dark dot screen. No drawn objects, no silhouettes, no slogans: the only words the theme adds are the page names, "SHEET nn",
  "PLATE PENDING", "PROOF" and the form code.
- Texture is static: `images/grunge/grain-d.webp` and `grain-l.webp` (256 px seamless alpha fleck tiles, 13.6 and 16.0 KB),
  made by `tools/grunge/grain.py` (`py -I tools/grunge/grain.py`, numpy + Pillow, seed 26). Nothing else is an image file.
- Registered: theme.js `SKINS` after `acid` (`{ id:'grunge', name:'Cybergrunge', mod:true, both:true, ic:'accent',
  is:'icons', css:'grunge', font:'family=Six+Caps&family=Anton&family=Sofia+Sans+Semi+Condensed:wght@400..800' }`),
  `THUMBS.grunge` (drawn: sheet, cut red plate, HOME, ruled box, Now plate) and `FAV.grunge`; themes.html `GROUPS`
  Retro-digital after `scifi`, `ADDED` 2026-12-06, `ABOUT.grunge` left empty for the owner. No new hosts, no CSP change, no
  new requests beyond the stylesheet, its fonts and one grain tile.

**The placeholders, and how to drop in a finished plate**
- Each page's picture is one custom property, `--gr-plate` (default `none`). While it is `none` the placeholder shows: a flat
  red halftone screen, a registration cross in two corners and a chip reading PLATE PENDING. It is meant to look unfinished.
- To finish a page: put the picture in `images/grunge/` and add one line to grunge.css (after the root block), for example
  `[data-skin="grunge"][data-pg="home"]{--gr-plate:url("/images/grunge/home.webp")}`. If the day sheet needs its own,
  add `[data-skin="grunge"][data-mode="light"][data-pg="home"]{--gr-plate:url("/images/grunge/home-light.webp")}`. `data-pg`
  values: home, timetable, games, calendar, free, revision, resources, notes, themes, finder, mahjong, tas.
- The picture is laid over the placeholder at `center / cover` and cut by the same mask, so the stamp, crosses and screen
  vanish and the name stays cut into it. `--gr-plate-pos` (default `50% 50%`) moves the part kept, per page. Nothing in the
  CSS screens or tints the picture: the halftone and the ink belong in the file. The plate's box changes a lot with the
  window (Home: 1360 x 363 at 1440x790, 3360 x 568 at 3440x1235, 358 x 198 on a 390 px phone; a band is 3360 x 190 on the
  ultrawide and 358 x 91 on a phone), so a picture needs a subject that survives a very wide crop and a `--gr-plate-pos`
  chosen for it. Tried once with an existing photo injected in the browser (nothing saved): it covers and cuts as described.
- Bump the stamp when a picture is added. Record the picture's source in PHOTO-LOG.md.

**Checked** (headless Chrome through the harness against the local mock; all at emulated sizes)
- Every page light and dark at 1440x790 (13 pages and the Mahjong frame) plus scrolled views of Home, timetable, Games,
  Calendar and the Theme finder: no page or console errors.
- Home, timetable, Games and Calendar at ten sizes, light and dark (1280x600, 1366x650, 1440x790, 1536x730, 1920x950,
  2560x1300, 3440x1235, 1024x700, 768x950, 390x760; 80 shots): the document is never wider than the window. Twelve more at
  Zoom 125%. Timetable at 1366x650: Now ends at 221 px, the day heads are at 325 px, the first lesson at 381-469 px. At
  390x760: Now ends at 325 px, day heads 485 px, first lesson 540-629 px.
- Overlays and states: Settings (desktop and phone), the calendar's New event dialog, the reaction picker, a focused search
  field, hover on a card, a tile and a button, the disabled Vote button, a multiplayer toast (injected, not from a real
  room), games open (Snake, Tetris, Daily Guess Who, Quartets, Chess, the lobby; Snake and 2048 on a phone), the Theme finder
  card and preview (from Cybergrunge and from Plain), Zen, high contrast, the split header, text size 130%.
- Legibility method: 52 captures, 2150 texts. One theme-made failure found and fixed (today's number in the calendar's week
  and day views was white on the pale accent, about 1.2:1; now ink on it); Mahjong's red and green figures and Settings'
  "Sign out" were deepened to clear 4.5:1. What remains is not the theme's: the calendar's other-month day numbers (faded on
  purpose, 2.25 dark / 1.86 light), its event chips (white on green 3.4, on blue 4.46), the chess board's coordinates (the
  board's own colours, 2.16 on dark squares). The reaction buttons' heart and plus (3.38, light) and Resources' arrow (3.42,
  light) are symbols, over 3:1. Text drawn by pseudo-elements (the name, chip, slug, counters) is not seen by the harness; by
  hand the weakest is muted on the light sheet, about 5.9:1.
- Moderators only: without the flag (leaderboard blocked, no `msc.ismod`) a stored `grunge` shows Plain, exactly as a stored
  `acid` does; the Theme finder has 44 cards and no Cybergrunge (49 for a moderator), Settings never names it, and
  grunge.css and its fonts are not requested. As a moderator the card, the preview and the theme all work.
- No motion: Home, Games and the timetable are pixel-identical between normal, system reduced motion, the site's reduced
  motion and Animation off. Navigation by `FX.go` and by a link arrives with no fx classes and no view transition.
- Fonts loaded: Anton 400, Six Caps 400, Sofia Sans Semi Condensed 400-800. With fonts.gstatic.com blocked the name is set
  in a local face (`Gr Six Fb`, `size-adjust`) and still fits its cut. `node --check theme.js sw.js fx.js` passes;
  `regress.mjs` matches `regress.out`; no `20261127q` is left outside HANDOFF.md and `tools/`.

**Not done / open**
- **No pictures.** All twelve plates are placeholders. Until they exist the theme is mostly a red band and a big word; it
  should not be released as it is.
- Not checked: Safari and Firefox (the multi-layer `mask` with four-value positions, `:has()`, `@font-face size-adjust`,
  `content: ... / ""` alt text are the risks); real devices; the real sign-in gate (only its styling, forced visible in the
  mock); a real multiplayer toast; every game in play (`.stage` is left alone); `.lesson.current` on a school day (the mock
  is on a weekend, so the red current lesson was not seen live); `.embedded` and `.beta` frames other than the Mahjong one;
  the `transform` fallback of the Zoom setting; landscape phones with safe-area insets.
- For the owner to accept or reverse: the page heading is hidden where the plate carries the name (ten pages); the side
  tint plates on very wide windows (my addition, so an ultrawide is not a column on an empty sheet; they are quiet, and
  below a band the margins are still mostly plain sheet); the day sheet's grain is fairly strong; `--tint` is 9-10%, so
  subject colours on lessons are muted; the Theme finder icon and the favicon are the night version in both modes.
- The band takes 96-190 px from the top of every page (Home's plate 260-600 px on a desktop). That is the brief (the
  imagery takes centre stage), but with placeholders it buys nothing yet.
- Release = remove `mod:true` (and check as a non-moderator). The owner writes What's new and `ABOUT.grunge`.

- Next free stamp: `20261127s` / v150 (taken by 8.238).

## 8.238 Cybergrunge, round 2: a poster sheet on a wall, Home as the whole poster (version `20261127s`, `CACHE_VERSION` v150)

The owner, on seeing 8.237: "get the home page looking like your earlier concept arts like the one attached. I think the
background should scroll with the rest of the page so it feels like one continuous poster rather than a digital collage. Also,
the typography needs work, in the original the corners of the DYSTOPIA font are rounded so it goes with the rounded widget.
Theres also generally a lot more cyberpunk detailing. Ideally, try to get that whole page to be visible at once when you open
it and you have to scroll to see the forum. Also, if theres room below I think you could have a smaller duotone image of a
cybernetic eye rolling on a table [...] Also, the margins of the page shouldn't just reuse the page background, I think to make
it look like a poster the main page should be fixed within certain widths with some other unmoving texture for the margins,
not sure what, maybe just a spalled/weathered concrete texture". Still moderators only; still eleven placeholder plates.

**The sheet and the wall (every page)**
- The page is one sheet, 1480 px at the most (`--gr-S`), centred: `<body>` itself (`max-width`, `margin:0 auto`, not
  positioned). Everything printed is the sheet's and scrolls with it: its colour, grain, the sleeve's glints, a tick scale
  down each edge and a registration cross in each corner (all body's own background, `background-attachment:scroll`), the
  plate (`body::before`), the name (`.wrap::before`), the label (`.wrap::after`), the slug and bars (`body::after`); those
  four are `position:absolute` now. The theme has no `position:fixed` and no fixed background of the sheet's left. Round
  1's side tint plates (`html::before/::after`) are gone.
- Outside the sheet is the wall: `<html>`'s background, `images/grunge/margin-d.webp` / `margin-l.webp` (1024 px tiles, 26 and
  46 KB), `fixed`, so it stays put while the sheet scrolls over it. The sheet's edge is a hairline and a soft shadow
  (`--gr-edge`, a `box-shadow` on body). On the owner's 3440 x 1235: 980 px of concrete, the sheet, 980 px of concrete. A
  window of 1480 px or less has no wall, and under 1040 px the tile is not fetched at all (from 1040 to 1480 px it is
  fetched though it only shows with the Zoom setting under 100%). Zen, embedded and beta frames and /vault get neither sheet
  nor wall, as before.
- The tiles are made by `tools/grunge/margin.py` from `images/synth/ground-concrete.webp` (the Poly Haven scans Synthwave
  already uses; nothing downloaded): four turned and shifted copies blended so the 512 px scan does not repeat down a wide
  margin, the second scan's stains laid over large, the pits cut deeper, toned low so the sheet stays the subject.
- The sleeve: `sleeve-l.webp`, `sleeve-r.webp` (2 KB each, `tools/grunge/textures.py`, noise): faint crease glints in a band
  down each edge (`min(420px,36%)` wide), screened on the night sheet and a `difference` on the day one, fading out before
  the reading column. Static.

**The names**
- The giant page names are no longer type. Each is a vector mask, `images/grunge/w-<page>.svg` (twelve, 3 to 9.4 KB),
  filled with the sheet's ink by CSS (`background:var(--text)` + `mask:var(--gr-word)`), so one file serves both modes.
  `tools/grunge/words.mjs` sets the name in Anybody (width 50, weight 900) inside headless Chrome and squeezes it to half
  width; `tools/grunge/words.py` rounds every corner, outer and inner (an opening and a selective closing of the bitmap),
  traces it and writes the SVG, and prints each mask's width / height for `--gr-ar` in grunge.css. Six Caps and its
  fallback `@font-face` are gone (theme.js `font:` is now Anton + Sofia Sans Semi Condensed). A browser with no CSS masks
  sets the name in Anton instead (`@supports not`); if a mask file does not arrive the name is missing and the label chip
  beside it still names the page.
- To redo them: `node tools/grunge/words.mjs <work folder>` (needs Chrome and the network for the font), then
  `py -I tools/grunge/words.py <work folder>`; copy the printed `--gr-ar` values into the twelve per-page lines.
- Anton (the headings) was looked at beside the rounded names and left as it is: see open decisions.

**Home: the poster** (`[data-pg="home"]`, 700 px and wider; the block "Home: the poster" in grunge.css)
- The whole composition is one screen: `--gr-ph` is the window's height in the sheet's px, between 540 and 1440, and every
  measure is cut from it and from the sheet's width. `.wrap.hub` is a grid; `.hubbar`, `.hubin`, `.hubrest` and `.hubnav`
  are `display:contents`, so their children and pseudo-elements are the grid's items: a strip over the plate (site name,
  the date and week, Settings and Timetable), the plate with a caption chip and the sheet's label, HOME hanging from the
  plate's foot down the left, the site's own QR (`images/msc-qr.svg`, which reads `https://www.mscunofficial.com/`), the
  greeting with small print under it, a data block (week, date, day, time, and the week's five days as bars), the eight
  pages in a ruled box with the sheet's diamond, Now / Next on a marbled red card (`card.webp`), a crosshair rule, the
  band (TODAY, the three daily games as numbered rows, the second plate), a second crosshair rule: the fold. Then the poll,
  the forum and the foot at the sheet's full width.
- Three arrangements, chosen by the first screen's shape: **wide** (the default: laptops, 1440 x 790, 1920 x 950), **tall**
  (the concept's: `min-width:1480px` and `min-height:1096px`, so 3440 x 1235 and 2560 x 1300; also a narrower sheet no
  wider than 27:20), **portrait** (700 to 1479 px wide and no wider than 19:20, or under 900 px and no wider than 27:20).
  Under 700 px, in Zen and in the poll's own view Home is the generic sheet: a band plate, the name, the page as the site
  lays it out.
- **Why the fold is exact.** The rows beside the name have to end where the name ends. Each arrangement adds up the most
  those rows can ask for (`--gr-need`: the greeting's block, the data block, the pages' box at its most rows, Now at its
  tallest) from the same custom properties the boxes themselves are sized with. Where that is more than the name's own
  height gives, the name grows as far as the width allows (`--gr-capw`) and the plate gives up the rest (`--gr-low`,
  `--gr-H`). Change a box's padding or type size only through its property (`--gr-hf`, `--gr-np`, `--gr-sjf`, `--gr-qp`,
  `--gr-qg`, `--gr-qrows`, `--gr-em`), or the sum is wrong and the fold moves.
- The pages' box sets its names in as many columns as fit, never narrower than the longest name ("Theme finder", 5.81 em),
  so no name is cut; its type size is bounded by the box's width. The sign-in card has its button in its top right corner
  so the words have the card's width; a pair of cards lets its room and time wrap.
- `skins/grunge.js` (new; theme.js `js:'grunge'`, the mechanism Surrealism uses): sets custom properties on `<html>` that the
  stylesheet prints in pseudo-elements: today's date under each plate's label, Home's data block, the date up Now's edge,
  the five day bars. The week's letter is read from the page's own line under the greeting. No requests, no animation;
  the time is rewritten once a minute. It takes everything away when another theme is picked. Without it the page is
  complete: the label has no date line, the data block prints fixed figures (the sheet's number, the set's twelve)
  and the bars are solid.
- Everything shown is real: the links are the page's own, Now / Next and the daily games are the page's own elements, the
  date, week and time are today's, the QR is the site's. The words the theme adds, all in pseudo-elements with empty
  alternative text: "PLATE 01 · ONE INK · 45°", "MSC/UN-26 · SHEET 01 OF 12 · PROOF", "TODAY", "DAILY GAMES", the row
  numbers, and three lines of small print describing the sheet itself ("Sheet 01 of 12, Home. Plate 01: one ink, a 45° dot
  screen over a continuous tone. [...] Set of twelve. Proof."). The real information they sit beside stays in the DOM
  (`#hubsub`, the nav's `aria-label`). No slogans.

**The two pictures** (`tools/grunge/plate.py`; PHOTO-LOG.md has the sources)
- `py -I tools/grunge/plate.py <grey image> <name> [x0,y0,x1,y1] [--sizes W:PITCH,W:PITCH] [--lift] [--tone T] [--quality Q]`
  prints a greyscale picture as a one-ink halftone on the plate's own dark ground (a 45 degree dot screen over a share of
  continuous tone, a hard curve, faint scan lines) and writes `<name>.webp` and `<name>-s.webp`. The plate is its own ink on
  its own ground, so one file serves both modes.
- Home's plate: `home.webp` (1400 x 583, **226 KB**) and `home-s.webp` (800 x 333, 77 KB, phones), from `home-raw7.png`
  (the Unsplash photo with `tools/dystopia/` round 7's camera, socket and plates rendered on; no generated pixels).
  `--gr-plate-pos` is `50% 46%` (phone `10% 50%`). Halftone dots do not compress: 226 KB at WebP quality 40 is what it costs.
- The second plate (`--gr-eye`, `.hubnav::after`, at the band's right end): the eyeball, `eye.webp` (468 x 180, 22 KB) and
  `eye-s.webp` (300 x 115, 10 KB), from `eyeball-2x1-fade.png` (`tools/grunge/eyeball.py` and `eyeball_print.py`, another
  agent's; not edited), cut to the box's 2.6 : 1 and printed with `--lift` (eyeball_print's curve: shadows opened, an
  unsharp mask, the ink held under solid for all but the light ring), a finer screen and more continuous tone than the
  big plate, quality 72. The box is `min(band * 2.6, 34% of the poster)` wide: **242 x 93 at 1440 x 790, 433 x 167 at
  3440 x 1235** (184 x 71 at 1280 x 600, 456 x 176 at 2560 x 1300). The larger file is used from 1000 x 1000. It is a
  bounded dark plate in both modes (the alpha version on the pale sheet was not used). The placeholder stays under it.
- The other eleven pages keep their placeholders; dropping a picture in is as in 8.237 (`--gr-plate`), printed first with
  plate.py. All the image tools reproduce the shipped files byte for byte (re-run and compared).
- About → Photo credits has one new line for the photo, the way Surrealism's photos are listed there.

**grunge.css is hand-maintained from here.** It was assembled this round from working parts in the session scratchpad;
those are not in the repo and the file (732 lines, 82 KB) stands on its own. Its header comment is the map.

**First screen, Home** (headless Chrome, emulated sizes; light and dark are identical; "fold" is the foot of the second rule)

| Window | Arrangement | Fold | Plate | Name | Second plate |
|---|---|---|---|---|---|
| 1280 x 600 | wide | 600 | 1211 x 251 | 276 x 239 | 184 x 71 |
| 1366 x 650 | wide | 650 | 1292 x 275 | 302 x 261 | 199 x 77 |
| 1440 x 790 | wide | 790 | 1362 x 337 | 370 x 320 | 242 x 93 |
| 1536 x 730 | wide | 730 | 1400 x 311 | 341 x 296 | 224 x 86 |
| 1920 x 950 | wide | 950 | 1400 x 425 | 420 x 364 | 291 x 112 |
| 2560 x 1300 | tall | 1300 | 1400 x 543 | 658 x 569 | 456 x 176 |
| 3440 x 1235 | tall | 1235 | 1400 x 513 | 621 x 537 | 433 x 167 |
| 1024 x 700 | wide | 700 | 969 x 323 | 291 x 252 | 215 x 83 |
| 768 x 950 | portrait | 949 | 727 x 282 | 272 x 235 | 247 x 95 |
| 390 x 760 | phone (generic) | none | 358 x 198 | 95 x 82 | not shown |

- Nothing is cut at 1280 x 600 or 1366 x 650: the strip, plate, name, QR, greeting, data block, the eight pages, Now, the
  three games and the second plate are all above the fold, and the poll starts 18 px under it. What those sizes cost is
  the plate's shape: a strip about 4.8 : 1, her eye and the camera with little above or below.
- On the phone the order is: plate with HOME cut into it, the greeting with the two buttons, Now, the poll (from 456 px),
  the pages, the daily games, the forum (from 1363 px). Neither the QR nor the second plate nor the wall is fetched there.
- Also exact (to a pixel) at about 35 other sizes, among them 1024 x 768 (tall; plate 969 x 250, a strip), 1280 x 1024,
  1112 x 834, 1440 x 900, 1920 x 1080, 2560 x 1080, 2560 x 1440, 1024 x 1366, 820 x 1180, 720 x 760, 900 x 600, 760 x 540,
  and with two cards (Now and Next), signed out, and Now switched off, at about 30 sizes. With a real 15 px scrollbar
  (Chrome without `--hide-scrollbars`): no sideways overflow and the same folds at ten sizes.
- Limits: a window under 540 px high gets the 540 px poster and scrolls; one over 1440 px high (or the Zoom setting at 70%
  on a tall screen, 3440 x 1235 for one) gets the 1440 px poster and the poll shows under it.

**Checked**
- Scrolling: the sheet at two scroll positions, compared shifted by the distance scrolled: 0 differing pixels (Home 3440
  wide, dark and light, 600 px; Games 3440 light, 400 px; Theme finder 2560 dark, 700 px). The wall 80 px clear of the
  sheet: 0 differing pixels unshifted. Beside the sheet's top corners its own soft shadow moves with it on the wall.
  Repeating the dark Home pair, some captures of the scrolled page differ from the unscrolled one in 650 to 900 pixels
  (of 1.8 million), all on the edges of the link names' glyphs: antialiasing, not position (the names' boxes are the same
  to a hundredth of a pixel, at x 1976.5; two captures at the same scroll position show the same split). Not pinned down
  further; nothing a person can see.
- Every other page (timetable, Games, Calendar, Free periods, Revision, Resources, Notes, Theme finder, Student finder, TAS,
  Mahjong club, the Hong Kong Mahjong frame, /vault, `q.html`) at 1440 x 790, 3440 x 1235, 1366 x 650 and 390 x 760, light
  and dark (112 shots): no page or console errors, the document never wider than the window; contact sheets looked at.
  /vault and `q.html` look as they did.
- Timetable, first screen: 1366 x 650 Now ends at 246 px, the day heads at 350, the first lesson 406-494; 1440 x 790:
  261 / 365 / 420-508; 3440 x 1235: 300 / 404 / 460-548; 390 x 760: 330 / 490 / 546-634. These are 25 px lower than 8.237's
  only because today's Next card carries a "starts in" line the weekend's did not: with that line hidden the 1366 x 650
  numbers are 8.237's exactly (221 / 325 / 381-469). The sheet moved nothing there.
- Legibility method (72 captures, 2,987 texts): 29 under the bar in each mode, all the site's own and the same as 8.237
  (chess coordinates, the calendar's other-month days and event chips). On Home the lowest real text is the "New" pill
  (4.73) and the words on Now's card (5.31 at worst over `card.webp`, which is never lighter than the plate's red). Nothing
  meant to be read stands on the picture: the two chips on the plate are solid sheet. The micro-text is furniture: pseudo-
  elements with empty alternative text; the red row numbers (3.7 : 1 / 4.1 : 1) are among it.
- Zoom setting: the fold holds at 80%, 125% (1440 x 790), 150% (3440 x 1235) and 70% (1280 x 600).
- Moderators only, unchanged: without the flag a stored `grunge` shows Plain, the Theme finder has 44 cards (49 for a
  moderator), Settings never names it, grunge.css, grunge.js and the fonts are not requested.
- No motion: Home, Games and the timetable are pixel-identical between normal, system reduced motion, the site's reduced
  motion and Animation off.
- Loaded: every `images/grunge/` file the page asks for answers 200, Anton 400 and Sofia Sans Semi Condensed 400-800 are
  loaded, Six Caps is not requested, the name's mask is applied, grunge.js sets and clears its properties.
- `node --check` passes for skins/grunge.js, theme.js, sw.js, games.js, tas.js and tools/grunge/words.mjs; the Python tools
  parse and run; `regress.mjs` matches `regress.out`; no `20261127r` is left outside HANDOFF.md.

**Weak, and open for the owner**
- **The concrete is worn and scuffed, not spalled.** The scan has scratches, pits and stains but no broken-away surface,
  and one long scratch can be picked out more than once down a tall margin. A properly spalled wall needs a different
  source (a Commons or Poly Haven photo); nothing was downloaded this round.
- The sleeve's crinkle is procedural and faint; on the day sheet on a phone it shows as soft streaks. It is two layers in
  body's background and `--gr-sleeve`: easy to take out.
- The letters: every corner is rounded, but the round letters keep Anybody's own shapes (the O is a stadium), not the
  reference poster's squarer forms; and squeezed this hard the counters are slits at band size (GAMES is about 110 px high on
  a band) and close up on a phone, where the long names are heavy blocks read by their outlines (and, a placeholder's flaw
  only, hide the left end of the PLATE PENDING stamp). Anton's corners are square. At heading sizes (20 to 44 px) that is a
  pixel or two and reads as part of the ruled, mechanical chrome, so it was left; live text cannot be rounded offline, so
  following the names would mean another heavy condensed face with rounded corners (none chosen or tried). The owner's call.
- The second plate is small: the eyeball's ring, lens, seams and cable pile read; its tag, screws and thin cables do not
  at 240 px wide, and barely at 433.
- On short laptops and at 1024 x 768 the plate is a strip (3.9 : 1 to 4.8 : 1).
- In the poster's pages box the eight links are names only: the tiles' icons are hidden there (they show on a phone).
  The poll is drawn under the poster though it comes before the pages in the document (a keyboard reaches it first).
- The small print under the greeting describes how the sheet is printed. It is not a slogan, but it is three lines of
  invented prose; one rule (`.hubid::after`) removes it.
- `home.webp` is 226 KB. The time in the data block changes once a minute (the only thing on the sheet that ever does).
- About's paragraph over the photo credits names Wikimedia Commons and museums and "the same licences"; the new photo is
  under the Unsplash License. The line was added; the paragraph was left for the owner.
- The Theme finder icon and favicon are 8.237's (the sheet, the cut plate, the name): still a fair summary, no wall in it.
- Not checked: Safari and Firefox (an SVG `mask` on a pseudo-element, `:has()`, `content: ... / ""`, `background-blend-mode`
  from a custom property, `svh`, and `display:contents` on Home's `<header>`, which older Safari dropped from the
  accessibility tree); real devices; a real scrollbar outside headless Chrome; the real sign-in gate; a school-day
  `.lesson.current`; every game in play.
- Release = remove `mod:true`, and the eleven other plates. The owner writes What's new and `ABOUT.grunge`.

- Next free stamp: `20261127t` / v151 (taken by 8.239).

## 8.239 Cybergrunge: the eyeball's lens sunk into the eye (version `20261127t`, `CACHE_VERSION` v151)

The owner, on 8.238's second plate: "The eyeball looks great, can you make the lens more clearly sunk inwards though instead
of protruding outwards". The lens stood 0.27 of a radius out of the bezel; it is now down a well, and nothing of it passes
the sphere's surface.

**What changed** (`tools/grunge/eyeball.py`, the part under "the bezel, the lights, the lens", and three lamps' numbers)
- The bezel's bore is the well's mouth (`R_M` 0.368 of a radius, a chamfer `CH_M` round it). A new turned part, `lens-hood`
  (material `hood`: black, turned), is screwed into the bore: four spanner notches in its rim, then five steps going down
  and in (`STEPS`, `DROP`) to a floor a quarter of a radius under the mouth.
- The lens itself is the same parts as before (tube with its bare lip, retaining ring with two slots, three elements, the
  seven-bladed aperture, the sensor), made 0.82 of their old size (`LENS_S`) and moved back along the axis (`LENS_W`), so the
  lip stands 0.026 out of the well's floor. The base and the ribbed focus ring are gone: they would be inside the body.
- From the camera (41 degrees off the lens's axis) the well's near edge hides about a quarter of the glass and the far wall
  is lit: those two things are what say "sunk", and they survive the small print.
- Lamps: the snoot is aimed down the well; the strip (the window in the glass) moved from 100 to 82 degrees round, to where
  the camera's line is mirrored in the lens's axis (from where it was, the rim shades the glass); the focus is on the light
  ring's near side. Nothing else in the scene, the cables or the framing moved.
- The intersection test still prints 0 clash (100 parts).
- `eye.webp` (468 x 180, 21 KB) and `eye-s.webp` (300 x 115, 10 KB) reprinted with the same two commands as 8.238
  (`eyeball_print.py`, then `plate.py ... eye 0,150,2400,1073 --lift --sizes 468:2.6,300:2.3 --tone 0.6 --quality 72`).
  No CSS changed: same files, same box.

**Weak, and open for the owner**
- At 240 px wide the well is a dark disc with a glint in it and two or three arcs of the steps; the notches, the lip and
  the slots only show from about 430 px.
- Still one light ring (8.238's note stands).

- Next free stamp: `20261127u` / v152 (used by 8.240).

## 8.240 Cybergrunge: the eyeball tipped up, and bigger on Home (version `20261127u`, `CACHE_VERSION` v152)

The owner: "the eyeball on the homepage should be moved so its larger and rotated so its a bit more natural, currently its
kind of perfectly horizontal with the wires awkwardly curving down, I'd imagine the weight of the wires would make tilt
upwards more."

**What changed**
- `tools/grunge/eyeball.py`: the lens's axis is `sph(-40, 22)` (was 4 degrees up): the loom's weight on the back has tipped
  the eye, so the collar sits low at the back and the cables fall from it to the bench instead of arching over. Everything
  else is built in the eye's own frame and followed; the cables were settled again (a new `cables.npz`). Rendered with
  `EYE_STRIP_EL=24` (the strip lamp, the window in the glass, raised with the lens). Render in the session scratchpad's
  `eyeball3/full/`.
- `tools/grunge/eyeball_print.py`: a third framing, `26x10`, for Home's band: 2.6 : 1, from just over the sphere to just
  under its contact with the bench, the cables running out at the right; its fade comes back to full within 40 px of the
  edge (130 for the others), or the sphere's top would go with it.
- `eye.webp` (480 x 185, 23 KB) and `eye-s.webp` (300 x 115, 10 KB): `plate.py <26x10-fade> eye --lift --sizes
  480:2.6,300:2.3 --tone 0.6 --quality 72` (the big one is 480 now: the box can reach about 476).
- `skins/grunge.css`: Home's band is taller, so the eye's box is: `--gr-bandh` 0.145 of the screen, at most 185 px (was
  0.118, 150); in the tall arrangement 0.155, at most 210 (was 0.135, 180). The face's plate gives up the height; the page
  still fits one screen. Checked at 1920 x 1080, 1366 x 768, 3440 x 1440 and 1280 x 1024: the eye about 1.4 times as tall as
  before at 1920.

- Next free stamp: `20261127v` / v153 (used by 8.241).

## 8.241 Cybergrunge: Notes' plate, a hand writing with a mechanical pointer and thumb (version `20261127v`, `CACHE_VERSION` v153)

The owner chose a photo of a hand writing in pencil (Pexels 6547044, Poppy Thomas Hill; after Alexander Krivitskiy's own
work, the Home face's photographer, had no hand holding a pen) and asked: "use the first image and make the pointer and
thumb mechanical".

**What changed**
- `images/grunge/notes.webp` (1400 x 380, 158 KB) and `notes-s.webp` (800 x 362, 75 KB, a closer cut of the hand for
  phones), set for Notes in `skins/grunge.css` (`--gr-plate-pos` 50% 41%; phones 50% 34%). The other sheets keep the
  placeholder.
- `tools/grunge/hand_photo.py` (new): the composite. The photo greyed; its two front digits (the one hooked over the pencil and
  the long one under it, which read as the pointer and the thumb) cut out by outline and filled from the paper round them
  (only the paper, so no skin smears in); the stretch of barrel the fingertip hid rebuilt from the barrel's own shading
  across it; the rendered thumb laid in under the pencil, the curled finger with its ring and the back of the hand; the
  rendered index on top. Each digit is placed by a 2-D fit of two points (knuckle and tip). Then the paper is extended past
  the point, mirrored (the hand comes in from the right, the point writes towards the name), and the paper burnt down
  round the hand so the print is red, not a glare of ink.
- `tools/grunge/hand.py`: a pose `photo` (the writing hand's index, the thumb nearly straight, nothing solved) and
  `HAND_WORLD=<strength>` (a white room, so the satin shells look lit like the photo). The two renders are in
  `hand_photo.py`'s docstring (the index from behind its back, `-60,40`; the thumb from its side, `-100,12`; both 96
  samples, 60 %). The hand is still cable-driven, no motors.
- `tools/grunge/plate.py`: a 16-bit picture is scaled, not clipped (`convert('L')` turned it white); 8-bit ones print as
  before.
- `tools/grunge/hand_print.py` (round 2's framings for the full mechanical hand) is committed with `hand.py`.
- Checked at 1920 x 1080, 1366 x 768, 3440 x 1440 and 390 x 844 (night): the index's tip and the whole thumb in the band,
  the name's cut over plain paper.

**Read the photo as**
- A right hand seen from the little finger's side, by a camera fit (`hand.py`'s geometry against the photo): the long digit
  under the pencil is, strictly, the middle finger, and the thumb is hidden. Made mechanical as the two digits a viewer
  reads as pointer and thumb; the owner's call if they want it otherwise.

**Open for the owner**
- The pencil's point is below the band at most sizes (the band is about 7.6 : 1); the grip is what shows.
- Home's rework (less empty space, more meaningless print detail, a better place for the eye) is not started.

- Next free stamp: `20261127w` / v154 (used by 8.242).

## 8.242 Cybergrunge: the hand moves to Revision, as a slab (version `20261127w`, `CACHE_VERSION` v154)

The owner: "There is no notes page anymore remember? Also use the new layouts you made for the other pages so this new
image is given a lot of space since it is quite tall and wide. Maybe games page or revision page and it can be moved down
when a better replacement arrives."

**What changed**
- The hand is Revision's plate now: `images/grunge/revision.webp` (1400 x 540, 250 KB: more of the picture's height, the
  whole mechanical index down to the pencil's point) and `revision-s.webp` (800 x 362, the closer cut for a phone).
  `notes.webp` and `notes-s.webp` are deleted; nothing used them once Notes' rules went.
- `skins/grunge.css`: Revision takes the Slab draft (the one the drafts' round suggested for it): 700px and wider, with no
  game open, no cut; one plate across the sheet, `--gr-H` clamp(220px, 42vh, 460px) (about 3.2 : 1 at 1920 x 1080); the
  name printed over the plate's foot in the sheet's ink, `--gr-st` half the plate's height (110 to 230px), its last 8 %
  trimmed by the plate's edge. The page, the sheet's slug and the chip follow `--gr-H` as they do for the band. Only
  Revision; the draft's big number at the right end is left out (it would sit on the hand). With a game open, the strip
  band as before, showing the hand; on a phone, the usual band with the closer cut.
- `tools/grunge/hand_photo.py`: the far end's burn eased (0.62 to 0.36) so the dark name in light mode stands off the
  plate; the output renamed `hand-plate.png`; the docstring gives the two prints.
- Checked at 1920 x 1080, 1366 x 768, 3440 x 1440, 390 x 844 (dark) and 1280 x 1024 (light).

**Open for the owner**
- Spine, Knockout, Docket and Porthole are still drafts only (scratchpad `drafts/`); say which pages get them.
- When a better picture for Revision comes, the hand moves on: the plate is just `--gr-plate` and the slab rules.

## 8.243 Cybergrunge Home: the lower sheet made denser (version `20261127x`, `CACHE_VERSION` v155)

The face and HOME stay as they were; the rest of the poster (>=700px, every arrangement) is ruled and filled like a proof sheet.
- **Index box**: a ruled table, two columns (four once each cell is over ~9em), rows stretched to the box, the diamond in its own ruled column, numbers in red at the right of each cell. No more cut-off names.
- **Daily games**: each game is a ticket (number in the display face, a barcode run, the icon; a ruler of ticks across the middle; the name, wrapping, over its status). Laid out in a row in every arrangement, including the tall one an ultrawide gets.
- **Band label**: "Daily games / MSC/UN-26 · B1" over a barcode; with the games hidden, the empty band gets the ruler and a barcode instead.
- **Eye plate**: a "PLATE 02 · OPTIC" tag (`--gr-eyetag`, dark and light inks).
- All in `skins/grunge.css`, the blocks after the portrait arrangement.

## 8.244 Tetris on your own gets the lobby's Rules (same version `20261127x`, `CACHE_VERSION` v155)

A **Rules** button next to Controls (not in a lobby round) opens the board and speed settings from `mp.js` `LGAMES.tetris`, for single-player:
- **Board width** (4 to 40) and **Board height** (8 to 60), typed, with the lobby's sizes offered as suggestions.
- **Gravity** and **Speeds up**: "Mode's usual" (Sprint/Zen/Practice use the Controls gravity, Survival its own ramp), or the lobby's Slow/Normal/Fast/20G and Never/30 s/15 s.
- The garbage, targeting and match settings are left out: they only mean something against other players.
- Saved in `tt.tetrisrules`. `rules` is the panel; `cur` is taken at Start/Restart (and when nothing is running), so a run can't change rules halfway. Changing them mid-game says they start with the next game.
- **Off the usual = unranked**: no leaderboard ticket, nothing sent, no personal best, no Save/resume. The Best line reads "Rules: Custom", the ready and end screens say "Custom rules, not ranked", and the board under the game is replaced with a note (so no board fetch either).
- Versus (a lobby round) is unchanged: it still reads the host's settings.

## 8.245 Tetris Rules without limits; Cybergrunge labels stencilled, barcodes mostly squares (version `20261127y`, `CACHE_VERSION` v156)

**Tetris Rules** (8.244):
- No limits on the board: any whole number from 1 up. The one guard (`tooBig`) is that the board fits what a browser can draw and run: at most a million squares and 30,000 a side (the rules sync across devices, so a typo would otherwise freeze Tetris everywhere). Under 4 wide or very short and pieces simply top out.
- Cells shrink below 6px only when a side passes 5,000 (canvas size).
- "Mode's usual" is now "Default", the size note says "default", and the button is "Reset to default". Only default rules count for the leaderboards (as before: no ticket, nothing sent).
- The gravity slider under Controls still counts for the boards, as it always has.

**Cybergrunge**:
- Labels that were typed capitals in a monospace are now cut in a stencil: `--gr-sten` (Big Shoulders Stencil, loaded with the theme's Google Fonts line in `theme.js`). "Plate 01 · one ink · 45°" and "Plate 02 · optic" in mixed case; the page chip (SHEET 0n / NAME) on every page in stencil capitals. The eye tag is real text now (was an SVG image), hidden from screen readers like the other labels.
- The placeholder stamp reads "Plate pending" in a condensed system face (an SVG image can't use the page's fonts).
- `--gr-bits`: a 3 x 20 grid of 4px squares, set or not (120 x 18, both inks), replaces the barcodes on the hero chip, the three game tickets (each from a different point in the strip) and the empty band. The barcode is kept in two places only: under TODAY and the slug down the margin.

## 8.246 Revision: the metal pointer reposed to the photo's own finger

The owner: the mechanical index wasn't lined up with the pencil and the real pointer still showed behind it. A first try that warped a straighter render into the finger's outline (a perspective stretch) was rejected as squashed and was never kept: the plate went back to the committed one before this.

- The real pointer was traced again (`IDX` in `tools/grunge/hand_photo.py`): the old outline sat 20-30 px to the right, so a dark strip of the finger's shaded underside was left along the pencil. That strip was the pointer still showing. The outline is now grown a few pixels before it is filled, so the finger's soft edge goes too.
- `tools/grunge/hand_fit.py` fits the index's three joints and the camera to that outline by silhouette (the model's own shells through `hand.py`'s own camera), with only one uniform scale and turn between render and photo. It holds the last joint at the skin crease, the tip at the tip, the middle knuckle above the picture in line with the finger, the camera on the finger's flank and the pad towards the pencil (without those it finds end-on views that cover the outline but squash the finger).
- Result: pose `photo2` (index 22.23, 39.54, -3.46: the last joint a touch over-straight, as a finger pressing a pencil is), camera `HAND_CAMX="-146.56,30.11,317.6,-5.17,13.06,62.56,160"`, rendered at 100 %. The model's middle segment is a little slimmer than the real one, so the leftover is on the lit side, against plain paper, where the fill is just paper.
- Second round (the owner: the rest of the old finger still showed above the metal one). Two things read as the old finger: the light pool round the hand followed the hand's own shape (a blur of its mask), so the paper-filled strip where the real finger was wider than the metal stayed pale, a finger-shaped glow; and the middle segment's smooth rubber pad, dim and rounded, read as skin.
  - The paper is now burnt down evenly right up to the hand (`soft = gblur(hand, 6)`, was a 22 px blur pushed up 1.6x, which made a pool and a rim): the filled strip is the same grey as the rest of the paper.
  - `HAND_PADRIB=1` (new, off by default, so Home's hand is unchanged) ribs the links' pads like the fingertip's. This render uses it.
- Third round (the owner: "you can literally see the finger beneath it"). That was the photo's own third digit, the pale one lying just beyond the pencil between the two metal digits (never replaced; it was kept as part of `BACK`). Lit, it read as the real pointer under the metal one. It is now put into the hand's shadow (`BEYOND`, darkened by `SHADE` 0.74, feathered, the pencil and the metal digit left alone): only the metal, the pencil and the curled finger with the ring take the light.
- Reprinted `revision.webp` and `revision-s.webp` (the closer cut). The thumb render is unchanged.
- Stamp `20261127z` / v157.

## 8.247 The school moved to Compass: timetables from a calendar link, sign-in by emailed code (version `20261212a`, `CACHE_VERSION` v158)

On 12 December 2026 the school's intranet (`SCHOOL_API_BASE`) stopped answering; the school now uses Compass for everything. The site had used the intranet for two things, so both were replaced. The intranet code is all still there: `SCHOOL_INTRANET=on` in Vercel switches it back.

**The timetable** comes from the student's own Compass calendar link (Compass: Tools, Sync My Schedule).
- `api/_compass.js`: fetches only `nbscmanly-nsw.compass.education/download/sharedCalendar.aspx` (no redirects, size and time limits), reads the lessons and folds them into the fortnight in the old system's shape, so every page works unchanged. Week A/B is the old system's own rule (alternate weeks from 3 February 2025). `POST /api/timetable {action:"compass", url}`; also takes `events`, Compass's own calendar JSON. Neither is saved or logged.
- The link is kept in `tt.compass`, on the device only (in `SYNC_SKIP`, like `tt.creds`). Another device needs it pasted again.
- **How the feed words its events hasn't been seen yet.** `fromIcs` finds the class code, subject, room and teacher by shape, and was tested on five made-up wordings. The JSON reader was tested on a real week. If a real link gives odd subjects or no teachers, one event from the feed (without the link) is enough to fix it.
- Bell times are read off a real Compass week. Wednesday's recess, period 3 and lunch weren't in it, so `withSaved()` in `index.html` keeps the old system's full bells when the device has them and they agree with the lessons. It keeps the old other week too when Compass gives only one.
- Refreshed on opening when the copy is over 20 minutes old (it was every open), and every 30 minutes on screen.
- Someone whose device still has the old copy sees that, with how old it is and a Link Compass button; nothing is in the way.

**Signing in** is a code emailed to the school address; there are no passwords any more.
- `api/_session.js`: codes and sign-ins are signed (HMAC), not stored, so there is no table to make. A code is 8 characters, good for 10 to 20 minutes. The sign-in (`msc1.…`, 200 days) sits where the password was in `tt.creds` and travels in the same header, so no page or route needed changing to use it. `whoami()` reads it. It also carries the student's classes once a link has been read, for class threads, the subject calendar and class polls.
- `api/_mail.js`: a small mail client, no package. Needs `MAIL_USER` and `MAIL_PASS` (SETUP.md, "Signing in by email"). Without them the timetable works and signing in says it isn't ready.
- Only addresses in `student_cache` (and moderators) are sent a code; the answer is the same either way, so it can't be used to check who is a student. Limits: 3 codes and 10 tries per address in ten minutes, per server instance.
- `theme.js` takes an old saved password off the device the first time a page opens.
- The signing key is `SESSION_SECRET`, or comes from the Supabase service key. Changing it signs everyone out.

**The student directory** is now only the copy in `student_cache` (`rosterList()`): it no longer goes stale, the nightly job no longer rewrites it, and years move on by themselves each January. Names, years, the finder, the forum, polls, leaderboards, Daily Guess Who and Triplets run on it. **New students (Year 7 2027, transfers) aren't in it and can't sign in until they're added**; nor can staff.

**Has no source now** (Compass gives students only their own): class lists, other people's timetables, comparing free periods, Whose Timetable?'s new days (old days still play), Guess Who's My classes, Six Degrees, Classroom, the teacher directory, subject and teacher hints in new daily puzzles. Each says so instead of failing. Free periods shows your own.

Not touched: `/andre/`, the database, anyone's saved settings, scores or posts.

Tested with the real routes against a pretend database, mail server and feed: 51 server checks and a 37-step run in Chrome (new student, returning student, wrong links and codes, other pages, six themes). One server check fails: Quartets from names alone with made-up names; with real names it may or may not make a day, and says so if not. Not tested: a real calendar link, and a real email arriving at a school address.

## 8.248 Signing in by tapping the link in the email (version `20261213a`, `CACHE_VERSION` v159)

The owner: people liked typing an email and password and being done; anything more is friction. The school password can't come back (the server that checked it is gone), so the code step was cut instead.
- The email now leads with a link, `/?signin#in=<username>.<code>`: one tap signs you in. The part after `#` never reaches a server, so it isn't in logs and a mail scanner opening the link does nothing. The page takes it out of the address bar at once, and ignores it if you're already signed in. The code is still there for signing in on another device.
- A code typed or pasted in full submits itself. The username is filled in for anyone who has used the site on that device, and the sign-in lasts 200 days.
- `MAIL_FROM` (new, `api/_mail.js`): the address students see, separate from the mail service's login name, so it can be sent from `signin@mscunofficial.com` through Resend (SETUP.md, "Signing in by email"). Without it, `MAIL_USER` as before.
- `SITE_URL` (optional) changes the address in the email; the default is `https://www.mscunofficial.com`.

## 8.249 A temporary "MSC Unofficial is down." screen (same version `20261213a`, `CACHE_VERSION` v159)

The owner's words (12 December 2026), shown over the first page opened in each tab: `outageScreen()` in `theme.js`, a full-screen `<dialog>` in the theme's own colours, nothing moving. "See my timetable" (only with a saved copy on the device) and "Continue to the site" go through; it stays away for the rest of the visit (`msc.outage` in sessionStorage, not synced). It isn't shown over the sign-in link from an email, or on `/andre/`, 404 and `/q`, which don't load `theme.js`.

**It says "by Tuesday latest" (15 December), so it has to be taken down or reworded by then**: `OUTAGE = false` in `theme.js` and a new stamp.

## 8.250 The Cloudflare version (no new stamp: no page changed)

Vercel Pro is too dear for the owner, so the site can now run on Cloudflare Workers as well. Vercel still runs it until the owner switches the domain; CLOUDFLARE.md is their step-by-step.
- `cloudflare/worker.js`: the routes in `/api` unchanged, each handed a Vercel-style `(req, res)` made from the web request. Cloudflare serves the plain files itself, free. A new file in `/api` needs adding to `ROUTES`.
- `cloudflare/rules.js` reads rewrites, redirects and headers from `vercel.json`, so there's one copy. It stops the build on a pattern it doesn't know.
- `cloudflare/build.mjs` copies the public files to `.cf/site`: everything in git except what `.vercelignore` keeps back, `/api` and the setup files. It stops if something private would go up.
- `api/timetable.js`: the key that hides passwords and links in the limits is made at the first request, because Cloudflare allows nothing random while code loads. **The same goes for anything new at the top of a file in `/api`: no random values, timers or fetches there.** Cloudflare's clock also stands still while code runs, so a loop needs a limit on tries, not only on time.
- `api/_mail.js`: with `MAIL_HOST` at resend.com, mail goes to Resend's web address instead of its mail server, on both hosts.
- The visitor's address for the limits is Cloudflare's own header; the ones a visitor can set are dropped. IPv6 counts by network.
- Not on Cloudflare yet: `ED_PHOTO` (over its 5 KB a setting).

Tested by running the worker in Node with Cloudflare's loading rules imitated, against the pretend database: the same browser journeys as 8.247 to 8.249 (36, 21 and 8 checks), both nightly jobs, and 27 addresses and the security headers against the live site. Differences: `/andre` now redirects to `/andre/`. **Not yet run on Cloudflare itself**, so its limits, video seeking and real email are untested.

## 8.251 The Cloudflare copy is running, and what it turned up (no new stamp: no page changed)

The owner made the Worker on 12 December 2026. It's called `timetable`, so `name` in `wrangler.jsonc` is now that too. 34 addresses and the security headers were compared with the live site.
- **Parts of files.** Cloudflare's plain files ignore `Range` and always send the whole file (their documented limit). iPhones ask for a part before they'll play a video or sound, so those six endings go through `worker.js` (`run_worker_first`), where `part()` answers 206. Each one counts as a request; everything else stays free. A new kind of video or sound file needs adding in both places.
- **`Strict-Transport-Security`** is added in `cloudflare/rules.js`. Vercel sends it by itself.
- `/api/timetable` asked for nothing in particular, signed out, said "A valid email address is required" where there's no `SCHOOL_EMAIL`. It asks you to sign in on both hosts now.
- The nightly jobs run on both hosts until Vercel is dropped. That's safe: the first to save a day's puzzle wins, and neither touches the student directory.
- The `.workers.dev` address has the owner's name in it, so `workers_dev` goes to `false` now the domain has switched.
- **`www.mscunofficial.com` moved to the Worker on 12 December 2026** (custom domain, made in the dashboard). Don't list it under `routes` in `wrangler.jsonc` without listing every other custom domain too. `mscunofficial.com` without the www still goes through Vercel until CLOUDFLARE.md's steps 5 and 6 are done.

Tested in Node with the real files (14 checks on parts of files). All of it was then checked on the real address: version v160, parts of files, security headers, private files, the database.

## 8.252 Button Pushers: names only for people who've signed in (version `20261214a`, `CACHE_VERSION` v160)

`/api/jim?together=1` gave the top 20's names and years to anyone. Signed out (or with an old school password) it now sends the total, the signed-out count, an empty `top` and `signin: true`, and the board says "Sign in to see the top pressers." Nothing stored changed. The other leaderboards already asked for a sign-in.

## 8.253 The "is down" screen off (version `20261214b`, `CACHE_VERSION` v161)

`OUTAGE = false` in `theme.js`; the screen's code stays for next time. Its words are about Compass, so change them before using it again. `workers_dev` is `false` from this push too.

## 8.254 Room changes and events from Compass (version `20261214c`, `CACHE_VERSION` v162)

The owner printed two days of their calendar. What a real Compass feed holds: `SUMMARY:11PHYSC6`, `LOCATION:CR1007.118`,
`DESCRIPTION:Attending Staff : ASMITH`, `STATUS:CONFIRMED`. So:

- **A room change is there**, only as the new room. `changesIn()` in `api/_compass.js` compares each date with the room that slot
  nearly always has (seen there at least twice, and more often than in the other room).
- **Events are there** (exams, excursions) with a title, a time and a place, and no class code. They go in `rows.events`. One that
  turns up on more than two dates (a break, sport) is left out.
- **A cancelled lesson is not marked.** It still says CONFIRMED, so the site never says "cancelled".

The `compass` answer now has `changes`, from a week back to five weeks on. It's kept in `tt.cache` on the device, which never syncs, and
the server keeps nothing.

On the timetable: `entryAt(day, slot, date)` hands back a copy of the lesson in its room for that date (`onDay`, with `usual` for where
it normally is), so every grid, Now/Next and the lesson's details follow. The card says "moved". `#weeknotes` above the week
lists what's left of the week showing. Home's next class uses the new room too (`lessonsOn(payload, key, date)`).

**Week A / Week B stays as it is.** The owner would like a real calendar one day, and not yet.

Names: the feed has no subject names. `withSaved()` keeps the names an older saved copy already has (`11PHYS C6` is `11PHYSC6`), then
`SUBJECTS` is tried, then the code is shown. `ASMITH` is shown as "A Smith".

Checked with made-up calendars: the reader, then the page in plain, classic, glass, studio, terminal, vapor, grunge, vector, synth, destijl, scifi,
swiss and acid, plus plain, studio and vapor at phone size. XP was checked by eye only (its page sits in a window the test can't read).

## 8.255 Sign in first, then your calendar, once (same version `20261214c`, `CACHE_VERSION` v162)

The owner: "it should make you sign in first, then ask you to sync calendar. Its a bit weird having to reenter the calendar link every time you sign in on a new device".

**The card** is one thing at a time now: Sign in, then Sync your calendar, and the second only if nothing is kept for that account. "Use just your calendar" is the way in for someone who can't sign in (new students aren't in `student_cache`; the email service can also hit its daily limit). That link stays on the device.

**The link is kept with the account**: table `compass_link`, one new table (SETUP.md, "Calendar links": **it has to be made by hand**). `api/_links.js`:
- Encrypted (AES-256-GCM, key from `SESSION_SECRET`, the address is part of the lock). The server uses it and no route sends it back, its owner included. Once it's kept, the device forgets the link and holds only the word `account` in `tt.compass`.
- `POST /api/timetable {action:"compass"}` with no `url` uses it; `{url, keep:true}` keeps it; `{action:"unlink"}` deletes it (Remove, in Settings), for every device. All three go by the signed sign-in, never by an address in the request.
- Without the table, everything works as it did: the link stays on the device.
- Changing `SESSION_SECRET` makes kept links unreadable; people are asked again.

**Links added before this** came with a promise that they'd stay on the device. So they're never moved by themselves: a line above the week offers "Save it" or "Keep it here" (`msc.linkhere`). The About text on Home says how it works now.

`findLink()` asks once a visit whether the account has a link, only when signed in with none on the device.

Also: the tutorial's first step ("Anyone's timetable: type a student's username") is gone, since it hasn't been true since Compass.

Checked against a pretend database and calendar: 19 server checks (no sign-in, forged or someone else's sign-in, another person's row, the table missing) and 28 in Chrome (first device, second device, removed elsewhere, run-out sign-in, without signing in, old links, five themes and sizes). Not tested: the real table.

## 8.256 Timetables people choose to share (`20261214d`, `CACHE_VERSION` v163)

The owner: "is there any way to access other people's timetables or is it basically cooked?", then "everyone who shares": anyone who shares sees everyone who shares, whatever their year. Games stay within a year.

**The rule**: you see other people's only while you share yours. Sharing is asked for, never assumed; stopping deletes the copy. What was promised on the card, so keep it true: only students who share can open it, not staff; it's the fortnight's classes, rooms and teachers (never the calendar link, moved rooms or events); the year's daily games can use it; it can be stopped in Settings.

**Server**: `api/_shared.js`, table `shared_timetable` (SETUP.md, "Shared timetables": **it has to be made by hand**; until then nobody is asked and nothing changes).
- It answers the old system's addresses in its old shapes. `apiGet` (asked by a person) checks they share; `fetchAsOwner` (the nightly games) doesn't. So the class list, free periods, Guess Who, Six Degrees, Odd One Out, Whose Timetable? and the timetable groups in Triplets work again for those who share, with little rewritten.
- Someone who doesn't share is an **error**, never an empty timetable: empty would mark them as having no classes (`student_cache.has_classes`).
- Only a timetable the server read from a real Compass link, for a signed sign-in with a year, can be shared. Pasted classes can't be. Each later visit brings the copy up to date if the classes changed. A copy last read in an earlier school year doesn't count.
- `{action:"compass", share:true}` starts, `{action:"unshare"}` stops, `{action:"unlink"}` (Remove) stops too. The answer's `sharing` is true, false, or null (no table).
- A server keeps what it read for 90 seconds. Free periods keeps its own copy on the device for up to 3 hours; stopping clears yours.

**Games**: Triplets and Quartets sample timetables from those who share; people whose classes aren't known are only used in name groups, so no puzzle has a second answer (checked: 25 days, 34 of 60 sharing). Whose Timetable? needs 8 sharers in a year, keeps nothing on a day without enough, and its days from 13 December are only for people who share (`SHARED_FROM`). Daily Guess Who gets class hints only when its person shares, and no "shares most classes with" hints (it would only know some classmates). Six Degrees and Odd One Out keep their people for an hour.

**The page**: the question comes once, after the calendar (`tt.shareasked` follows the account), with two equal buttons. People who'd already synced get a line instead. Typing a name, the student finder and a class list open other people again; theirs is never saved on the device. Settings has a line to start or stop. `msc.sharing` is this device's copy of the last answer.

**Subject names**: the feed gives codes only. A code the site doesn't know takes its name from the old Whose Timetable? days when they all agree (`nameCodes`).

Checked with made-up students: server 37, page 28, before the table exists 47 (the sign-in flow as it was), the card in ten looks.

## 8.257 "That's a lot at once" on the calendar card (`20261214e`, `CACHE_VERSION` v164)

The owner met the limit while signing in on several devices: one link could be read 12 times in ten minutes, every sign-in and reload without a saved copy counted, and the card then asked for a link the account already had.

- **A calendar just read is reused** (`feedOf` in `api/timetable.js`): for 90 seconds, and past the limit of 12 for as long as the limit lasts. In memory only, the newest 30. So a change in Compass can take a minute and a half to show.
- **Signed in, requests are counted by person** (60 in ten minutes), not by address: the whole school shares one, and 400 in ten minutes could run out before the first bell.
- **A kept calendar that can't be read offers "Try again"** (`#againstep`, `unread`), not the box for a link. A link Compass itself refuses still gets the box.

`images/MSCU-profile.png`: the logo sized for a round crop, for the Google account behind `signin@mscunofficial.com` (Gmail shows that account's picture beside the sign-in email; the owner sets it up, nothing in the code uses it).

## 8.258 Real weeks, not Week A and Week B (same version `20261214e`, `CACHE_VERSION` v164)

The owner: "scroll through actual weeks ... the date that the week starts with a little A or B beside it", as the beta did. `weekOff` alone says which week is showing; its letter comes from its own Monday. A tap on the date comes back to this week. School holidays (`TT.schoolBreak`) and other years have no lessons (`noLessons`), in the grid, Now and Next, and the .ics export.

What was left over from this is done in 8.259.

## 8.259 Period 0 back, and the rest of real weeks (version `20261214f`, `CACHE_VERSION` v165)

**Period 0.** The owner's friends: "the period 0 row seems to have vanished". The Compass calendar gives times, not period numbers, so `periodOf` (`api/_compass.js`) matches a lesson to the bells, and one that fitted no bell was dropped. Before the first bell is now period 0; after the last, 7 (on a Wednesday, 6 until 3:25pm). They aren't in `BELLS`, so Free periods still doesn't count them, and the full layout takes their times from the lessons. A saved copy from before this (no `year` in it) is read again at once instead of after six hours. Still dropped: a class that starts in recess or lunch.

**Which year the classes are from.** `toTimetable` returns `year`. Early in January Compass can still hold only last year's classes: weeks in the new year then have no lessons and say "2027's timetable will show here once Compass has it", and Home and Now/Next name no class. A shared copy isn't rewritten with last year's classes as if they were this year's (`refreshShare`), and someone who shares is told to wait, not to share again (hint `not-yet`).

**Holidays.** In the April, July and September holidays the timetable opens on the week school goes back, its first day marked, as at weekends. Over summer it shows the holiday's own week. Home and Free periods pass over holidays too, and after the last class of term Home shows the holidays card.

**The label** was measured and looked at in all 47 themes at 1366 and 375 px. The letter is never under 10px; Swiss and Deconstructivism set it smaller on phones so a date with its year fits.

**"Try again" card** (8.257) now also shows when the link is only on this device.

- Next free stamp: `20261214g` / v166.
