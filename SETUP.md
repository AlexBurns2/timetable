# Setup

Two pieces:

- **GitHub Pages** serves `index.html` — public, static, no secrets.
- **Vercel** runs `api/timetable.js` — holds your school login, talks to the school API.

Both deploy from the same repo.

```
you.github.io/timetable  ──fetch──▶  your-project.vercel.app/api/timetable
                                              │  SCHOOL_EMAIL / SCHOOL_PASSWORD
                                              ▼
                                     intranet.nbscmanlys-h.schools.nsw.edu.au
```

---

## 1. Push the repo

```bash
cd B:/Alex/timetable && git init && git add . && git commit -m "Timetable frontend and API proxy"
```

Create an empty repo on GitHub, then:

```bash
git remote add origin https://github.com/YOUR-USERNAME/timetable.git && git branch -M main && git push -u origin main
```

Delete `sample/` before pushing if you don't want the old version public — it contains a hardcoded email address.

---

## 2. Deploy the Vercel function

1. Go to **vercel.com/new** and import the repo.
2. Framework preset: **Other**. Leave build/output settings empty — there's nothing to build.
3. Before clicking Deploy, open **Environment Variables** and add:

| Name | Value |
|---|---|
| `SCHOOL_EMAIL` | `your.name1@education.nsw.gov.au` |
| `SCHOOL_PASSWORD` | your school password |
| `SCHOOL_API_BASE` | `https://intranet.nbscmanlys-h.schools.nsw.edu.au` |
| `ALLOWED_ORIGIN` | `https://YOUR-USERNAME.github.io` |

4. Deploy. You'll get a URL like `https://timetable-abc123.vercel.app`.

Check it works — this should return JSON, not an error:

```bash
curl "https://YOUR-PROJECT.vercel.app/api/timetable?email=your.name1"
```

See **Troubleshooting** below if it doesn't.

> Env vars only apply to deployments made *after* you add them. If you added them late, hit **Redeploy**.

---

## 3. Point the page at your endpoint

The endpoint lives **only** in the source — it is deliberately not shown or
editable in Settings. In `index.html`, near the top of the `<script>`:

```js
const CONFIG = {
  ENDPOINT: "https://YOUR-PROJECT.vercel.app/api/timetable",
  EMAIL_DOMAIN: "education.nsw.gov.au"
};
```

**Keep this absolute.** A relative path like `/api/timetable` resolves against
whichever origin is serving the page, so on GitHub Pages it hits Pages' own 404
instead of the function. An absolute URL works from Pages, from Vercel and from
a custom domain alike — every origin just has to be listed in `ALLOWED_ORIGIN`.

(When the page happens to be served from the same origin as the function, the
code drops to a relative request on its own, so nothing crosses origins
needlessly.)

Commit and push.

---

## 4. Turn on GitHub Pages

Repo → **Settings** → **Pages** → Source: **Deploy from a branch** → `main` / `/ (root)` → Save.

A minute later it's live at `https://YOUR-USERNAME.github.io/timetable/`.

Make sure `ALLOWED_ORIGIN` on Vercel is exactly that origin — scheme and host only, **no trailing slash and no path**:

- ✅ `https://yourname.github.io`
- ❌ `https://yourname.github.io/timetable/`

Wrong value = the page loads but every fetch fails with a CORS error in the console.

---

## What the user sees

1. Opens the page → prompted for their school email (username only; the domain is appended).
2. Types it, presses Enter → timetable appears.
3. Every visit after that goes straight to the timetable — the email is in `localStorage`.

The username also sits under the heading on the page itself, so it can be changed
without opening Settings. The endpoint is not exposed anywhere in the UI.

### Reading the grid

The timetable is a repeating ten-day cycle, so the grid shows **weekday names and
the week letter, not calendar dates**. Nothing is greyed out by default.

- The **Week A / Week B** button is the only week control — tap it to swap. Each
  day name carries its week letter (`Monday A`), which you can turn off under
  ⚙ → Display.
- The current day is highlighted only while the current week is on screen.
- The lesson happening right now is outlined.
- **Today** is a toggle: press it to jump to the current week and dim everything
  except today; press again to bring the whole week back.
- The **Now** card has a progress bar and the time remaining. **Next** rolls into
  following days — after the last lesson it shows tomorrow's first. On Friday
  afternoon it reads *Enjoy the weekend* with Monday's opener underneath.

### Compact and Full

⚙ → Layout offers two ways to read the same data:

Cells are separated by the same gap horizontally and vertically — a single
constant drives both the CSS grid gap and the inset on time-positioned blocks.

**Compact** (default) positions blocks by **real clock time**. The left gutter
shows actual bell boundaries and each card's height is its duration, so free
periods are simply empty space rather than blank rows, and Wednesday's different
bell lands lower in the column on its own. Cards carry the essentials.

**Full** gives every period its own row with all days aligned, times in the left
gutter, and roomier cards. Free periods show as empty cells.

Recess and assembly get their own blocks in both; the two lunch halves are
merged into a single **Lunch**. Wednesday's assembly at 10:45 pushes its recess
to 11:05 and lunch 35 minutes earlier — both layouts reflect that.

### Display toggles

⚙ → Display:

| Toggle | Default |
|---|---|
| Week letter on day names (`Monday A`) | on |
| Coloured subject outlines — off keeps the colour as a dot | on |
| Progress bar on the Now card | on |
| Transparent background — for browser wallpapers | off |

### Transparent background (Zen)

The page paints its background through `--page-bg` / `--page-img` rather than
directly, so one toggle can drop it entirely:

```css
html.zen{ --page-bg:transparent; --page-img:none; }
```

With it on, the page canvas is transparent and a browser wallpaper (Zen and
similar) shows through. Cards, the Now/Next panels and the dialogs stay opaque,
day headings and the time gutter paint nothing, break bars gain a backing so
their labels don't sit straight on the picture, and Terminal's scanline overlay
is suppressed — it uses `mix-blend-mode: multiply` and would tint the wallpaper.

Skins whose cards are deliberately translucent (Glass, and Custom with frosted
glass on) stay translucent, which is usually the point — but contrast then
depends on the wallpaper behind them.

---

## Pages

| File | Is |
|---|---|
| `index.html` | the timetable — stays at the root of the domain |
| `home.html` | hub with links to everything, room for more |
| `notes.html` | scratchpad, saves to the device as you type |
| `games.html` | Guess Who ×2, Tetris, Classroom, Six Degrees, Odd One Out, Snake, 2048, Memory, Minesweeper, Typing race, Reaction |
| `theme.css` | tokens + every skin — **shared by all pages** |
| `theme.js` | applies the saved theme before first paint — shared |
| `site.css` | page furniture for home/notes/games |

Because the theme lives in `theme.css` + `theme.js`, a skin picked on the
timetable is already applied when you land on Notes — including text size and
zoom. A change in one tab also reaches the others via the `storage` event.

To add a page: copy `notes.html`, keep the three shared `<link>`/`<script>`
tags, and write the body.

Navigation: the timetable header has a **⌂** button to the hub; the hub and
inner pages each have **Home** / **Timetable** buttons and a light-dark toggle.
The hub also carries a theme picker (⚙) with the same Plain / Classic / all
behaviour as the timetable's.

`theme.js` sets `data-view` and the outline class **before first paint**. The
compact grid positions cards absolutely off `[data-view]`, so if that attribute
is missing the cards fall back to document flow and every column stacks out of
alignment — which is exactly what happened when the attribute was only being set
by the settings handlers.

---

## Appearance

⚙ → Appearance shows four tiles — **Plain**, **Classic**, **+** and
**Custom**. Pressing **+** reveals all twelve; **Fewer** collapses it again.

| Skin | Look |
|---|---|
| **Classic** | A faithful port of the original NBSC timetable — Apple system type, frosted white panels, pastel subject dots, coloured card outlines |
| **Retro** | Early-2000s desktop: teal ground, bevelled chrome, glossy gradient title bars, Tahoma |
| **Sci-fi** | Ship's console — notched panel corners, cyan glow, wide caps |
| **Newsprint** | Broadsheet: cream stock, hairline rules, serif headlines, small-caps rooms |

and the originals:

| Skin | Look |
|---|---|
| **Plain** *(default)* | White on white, grey on grey in dark mode. Subject colour reduced to a thin edge |
| **Custom** *(last in the picker)* | Your own colours, backdrop, frosted glass, shadows, borders, radius, tint and typeface. Saved on the device |
| **Notebook** | Ruled paper, lessons as taped-on post-it notes, handwriting (Caveat / Patrick Hand) |
| **Glass** | Frosted translucent tiles over a colour mesh, Space Grotesk |
| **Swiss** | Stark white, hairline rules, coloured top bars, no shadows |
| **Terminal** | Phosphor-green CRT with scanlines and `>` prompts, JetBrains Mono |
| **Blueprint** | Navy drafting grid, dashed outlines, Space Mono |
| **Brutal** | Yellow ground, 3px black borders, hard offset shadows, Archivo Black |

Plain, Notebook, Glass, Swiss and Brutal have light and dark variants; Terminal
and Blueprint have one fixed palette each (the light/dark buttons grey out).

Subject colours are editable per subject and stored per device.

Selecting **Custom** (bottom-right of the picker) shows six everyday controls —
**Background, Card, Text, Accent, Corner radius, Typeface** — with the rest
folded into an **Advanced** dropdown, collapsed by default:

| Advanced | Does |
|---|---|
| Border colour | card outline |
| Second colour | the other colour in gradient/mesh backdrops |
| Backdrop | solid, soft gradient, or colour mesh |
| Frosted glass | translucent blurred cards, as in the Glass skin |
| Shadow | none, soft, or hard offset |
| Border width | 0–4px |
| Subject tint | how strongly subject colour bleeds into a card |

It writes to `localStorage` on that device only, and the accent's text colour is
chosen automatically for contrast. Frosted glass + colour mesh reproduces the
Glass look with your own palette.

### Subject colours

Defaults now match the original timetable: one pastel per faculty, matched on
the course name — Maths `#FFA9A6`, English `#FEFB99`, Technology `#FFD5F4`,
Science `#A4FEFF`, Music, HSIE, Languages, Visual Arts, and a spread of
fallbacks for anything unrecognised. Dark mode has its own brighter set.

Each subject gets a dropdown: **Default**, any faculty colour, or **Custom…**
which reveals a colour picker.

### Accessibility

⚙ → Accessibility:

| Control | Does |
|---|---|
| Text size | 80–150%, scales type only (`--text-scale` on the root font size) |
| Zoom | 70–150%, scales the whole interface |
| High contrast | Drops muted greys to full-strength text, thickens card borders |
| Reduce motion | Collapses transitions and animations |

All four persist and apply across every page.

### Your own school login

⚙ → Your own school login. Enter a school email and password and the timetable
is fetched **under that account** rather than the site owner's — so other
people's lookups stop going through your credentials.

Sent as `X-School-Email` / `X-School-Password` headers, never as query
parameters, so they stay out of URLs, server logs and `Referer`. The server uses
them for that request only, caches the resulting token per account, and marks
those responses `private, no-store` so they are never held at the edge. The
`ALLOWED_EMAILS` allowlist doesn't apply to someone using their own login.

> **Worth understanding before you share this with people.** The password is
> kept in `localStorage` in plain text — anything that can run a script on the
> page, or anyone with access to that browser profile, can read it. It is also
> transmitted to whichever deployment `CONFIG.ENDPOINT` points at, so users are
> trusting the operator of that deployment. It is a real improvement over
> everyone sharing one account, but it is not a substitute for a proper OAuth
> flow, which this API doesn't offer.

### Room numbers

⚙ → Room numbers: **Full** (`CR1007.118`, default), **New** (`CR1007`), or
**Legacy** (`118`). Hovering each option shows an example. The lesson detail
sheet always shows the full code.

### What the cards show

The API returns both a roll code and a proper course name; the card shows the
readable one and hides the rest:

| API field | Example | On the card |
|---|---|---|
| `CourseName` | `Engineering Studies Yr11` | **Engineering Studies** |
| `ClassCode` | `11ENGST A4` | (detail sheet only) |
| `RoomCode` | `ER0020.166` | **166** |
| `Teacher` | `stephen.henne@det.nsw.edu.au` | **Stephen Henne** |

Room numbers keep only the part after the final dot. Teacher names are derived
from the email local-part when the API gives an address rather than a name.

To rename a subject for display, edit `SUBJECT_RENAMES` near the top of the
script in `index.html`:

```js
const SUBJECT_RENAMES = {
  'Mathematics Extension 1': 'Maths Ext 1',
};
```

Clicking any lesson opens a detail sheet with the full room code, the teacher's
email, the class code and the original course name.

---

## Putting it on mscunofficial.com

The domain is registered at Cloudflare and the site runs on Vercel, which serves
**both** `index.html` and `/api/timetable`. Pointing the domain at Vercel puts
everything on one origin, which means CORS stops mattering entirely.

### 1. Add the domain in Vercel

Project → **Settings** → **Domains** → add `mscunofficial.com`, then add
`www.mscunofficial.com` and set it to redirect to the apex.

Vercel then shows the exact DNS records to create. **Use the values Vercel
displays** — they occasionally change.

### 2. Create the records in Cloudflare

Cloudflare dashboard → `mscunofficial.com` → **DNS** → **Records**. Typically:

| Type | Name | Content |
|---|---|---|
| A | `@` | the IP Vercel shows |
| CNAME | `www` | `cname.vercel-dns.com` |

### 3. Set both records to "DNS only" — this is the part that bites

Click the orange cloud on each record so it turns **grey**.

With the proxy on, Cloudflare terminates TLS itself and intercepts the
verification handshake, so Vercel cannot issue its certificate. The symptoms are
`Failed to generate cert`, `Invalid Configuration`, or a redirect loop.

Once Vercel reports the domain as **Valid** with a certificate issued, you *can*
switch the proxy back on if you want Cloudflare's caching — set SSL/TLS mode to
**Full (strict)** first. Leaving it grey is perfectly fine and is the simpler
path.

### 4. Add the new origin to ALLOWED_ORIGIN

Set `ALLOWED_ORIGIN` in Vercel to a comma-separated list covering **every**
origin the page is served from, then redeploy:

```
https://mscunofficial.com,https://www.mscunofficial.com,https://alexburns2.github.io
```

Leave `CONFIG.ENDPOINT` absolute. When the page is served from the same origin
as the function the code uses a relative request automatically, so pointing the
domain at Vercel costs nothing — and anyone still on the Pages URL keeps
working.

### 5. Retire GitHub Pages

With the domain on Vercel, the Pages copy is redundant — repo → Settings →
Pages → set Source to **None**, so there is only one live version to keep
current.

---

## Troubleshooting

### Start here: the diagnostic probe

```bash
curl -H "X-School-Email: you.name1" -H "X-School-Password: your-password" "https://YOUR-PROJECT.vercel.app/api/timetable?diag=1"
```

It answers moderators only (the addresses in `api/_supabase.js`, or `OWNER_EMAIL`), so it needs your own school login in the two headers.

This POSTs **dummy** credentials to several candidate token paths and reports what
each one returns. It never sends or echoes your real email, password or token.

```json
{ "apiBase": "https://…",
  "env": { "SCHOOL_EMAIL": true, "SCHOOL_PASSWORD": true, "SCHOOL_API_BASE": true },
  "probes": [ { "path": "/token", "status": 302, "redirectsTo": "https://login…", "isHtml": false },
              { "path": "/api/token", "status": 401, "looksJson": true } ] }
```

Read it like this:

- **`apiBase` is not the school intranet** → `SCHOOL_API_BASE` is wrong. Fix and redeploy.
- **A path shows `looksJson: true`** (usually status 400/401 for dummy creds) → that
  is the real token endpoint. If it isn't `/token`, set `SCHOOL_TOKEN_PATH` to it.
- **Every path shows `isHtml: true` or `redirectsTo` an external host** → the intranet is
  answering with a sign-in page rather than the API. That's an authentication or
  network-origin problem, not a URL typo — see below.
- **`error` on every path** → the host is unreachable from Vercel.

Once it works, you can delete the `if (req.query.diag)` block from
`api/timetable.js` if you'd rather not leave it exposed.

The function also reports the *resolved URL* and the first bytes of any bad response
to the Vercel logs, so the logs will usually name the problem outright.

### `Unexpected token '<', "<!doctype "... is not valid JSON`

`POST {SCHOOL_API_BASE}/token` answered with a **web page instead of JSON**.
The base URL is pointing at something that serves HTML. Check, in order:

1. **Is it the Vercel or GitHub Pages URL by mistake?** This is the most common
   cause — the function then calls itself and gets its own HTML back.
2. **Does it have a trailing path?** It must be the bare origin.
   ✅ `https://intranet.nbscmanlys-h.schools.nsw.edu.au`
   ❌ `https://intranet.nbscmanlys-h.schools.nsw.edu.au/api`
3. **Did the value get saved with quotes around it?** Vercel takes the value
   literally, so `"https://…"` becomes part of the URL.
4. **Did you redeploy?** Env vars only apply to deployments made after they were
   added or changed.

The current code turns this into a readable message rather than a parse error:

```json
{ "error": "The school API returned a web page instead of JSON. Check that SCHOOL_API_BASE is the intranet origin with no trailing path.",
  "hint": "check-api-base" }
```

### `/token` returns a 200 HTML page

This is what NBSC's intranet does: it serves its single-page-app shell with a
**200** for any unrecognised path, so a wrong path looks like a success rather
than a 404. The auth endpoint lives at **`/api/token`**, which is the default —
`/token` (as used by the older sample) now hits the SPA catch-all.

If it moves again, find it with the probe and set `SCHOOL_TOKEN_PATH`.

### Every probe returns an HTML page (or a redirect)

If `SCHOOL_API_BASE` is definitely correct and `/token` still answers with a web
page, the intranet is serving a **sign-in page instead of the API**. Common causes:

- The token endpoint moved. Find it with the probe and set `SCHOOL_TOKEN_PATH`.
- The intranet sits behind DoE single sign-on, and an unauthenticated server-side
  request gets redirected to the login page. A browser session works because it
  already holds SSO cookies; Vercel has none. If `redirectsTo` points at
  `login.microsoftonline.com` or a DoE portal, this is what's happening — the
  `emailAddress`/`password` flow alone can't satisfy it.
- The school restricts the API by IP or blocks datacentre traffic.

The probe output distinguishes these: a moved path still answers JSON somewhere,
whereas an SSO wall redirects every path to the same external host.

### `The school rejected SCHOOL_EMAIL / SCHOOL_PASSWORD`

Exactly what it says — the credentials failed at `/token`. Retype them in Vercel
(watch for a trailing space) and redeploy.

### `Could not reach the school API`

DNS or network failure reaching `SCHOOL_API_BASE`. Usually a typo in the host.

### It works for you but 404s for someone else

Check the **host** of the failing request in their devtools, not just the status.
If it reads `yourname.github.io/api/timetable` rather than your Vercel domain,
`CONFIG.ENDPOINT` is relative — a relative path resolves against whatever origin
served the page, and GitHub Pages has no `/api/` route, so it returns its own
HTML 404. The giveaways are `server: GitHub.com`, `content-type: text/html` and
`Sec-Fetch-Site: same-origin`.

Make `CONFIG.ENDPOINT` absolute (see step 3) and confirm their origin is in
`ALLOWED_ORIGIN`. You can check the allowlist from a terminal:

```bash
curl -s -D - -o /dev/null -H "Origin: https://alexburns2.github.io" "https://YOUR-PROJECT.vercel.app/api/timetable?email=your.name1" | grep -i access-control-allow-origin
```

The header should echo the origin you sent. If it echoes a *different* one, that
origin isn't on the list.

GitHub Pages caches aggressively (`x-cache: HIT`), so after redeploying have
them hard-refresh.

### The page loads but every request fails with a CORS error

`ALLOWED_ORIGIN` doesn't match your GitHub Pages origin. It must be scheme and
host only — no trailing slash, no path.

### The timetable is out of date

The page sends `cache: no-store`, so the browser always revalidates; Vercel's
edge cache still answers for 15 minutes without touching the school API. To force
a fully fresh pull, open Settings and hit **Save & reload** (this clears the local
copy too).

---

## Signing in by email (since the school moved to Compass)

People sign in with a link or code sent to their school address. It's sent from `signin@mscunofficial.com` through Resend (resend.com), which only needs to be allowed to send for the domain; there's no mailbox to make.

1. Make a Resend account. Under Domains, add `mscunofficial.com`.
2. Resend lists a few DNS records. Add them in Cloudflare (the domain's DNS is there), or use Resend's button that does it for you. They are extra records: leave the ones that point at Vercel alone. Wait for Resend to say Verified.
3. Under API Keys, make a key with **Sending access** only, for this domain.
4. In Vercel, Settings, Environment Variables, add:

| Name | Value |
|---|---|
| `MAIL_FROM` | `signin@mscunofficial.com` |
| `MAIL_HOST` | `smtp.resend.com` |
| `MAIL_USER` | `resend` (that word) |
| `MAIL_PASS` | the API key |

5. Redeploy, then ask for a link for your own username.

Leave click tracking off in Resend: it would send the sign-in link through their servers. The free plan stops at 100 emails a day and 3,000 a month (December 2026); the paid one has no daily limit. If signing in starts saying the code couldn't be sent, look there first.

**Gmail instead:** leave out `MAIL_FROM` and `MAIL_HOST`, set `MAIL_USER` to the Gmail address and `MAIL_PASS` to an app password (Google Account, Security, App passwords; needs 2-Step Verification). About 500 a day.

Optional: `MAIL_PORT` (TLS, default 465); `SESSION_SECRET`, 20 characters or more, to sign sign-ins with something other than the Supabase key (changing it signs everyone out); `SCHOOL_INTRANET=on` if the old intranet ever comes back. `SCHOOL_PASSWORD` is no longer used and can be deleted; keep `SCHOOL_EMAIL` or set `EMAIL_DOMAIN`.

## Calendar links (so people paste theirs once)

Where a student's Compass calendar link is kept with their account, encrypted (`api/_links.js`). Run this once in Supabase's SQL editor. It makes one new table and touches nothing else. Until it's there, links stay on each person's device, as before.

```sql
create table if not exists compass_link (
  email      text primary key,
  link       text not null,                       -- encrypted: unreadable without SESSION_SECRET
  updated_at timestamptz not null default now()
);
alter table compass_link enable row level security;   -- no policies: only the server reads or writes
grant select, insert, update, delete on table compass_link to service_role;
```

## Shared timetables (students who choose to share theirs)

The fortnight of each student who has pressed "Share mine" (`api/_shared.js`). Run this once in Supabase's SQL editor; it's one new table and touches nothing else. Until it's there, nobody is asked about sharing.

```sql
create table if not exists shared_timetable (
  email      text primary key,
  year       int,
  sig        text,                                -- to tell when their classes changed
  codes      text[] not null default '{}',        -- their class codes, for class lists
  rows       jsonb not null,
  shared_at  timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists shared_timetable_codes on shared_timetable using gin (codes);
alter table shared_timetable enable row level security;   -- no policies: only the server reads or writes
grant select, insert, update, delete on table shared_timetable to service_role;
```

## Environment variables

| Name | Required | Purpose |
|---|---|---|
| `SCHOOL_EMAIL` | yes | Account used to authenticate |
| `SCHOOL_PASSWORD` | yes | That account's password |
| `SCHOOL_API_BASE` | yes | School intranet base URL, no trailing slash |
| `ALLOWED_ORIGIN` | no | Comma-separated origins allowed to call the API. Defaults to `https://alexburns2.github.io` |
| `ALLOWED_EMAILS` | no | Comma-separated usernames whose timetable may be read **without signing in**, through the server's own login. **Unset means nobody**: everything then needs the visitor's own school login. Class lists, directories, the finder and free periods always do. |
| `SCHOOL_TOKEN_PATH` | no | Auth path on the school API. Defaults to `/api/token` |
| `EMAIL_DOMAIN` | no | Defaults to the domain of `SCHOOL_EMAIL` |

### Locking it down

As shipped, anyone who opens the site can type any student's username and see that person's timetable — because the school API lets a token holder request any user's data, and the token is yours. Every one of those lookups is your account querying another student's schedule.

To restrict it to specific people, set:

```
ALLOWED_EMAILS = your.name1, mate.surname2, other.person3
```

Anything else gets a 403.

---

## Local development

```bash
npx vercel dev
```

Serves `index.html` and `/api/timetable` together on `http://localhost:3000`. Add `http://localhost:3000` to `ALLOWED_ORIGIN` while developing.

---

## How it works

**Auth.** The function POSTs `{emailAddress, password}` to `{SCHOOL_API_BASE}/token`, gets a JWT, and caches it in module scope. It decodes the `exp` claim (no signature check needed — the school API validates it when used) and re-authenticates an hour before expiry, or immediately if a request comes back 401. Warm Vercel instances reuse the token, so most requests involve no login at all.

**Data.** With a valid token it fetches four things in parallel:

| Path | Gives |
|---|---|
| `/api/timetable/{email}` | the lessons |
| `/api/timetable/bell-times` | period start/end times |
| `/api/timetable/settings/start-date` | when the A/B cycle began |
| `/api/user/{email}` | the student's name |

The last three are optional — if any fails the page still renders.

**The A/B cycle.** The API doesn't return calendar dates. It returns a repeating ten-day fortnight keyed by `DayName`: `MonA`, `TueA` … `FriB`. The frontend counts weekdays elapsed since the cycle start date, mods by 10, and maps that onto the grid. That's why the start-date call matters — without it the page can't tell Week A from Week B.

Day 0 of the cycle is treated as a **Monday**: the start date is snapped back to the Monday of its own week before counting. If the API ever returns a mid-week start date, this keeps the Monday column showing Monday's lessons instead of silently shifting every day.

**Caching.** Responses carry `s-maxage=900`, so Vercel's edge serves repeat opens without touching the school API. The browser also keeps the last payload in `localStorage` for 6 hours and renders it instantly on load, then refreshes in the background.

---

## Security notes

**The JWT never reaches the browser.** This is the main difference from `sample/token.js`, which returned the raw token to the page. `Access-Control-Allow-Origin` is enforced by browsers only — it does nothing against `curl`. Since the Vercel URL is visible in the public repo, that older endpoint would hand a working school-intranet token to anyone who asked, usable for anything your account can do. Here, the token stays server-side and only timetable JSON goes out.

**Your password lives only in Vercel env vars.** Never commit it. `.gitignore` covers `.env`.

**Errors are deliberately vague to the client.** Real causes go to the Vercel logs.

**Nothing is served without a sign-in** unless you list addresses in `ALLOWED_EMAILS` (then only those timetables are). See "Security checklist" at the end of this file.

---

## Recent additions

**Class lists.** Clicking a period opens the detail sheet with a **View class
list** button. It calls the proxy with `?class=<ClassCode>`, which fetches
`/api/timetable/class/{code}` from the school API and returns the roster. The
frontend pulls names tolerantly (FirstName/LastName/FullName/Email) since the
exact field shape isn't documented.

**Login is mandatory.** First run shows a sign-in modal requiring email **and**
password, stored on the device (`tt.creds`) and sent as `X-School-Email` /
`X-School-Password` headers. The identity pill in the header reopens it; Settings
has the same fields plus **Sign out**.

**Settings are split.** The main popup holds Appearance, Light/dark and Login
only. Three buttons open sub-panels — **Access** (text size, zoom, contrast,
motion), **Display** (layout, room format, options), **Colours** — and **Export
.ics** downloads the next four weeks as a calendar file.

**Classic is the default theme**, swapped with Plain in the picker.

**Header** is one rounded widget: identity left, Now/Next middle, settings + home
stacked right. Week A/B arrows sit centred above the grid. Click any day heading
to spotlight it; there is no separate Today button, and dark mode lives only in
Settings.

---

## Settings sync (implemented — Phase 1)

Preferences now follow the **account**, not the browser. Every `tt.*` setting
(theme, colours, layout, accessibility, stats…) mirrors to a small table keyed
by the user's verified school email; `localStorage` stays as the offline cache.

**Identity, not a new login.** There is no second account system. The browser
sends the same `X-School-Email` / `X-School-Password` headers it already uses
for the timetable; the server re-authenticates them against the school API and
the email in the resulting JWT *is* the identity. Possession of settings follows
possession of the real school login. The database key is stored server-side with
the service-role key — the browser never touches the database.

**Never synced:** `tt.creds` (the password — the server strips it even if sent),
`tt.cache` (the bulky device-local timetable copy), `tt.notes` (stored as a raw
string, not JSON — would need its own row), and `tt.syncedat` (per-device sync
bookkeeping).

### Files

| File | Role |
|---|---|
| `api/_supabase.js` | `db` (service-role client) + `whoami(req)` — verifies the caller by their school login. Underscore prefix keeps it out of routing. |
| `api/prefs.js` | `GET`/`PUT /api/prefs`, keyed by `whoami().email`. |
| `theme.js` | client: `syncPull()` on load, debounced `syncPush()` on change, `pagehide` flush. |
| `index.html` | its local `set()` calls `TT.syncPush()`; the login handler calls `TT.syncPull()`. |

**How the client stays loop-free.** A pull is gated on the server's `updated_at`
stamp (stored locally as `tt.syncedat`), *not* on comparing values — jsonb does
not preserve object key order, so a value-diff would reload forever. When a pull
finds a newer stamp it adopts the settings and reloads **once** (so the page's
in-memory state and grid DOM rebind to the synced values); after the reload the
stamps match and it settles. A `pulling` flag stops adopted values bouncing
straight back out as a push.

### What you need to set up (one time)

1. **Create a Supabase project** at [supabase.com](https://supabase.com) (free
   tier). Project → **SQL Editor** → run:
   ```sql
   create table prefs (
     email      text primary key,
     data       jsonb not null default '{}',
     updated_at timestamptz not null default now()
   );
   ```
   RLS can stay **off** — only the service-role key (server-side) ever touches
   this table; the browser has no direct access.

2. **Copy two secrets** from Supabase → **Project Settings → API**:
   - Project URL → set Vercel env var `SUPABASE_URL`
   - `service_role` secret (NOT `anon`) → set `SUPABASE_SERVICE_ROLE_KEY`

3. **Add both env vars in Vercel** (Settings → Environment Variables), then
   **redeploy** (env vars only apply to deployments made after they're added).
   `package.json` already lists `@supabase/supabase-js`, so Vercel installs it.

4. **Verify.** With the site deployed and signed in, change a theme on one
   browser, open the site signed-in on another, and it should adopt the change on
   load. If `SUPABASE_*` is missing, `/api/prefs` returns `503 not configured`
   and the app simply runs local-only — nothing else breaks.

> **Why Supabase and not Vercel KV.** Vercel's own KV/Postgres were retired in
> 2024; storage now comes from the Vercel Marketplace (Supabase / Neon / Upstash).
> Supabase is chosen because Phases 2–3 (daily Guess Who, realtime boards) reuse
> the same Postgres + its Realtime/JWT layer — see `HANDOFF.md`.

---

## Daily Guess Who (Phase 2)

A once-a-day puzzle, Wordle-style: **one mystery student from your own year, the
same for everyone in that year, chosen and graded on the server.** The answer
never reaches the browser — guesses are POSTed and graded server-side. One hint
shows to start, one more per wrong guess; you get as many guesses as there are
hints. A streak counts consecutive winning days.

Scope is deliberately **your own year only** — the same footing as the practice
game's "My grade" mode. A whole-school daily would name strangers.

### How the pick works

The mystery person is a **deterministic** function of the date + year (an FNV
hash over a roster sorted by email), so the midnight cron and a lazy
first-request both land on the same person, and an `ignoreDuplicates` upsert
means whoever writes the row first wins. That also means **you don't strictly
need the cron** — `/api/daily` generates the day's puzzle on first request if
it's missing. The cron is just pre-warming so the first player doesn't wait for
the directory fetch.

### Files

| File | Role |
|---|---|
| `api/_daily.js` | the engine: `ensurePuzzle`, `resolveYear`, `computeStreak`, deterministic pick + name-shape hints. Underscore = not a route. |
| `api/daily.js` | `GET` (state) / `POST` (grade a guess), keyed by verified email + year. |
| `api/daily-generate.js` | cron target; builds years 7–12 for the day. Guarded by `CRON_SECRET`. |
| `api/timetable.js` | now exports `fetchAsOwner(path)` — fetches the directory as the server's own account (identity-independent, so the cron can run with no user). |
| `vercel.json` | the cron schedule. |
| `games.html` | the **Daily Guess Who** card + `BUILD.dailyguess`, using `TT.api`. |

### What you need to set up

1. **Run the table SQL** in Supabase → SQL Editor (reuses the Phase-1 project):
   ```sql
   create table daily_puzzle (
     date       date not null,
     year       text not null,
     target     jsonb not null,     -- { name, first, last, hints[] } — server-only
     candidates jsonb not null,     -- [names] for the datalist
     created_at timestamptz not null default now(),
     primary key (date, year)
   );
   create table daily_result (
     email      text not null,
     date       date not null,
     year       text not null,
     guesses    int  not null default 0,
     won        boolean not null default false,
     done       boolean not null default false,
     updated_at timestamptz not null default now(),
     primary key (email, date)
   );
   ```
   RLS stays **off** — only the service-role key touches these.

2. **(Optional) Enable the cron.** Add a `CRON_SECRET` env var in Vercel (any
   long random string). Vercel sends it to the cron automatically; without it the
   generator route refuses all callers, and puzzles are still built lazily. On
   the Hobby plan crons run about once a day — fine for this. The schedule in
   `vercel.json` is `0 14 * * *` (UTC), which is just after midnight in Sydney
   year-round.

3. **Redeploy.** No new npm dependency beyond Phase 1's `@supabase/supabase-js`.

4. **Verify.** Signed in, open **Games → Daily Guess Who**. Signed out,
   `curl https://…/api/daily` returns `401`; a `503` means `SUPABASE_*` is unset.

> **Privacy.** The candidate list sent to the browser is the player's own year
> roster (names only) — the same data the practice game's grade mode already
> exposes. It's fetched fresh behind the verified login and marked
> `private, no-store`; the target's identity is never sent until the round ends.
>
> From 10 Nov 2026 (hints v3) the server-only `target` also holds the person's
> email, their classes and the classmates they share the most classes with
> (names only). No new SQL: it's the same `jsonb` column, and older rows are
> only ever added to, never rewritten.

### Past puzzles, Unlimited, and live hints

- **Hints are recomputed from the stored name on every read** (`buildHints` in
  `_daily.js`), not baked into the puzzle row. So changing the hint logic applies
  immediately to *already-generated* puzzles — no regeneration or table wipe
  needed. Only the answer + candidate list are stored per day.
- **`GET/POST /api/daily` take an optional `date`** (default today, Sydney; up to
  30 days back, never the future), so you can **replay past days**. The game shows
  a row of day-chips (✓ won / ✗ lost / plain unplayed) from a `history` field, and
  an **Unlimited →** button that jumps to the practice Guess Who.
- **Reopen fix:** a finished puzzle now shows exactly the hints you saw
  (`shown = done ? guesses : guesses+1`), instead of revealing one phantom extra.
- Completing a past day still updates your streak (computed relative to today).

---

## Tetris (Sprint / Survival / Zen, tetr.io-style)

A tetr.io-style layout — **Hold + stats on the left, board centre, Next + buttons
on the right** — with three modes (pills at the top):

- **Sprint** — clear 40 lines fastest. Pieces are a **deterministic weekly 7-bag**
  (Monday-anchored), identical for everyone and replayed the same each attempt, so
  times are comparable. Local best per week (`tt.stats.tetris`); weekly board.
- **Survival** — survive the **rising speed**; random pieces, gravity ramps
  **hard and fast** (halves ~every 12s, floors near 20G) so games stay tense and
  don't drag. Local best all-time (`tt.stats.tetriszen`); all-time board.
- **Zen** — endless and **relaxed**: uses your chosen gravity, a simple **points
  score** (100/300/500/800 per 1–4 lines) in place of the clock, and a
  **scoreboard showing everyone's current score next to their all-time best**
  (never resets).

**Cross-device save** (Survival + Zen): a **Save** button uploads the current board
(grid, active piece, hold, next queue, cleared, elapsed) to `/api/gamestate`, keyed
by `(email, mode)` — manual, not continuous. Reopen the mode (any device) and it
offers **Resume / New game**. The save is cleared on top-out or when you start fresh.

It **does not auto-start** — a board overlay shows "Press Start" and the game
begins on the Start button or the hard-drop key; game-over shows a Restart prompt.

Rotation is proper **SRS** — spawn pieces in SRS boxes (3×3 for JLSTZ, 4×4 for I),
rotation states, and the standard **wall-kick tables** (JLSTZ + I), so wall kicks
and T-spins behave as in tetr.io. There's also a **180 spin** (default `A`) with a
compact 180 kick set.

Handling: one time-based loop drives gravity, **DAS/ARR** auto-shift, a **lock
delay** (15-move reset cap, so you can slide under overhangs), soft drop (hold
down), hold (once per piece), a hollow-outline landing preview, and hold-rotate
that spins after a brief pause.

**Layout** is tetr.io-style: **Hold on the left, board centre, Next on the right
showing the next 4 pieces**, buttons below. It stays that way on narrow screens —
the three columns don't wrap; the board scales down (`max-width`) so Next stays on
the right.

**Controls are configurable** (Controls button → panel): every action is
**rebindable** (click a key, press the new one) — including Rotate CW / CCW / 180.
Sliders: **DAS**, **ARR**, **soft drop** (down to 0 = instant), **DAS-cut-delay
(DCD)**, and **gravity** (normal fall speed for Sprint/Zen). A checkbox,
**"Accelerate side-to-side the longer you hold"**, ramps auto-shift up to instant
over ~0.4s of holding (an alternative to fixed ARR). Config is stored in
`tt.tetriscfg`, so it syncs with your other settings. Defaults: ← → move,
↑ CW (hold to spin) / Z CCW / A 180, ↓ soft drop, space hard drop, Shift hold,
**P pause, R restart**.

### Leaderboards

`/api/tetris` serves several boards, all `whoami`-verified with a server-derived
name (emails never leave the server; your own row is flagged `you`):

- **Sprint** — two tabs: `?mode=sprint&week=N` (this week, ranked by **shortest**
  time, resets weekly) and `?mode=sprintall` (**all-time fastest**, never resets).
- **Survival** — `?mode=zen`, ranked by **longest** survival, all-time. (The server
  mode name stays `zen`, backed by `zen_score` — it predates the rename; the client
  maps *Survival* → `zen`.)
- **Zen** — `?mode=zenscore`, each player's **current score next to their all-time
  best**, ranked by best, never resets.

Submitted on a 40-clear (Sprint, to both weekly + all-time), top-out (Survival), or
top-out/save (Zen). The two new modes use **separate tables** so existing weekly/
survival data is untouched.

**Setup:** run these tables in the same Supabase project; no new env vars.
`game_state` powers the Survival/Zen cross-device save and online chess (one row per game, `email` = `chess:<CODE>`, `mode` = `chess`; no extra table); `sprint_best` and
`zen_board` are the new all-time boards.
```sql
create table tetris_score (
  email text not null, week int not null, name text not null,
  time_ms int not null, created_at timestamptz not null default now(),
  primary key (email, week)
);
create table zen_score (
  email text primary key, name text not null,
  ms int not null, created_at timestamptz not null default now()
);
create table game_state (
  email text not null, mode text not null, state jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (email, mode)
);
create table sprint_best (
  email text primary key, name text not null,
  time_ms int not null, created_at timestamptz not null default now()
);
create table zen_board (
  email text primary key, name text not null,
  current int not null default 0, best int not null default 0,
  updated_at timestamptz not null default now()
);
```
RLS off (service-role only). Times are client-reported, as with any web
leaderboard — floor/ceiling bounds drop obvious garbage, but it isn't anti-cheat.
Signed out or unconfigured, the boards just hide and the game still plays locally.

---

## Game leaderboards (all games)

Beyond Tetris, the arcade games share a **generic leaderboard**: Snake, 2048,
Typing race, Reaction, Classroom, and Six Degrees. Each shows a panel under the
game with two tabs — **This week** (a weekly-reset challenge board) and **All time**
(the unlimited board). A new personal best submits automatically.

- `api/leaderboard.js` — `GET ?game=&metric=&week=N` / `POST {game,metric,score,week}`,
  both returning `{ week, all }`. Same `whoami` identity + server-derived name as the
  other boards; higher- or lower-is-better is per game (server-side `DIRS`).
- `games.html` — `recordStat` is the single submit point (a new best posts to the
  board); `openGame` mounts the panel; `LB_GAMES` maps each game to its metric,
  direction, and number formatting. Every score lands in **two buckets**: `all` and
  `w<week>`.

**Setup:** one more table, no new env vars.
```sql
create table game_score (
  game text not null, metric text not null, period text not null,
  email text not null, name text not null, score int not null,
  updated_at timestamptz not null default now(),
  primary key (game, metric, period, email)
);
```
RLS off (service-role only). Signed out / unconfigured → the panel shows a sign-in
note or hides, and the games still play with local high scores. Tetris keeps its own
dedicated boards (Sprint weekly, Zen all-time). To add a game: extend `LB_GAMES`
(client) and `DIRS` (server).

## Games polish & two new games (latest)

**No database changes.** These are client-only (`games.html` + a little CSS); the
leaderboard tables and the Classroom/Six Degrees metric keys are untouched, so
existing scores stay valid.

- **Minesweeper** — three sizes (Easy 9×9/10, Medium 13×13/28, Hard 16×16/45) via
  difficulty pills; **first dig is always safe** (the click *and its neighbours* are
  kept mine-free, so you always open a flood); higher-contrast raised/sunken cells +
  classic number colours that work in every skin; live mine counter and timer; **flag
  mode** toggle for touch; right-click flag; **chording** (click an opened number whose
  flags match to sweep the rest); win records a per-size best time.
- **Classroom** — was a fill-in with a giveaway autocomplete; now a **timed
  multiple-choice run** mixing *where is your X* / *who takes your X* / *which class in
  room Y*, all drawn from your own timetable, with a per-question clock, streak and
  3 lives. Score is still `high` = correct answers (same leaderboard).
- **Six Degrees** — longer chains (par 3–6, widening if the graph is small) and a
  **hop budget** (par + 2): run out and the target gets away. Still records fewest hops.
- **Odd One Out** (new, 🧠) — timetable recall: three of four people share one of your
  classes, tap the one who doesn't, against a shrinking bar; 3 lives. Local best only.
- **Memory** (new, 🃏) — match-pairs with three grid sizes; tracks best moves per size.
  Local only.
- **Snake** speeds up as you grow; **Typing race** has more lines + a New-text button.

New local stat keys: `mines.best<size>`, `memory.best<size>`/`plays`, `oddone.high`.
`oddone` and `memory` are deliberately **not** in `LB_GAMES`, so nothing hits the API.

## Second games pass + Resources + Daily upgrades (latest)

**Still no new tables.** Everything reuses `game_score` and `daily_result`. One new
**optional** env var: `OWNER_EMAIL`.

- **Leaderboards page** (`BUILD.leaderboards`, a 🏆 card) — one place for every board:
  a game picker, This-week / All-time tabs, and the Tetris boards (Sprint/Survival/Zen)
  folded in. Redeploy needs nothing new.
- **Wipe a board (owner only)** — `POST /api/leaderboard {action:'wipe', game, metric}`
  deletes that game's rows from `game_score`. Gated server-side to `OWNER_EMAIL`
  (set it to your school login, e.g. `alex.burns6@education.nsw.gov.au`; **unset ⇒ nobody
  can wipe**). The GET response now carries `canWipe` so the button only shows for you.
- **Six Degrees → timed gauntlet** — reach a target, get another instantly; chain as many
  as you can in 90s; targets sit further away as your score climbs. New metric
  `chain:targets` (higher = better). The old `chain:best` rows are left in place (not
  shown, not deleted); wipe if you want them gone.
- **Odd One Out** now has a leaderboard (`oddone:high`) and speeds up over the run.
- **Classroom** — countdown now accelerates; room questions throw in **one-digit-off red
  herrings** (GYM.1 → GYM.0/GYM.2) generated from the real code, so options look alike.
- **Typing race** — sentences are now random words (uncheeseable); **paste and drag are
  blocked**, big input jumps are rejected, and any run over 1000 wpm (or under 0.5 s) is
  **disqualified** (not recorded).
- **Sound & animation** (`SFX` in games.html) — synthesised Web-Audio blips, no files.
  Toggles live in Settings → Accessibility (`tt.gamesfx` default off, `tt.gameanim`
  default on, which also honours reduce-motion) and there's a 🔊 quick-toggle in the
  games header.
- **Tetris practice mode** — a 4th mode: zen-like, **undo/redo** (buttons + `U`/`Y`),
  nothing tracked, no board, no save.
- **Daily Guess Who** — graded **in the browser** now (the GET returns the day's `answer`
  + full hints), so guesses are instant; the guess still POSTs in the background to keep
  streaks, cross-device state and the summary correct. Added a **"How others did"**
  histogram (`?summary=1`) and a **Sept-1 archive** (`?archive=1`, days with results).
  `EPOCH = 2026-09-01` in `api/daily.js` bounds how far back you can go.
  *Trade-off:* the answer now reaches the client (needed for instant grading), so it's
  visible to anyone who opens dev-tools — fine for a casual game, but not secret.
- **Resources** (`resources.html`, linked from home) — textbooks by **year → subject**,
  seeded from the HSC Textbook Library Drive folder (real per-subject folder ids baked in;
  clicking a subject opens that Drive folder). Edit the `RES` map to add/replace subjects.
- **UI**: home controls moved top-right; timetable name/email vertically centred; games
  Home/Timetable buttons got real icons (🏠 / 🗓️) instead of the misleading back-arrow.

## Games UI pass + Admin panel (latest)

**No new tables.** One new server capability: owner-only score editing (reuses `game_score`).

- **Leaderboards** are no longer a card. A summarised strip (each board's #1) sits
  **under the game grid**, with "View all →" opening the full read-only board view.
  The full view lost its Reset button (controls moved to Admin).
- **Admin** (🛠️ in the header, shown only when the server says you're the owner via
  `OWNER_EMAIL`) → `BUILD.admin`: pick a board, **reset it**, or **edit / delete
  individual scores**. New `POST /api/leaderboard` actions, both owner-gated:
  `action:'set'` `{game,metric,period,email,score}` and `action:'delete'`
  `{game,metric,period,email}`. `period` is `'all'` or `'w<week>'` (whichever tab is
  open). The board GET now includes each row's `email` **only for the owner**, so the
  panel can target rows.
- **Six Degrees** pre-start now shows the real board **greyed out with hidden names and a
  blank "Reach ______"**; hitting Start flips the tiles in and fills the target/current.
- **Classroom** got a **Start screen** (prep time) and starts slower (~12s) then speeds up.
- **Daily Guess Who** decluttered: discrete text buttons (**Show/Hide archive**,
  **Show/Hide summary**), the day chips are **hidden until Archive**, and the summary sits
  **below your own result**. The summary now returns per-bucket **names** (`summary.names`)
  so hovering a histogram row shows exactly who solved it in that many guesses.
- **Sound**: much louder, and the header button is now **tap = mute, hold = volume slider**
  (`tt.gamevol`, 0–1, default 0.7; dragging also unmutes). Also in Settings.
- **Tetris practice** undo/redo hotkeys: **U / Ctrl+Z** undo, **Y / Ctrl+Y** redo (labelled
  on the buttons).
- Captions trimmed across the board and em-dashes removed.

## Tetris juice + Settings on the home page (latest)

- **Tetris** now has sound + animation: move / rotate / hold / soft-lock blips, a
  hard-drop **thud + board shake**, a **line-clear flash** (rainbow for a Tetris), and
  win/top-out stingers. All go through the same `SFX` object (respects the volume
  slider) and the flash/shake honour the reduce-motion setting.
- **Settings on the home page.** The timetable's settings are unchanged; the home page
  gets its own copy via two new files, `settings.css` + `settings.js` (loaded only by
  `home.html`; the gear button opens it). It covers Appearance, Custom theme, Login,
  Accessibility and Display — everything drives through `theme.js`'s `TT.apply`, so it
  themes every page identically. **Subject colours** and **.ics export** stay on the
  timetable only (they need the live parsed timetable, not just cached data).
  No new deploy steps — just ship `home.html`, `settings.css`, `settings.js`, `games.html`.

## Tetris in Admin + Flashcards (latest)

- **Admin now covers the Tetris boards** too (Sprint weekly, Sprint all-time, Survival, Zen),
  alongside the generic ones — edit a value, delete a row, or reset the board. `api/tetris.js`
  gained owner-gated actions (`OWNER_EMAIL`, same env var as the leaderboard): `?admin=1` on a
  GET returns each row's email to the owner; `POST {mode, action:'set'|'delete'|'wipe', email,
  value, week}` edits one board.
- **Sync weekly → all-time**: `POST /api/tetris {action:'sync'}` (owner only) backfills
  `sprint_best` from every `tetris_score` row (min time per player). Fixes the case where the
  all-time Sprint board was missing players who only had weekly times. The Admin panel has a
  "Sync weekly → all-time" button on the Sprint boards.
- **Flashcards** (new, Revision category) — a custom deck maker: create decks, add/edit/delete
  Q&A cards, and study (flip, self-grade Again/Got it, shuffle). Decks live in `tt.flashcards`,
  so they sync across devices like other settings. No server or DB involvement.
- The games grid is now grouped into **Revision / Timetable / Arcade** sections.

Deploy: ship `games.html` and redeploy `api/tetris.js`. No new tables.

## Shared flashcards + revision games (latest)

- **Public flashcard decks.** In Flashcards: **Share** a deck (pick a category) publishes it;
  **Browse public decks** lists everyone's by category and **Import** copies one into your decks.
  New endpoint `api/decks.js` (same `whoami` identity; authors can delete their own, `OWNER_EMAIL`
  can delete any). **One new table:**
  ```sql
  create table shared_deck (
    id text primary key, email text not null, name text not null,
    category text not null, cards jsonb not null,
    created_at timestamptz not null default now()
  );
  ```
  RLS off (service-role only). Categories: Maths, Physics, Chemistry, Biology, English, History,
  Geography, Languages, Business, Other.
- **Revision games** (new, in the Revision category) — all **procedurally generated** through a
  shared quiz engine (`revGame`); best streak saved locally per game:
  - **Maths** — differentiation & integration of polynomials (MC, mistake-based distractors),
    combinatorics incl. binomial coefficients (typed integer answers), graph transformations.
  - **Physics** — SUVAT, waves (v=fλ, period), energy (KE, PE with g=9.8, work, power). MC.
  - **Chemistry** — redox (oxidation states from a curated formula list + oxidised/reduced),
    solubility via **SNAAP** (soluble salts carry a SNAAP ion; the "insoluble" set is a curated
    list of genuinely insoluble salts, so the game never teaches wrong chemistry).
  - **Python** — predict-the-output of small generated snippets (arithmetic incl. // and %,
    strings, range loops, list ops, f-strings); outputs computed in-engine so they're exact.
  Answers were spot-checked (6C3=20, (2−2x)⁴ x² coeff=96, ∫/d-dx correct, SUVAT/PE numerics,
  Cr₂O₃→+3, etc.). MC everywhere except combinatorics/oxidation-state (typed integers).

Deploy: ship `games.html`, redeploy `api/decks.js`, and create the `shared_deck` table. No existing
tables touched.

## Calendar, plus skip / goals in the revision games (latest)

### Calendar (new)

`calendar.html` + `api/calendar.js`, with a tile on the home page. Month grid,
click a day to add, click a chip to open, plus "Coming up".

- **Events**: name, date, all-day or start/end times, **repeats** (daily,
  weekdays, weekly, fortnightly, monthly, yearly) with an optional "repeat
  until", **eight colour tags**, notes, and **sharing by school email** — the
  recipient sees it on their own calendar, owned by you. Only the owner can edit
  or delete; invalid addresses are dropped server-side.
- **Exams are seeded** from the Year 11 final timetable (30 exams, including the
  two handwritten corrections on the PDF — Society & Culture to 16:05, Software
  Engineering moved to 12:00–13:45). Which ones show is **guessed from the
  subjects on your timetable** and then fully correctable with tick boxes; the
  choice lives in `tt.calexams`, so it syncs like every other preference. Exams
  are client-side seed data, not rows, so they cost nothing to store.
- **Everything syncs** — events live in Supabase keyed by your verified school
  email, so they follow you between devices.

**Google sync, and why it asks for an iCal address.** There is no Google login
and no password: you paste the **"Secret address in iCal format"** from your own
Google Calendar settings. That address is a read-only feed for one calendar,
you can regenerate it at any time, and **it is never stored** — it is used for
the single fetch and dropped, and the page clears the input afterwards. Only the
resulting events are saved (as `source:'google'`, re-importing replaces them
rather than duplicating).

The fetch is **allowlisted to `https://calendar.google.com`**, which I checked
deliberately: internal addresses (`169.254.169.254`), `localhost`, other hosts,
and plain `http` are all rejected, so the endpoint can't be turned into an SSRF
probe of the server's own network.

New table:

```sql
create table calendar_event (
  id text primary key, owner text not null, title text not null,
  starts_at text not null, ends_at text, all_day boolean not null default false,
  repeat text not null default 'none', repeat_until text,
  by_day jsonb not null default '[]',
  colour text not null default 'blue', notes text,
  shared_with jsonb not null default '[]', source text not null default 'user',
  created_at timestamptz not null default now()
);
create index calendar_event_owner_idx on calendar_event (owner);
```

`by_day` holds the weekday picks for `repeat = 'bydays'` — JS weekday numbers
with Sunday as 0, so `[1,2,5]` is Mon/Tue/Fri. If you created the table before
that column existed, add it without touching any rows:

```sql
alter table calendar_event add column if not exists by_day jsonb not null default '[]';
```

**Views.** A dropdown picks day, weekdays, week, month or year (remembered in
`tt.calview`, so it follows you between devices). Day, weekdays and week draw a
real time grid where each event is positioned and sized by its start and end
time, with a now-line on today and overlapping events split into columns.

**Time zones.** Google feeds write times as a wall clock plus a zone name. These
are resolved through ICU rather than assumed to be UTC — an event at 4pm Sydney
imports as 4pm, including either side of a daylight-saving switch.

## Revision has its own page

The revision quizzes and flashcards moved off the games page onto
**`revision.html`**, linked from a Revision tile on the home page. It shows every
subject at once in a plain grid, rather than the side-scrolling shelves, because
when you sit down to revise you want to pick a subject rather than browse.

The games page keeps the shelves for Timetable and Arcade, unchanged.

Under the hood both pages run the same code: `games.html`'s CSS and JS were moved
into `games.css` and `games.js`, and `revision.html` loads the same two files with
`<body data-page="revision">`. Nothing was duplicated, and the JS is now cached
across both pages instead of being re-parsed inline on each visit.

## Tests in each revision subject

Maths, Physics, Chemistry, Engineering and Software each have a **Practice | Test**
switch at the top. A test runs through the whole subject in one go:

- **30 to 50 questions**, depending on how many topics the subject has (Maths 30,
  Software 34, Engineering 36, Physics 47, Chemistry 49). Every topic comes up
  at least once.
- **No marking until the end.** Each answer just says "Saved." and moves on, so
  seeing one question marked can't give away the next.
- **It adapts.** Get a topic right and it moves on. Get one wrong and that topic
  comes back a few questions later, to find out whether it was a slip (right the
  next two times, so it lets it go) or a real gap (it keeps digging, up to a cap).
- **It doesn't stack a topic.** Never the same topic twice running, almost never
  two apart, and topics from early on come back later so it doesn't feel like a
  checklist.
- **Write-code questions** are limited to three per test, never open it, and step
  up in order: Medium only after Easy is right, Hard only after Medium.
- **You can leave and carry on.** Progress saves after every answer.

At the end you get a report: your score, a bar for each module, the topics to
work on (each with a button that drops you straight into practising just that
topic), common mistakes, strengths, anything that looked like a one-off slip, how
you've moved since your last test, and every question you got wrong or skipped,
with your answer next to the right one.

The "common mistakes" are worked out from how you answered rather than written
per question: mixing up the same two things more than once, calculations lagging
behind concepts (or the reverse), numbers with the wrong sign, out by a power of
ten, or exactly double or half, answers that look rushed, misses late in the test
on topics you'd already got right, and lots of skips.

Test answers also go into your practice history, so anything you miss comes back
round in Practice mode.

## Chemistry: harder naming options, and Lewis dot diagrams

**Naming** no longer gives itself away. The wrong options used to be other
compounds entirely, so knowing the symbols was enough. Now they're the mistakes
people actually make with *this* compound: naming an ionic compound like a
covalent one ("dialuminium trioxide") or the reverse ("nitrogen oxide"), the
wrong number of atoms (Al₃O₂), the wrong charge (iron(II) sulfate for
Fe₂(SO₄)₃), a similar ion (sulfite for sulfate), and now and then a
similar-sounding element (phosphorus for potassium). There are 69 compounds now,
up from 15, and progress on the original 15 carries over. After each answer a
note explains the rule, like "Ionic, so no prefixes: Al³⁺ and SO₄²⁻ balance as
2 : 3."

**Bonding & shape** shows a Lewis dot diagram instead of a ball-and-stick
picture, and asks you to work out the shape from it.

**Lewis diagrams** is a new topic in Module 1: pick the correct Lewis dot diagram
for a molecule out of four. The wrong ones are one mistake each, such as a
missing lone pair, a double bond where there should be a single, or a lone pair
moved to the wrong atom. About two in five keep the total number of electrons
right, so counting dots isn't enough and you have to check each atom has a full
shell. None of the wrong ones is secretly a valid structure.

## Fixed questions come back in practice again

Practice was meant to bring back questions you'd got wrong and then fixed (the
yellow ones), but it had quietly stopped: once nothing was red or grey it only
ever served greens. It was penalising a question for how many times it had been
*seen*, and a fixed question has always been seen more than a green because it
went wrong first. It now counts only how many times a question has been right
since its last miss. Fixed questions come back for a couple more goes, then
rejoin the normal rotation. Grey still comes first, then red.

A yellow question now turns **green** the next time you get it right. Before, a
question stayed yellow forever once it had ever been wrong.

## Test report: clearer wording, and a score history

- **Common mistakes** are one line each with a bold label, like "**Wrong sign:**
  2 answers had the right number but the wrong sign."
- **Not enough data is said plainly.** Ending a test after a handful of answers,
  or getting everything wrong, now says there aren't enough answers to find
  patterns, instead of "Nothing systematic stood out".
- **Strengths** is one list, each topic tagged "3 of 3 right". A topic you get
  right first time isn't asked again, so "1 of 1" is common, and the report says
  so.
- **Your test scores**: once you've done two tests in a subject, a line chart of
  your last 20 scores appears on the test screen and in the report. Hover or tab
  onto a point for the date and score, or open the table under it.

The questions in a test are not a fixed list. Which topic comes next depends on
what you've answered so far: in a check of 300 simulated tests, changing a single
answer changed the questions that followed every time.

## Harder chemistry and engineering questions

**Empirical formula** questions are generated rather than picked from a list, as
percentages or as grams in a sample, and every wrong option contains the right
elements. The wrong ones are the usual slips: forgetting to divide by the
smallest, rounding 1.5 instead of doubling, a multiple of the answer, or
subscripts swapped. The working is shown after you answer.

**Fewer giveaway options.** 98 hand-written questions across the subjects had a
right answer much longer than the others; they were rewritten. The right answer
is still the longest option more often than chance (45%, down from 74%), so
there's more to do there. Efficiency questions no longer offer impossible
answers above 100%.

**Engineering mechanics** now has HSC-style calculations with simple diagrams:
moments from angled forces (spanners, brake pedals with a cable, a bracket with
two forces), and two new topics, **Levers** (classes, effort, efficiency,
compound levers) and **Pulleys & gears** (pulley efficiency, gear train MA with
efficiency, output speed, compound gears, bicycle drive efficiency). Engineering
uses g = 10 m/s², as the Engineering Studies course does (Physics keeps 9.8).

**Cast irons** moved into the Steels module, so Engineering has five modules.
Progress is kept, but an Engineering test that was in progress starts again.

## The HSC countdown, today's revision, and focus mode

**The countdown** sits at the top of the Year 12 revision page and on the home
page. It only ever uses dates NESA has actually published. The 2027 written exam
timetable is not out yet (the 2026 one came out in May 2026), so for now it says
so and counts down to the one confirmed 2027 date — **student entries open on
3 November 2026**. The day the timetable is published, fill in the start date
and your papers at the top of `study.js` and the countdown, the calendar and the
plan all pick it up.

**The calendar** no longer shows the Year 11 final exams. Its exam card is now
**HSC exams**, empty with an explanation until the timetable is out.

**Today's revision** suggests four topics a day across your Year 12 subjects:
first anything you got wrong that is due back, then anything due for review,
then topics you have not started — no more than one per subject until every
subject has had a turn. Tap one and it opens that subject on exactly that topic.
Getting one right moves it to "done today". The list stays the same all day.

This works because practice questions now leave a trace per topic: get a topic
wrong and it comes back soon; get it right a few times in a row and it rests for
days, then weeks. (Before, generated questions — all of Year 12 maths and the
sciences — were not remembered at all.)

**Focus mode** — 30 minutes, 1 hour or 2 hours, from the revision page. While it
is on, the games page is locked, the home page's Games tile turns into a Focus
tile and the forum is hidden — on every device you are signed in on. It unlocks
by itself when the time is up. You can end it early, but only by holding the
button for three seconds.

## A cleaner, friendlier site (November)

The site was tidied up after a "new student" walk-through. The timetable page
is the model for everything else.

- **Home** has a header like the timetable's: a greeting with your name and
  today's date and week, and your **next class** (from your saved timetable).
  The tiles sit in three labelled groups: *Your week*, *Study* and *More*.
  Signed out, it says what the site is and offers a **Sign in** button. The
  forum explains itself in one line.
- **The new website beta** is now a link at the bottom of Home, as an add-on.
  It is no longer a tile in the main grid.
- **Mahjong scores** moved off Home. The *Mahjong scoreboard* link now sits
  next to the leaderboards on the Games page.
- In the **Gallery** layout, the big Timetable tile on Home lists the day's
  classes: today's while any are left, otherwise the next school day's.
- **Every page** has the same header: the site name (a link Home), the page
  name, and Home / Timetable / ⚙. On a phone those become icons, so the header
  stays on one row. The timetable's *Separated* header setting applies to
  every page.
- **Games** has two labelled sections, *Play with your year* and *Arcade*,
  each with one line saying what it is. Category tags and the diagonal ribbon
  are gone ("New" is now a small pill), the leaderboard strip shows four
  boards, and cards fade in faster. Descriptions are no longer cut off.
- In the **Grid** layout, each games row has ‹ › arrows for a mouse. Once a row
  reaches its end, the mouse wheel goes back to scrolling the page.
- **Revision** shows the subjects first; the study planner is below them.
- **Sign-in screen** shows the site's name and says plainly where your login
  goes and that the site is student-made. The way out is now *Look around
  first →*.
- **Settings**: four theme choices (Plain, Classic, More, Custom) instead of
  twelve. The layout options are *Gallery / Grid*, and the header options are
  *Panel / Separated*. *Accessibility* is spelled out, Sign out is shown in
  red, and opening Settings no longer starts more tour bubbles. Once you're
  signed in, the button says *Update login*. Header and Room numbers each have
  a one-line explanation.
- **Year 11 and 12 only**: the HSC countdown on Home and the HSC exams box in
  the Calendar.
- **Readability**: grey text on the Plain theme is darker (it was below the
  contrast small text needs), and tile descriptions are bigger.
- **Fixes**:
  - The owner-only Admin 🛠️ button was showing for everyone; it's hidden
    again.
  - A phone grid with an odd number of tiles no longer leaves one tile alone.
  - Free periods uses short subject names in the grid, explains the dash, and
    has a shorter note.

## Gallery or classic layout

Settings now has **Home, games & resources: Gallery / Classic**, on the home
page, every subpage and the timetable.

- **Gallery** (the default) is the new packed mosaic of tiles.
- **Classic** brings back the old layouts:
  - the even tile grid on Home;
  - the games in rows that scroll sideways, one per category;
  - the list of subjects on Resources.

The switch takes effect straight away and follows you to your other devices.

## When the school's system is down

Sometimes the Department takes the school intranet down for maintenance. The
site now says so ("The school's system is down for maintenance. Try again
later.") instead of an error about its own settings, and the student finder
and free periods no longer say your password was wrong when it wasn't.

**Your timetable stays on screen.** If the school can't be reached, the
timetable shows the last copy saved on your device, with a note such as "Saved
copy from yesterday at 1:57 pm". It updates by itself once the school is back.
A device that has never loaded your timetable can't show one until then.

## Year filter, names, and finder links

- **Free periods has a year-group filter** (All, 7–12) above the grid. It
  narrows who is counted as free in each period, the list of people, and the
  school search. Your group is never filtered: the people you picked stay
  picked. The choice is remembered.
- **Type people by name.** The box on the free-periods page takes a name any way
  you type it:
  - a first name, a surname, or both, either way round ("Taylor, Sam");
  - without accents or punctuation ("zoe obrien", "smithjones");
  - a username or a pasted email address.

  Your classmates and everyone else in the school show in one list. **Enter**
  adds the person when there's only one match, or when exactly one name is
  what you typed; otherwise it asks you to tap the right one.
- **Close matches.** If nothing matches exactly, both this box and the student
  finder show the closest names and say so. That covers a middle name the
  school doesn't have ("John Michael Smith") or one misspelt word. A close
  guess is never added without a tap.
- **Student finder: tap a name to open their timetable.** It opens the timetable
  page on that person, the same as typing their name in the box at the top.

## Free periods

A new **Free periods** tile on the home page, for finding when to meet people
outside class.

- **Your fortnight, Week A or B.** Each of your free periods shows how many of
  your classmates are free then, with their names. Tap a period to see everyone
  who is free in it.
- **Your group.** Pick people from the list (or tap them in a period) and the
  grid switches to showing when you're *all* free: "All free", "2 of 3", or
  who is busy. Beside it are the next three real dates that work ("Tomorrow ·
  P3, 11:45–12:50") and every all-free period in the fortnight. Untick
  **Include me** to find when your friends are free without you.
- **Who's in the list.** Everyone from your class lists, sorted by how many free
  periods you share. Type to filter them, or to search the whole school and add
  someone who isn't in your classes.
- Only lesson periods are shown. Recess and lunch are free for everyone, and
  before or after school, assembly and the Tuesday/Thursday sport afternoon
  aren't lessons.
- **It needs your school login.** The site only asks which periods each person
  has a class in, never what the class is, where, or who takes it. Your group
  is saved with your settings. Everyone's periods stay on this device for a
  day; "check again now" at the bottom refreshes them.
- Someone whose timetable can't be read (for example, they've left) shows with
  a "?" and is left out, rather than looking free all the time.

**Class lists no longer show a year** beside each name.

## Student finder

A new **Student finder** tile on the home page. Type part of a first or last
name (two letters at least) and it lists matching students with their **year
and school email**, with buttons to copy the address or start an email. You can
narrow it to one year. "sam t" finds Sam Taylor; up to 20 matches show at once.

- **Students only** — staff are never listed.
- **It needs your school login**, the same one the timetable uses. Without it
  the page asks you to sign in, and the server refuses the search anyway.
- It only ever returns the matches for what you typed, never the whole school.

**Class lists no longer include the teacher.** The list under a lesson is just
the students.

## Offline

The site now installs a small background worker the first time you open it, so
it opens without a network — on the bus, on bad school wifi, or when the phone
says it is offline. Pages you have opened before come back from the cache, and
your timetable is the copy already saved on the device.

- **Pages always try the network first**, so you are never shown an old build.
  The cache only steps in when the network does not answer.
- **Nothing personal is cached by the worker.** Timetables, marks, settings and
  leaderboards always come from the network; they are never written into a
  shared cache.
- If anything ever goes wrong with it, open **/sw-off** on the site. That
  removes the worker and deletes every cached file, and the site goes back to
  behaving exactly as it did before.

## If the timetable shows the wrong week

The school's system still reports the cycle as starting in **February 2025**, and
the A/B week is counted forward from there — through every school holiday — so it
can end up a week out.

Open **Settings → Cycle week** and press the week it really is today. That
correction is remembered and follows you to your other devices, and it fixes the
"now" and "next" panels as well as the grid.

(The ‹ › arrows beside the week name only change which week you are *looking at*.
The setting is what tells the page which week it actually is.)

## Moderator: rename someone

On the moderator page's Signed-in users tab, **Rename** sets the name a person is
shown as everywhere (leaderboards, Tetris, forum, calendar, shared decks, Daily).
Leave the name empty to go back to the one from their email. Nothing already
stored is changed, so removing a name puts everything back. It needs one table:

```sql
create table name_override (
  email      text primary key,
  name       text not null,
  updated_at timestamptz not null default now()
);
```

You can also name someone **before they have ever opened the site** — the link
under the heading, *Name someone who hasn't opened it yet*, asks for their school
email and a name. They sit on the roster marked "not yet" until they sign in, and
the name is already waiting on their first score, post or Daily result.

Until the table exists, the site behaves exactly as before and Rename explains
that the table is missing.

## Moderator: turning weekly leaderboards off

On the moderator page there is now a **Site settings** tab, with one switch:
**Weekly leaderboards**. Turn it off when there isn't the traffic to fill a
weekly board.

With it off, every page shows the all-time board only and the weekly / all-time
toggle disappears: the leaderboard under each game, the Leaderboards page, the
Tetris Sprint board and the moderator page itself. Scores still go to the weekly
boards the whole time it is off, so turning it back on brings them all back.
Nothing is ever deleted either way.

Only the owner (`OWNER_EMAIL`) can change it, and it applies to the whole site
for everyone, whoever opens it, because it lives on the server rather than in
your browser. Other people see the change within a minute, on their next page
load. It needs one table:

```sql
create table site_setting (
  key        text primary key,
  value      text not null,
  updated_at timestamptz not null default now()
);
```

Until the table exists, weekly boards stay on exactly as before and the switch
explains that the table is missing.

## Revision: reset one subtopic's progress

Under the questions in every revision subject there's a **Reset progress…**
link. It lists every subtopic with what's saved for it ("6 correct · 3 yellow ·
3 to review"), each with its own **Reset…** button. Subtopics with nothing saved
have the button greyed out.

Pressing Reset doesn't wipe anything yet. It opens a second screen that says
exactly what will go and what won't:
- how many questions go back to grey, and how many of those are green, yellow
  and red
- the seen/missed record that decides how often they come back
- the next test's starting guess for that subtopic
- what's kept: every other subtopic, your streak and best streak, your test
  scores and reports, and your question goal if you have one
- that it also clears on your other devices, since progress syncs

Cancel is the button that's focused, so Enter can't wipe anything by accident.
After a reset you can **Undo** it until you close the box.

## Year 11 and Year 12

The revision page now has a **Year 11 / Year 12** switch. Year 11 keeps all six
subjects and all your progress exactly as before; Year 12 is the HSC content,
kept separately so the two never mix. It opens on Year 12 from Term 4 of Year 11
(when the HSC course starts), and remembers whichever you pick.

Which syllabus each Year 12 subject follows, for the 2027 HSC:

| Subject | Syllabus | Why |
|---|---|---|
| Maths Advanced, Ext 1, Ext 2 | Mathematics 11–12 (2024) | first HSC exam 2027 |
| English Advanced | English 11–12 (2024) | first HSC exam 2027 |
| Physics | Physics Stage 6 (2017) | the new one is first examined 2028 |
| Chemistry | Chemistry Stage 6 (2017) | the new one is first examined 2029 |
| Engineering Studies | Engineering Studies Stage 6 (2011) | no replacement announced |

Questions are written to the syllabus in HSC style. Nothing is copied from a
past paper, a trial paper or a marking guideline.

### Maths Advanced (Year 12)

All seven focus areas of the 2024 syllabus, with generated questions, so they
never run out:

- **Graphs & modelling** — transforming trig functions, modelling with functions
- **Sequences & series** — arithmetic, geometric, limiting sums
- **Differential calculus** — chain, product and quotient rules; e^x, ln x and trig
- **Integral calculus** — antiderivatives, definite integrals and area, the trapezoidal rule
- **Applications of calculus** — stationary points, optimisation, motion
- **Random variables** — discrete, the normal distribution, continuous
- **Financial mathematics** — compound interest, annuities and loans

### Maths Extension 1 (Year 12)

All six Year 12 focus areas of the 2024 syllabus, plus a module for the Year 11
Extension 1 content the HSC paper still examines:

- **Proof by induction** — sums, divisibility, and spotting a proof with no base case
- **Vectors** — 2D and 3D, dot products and projections, projectile motion
- **Inverse trig functions** — exact values, domain and range, symmetry
- **Further calculus skills** — integration by substitution, inverse trig calculus, double angles
- **Further applications** — differential equations, related rates, areas and volumes
- **Binomial & sampling** — Bernoulli, binomial, the sampling distribution of the mean
- **Year 11 in the HSC** — polynomials, inverse and parametric functions, further
  trigonometry, the binomial theorem

For reference, the Extension 1 HSC paper is 70 marks in 2 hours (plus 10 minutes
reading): ten multiple-choice marks, then 60 marks over four long questions.

Projectile questions state the value of g they use rather than assuming one.
Typed answers now also understand lengths and times, so **4.52 s**, **4.52**,
**1.5 km** and **1500 m** all read the same, while a length typed on a question
asking for a time is still marked wrong.

### Maths Extension 2 (Year 12)

All five Year 12 focus areas of the 2024 syllabus:

- **The nature of proof** — language and notation, inequalities, further induction
- **Further work with vectors** — vectors in 3D, lines in space, spheres
- **Complex numbers** — arithmetic and conjugates, modulus and argument,
  de Moivre and roots, curves and regions on the Argand diagram
- **Further integration** — by parts, partial fractions, other techniques
  (completing the square, trigonometric substitution, the t-formulae)
- **Mechanics** — simple harmonic motion, resisted motion, acceleration as a
  function of displacement

The Extension 2 HSC paper is 100 marks in 3 hours (plus 10 minutes reading):
ten objective-response marks, then 90 marks of longer questions.

Arguments are asked for in **degrees**, and the principal range (−180° < θ ≤ 180°)
is stated in the question, so there is never any doubt about which answer is
wanted.

### Mock HSC

A new **Mock HSC** card sits with the Year 12 subjects. Pick a paper and it
builds a fresh one in the shape of the real thing:

| Paper | Marks | Working time | Reading | Section I | Section II |
|---|---|---|---|---|---|
| Mathematics Advanced | 100 | 3 hours | 10 min | 10 multiple choice | 90 marks, six questions |
| Mathematics Extension 1 | 70 | 2 hours | 10 min | 10 multiple choice | 60 marks, four questions |
| Mathematics Extension 2 | 100 | 3 hours | 10 min | 10 multiple choice | 90 marks, six questions |

- **Reading time** comes first: you can read the whole paper but not write. The
  working clock starts when reading ends, or when you press **Start writing** —
  skipping reading never gives you extra writing time.
- **Exam conditions** runs the clock down and sends the paper to marking when it
  hits zero. **No timer** is the same paper with the clock off.
- Write your working **on paper**, as you would in the exam. The boxes are for
  your answers and anything you want to look at again when marking.
- **Section I is marked for you**, with the right answer and the reason shown.
- **Section II you mark yourself** against criteria worth one mark each, written
  the way a marking guideline is. Tick what your working earned — the total
  updates as you go.
- The report gives the raw mark, the split between sections, how each focus area
  went, and which two or three are worth a practice session.
- Leaving mid-paper keeps it: the card offers to carry on where you left off.

**Only raw marks.** Nothing here predicts a band, because a raw mark only
becomes a band once NESA aligns the whole state's marks.

### Physics (Year 12)

Modules 5 to 8 of the 2017 syllabus — the one the 2027 HSC examines, since the
2025 replacement is first examined in 2028:

- **Advanced mechanics** — projectile motion, circular motion, torque and work,
  gravitational fields
- **Electromagnetism** — charges in electric fields, the motor effect,
  induction, transformers
- **The nature of light** — the spectrum and spectra, the wave model, the
  quantum model, special relativity
- **Universe to the atom** — the origin of the elements, the structure of the
  atom, the nucleus, deep inside the atom

Physics keeps **g = 9.8 m s⁻²** (only Engineering uses 10), and every question
that needs it says so. Answers in joules now read **eV, keV and MeV** as well,
so "3.2 × 10⁻¹⁹ J" and "2 eV" are both accepted where they mean the same thing.

Its **mock paper** is 100 marks in 3 hours with 5 minutes reading: Section I is
20 multiple-choice marks and Section II is 80 marks over sixteen separately
numbered questions worth 2 to 8 marks, with the longest ones carrying extended
responses and their marking criteria.

### Chemistry (Year 12)

Modules 5 to 8 of the 2017 syllabus (its replacement is first examined in 2029):

- **Equilibrium & acids** — equilibrium and Le Chatelier, the equilibrium
  constant, solubility equilibria
- **Acid/base reactions** — pH and strong acids, weak acids and K<sub>a</sub>,
  titration, conjugates and buffers
- **Organic chemistry** — naming and isomers, organic reactions, properties and
  intermolecular forces, polymers
- **Applying chemical ideas** — inorganic analysis, organic analysis (IR, NMR,
  mass spectrometry), synthesis and design, quantitative analysis

Chemistry has the same mock paper shape as Physics: 100 marks, 3 hours, 5
minutes reading, 20 multiple-choice marks and 80 marks of written answers.

### Engineering Studies (Year 12)

The four HSC modules of the 2011 syllabus, plus the parts that run through all
of them:

- **Civil structures** — materials, beams and trusses, structure types and
  loads, history and society
- **Personal & public transport** — materials, vehicle mechanics, electrical
  systems, history and society
- **Aeronautical** — forces in flight, materials, performance, history and
  society
- **Telecommunications** — systems and signals, electronics, materials
- **Across the course** — engineering drawing, the profession

Engineering takes **g = 10 m s⁻²** throughout, as the course does — a test
checks it, so a stray 9.8 cannot creep in. Its mock paper is 100 marks in 3
hours with 5 minutes reading: 20 objective-response marks and 80 marks over
seven longer questions, with the four modules weighted roughly equally.

### English Advanced (Year 12)

Built around the set texts being studied, with no mock exam — marking an essay
against criteria is not something this site can do honestly.

- **Techniques & effects** — name the technique, then say what it *does*, which
  is where the marks actually are
- **Thesis & paragraphs** — pick the strongest thesis for a question, spot a
  topic sentence that is really just a label, and get the order of an analytical
  paragraph right
- **Unseen texts** — extracts with the questions the unseen section asks
- **Texts and human experiences** — Gwen Harwood
- **Textual conversations** — *The Prince* and *Julius Caesar*
- **Critical study** — *Warlight*
- **The craft of writing** — stronger and weaker sentences, narrative terms,
  and what a reflection statement has to do

**On quoting.** Harwood and Ondaatje are in copyright, so nothing of theirs is
reproduced — those questions are about form, structure, recurring concerns and
context, which is what the modules ask about anyway. Shakespeare and Machiavelli
are out of copyright and are quoted freely, and every unseen extract is out of
copyright too, which is why it can be printed in full with its attribution.

Questions are generated, so no two papers are the same, and the long-response
questions come with model answers. Nothing is taken from a past paper, a trial
paper or a marking guideline — the published examination specifications set the
shape, and the questions are written for this site.

## Revision progress: its own storage, and spaced repetition

**Where progress lives.** Every question you answer is remembered separately,
which for Chemistry alone is about 1,350 questions (~56 KB) and for all the
Year 11 subjects about 86 KB. That was riding in the same settings blob as your
theme and your calendar preferences, which the server refuses over 100 KB — and
one refusal stops *everything* syncing. Each subject now has its own row
instead. It needs one table:

```sql
create table revision_progress (
  email      text not null,
  subject    text not null,
  data       jsonb not null default '{}',
  updated_at timestamptz not null default now(),
  primary key (email, subject)
);
```

Your existing progress moves across by itself the first time you open a subject,
and is taken out of the settings blob. Nothing is lost. Until the table exists,
progress is kept on the device you are using and uploads once you create it.

Two devices now **merge** rather than overwrite: for each question, whichever
device answered it more recently wins. Practice also opens instantly and works
with no connection, since the device keeps its own copy.

**Spaced repetition.** Practice used to pick by how wrong you had been, with no
sense of time, so something you got right an hour ago was as likely as something
from a month ago. Each question now has a date it is next worth asking:

| Right in a row | Comes back after |
|---|---|
| Missed | the same day |
| 1 (yellow) | the same day, to confirm it |
| 2 | 3 days |
| 3 | a week |
| 4 | 16 days |
| 5 | 35 days |
| 6+ | 2 months |

Practice puts questions you have never seen first, then ones you got wrong, then
whatever is due, longest-overdue first. Anything still resting drops to the
back, so a session spends its time on what you are closest to forgetting. A
question you keep missing still comes back the same day, as before.

## Phones and tablets

The whole site now works on a phone. On a computer nothing looks or behaves any
differently: every change is either limited to narrow screens or only switched on
for touch screens (a laptop with a touchscreen still counts as a computer).

- **Timetable:** your name and the Settings/Home buttons share the top line,
  Now and Next get the full width, and the five day buttons fit without scrolling.
- **Home** and **Revision** show two tiles a row.
- **Tetris** has on-screen buttons (move, rotate both ways, hold, soft drop, drop).
  Hold ◀ or ▶ to slide, and tap the board to rotate. The board is about half as
  wide again as before on a phone, with the stats moved underneath it.
- **Snake:** swipe on the board or use the arrow buttons; tap the board after a crash.
- **2048:** swipe. The board shrinks to fit a narrow screen instead of the tiles
  running off the grid.
- **Minesweeper:** hold a square to flag it (Flag mode still works too).
- **Reaction**, the tutorials and the game instructions say "tap" instead of
  "click" or "press R".
- **Revision:** long answer options get a row each instead of being squeezed
  into two columns. The score chart's tooltip stays up after you tap a point.
- **Moderator page:** names get their own line in the Signed-in users list
  (before, they were squeezed down to nothing).
- **Calendar:** the start and end times fit inside the new event box.
- **iPhone and iPad:** tapping a text box no longer zooms the page in.

## Typed answers: units and formatting don't cost marks

Questions where you type a number (moles, mass, concentration, gas volume, cell
potential, heat, ΔH, ΔG, relative atomic mass, oxidation states, relative
velocity, and the Maths counting questions) now read the answer the way a
teacher would:

- **Any spacing or spelling of the unit:** `180g`, `180 g`, `180 grams`,
  `2.5 M`, `2.5 mol/L`, `2.5 mol L⁻¹`, `2.5 mol dm⁻³`, `-92 kJ mol-1`, `-92 kJ per mol`.
- **A different unit, converted:** `0.18 kg` for 180 g, `83.3 mmol`, `12 400 mL`
  for 12.4 L, `1100 mV`, `23 410 J` when the question asks for kJ, `-126 km/h`.
  A number with no unit is read in the question's own unit.
- **How the number is written:** `5,040` or `5 040`, `0,5`, `.5`, `1/12`,
  `8.33 × 10⁻² mol`, `8.33e-2`, the `−` minus sign the worked answers use,
  a leading `+`, and `n = 0.25 mol`.
- **Oxidation states:** `+3`, `3+`, `3`, `III`; `−2`, `2−`, `-II`.
- **Relative velocity:** `35 m/s left` counts as −35 m/s.
- Rounding to three significant figures always counts.

Still marked wrong: a wrong number, a wrong sign, a unit for a different kind of
quantity (`12.4 g` for a volume, or `0.5 mol` for a concentration), and hedged
answers like `720 or 5040`. When you get one wrong, the answer is now shown with
its unit ("Answer: 0.083 mol").

## Chemistry: more redox and galvanic cell questions

**Redox** used to ask only for an oxidation state, or whether a change in
oxidation number is oxidation or reduction. It now also asks, using 22 real
reactions:
- which element is **oxidised** or **reduced** in a full equation
- which reactant is the **oxidising** or **reducing agent**
- whether a reaction is **redox at all** (with neutralisation, precipitation and
  decomposition reactions as the "no" cases)
- which of two half-equations is the **reduction** (or the oxidation), and
  whether a single half-equation is an oxidation or a reduction.

**Galvanic cells** used to ask only for the cell potential or the anode. For the
same pairs of half-cells it now also asks:
- which metal is the **cathode**, and which electrode is **positive**
- at which electrode **oxidation** or **reduction** happens
- which **species** is oxidised or reduced (for example Cu²⁺, not Cu)
- the **half-equation** at the cathode or the anode
- which way **electrons** flow, which electrode **gains or loses mass**, and
  which way **anions and cations** move in the salt bridge
- the **balanced overall equation** (for example 2Al + 3Cu²⁺ → 2Al³⁺ + 3Cu).

Aluminium and nickel half-cells were added, using the NSW data sheet values,
and E° values are now printed signed to two decimal places (+0.80 V, −0.24 V).
Every answer comes with a note explaining it. Progress on the old questions carries over.

## First-run tutorials

The first time someone uses a part of the site, a short tutorial points at it:
one highlighted element and a caption. Tap anywhere, press Next, or hit Enter to
move on; Skip or Escape dismisses the rest.

| Where | Steps |
|---|---|
| Timetable | the email box, the current week, the week arrows, Settings, Home |
| Settings (either page) | the appearance picker, the buttons along the bottom |
| Home page | Settings, if the timetable hasn't already covered it |
| Games | one demonstration that the shelves scroll sideways |

Nothing appears until you are signed in. On the timetable it waits for a
timetable that actually loaded, so it never captions the sign-in screen, and it
starts straight after a first sign-in through that screen.

Each step is shown **once ever, per person, not per device**, so signing in on a
school computer doesn't replay them. Progress lives in a new table:

```sql
create table onboarding (
  email      text primary key,
  seen       jsonb not null default '[]',
  updated_at timestamptz not null default now()
);
```

Step ids are merged rather than replaced, which is what lets the Settings step be
offered from two places and still appear only once. Opening Settings yourself
counts as having found it, so the tutorial never appears afterwards.

**On the moderator page**, the Signed-in users tab now shows how far each person
got, as a small bar and an `n/8` count, with a total on the summary line. Useful
for telling "nobody can find it" apart from "nobody wants it".

## Text size actually does something now

The Text size slider under ⚙ → Access set a root font size, but every size on the
site was written in pixels, so nothing moved. All of them are now in `rem`, which
is the unit that responds to it. Rendering at 100% is unchanged.

The compact timetable also grows with the text: its cards are positioned by clock
time from JavaScript, so bigger type in a card of fixed height would simply
overflow. The pixels-per-minute figure is scaled by the setting instead.

## Plain is the default theme again

New visitors get Plain, and Plain sits before Classic in the appearance picker.
If you have already picked a theme, nothing changes.

### Revision games

- **Topic progress underlines removed** from the module/subtopic pills.
- **Goals for endless topics.** A procedurally-generated pool has no total to
  work towards, so the bar used to hide. Now it shows **"Set a goal"** — click it,
  type a target, and the bar fills with the questions you complete against it
  (green right, red wrong, grey remaining). Stored in `tt.rev_<key>_goal` /
  `_tally`, so it syncs. Finite topics are unchanged.
- **Skip on every question.** Reveals the answer and moves on, and deliberately
  **costs nothing** — no score change, no streak break, and nothing written to
  your history. That's the point: skipping honestly should beat guessing.
- **Idle nudge.** If a question sits unanswered for five minutes, a line appears
  beside Skip: *"No idea? Skipping costs you nothing — a wrong guess doesn't."*
  The timer is cleared as soon as you answer or skip.

## Chemistry, physics and engineering expanded from the class resources

Built from the KISS Chemistry PhotoMasters (Modules 1-4), the NSW Physics Stage 6
syllabus, and the Engineering Studies textbook (Engineering Fundamentals,
Engineered Products, Braking Systems, Biomedical). The textbook chapters are
scans with no text layer, so the technical pages were read as images; its
historical chronologies were deliberately reduced to the concept that matters -
"guarding moving parts" rather than who patented which lawnmower.

**New subtopics**

| Subject | Added |
|---|---|
| Chemistry M1 | Mixtures & separation - filtration, distillation, chromatography, decanting, separating funnel, centrifuging, plus allotropes and mixture/solution concepts |
| Chemistry M2 | **Balancing equations** (22 equations) and **Gas laws** (Boyle, Charles, combined, ideal) - both computed |
| Chemistry M3 | **Reaction rates** (collision theory, temperature, concentration/pressure, surface area, catalysts) and **Activity series** (generated from the reactivity order) |
| Chemistry M4 | **Energy & entropy** - activation energy, energy profiles, bond making/breaking, Hess law, entropy sign, Gibbs |
| Physics M3 | **Thermodynamics** - now "Waves & thermodynamics", covering temperature vs kinetic energy, thermal equilibrium, Q=mcDT, latent heat, conduction/convection/radiation and thermal conductivity Q/t=kADT/d. Waves gained standing waves, resonance, diffraction and the Doppler effect |
| Physics M4 | Solenoids, field shapes, conventional current, meters, emf and parallel plates |
| Engineering | **Machines & efficiency** (MA, VR, efficiency), **Stress & strain** (stress, strain, Young modulus, and the full tensile-test curve), plus an **Applications** module: Braking systems, Engineered products, Biomedical |

**Verification.** Every computed generator was checked by parsing the numbers back
out of its own question wording and re-deriving the answer - gas laws, machines,
stress/strain and thermodynamics all correct across 10,000 samples. All 22
balancing equations were verified by counting atoms on each side. Across 48,000
samples there were no errors and no broken multiple-choice. Every new subtopic has
21+ distinct questions; the computed ones are effectively unlimited (gas laws
2,563 / stress 1,433 / thermodynamics 676 / machines 476 observed).

Countable question totals are now chemistry 454, engineering 283, software 287,
physics 168, maths 42 - so a fully-completed history is roughly 45 KB against the
100 KB prefs cap. Worth re-measuring before the next big content push.

## Streak syncs across devices + a sound that keeps growing

- **The streak now follows you.** It was a session variable that vanished when you
  left the game; it's saved to `tt.rev_<key>_streak`, which rides the existing
  `tt.*` prefs sync, so it survives leaving a game and shows up on your other
  devices. Verified end-to-end: built a streak of 11, confirmed it reached
  `/api/prefs`, left the game and came back to find it restored with the bolt
  still fully charged. `score` deliberately stays per-session. (Per-question
  progress already synced — `tt.rev_<key>_hist` was never in `SYNC_SKIP`.)

- **Sync headroom checked.** Across all five subjects there are **857 countable
  questions**; a fully-completed history weighs **~31 KB** against the 100 KB cap
  `api/prefs.js` enforces (it returns 413 over that, which would break syncing
  entirely). Comfortable, but worth re-measuring if the question count doubles —
  packing the values, or hashing the keys, would take it to ~27 KB / ~12 KB.

- **The streak sound no longer tops out.** It used to climb a fixed eight-note
  ladder and then repeat the same shrill top note forever. Now the fundamental
  **cycles** through a pentatonic scale (C D E G A) and never climbs away; what
  grows instead is the **texture** — every five correct adds another voice: a
  fifth, then a root underneath, an octave shimmer, a major third to complete the
  chord, and a sub-bass. Every tenth adds a short rising flourish.

  Measured by standing in for `AudioContext` and recording what would be played:
  voices grow 1 → 3 → 5 → 6 as the streak climbs, and the **highest frequency ever
  produced is 1760 Hz**, down from 2638 Hz before — so it gets fuller rather than
  sharper, indefinitely.

## Streak feedback + progress bar in the revision games

One slim strip sits above the question card — bolt, bar, counts — and nothing
else moved, so the page looks the same as before with a bit more information.

**Streak.** A lightning bolt charges as the streak grows (`--drain` clip-path,
full at 8) and glows with a slow pulse once it's full. The sound climbs a
pentatonic ladder with the streak, picking up a fifth at 3 and an octave at 6, so
a long run genuinely sounds better than a short one. Break a streak of 3+ and the
bolt **shakes, flashes red and drains** while a descending sawtooth "power down"
plays (`SFX.discharge()`); breaking a short streak just gets the old blip, so it
only feels like a loss when there was something to lose.

**Progress bar.** Four states per question, which is also what the coloured dots
to the right count:

| Colour | Meaning |
|---|---|
| green | right, and never once got it wrong |
| yellow | got it wrong before, came back later and got it right |
| red | last attempt was wrong — still to review |
| grey | not tried yet |

`hist[sig]` grew from `[seen, wrongness]` to `[seen, wrongness, lastOk,
everWrong]`. The first two still drive the spaced-repetition picker; the last two
drive the colours. Entries saved before this only have two slots and are migrated
as they're read, so nobody's history resets.

**Knowing the total.** A bank knows its own size. A keyed generator is *sampled*
until it stops producing new keys (`keySpace()`), which is exact for curated
content. A purely procedural topic (fresh numbers each time, no key) isn't
countable, so it contributes nothing and the bar **hides itself** when the whole
pool is like that — e.g. picking only "Equations of motion" or "Number systems".
Sampling is cached in a module-level `KEYSPACE` map, not on the topic objects
(those are rebuilt every time a game opens), so it costs ~170 ms once per page
load and nothing thereafter.

**Topic progress.** Every module and subtopic pill carries a thin green underline
showing how much of it is green-or-yellow, so a fully revised topic reads at a
glance without adding any clutter.

The microstructure diagram questions were given keys as part of this, so they're
counted in the bar *and* tracked by the spaced-repetition picker like everything
else (engineering now totals 200 questions).

## Live syntax checking + a bigger code editor

- **Bigger editor.** The write-code textarea went from 132px to **260px** tall
  (320px on screens wider than 900px), and it still drags to resize.
- **Live syntax check**, like the exam environment provides. As you type
  (debounced ~450ms) the code is compiled — never executed — and a line under the
  editor shows either **"✓ No syntax errors"** or the actual Python message, e.g.
  *"✗ expected ':' (line 1)"*, *"✗ '(' was never closed (line 1)"*, or even
  *"✗ invalid syntax. Maybe you meant '==' or ':=' instead of '='? (line 1)"*.

  It uses `compile(src, '<answer>', 'exec')` in the existing Pyodide worker, so it
  catches `SyntaxError`, `IndentationError` and `TabError` and nothing else. **A
  logic error compiles perfectly well and is not caught** — confirmed in testing
  that `return n % 2 == 1` for `is_even` reports no syntax errors, as does a
  reference to an undefined name (that's a runtime error). The wording is
  deliberately "No syntax errors" rather than anything implying the answer is
  right; only pressing **Check** decides that, by running the test cases.

  It stays quiet when the box is empty, when Pyodide hasn't finished loading, and
  if Pyodide can't load at all — the fallback path is unaffected.

## Software rebuilt on the NSW Software Engineering syllabus

**Bug fixed — ambiguous distractors.** "Which OOP idea does this show?
`class Dog(Animal):`" offered both *Inheritance* (the intended answer) and
*Class* — and `class Dog(Animal):` genuinely **is** a class definition, so the
question was unfair rather than wrong. Each term row now carries a **`bad`** list
of terms that would also be a fair answer for its example, and those are never
offered as distractors. Verified: across 177 `class Dog(Animal):` questions, zero
offered *Class* or *Generalisation*, and zero `bad` distractors appeared in 12,000
samples of the OOP and paradigm generators.

**Content re-aimed at the course.** Some of the old material (event-driven,
declarative and structured paradigms) was extracurricular. The Software game now
follows the three Year 11 modules from the class notes:

| Module | Subtopics |
|---|---|
| **Fundamentals** | Development steps (incl. Waterfall vs Agile) · Algorithms (sequence/selection/iteration, divide and conquer, backtracking, pseudocode, desk checking, procedures vs functions) · Data types & structures (incl. data dictionary, arrays, records, trees, stacks, hash tables, sequential files) · Number systems (binary/decimal/hex and two's complement) · Testing & debugging (error types, test data, breakpoints/watches/stepping, unit/subsystem/system, black/white/grey box) |
| **OOP** | Key features (objects, classes, encapsulation, abstraction, inheritance, **generalisation**, polymorphism, message passing) · Paradigms (OOP, procedural, imperative, functional, logic) · Design & quality (task definition, top-down/bottom-up, **facade pattern**, agility, class/DFD/structure diagrams, stubs, clear mainline, version control, QA) |
| **Mechatronics** | Hardware & sensors (microcontroller vs CPU, instruction set, opcodes, address/data registers, motion and light sensors, hydraulic actuators, end effectors, grippers) · Control systems (open vs closed loop, feedback, degrees of freedom, motion constraints, autonomous control, diagnostic data, wiring diagrams, prototypes, simulations, unit tests) |
| **Read code** | Predict output (unchanged) |
| **Write code** | Easy / Medium / Hard, executed by Pyodide (unchanged) |

**Generalisation** was missing entirely and is a syllabus dot point — it's in now,
with `bad` marking it against Inheritance so the two are never offered together.

Distinct questions per subtopic: 20–36, plus number systems which is fully
computed (1100+ observed). All answered both ways — definition→term and
term→definition — with a third "which does this example show?" direction where the
example is unambiguous.

Phrasing note: the term→definition direction asks "Which of these best describes
**X**?", which stays grammatical for every entry ("What is Refinement diagram?"
did not).

## Show answer works after a correct answer too

On a write-code question the **Show answer** button used to be disabled once you
answered, and a correct answer never displayed a sample — so there was no way to
compare your version with a worked one. Now:

- Answer **correctly** → "✓ Correct" with the sample still hidden, and **Show
  answer stays enabled**. Clicking it drops a sample solution underneath; the
  button then disables so it can't be added twice. **Your score is untouched** —
  revealing after you're already right costs nothing.
- Answer **wrongly** (or give up before answering) → the sample appears straight
  away as before, and the button is disabled since there's nothing left to show.

`revealAnswer()` inserts a single `<pre class="rvans">` above the note and is
idempotent, so the sample can never appear twice. Multiple-choice and numeric
questions are unaffected — they have no Show answer button and already reveal the
answer when you get one wrong.

## Write-code answers are actually executed (Pyodide)

Write-code answers are now **run for real** against the task's test cases instead
of being pattern-matched, so correctness is judged by behaviour.

- **`pyworker.js`** (new, project root) is a Web Worker that loads **Pyodide
  0.26.4** from jsdelivr. A worker rather than the main thread for two reasons:
  the runtime is a ~10 MB download, and a student's `while True:` would otherwise
  freeze the tab — in a worker we just `terminate()` it. Student code runs inside
  Pyodide's sandbox with no DOM, network or page access; `input()` is stubbed from
  the task's `stdin`, and `print()` output is captured into `OUT`.
- Each task carries a **`check`**: Python assertions run after the student's code
  in the same namespace, with messages that name the failing case. A wrong answer
  now reads *"AssertionError: is_even(7) gave True"* rather than "Not quite".
- Pyodide is **pre-warmed** when a write-code question renders, so the download
  overlaps with typing. First check shows "Starting Python — the first run
  downloads it…", later ones "Running your code…". It booted in ~2 s on a warm
  connection.
- **Timeout**: 12 s once loaded (120 s while still downloading). An endless loop is
  killed and reported as *"is there a loop that never ends?"*; the worker is
  respawned for the next attempt.
- **Fallback**: if Pyodide can't load (offline, CDN blocked at school) the old
  `need`/`any` pattern check still grades, and says so in the feedback. `ban`
  still runs first either way, so "without `max()`" tasks stay honest.
- Grading is async now, so `revGame` gained a `checking` flag: Enter won't skip
  past a result that is still being computed, and the question isn't marked
  answered until the run returns.
- Two fixes found while testing: pressing Enter with focus **outside** the code box
  used to submit a blank answer and burn the question — code answers now submit
  only on **Ctrl/Cmd+Enter** (plain Enter is a newline, as it must be), and a blank
  answer no longer consumes the question at all.

Verified: all 27 model answers pass when executed; 25 hand-written cases behave,
including ones **pattern matching got wrong** — `is_magic` that only checks rows,
`largest` using `max(xs[1:])`, `is_even` that always returns `True`, and a `Dog`
that inherits without overriding are all now correctly rejected, while a
`Counter`-based word count, a `while` loop, and both if/else orderings pass.
Bans, empty input and the infinite-loop timeout all behave.

Deploy: ship `games.html` **and the new `pyworker.js`** (a static root file — not
an API route). No table or env changes.

## Write-code checker accepts any valid approach

**Bug:** a correct `is_even` written with `if n % 2 == 0: return True else: return
False` was marked wrong. The checker's `need` list meant *every* pattern must
appear, which pinned each task to one specific implementation — so any other
valid way of writing it failed.

**Fix:** tasks now describe several acceptable approaches rather than one.

```js
need — parts every valid answer must have (the signature, a return, …)
any  — a list of alternative approaches; ANY ONE fully matching passes
ban  — patterns that defeat the exercise (max() in "find the largest without max()")
```

So `return n % 2 == 0`, `return not n % 2`, and both if/else orderings all pass,
while `return n % 2 == 1` and a renamed function still fail. The same widening was
applied across every task: `largest` accepts `max()`, a loop or `sorted()`;
`count` accepts `len()` or a counting loop; `backwards` accepts slicing,
`reversed()` or a loop; the range loop accepts `while`; `evens` accepts a
comprehension or an append loop; `count_words` accepts `{}`, `dict()`, `.get()`,
`setdefault` or `Counter`. `ban` keeps the "no `sum()`" and "no `max()`" tasks
honest, and `bubble_sort` now rejects `sorted()`.

Regression: 28 cases covering alternative-but-correct answers and wrong answers
all behave, and all 27 model answers still pass their own checkers.

**Known limit:** this is pattern matching, not execution — there's no Python
interpreter in the browser. It can still accept a wrong answer that happens to
contain the right pieces. If that becomes a problem the honest fix is running the
code for real (Pyodide), which would work on Vercel but costs a multi-MB download.

## Header and home-page tidy-up

- **Settings gear everywhere, no separate dark-mode button.** Games, Notes and
  Resources had a light/dark toggle in the top right; they now have the same
  **Settings** gear the home page uses. Dark mode hasn't gone — it's the
  **Dark mode** button at the bottom of the Settings dialog, alongside skins,
  Access and Display. Those three pages now load `settings.css` + `settings.js`
  (the script goes at the end of `<body>`; it wires itself to `#themebtn` on load).
  The home page's duplicate toggle was removed too, so every page has just the gear.
- **Plain Home / Timetable buttons.** The 🏠 and 🗓️ emoji (and the `⌂` / `←`
  glyphs Notes used) are gone from the top-right buttons on every page.
- **What's new is a plain bulleted list** — no emoji, no card widgets, just dot
  points under the heading.

The timetable page (`index.html`) was left alone: it already had the gear, has no
Timetable button, and its Home button is icon-only, so stripping the glyph would
leave a blank button.

Client-only — ship `games.html`, `notes.html`, `resources.html`, `home.html`, `site.css`.

## Enter drives the revision games

**Enter now does the obvious thing**: the first press **checks** your answer (so
you see whether you got it wrong), and the next press acts as **Next** and moves
you on. It also starts a game from the topic-picker screen.

Per answer type:
- **Typed number** — Enter checks, Enter again advances.
- **Multiple choice** — there's nothing to check until you pick an option, so Enter
  does nothing before you answer and advances afterwards.
- **Write code** — a plain Enter still inserts a **newline** (you're writing
  Python), so **Ctrl/Cmd+Enter** checks there; once checked, Enter advances.

Implementation note: it's a single `keydown` listener on `document`, added in
`revGame` and removed by the cleanup function the game returns — so it can't stack
when you re-open a game (verified: a single Enter re-renders the question exactly
once after opening the same game four times). It handles the advance itself and
calls `preventDefault()` rather than relying on the focused Next button
activating, so one press always advances exactly once. A focused module/subtopic
pill keeps its own Enter so keyboard users can still toggle topics.

## Typed code, bigger question pools, Guess Who hint rollback

- **Guess Who hints rolled back for old days.** The varied hints described below
  turned out to describe the wrong person on puzzles that already existed, so
  **every puzzle dated on or before `LEGACY_UNTIL` (2026-09-12) now returns the
  original hint set, byte for byte** (`legacyHints()` in `api/_daily.js`). Only
  13 Sep onward uses the new tiered hints. Two underlying bugs were fixed:
  - **Subject hints could belong to someone else.** Asking the school API for
    another student's timetable *as the server account* can hand back the server
    account's own. `studiesOf()` now **proves** the timetable is the target's — it
    takes a class code off that timetable and checks the target is on that class's
    roster — and only then stores `verified: true`. `buildHints` ignores subject
    and teacher hints unless that flag is set, so an unverifiable read silently
    falls back to name hints instead of lying. Puzzles already stored with
    unverified subjects are ignored too, since they have no flag.
  - **False "double letter".** `first + last` was tested as one string, so
    "Ada Adams" reported a double letter from the a-A join. Each name is checked
    separately now.

- **Software rebuilt around typing real code.** Three modules — **Read code**
  (predict output), **Write code** with **Easy / Medium / Hard** subtopics, and
  **Paradigms & OOP**.
  - Write-code questions give you a **textarea** (Tab indents, Ctrl/Cmd+Enter
    submits) and you type actual Python. There is no interpreter in the browser,
    so each task lists the key parts a working answer must contain and those are
    matched against a **normalised** version of what you typed — whitespace, quote
    style, comments and most variable names are free. The model answer is always
    shown afterwards, and there's a **Show answer** button. 27 tasks: 10 easy
    (loops, simple functions), 10 medium (classes, constructors, methods,
    accumulator loops), 7 hard (magic square, palindrome, FizzBuzz, bubble sort,
    inheritance with overriding, word frequencies).
  - **Paradigms** (8: OO, procedural, functional, logic, event-driven,
    declarative, imperative, structured) and **OOP concepts** (10: encapsulation,
    abstraction, inheritance, polymorphism, class, object, method, attribute,
    constructor, overriding), each asked three ways — definition→name, name→
    definition, and "which does this code show?".

- **Far more questions per topic.** Topics were looping after a handful of
  questions. Facts now live in small curated tables and generators ask about them
  from several angles in both directions, with distractors drawn from the same
  table so every wrong option is plausible. Measured distinct questions per
  subtopic (4000 samples each):

  | Subtopic | Distinct |
  |---|---|
  | Engineering — carbon steels / cast irons | 44 each |
  | Engineering — heat treatment | 48 |
  | Engineering — carbon & pearlite | 71 |
  | Engineering — phases / properties | 20 / 24 |
  | Physics concepts (per module) | 28–36 |
  | Maths concepts | 42 |
  | Software — paradigms / OOP | 24 / 30 |
  | Chemistry — naming / solubility / shapes | 30 / 30 / 24 |
  | Chemistry — electron config / reaction types / empirical / limiting | 20 / 20 / 20 / 13 |

  Chemistry's numeric generators (moles, calorimetry, Gibbs, dilution) were
  already procedural and effectively unlimited; their data tables were widened too
  (bond energies 3→8 reactions, enthalpy of formation 3→8).
  Write-code is deliberately smaller (10/10/7) — each task takes minutes, not seconds.

- **Home page:** a **What's new** list (shareable flashcards, the revision
  quizzes, free textbooks) sits above the forum.

Deploy: ship `games.html`, `home.html`, `site.css`, redeploy `api/_daily.js` and
`api/daily.js`. No table changes, and no puzzle is regenerated or altered.

## Forum, moderator user list, Guess Who hint overhaul

- **Home-page forum.** New `api/forum.js` + a `forum` section on `home.html` (below
  the four tiles): post a thread, reply to one, relative timestamps, delete your own
  (the `OWNER_EMAIL` account can delete anything; deleting a thread takes its replies).
  Same verified-email identity as everything else — emails are never returned, the
  display name is derived server-side. **Needs a new table:**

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

- **Moderator user list.** The Admin game opens on a new **Signed-in users** tab:
  everyone who has used the site, with their last-seen time and how many
  scores / dailies they have. Served by `GET /api/leaderboard?users=1`, gated to
  `OWNER_EMAIL`. It unions `prefs` (a row appears the first time someone's settings
  sync after login — the closest thing we have to a sign-in log) with `game_score`
  and `daily_result`. Read-only; it never writes.

- **Guess Who hints are no longer a fixed order.** Both the daily and the practice
  game now group hints by how much they give away (vague → medium → strong →
  nearly the answer) and **shuffle within each tier**, so the order is fresh every
  time while the giveaways still land last. The full-name reveal is held out of the
  shuffle and is always the final hint. The vocabulary is much wider — vowel counts,
  whole-name length, double letters, vowel/consonant starts, alphabet half, name
  endings, initials — on top of the original lengths and first letters.
  - The **daily** seeds its shuffle from `date:year`, so the order changes day to
    day but is identical for everyone in the year all day (the Wordle property).
  - It also now gives **real content hints** — *"They take Drama"*, *"One of their
    teachers is Mr Nguyen"* — by reading the target's own timetable at generation
    time (`studiesOf()` → `fetchAsOwner('/api/timetable/<email>')`) and storing
    `subjects`/`teachers` on the puzzle.
  - **Existing puzzles are untouched.** Hints are recomputed from the stored target
    on every read, and older rows simply have no `subjects`, so those hints are
    skipped. No puzzle is regenerated and no answer ever changes.
  - **My grade / Whole school** in the practice game used to have no class data, which
    is why they only ever gave name shapes. `withClassInfo()` now folds the
    shared-class pool into those pools, so they can say *"They take PDHPE"*,
    *"They are in 2 of your classes"* and *"They have a class with A Smith"*.
  - A round is ~9 hints (was 7).

- **Microstructure diagrams redrawn** to match the study guide: a **Voronoi grain
  tessellation** clipped to the circular field, with per-colony hatch directions
  drawn as real clipped lines (hatching = pearlite, solid fill = graphite), a pale
  cementite network for hypereutectoid, and spaced flakes / nodules / rosettes.
  Grains come from a seeded PRNG so each kind always looks the same.

- **Home page tidied:** the footer ("Theme follows you across every page." and
  "Back to timetable →") is removed.

Deploy: ship `games.html`, `home.html`, `site.css`, redeploy `api/forum.js`,
`api/leaderboard.js`, `api/_daily.js`, `api/daily.js`, and create the `forum_post`
table. No existing data is touched.

## Physics/Maths concept questions + steel microstructure diagrams

- **Keyed concept questions for Physics and Maths.** Each Physics module gained a **Concepts**
  subtopic (`PHYS_KIN`/`PHYS_DYN`/`PHYS_WAVE`/`PHYS_EM` — vectors vs scalars, Newton's laws, wave
  types, Ohm's law, series/parallel, EM spectrum order, …) and Maths gained a **Concepts** topic
  (`MATH_CONCEPTS` — power/sum rules, why "+ C", nPr vs nCr, graph-transform directions). These are
  curated MC banks, so — like the chemistry/engineering banks — they get the spaced-repetition bias
  (unseen-first, revisit-if-wrong, no back-to-back). The numeric generators in those subjects are
  unchanged; the concept banks sit alongside them.
- **Steel & cast-iron microstructure diagrams.** New `microSVG(kind)` draws schematic
  microscope-field diagrams following the guide's convention (**hatching = pearlite, solid dark =
  graphite**): low/medium/eutectoid/hypereutectoid steel and grey/nodular/white/malleable cast iron.
  Eight "identify this microstructure" questions in the Steels and Cast-irons banks embed the SVG in
  the prompt. They're inline SVG using theme tokens (`--panel`/`--muted`/`--text`/`--line`), so they
  render correctly in light and dark skins. `rosette()` draws the temper-carbon clusters.
- Verified in-browser: all concept banks materialise cleanly (answer among four distinct options),
  all eight diagrams render and are distinguishable in both light and dark, and every revision game
  still runs with no errors and no back-to-back repeats.

Client-only — ship `games.html`.

## Engineering materials content + spaced-repetition selection

- **Engineering revision rebuilt from the study guide.** The Engineering game now has five
  modules — **Steels, Cast irons, Heat treatment, Structure & properties, Mechanics** — each split
  into selectable subtopics, with ~72 curated multiple-choice questions drawn from the Year 11
  Engineering Studies "Materials & grain structure" guide (plain-carbon steels and their carbon
  ranges/uses, eutectoid & pearlite, grey/nodular/white/malleable cast irons, full & process
  annealing, normalising, quench hardening, tempering, carburising, nitriding, induction hardening,
  the ferrite/cementite/austenite/pearlite phases, and the property definitions + stress–strain
  curve). Content lives in curated banks (`STEEL_LM`, `IRON_GN`, `HEAT_QT`, `STR_PH`, …) rather than
  numeric generators, so the wording is exam-accurate; all 72 were auto-checked (answer present, four
  distinct options).
- **Spaced-repetition question selection (all revision games).** The engine used to pick a topic and
  a question at random, so the same one came up often. Now `revGame` keeps a per-game history
  `tt.rev_<key>_hist` (`{sig: [seen, wrong]}`, persisted and synced) plus an in-session `recent`
  list. `nextQ` picks a **subtopic fairly** (every subtopic, including procedural ones, gets airtime)
  then biases **which question within it** toward ones you've **never seen** (big boost) or **got
  wrong** (revisit boost), while decaying ones you keep getting right. A recent-window (capped just
  below the pool size) guarantees **no back-to-back repeats** even in a small subtopic. Curated
  questions carry a stable `key` (bank index, or an explicit `key:` on the chem/software generators)
  so this works across sessions; purely numeric generators stay fresh via new numbers each time.
  Verified in-browser: a 7-item subtopic shows all 7 before any repeat with 0 back-to-back; a
  whole-topic run stays varied and now includes the procedural Mechanics questions.

Client-only — ship `games.html`.

## Scroller edge-fades → clean clip + full revision syllabus

- **Scroller edges.** Cards **just hard-clip at the page edge** — no fade overlay (an earlier
  edge-fade experiment was cut; the little white fade looked worse than a clean clip). The row still
  lives in a `.gamesecrow` wrapper whose negative margins make it full-bleed so tiles clip right at
  the page edge, and its padding keeps the card shadows from clipping into a dark rectangle.
- **Hover no longer clips.** Cards used to grow their shadow on hover, which clipped back out of the
  padded row. They now **lift** instead — `.gamerow .gamecard:hover{transform:translateY(-6px)}` with
  the normal `--shadow` — staying inside the row's padding (bumped to 28/32px). No visible scrollbar
  on any skin (`scrollbar-width:none` + `::-webkit-scrollbar{display:none}`).
- **Revision tab filled out.** All revision games run through the same `revGame(host, opts)` engine,
  which now supports **modules with selectable subtopics**: a module pill row plus a subtopic
  multi-select row (at least one must stay on). Selection persists per subject in
  `tt.rev_<key>` / `tt.rev_<key>_mod` / `tt.rev_<key>_excl`. You can drill into one subtopic, a whole
  module, or the whole topic. **Formulas are no longer shown before you answer** (that was the point);
  the working is revealed *after*, in the feedback note.
  - **Chemistry** (4 modules): M1 naming, isotopes/Aᵣ, electron config, VSEPR shape + polarity + IMF;
    M2 moles↔mass, limiting reagent, empirical formula, solutions & gas volume; M3 reaction types,
    redox, galvanic cells, solubility; M4 calorimetry, bond energies, enthalpy of formation, Gibbs.
  - **Physics** (4 modules): Kinematics, Dynamics, Waves, Electricity & magnetism.
  - **Engineering** (new subject): materials (steels/irons, polymers, composites, heat treatment) and
    mechanics (moments, couples).
  - **Maths**: combinatorics is now **real word problems** (circular seating, committees, word
    arrangements) and transforms use **concrete functions** (x², x³, √x, |x|), not bare f(x).
  - **Software** (was "Python"): predict-output **plus** a write-code mode (pick the correct snippet
    for a task). New game id `software`.
  - Accuracy: answers are computed in-engine (or from curated, hand-checked lists), delivered as MC
    or integer input with the numbers **given in the question**. `physMC()` pads its distractors so
    options never collapse to one. All 43 generators were fuzzed (400+ runs each): no exceptions, no
    MC answer missing from its choices, no non-finite numbers, every numeric answer passes its own
    accept check. Two inline SVG diagrams (`vseprSVG`, `vectorSVG`) render for shape and vector Qs.

Client-only — ship `games.html`.

## Games grid rows + accurate reaction timer

- The games grid is now **one horizontal scroller per category** (Revision / Timetable / Arcade).
  It shows ~3½ cards (a peek of the next hints you can scroll), **no visible scrollbar**, and you
  scroll it with the **mouse wheel while hovering** or by **click-and-drag** (`dragScroll()`; a
  drag swallows the click so it never opens a game by accident). Touch uses native scrolling.
  `.gamerow` card basis `calc((100% - 42px)/3.5)`; container is `.gamesections`. The row is
  padded (24/32px) with equal negative margins (full-bleed) so the card **shadows aren't clipped**
  into a dark rectangle by `overflow-y:hidden` — important on Glass and other heavy-shadow skins.
- **Reaction test accuracy**: it now measures on **pointerdown** (the press) instead of `click`
  (which fires on release, adding the press-to-release time — the reason readings ran ~100 ms
  high). It also stamps the stimulus time in a `requestAnimationFrame` on the frame the green is
  painted, using `performance.now()`.

Client-only — ship `games.html`.

## Subject notes

The Notes page is **per subject**. A dropdown lists **General plus every subject from
your timetable** (from the class rows' course names, same cleaning the games use).
Notes are stored as `tt.subjectnotes = { subject: text }`, which **syncs with your
other settings** across devices; the last-open subject is remembered in `tt.notesubj`.
The old single scratchpad (`tt.notes`, device-only) migrates into **General** once.
Subjects come from `tt.cache` when the timetable's been opened, else a live fetch; a
`•` marks subjects that already have notes.

---

## Progress bar + header tweaks

- The Now-card **progress bar is now a fixed accent colour** (`--accent`) instead
  of the per-subject colour, which was often too pale to read.
- The **settings/home buttons are vertically centred** in the header widget
  (`.headbtns { align-self: center }`) in both header layouts.

### Timetable polish

- **Lunch** no longer shows a time range in compact view, matching Recess/Assembly
  (the block was just tall enough to trigger the time label; now suppressed by name).
- The **current-period outline is flush** with the card (`outline-offset:0`, was 2px).
- **Classic** marks the current day with **blue text only** — the blue dot under
  the day heading is removed.

---

## Dark-mode native controls + Guess Who hints

- **`color-scheme` is now set** (in `theme.js` `apply()`) to match the effective
  palette — dark in dark mode, always-dark for the fixed-dark skins, and by the
  custom background's own darkness for Custom. Without it, native controls stayed
  light on a dark page and the `<datalist>` autocomplete rendered white text on a
  white popup (illegible while typing a Guess Who guess). This fixes every page's
  inputs, dropdowns and scrollbars, not just the games.
- **Glass dark mode** is less shiny: the specular sheen on cards drops from
  `rgba(255,255,255,.4)` to `.1` (and card borders/topbar rim soften) in dark
  only — light-mode glass keeps its full gloss. Fixes the plasticky look and the
  washed-out text.
- **Guess Who hints** (both the practice game and the daily): first-name and
  surname *length* are now **separate hints** (together they gave too much away);
  the **year hint is dropped in "My grade"** mode (everyone's the same year); and
  the "shares a class with X" hint now only names someone who shares an
  **un-named** class, so it can't restate a class a previous hint already gave.

---

## Latest round of changes

- **Header layout toggle** (⚙ → Display → Header): *Classic* (everything in one
  rounded widget — identity left, Now/Next middle, controls right; default) or
  *Separated* (Now/Next drop to their own row). Applies to every theme.
- **Class rosters are links.** Each name in a class list opens that person's
  timetable — the username box up top drives it. Signing in is a one-time thing;
  switching whose timetable you view never re-authenticates (that box also
  auto-widens for long names).
- **Guess Who** (Games): picks a random person from your combined classmates and
  reveals hints — shared classes, year, name shape, letters — until you name
  them. Only ever mentions people already in a class with you.
- **Games page** is now a grid of cards with entrance/hover animations; click one
  to play, "All games" to go back. Respects Reduce motion.
- **Settings footer**: Access / Display / Colours open sub-panels; a light-dark
  toggle sits beside **Export .ics**. No Save button (everything applies live),
  no emoji labels.
- Click any popup's backdrop to close it. Week letters on day names are **off by
  default**. Glass light-mode has a properly frosted top widget. Settings no
  longer scroll sideways.

The Games page fetches your classes and rosters through the shared login via
`TT.apiGet` in `theme.js`, so it works on any page without duplicating the auth.

---

## Round of polish

- **Header toggle bug fixed** — the `tt.header` key was missing from the
  timetable's storage map, so the Classic/Separated switch never applied. Glass
  now drops its frosted panel entirely in Separated mode.
- **Classic outlines toggle** now works: off = plain border (the subject dot
  stays); on = the coloured ring.
- The **username box** is discreet by default (the `@domain` suffix only appears
  while editing) and grows for longer names without stretching to fill.
- **Guess Who** confirms whose classes it's drawn from, excludes teachers
  (by role *and* `@det.nsw.edu.au`), varies its hints (class count, a class or
  two, year, a classmate, name shape/letters), shows a hints-left counter, and
  no longer prints a dead "no year" hint. It can only pool people who share a
  class with you — a whole-year roster isn't exposed by the API, so that's the
  natural limit.
- **Games** open with a crossfade into a clean stage (a `[hidden]`/`display`
  specificity bug had been leaving the grid visible behind the game). Each game
  keeps a **local high score / stat** (`tt.stats`), shown on its card.
- **2048 tiles animate** — they slide to their new cell and pop on merge instead
  of teleporting, via position-tracked tiles with stable ids.

---

## Fixes & Guess Who difficulty

- The name pill on the timetable shows the full `@education.nsw.gov.au` again; the
  header (brand) is width-capped so a long name or username can't squeeze the
  Now/Next boxes. The username still auto-sizes and switches whose timetable you
  view without re-authenticating.
- Settings **Login** fields no longer overflow — a `.field input[type=text]`
  rule had been stretching only the email box to full width.
- **Guess Who** gained a difficulty picker: **My classes** (people who share a
  class, with class hints), **My grade**, **Whole school**, **Teachers**. The
  last three use the school directory endpoints `/api/group/student` and
  `/api/group/teacher` (proxied via `?group=`). Hints are tiered so vague ones
  (year, class count, name length) come first and near-answers (a shared
  classmate, partial name reveals) come last, shuffled within each tier; the two
  class hints are always different classes, and the classmate hint prefers
  someone who shares a *different* class than the one already named.

### Subject colours

Colours are **not** taken from the API's per-lesson `Colour` field. They come
from a built-in faculty palette matched on the course name (Maths pink, Science
cyan, English yellow, …), with per-mode values and manual overrides in
⚙ → Colours. If you'd rather use the school's own `Colour` values, that's a
small change to `defaultColour()` / `normalise()` — say the word.

---

## The Jim Button (`jim.js`, `api/jim.js`, `jim/`)

A port of the standalone Jim Button. The button is styled exactly as the
original; the page around it uses the site theme. Audio (name `.wav`s,
achievement `.m4a`s, `jim.mp3` / `stanley.mp3`, `names.json`) lives in `jim/`.
To add a name, drop `<name>.wav` into `jim/` and add it to `jim/names.json`
(the list Random mode picks from). To add an achievement, add the score to
`JIM_ACH` in `jim.js` and a matching `jim/<score>.m4a`.

Players are just the first name they type, as in the original. There is no
school login, so it keeps working when the school API is down. Scores moved
from Firebase to Supabase. The old Firebase database's test-mode rules
expired, which is why it started answering "Permission denied".

**Setup:** one table and one function, no new env vars. Run this in the
Supabase SQL editor:
```sql
create table jim_score (
  name text primary key,
  score bigint not null default 0,
  updated_at timestamptz not null default now()
);
alter table jim_score enable row level security;   -- no policies: only the service role (api/) can touch it

create or replace function jim_press(p_name text, p_add int)
returns bigint language sql as $$
  insert into jim_score (name, score, updated_at) values (p_name, p_add, now())
  on conflict (name) do update
    set score = jim_score.score + excluded.score, updated_at = now()
  returning score;
$$;
revoke execute on function jim_press(text, int) from public, anon, authenticated;
```

**Bringing the old Firebase scores across:** in the Firebase console go to
Realtime Database → ⋮ → *Export JSON*. Copy the object under `"scores"` and
paste it in place of `{…}` below:
```sql
insert into jim_score (name, score)
select key, value::bigint from jsonb_each_text('{…}'::jsonb)
on conflict (name) do update set score = greatest(jim_score.score, excluded.score);
```

How it works: the client counts presses locally and sends them in batches
(`POST /api/jim {name, add}`, about one request per second of pressing; turbo
mode included). The SQL function does the increment, so two tabs never lose a
press. The open board refreshes every 4 s (`GET /api/jim`), which stands in for
Firebase's live listener.

## Subject events (`api/_subjectcal.js`, used by Andre's page at `/andre/`)

Served by `/api/calendar?subject=1` rather than as a function of its own:
Vercel's Hobby plan allows at most 12 functions in `api/` (files starting
with `_` don't count), and the site is at that limit.

Events that belong to a course instead of a person, e.g. "Physics exam, Thu 5
Nov, 9:00". Anyone whose timetable has that course sees them in the month view;
anyone signed in can add one, fix one, or take one down, and the last person to
change it is shown beside it. Reading needs no login; writing uses the same
verified school login (`whoami`) as the rest of the site.

A course is the timetable's `CourseName` lowercased ("physics yr11"), so Year 11
and Year 12 of a subject stay separate.

New table:

```sql
create table subject_event (
  id text primary key, course text not null, title text not null,
  day text not null, starts text, ends text, notes text,
  created_by text not null, updated_by text not null,
  updated_at timestamptz not null default now()
);
create index subject_event_course_idx on subject_event (course, day);
```

Until the table exists the page still works: personal events (kept on the
device) are unaffected, and subject events just show that they couldn't load.

## Google Calendar for custom periods (Andre's page at `/andre/`)

The page talks to Google Calendar straight from the browser (Google's sign-in
window, read-only access), so there is no server code and no client secret. It
uses its own Google Cloud project, **mscunofficial** (project number
317306664434). Setting it up, once:

1. **Turn on the Calendar API.** Open
   <https://console.cloud.google.com/apis/library/calendar-json.googleapis.com?project=mscunofficial>
   and press **Enable**.
2. **Create the sign-in screen.** Open
   <https://console.cloud.google.com/auth/overview?project=mscunofficial> and press
   **Get started**. App name `MSC Unofficial`, support email your Gmail → Next.
   Audience **External** → Next. Contact email your Gmail → Next. Tick the
   agreement → **Create**.
3. **Let your account in.** **Audience** (left menu): leave it on *Testing*.
   Under **Test users** press **Add users**, add every Google account that will
   connect (e.g. `andretnk49@gmail.com`) → **Save**.
4. **Say what it reads.** **Data access** → **Add or remove scopes** → filter for
   `calendar` and tick `…/auth/calendar.calendarlist.readonly` and
   `…/auth/calendar.events.readonly` → **Update** → **Save**.
5. **Branding** (optional): application home page `https://www.mscunofficial.com`,
   authorised domain `mscunofficial.com` → **Save**.
6. **Make the client.** **Clients** → **Create client** → type **Web application**,
   name `MSC Unofficial web`. Under **Authorised JavaScript origins** add:
   - `https://www.mscunofficial.com`
   - `https://mscunofficial.com`
   - `http://localhost:8791` (only for trying it on a local test server)

   Leave **Authorised redirect URIs** empty → **Create**.
7. **Copy the Client ID** (it starts `317306664434-` and ends
   `.apps.googleusercontent.com`) into `GOOGLE_CLIENT_ID` in `andre/index.html`.
   The client ID is public (it's in the page). The client **secret** isn't
   needed: don't put it anywhere.

New origins can take a few minutes to start working. While the app is in
*Testing*, only the test users can connect (Google shows "Google hasn't
verified this app": press **Continue**). Letting anyone connect would mean
publishing the app and going through Google's verification for the calendar
scopes.

## Birthday register (removed 3 December 2026)

The register (`/andre/` → Birthday register, `api/_birthdays.js`) was taken off the site: `/api/calendar?birthdays=1` now
answers "The birthday register has been removed." The `birthday` table and what's in it are still in Supabase. To get rid of
them too (this can't be undone):

```sql
drop table if exists birthday;
```

## Subject events: only people who take the subject (3 December 2026)

Adding, changing or removing a subject event now needs the subject on your own timetable (moderators can do any). Removals are
kept, with who and when, once this is run (until then a removal deletes the row, as before):

```sql
alter table subject_event add column if not exists deleted_at timestamptz, add column if not exists deleted_by text;
```

To put a removed one back: `update subject_event set deleted_at = null, deleted_by = null where id = '<its id>';`

## Weekly anonymous poll (Home)

Run this in Supabase → SQL Editor. It's safe to run again (say, after an
update adds a column): it only creates what's missing. Nothing existing is
dropped or rewritten. Until it runs, Home shows no poll.

```sql
-- Safe to run more than once: it only creates what's missing and adds missing
-- columns. Nothing is dropped or rewritten (except the old one-answer version
-- of the poll_bump function, which is replaced).
create table if not exists poll (
  week       date primary key,          -- the Monday it opens
  question   text not null,
  kind       text not null,
  created_by text not null,
  created_at timestamptz not null default now()
);
alter table poll add column if not exists choices   jsonb;                                -- the answers, for a custom question
alter table poll add column if not exists pick      int not null default 1;               -- how many people pick (1 to 3)
alter table poll add column if not exists pickexact boolean not null default false;       -- exactly `pick`, not up to it
alter table poll add column if not exists anim      text not null default 'surprise';     -- Monday: how the question takes over the card
alter table poll add column if not exists celebrate text not null default 'surprise';     -- Friday: the winner's celebration
alter table poll add column if not exists reveal    text;                                 -- Friday's line, e.g. "The person most likely to … is…"
alter table poll drop constraint if exists poll_kind_check;
alter table poll add constraint poll_kind_check check (kind in ('period','student','teacher','class','custom'));
alter table poll drop constraint if exists poll_pick_check;
alter table poll add constraint poll_pick_check check (pick between 1 and 3);

create table if not exists poll_voter (
  week  date not null,
  email text not null,
  primary key (week, email)
);
create table if not exists poll_tally (
  week   date not null,
  scope  text not null,                 -- 'all', or the year ('11') for student polls
  choice text not null,
  votes  int  not null default 0,
  primary key (week, scope, choice)
);
create table if not exists poll_suggestion (
  id         text primary key,
  email      text not null,
  question   text not null,
  kind       text,
  created_at timestamptz not null default now()
);
alter table poll enable row level security;
alter table poll_voter enable row level security;
alter table poll_tally enable row level security;
alter table poll_suggestion enable row level security;

-- one vote: every pick, and the voter count, in a single statement
drop function if exists poll_bump(date, text, text);
create or replace function poll_bump(p_week date, p_scope text, p_choices text[])
returns void language sql security definer set search_path = public as $$
  insert into poll_tally (week, scope, choice, votes)
  select p_week, p_scope, c, 1 from unnest(p_choices) as c
  on conflict (week, scope, choice) do update set votes = poll_tally.votes + 1;
$$;
revoke execute on function poll_bump(date, text, text[]) from public, anon, authenticated;
grant execute on function poll_bump(date, text, text[]) to service_role;
```

Then set the first question on the moderator page (Games → Moderator → Polls).
The share link `https://www.mscunofficial.com/poll` needs the `rewrites` entry
in `vercel.json` (already there), which deploys with the site.

---


### Separate questions for juniors, seniors and Year 12

Lets a week have a question for everyone, or separate ones: juniors (Years 7 to 10), seniors (11 and 12)
and Year 12 alone. Each student gets the most particular one for them. **Deploy the code first, then run
this once** (the older code saves one question a week and would stop saving after it). It adds a column
(every existing question becomes "for everyone") and makes a question's key its week and who it's for.
Nothing is deleted.

```sql
alter table poll add column if not exists audience text not null default 'all';
alter table poll drop constraint if exists poll_audience_check;
alter table poll add constraint poll_audience_check check (audience in ('all','junior','senior','y12'));
alter table poll drop constraint if exists poll_pkey;
alter table poll add primary key (week, audience);
```

Until it's run, the moderator page's "Who it's for" stays hidden and every question is for everyone.

A fake question first (1 December 2026; Monday shows it greyed out, then rubs it out for the real one). Adds two
empty columns (the question, and the years that see it), safe to run at any time and more than once; no question, vote or
result changes:

```sql
alter table poll add column if not exists tease text, add column if not exists tease_years text;
```

Until it's run (and for up to ten minutes after), the moderator page's "Fake question first" box stays off.

## Weekly extras: a doodle or a bracket beside the poll (`api/_extra.js`)

A week can have an extra on a tab beside the poll on Home: a **doodle** (one prompt, everyone draws, then judges pairs;
the top three in each year are named on Friday) or a **bracket** (8 or 16 entries, a match or two each school day, the
final on Friday). Set it per week in Games → Moderator → Polls, under "This week's extra".

Run this in Supabase → SQL Editor. **Safe to run more than once**: it only creates what's missing. Nothing is dropped,
and no existing table (the poll's included) is touched. Until it runs, Home is exactly as before and the planner says
the tables are needed. The server looks for the tables every ten minutes, so allow up to ten minutes after running it.

```sql
-- Weekly extras (December 2026). Safe to run more than once: creates only what's missing; touches no existing table.
create table if not exists weekly_extra (
  week       date not null,                    -- the Monday it opens (the poll's week)
  audience   text not null default 'all',      -- who it's for, as the poll: all, junior, senior, y12
  kind       text not null,                    -- 'doodle' or 'bracket'
  prompt     text not null,                    -- the doodle's prompt, or the bracket's question
  entries    jsonb,                            -- the bracket's 8 or 16 entries, in seed order
  time_limit int  not null default 0,          -- the doodle's drawing time in seconds (0: as long as you like)
  created_by text not null,
  created_at timestamptz not null default now(),
  primary key (week, audience)
);
alter table weekly_extra drop constraint if exists weekly_extra_kind_check;
alter table weekly_extra add constraint weekly_extra_kind_check check (kind in ('doodle','bracket'));
alter table weekly_extra drop constraint if exists weekly_extra_audience_check;
alter table weekly_extra add constraint weekly_extra_audience_check check (audience in ('all','junior','senior','y12'));

create table if not exists doodle (
  id         text primary key,
  week       date not null,
  audience   text not null default 'all',
  scope      text not null,                    -- the artist's year ('11'), or 'senior:11' for a group's own prompt
  email      text not null,                    -- the artist: shown only for the top three, and to moderators
  strokes    jsonb not null,                   -- the drawing as strokes (never an image), 40 KB at most
  status     text not null default 'ok',       -- ok, held (reported, waiting for a moderator), removed
  cleared    boolean not null default false,   -- a moderator kept it: new reports don't hide it again
  wins       int not null default 0,           -- head-to-head wins (a count, no names)
  games      int not null default 0,           -- head-to-head appearances (a count, no names)
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (week, email)
);
create index if not exists doodle_week_scope_idx on doodle (week, scope, status);
alter table doodle drop constraint if exists doodle_status_check;
alter table doodle add constraint doodle_status_check check (status in ('ok','held','removed'));

create table if not exists doodle_voter (      -- who has judged pairs, and how many: never which, never how
  week  date not null,
  email text not null,
  votes int  not null default 0,
  primary key (week, email)
);
create table if not exists doodle_report (     -- one report each; who reported isn't shown to anyone
  doodle_id  text not null,
  email      text not null,
  created_at timestamptz not null default now(),
  primary key (doodle_id, email)
);
create table if not exists bracket_tally (     -- counts only
  week     date not null,
  audience text not null default 'all',
  match_no int  not null,
  side     int  not null,                       -- 0: the upper entry, 1: the lower
  votes    int  not null default 0,
  primary key (week, audience, match_no, side)
);
create table if not exists bracket_voter (     -- just to stop a second vote on a match; nothing about the side
  week     date not null,
  email    text not null,
  match_no int  not null,
  primary key (week, email, match_no)
);
alter table weekly_extra  enable row level security;
alter table doodle        enable row level security;
alter table doodle_voter  enable row level security;
alter table doodle_report enable row level security;
alter table bracket_tally enable row level security;
alter table bracket_voter enable row level security;

-- judging pairs: first how many this person has judged (capped), then, separately and with no name, the counts
create or replace function doodle_count(p_week date, p_email text, p_n int, p_max int)
returns int language plpgsql security definer set search_path = public as $
declare had int; ok int;
begin
  insert into doodle_voter (week, email, votes) values (p_week, p_email, 0) on conflict (week, email) do nothing;
  select votes into had from doodle_voter where week = p_week and email = p_email for update;
  ok := case when p_n < 0 then greatest(p_n, -had) else greatest(0, least(p_n, p_max - had)) end;
  update doodle_voter set votes = votes + ok where week = p_week and email = p_email;
  return ok;
end $;
create or replace function doodle_bump(p_win text[], p_lose text[])
returns void language sql security definer set search_path = public as $
  update doodle d set wins = d.wins + x.w, games = d.games + x.g
  from (select id, sum(w)::int as w, count(*)::int as g
          from (select unnest(p_win) as id, 1 as w union all select unnest(p_lose), 0) t
         group by id) x
  where d.id = x.id;
$;
create or replace function bracket_bump(p_week date, p_audience text, p_match int, p_side int)
returns void language sql security definer set search_path = public as $
  insert into bracket_tally (week, audience, match_no, side, votes) values (p_week, p_audience, p_match, p_side, 1)
  on conflict (week, audience, match_no, side) do update set votes = bracket_tally.votes + 1;
$;
revoke execute on function doodle_count(date, text, int, int) from public, anon, authenticated;
revoke execute on function doodle_bump(text[], text[]) from public, anon, authenticated;
revoke execute on function bracket_bump(date, text, int, int) from public, anon, authenticated;
grant execute on function doodle_count(date, text, int, int) to service_role;
grant execute on function doodle_bump(text[], text[]) to service_role;
grant execute on function bracket_bump(date, text, int, int) to service_role;
```

Then set the first week: Games → Moderator → Polls, pick the week (next week's Monday), and under "This week's extra"
choose Doodle (a prompt; a time limit in minutes, 0 for as long as they like, or "3 minutes") or Bracket (a question
and 8 or 16 entries, one per line, in seed order), then Save. It opens with the poll at 9:30 on Monday and locks then,
like the question. No new host, storage bucket or environment variable is needed (the pairs' tokens are signed with
`EXTRA_SECRET` if it's set, else with the service-role key).

The times (Sydney): the doodle draws Monday 9:30 to Wednesday 3:15pm, judges pairs until Friday noon, and names the top
three from Friday noon to Monday 9:30. The bracket's matches close at 3:15pm each school day (Monday's open at 9:30,
the rest when the day before closes); 8 entries play 2, 2, 1, 1, 1 matches Monday to Friday, 16 entries 4, 4, 4, 2, 1.
They're constants at the top of `api/_extra.js`. Bans: Games → Moderator → Bans has "Doodle" and "Bracket".

---

## Quartets (`api/_conn.js`, `api/_connroute.js`, served by `/api/daily?conn=1`)

A daily puzzle for each year: sixteen people, and four groups of four to find.
Each puzzle is made the first time someone in the year opens that day, then
stored. Results are kept per person, for the streak and the past-days list.

**Setup:** run this in Supabase, SQL Editor. It's safe to run more than once
and only creates what's missing; nothing existing is touched.
```sql
create table if not exists conn_puzzle (
  date       date not null,
  year       text not null,           -- the year and the generator version, e.g. "11#v4"
  groups     jsonb not null,          -- [{lv, id, label, kind, names, emails}], or [] if no puzzle could be made that day
  created_at timestamptz not null default now(),
  primary key (date, year)
);
create table if not exists conn_result (
  email      text not null,
  date       date not null,
  year       text not null,           -- as above: a new generator version starts afresh
  found      jsonb not null default '[]',   -- the levels solved, e.g. [1,3]
  log        jsonb not null default '[]',   -- each guess as four levels, for the share grid
  mistakes   int  not null default 0,
  solved     boolean not null default false,
  done       boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key (email, date)
);
alter table conn_puzzle enable row level security;   -- no policies: only the server (service role) reads or writes
alter table conn_result enable row level security;
```

**Quartets every second day (from 2026-11-25).** Triplets has every day, and `conn_result` keeps one row a person a day,
so the new Quartets days keep their results in a table of their own. Run once; safe to run again; nothing existing is
touched. Until it exists, the new Quartets days say "Quartets isn't set up yet" (its old days, 10 to 20 November, still work).
```sql
create table if not exists quart_result (
  email      text not null,
  date       date not null,
  year       text not null,           -- "<year>#q1"
  found      jsonb not null default '[]',
  log        jsonb not null default '[]',
  mistakes   int  not null default 0,
  solved     boolean not null default false,
  done       boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key (email, date)
);
alter table quart_result enable row level security;   -- no policies: only the server (service role) reads or writes
```

---

## Student cache (`api/_names.js` `rosterList`, refreshed by `/api/daily-generate`)

A copy of the school's student directory (email, first name, surname, year),
refreshed every night. Pages that need names or years read this one table
instead of asking the school's system, which made the first request after a
quiet spell slow. Without the table (or if it's more than a day and a half
old), the site falls back to asking the school, as before.

**Setup:** run this in Supabase, SQL Editor. It's safe to run more than once
and only creates what's missing.
```sql
create table if not exists student_cache (
  email      text primary key,
  first      text not null default '',
  last       text not null default '',
  year       int,
  updated_at timestamptz not null default now()
);
alter table student_cache add column if not exists has_classes     boolean;       -- false: no classes here (left, or an old account); null: not checked yet
alter table student_cache add column if not exists classes_checked timestamptz;
alter table student_cache enable row level security;   -- no policies: only the server (service role) reads or writes
```
It fills itself at the next nightly run, or you can trigger it from
**Vercel → Settings → Cron Jobs → Run**.

## The vault (`vault.html` at `/vault`, linked from nowhere)

Who has found the page, in the order they found it. Run once in the Supabase SQL editor:

```sql
create table if not exists vault_visit (
  email text primary key,
  at    timestamptz not null default now()
);
alter table vault_visit enable row level security;   -- no policies: only the server (service role) reads or writes
```

Until it exists the page says "The vault is sealed for now." Nothing else depends on it.

## QR scans (`q.html` at `/q/<name>`)

Each printed QR code points at `mscunofficial.com/q/<name>` (e.g. `/q/library`), so every name is counted on its own; the moderator page shows them under QR scans. Run once:

```sql
create table if not exists qr_scan (
  id         bigserial primary key,
  code       text not null,
  at         timestamptz not null default now(),
  device     text,       -- phone / tablet / computer
  first      boolean,    -- the first QR scan on that device
  signed_in  boolean     -- already signed in to the site on that device
);
create index if not exists qr_scan_at on qr_scan (at desc);
alter table qr_scan enable row level security;   -- no policies: only the server (service role) reads or writes
```

Until it exists scans still go straight to the timetable; they just aren't counted.

---

## Whose Timetable? (`api/_whose.js`, served by `/api/daily?whose=1`)

A daily game: one day of a student's timetable, guessed by their year. Run this once in the
Supabase SQL editor. It only creates the two tables if they aren't there; nothing else is touched.

```sql
create table if not exists whose_puzzle (
  date       date not null,
  year       text not null,
  puzzle     jsonb not null,          -- the day and its hints, or {none: why} when no day could be made certain
  created_at timestamptz not null default now(),
  primary key (date, year)
);
create table if not exists whose_result (
  email      text not null,
  date       date not null,
  year       text not null,
  guesses    int  not null default 0,
  won        boolean not null default false,
  done       boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key (email, date)
);
alter table whose_puzzle enable row level security;   -- no policies: only the server (service role) reads or writes
alter table whose_result enable row level security;
```

The nightly job builds each year's day at 00:20 (vercel.json's second cron, `/api/daily-generate?whose=1`);
a year it didn't reach is built by its first player (reading every timetable in the year takes a few seconds).

## Replies from the moderators (`api/_notice.js`, served by `/api/forum`)

A moderator's answer to one person's request (a feature idea, a poll idea, a name change) shows on that
person's screen the next time they open a page, signed "MSC Unofficial". Run once; it only creates the table.

```sql
create table if not exists notice (
  id         text primary key,
  email      text not null,          -- who it's for
  body       text not null,
  about      text,                   -- what it answers, shown under it
  created_at timestamptz not null default now(),
  read_at    timestamptz             -- closed by them
);
create index if not exists notice_email_idx on notice (email, read_at);
alter table notice enable row level security;   -- no policies: only the server (service role)
```

## Forum: posts for a year or a class (`api/forum.js`)

A thread can be for everyone, the poster's year, or one of their classes; replies go where their thread
is, and people only see the ones for them. Run once; every existing post stays "for everyone", nothing is
deleted. Until it's run, the forum works as before.

```sql
alter table forum_post add column if not exists scope      text not null default 'all';   -- 'all', 'year:12', 'class:<code>'
alter table forum_post add column if not exists scope_name text;                          -- "Year 12" or the class's subject
```

Editing posts (3 December 2026: an edit button for the poster, and an "edited" tag on the post). Adds one empty column; nothing
else changes. Until it's run, there's no edit button.

```sql
alter table forum_post add column if not exists edited_at timestamptz;
```

## Security checklist

What the code does is in HANDOFF.md ("Security and privacy pass"). These are the things only the owner can do.

**1. Lock every table (Supabase → SQL editor → Run).** Without row-level security Supabase marks a table "Unrestricted": anyone holding the project's public (anon) key could read and change it through Supabase's own API, whatever the site does. The site never uses that key (only the server's service-role key, which these rules don't apply to), so nothing on the site changes and no data is touched. This turns RLS on for every table in `public` (new ones included), takes all access away from the public keys, and makes tables created later start locked. Safe to run again; run it after adding any table.

```sql
-- MSC Unofficial: lock every table so only the site's server can read or write it.
-- Paste into Supabase → SQL editor → Run. Safe to run more than once.
-- Changes no data. The site keeps working: its server uses the service-role key,
-- which these rules don't apply to. What stops working is the public (anon) key
-- and signed-in Supabase users, which the site never uses.

-- 1. Row-level security on every table, now and any made since the list was written.
--    No policies are added, so the public keys can see and change nothing.
do $$
declare t record;
begin
  for t in select tablename from pg_tables where schemaname = 'public' loop
    execute format('alter table public.%I enable row level security', t.tablename);
  end loop;
end $$;

-- 2. And take away the public keys' access outright (belt and braces), including
--    the two database functions (jim_press, poll_bump), which they could otherwise call.
revoke all on all tables in schema public from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;
revoke execute on all functions in schema public from anon, authenticated, public;

-- 3. The site's server keeps everything.
grant all on all tables in schema public to service_role;
grant all on all sequences in schema public to service_role;
grant execute on all functions in schema public to service_role;

-- 4. Tables and functions made later start out locked too.
alter default privileges in schema public revoke all on tables from anon, authenticated;
alter default privileges in schema public revoke all on sequences from anon, authenticated;
alter default privileges in schema public revoke execute on functions from anon, authenticated, public;

-- 5. Check: every table should say rls = true and public_access = false.
select c.relname as "table",
       c.relrowsecurity as rls,
       (has_table_privilege('anon', c.oid, 'select') or has_table_privilege('anon', c.oid, 'insert')
        or has_table_privilege('anon', c.oid, 'update') or has_table_privilege('anon', c.oid, 'delete')) as public_access
from pg_class c
where c.relnamespace = 'public'::regnamespace and c.relkind = 'r'
order by c.relname;
```

**2. Vercel environment variables.** `ALLOWED_EMAILS` unset (or only addresses that are meant to be public). `CRON_SECRET` set (the nightly job refuses to run without it). `OWNER_EMAIL` only if you want another moderator.

**3. The repository.** If it is public, so is everything in it, including these notes and the moderators' addresses. Making it private doesn't affect Vercel.

**4. After deploying, check the headers** at securityheaders.com or with:

```bash
curl -sI https://www.mscunofficial.com/home.html
```

There should be a `content-security-policy` line. If a page stops loading something from another site, the browser's console says which rule blocked it; add that host to the matching part of the policy in `vercel.json`.

**5. Firebase.** In the console, Realtime Database → Rules: reading the root and `rooms` as a whole should be refused (it is, as of this pass), and only `rooms/<name>` should be readable and writable.
