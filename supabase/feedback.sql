-- Bulletin: the Send feedback form and the Feedback box on the Admin page.
-- In Supabase: SQL Editor > New query > paste this > Run. It is safe to run more than once.
--
-- Run supabase/admin.sql first: the Admin page's Feedback box uses its is_admin() function.
-- Nothing in this file needs your email address.

-- 1. The messages ---------------------------------------------------------------------------------
-- Anyone on the site (signed in or not) can send a message with submit_feedback(). Nobody can read or
-- change this table through the website. You read the messages on the Admin page, or in
-- Table Editor > feedback.
create table if not exists public.feedback (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  message text not null check (char_length(message) between 3 and 2000),
  email text check (email is null or (char_length(email) <= 254 and email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$')),
  page text check (page is null or char_length(page) <= 40)
);
create index if not exists feedback_newest_idx on public.feedback (created_at desc, id desc);
alter table public.feedback enable row level security;
revoke all on public.feedback from anon, authenticated;

-- The only way in. It tidies the text and checks it. The email is optional (it is only there so you can
-- answer); the page is the name of the screen the person was on, cut to 40 characters. New messages stop
-- at 30 a minute or 10,000 in total, so a script cannot fill the database. It returns nothing.
create or replace function public.submit_feedback(p_message text, p_email text default null, p_page text default null)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_message text := btrim(coalesce(p_message, ''));
  v_email text := nullif(lower(btrim(coalesce(p_email, ''))), '');
  v_page text := nullif(left(btrim(coalesce(p_page, '')), 40), '');
begin
  if char_length(v_message) < 3 then
    raise exception 'Write a few words first.';
  end if;
  if char_length(v_message) > 2000 then
    raise exception 'That message is too long. Keep it under 2000 characters.';
  end if;
  if v_email is not null and (char_length(v_email) > 254 or v_email !~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$') then
    raise exception 'That email doesn''t look right. Fix it or leave it empty.';
  end if;
  if (select count(*) from public.feedback where created_at > now() - interval '1 minute') >= 30
     or (select count(*) from public.feedback) >= 10000 then
    raise exception 'Feedback is busy right now. Please try again in a few minutes.';
  end if;
  insert into public.feedback (message, email, page) values (v_message, v_email, v_page);
end;
$$;
revoke all on function public.submit_feedback(text, text, text) from public, anon, authenticated;
grant execute on function public.submit_feedback(text, text, text) to anon, authenticated;

-- 2. Reading them (admins only) -------------------------------------------------------------------
-- What the Admin page's Feedback box shows: the real count and the newest 500 messages (when it was sent,
-- the message, the email if one was typed, and the page it came from). It checks for itself that the
-- caller is on the admins list (the list you made with admin.sql).
create or replace function public.admin_feedback()
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
begin
  if not public.is_admin() then
    raise exception 'Admins only.' using errcode = '42501';
  end if;
  return jsonb_build_object(
    'count', (select count(*) from public.feedback),
    'rows', (
      select coalesce(jsonb_agg(jsonb_build_object(
               'id', t.id, 'created_at', t.created_at, 'message', t.message, 'email', t.email, 'page', t.page)
               order by t.created_at desc, t.id desc), '[]'::jsonb)
      from (select id, created_at, message, email, page from public.feedback order by created_at desc, id desc limit 500) t
    )
  );
end;
$$;
revoke all on function public.admin_feedback() from public, anon;
grant execute on function public.admin_feedback() to authenticated;
