/*
 * Timetables students have chosen to share (since Compass, which only gives people their own).
 *
 * The rule, checked here for every request: you see other people's only while you share yours. Sharing is asked for,
 * never assumed; stopping deletes the copy. What's shared is the fortnight itself (classes, rooms, teachers), read from
 * the student's own Compass link by the server, so nobody can post a made-up one. Changes on particular days, events
 * (an exam, an excursion) and the link aren't shared.
 *
 * It answers the old school system's own addresses (/api/timetable/<email>, /api/timetable/class/<code>, …) in its own
 * shapes, so everything written for that works again for the people who share: the timetable page, class lists, free
 * periods, Guess Who's My classes, Six Degrees, Odd One Out, Whose Timetable?, Triplets' and Guess Who's timetable hints.
 * Someone who doesn't share is an error here, never an empty timetable: empty would read as "has no classes" (_names.js).
 *
 * Table shared_timetable (SETUP.md, "Shared timetables"). Until it's made, nobody is asked and nothing is shared.
 */
import { createHash } from "node:crypto";
import { db } from "./_supabase.js";
import { schoolYear } from "./_session.js";
import { BELLS, CYCLE_START } from "./_compass.js";

const TTL = 90e3, COLS = "email, year, rows, updated_at";
const missing = e => /does not exist|schema cache|relation/i.test(String(e && e.message));
const fail = (status, message, hint) => Object.assign(new Error(message), { status, hint });
export const NEED_SHARE = "Share your timetable first, and you can see everyone else's who shares. It's in Settings on the timetable page.";
const NOT_SHARED = "They haven't shared their timetable.";
export const squash = c => String(c == null ? "" : c).replace(/\s+/g, "").toUpperCase();
/* last year's classes don't count: a copy is good for the school year it was last read in */
const since = () => schoolYear() + "-01-01T00:00:00+11:00";

/* ── keeping it ── */
/* sharing already? Their copy is brought up to date if their classes changed. on: start sharing.
   from: the year the classes are from. Early in January that can still be last year, and last year's classes are
   never put down as this year's: a copy already kept waits for the new ones, a new one is dated to its own year.
   → true (shared) | false (not) | null (the table isn't there: don't ask) */
export async function refreshShare(me, timetable, on, from = schoolYear()) {
  if (!db || !me.year) return null;             // no year: not a student (sign-in is for the student list, and moderators)
  const { data, error } = await db.from("shared_timetable").select("sig, year, updated_at").eq("email", me.email).maybeSingle();
  if (error) { if (!missing(error)) console.error("shared timetable read:", error.message); return null; }
  if (!data && !on) return false;
  const old = from < schoolYear();
  if (data && old) return true;
  const rows = timetable.map(r => ({ DayName: r.DayName, Period: r.Period, StartTime: r.StartTime, EndTime: r.EndTime,
    CourseName: r.CourseName, ClassCode: r.ClassCode, TeacherName: r.TeacherName, RoomCode: r.RoomCode }));
  const sig = createHash("sha256").update(JSON.stringify(rows)).digest("base64url").slice(0, 24), year = me.year;
  if (data && data.sig === sig && data.year === year && Date.now() - Date.parse(data.updated_at) < 7 * 864e5) return true;
  const { error: e2 } = await db.from("shared_timetable").upsert({ email: me.email, year, sig, rows,
    codes: [...new Set(rows.map(r => squash(r.ClassCode)))], updated_at: old ? from + "-12-31T00:00:00Z" : new Date().toISOString() });
  if (e2) { console.error("shared timetable save:", e2.message); return !!data; }
  cache.delete(me.email);
  return true;
}
export async function stopSharing(email) {
  cache.delete(email); classes.clear();
  if (!db) return;
  const { error } = await db.from("shared_timetable").delete().eq("email", email);
  if (error && !missing(error)) throw new Error("shared timetable delete: " + error.message);
}

/* ── reading it ── */
const cache = new Map(), absent = new Map(), classes = new Map();       // email → { at, row } · email → when a whole year was read without them · code → { at, emails }
let noTable = false;                    // not made yet (SETUP.md): nobody can share, so nobody is told to
const fresh = x => x && Date.now() - x.at < TTL;
async function rowOf(email) {
  if (fresh(cache.get(email))) return cache.get(email).row;
  if (!db) return null;
  const { data, error } = await db.from("shared_timetable").select(COLS).eq("email", email).gte("updated_at", since()).maybeSingle();
  noTable = !!error && missing(error);
  if (error) { if (noTable) return null; throw fail(502, "Shared timetables couldn't be read just now. Try again in a minute.", "shared"); }
  if (data) { if (cache.size > 2000) cache.clear(); cache.set(email, { at: Date.now(), row: data }); }
  return data || null;
}
export const isSharing = async email => !!(await rowOf(String(email || "").toLowerCase()));
/* everyone in a year who shares, read in one go: the jobs that make the daily games ask for each person next.
   emails: the whole year, so those who don't share aren't asked about one at a time */
export async function shareYear(year, emails = []) {
  if (!db) return [];
  const { data, error } = await db.from("shared_timetable").select(COLS).eq("year", Number(year)).gte("updated_at", since()).limit(1000);
  if (error) { if (!missing(error)) console.error("shared timetables:", error.message); return []; }
  const at = Date.now(), got = new Set();
  for (const row of data || []) { cache.set(row.email, { at, row }); got.add(row.email); absent.delete(row.email); }
  for (const e of emails) if (!got.has(e)) absent.set(e, { at });
  return [...got];
}
async function inClass(code) {
  const key = squash(code);
  if (fresh(classes.get(key))) return classes.get(key).emails;
  if (!db || !key) return [];
  const { data, error } = await db.from("shared_timetable").select("email, year").contains("codes", [key]).gte("updated_at", since()).limit(200);
  if (error) { if (missing(error)) return []; throw fail(502, "Shared timetables couldn't be read just now. Try again in a minute.", "shared"); }
  if (classes.size > 2000) classes.clear();
  classes.set(key, { at: Date.now(), emails: data || [] });
  return data || [];
}

/* the old system's addresses. undefined: nothing here answers that one (the staff list, say) */
export async function sharedPath(path) {
  if (path === "/api/timetable/bell-times") return BELLS;
  if (path === "/api/timetable/settings/start-date") return CYCLE_START;
  let m = path.match(/^\/api\/timetable\/class\/(.+)$/);
  if (m) {
    const { rosterList } = await import("./_names.js");
    const [list, roster] = await Promise.all([inClass(decodeURIComponent(m[1])), rosterList().catch(() => [])]);
    const who = new Map(roster.map(p => [p.email, p]));
    return list.map(({ email, year }) => { const p = who.get(email) || {}, y = p.year || year;
      return { emailAddress: email, firstname: p.first || "", lastname: p.last || "", year: y || "", groups: y ? ["student", "yr" + y] : ["student"] }; });
  }
  m = path.match(/^\/api\/timetable\/([^/]+@[^/]+|[^/]+%40[^/]+)$/);
  if (!m) return undefined;
  const email = decodeURIComponent(m[1]).toLowerCase();
  const row = !fresh(cache.get(email)) && fresh(absent.get(email)) ? null : await rowOf(email);
  if (!row) throw fail(404, NOT_SHARED, "not-shared");
  return row.rows;
}
/* the same, for someone who asked: they have to be sharing too */
export async function asViewer(viewer, path) {
  await needShare(viewer);
  return sharedPath(path);
}
export async function needShare(email) {
  if (await isSharing(email)) return;
  if (db && !noTable) {                         // sharing, but with last year's classes still (January)
    const { data } = await db.from("shared_timetable").select("email").eq("email", String(email || "").toLowerCase()).maybeSingle();
    if (data) throw fail(404, "Other people's timetables come back once Compass has this year's classes.", "not-yet");
  }
  throw noTable ? fail(404, NOT_SHARED, "not-shared") : fail(403, NEED_SHARE, "share");
}

/* ── subject names ──
   The feed gives class codes only. Whose Timetable?'s saved days hold codes with the school's own names for them
   ("11PHYS C6": "Physics"), so a code the site doesn't know takes its name from there, when every day agrees on it. */
let learned = null, learnedAt = 0;
export async function nameCodes(timetable) {
  const todo = timetable.filter(r => r.ClassCode && r.CourseName === r.ClassCode);
  if (!db || !todo.length) return;
  if (!learned || Date.now() - learnedAt > 12 * 3600e3) {
    const { data, error } = await db.from("whose_puzzle").select("classes:puzzle->classes").order("date", { ascending: false }).limit(240);
    const names = new Map();
    for (const { classes: c } of (!error && data) || []) for (const [code, name] of Object.entries(c || {})) {
      const m = String(code).toUpperCase().match(/^\d{1,2}\s*([A-Z][A-Z0-9]*?)(?:\s+\S+)?$/);
      if (m && m[1].length >= 3 && /[A-Za-z]{3,}/.test(name) && squash(name) !== squash(code)) (names.get(m[1]) || names.set(m[1], new Set()).get(m[1])).add(String(name).trim());
    }
    learned = new Map([...names].filter(([, s]) => s.size === 1).map(([k, s]) => [k, [...s][0]])); learnedAt = Date.now();
  }
  const keys = [...learned.keys()].sort((a, b) => b.length - a.length);
  for (const r of todo) {
    const m = squash(r.ClassCode).match(/^(\d{1,2})([A-Z0-9]+)$/), k = m && keys.find(x => m[2].startsWith(x));
    if (k) r.CourseName = learned.get(k) + " Yr" + +m[1];
  }
}
