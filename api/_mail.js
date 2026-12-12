/*
 * Sends the sign-in code. A very small mail client over TLS (Node's own), so the
 * site needs no extra package. Environment variables (SETUP.md, "Signing in by email"):
 *   MAIL_FROM   the address students see, e.g. signin@mscunofficial.com (default: MAIL_USER)
 *   MAIL_USER   the mail service's login name ("resend" for Resend; the address itself for Gmail)
 *   MAIL_PASS   its key or app password
 *   MAIL_HOST   default smtp.gmail.com (port 465, or MAIL_PORT)
 * The key is never sent to a browser or written to the log.
 */
import tls from "node:tls";

const sender = () => String(process.env.MAIL_FROM || process.env.MAIL_USER || "").trim();
const anAddress = s => /^[a-z0-9._-]+@[a-z0-9.-]+$/i.test(s);
export const canMail = () => !!(process.env.MAIL_USER && process.env.MAIL_PASS && anAddress(sender()));
const oneLine = s => String(s).replace(/[\r\n]+/g, " ");

/* Resend also takes mail at a web address: quicker than its mail server, and the same on any host */
async function viaResend(key, from, { to, subject, text }) {
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST", signal: AbortSignal.timeout(15000),
    headers: { Authorization: "Bearer " + key, "Content-Type": "application/json", "User-Agent": "site-mail/1.0" },
    body: JSON.stringify({ from: "MSC Unofficial <" + from + ">", to: [to], subject: oneLine(subject), text, headers: { "Auto-Submitted": "auto-generated" } })
  });
  if (!r.ok) throw new Error("mail service said " + r.status + " " + String(((await r.json().catch(() => null)) || {}).name || "").slice(0, 60));
}

export async function sendMail({ to, subject, text }, opt = {}) {
  const user = String(process.env.MAIL_USER || "").trim(), from = sender(), pass = String(process.env.MAIL_PASS || "").replace(/\s+/g, "");
  if (!canMail()) throw new Error("mail isn't configured");
  if (!anAddress(to)) throw new Error("not an address");
  const host = process.env.MAIL_HOST || "smtp.gmail.com", port = +process.env.MAIL_PORT || 465;
  if (/(^|\.)resend\.com$/i.test(host)) return viaResend(pass, from, { to, subject, text });
  const sock = tls.connect({ host, port, servername: host, ...opt });
  sock.setEncoding("utf8");
  let buf = "", waiting = null, failed = null;
  const settle = () => {
    if (!waiting) return;
    const { ok, resolve, reject } = waiting;
    if (failed) { waiting = null; return reject(failed); }
    const done = buf.match(/^(?:\d{3}-[^\n]*\n)*(\d{3}) [^\n]*\n/);       // "250-a", "250-b", then "250 c" ends a reply
    if (!done) return;
    buf = buf.slice(done[0].length); waiting = null;
    if (ok.includes(+done[1])) resolve(); else reject(new Error("mail server said " + done[1]));
  };
  const expect = (...ok) => new Promise((resolve, reject) => { waiting = { ok, resolve, reject }; settle(); });
  const say = (line, ...ok) => { sock.write(line + "\r\n"); return expect(...ok); };
  sock.on("data", d => { buf += d; settle(); });
  sock.on("error", e => { failed = new Error("mail connection: " + (e.code || e.message)); settle(); });
  sock.on("close", () => { failed = failed || new Error("mail connection closed"); settle(); });
  sock.setTimeout(15000, () => { failed = new Error("mail server timed out"); settle(); sock.destroy(); });
  try {
    await expect(220);
    await say("EHLO msc-unofficial", 250);
    await say("AUTH PLAIN " + Buffer.from("\0" + user + "\0" + pass).toString("base64"), 235);
    await say("MAIL FROM:<" + from + ">", 250);
    await say("RCPT TO:<" + to + ">", 250, 251);
    await say("DATA", 354);
    const body = [
      'From: "MSC Unofficial" <' + from + ">", "To: <" + to + ">", "Subject: " + oneLine(subject),
      "Date: " + new Date().toUTCString().replace("GMT", "+0000"),
      "Message-ID: <" + Date.now().toString(36) + Math.random().toString(36).slice(2) + "@" + from.split("@")[1] + ">",
      "Auto-Submitted: auto-generated", "MIME-Version: 1.0", "Content-Type: text/plain; charset=utf-8", "Content-Transfer-Encoding: base64", "",
      Buffer.from(text, "utf8").toString("base64").replace(/.{76}/g, "$&\r\n")
    ].join("\r\n");
    await say(body + "\r\n.", 250);
    sock.write("QUIT\r\n");
  } finally { sock.end(); }
}
