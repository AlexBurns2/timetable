/*
 * A student's Compass calendar link, kept with their account so it's pasted once and not again on each device.
 *
 * Whoever has the link can read that student's calendar, so it is kept like a password would be:
 *   - encrypted (AES-256-GCM) with a key made from SESSION_SECRET, which isn't in the database. The address is
 *     part of the lock, so one person's row can't be put in another's place.
 *   - used here and nowhere else: no route ever sends it back, not even to its owner, and it is never logged.
 *   - kept only when they ask (keep: true), and deleted by Remove in Settings.
 * Changing SESSION_SECRET makes every kept link unreadable: people are simply asked for it again.
 *
 * Table compass_link (SETUP.md, "Calendar links"). Until it's made nothing is kept, and the link stays on the device.
 */
import { db } from "./_supabase.js";
import { keyFor } from "./_session.js";

const { subtle } = globalThis.crypto, bytes = s => new TextEncoder().encode(s);
const key = () => subtle.importKey("raw", keyFor("compass-link"), "AES-GCM", false, ["encrypt", "decrypt"]);

export async function seal(email, link) {
  const iv = globalThis.crypto.getRandomValues(new Uint8Array(12));
  const ct = await subtle.encrypt({ name: "AES-GCM", iv, additionalData: bytes(email) }, await key(), bytes(link));
  return "v1." + Buffer.from(iv).toString("base64url") + "." + Buffer.from(ct).toString("base64url");
}
export async function unseal(email, text) {
  const m = String(text || "").match(/^v1\.([\w-]{16})\.([\w-]{20,4000})$/); if (!m) return null;
  try {
    return new TextDecoder().decode(await subtle.decrypt({ name: "AES-GCM", iv: Buffer.from(m[1], "base64url"), additionalData: bytes(email) },
      await key(), Buffer.from(m[2], "base64url")));
  } catch { return null; }
}

const missing = e => /does not exist|schema cache|relation/i.test(String(e && e.message));
/* the link, or null when there isn't one (or it can't be opened any more) */
export async function keptLink(email) {
  if (!db) return null;
  const { data, error } = await db.from("compass_link").select("link").eq("email", email).maybeSingle();
  if (error) { if (missing(error)) return null; throw new Error("calendar link read: " + error.message); }
  return data ? unseal(email, data.link) : null;
}
export async function keepLink(email, link) {
  if (!db) return false;
  const { error } = await db.from("compass_link").upsert({ email, link: await seal(email, link), updated_at: new Date().toISOString() });
  if (error) console.error("calendar link save:", error.message);
  return !error;
}
export async function dropLink(email) {
  if (!db) return true;
  const { error } = await db.from("compass_link").delete().eq("email", email);
  if (error && !missing(error)) throw new Error("calendar link delete: " + error.message);
  return true;
}
