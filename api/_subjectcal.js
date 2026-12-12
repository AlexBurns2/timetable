/*
 * Subject calendar: events that belong to a course rather than to a person,
 * such as "Physics exam, Thu 5 Nov, 9:00". Everyone whose timetable has that
 * course sees them. Since 3 December 2026 only someone who takes the course (by
 * their school timetable, checked here) can add one, fix one or take one down,
 * and a moderator can do any; anyone could before, which let someone wipe a
 * class's exam dates without a trace. Each row remembers who made it and who
 * last changed it, and that name is shown beside the event. A removed event is
 * kept, marked with when and by whom (deleted_at, deleted_by), so it can be put
 * back: in Supabase, set deleted_at to null.
 *
 * Served by /api/calendar (anything with ?subject=1 comes here), so it
 * doesn't count as a function of its own: the Hobby plan allows twelve.
 *
 * GET  /api/calendar?subject=1&courses=physics yr11|chemistry yr11  → { events:[…] }
 * POST /api/calendar?subject=1 {action:'save', event}                → { id }
 * POST /api/calendar?subject=1 {action:'delete', id}                 → { ok:true }
 *
 * A course is named the way the school timetable names it (its CourseName,
 * e.g. "Physics Yr11"), lowercased, so Year 11 and Year 12 Physics are kept
 * apart. Reading and writing both need the same verified school login as
 * everything else: an event carries what a student wrote and who last changed it.
 *
 * Table (Supabase → SQL editor):
 *   create table subject_event (
 *     id          text primary key,
 *     course      text not null,          -- "physics yr11"
 *     title       text not null,
 *     day         text not null,          -- YYYY-MM-DD
 *     starts      text,                   -- HH:MM, or null for all day
 *     ends        text,                   -- HH:MM
 *     notes       text,
 *     created_by  text not null,
 *     updated_by  text not null,
 *     updated_at  timestamptz not null default now()
 *   );
 *   create index subject_event_course_idx on subject_event (course, day);
 *   -- RLS off: only the service-role key touches it.
 *   -- (3 December 2026) removals are kept: until this is run, a removal deletes the row as before
 *   alter table subject_event add column if not exists deleted_at timestamptz, add column if not exists deleted_by text;
 */

import { db, whoami, isAdmin } from "./_supabase.js";
import { limited, slowDown } from "./_limit.js";
import { displayNames, withName } from "./_names.js";
import { fetchAsOwner } from "./timetable.js";

let NAMES = new Map();
const cap = s => s ? s[0].toUpperCase() + s.slice(1).toLowerCase() : s;
function nameFromEmail(email) {
  const parts = String(email).split("@")[0].split(".").filter(Boolean);
  if (parts.length >= 2) return cap(parts[0]) + " " + cap(parts[1].replace(/\d+$/, ""));
  return cap(parts[0] || "") || "Someone";
}

const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
const clean = (v, n) => String(v == null ? "" : v).slice(0, n).trim();
const course = v => clean(v, 80).toLowerCase().replace(/\s+/g, " ");
const isDay = v => /^\d{4}-\d{2}-\d{2}$/.test(String(v || ""));
const isTime = v => /^\d{2}:\d{2}$/.test(String(v || ""));
const MAX_COURSES = 20;
/* the courses someone takes, as course() names them, from their school timetable (read as the server account), kept 6 hours */
const courseCache = new Map();
async function coursesOf(me) {
  if (me.classes) return new Set(me.classes.map(([, name]) => course(name)).filter(Boolean));     // what their sign-in carries, since Compass (_session.js)
  const email = String(me.email).toLowerCase();
  const hit = courseCache.get(email);
  if (hit && Date.now() - hit.at < 6 * 3600e3) return hit.set;
  const raw = await fetchAsOwner("/api/timetable/" + encodeURIComponent(email));
  const rows = Array.isArray(raw) ? raw : (raw && (raw.timetable || raw.Timetable)) || [];
  const set = new Set(rows.map(r => course(r.CourseName || r.courseName || "")).filter(Boolean));
  if (courseCache.size > 2000) courseCache.clear();
  courseCache.set(email, { at: Date.now(), set });
  return set;
}
/* the column that keeps removals, once it's there */
let delCol = { at: 0, ok: null };
async function keepsRemovals() {
  if (delCol.ok !== null && Date.now() - delCol.at < 10 * 60e3) return delCol.ok;
  const { error } = await db.from("subject_event").select("deleted_at").limit(1);
  delCol = { at: Date.now(), ok: !error };
  return delCol.ok;
}
const MAX_PER_COURSE = 300;

const shape = r => ({
  id: r.id, course: r.course, title: r.title, day: r.day,
  start: r.starts || null, end: r.ends || null, notes: r.notes || "",
  by: withName(NAMES, r.updated_by, nameFromEmail(r.updated_by)), at: r.updated_at
});

export async function subjectHandler(req, res) {
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, X-School-Email, X-School-Password");
  res.setHeader("Cache-Control", "private, no-store");
  if (req.method === "OPTIONS") return res.status(204).end();
  if (!db) return res.status(503).json({ error: "Subject events aren't set up on the server yet." });
  if (req.method !== "GET" && req.method !== "POST") return res.status(405).json({ error: "Method not allowed" });
  const me = await whoami(req);
  if (!me) return res.status(401).json({ error: req.method === "GET" ? "Sign in on the main timetable to see subject events."
                                                                    : "Sign in on the main timetable to add or change subject events." });
  NAMES = await displayNames();

  if (req.method === "GET") {
    const courses = [...new Set(String(req.query.courses || "").split("|").map(course).filter(Boolean))].slice(0, MAX_COURSES);
    if (!courses.length) return res.status(200).json({ events: [] });
    let q = db.from("subject_event")
      .select("id, course, title, day, starts, ends, notes, updated_by, updated_at")
      .in("course", courses);
    if (await keepsRemovals()) q = q.is("deleted_at", null);
    const { data, error } = await q.order("day", { ascending: true }).limit(2000);
    if (error) { console.error("subjectcal read:", error.message); return res.status(502).json({ error: "Couldn't load subject events." }); }
    return res.status(200).json({ events: (data || []).map(shape) });
  }

  const email = String(me.email).toLowerCase();
  if (limited("subjectcal:" + email, 40, 10 * 60e3)) return slowDown(res);

  let body = req.body;
  if (typeof body === "string") { try { body = JSON.parse(body); } catch { body = null; } }
  body = body || {};

  /* yours to change: a course you take (a moderator: any) */
  const mod = isAdmin(email);
  const mayChange = async c => {
    if (mod) return true;
    try { return (await coursesOf(me)).has(c); }
    catch (e) { console.error("subjectcal classes:", e.message); return null; }
  };
  const refuse = ok => ok === null ? res.status(502).json({ error: "Link your Compass calendar on the timetable page first, so the site knows you take this subject." })
    : res.status(403).json({ error: "Only people who take this subject can change its events." });

  if (body.action === "delete") {
    const id = clean(body.id, 60), keep = await keepsRemovals();
    const { data: had } = await db.from("subject_event").select("course" + (keep ? ", deleted_at" : "")).eq("id", id).maybeSingle();
    if (!had || had.deleted_at) return res.status(200).json({ ok: true });
    const ok = await mayChange(had.course); if (!ok) return refuse(ok);
    const { error } = keep
      ? await db.from("subject_event").update({ deleted_at: new Date().toISOString(), deleted_by: email }).eq("id", id)
      : await db.from("subject_event").delete().eq("id", id);
    if (error) return res.status(502).json({ error: "Couldn't remove that." });
    return res.status(200).json({ ok: true });
  }

  const ev = body.event || {};
  const row = {
    course: course(ev.course), title: clean(ev.title, 140), day: clean(ev.day, 10),
    starts: isTime(ev.start) ? ev.start : null, ends: isTime(ev.end) ? ev.end : null,
    notes: clean(ev.notes, 600), updated_by: email, updated_at: new Date().toISOString()
  };
  if (!row.course) return res.status(400).json({ error: "Pick the subject this is for." });
  if (!row.title) return res.status(400).json({ error: "Give the event a name." });
  if (!isDay(row.day)) return res.status(400).json({ error: "That date isn't valid." });
  if (row.starts && row.ends && row.ends < row.starts) row.ends = null;
  { const ok = await mayChange(row.course); if (!ok) return refuse(ok); }

  if (ev.id) {
    const keep = await keepsRemovals();
    const { data: existing } = await db.from("subject_event").select("id, course" + (keep ? ", deleted_at" : "")).eq("id", String(ev.id)).maybeSingle();
    if (!existing || existing.deleted_at) return res.status(404).json({ error: "That event has been removed." });
    if (existing.course !== row.course) { const ok = await mayChange(existing.course); if (!ok) return refuse(ok); }   // moving it out of a class is changing that class
    const { error } = await db.from("subject_event").update(row).eq("id", String(ev.id));
    if (error) { console.error("subjectcal update:", error.message); return res.status(502).json({ error: "Couldn't save that." }); }
    return res.status(200).json({ id: String(ev.id) });
  }

  let cq = db.from("subject_event").select("id", { count: "exact", head: true }).eq("course", row.course);
  if (await keepsRemovals()) cq = cq.is("deleted_at", null);
  const { count } = await cq;
  if ((count || 0) >= MAX_PER_COURSE) return res.status(400).json({ error: "That subject has too many events saved." });
  const id = newId();
  const { error } = await db.from("subject_event").insert({ id, ...row, created_by: email });
  if (error) { console.error("subjectcal insert:", error.message); return res.status(502).json({ error: "Couldn't save that." }); }
  return res.status(200).json({ id });
}
