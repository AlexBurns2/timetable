/*
 * The site on Cloudflare Workers. The public files are served by Cloudflare
 * itself, free, without running this. This answers the rest: /api/*, "/", and
 * the short addresses in vercel.json (/poll, /q/…, /beta/…).
 *
 * The routes in /api are the same files Vercel runs. They're written for
 * Vercel's (req, res), so call() hands them one made from the web Request and
 * turns what they say into a Response.
 */
import "./env.js";
import { rewrite, redirect, headersFor } from "./rules.js";
import calendar from "../api/calendar.js";
import dailyGenerate from "../api/daily-generate.js";
import daily from "../api/daily.js";
import decks from "../api/decks.js";
import forum from "../api/forum.js";
import gamestate from "../api/gamestate.js";
import jim from "../api/jim.js";
import leaderboard from "../api/leaderboard.js";
import onboarding from "../api/onboarding.js";
import prefs from "../api/prefs.js";
import tetris from "../api/tetris.js";
import timetable from "../api/timetable.js";

const ROUTES = { calendar, "daily-generate": dailyGenerate, daily, decks, forum, gamestate, jim, leaderboard, onboarding, prefs, tetris, timetable };
const MAX_BODY = 4.5 * 1024 * 1024;                   // as Vercel allows
const JSON_TYPE = "application/json; charset=utf-8";
const problem = (status, error) => new Response(JSON.stringify({ error }), { status, headers: { "Content-Type": JSON_TYPE } });

/* who's asking, for the limits. Only Cloudflare's own header counts: anyone can send the others. A home's IPv6
   addresses change by the device and the day, so those count by the network (the first four groups) */
export function visitor(ip) {
  if (!ip || !ip.includes(":")) return ip || "";
  const [head, tail] = ip.split("::"), a = head ? head.split(":") : [], b = tail ? tail.split(":") : [];
  const full = tail === undefined ? a : [...a, ...Array(Math.max(0, 8 - a.length - b.length)).fill("0"), ...b];
  return full.slice(0, 4).map(x => x.replace(/^0+(?=.)/, "")).join(":") + "::";
}

function query(params) {
  const q = {};
  for (const k of new Set(params.keys())) { const v = params.getAll(k); q[k] = v.length > 1 ? v : v[0]; }
  return q;
}

async function bodyOf(request) {
  if (request.method === "GET" || request.method === "HEAD") return undefined;
  if (+request.headers.get("content-length") > MAX_BODY) throw Object.assign(new Error("too big"), { status: 413 });
  const raw = await request.arrayBuffer();
  if (raw.byteLength > MAX_BODY) throw Object.assign(new Error("too big"), { status: 413 });
  if (!raw.byteLength) return undefined;
  const type = (request.headers.get("content-type") || "").split(";")[0].trim().toLowerCase(), text = new TextDecoder().decode(raw);
  if (type === "application/json") { try { return JSON.parse(text); } catch { throw Object.assign(new Error("not JSON"), { status: 400 }); } }
  if (type === "application/x-www-form-urlencoded") return query(new URLSearchParams(text));
  return text;
}

/* one request to one route */
export function call(handler, req) {
  return new Promise((resolve, reject) => {
    const headers = new Headers();
    let status = 200, sent = false;
    const finish = body => {
      if (sent) return res;
      sent = true;
      resolve(new Response([101, 204, 205, 304].includes(status) ? null : body ?? null, { status, headers }));
      return res;
    };
    const res = {
      get headersSent() { return sent; },
      get statusCode() { return status; }, set statusCode(c) { status = c; },
      status(c) { status = c; return res; },
      setHeader(k, v) { headers.delete(k); for (const x of [].concat(v)) headers.append(k, String(x)); return res; },
      getHeader: k => headers.get(k) ?? undefined,
      removeHeader(k) { headers.delete(k); },
      json(o) { if (!headers.has("content-type")) headers.set("Content-Type", JSON_TYPE); return finish(JSON.stringify(o)); },
      send(b) {
        if (b !== null && typeof b === "object" && !ArrayBuffer.isView(b) && !(b instanceof ArrayBuffer)) return res.json(b);
        if (!headers.has("content-type")) headers.set("Content-Type", typeof b === "string" ? "text/html; charset=utf-8" : "application/octet-stream");
        return finish(b);
      },
      end: b => finish(b)
    };
    Promise.resolve().then(() => handler(req, res)).then(() => { if (!sent) reject(new Error("the route ended without an answer")); }, reject);
  });
}

async function api(name, request, url) {
  const handler = Object.hasOwn(ROUTES, name) ? ROUTES[name] : null;
  if (!handler) return problem(404, "Not found.");
  const headers = {};
  for (const [k, v] of request.headers) if (!/^x-(forwarded|real|vercel)/.test(k)) headers[k] = v;
  headers.host = headers["x-forwarded-host"] = url.host;
  headers["x-real-ip"] = headers["x-forwarded-for"] = visitor(request.headers.get("cf-connecting-ip"));
  try {
    return await call(handler, { method: request.method, url: url.pathname + url.search, headers, query: query(url.searchParams), body: await bodyOf(request) });
  } catch (e) {
    if (e.status) return problem(e.status, e.status === 413 ? "That's too big to send." : "That request didn't make sense.");
    console.error("api/" + name + ":", e.message);
    return problem(500, "Something went wrong. Try again in a minute.");
  }
}

/* Videos and sounds: Cloudflare only ever sends a whole file, and iPhones won't play one unless they can ask for part
   of it (Range). So those files come through here (run_worker_first in wrangler.jsonc) and this cuts the part out */
const MEDIA = /\.(mp4|webm|mp3|m4a|ogg|wav)$/i;
async function part(r, wanted) {
  const headers = new Headers(r.headers);
  headers.set("Accept-Ranges", "bytes");
  const m = String(wanted || "").match(/^bytes=(\d*)-(\d*)$/);
  if (!m || (!m[1] && !m[2])) return new Response(r.body, { status: 200, headers });      // no part asked for, or several at once: all of it
  const all = await r.arrayBuffer(), size = all.byteLength;
  const from = m[1] ? +m[1] : Math.max(0, size - +m[2]), to = m[1] && m[2] ? Math.min(+m[2], size - 1) : size - 1;
  headers.delete("content-length");
  if (from > to || from >= size) { headers.set("Content-Range", "bytes */" + size); return new Response(null, { status: 416, headers }); }
  headers.set("Content-Range", "bytes " + from + "-" + to + "/" + size);
  return new Response(all.slice(from, to + 1), { status: 206, headers });
}

async function file(path, request, env, status) {
  if (request.method !== "GET" && request.method !== "HEAD") return problem(405, "Method not allowed.");
  const headers = new Headers(request.headers), wanted = headers.get("range"), given = headers.get("if-range");
  headers.delete("range"); headers.delete("if-range");
  const r = await env.ASSETS.fetch(new Request(new URL(path, request.url), { method: request.method, headers }));
  if (MEDIA.test(path) && r.status === 200) return part(r, request.method === "GET" && (!given || given === r.headers.get("etag")) ? wanted : null);
  return status && r.ok ? new Response(r.body, { status, headers: r.headers }) : r;
}

async function answer(request, env) {
  const url = new URL(request.url), path = url.pathname;
  if (url.hostname === "mscunofficial.com") { url.hostname = "www.mscunofficial.com"; return Response.redirect(url, 308); }
  const away = redirect(path);
  if (away) return new Response(null, { status: away.permanent ? 308 : 307, headers: { Location: away.to + url.search } });
  let to = path;
  const other = rewrite(path);
  if (other) {
    const t = new URL(other, url);
    for (const [k, v] of t.searchParams) url.searchParams.set(k, v);
    to = t.pathname;
  }
  const m = to.match(/^\/api\/([\w-]+)\/?$/);
  if (m) return api(m[1], request, url);
  if (to.startsWith("/api/")) return problem(404, "Not found.");
  if (to.endsWith("/")) to += "index.html";
  else if (other === null && to === path && !/\.[a-z0-9]+$/i.test(to) && (await file(to + "/index.html", request, env)).ok)
    return new Response(null, { status: 307, headers: { Location: to + "/" + url.search } });        // a folder without its slash
  const r = await file(to, request, env);
  return r.status === 404 ? file("/404.html", request, env, 404) : r;
}

export default {
  async fetch(request, env, ctx) {
    const work = answer(request, env);
    ctx.waitUntil(work.catch(() => {}));                // finishes what it's saving even if the person has left
    const r = await work, headers = new Headers(r.headers);
    for (const [k, v] of headersFor(new URL(request.url).pathname)) headers.set(k, v);
    return new Response(r.body, { status: r.status, headers });
  },

  /* the nightly job, as Vercel's cron does it */
  async scheduled(event) {
    const q = event.cron.startsWith("25 ") ? { whose: "1" } : {};
    const r = await call(dailyGenerate, { method: "GET", url: "/api/daily-generate", headers: { authorization: "Bearer " + process.env.CRON_SECRET }, query: q });
    console.log("nightly" + (q.whose ? " (whose)" : "") + ": " + r.status + " " + (await r.text()).slice(0, 400));
  }
};
