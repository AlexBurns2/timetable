# Getting the site back, then moving it to Cloudflare

Do the parts in order. Part 1 gets the site working again and has nothing to do with the move. Nothing changes for visitors in Part 2. Part 3 is the switch, and it can be undone.

Keep keys out of chats, screenshots and this repo. They go straight into the dashboards.

## Part 1: get the site working again (on Vercel)

**Email, so people can sign in**

1. Make an account at resend.com. Under **Domains**, add `mscunofficial.com`.
2. Add the DNS records Resend shows you, in Cloudflare (**mscunofficial.com > DNS > Records**). Only add. Don't change the records already there.
3. Wait until Resend says **Verified**.
4. In Resend, under **API Keys**, make a key with **Sending access** only. Copy it.
5. In Vercel, open the project, then **Settings > Environment Variables**, and add:

   | Name | Value |
   |---|---|
   | `MAIL_FROM` | `signin@mscunofficial.com` |
   | `MAIL_HOST` | `smtp.resend.com` |
   | `MAIL_USER` | `resend` |
   | `MAIL_PASS` | the key you copied |

6. **Deployments > the newest one > ... > Redeploy**.

**Try it yourself**

7. On the site, sign in with your own username. If no email comes within a few minutes, check junk, then look in Resend under **Emails** to see what happened to it.
8. In Compass, open **Tools > Sync My Schedule**, copy the link, and paste it on the timetable page. Check the subjects, rooms, teachers and both weeks.
9. In Supabase, open **Table Editor > student_cache** and check it has rows. Only people in it can sign in.

**Open again**

10. When all that works, take down the "is down" screen: in `theme.js`, `OUTAGE = true` becomes `false`, with a new version stamp. It promises Tuesday, so it has to change by then either way.

## Part 2: make the Cloudflare copy (nobody sees this yet)

The copy uses the **real database**. Looking around is fine, but posts, votes and scores you make there are real.

1. In the Cloudflare dashboard, go to **Workers & Pages > Create application**, choose **GitHub**, and pick `aburns383/timetable` from the list. Give Cloudflare access to that repo only.
   - Not in the list? Choose **Add GitHub account** and sign in to GitHub as `aburns383`.
   - Don't paste the repo's address. If the page says "A Git repository will be created for you", go **Back**: that makes a separate copy, and later updates to the site would never reach it.
   - If it says "No Wrangler configuration detected", go **Back**: it's the wrong repo, or the Cloudflare files haven't been pushed yet.
2. Check these, then **Save and Deploy**:
   - Project name: `timetable` (it has to match `name` in `wrangler.jsonc`)
   - Branch: `main`
   - Build command: leave empty
   - Deploy command: `npx wrangler deploy`
   - Path: `/`
   - Preview builds: off (they would use the real database)
   - Protect with Cloudflare Access: off
   - API token: **Create new token**. Don't reuse one from another project
3. Open the Worker, then **Settings > Variables and Secrets**. Add each of these with the type **Secret**. Vercel hides its values once they're saved, so get fresh ones rather than copying:

   | Name | Value |
   |---|---|
   | `SUPABASE_URL` | `https://<project id>.supabase.co`. The project id is the part after `/project/` in the address bar when Supabase is open |
   | `SUPABASE_SERVICE_ROLE_KEY` | Supabase, **Project Settings > API Keys > Secret keys**: copy the `default` one (`sb_secret_...`). Never the publishable one |
   | `SESSION_SECRET` | a long random value. Put **the same one in Vercel** too, or everyone gets signed out at the switch |
   | `CRON_SECRET` | another random value. It doesn't have to match Vercel's |
   | `EMAIL_DOMAIN` | `education.nsw.gov.au` |
   | `MAIL_FROM`, `MAIL_HOST`, `MAIL_USER` | the same as Part 1 |
   | `MAIL_PASS` | a second key from Resend, with **Sending access** only |

   This makes a random value and copies it, without showing it. Run it once for each:

   ```powershell
   $b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); [Convert]::ToBase64String($b) | Set-Clipboard
   ```

   In Vercel, add `SESSION_SECRET` and redeploy **before** people start signing in again: adding it signs out anyone already in. Leave Vercel's own Supabase key as it is, and don't disable the legacy keys in Supabase until Part 4 is done, because Vercel may be using one.

   Nothing else in Vercel's list is needed. The exception is `OWNER_EMAIL`, if it was set to give someone extra moderator powers. `ED_PHOTO` has to wait (see the end).
4. Press **Deploy**. Then open the address ending in `.workers.dev`.
5. Try these there:
   - [ ] The home page, timetable, games and a few themes look right
   - [ ] Your Compass link works
   - [ ] Signing in works. **Type the code**: the link in the email goes to the real site
   - [ ] The forum, polls and leaderboards open
   - [ ] A video background and a sound play, on a phone too

The free plan is enough for testing. It only allows 10 ms of computing a request, so the odd "exceeded resource limits" error there is expected.

## Part 3: switch over

Pick a quiet time, like an evening. Expect a few minutes when the site might not load.

1. In Cloudflare, go to **Workers & Pages > Plans** and choose **Workers Paid** (US$5 a month). A spending limit can be set too, but the site's features stop if it's reached.
2. Go to **mscunofficial.com > DNS > Records**. Take a screenshot of the `www` record and the `mscunofficial.com` (root) records. That's how you undo this.
3. Delete the `www` record (`CNAME`, pointing at `...vercel-dns-017.com`). The site is now down until the next step is done.
4. Straight away, open the Worker, then **Settings > Domains & Routes > Add Domain**. Type `mscunofficial.com` **without the `www`** and pick it, then give it the `www` part. (Typing `www.mscunofficial.com` straight in says "No zones match", which only means the box looks for whole domains.) Cloudflare makes the new DNS record by itself. Wait until `https://www.mscunofficial.com` opens.
5. Now the same for the address without `www`: delete the `mscunofficial.com` record (also a `CNAME` to `...vercel-dns-017.com`), then add `mscunofficial.com` as a second Custom Domain.
6. **mscunofficial.com > Rules > Redirect Rules**: make a rule with **Wildcard pattern**, Request URL `https://mscunofficial.com/*`, Target URL `https://www.mscunofficial.com/${1}`, status `301`, **Preserve query string** ticked. Don't use the "WWW to root" template: it's the opposite.
7. **SSL/TLS > Edge Certificates**: turn on **Always Use HTTPS**.
8. If the dashboard has **Email Address Obfuscation**, turn it off. (On 12 December 2026 it wasn't there, and the live pages matched the originals, so it isn't rewriting anything.)
9. Go through the Part 2 checklist again on `https://www.mscunofficial.com`, and check `https://mscunofficial.com` ends up at the `www` address.
10. The `.workers.dev` address has your full name in it and stays open to anyone who has it. Once the switch has worked, set `workers_dev` to `false` in `wrangler.jsonc` and push. (Turning it off in the dashboard alone won't last: the next push turns it back on.)

Leave the Resend records alone throughout: `rsend`, `send` and `resend._domainkey`.

**To undo it:** remove both custom domains from the Worker, then put back the `www` and root records from your screenshot. Vercel is still running, so the site comes back as it was.

## Part 4: stop paying Vercel

1. Wait until the site has been fine on Cloudflare for a few school days, including one morning's new daily puzzles.
2. In Vercel, go to **Settings > Billing** and check when it renews. Downgrade to **Hobby** before then.
3. Keep the Vercel project for a few weeks in case you need to go back, then delete it.

## Good to know

- Pushing to `main` updates Cloudflare by itself, the way it does with Vercel. Until Part 4, it updates both.
- **Ed's photo** won't show on Cloudflare yet: it's a setting, and Cloudflare's settings stop at 5 KB. It needs a new private home first.
- The repo moved from `AlexBurns2` (a school email) to `aburns383` on 12 December 2026. Don't make a new `timetable` repo on the old account: that breaks the links that still point there.
- Errors are in the Worker under **Logs**.
- For whoever works on the code: `wrangler.jsonc` is the setup, `cloudflare/worker.js` answers requests, `cloudflare/build.mjs` picks which files are public. Addresses and security headers still come from `vercel.json`, so change them there.
