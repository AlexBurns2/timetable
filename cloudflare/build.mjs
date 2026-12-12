/*
 * Copies the public site into .cf/site for Cloudflare and writes its _headers.
 * What's public: every file in git except the ones .vercelignore keeps back
 * and the server's own. Run by wrangler (wrangler.jsonc), or: node cloudflare/build.mjs
 */
import { execFileSync } from "node:child_process";
import { cpSync, mkdirSync, rmSync, writeFileSync, statSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { headersFile } from "./rules.js";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), ".."), OUT = join(ROOT, ".cf", "site");
const git = (...a) => execFileSync("git", ["ls-files", "-z", ...a], { cwd: ROOT, maxBuffer: 1 << 26 }).toString().split("\0").filter(Boolean);

const kept = new Set(git("-c", "-i", "--exclude-from=.vercelignore"));
const server = f => /^(api|cloudflare|node_modules)\//.test(f) || /^(package(-lock)?\.json|vercel\.json|wrangler\.jsonc)$/.test(f) || f.split("/").some(p => p.startsWith("."));
const files = git("-c").filter(f => !kept.has(f) && !server(f) && existsSync(join(ROOT, f)));

/* stop rather than publish something private, or half a site */
for (const must of ["index.html", "home.html", "404.html", "theme.js", "sw.js"]) if (!files.includes(must)) throw new Error("missing from the site: " + must);
const bad = files.filter(f => /\.(md|env|pem|key|sql|jsonc|py|blend1?)$/i.test(f) || /^(api|tools|backup)\//.test(f));
if (bad.length) throw new Error("these shouldn't be public: " + bad.slice(0, 5).join(", "));

rmSync(OUT, { recursive: true, force: true });
let bytes = 0;
for (const f of files) {
  const size = statSync(join(ROOT, f)).size;
  if (size > 25 * 1024 * 1024) throw new Error("over Cloudflare's 25 MB a file: " + f);
  mkdirSync(dirname(join(OUT, f)), { recursive: true });
  cpSync(join(ROOT, f), join(OUT, f));
  bytes += size;
}
writeFileSync(join(OUT, "_headers"), headersFile());
console.log("site: " + files.length + " files, " + (bytes / 1048576).toFixed(1) + " MB");
