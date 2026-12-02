-- Bulletin: "tap an email on the Admin page to see that person's top matches".
-- In Supabase: SQL Editor > New query > paste this > Run. It is safe to run more than once.
--
-- Run supabase/admin.sql first: this file uses its is_admin() function.
-- Nothing in this file needs your email address.

-- What the Admin page asks for when you tap an email in the Accounts list. It hands back the quiz answers of that one
-- account (the website works out the matches from them, and shows only the matches: the answers themselves are never
-- shown or kept). It checks for itself that the caller is on the admins list, so anyone else gets "Admins only." and
-- nothing else. It looks up one exact email at a time (no wildcards, a blank email finds nothing), so it cannot be used to
-- dump everyone's answers in one go. An account that has not taken the quiz comes back with empty answers. It never hands
-- back a password, an account number or saved items.
create or replace function public.admin_user_answers(p_email text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_email text := lower(btrim(coalesce(p_email, '')));
  v_id uuid;
begin
  if not public.is_admin() then
    raise exception 'Admins only.' using errcode = '42501';
  end if;
  if v_email = '' then
    return jsonb_build_object('found', false);
  end if;
  select u.id into v_id from auth.users u where lower(u.email) = v_email limit 1;
  if v_id is null then
    return jsonb_build_object('found', false);
  end if;
  return jsonb_build_object(
    'found', true,
    'answers', coalesce((select p.quiz_answers from public.profiles p where p.id = v_id), '{}'::jsonb)
  );
end;
$$;
revoke all on function public.admin_user_answers(text) from public, anon;
grant execute on function public.admin_user_answers(text) to authenticated;

-- Tells the Supabase API that the new function exists (it normally notices by itself; this makes sure).
notify pgrst, 'reload schema';
