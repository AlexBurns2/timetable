/* Loaded before anything else: the routes read process.env as they load, so the settings have to be there by then. */
import { env } from "cloudflare:workers";
for (const [k, v] of Object.entries(env)) if (typeof v === "string" && process.env[k] === undefined) process.env[k] = v;
