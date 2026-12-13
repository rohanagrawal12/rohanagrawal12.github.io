# Bulletin: Find your thing.

Bulletin helps students find clubs, volunteering and programs that fit them. Answer a short quiz in your own words and every opportunity is ranked with a 1-10 match level. It starts with The Village School (Houston), plus Houston community programs and national or online programs. Students at other schools pick their school from a list of about 33,800 US high schools and 6,700 colleges and see national clubs and community groups that have branches near them.

Live: https://yourbulletin.tech

One page, no build step. Open `index.html` in a browser to try it.

## What is here
- `index.html`: the whole app (this is what GitHub Pages serves)
- `data/`: the opportunity list (`opportunities.json` and a spreadsheet copy)
- `data/schools/`: the school lists behind the quiz's school search box (the README there says where the data comes from)
- `assets/`: logos, app icons, previews and a demo screen recording
- `tools/`: the scripts that make the school lists, the national clubs and groups and the newsletter flyers, the browser tests, the scripts for the welcome-screen pictures and demo videos, and the pitch deck builder (`tools/deck/`)
- `docs/`: brand sheet, Synthesia video prompt, pitch answers, landing page copy
- `supabase/`: the SQL files for the database: `schema.sql` (tables for accounts, saves, posts, friends and messages), `delete_account.sql`, `admin.sql` (the school waitlist and the Admin page), `feedback.sql` (the Send feedback form and the Admin Feedback box), `admin_matches.sql` (tap an email on the Admin page to see that person's top matches), `performance.sql` (a speed-up for a project that was made from an older `schema.sql`) and `keepalive.sql` (a daily check that runs inside Supabase to keep a free project awake). Run them in the Supabase SQL Editor in that order; each is safe to run twice except `schema.sql`, which is for a new project only.
- `CLAUDE.md`: project notes so an AI assistant can pick up where the last session stopped

## Where the school data comes from
The school lists are built from US government school files (the NCES public school directory and private school survey, and the Department of Education college lists) through the open GitHub project [CyberSkyline/schools](https://github.com/CyberSkyline/schools). Only names, towns, states, ZIP codes and a college's web address and nickname are used. `data/schools/README.md` has the details and how to make the lists again.

## Where things are saved
- Guests: quiz answers and saved items stay in the browser (`localStorage`, key `bl.state`).
- Accounts: sign-up and login use Supabase. The quiz answers and the saved and "I'm doing" items are saved to the account and follow the person to any device. The login is kept in the browser under `bl.sb`.
- Friends, messages and posts from providers are still saved in the browser only (`bl.users`, `bl.msgs`, `bl.custom`). Moving them to Supabase is the next step.
- If `SB_URL` or `SB_KEY` in `index.html` is emptied, the whole site goes back to saving everything in the browser.

## The explainer video on the homepage
It is set by `const VIDEO=` near the top of the script in `index.html`. It accepts a YouTube, Vimeo or Synthesia link, or an MP4 (a link or a file in `assets/`). Leave it empty to show "Coming soon".

## Supabase
1. In the Supabase project, open SQL Editor, click New query, paste the SQL code from `supabase/schema.sql` (the code, not the file name) and click Run. Five tables appear under Table Editor.
2. The site address and the publishable (anon) key are in `index.html` as `SB_URL` and `SB_KEY`. They are public by design. Never share or commit the secret or service_role key.
3. The site talks to Supabase with plain `fetch` calls, no library. In Supabase under Authentication, keep Email on. The live project sends its own email through Resend and has "Confirm email" on: a new account types a code that is emailed to it, so the "Confirm sign up" email template must contain `{{ .Token }}`. Forgot password works the same way, so the "Reset password" template must contain `{{ .Token }}` as well. In a new project, set up custom email sending before turning "Confirm email" on, because the built-in email service only sends 2 emails an hour to team members.

## Custom domain
In GitHub: Settings > Pages > Custom domain. At the domain registrar, add four A records (185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153) and a `www` CNAME to the github.io address. Turn on Enforce HTTPS once it is available.

## License
GPL-3.0. See `LICENSE`.
