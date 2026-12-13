-- Bulletin: a second daily "stay awake" check that Supabase runs by itself. In Supabase: SQL Editor > New query > paste this > Run.
-- Why: a free Supabase project is paused after about a week with too little activity, and the site makes no requests for
-- guests, so a quiet week (a school break) could pause it. .github/workflows/supabase-keepalive.yml already asks the database a
-- few questions every day at 13:17 UTC from GitHub. This file adds the same thing from inside Supabase at 01:41 UTC (twelve
-- hours apart), so staying awake does not depend on GitHub alone. Supabase publishes no exact number, so neither one is a
-- guarantee (the sure way is a paid plan).
-- What it does: once a day it opens the project's own public web address twice (the profiles and activity lists) with the
-- public "publishable" key, exactly like the website does. Nobody is signed in, so the access rules answer with an empty list.
-- It reads nothing private and changes nothing.
-- It is safe to run twice: the job has a name, so running this again replaces it instead of adding a second one.
-- Turn it off any time with:  select cron.unschedule('bulletin-keepalive');
-- The key below is the public one that is also written in index.html (SB_KEY). If that key is ever replaced in Supabase, run
-- this file again with the new one. (The SQL test fails if the two ever differ.)
create extension if not exists pg_cron with schema pg_catalog;
create extension if not exists pg_net with schema extensions;
select cron.schedule(
  'bulletin-keepalive',
  '41 1 * * *',
  $job$
  select net.http_get(
    url := 'https://urotelcllngtcctheelb.supabase.co/rest/v1/profiles?select=id&limit=1',
    headers := jsonb_build_object('apikey', 'sb_publishable_sQhpqrrzvwO1oyKf5loSCg_ezg0B8Uo'),
    timeout_milliseconds := 10000
  );
  select net.http_get(
    url := 'https://urotelcllngtcctheelb.supabase.co/rest/v1/activity?select=opp_id&limit=1',
    headers := jsonb_build_object('apikey', 'sb_publishable_sQhpqrrzvwO1oyKf5loSCg_ezg0B8Uo'),
    timeout_milliseconds := 10000
  );
  $job$
);
