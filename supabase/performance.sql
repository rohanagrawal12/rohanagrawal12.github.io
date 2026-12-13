-- Bulletin: a small speed-up for the database. In Supabase: SQL Editor > New query > paste this > Run.
-- It is safe to run twice, and it changes nothing about who can see or do what. It does two things that Supabase's own
-- checker (Dashboard > Advisors) asked for:
--  1. The 10 access rules (row-level security) on profiles, activity, posts, friendships and messages said auth.uid().
--     Postgres then works out "who is signed in" again for every row it looks at. Writing (select auth.uid()) makes it work
--     it out once per question instead. Same rules, same answers, faster once there are many rows.
--  2. Four columns that point at another table (friendships.friend_id, messages.from_user, messages.to_user, posts.owner)
--     get an index, so deleting an account never has to read a whole table to find what belongs to it.
-- A project made from today's schema.sql already has all of this. It was run on the real project on 2026-12-12 (after a
-- rolled-back test that gave identical answers before and after for a visitor, a signed-in student and another student).
-- Note: an "unused index" hint from the checker for these four is expected while the site is small, and is fine to ignore.
alter policy "profiles: own row" on public.profiles using ((select auth.uid()) = id) with check ((select auth.uid()) = id);
alter policy "activity: own rows" on public.activity using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
alter policy "friends: own rows" on public.friendships using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
alter policy "posts: read approved or own" on public.posts using (status = 'Approved' or owner = (select auth.uid()));
alter policy "posts: insert own" on public.posts with check (owner = (select auth.uid()));
alter policy "posts: update own" on public.posts using (owner = (select auth.uid()));
alter policy "posts: delete own" on public.posts using (owner = (select auth.uid()));
alter policy "messages: read mine" on public.messages using ((select auth.uid()) in (from_user, to_user));
alter policy "messages: send as me" on public.messages with check (from_user = (select auth.uid()));
alter policy "messages: mark mine read" on public.messages using (to_user = (select auth.uid()));
create index if not exists friendships_friend_id_idx on public.friendships (friend_id);
create index if not exists messages_from_user_idx on public.messages (from_user);
create index if not exists messages_to_user_idx on public.messages (to_user);
create index if not exists posts_owner_idx on public.posts (owner);
