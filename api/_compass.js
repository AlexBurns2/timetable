/*
 * The timetable, from Compass (the school's system since December 2026).
 *
 * Compass gives everyone a calendar link of their own ("Sync schedule"): a
 * read-only address holding nothing but their calendar, which they can reset in
 * Compass at any time. The browser keeps it and sends it here; this reads the
 * calendar once, turns it into the timetable the pages already understand (the old
 * system's shape: DayName "MonA", Period, CourseName, ClassCode, RoomCode,
 * TeacherName, StartTime, EndTime) and hands it back. The link and the calendar are
 * never saved or logged, and only this school's Compass is ever fetched.
 *
 * It also takes Compass's own calendar data (the JSON its calendar page loads), for
 * anyone whose link isn't switched on.
 */
export const COMPASS_HOST = "nbscmanly-nsw.compass.education";
const FEED_PATH = /^\/download\/sharedcalendar\.aspx$/i;
const MAX_BYTES = 6 * 1024 * 1024, ZONE = "Australia/Sydney";
const fail = (status, message, hint) => Object.assign(new Error(message), { status, hint: hint || "compass" });

/* the fortnight: week A began on Monday 3 February 2025, and the weeks alternate
   from there, holidays included (the old system's own rule and date) */
export const CYCLE_START = "2025-02-03";

/* Bell times, read off Compass's own calendar. Wednesday runs late from period 4;
   its recess, period 3 and lunch aren't known from that, so they're left out and a
   Wednesday period 3 goes by the lesson's own times. */
const DAY = [["1", "08:55", "09:50", "T"], ["2", "09:50", "10:45", "T"], ["R", "10:45", "11:05", "R"], ["3", "11:05", "12:00", "T"],
  ["4", "12:00", "12:55", "T"], ["L", "12:55", "13:35", "R"], ["5", "13:35", "14:30", "T"], ["6", "14:30", "15:25", "T"]];
const WED = [["1", "08:55", "09:50", "T"], ["2", "09:50", "10:45", "T"], ["4", "13:00", "13:55", "T"], ["5", "13:55", "14:50", "T"]];
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"];
export const BELLS = ["A", "B"].flatMap(w => DAYS.flatMap(d => (d === "Wed" ? WED : DAY)
  .map(([Period, StartTime, EndTime, Type]) => ({ DayName: d + w, Period, StartTime, EndTime, Type }))));

/* ── the link ── */
export function readLink(raw) {
  let u;
  try { u = new URL(String(raw || "").trim().slice(0, 1000).replace(/^webcals?:/i, "https:")); }
  catch { throw fail(400, "That doesn't look like a link. Copy the whole calendar link from Compass."); }
  if (u.protocol !== "https:" || u.port || u.username || u.password || !/(^|\.)compass\.education$/i.test(u.hostname))
    throw fail(400, "That isn't a Compass link. Copy the calendar link from Compass.");
  if (u.hostname.toLowerCase() !== COMPASS_HOST) throw fail(400, "That's another school's Compass.");
  if (!FEED_PATH.test(u.pathname)) throw fail(400, "That's a Compass page, not your calendar link. Look for Sync Schedule in Compass.");
  return u;
}
export async function fetchFeed(raw, get = fetch) {
  const url = readLink(raw);
  let res;
  try {
    res = await get(url, { redirect: "manual", signal: AbortSignal.timeout(20000),
      headers: { Accept: "text/calendar, text/plain;q=0.9", "User-Agent": "msc-unofficial-calendar" } });
  } catch (e) { console.error("compass feed:", e.name); throw fail(502, "Couldn't reach Compass. Try again in a minute."); }
  if (res.status >= 300 && res.status < 400) throw fail(400, "Compass didn't accept that link. Copy it again from Compass.", "compass-link");
  if (!res.ok) { console.error("compass feed status", res.status); throw fail(502, "Compass didn't answer (" + res.status + "). Try again in a minute."); }
  const reader = res.body.getReader(), chunks = []; let n = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    n += value.byteLength;
    if (n > MAX_BYTES) { await reader.cancel(); throw fail(413, "That calendar is too big to read."); }
    chunks.push(value);
  }
  const text = Buffer.concat(chunks).toString("utf8");
  if (!/BEGIN:VCALENDAR/i.test(text)) throw fail(400, "Compass didn't accept that link. Copy it again from Compass.", "compass-link");
  return text;
}

/* ── reading it ── */
const clock = new Intl.DateTimeFormat("en-GB", { timeZone: ZONE, hour12: false, weekday: "short", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" });
/* an instant, on the school's clock: { day:"Mon", date:"2026-12-07", time:"08:55" } */
export function onClock(ms) {
  const p = {};
  for (const x of clock.formatToParts(new Date(ms))) p[x.type] = x.value;
  return { day: p.weekday, date: p.year + "-" + p.month + "-" + p.day, time: (p.hour === "24" ? "00" : p.hour) + ":" + p.minute };
}
export const weekOf = date => Math.floor((Date.parse(date) - Date.parse(CYCLE_START)) / (7 * 864e5)) % 2 ? "B" : "A";

const mins = t => +t.slice(0, 2) * 60 + +t.slice(3, 5);
const CODE = /(?:^|[^A-Za-z0-9])(\d{1,2}[A-Z]{2,}[A-Z0-9]*)(?![A-Za-z0-9])/;
const ROOM = /(?:^|[^A-Za-z0-9])([A-Z]{1,3}\d{3,5}(?:\.\d{1,4})?)(?![A-Za-z0-9])/;
const strip = s => String(s == null ? "" : s).replace(/<(s|strike|del)\b[^>]*>.*?<\/\1>/gis, " ").replace(/<[^>]*>/g, " ")
  .replace(/&nbsp;/gi, " ").replace(/&amp;/gi, "&").replace(/\s+/g, " ").trim();
const cut = (s, n) => strip(s).slice(0, n);

/* subjects by the letters in a class code, for a calendar that gives only the code */
const SUBJECTS = { PHYS: "Physics", CHEM: "Chemistry", BIOL: "Biology", ENGST: "Engineering Studies", ENA: "English Advanced", ENX: "English Extension",
  ENS: "English Standard", MAX1: "Mathematics Extension 1", MAX2: "Mathematics Extension 2", MAA: "Mathematics Advanced", MAS: "Mathematics Standard",
  /* not seen yet: only beginnings that can't mean anything else. A code that isn't here is shown as it is */
  ECON: "Economics", BUSI: "Business Studies", BUSS: "Business Studies", LEGA: "Legal Studies", LEGS: "Legal Studies", MODH: "Modern History", MHIS: "Modern History",
  ANCH: "Ancient History", AHIS: "Ancient History", HIST: "History", GEOG: "Geography", MUSI: "Music", DRAM: "Drama", VART: "Visual Arts", VISA: "Visual Arts",
  PDHP: "PDHPE", FREN: "French", JAPA: "Japanese", CHIN: "Chinese", GERM: "German", LATI: "Latin", SOFT: "Software Engineering", PSYC: "Psychology",
  ENGL: "English", MATH: "Mathematics", SCIE: "Science", COMM: "Commerce" };
function subjectFromCode(code) {
  const m = code.match(/^(\d{1,2})([A-Z0-9]+)$/); if (!m) return "";
  const k = Object.keys(SUBJECTS).sort((a, b) => b.length - a.length).find(x => m[2].startsWith(x));
  return k ? SUBJECTS[k] + " Yr" + m[1] : "";
}

/* Compass's own data → { start, end, code, subject, room, teacher, period } */
export function fromJson(list) {
  const rows = [];
  for (const e of (Array.isArray(list) ? list : []).slice(0, 4000)) {
    if (!e || e.allDay || Number(e.activityType) !== 1) continue;
    const start = Date.parse(e.start), end = Date.parse(e.finish); if (!(end > start)) continue;
    const loc = (Array.isArray(e.locations) && e.locations[0]) || {}, man = (Array.isArray(e.managers) && e.managers[0]) || {};
    rows.push({ start, end, code: cut(e.title, 40), subject: cut(e.subjectLongName, 120), period: cut(e.period, 10),
                room: cut(loc.locationName, 60), teacher: cut(man.managerImportIdentifier, 60) });
  }
  return rows;
}

/* The calendar feed. A lesson there is (a real one, 12 December 2026):
     SUMMARY:11PHYSC6   LOCATION:CR1007.118   DESCRIPTION:Attending Staff : ASMITH   STATUS:CONFIRMED
   so no subject name, and a cancelled lesson isn't marked: it still says CONFIRMED. A changed room is simply
   there as the room. Other schools' wordings may differ, so each part is still looked for by its shape: the
   class code, the subject in brackets or after a dash, a room like AB1234.5, the teacher last.
   Anything with a time and no class code is an event (an exam, an excursion): rows.events. */
const unesc = s => s.replace(/\\n/gi, "\n").replace(/\\([,;\\])/g, "$1");
export function fromIcs(text) {
  const rows = []; rows.events = [];
  for (const raw of String(text).replace(/\r?\n[ \t]/g, "").split("BEGIN:VEVENT").slice(1, 8001)) {
    const body = raw.split("END:VEVENT")[0];
    const get = name => { const m = body.match(new RegExp("^" + name + "((?:;[^:\\r\\n]*)?):(.*)$", "mi")); return m ? { p: m[1], v: m[2].trim() } : null; };
    const at = f => {
      const m = f && f.v.match(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?(Z?)/); if (!m) return NaN;
      const utc = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);
      if (m[7]) return utc;
      const c = onClock(utc), off = Date.parse(c.date + "T" + c.time + "Z") - utc;      // a school clock time
      const guess = utc - off, c2 = onClock(guess);
      return guess - (Date.parse(c2.date + "T" + c2.time + "Z") - utc);
    };
    const start = at(get("DTSTART")), end = at(get("DTEND"));
    if (!(end > start)) continue;
    const sum = strip(unesc((get("SUMMARY") || { v: "" }).v)), loc = strip(unesc((get("LOCATION") || { v: "" }).v));
    const descRaw = unesc((get("DESCRIPTION") || { v: "" }).v), desc = strip(descRaw);
    const code = (sum.match(CODE) || desc.match(CODE) || [])[1];
    if (!code && sum && end - start <= 12 * 3600e3 && !/CANCEL/i.test((get("STATUS") || { v: "" }).v)) rows.events.push({ start, end, title: cut(sum, 80), place: cut(loc, 60) });
    if (!code || end - start > 5 * 3600e3) continue;
    const all = sum + " | " + desc;
    let subject = (all.match(/\(([^()]*[A-Za-z]{3}[^()]*)\)/) || [])[1] || "";
    const bits = sum.split(/\s+[-–—|]\s+/).map(s => s.trim()).filter(Boolean);
    const rest = bits.filter(b => !b.includes(code) && !ROOM.test(b) && !/^\(.*\)$/.test(b) && !/^\d{1,2}:\d{2}/.test(b) && b !== loc);
    if (!subject && rest.length) subject = rest.shift();
    if (!subject) { const left = sum.replace(code, "").replace(/^[\s:,\-–—]+|[\s:,\-–—]+$/g, ""); if (/[A-Za-z]{3}/.test(left) && left !== loc) subject = left; }
    const yr = (code.match(/^\d{1,2}/) || [])[0];
    if (subject && yr && !/\b(yr|year)\s*\.?\s*\d/i.test(subject)) subject += " Yr" + yr;
    const teacher = (descRaw.match(/(?:teacher|staff|manager|with)s?\s*:\s*([^\n|<]+)/i) || [])[1] || rest.filter(b => !subject.startsWith(b)).pop() || "";
    const period = (all.match(/\bperiod\s*:?\s*(\d)\b/i) || [])[1] || "";
    rows.push({ start, end, code: code.slice(0, 40), subject: cut(subject || subjectFromCode(code), 120), period,
                room: cut(loc || (all.match(ROOM) || [])[1], 60), teacher: cut(teacher, 60) });
  }
  return rows;
}

/* which period a lesson is: what Compass says, or the bell it starts at */
function periodOf(row, day, time) {
  const said = String(row.period || "").match(/^\s*(?:period\s*|p)?(\d{1,2})\s*$/i);
  if (said) return said[1];
  const bells = (day === "Wed" ? WED : DAY).filter(b => b[3] === "T"), t = mins(time);
  const hit = bells.find(b => Math.abs(mins(b[1]) - t) <= 10);
  if (hit) return hit[0];
  if (day === "Wed" && t >= mins("10:45") && t < mins("13:00")) return "3";
  const inside = bells.find(b => t >= mins(b[1]) && t < mins(b[2]));
  if (inside) return inside[0];
  /* before the first bell is period 0, after the last one the next number on (Wednesday has no period 6 of its own).
     Neither is in the bells above, so they go by the lesson's own times. */
  if (t < mins(bells[0][1])) return "0";
  const end = mins(bells[bells.length - 1][2]);
  return t < end ? "" : day === "Wed" && t < mins("15:25") ? "6" : "7";
}
const most = list => {                                 // the commonest; the later one when it's even
  const n = new Map(); list.forEach((v, i) => { if (v) { const c = n.get(v) || { n: 0, i }; c.n++; c.i = i; n.set(v, c); } });
  return ([...n].sort((a, b) => b[1].n - a[1].n || b[1].i - a[1].i)[0] || [""])[0];
};
/* "smithj" → "Smithj", "ASMITH" → "A Smith"; an address or a proper name is left alone */
const nameOf = t => /^[A-Z]{4,}\d*$/.test(t) ? t[0] + " " + t[1] + t.slice(2).replace(/\d+$/, "").toLowerCase() : /^[a-z]+(?:[ .'-][a-z]+)*\d*$/.test(t) ? t.replace(/\d+$/, "").replace(/[a-z]+/g, w => w[0].toUpperCase() + w.slice(1)).replace(/\./g, " ") : t;

/* Dated lessons → the fortnight. The same slot seen in several weeks takes the class
   it most often holds. Only lessons from this year and within about ten weeks either
   side count, so last year's classes don't linger. */
export function toTimetable(rows, now = Date.now()) {
  const near = rows.filter(r => Math.abs(r.start - now) < 75 * 864e5), year = onClock(now).date.slice(0, 4);
  const thisYear = near.filter(r => onClock(r.start).date.startsWith(year)), ahead = near.filter(r => r.start > now);
  const use = thisYear.length ? thisYear : ahead.length ? ahead : near;
  const slots = new Map();
  for (const r of use.sort((a, b) => a.start - b.start)) {
    const a = onClock(r.start), b = onClock(r.end); if (!DAYS.includes(a.day)) continue;
    const period = periodOf(r, a.day, a.time); if (!period) continue;
    const key = a.day + weekOf(a.date) + "|" + period;
    if (!slots.has(key)) slots.set(key, []);
    slots.get(key).push({ ...r, from: a.time, to: b.time });
  }
  const timetable = [];
  for (const [key, list] of slots) {
    const [DayName, Period] = key.split("|"), code = most(list.map(x => x.code)), mine = list.filter(x => x.code === code);
    timetable.push({ DayName, Period, StartTime: most(mine.map(x => x.from)), EndTime: most(mine.map(x => x.to)),
      CourseName: most(mine.map(x => x.subject)) || code, ClassCode: code, TeacherName: nameOf(most(mine.map(x => x.teacher))), RoomCode: most(mine.map(x => x.room)) });
  }
  const order = d => "AB".indexOf(d[3]) * 5 + DAYS.indexOf(d.slice(0, 3));
  timetable.sort((a, b) => order(a.DayName) - order(b.DayName) || +a.Period - +b.Period);
  /* the year these classes are from: over summer it can be last year's still */
  return { timetable, year: use.length ? +onClock(use[use.length - 1].start).date.slice(0, 4) : null, weeks: ["A", "B"].filter(w => timetable.some(r => r.DayName[3] === w)) };
}
/* the year someone's classes are for, for their own copy of the timetable only (never for who may see what) */
/* What's different on particular days, from this week to five weeks on, for the page to show over the fortnight:
     { date, period, code, room }            a lesson that isn't in the room that slot nearly always has
     { date, start, end, title, place }      an event; ones that come round every week (a break, sport) are left out */
export function changesIn(rows, timetable, now = Date.now()) {
  const soon = t => t > now - 7 * 864e5 && t < now + 35 * 864e5, out = [], slots = new Map();
  for (const r of rows) {
    if (!r.room || Math.abs(r.start - now) > 75 * 864e5) continue;
    const a = onClock(r.start), period = DAYS.includes(a.day) && periodOf(r, a.day, a.time); if (!period) continue;
    const key = a.day + weekOf(a.date) + "|" + period + "|" + r.code;
    if (!slots.has(key)) slots.set(key, { n: {}, list: [] });
    const s = slots.get(key); s.n[r.room] = (s.n[r.room] || 0) + 1; s.list.push({ date: a.date, period, code: r.code, room: r.room, at: r.start });
  }
  for (const t of timetable) {
    const s = slots.get([t.DayName, t.Period, t.ClassCode].join("|")), usual = t.RoomCode; if (!s || !usual) continue;
    for (const { at, ...x } of s.list) if (soon(at) && x.room !== usual && s.n[usual] >= 2 && s.n[usual] > s.n[x.room]) out.push(x);
  }
  const days = new Map(), events = rows.events || [];
  for (const e of events) { if (!days.has(e.title)) days.set(e.title, new Set()); days.get(e.title).add(onClock(e.start).date); }
  for (const e of events) {
    if (!soon(e.start) || days.get(e.title).size > 2) continue;
    const a = onClock(e.start);
    out.push({ date: a.date, start: a.time, end: onClock(e.end).time, title: e.title,
               place: /\d|[a-z]/.test(e.place) ? e.place : e.place.toLowerCase().replace(/\b[a-z]/g, c => c.toUpperCase()) });
  }
  return out.sort((a, b) => a.date < b.date ? -1 : a.date > b.date ? 1 : 0).slice(0, 80);
}

export const yearOfClasses = tt => +most(tt.map(r => (String(r.ClassCode).match(/^(7|8|9|10|11|12)(?=[A-Z])/) || [])[1])) || null;
