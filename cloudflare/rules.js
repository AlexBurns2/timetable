/*
 * The addresses and headers in vercel.json, read for Cloudflare, so both hosts
 * follow one file. Used by worker.js (for what it answers) and build.mjs (for
 * the plain files). It understands the patterns vercel.json uses now and
 * stops the build on any it doesn't.
 */
import vercel from "../vercel.json" with { type: "json" };

const esc = s => s.replace(/[.+?^${}()|[\]\\]/g, "\\$&");

/* "/q/:code" and "/beta/:path*" */
function pattern(source) {
  if (!/^\/[\w\-./:*]*$/.test(source)) throw new Error("vercel.json: can't read the address " + source);
  const names = [];
  const re = source.split(/(:\w+\*?)/).map(p => {
    const m = p.match(/^:(\w+)(\*?)$/);
    if (!m) return esc(p);
    names.push(m[1]);
    return m[2] ? "(.*)" : "([^/]+)";
  }).join("");
  return { re: new RegExp("^" + re + "$"), names };
}
const compile = list => (list || []).map(r => ({ ...pattern(r.source), to: r.destination, permanent: !!r.permanent }));
const REWRITES = compile(vercel.rewrites), REDIRECTS = compile(vercel.redirects);

function follow(list, path) {
  for (const r of list) {
    const m = path.match(r.re);
    if (m) return { to: r.names.reduce((s, n, i) => s.replace(new RegExp(":" + n + "\\*?"), () => m[i + 1]), r.to), permanent: r.permanent };
  }
  return null;
}
export const rewrite = path => (follow(REWRITES, path) || {}).to || null;
export const redirect = path => follow(REDIRECTS, path);

/* headers: "/(.*)" is everything, "/((?!x).*)" everything but x, or one exact file */
export const HEADERS = (vercel.headers || []).map(h => {
  const but = h.source.match(/^\/\(\(\?!([\w\\.-]+)\)\.\*\)$/);
  const kind = h.source === "/(.*)" ? "all" : but ? "but" : /^\/[\w.-]+$/.test(h.source) ? "one" : null;
  if (!kind) throw new Error("vercel.json: can't read the header rule " + h.source);
  return { kind, path: but ? "/" + but[1].replace(/\\/g, "") : h.source, list: h.headers.map(x => [x.key, x.value]) };
});
/* Vercel tells browsers to always use https by itself; here it has to be said */
HEADERS.push({ kind: "all", path: "/(.*)", list: [["Strict-Transport-Security", "max-age=63072000"]] });
export const headersFor = path => HEADERS.filter(h => h.kind === "all" || (h.kind === "but" ? path !== h.path : path === h.path)).flatMap(h => h.list);

/* Cloudflare's _headers file. Every matching rule applies there, so a file that's left out of a rule drops it by name ("! Header") */
export function headersFile() {
  const all = HEADERS.filter(h => h.kind !== "one"), out = ["/*", ...all.flatMap(h => h.list.map(([k, v]) => "  " + k + ": " + v))];
  for (const path of new Set(HEADERS.filter(h => h.kind !== "all").map(h => h.path))) {
    const own = HEADERS.filter(h => h.kind === "one" && h.path === path).flatMap(h => h.list);
    const drop = new Set([...HEADERS.filter(h => h.kind === "but" && h.path === path).flatMap(h => h.list), ...own].map(([k]) => k));
    out.push("", path, ...[...drop].map(k => "  ! " + k), ...own.map(([k, v]) => "  " + k + ": " + v));
  }
  const long = out.find(l => l.length > 2000);
  if (long) throw new Error("a header is over Cloudflare's 2,000 characters: " + long.slice(0, 60));
  return out.join("\n") + "\n";
}
