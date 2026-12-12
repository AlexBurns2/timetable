/*
 * Signing in without the school's old system (12 December 2026: the school moved
 * to Compass and the intranet, which used to check everyone's password, closed).
 *
 * You prove an address is yours by reading a code sent to it; the site never sees
 * a password. Both the code and the sign-in it earns are signed, not stored:
 *
 *   code      eight characters worked out from the address and the time (an HMAC),
 *             good for 10 to 20 minutes. Nothing is written down, so there's no
 *             table to set up and nothing to leak. 32^8 possibilities, and wrong
 *             tries are counted (timetable.js).
 *   session   "msc1.<address, year, dates>.<signature>", kept by the browser where
 *             the password used to be (tt.creds.password) and sent in the same
 *             header, so every page and route works as before. Lasts 200 days.
 *
 * Once your Compass link has been read, the sign-in also says which classes you're in
 * (code and course), so the routes that ask "do you take this?" (class threads, the
 * subject calendar, class polls) know without asking anyone or keeping a timetable.
 *
 * The signing key comes from SESSION_SECRET, or from the database's service key if
 * that isn't set. Changing it signs everyone out.
 */
import { createHmac, timingSafeEqual } from "node:crypto";

const PREFIX = "msc1.", DAY = 864e5, SESSION_DAYS = 200, CODE_MS = 10 * 60e3;
const ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";        // no I, L, O or U: nothing to misread
const base = () => process.env.SESSION_SECRET || process.env.SUPABASE_SERVICE_ROLE_KEY || "";
export const canSign = () => base().length >= 20;
export const keyFor = use => {
  if (!canSign()) throw Object.assign(new Error("Signing in isn't set up on the server."), { status: 503 });
  return createHmac("sha256", base()).update("msc-unofficial|" + use).digest();
};
const b64 = x => Buffer.from(x).toString("base64url");
const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && timingSafeEqual(x, y); };

/* the school year a date falls in: Year 11 in 2026 is Year 12 in 2027 */
export const schoolYear = (ms = Date.now()) => +new Date(ms + 11 * 3600e3).toISOString().slice(0, 4);
/* someone's year now, from their year when it was last known; null once they've finished */
export const yearNow = (year, knownAt, now = Date.now()) => {
  const y = Number(year);
  if (!(y >= 7 && y <= 12)) return null;
  const moved = y + Math.max(0, schoolYear(now) - schoolYear(knownAt || now));
  return moved <= 12 ? moved : null;
};

export const isSession = s => String(s || "").startsWith(PREFIX);
/* classes: [[code, course], …] read from their own Compass link, if there is one */
export function mintSession(email, year, classes, now = Date.now()) {
  const c = (classes || []).slice(0, 16).map(([code, course]) => [String(code).slice(0, 24), String(course).slice(0, 60)]);
  const body = b64(JSON.stringify({ e: String(email).toLowerCase(), y: year ? Number(year) : null, i: now, x: now + SESSION_DAYS * DAY, ...(c.length ? { c } : {}) }));
  return PREFIX + body + "." + createHmac("sha256", keyFor("session")).update(body).digest("base64url");
}
/* { email, year, classes } for a good one; null for one that's forged, damaged or too old */
export function readSession(token, now = Date.now()) {
  const m = String(token || "").match(/^msc1\.([\w-]{10,4000})\.([\w-]{43})$/);
  if (!m || !canSign()) return null;
  if (!same(m[2], createHmac("sha256", keyFor("session")).update(m[1]).digest("base64url"))) return null;
  try {
    const p = JSON.parse(Buffer.from(m[1], "base64url").toString("utf8"));
    if (!p || typeof p.e !== "string" || !(p.x > now) || !(p.i <= now + 5 * 60e3)) return null;
    const classes = Array.isArray(p.c) && schoolYear(p.i) === schoolYear(now) ? p.c : null;      // last year's classes don't count
    return { email: p.e, year: yearNow(p.y, p.i, now), classes };
  } catch { return null; }
}

function codeIn(email, slot) {
  const h = createHmac("sha256", keyFor("code")).update(String(email).toLowerCase() + "|" + slot).digest();
  let out = "";
  for (let i = 0; i < 8; i++) out += ALPHABET[h[i] & 31];
  return out;
}
export const codeFor = (email, now = Date.now()) => codeIn(email, Math.floor(now / CODE_MS));
/* as typed: spaces and dashes don't matter, nor does O for 0 or I and L for 1 */
export const tidyCode = s => String(s || "").toUpperCase().replace(/[^0-9A-Z]/g, "").replace(/O/g, "0").replace(/[IL]/g, "1");
export function checkCode(email, typed, now = Date.now()) {
  const c = tidyCode(typed), slot = Math.floor(now / CODE_MS);
  if (c.length !== 8) return false;
  return [slot, slot - 1].map(s => same(c, codeIn(email, s))).some(Boolean);
}
export const showCode = c => c.slice(0, 4) + "-" + c.slice(4);
