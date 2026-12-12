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

1. In the Cloudflare dashboard, go to **Workers & Pages > Create application**, choose **GitHub**, and pick `AlexBurns2/timetable` from the list. Give Cloudflare access to that repo only.
   - Not in the list? Choose **Add GitHub account** and sign in to GitHub as `AlexBurns2`.
   - Don't paste the repo's address. If the page says "A Git repository will be created for you", go **Back**: that makes a separate copy, and later updates to the site would never reach it.
   - If it says "No Wrangler configuration detected", go **Back**: it's the wrong repo, or the Cloudflare files haven't been pushed yet.
2. Check these, then **Save and Deploy**:
   - Project name: `msc-unofficial` (it has to be exactly this)
   - Branch: `main`
   - Build command: leave empty
   - Deploy command: `npx wrangler deploy`
   - Path: `/`
   - Preview builds: off (they would use the real database)
   - Protect with Cloudflare Access: off
   - API token: **Create new token**. Don't reuse one from another project
3. Open the Worker, then **Settings > Variables and Secrets**. Add each of these with the type **Secret**:

   | Name | Where to get it |
   |---|---|
   | `SUPABASE_URL` | copy from Vercel |
   | `SUPABASE_SERVICE_ROLE_KEY` | copy from Vercel, or Supabase under **Project Settings > API Keys**. It must be the same key, or everyone gets signed out |
   | `CRON_SECRET` | copy from Vercel, or make up a long random one |
   | `EMAIL_DOMAIN` | `education.nsw.gov.au` |
   | `MAIL_FROM`, `MAIL_HOST`, `MAIL_USER`, `MAIL_PASS` | the same four as Part 1 |
   | `OWNER_EMAIL`, `EXTRA_SECRET`, `SESSION_SECRET`, `ALLOWED_ORIGIN` | only the ones that are already in Vercel |

   Leave out `SCHOOL_PASSWORD`, `SCHOOL_API_BASE` and `SCHOOL_TOKEN_PATH` (the old system is gone) and `ED_PHOTO` (see the end).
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
3. Delete the `www` record.
4. Straight away, open the Worker, then **Settings > Domains & Routes > Add > Custom Domain**, and enter `www.mscunofficial.com`.
5. Delete the root `A` records that point at Vercel. Add one: type `A`, name `@`, address `192.0.2.0`, **Proxied** (orange cloud). It's a placeholder that lets the next step work.
6. **mscunofficial.com > Rules > Redirect Rules**: make a rule from the template **Redirect from root to WWW**, with your domain in it.
7. **SSL/TLS > Edge Certificates**: turn on **Always Use HTTPS**.
8. Search the dashboard for **Email Address Obfuscation** and turn it off. It rewrites pages and can break the sign-in box.
9. Go through the Part 2 checklist again on `https://www.mscunofficial.com`, and check `https://mscunofficial.com` ends up at the `www` address.

Leave the Resend records alone throughout.

**To undo it:** remove the custom domain from the Worker, then put back the `www` and root records from your screenshot. Vercel is still running, so the site comes back as it was.

## Part 4: stop paying Vercel

1. Wait until the site has been fine on Cloudflare for a few school days, including one morning's new daily puzzles.
2. In Vercel, go to **Settings > Billing** and check when it renews. Downgrade to **Hobby** before then.
3. Keep the Vercel project for a few weeks in case you need to go back, then delete it.

## Good to know

- Pushing to `main` updates Cloudflare by itself, the way it does with Vercel. Until Part 4, it updates both.
- **Ed's photo** won't show on Cloudflare yet: it's a setting, and Cloudflare's settings stop at 5 KB. It needs a new private home first.
- Errors are in the Worker under **Logs**.
- For whoever works on the code: `wrangler.jsonc` is the setup, `cloudflare/worker.js` answers requests, `cloudflare/build.mjs` picks which files are public. Addresses and security headers still come from `vercel.json`, so change them there.
