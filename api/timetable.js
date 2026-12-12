/*
 * GET /api/timetable?email=<username or full address>
 *
 * Authenticates against the school API (with the caller's own school login,
 * sent as headers; the server's own login is only used for addresses listed in
 * ALLOWED_EMAILS), then fetches the timetable, bell times, cycle start date and
 * profile and returns them as one JSON payload.
 *
 * The JWT is cached in module scope (survives warm invocations) and refreshed
 * from its own `exp` claim. It is never included in the response — the browser
 * only ever sees timetable data.
 *
 * Environment variables (set in Vercel → Settings → Environment Variables):
 *   SCHOOL_EMAIL      required  e.g. your.name1@education.nsw.gov.au
 *   SCHOOL_PASSWORD   required  your school password
 *   SCHOOL_API_BASE   required  https://intranet.nbscmanlys-h.schools.nsw.edu.au
 *   SCHOOL_TOKEN_PATH optional  default: /api/token
 *   ALLOWED_ORIGIN    optional  comma-separated origins allowed to call this
 *                               (default: the GitHub Pages origin below)
 *   ALLOWED_EMAILS    optional  comma-separated usernames/addresses whose timetable
 *                               may be read WITHOUT signing in (through the server's
 *                               own login). Unset = nobody: every request then needs
 *                               the caller's own school login. Class lists, the
 *                               directories, the finder and free periods always do.
 *   EMAIL_DOMAIN      optional  default: the domain of SCHOOL_EMAIL
 *   SCHOOL_INTRANET   optional  "on" only if the school's old system ever comes back
 *
 * 12 December 2026: the school moved to Compass and the old system closed. Until
 * SCHOOL_INTRANET is "on", nothing here calls it:
 *   POST {action:"compass", url}         the caller's own Compass calendar, as a
 *                                        timetable (_compass.js). Nothing is kept, unless
 *                                        they're signed in and ask: {keep:true} (_links.js)
 *   POST {action:"compass"}              the same, from the link kept with their account
 *   POST {action:"unlink"}               deletes that link, and their shared timetable with it
 *   {share:true} with "compass"         shares the timetable with students who share theirs; POST {action:"unshare"} stops
 *                                        (_shared.js)
 *   POST {action:"code", user}           emails a sign-in code (_mail.js)
 *   POST {action:"verify", user, code}   swaps it for a sign-in (_session.js),
 *                                        which travels where the password used to
 * The student directory comes from the copy in student_cache; class lists and other
 * people's timetables have no source, and say so.
 *
 * Security notes (see HANDOFF "Security"):
 *   - A cached token is only handed back to a request that sent the same password
 *     it was issued for (compared by keyed digest; the password itself is never kept).
 *   - Wrong passwords are remembered for a minute and counted, per address and per
 *     network, so the site can't be used to guess school passwords at speed and a
 *     stale saved password doesn't hammer the school's sign-in.
 */
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { nameOverrides, renamePerson, renameList, noClassesSet } from "./_names.js";
import { keptLink, keepLink, dropLink } from "./_links.js";
import { asViewer, sharedPath, isSharing, refreshShare, stopSharing, nameCodes, NEED_SHARE } from "./_shared.js";
import { isSession, readSession, mintSession, checkCode, codeFor, showCode, canSign, yearNow } from "./_session.js";
import { canMail, sendMail } from "./_mail.js";
import { fetchFeed, fromIcs, fromJson, toTimetable, changesIn, BELLS, CYCLE_START, yearOfClasses } from "./_compass.js";

/* ── the old system, closed ────────────────────────────────────────────── */
export const schoolOpen = () => String(process.env.SCHOOL_INTRANET || "").toLowerCase() === "on";
export const CLOSED_MESSAGE = "This came from the school's old system, which closed when the school moved to Compass.";
/* (the hint is the outage one: every page and route already passes that message on) */
const closedError = () => Object.assign(new Error(CLOSED_MESSAGE), { status: 503, hint: "school-outage" });
const signInAgain = () => Object.assign(new Error("Sign-in has changed since the school moved to Compass. Sign in again from the timetable page."), { status: 401, hint: "sign-in" });
/* a class list or directory, wrapped or bare, with overrides written over the names */
const renameRoster = (map, x) => Array.isArray(x) ? renameList(map, x)
  : x && typeof x === "object" ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, Array.isArray(v) ? renameList(map, v) : v])) : x;

/* Fields no page here uses and nobody else should be handed, dropped from anything
   passed on from the school's system in case it ever sends them (a class list or a
   profile is passed on as it comes). Names are compared without case or punctuation. */
const PRIVATE_KEYS = new Set(["password", "passwordhash", "pwd", "token", "secret", "salt", "hash",
  "dob", "dateofbirth", "birthdate", "birthday", "address", "homeaddress", "streetaddress", "suburb", "postcode",
  "phone", "phonenumber", "mobile", "mobilenumber", "homephone", "medical", "medicalnotes",
  "guardian", "guardians", "parent", "parents", "emergencycontact", "emergencycontacts", "srn", "usi"]);
export function scrub(x, depth = 0) {
  if (depth > 6 || x == null || typeof x !== "object") return x;
  if (Array.isArray(x)) return x.map(v => scrub(v, depth + 1));
  const out = {};
  for (const k of Object.keys(x)) if (!PRIVATE_KEYS.has(k.toLowerCase().replace(/[^a-z]/g, ""))) out[k] = scrub(x[k], depth + 1);
  return out;
}

const DEFAULT_ORIGIN = "https://alexburns2.github.io";
/* A page on a developer's own computer may call the live API (the beta is
   worked on this way). Safe to allow: every request is authorised by the school
   login sent in its headers, never by a cookie, so letting another origin read
   a response gives it nothing it couldn't already ask for with that login. */
const LOCAL_PREVIEW_ORIGINS = [
  "http://127.0.0.1:3000",
  "http://localhost:3000"
];
const TOKEN_SKEW_MS = 60 * 60 * 1000;   // refresh an hour before expiry

/* One cached token per account. Visitors may supply their own credentials,
   in which case their timetable is fetched under their own login rather than
   the site owner's. Keyed by email so the two never mix. */
const tokenCache = new Map();            // email -> { token, type, exp, tag }
const TOKEN_CACHE_MAX = 3000;

/* ── who may reuse a cached token ─────────────────────────────────────────
   The cache is keyed by address, so a hit must ALSO prove the password: the
   entry keeps a digest of the password it was issued for (HMAC with a key made
   fresh for each server instance, so the digest is useless anywhere else and
   the password is never held), and only a request carrying the same password
   gets the token. Without this, any password "worked" for an address whose
   token was still cached. */
let tagKey = null;
const TAG_KEY = () => tagKey || (tagKey = randomBytes(32));          // (made at the first request: Cloudflare allows nothing random while loading)
const pwTag = pw => createHmac("sha256", TAG_KEY()).update(String(pw)).digest();
const sameTag = (a, b) => !!a && !!b && a.length === b.length && timingSafeEqual(a, b);

/* ── wrong passwords ──────────────────────────────────────────────────────
   Kept in memory per server instance (so it slows guessing rather than making
   it impossible; the school's own sign-in has the final say):
     - the same wrong password for an address is refused for a minute without
       asking the school again (a stale saved password is sent by every request
       a page makes; each one would otherwise be a failed sign-in at the school);
     - failures are counted per address+network, per address and per network,
       and past the limit sign-ins are refused until the window has passed.
   A school shares one address on the internet, so the per-network limit is
   loose and the per-person ones do the work. */
const FAIL_WINDOW_MS = 10 * 60 * 1000, BAD_TTL_MS = 60 * 1000;
const FAIL_LIMITS = { pair: 8, email: 20, ip: 60 };
const badPassword = new Map();           // email -> { tag, until }
const failures = new Map();              // "pair|email|ip:…" -> [times]
const failCount = (key, now) => {
  const list = (failures.get(key) || []).filter(t => now - t < FAIL_WINDOW_MS);
  if (list.length) failures.set(key, list); else failures.delete(key);
  return list.length;
};
const failNote = (key, now) => { const list = failures.get(key) || []; list.push(now); failures.set(key, list); };
function tooMany() {
  const err = new Error("Too many sign-in attempts. Wait a few minutes and try again.");
  err.status = 429;
  err.hint = "too-many-attempts";
  return err;
}
function rejected() {
  const err = new Error("The school rejected those sign-in details.");
  err.status = 502;
  err.hint = "check-credentials";
  return err;
}
/* the caller's network address, as Vercel reports it (the first hop is the client) */
export function clientIp(req) {
  const h = (req && req.headers) || {};
  return String(h["x-real-ip"] || String(h["x-forwarded-for"] || "").split(",")[0] || "").trim().slice(0, 64);
}

/* ------------------------------------------------------------------ utils */

export function decodeJwtPayload(token) {
  try {
    const part = token.split(".")[1];
    const b64 = part.replace(/-/g, "+").replace(/_/g, "/");
    const json = Buffer.from(b64, "base64").toString("utf8");
    return JSON.parse(json);
  } catch {
    return null;
  }
}

export function normaliseEmail(input, domain) {
  const raw = String(input || "").trim().toLowerCase();
  if (!raw) return "";
  const user = raw.includes("@") ? raw.split("@")[0] : raw;
  if (!/^[a-z0-9][a-z0-9._-]*$/.test(user)) return "";   // reject path tricks
  return `${user}@${domain}`;
}

function listEnv(name) {
  return String(process.env[name] || "")
    .split(",")
    .map(s => s.trim().toLowerCase())
    .filter(Boolean);
}

/* --------------------------------------------------------------- school API */

/*
 * The Department takes school intranets down for maintenance by redirecting
 * every request to its outage page (education.nsw.gov.au/error/outage-notice
 * .html, "We're currently performing maintenance…"). fetch follows that
 * redirect, so spot it by where the response ended up, or by the page itself,
 * and say so plainly instead of blaming the site's settings.
 */
export const OUTAGE_MESSAGE = "The school's system is down for maintenance. Try again later.";
export function isOutage(res, body) {
  return !!(res && res.redirected && /outage|maintenance/i.test(String(res.url || ""))) ||
         /outage-notice|performing maintenance/i.test(String(body || "").slice(0, 20000));
}
/* A failed sign-in check. Anything the school actually said no to stays "not
   accepted"; the school being down or unreachable is reported as that, so
   nobody is told their password is wrong during an outage. */
function signInFailed(res, e) {
  if (e && e.hint === "too-many-attempts") return res.status(429).json({ error: e.message, hint: e.hint });
  if (e && e.hint === "sign-in") return res.status(401).json({ error: e.message, hint: e.hint });
  const down = e && (e.hint === "school-outage" || e.hint === "check-api-base" || e.hint === "bad-json");
  if (!down) return res.status(401).json({ error: "Those school sign-in details were not accepted." });
  return res.status(e.status === 503 ? 503 : 502).json({ error: e.message, hint: e.hint });
}
function outageError() {
  const err = new Error(OUTAGE_MESSAGE);
  err.status = 503;
  err.hint = "school-outage";
  return err;
}

/*
 * Read a response as JSON, but explain clearly when it is not JSON.
 * The school intranet answers some misconfigurations with an HTML page and a
 * 200, so `res.json()` alone produces a useless "Unexpected token '<'" error.
 */
async function readJson(res, url) {
  const body = await res.text();
  try {
    return JSON.parse(body);
  } catch {
    if (isOutage(res, body)) {
      console.error(`School outage: ${url} ended at ${res.url || "?"} (status ${res.status}).`);
      throw outageError();
    }
    const looksHtml = /^\s*<(!doctype|html)/i.test(body);
    console.error(
      `Expected JSON from ${url} but got ${looksHtml ? "an HTML page" : "unparseable data"}. ` +
      `status=${res.status} content-type=${res.headers.get("content-type") || "none"} ` +
      `first bytes: ${JSON.stringify(body.slice(0, 120))}`
    );
    const err = new Error(
      looksHtml
        ? "The school API returned a web page instead of JSON. Check that SCHOOL_API_BASE is the intranet origin with no trailing path."
        : "The school API returned a response that could not be parsed as JSON."
    );
    err.status = 502;
    err.hint = looksHtml ? "check-api-base" : "bad-json";
    throw err;
  }
}

/* ip: the caller's network address when these are a visitor's own details (so
   failures are counted); left out for the server's own login. */
export async function getToken(apiBase, emailAddress, password, ip) {
  const now = Date.now();
  const key = String(emailAddress).toLowerCase();
  const tag = pwTag(password);
  /* signed in with a code (_session.js): no password, nothing to ask the school */
  if (isSession(password)) {
    const who = readSession(password);
    if (!who || who.email !== key) throw signInAgain();
    return { email: key, session: true, year: who.year, classes: who.classes };
  }
  if (!schoolOpen()) throw ip !== undefined ? signInAgain() : closedError();
  const hit = tokenCache.get(key);
  if (hit && hit.exp * 1000 - TOKEN_SKEW_MS > now && sameTag(hit.tag, tag)) return hit;

  const counted = ip !== undefined;
  const kPair = "pair:" + key + "|" + ip, kEmail = "email:" + key, kIp = "ip:" + ip;
  if (counted) {
    const bad = badPassword.get(key);
    if (bad && bad.until > now && sameTag(bad.tag, tag)) throw rejected();      // the same wrong password again: no need to ask the school
    if (failCount(kPair, now) >= FAIL_LIMITS.pair || failCount(kEmail, now) >= FAIL_LIMITS.email ||
        (ip && failCount(kIp, now) >= FAIL_LIMITS.ip)) throw tooMany();
  }

  /* The intranet serves its SPA shell (200 + HTML) for unknown paths, so a wrong
     path looks like success. Auth lives at /api/token; /token is the SPA. */
  const url = `${apiBase}${process.env.SCHOOL_TOKEN_PATH || "/api/token"}`;
  let res;
  try {
    res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ emailAddress, password })
    });
  } catch (e) {
    console.error(`Could not reach ${url}: ${e.message}`);
    const err = new Error("Couldn't reach the school's system. It may be down; try again later.");
    err.status = 502;
    err.hint = "check-api-base";
    throw err;
  }

  if (!res.ok) {
    if (isOutage(res, await res.text().catch(() => ""))) throw outageError();
    console.error(`POST ${url} returned ${res.status}.`);
    /* the school said no to these details (not: the school is having trouble) */
    if (counted && (res.status === 400 || res.status === 401 || res.status === 403)) {
      if (badPassword.size >= 5000) badPassword.clear();
      if (failures.size >= 20000) failures.clear();
      badPassword.set(key, { tag, until: now + BAD_TTL_MS });
      failNote(kPair, now); failNote(kEmail, now); if (ip) failNote(kIp, now);
    }
    const err = new Error(
      res.status === 401
        ? "The school rejected those sign-in details."
        : `School authentication failed (${res.status}).`
    );
    err.status = 502;
    err.hint = res.status === 401 ? "check-credentials" : "auth-failed";
    throw err;
  }

  const data = await readJson(res, url);
  const token = data && data.token;
  if (!token) {
    const err = new Error("School API did not return a token.");
    err.status = 502;
    throw err;
  }

  const payload = decodeJwtPayload(token);
  const entry = {
    email: key,
    token,
    type: data.type || "Bearer",
    exp: (payload && payload.exp) || Math.floor(Date.now() / 1000) + 3600,
    tag
  };
  if (tokenCache.size >= TOKEN_CACHE_MAX) tokenCache.delete(tokenCache.keys().next().value);   // the oldest goes
  tokenCache.set(key, entry);
  badPassword.delete(key);
  return entry;
}

async function apiGet(apiBase, path, auth, retry = true) {
  if (auth.session || !schoolOpen()) {                          // since Compass: what students share, for someone who shares too (_shared.js)
    const out = auth.session ? await asViewer(auth.email, path) : undefined;
    if (out === undefined) throw closedError();
    return out;
  }
  let res;
  try {
    res = await fetch(apiBase + path, {
      method: "GET",
      headers: { Authorization: `${auth.type} ${auth.token}`, Accept: "application/json" }
    });
  } catch (e) {
    console.error(`Could not reach ${apiBase + path}: ${e.message}`);
    const err = new Error("Couldn't reach the school's system. It may be down; try again later.");
    err.status = 502;
    err.hint = "check-api-base";
    throw err;
  }

  if (isOutage(res)) throw outageError();
  if (res.status === 401 && retry) {
    tokenCache.delete(String(auth.email || '').toLowerCase());   // force a re-login
    return null;                                                 // caller retries
  }
  if (!res.ok) {
    if (isOutage(res, await res.text().catch(() => ""))) throw outageError();
    const err = new Error(`School API returned ${res.status} for ${path}`);
    err.status = res.status;
    throw err;
  }

  return readJson(res, apiBase + path);
}

/*
 * Fetch a school-API path authenticated as the SERVER's own account
 * (SCHOOL_EMAIL / SCHOOL_PASSWORD), retrying once on a 401. Used by shared,
 * identity-independent jobs like the daily-puzzle generator, which need the
 * directory but aren't tied to any one caller. Returns parsed JSON.
 */
/*
 * The same, authenticated as the CALLER, from the school login in their request
 * headers (wrong passwords counted, as everywhere). For the games the server runs
 * itself (api/_runs.js), which need the player's own timetable and class lists.
 * Throws when the request carries no login.
 */
export async function fetchAsCaller(req, path) {
  const apiBase = (process.env.SCHOOL_API_BASE || "").replace(/\/+$/, "");
  const domain = (process.env.EMAIL_DOMAIN || (process.env.SCHOOL_EMAIL || "").split("@")[1] || "").toLowerCase();
  const email = normaliseEmail(req.headers["x-school-email"], domain), pw = String(req.headers["x-school-password"] || "");
  if ((!apiBase && schoolOpen()) || !email || !pw) throw Object.assign(new Error("Sign in with your school account."), { status: 401 });
  let auth = await getToken(apiBase, email, pw, clientIp(req));
  let out = await apiGet(apiBase, path, auth);
  if (out === null) {                       // token expired → refresh and retry
    auth = await getToken(apiBase, email, pw, clientIp(req));
    out = await apiGet(apiBase, path, auth);
  }
  return out;
}

export async function fetchAsOwner(path) {
  if (!schoolOpen()) {
    if (path === "/api/group/student") return (await storedDirectory()).map(p => ({ emailAddress: p.email, firstname: p.first, lastname: p.last, groups: ["student", "yr" + p.year] }));
    const out = await sharedPath(path);                          // the daily games, from what students share
    if (out !== undefined) return out;
    throw closedError();
  }
  const apiBase = (process.env.SCHOOL_API_BASE || "").replace(/\/+$/, "");
  const email = process.env.SCHOOL_EMAIL, password = process.env.SCHOOL_PASSWORD;
  if (!apiBase || !email || !password) throw new Error("Server school credentials are not configured.");
  let auth = await getToken(apiBase, email, password);
  let out = await apiGet(apiBase, path, auth);
  if (out === null) {                       // token expired → refresh and retry
    auth = await getToken(apiBase, email, password);
    out = await apiGet(apiBase, path, auth);
  }
  return out;
}

/* --------------------------------------------------------- student finder */
/* The whole-school student list, read with the server's own login and kept
   for an hour per warm instance. Only students: anyone whose groups name them
   as staff, or whose address is a staff one, is left out. */
let directoryCache = { at: 0, list: null };
const DIRECTORY_TTL_MS = 60 * 60 * 1000;
export function isStudentRecord(r) {
  const groups = Array.isArray(r && r.groups) ? r.groups.map(g => String(g).toLowerCase()) : [];
  const mail = String((r && (r.emailAddress || r.email || r.Email)) || "").toLowerCase();
  if (groups.some(g => /^(teacher|staff|executive|admin)/.test(g))) return false;
  if (/@det\.nsw\.edu\.au$/.test(mail)) return false;
  return groups.includes("student") || /@education\.nsw\.gov\.au$/.test(mail);
}
export function shapeStudent(r) {
  const first = String(r.firstname || r.firstName || r.FirstName || "").trim();
  const last = String(r.lastname || r.lastName || r.LastName || "").trim();
  const email = String(r.emailAddress || r.email || r.Email || "").trim().toLowerCase();
  const yr = (Array.isArray(r.groups) ? r.groups : []).map(g => String(g).match(/^yr\.?\s*(\d{1,2})$/i)).find(Boolean);
  return { first, last, email, year: yr ? +yr[1] : null };
}
/* the directory as last copied from the old system, with the years moved on since (_names.js) */
async function storedDirectory() {
  const { rosterList } = await import("./_names.js");
  return rosterList();
}
export async function studentDirectory() {
  if (!schoolOpen()) return storedDirectory();
  if (directoryCache.list && Date.now() - directoryCache.at < DIRECTORY_TTL_MS) return directoryCache.list;
  const raw = await fetchAsOwner("/api/group/student");
  const arr = Array.isArray(raw) ? raw : ((raw && (raw.people || raw.users || raw.data)) || []);
  const list = arr.filter(isStudentRecord).map(shapeStudent).filter(p => p.email);
  directoryCache = { at: Date.now(), list };
  return list;
}
/* Names are compared folded: lower case, accents off ("Zoë" is "zoe"), and
   also squashed to letters and digits so "obrien" finds O'Brien and
   "smithjones" finds Smith-Jones. */
const fold = s => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
const squash = s => s.replace(/[^a-z0-9]/g, "");
/* What was typed, as words: "Smith, John" is two words, and a pasted email
   address is just its user name. */
export function queryWords(q) {
  let s = fold(q);
  if (s.includes("@")) s = s.split("@")[0];
  return s.replace(/[,;]+/g, " ").split(/\s+/).filter(Boolean);
}
/* The email user name only counts when what's typed looks like one
   ("sam.taylor3", or a pasted address): an email can carry a name someone no
   longer uses, and typing that name must never find them. */
const looksLikeUser = words => words.some(w => /[.\d]/.test(w));
function nameParts(p, byUser) {
  const first = fold(p.first), last = fold(p.last), user = p.email.split("@")[0];
  const bits = s => s.split(/[\s'’.-]+/).filter(Boolean);
  return { first, last, parts: [first, last, ...(byUser ? [user, ...bits(user)] : []), ...bits(first), ...bits(last),
                                squash(first), squash(last)] };
}
const wordHits = (parts, w) => parts.some(x => x.startsWith(w)) ||
                               (squash(w) !== "" && parts.some(x => x.startsWith(squash(w))));
const shapeResult = p => ({
  name: [p.first, p.last].filter(Boolean).join(" ") || "Student",
  email: p.email,
  year: p.year
});
/* Every word typed has to start a first name, a last name or the email user
   name, in any order ("sam t" and "taylor, sam" both find Sam Taylor).
   Ranked: the whole name starts with the search (either way round), then
   first-name matches, then last-name matches, then everything else. */
export function searchStudents(list, q, max) {
  const words = queryWords(q), joined = words.join(" "), byUser = looksLikeUser(words);
  if (!words.length) return [];
  const scored = [];
  for (const p of list) {
    const { first, last, parts } = nameParts(p, byUser);
    if (!words.every(w => wordHits(parts, w))) continue;
    const full = (first + " " + last).trim();
    const score = full.startsWith(joined) || (last + " " + first).startsWith(joined) ? 0
                : first.startsWith(words[0]) ? 1 : last.startsWith(words[0]) ? 2 : 3;
    scored.push({ p, score, full });
  }
  scored.sort((a, b) => a.score - b.score || a.full.localeCompare(b.full));
  return scored.slice(0, max).map(({ p }) => shapeResult(p));
}
/* When nothing matches every word, the people who match all but one of them:
   a middle name the school doesn't have ("John Michael Smith"), or one word
   misspelt ("jon smith" still finds the Smiths). Needs two words or more, so a
   one-word typo never turns into a list of strangers. */
export function closeStudents(list, q, max) {
  const words = queryWords(q), byUser = looksLikeUser(words);
  if (words.length < 2) return [];
  const scored = [];
  for (const p of list) {
    const { first, last, parts } = nameParts(p, byUser);
    const hits = words.filter(w => wordHits(parts, w)).length;
    if (hits >= words.length - 1) scored.push({ p, miss: words.length - hits, full: first + " " + last });
  }
  scored.sort((a, b) => a.miss - b.miss || a.full.localeCompare(b.full));
  return scored.slice(0, max).map(({ p }) => shapeResult(p));
}

/* ------------------------------------------------------ free-period finder */
/* Which periods of the fortnight someone has a class in, as "mona|3" keys —
   nothing about what the class is, where, or who takes it. Kept for six hours
   per warm instance, so a page of classmates doesn't re-read the school API. */
const busyCache = new Map();             // email -> { at, busy }
const BUSY_TTL_MS = 6 * 60 * 60 * 1000;
export const FREE_MAX = 25;
export function busyKeys(timetable) {
  const arr = Array.isArray(timetable) ? timetable
    : ((timetable && (timetable.timetable || timetable.entries || timetable.data)) || []);
  const out = new Set();
  for (const r of Array.isArray(arr) ? arr : []) {
    const day = String((r && (r.DayName || r.dayName)) || "").trim().toLowerCase();
    const per = String((r && (r.Period ?? r.period)) ?? "").trim().toLowerCase()
      .replace(/^(?:period\s*|p)(\d+)$/, "$1");
    if (!/^(mon|tue|wed|thu|fri)[ab]$/.test(day) || !per) continue;
    out.add(day + "|" + per);
  }
  return [...out].sort();
}
async function busyFor(apiBase, authEmail, pw, who, ip) {
  const hit = busyCache.get(who);
  if (schoolOpen() && hit && Date.now() - hit.at < BUSY_TTL_MS) return hit.busy;         // (shared ones: someone may have stopped)
  const path = `/api/timetable/${encodeURIComponent(who)}`;
  let auth = await getToken(apiBase, authEmail, pw, ip);
  let tt = await apiGet(apiBase, path, auth);
  if (tt === null) {                       // token expired → refresh and retry
    auth = await getToken(apiBase, authEmail, pw, ip);
    tt = await apiGet(apiBase, path, auth);
  }
  if (!tt) throw new Error("No timetable for " + who);
  const busy = busyKeys(tt);
  if (busyCache.size >= 3000) busyCache.clear();
  busyCache.set(who, { at: Date.now(), busy });
  return busy;
}
/* run fn over items, at most n at a time */
async function eachLimited(items, n, fn) {
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(n, items.length) }, async () => {
    while (next < items.length) await fn(items[next++]);
  }));
}

/* ------------------------------------------------- Compass and signing in */
const DOMAIN = () => (process.env.EMAIL_DOMAIN || (process.env.SCHOOL_EMAIL || "").split("@")[1] || "education.nsw.gov.au").toLowerCase();
/* Who may be sent a code: students in the stored directory, and the moderators. The
   answer never says whether someone is on it. */
/* A calendar just read is used again for 90 seconds, so signing in, reloading and a second device don't each ask Compass.
   Compass itself is asked at most 12 times in ten minutes for one link; past that, the last copy read answers.
   → the calendar's text, or null: asked too often, with nothing to fall back on */
const feeds = new Map();                 // link (hashed) → { at, text }; in memory only, the newest 30
async function feedOf(link, limited) {
  const tag = createHmac("sha256", TAG_KEY()).update(link).digest("hex"), hit = feeds.get(tag);
  if (hit && Date.now() - hit.at < 90e3) return hit.text;
  if (limited("compass:" + tag, 12, 10 * 60e3)) return hit ? hit.text : null;
  const text = await fetchFeed(link);
  feeds.delete(tag); feeds.set(tag, { at: Date.now(), text });
  while (feeds.size > 30) feeds.delete(feeds.keys().next().value);
  return text;
}
async function mayJoin(email) {
  const { isAdmin } = await import("./_supabase.js");
  const p = (await storedDirectory().catch(() => [])).find(x => x.email === email);
  return p ? { year: p.year } : isAdmin(email) ? { year: null } : null;
}
async function post(req, res) {
  const { limited, slowDown, ipOf, crossSite } = await import("./_limit.js");
  res.setHeader("Cache-Control", "private, no-store");
  const local = LOCAL_PREVIEW_ORIGINS.includes(String(req.headers.origin || "").toLowerCase());
  if (crossSite(req) && !local) return res.status(403).json({ error: "Open this from the site itself." });
  let body = req.body;
  if (typeof body === "string") { try { body = JSON.parse(body); } catch { body = null; } }
  body = body || {};
  const ip = ipOf(req), min10 = 10 * 60e3;       // (a whole school shares one network address: those limits are loose)

  /* signed in? (the calendar link kept with an account is only ever used for that account) */
  const signed = () => { const s = readSession(req.headers["x-school-password"]); return s && s.email === normaliseEmail(req.headers["x-school-email"], DOMAIN()) ? s : null; };

  if (body.action === "unlink" || body.action === "unshare") {
    const me = signed(); if (!me) return res.status(401).json({ error: "Sign in again to do that.", hint: "signin" });
    if (limited("unlink:" + me.email, 12, min10)) return slowDown(res);
    try { await stopSharing(me.email); if (body.action === "unlink") await dropLink(me.email); return res.status(200).json({ ok: true }); }
    catch (e) { console.error(e.message); return res.status(502).json({ error: "That couldn't be removed just now. Try again in a minute." }); }
  }

  /* a timetable, from: a link ({ url }, kept with the account too if { keep: true }), the link kept with the account
     (neither url nor events), or Compass's own data ({ events }) */
  if (body.action === "compass") {
    const me = signed(), given = String(body.url || "").slice(0, 1000), own = !given && !Array.isArray(body.events);
    /* signed in: counted by person. The whole school shares one address, so that limit is only for everyone else */
    if (me ? limited("compass-own:" + me.email, 60, min10) : limited("compass:" + ip, 400, min10)) return slowDown(res);
    let link = Array.isArray(body.events) ? "" : given;
    if (own) {
      if (!canSign()) return res.status(503).json({ error: "Signing in isn't ready yet. Your timetable works without it.", hint: "no-mail" });
      if (!me) return res.status(401).json({ error: "Sign in again to refresh your timetable.", hint: "signin" });
      try { link = await keptLink(me.email); }
      catch (e) { console.error(e.message); return res.status(502).json({ error: "Your calendar link couldn't be read just now. Try again in a minute." }); }
      if (!link) return res.status(404).json({ error: "There's no calendar link with your account yet.", hint: "no-link" });
    }
    try {
      const text = link ? await feedOf(link, limited) : "";
      if (text === null) return slowDown(res);
      const rows = link ? fromIcs(text) : fromJson(body.events);
      const { timetable, weeks, year } = toTimetable(rows);
      if (!timetable.length) return res.status(422).json({ error: "Compass answered, but there were no classes in that calendar.", hint: "compass-empty" });
      await nameCodes(timetable).catch(() => {});
      const y = yearOfClasses(timetable);
      /* signed in too: a fresh sign-in that also says which classes are theirs (only from a link, which Compass itself answered) */
      const read = link && !Array.isArray(body.events) ? me : null;
      const kept = own || (read && body.keep === true ? await keepLink(read.email, link).catch(e => { console.error("calendar link save:", e.message); return false; }) : false);
      const sharing = read ? await refreshShare(read, timetable, body.share === true, year || undefined) : undefined;
      const classes = [...new Map(timetable.map(r => [r.ClassCode, r.CourseName]))];
      const session = read ? mintSession(read.email, read.year, classes) : undefined;
      return res.status(200).json({ timetable, weeks, year, changes: changesIn(rows, timetable), bellTimes: BELLS, startDate: CYCLE_START, source: "compass", at: Date.now(),
                                    profile: { groups: y ? ["student", "yr" + y] : ["student"] }, ownLogin: true, session, kept, sharing });
    } catch (e) {
      if (!e.hint) console.error("compass:", e.message);
      return res.status(e.status || 502).json({ error: e.hint ? e.message : "That calendar couldn't be read.", hint: e.hint });
    }
  }

  const email = normaliseEmail(body.user, DOMAIN());
  if (!email) return res.status(400).json({ error: "That doesn't look like a school username." });

  if (body.action === "code") {
    if (!canSign() || !canMail()) return res.status(503).json({ error: "Signing in isn't ready yet. Your timetable works without it.", hint: "no-mail" });
    if (limited("code:" + ip, 250, min10)) return slowDown(res);
    if (limited("code:" + email, 3, min10)) return res.status(429).json({ error: "A few codes have gone to that address already. Use the newest one, or try again in ten minutes." });
    const started = Date.now();
    let sent = true;
    if (await mayJoin(email)) {
      const code = showCode(codeFor(email));
      /* a tap signs them in: the address and code ride after the #, which no server (or mail scanner's visit) is ever sent.
         The site's address is written here, never taken from the request. */
      const tap = (process.env.SITE_URL || "https://www.mscunofficial.com").replace(/\/+$/, "") + "/?signin#in=" + email.split("@")[0] + "." + code.replace("-", "");
      try {
        await sendMail({ to: email, subject: "Your sign-in code: " + code,
          text: "Tap to sign in to MSC Unofficial:\n\n" + tap + "\n\nOr type this code on the site:\n\n    " + code + "\n\nBoth work for ten minutes. If you didn't ask for this, ignore it: nobody can sign in without it.\n\nMSC Unofficial is made by students. It isn't run by the school or the Department.\n" });
      } catch (e) { sent = false; console.error("sign-in code:", e.message); }
    }
    if (!sent) return res.status(502).json({ error: "The code couldn't be sent. Try again in a minute.", hint: "mail-failed" });
    await new Promise(r => setTimeout(r, Math.max(0, 2500 - (Date.now() - started))));      // (as long either way: being on the list isn't given away)
    return res.status(200).json({ ok: true, to: email });
  }

  if (body.action === "verify") {
    if (!canSign()) return res.status(503).json({ error: "Signing in isn't ready yet. Your timetable works without it.", hint: "no-mail" });
    if (limited("verify:" + ip, 500, min10) || limited("verify:" + email, 10, min10)) return slowDown(res);
    const who = checkCode(email, body.code) && await mayJoin(email);
    if (!who) return res.status(401).json({ error: "That code isn't right, or it's too old. Check it, or ask for a new one.", hint: "bad-code" });
    return res.status(200).json({ email, session: mintSession(email, who.year) });
  }
  return res.status(400).json({ error: "Unknown action." });
}

/* ------------------------------------------------------------------ handler */

export default async function handler(req, res) {
  const allowed = listEnv("ALLOWED_ORIGIN");
  const origins = [...new Set([...(allowed.length ? allowed : [DEFAULT_ORIGIN]), ...LOCAL_PREVIEW_ORIGINS])];
  const origin = String(req.headers.origin || "").toLowerCase();

  res.setHeader("Vary", "Origin");
  if (origins.includes(origin)) res.setHeader("Access-Control-Allow-Origin", origin);   // otherwise none: the site's own pages don't need it
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers",
                "Content-Type, X-School-Email, X-School-Password");

  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method === "POST") return post(req, res);
  if (req.method !== "GET") return res.status(405).json({ error: "Method not allowed" });

  const schoolEmail = process.env.SCHOOL_EMAIL || "", password = process.env.SCHOOL_PASSWORD;
  const apiBase = (process.env.SCHOOL_API_BASE || "").replace(/\/+$/, "");

  if (schoolOpen() && (!schoolEmail || !password || !apiBase)) {
    console.error("Missing SCHOOL_EMAIL / SCHOOL_PASSWORD / SCHOOL_API_BASE.");
    return res.status(500).json({ error: "Server authentication is not configured." });
  }

  /* ---- ?diag=1 -----------------------------------------------------------
   * Probes the school API with DUMMY credentials and reports what comes back,
   * so a misconfigured base URL or a moved token path is visible in one call.
   * Never echoes SCHOOL_EMAIL / SCHOOL_PASSWORD or any real token.
   * Moderators only: it names the school's server and makes the site call it.
   */
  if (req.query.diag) {
    res.setHeader("Cache-Control", "private, no-store");
    const { whoami, isAdmin } = await import("./_supabase.js");
    const who = await whoami(req);
    if (!who || !isAdmin(who.email)) return res.status(who ? 403 : 401).json({ error: "Moderators only." });
    const paths = [process.env.SCHOOL_TOKEN_PATH, "/api/token", "/token",
                   "/api/auth/token", "/auth/token", "/api/login"].filter(Boolean);
    const seen = new Set();
    const probes = [];
    for (const path of paths) {
      if (seen.has(path)) continue;
      seen.add(path);
      try {
        const r = await fetch(apiBase + path, {
          method: "POST",
          redirect: "manual",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify({ emailAddress: "probe@example.invalid", password: "probe" })
        });
        const body = await r.text().catch(() => "");
        const ct = r.headers.get("content-type") || "none";
        const isHtml = /^\s*<(!doctype|html)/i.test(body);
        console.error(`diag ${path}: status=${r.status} ct=${ct} location=${r.headers.get("location") || "-"} first=${JSON.stringify(body.slice(0,200))}`);
        probes.push({ path, status: r.status, contentType: ct,
                      redirectsTo: r.headers.get("location") || null,
                      isHtml, looksJson: /json/i.test(ct) || /^\s*[{[]/.test(body),
                      bytes: body.length });
      } catch (e) {
        console.error(`diag ${path}: unreachable ${e.message}`);
        probes.push({ path, error: e.message });
      }
    }
    return res.status(200).json({
      apiBase,
      env: { SCHOOL_EMAIL: !!schoolEmail, SCHOOL_PASSWORD: !!password,
             SCHOOL_API_BASE: !!apiBase, ALLOWED_ORIGIN: !!process.env.ALLOWED_ORIGIN,
             SCHOOL_TOKEN_PATH: process.env.SCHOOL_TOKEN_PATH || null },
      probes,
      note: "A real token endpoint answers dummy credentials with JSON (usually 400/401). isHtml:true means that path serves a web page."
    });
  }

  /* Own-credentials mode: sent as headers rather than query params so they
     never land in a URL, a log line or a Referer. Used for this request only
     and never written anywhere. */
  const ownEmail = String(req.headers["x-school-email"] || "").trim();
  const ownPassword = String(req.headers["x-school-password"] || "");
  const usingOwn = !!(ownEmail && ownPassword);
  const ip = usingOwn ? clientIp(req) : undefined;      // a visitor's own details: wrong passwords are counted

  const domain = DOMAIN();
  const authEmail = usingOwn ? normaliseEmail(ownEmail, domain) : schoolEmail;
  if (usingOwn && !authEmail) {
    return res.status(400).json({ error: "That sign-in address is not valid." });
  }
  /* With your own login, the timetable fetched is your own by default. */
  const email = normaliseEmail(req.query.email || authEmail, domain);
  if (!email && !usingOwn && !req.query.email) return res.status(401).json({ error: "Sign in with your school account.", hint: "sign-in" });
  if (!email) return res.status(400).json({ error: "A valid email address is required." });

  /* Without your own login, the server's is used for one thing only: the
     timetable of an address the owner has listed in ALLOWED_EMAILS. Nothing
     listed means nobody: these are students' timetables, names and class lists,
     so everything else needs a working school login of your own (checked below,
     after the finder and free periods, which say so in their own words). */
  const allowlist = listEnv("ALLOWED_EMAILS");
  const listed = allowlist.some(e => normaliseEmail(e, domain) === email);

  /* ---- ?find=<name> ------------------------------------------------------
   * Student finder. Unlike the class and group lists below, this one needs the
   * caller's OWN working school login: it searches every student in the school
   * (Years 7–12, so mostly minors), so it is only for people who can sign in to
   * the school's own system. It hands back matches only — at most 20, for a
   * search of at least two letters — never the whole list, and nothing it
   * returns is cached on the way out. Students only: staff are never included.
   */
  if (req.query.find !== undefined) {
    res.setHeader("Cache-Control", "private, no-store");
    if (!usingOwn) {
      return res.status(401).json({ error: "Sign in with your school account to use the student finder." });
    }
    try { await getToken(apiBase, authEmail, ownPassword, ip); }
    catch (e) { return signInFailed(res, e); }
    const q = String(req.query.find || "").trim().toLowerCase().replace(/\s+/g, " ");
    if (q.length < 2) return res.status(400).json({ error: "Type at least two letters." });
    const yr = parseInt(req.query.year, 10);
    try {
      const over = await nameOverrides();
      let people = (await studentDirectory()).map(p => {           // an override replaces the name, for searching and showing
        const hit = over.get(p.email); if (!hit) return p;
        const parts = hit.trim().split(/\s+/); return { ...p, first: parts[0], last: parts.slice(1).join(" ") };
      });
      if (yr >= 7 && yr <= 12) people = people.filter(p => p.year === yr);   // before the cap, so it hides nothing
      const none = await noClassesSet(); people = people.filter(p => !none.has(p.email));   // no classes here: not findable
      let results = searchStudents(people, q, 20), close = false;
      if (!results.length) { results = closeStudents(people, q, 20); close = results.length > 0; }
      return res.status(200).json({ query: q, results, close });
    } catch (error) {
      console.error("Student finder failed:", error.message);
      return res.status(error.status === 503 ? 503 : 502).json({
        error: error.hint === "school-outage" ? error.message : "Unable to search the school directory right now." });
    }
  }

  /* ---- ?free=<user>,<user>,… ---------------------------------------------
   * Free-period finder. For each person named, only the periods they have a
   * class in ("mona|3" …) — no subjects, rooms or teachers. Like ?find=, it
   * needs the caller's OWN working school login, it takes at most FREE_MAX
   * people per call, and nothing is cached on the way out. Addresses are
   * forced onto the student domain, so staff can't be asked about. Someone
   * whose timetable can't be read comes back as null, not as "always free".
   */
  if (req.query.free !== undefined) {
    res.setHeader("Cache-Control", "private, no-store");
    if (!usingOwn) {
      return res.status(401).json({ error: "Sign in with your school account to compare free periods." });
    }
    try { await getToken(apiBase, authEmail, ownPassword, ip); }
    catch (e) { return signInFailed(res, e); }
    if (!schoolOpen() && !(await isSharing(authEmail).catch(() => false))) return res.status(403).json({ error: NEED_SHARE, hint: "share" });
    const wanted = [...new Set(String(req.query.free || "").split(",")
      .map(s => normaliseEmail(s, domain)).filter(Boolean))];
    if (!wanted.length) return res.status(400).json({ error: "Name at least one person." });
    if (wanted.length > FREE_MAX) return res.status(400).json({ error: `At most ${FREE_MAX} people at a time.` });
    const people = {};
    let outage = false;
    await eachLimited(wanted, 5, async who => {
      try { people[who] = await busyFor(apiBase, authEmail, ownPassword, who, ip); }
      catch (error) {
        if (error.hint === "school-outage") outage = true;
        else if (error.hint) console.error("Free periods failed:", error.message);
        people[who] = null;
      }
    });
    /* the school being down is not "nobody's timetable can be read" */
    if (outage) return res.status(503).json({ error: schoolOpen() ? OUTAGE_MESSAGE : CLOSED_MESSAGE, hint: "school-outage" });
    return res.status(200).json({ people });
  }

  /* not signed in: only a listed address's timetable, never a list of people */
  if (!usingOwn && (!listed || req.query.class || req.query.group)) {
    res.setHeader("Cache-Control", "private, no-store");
    return res.status(401).json({ error: "Sign in with your school account.", hint: "sign-in" });
  }

  /* ---- ?class=<code> -----------------------------------------------------
   * Class roster. The school API exposes the students in a class at
   * /api/timetable/class/{ClassCode}. Returned as it comes (minus anything
   * private, and never cached), so the page can list who is in a period.
   * Needs your own school login.
   */
  if (req.query.class) {
    const code = String(req.query.class).trim();
    if (!code) return res.status(400).json({ error: "A class code is required." });
    try {
      let auth = await getToken(apiBase, authEmail, ownPassword, ip);
      let roster = await apiGet(apiBase, `/api/timetable/class/${encodeURIComponent(code)}`, auth);
      if (roster === null) {                              // token expired → retry once
        auth = await getToken(apiBase, authEmail, ownPassword, ip);
        roster = await apiGet(apiBase, `/api/timetable/class/${encodeURIComponent(code)}`, auth);
      }
      res.setHeader("Cache-Control", "private, no-store");
      return res.status(200).json({ class: code, roster: renameRoster(await nameOverrides(), scrub(roster)) });
    } catch (error) {
      const status = error.status || 502;
      console.error("Class roster failed:", error.message);
      return res.status(status).json({
        error: error.hint === "sign-in" || error.hint === "share" || error.hint === "shared" ? error.message : status === 404 ? "No class list was found for that class."
                              : error.hint === "school-outage" ? error.message : "Unable to load the class list from the school API.",
        hint: error.hint || undefined
      });
    }
  }

  /* ---- ?group=student|teacher -------------------------------------------
   * Whole-school directory. /api/group/{student|teacher} returns everyone,
   * used by the Guess Who difficulty picker (grade / school / teachers).
   */
  if (req.query.group) {
    const g = String(req.query.group).toLowerCase();
    if (g !== "student" && g !== "teacher") return res.status(400).json({ error: "Unknown group." });
    try {
      let auth = await getToken(apiBase, authEmail, ownPassword, ip);
      let list = g === "student" && !schoolOpen() ? await fetchAsOwner("/api/group/student") : await apiGet(apiBase, `/api/group/${g}`, auth);
      if (list === null) {
        auth = await getToken(apiBase, authEmail, ownPassword, ip);
        list = await apiGet(apiBase, `/api/group/${g}`, auth);
      }
      res.setHeader("Cache-Control", "private, no-store");
      /* students with no classes here (left, or an old account) aren't in the games */
      const none = g === "student" ? await noClassesSet() : new Set();
      const keep = arr => arr.filter(p => !none.has(String(p.emailAddress || p.Email || p.email || "").toLowerCase()));
      const shown = Array.isArray(list) ? keep(list) : list && typeof list === "object"
        ? Object.fromEntries(Object.entries(list).map(([k, v]) => [k, Array.isArray(v) ? keep(v) : v])) : list;
      return res.status(200).json({ group: g, people: renameRoster(await nameOverrides(), scrub(shown)) });
    } catch (error) {
      const status = error.status || 502;
      console.error("Group directory failed:", error.message);
      return res.status(status).json({
        error: error.hint === "sign-in" ? error.message : status === 404 ? "That directory was not found."
                              : error.hint === "school-outage" ? error.message : "Unable to load the directory from the school API.",
        hint: error.hint || undefined
      });
    }
  }

  /* The old system has closed: your timetable comes from your own Compass link (POST, above), and someone else's only
     if you both share (_shared.js). The games still ask here for your year, so your own answer says that much. */
  if (!schoolOpen()) {
    res.setHeader("Cache-Control", "private, no-store");
    let me;
    try { me = await getToken(apiBase, authEmail, ownPassword, ip); }
    catch (e) { return signInFailed(res, e); }
    if (email !== me.email) {
      try {
        const rows = await asViewer(me.email, "/api/timetable/" + encodeURIComponent(email));
        const p = (await storedDirectory().catch(() => [])).find(x => x.email === email) || {};
        const profile = renamePerson(await nameOverrides(), { emailAddress: email, firstname: p.first || "", lastname: p.last || "", groups: p.year ? ["student", "yr" + p.year] : ["student"] });
        return res.status(200).json({ email, timetable: rows, bellTimes: BELLS, startDate: CYCLE_START, ownLogin: true, source: "shared", profile });
      } catch (e) {
        if (!e.hint) console.error("shared timetable:", e.message);
        return res.status(e.status || 502).json({ error: e.hint ? e.message : "That timetable couldn't be read just now.", hint: e.hint });
      }
    }
    return res.status(200).json({ email, timetable: [], bellTimes: BELLS, startDate: CYCLE_START, ownLogin: true,
                                  profile: { emailAddress: email, groups: me.year ? ["student", "yr" + me.year] : ["student"] } });
  }

  try {
    let auth = await getToken(apiBase, authEmail, usingOwn ? ownPassword : password, ip);

    const fetchAll = async a => Promise.all([
      apiGet(apiBase, `/api/timetable/${encodeURIComponent(email)}`, a),
      apiGet(apiBase, "/api/timetable/bell-times", a).catch(() => null),
      apiGet(apiBase, "/api/timetable/settings/start-date", a).catch(() => null),
      apiGet(apiBase, `/api/user/${encodeURIComponent(email)}`, a).catch(() => null)
    ]);

    let [timetable, bellTimes, startDate, profile] = await fetchAll(auth);

    if (timetable === null) {                             // 401 → token refreshed
      auth = await getToken(apiBase, authEmail, usingOwn ? ownPassword : password, ip);
      [timetable, bellTimes, startDate, profile] = await fetchAll(auth);
    }

    if (!timetable) {
      return res.status(502).json({ error: "The school API did not return a timetable." });
    }

    // Cache at the edge briefly so repeat opens don't re-hit the school API.
    res.setHeader("Cache-Control", usingOwn
      ? "private, no-store"                       // never cache a personal login
      : "public, s-maxage=900, stale-while-revalidate=3600");

    return res.status(200).json({ email, timetable, bellTimes, startDate, profile: renamePerson(await nameOverrides(), scrub(profile)),
                                  ownLogin: usingOwn });
  } catch (error) {
    const status = error.status || 502;
    console.error("Timetable request failed:", error.message, `(apiBase=${apiBase})`);
    // Only surface messages this file authored (they carry a hint and contain no
    // secrets); anything else stays in the logs.
    return res.status(status).json({
      error: status === 404
        ? "No timetable was found for that address."
        : (error.hint ? error.message : "Unable to load the timetable from the school API."),
      hint: error.hint || undefined
    });
  }
}
