"""Tests Bulletin's SQL files (supabase/*.sql) on a throwaway Postgres.

It starts its own temporary database, loads a tiny stand-in for Supabase (tools/test/supabase_standin.sql:
the roles, auth.users, auth.uid() and the default permissions), runs the real SQL files as the "postgres"
role, then pretends to be a visitor, a signed-in student and the admin to check who can do what.

Needs the Postgres programs (initdb, pg_ctl, psql). If they are not installed it says so and stops.
It does not talk to the real Supabase project. It cannot test PostgREST (the web layer in front of the
database), so the exact HTTP answers are only checked by hand on the live site.
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
PORT = '54330'


def find_bin():
    for d in sorted(glob.glob('/usr/lib/postgresql/*/bin'), reverse=True):
        if os.path.exists(d + '/initdb') and os.path.exists(d + '/psql'):
            return d
    p = shutil.which('initdb')
    return os.path.dirname(p) if p else None


BIN = find_bin()
if not BIN:
    print('SKIPPED: Postgres (initdb, pg_ctl, psql) is not installed here, so the SQL was not tested.')
    print('\n==== 0 checks, 0 failed')
    sys.exit(0)

ROOT = os.geteuid() == 0
DATA = tempfile.mkdtemp(prefix='blpg')
if ROOT:
    shutil.chown(DATA, 'postgres')
    os.chmod(DATA, 0o700)
AS = ['runuser', '-u', 'postgres', '--'] if ROOT else []
ENV = dict(os.environ, PGHOST=DATA, PGPORT=PORT, PGOPTIONS='-c client_min_messages=warning')

results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(detail)[:300]) if (detail != '' and not ok) else ''), flush=True)


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def psql(sql, user='postgres', role=None, uid=None, file=None):
    """Run SQL in a fresh session. role/uid pretend to be an API caller, the way PostgREST does."""
    script = ''
    if role:
        script += f'set role {role};\n'
        claims = {'role': role}
        if uid:
            claims['sub'] = uid
        script += "select set_config('request.jwt.claims', '%s', false) \\gset\n" % json.dumps(claims)
    args = [BIN + '/psql', '-X', '-q', '-A', '-t', '-v', 'ON_ERROR_STOP=1', '-v', 'VERBOSITY=verbose', '-U', user, '-d', 'postgres']
    if file:
        return sh(args + ['-f', file], env=ENV)
    return sh(args + ['-f', '-'], env=ENV, input=script + sql + '\n')


def one(sql, **kw):
    r = psql(sql, **kw)
    return r.stdout.strip() if r.returncode == 0 else 'ERR: ' + r.stderr.strip()


def err(sql, **kw):
    r = psql(sql, **kw)
    return r.stderr if r.returncode != 0 else ''


def must(sql, **kw):
    r = psql(sql, **kw)
    assert r.returncode == 0, sql[:120] + ' -> ' + r.stderr
    return r.stdout.strip()


def count(table='public.waitlist', where=''):
    return int(one(f'select count(*) from {table} {where}'))


try:
    r = sh(AS + [BIN + '/initdb', '-D', DATA + '/d', '-A', 'trust', '--no-sync', '-U', 'supabase_admin'])
    assert r.returncode == 0, r.stderr
    r = sh(AS + [BIN + '/pg_ctl', '-D', DATA + '/d', '-o', f"-p {PORT} -c listen_addresses='' -c unix_socket_directories={DATA} -c fsync=off",
                 '-l', DATA + '/log', '-w', 'start'])
    assert r.returncode == 0, r.stdout + r.stderr
    r = sh([BIN + '/psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-U', 'supabase_admin', '-d', 'postgres', '-f', HERE + '/supabase_standin.sql'], env=ENV)
    check('S0 the stand-in for Supabase loads', r.returncode == 0, r.stderr)

    # ---------- the files load, and can be run again ----------
    for f in ['schema.sql', 'delete_account.sql']:
        r = psql('', file=REPO + '/supabase/' + f)
        check(f'S0 supabase/{f} runs as the postgres role', r.returncode == 0, r.stderr)
    ADMIN_SQL = open(REPO + '/supabase/admin.sql', encoding='utf-8').read()
    PLACE = 'your-email@example.com'
    emails = set(re.findall(r'[A-Za-z0-9._+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}', ADMIN_SQL))
    check('S0 admin.sql in the repo holds only the fake email, so no real address is public', emails == {PLACE}, emails)
    check('S0 admin.sql has exactly one line to put the real email in', ADMIN_SQL.count("lower('" + PLACE + "')") == 1)
    OWNER = 'owner@example.com'

    def run_admin(email=OWNER):
        f = DATA + '/admin_run.sql'
        open(f, 'w', encoding='utf-8').write(ADMIN_SQL.replace(PLACE, email))
        return psql('', file=f)

    r = run_admin()
    check('S0 admin.sql runs on a project that has no account for that email yet', r.returncode == 0, r.stderr)
    check('S0 and then shows nobody as admin, so the owner can tell to sign up first', r.stdout.strip() == '', repr(r.stdout))

    # ---------- some pretend people ----------
    def user(email, days_ago=0, login_hours_ago=None, meta=None):
        ll = 'null' if login_hours_ago is None else f"now() - interval '{login_hours_ago} hours'"
        md = (json.dumps(meta) if meta else '{}').replace("'", "''")
        return must(f"insert into auth.users (email, created_at, last_sign_in_at, encrypted_password, raw_user_meta_data) values ('{email}', now() - interval '{days_ago} days' - interval '1 hour', {ll}, 'HASH-SECRET-{email}', '{md}'::jsonb) returning id")

    OWN = user(OWNER, 3, 2); STU = user('student@example.com', 0, 0.5); STU2 = user('kid2@example.com', 1); OLD = user('old@example.com', 40, 240)
    r = run_admin()
    check('S0 admin.sql runs again once the account exists (it is safe to run twice)', r.returncode == 0, r.stderr)
    check('S0 and then lists that account as the admin', r.stdout.strip().startswith(OWNER + '|'), r.stdout)
    r = run_admin()
    check('S0 a third run changes nothing', r.returncode == 0 and count('public.admins') == 1, r.stderr)
    anon = dict(role='anon'); auth_stu = dict(role='authenticated', uid=STU); ADM = dict(role='authenticated', uid=OWN)

    # ---------- a brand new project: nothing there yet ----------
    J0 = json.loads(one('select public.admin_overview()', **ADM))
    zero = ['accounts_7d', 'quiz_done', 'providers', 'saved', 'doing', 'waitlist']
    check('S0 with no data yet the admin gets zeros, not errors or nulls', J0['accounts'] == 4 and all(J0[k] == 0 for k in zero if k != 'accounts_7d') and J0['accounts_7d'] == 3, J0)
    check('S0 and empty lists, with 14 empty days', J0['top_saved'] == [] and J0['schools'] == [] and J0['grades'] == [] and J0['waitlist_rows'] == [] and len(J0['daily']) == 14, J0)
    check('S0 accounts with no profile row yet are still listed, with no name', len(J0['accounts_list']) == 4 and all(a['name'] is None and a['quiz_done'] is False and a['provider'] is False and a['wl_org'] is None for a in J0['accounts_list']), J0['accounts_list'])

    for uid, name, ans, prov in [(OWN, 'Owner', {'grade': '12th grade', 'school': 'The Village School'}, False),
                                 (STU, 'Stu', {'grade': '10th grade', 'school': 'The Village School', 'learn': 'secret words'}, False),
                                 (STU2, 'Kid', {'grade': '10th grade', 'school': 'Another school (not listed yet)'}, True),
                                 (OLD, 'Old', None, False)]:
        a = 'null' if ans is None else "'" + json.dumps(ans) + "'::jsonb"
        must(f"insert into public.profiles (id, name, is_provider, quiz_answers) values ('{uid}', '{name}', {str(prov).lower()}, {a})")
    for uid, opp, kind in [(OWN, 'school-001', 'saved'), (STU, 'school-001', 'saved'), (STU2, 'school-001', 'saved'), (STU, 'school-002', 'saved'),
                           (STU2, 'school-002', 'saved'), (OLD, 'community-001', 'saved'), (STU, 'school-003', 'doing')]:
        must(f"insert into public.activity (user_id, opp_id, kind) values ('{uid}', '{opp}', '{kind}')")

    # ---------- the waitlist: visitors ----------
    join = lambda org, email, note='null', **kw: psql(f'select public.join_waitlist({org}, {email}, {note})', **kw)
    r = join("'Houston Academy'", "'Teacher@School.org'", "'We have 40 clubs.'", **anon)
    check('S1 a visitor with no account can join', r.returncode == 0, r.stderr)
    check('S1 the row is stored with the email in lower case', one("select org || '|' || email || '|' || note from public.waitlist") == 'Houston Academy|teacher@school.org|We have 40 clubs.')
    r = join("'Someone Else'", "'TEACHER@school.ORG'", **anon)
    check('S1 the same email again (other capitals, other name) is accepted without a second row', r.returncode == 0 and count() == 1, r.stderr)
    check('S1 and the first answer is not changed', one('select org from public.waitlist') == 'Houston Academy')
    r = join("'  Tidy Club  '", "'  Pad@Example.COM  '", "'   '", **anon)
    check('S1 spaces are trimmed and a blank note is stored as empty', r.returncode == 0 and one("select org || '|' || email || '|' || coalesce(note, 'NULL') from public.waitlist where org = 'Tidy Club'") == 'Tidy Club|pad@example.com|NULL', r.stderr)
    r = join("'Signed In School'", "'in@example.com'", **auth_stu)
    check('S1 a signed-in student can join too', r.returncode == 0 and count() == 3, r.stderr)
    r = psql("select public.join_waitlist(p_org => 'Named Args School', p_email => 'named@example.com')", **anon)
    check('S1 it works with the argument names the website sends, with the note left out', r.returncode == 0 and count(where="where email = 'named@example.com'") == 1, r.stderr)
    r = psql("select public.join_waitlist(p_org => 'Named Note School', p_email => 'named2@example.com', p_note => 'hello')", **anon)
    check('S1 and with the note put in', r.returncode == 0 and one("select note from public.waitlist where email = 'named2@example.com'") == 'hello', r.stderr)
    r = psql("select public.join_waitlist('École Française de Houston', 'first.last+tag@mail.school.k12.tx.us')", **anon)
    check('S1 accents, plus signs and long domains are fine', r.returncode == 0 and count(where="where email = 'first.last+tag@mail.school.k12.tx.us'") == 1, r.stderr)
    r = psql("select public.join_waitlist('Robert''); drop table public.waitlist;--', 'bobby@example.com')", **anon)
    check('S1 odd text is stored as plain text and does nothing', r.returncode == 0 and one("select org from public.waitlist where email = 'bobby@example.com'") == "Robert'); drop table public.waitlist;--")
    n0 = count()
    for label, org, email, note, want in [
        ('no name', "''", "'a@b.co'", 'null', 'Enter the name'), ('a one-letter name', "'X'", "'a@b.co'", 'null', 'Enter the name'),
        ('a name of 121 letters', "'" + 'x' * 121 + "'", "'a@b.co'", 'null', 'Enter the name'), ('a missing name', 'null', "'a@b.co'", 'null', 'Enter the name'),
        ('an email with no @', "'Okay School'", "'nope'", 'null', 'valid email'), ('an email with no dot after the @', "'Okay School'", "'a@b'", 'null', 'valid email'),
        ('an email with a space inside', "'Okay School'", "'a b@c.co'", 'null', 'valid email'), ('an empty email', "'Okay School'", "''", 'null', 'valid email'),
        ('an email with two @', "'Okay School'", "'a@b@c.co'", 'null', 'valid email'), ('a missing email', "'Okay School'", 'null', 'null', 'valid email'),
        ('an email of 255 characters', "'Okay School'", "'" + 'a' * 246 + "@bbbb.com'", 'null', 'valid email'),
        ('a note of 501 characters', "'Okay School'", "'a@b.co'", "'" + 'n' * 501 + "'", 'too long')]:
        e = err(f'select public.join_waitlist({org}, {email}, {note})', **anon)
        check(f'S1 refused with a plain message: {label}', want in e and count() == n0, e[:200])
    check('S1 a note of exactly 500 characters is fine', join("'Long Note School'", "'long@example.com'", "'" + 'n' * 500 + "'", **anon).returncode == 0)
    check('S1 a name of exactly 120 letters and an email of exactly 254 characters are fine', join("'" + 'é' * 120 + "'", "'" + 'a' * 245 + "@bbbb.com'", **anon).returncode == 0)
    check('S1 the unique index on the lower-case email is there', one("select count(*) from pg_indexes where indexname = 'waitlist_email_key' and indexdef ilike '%unique%lower(email%'") == '1')

    # ---------- the waitlist: nobody but the owner of the database can read or change it ----------
    n0 = count(); org0 = one("select org from public.waitlist where email = 'teacher@school.org'")
    for who, kw in [('a visitor', anon), ('a signed-in student', auth_stu), ('the admin', ADM)]:
        for label, sql in [('read it', 'select * from public.waitlist'), ('read one column', 'select email from public.waitlist'),
                           ('write to it', "insert into public.waitlist (org, email) values ('Evil School', 'e@e.co')"),
                           ('change it', "update public.waitlist set org = 'x'"), ('delete from it', 'delete from public.waitlist'),
                           ('empty it', 'truncate public.waitlist')]:
            e = err(sql, **kw)
            check(f'S2 {who} cannot {label} through the website', 'permission denied' in e, e[:200])
    check('S2 so nothing was lost or changed', count() == n0 and one("select org from public.waitlist where email = 'teacher@school.org'") == org0)

    # ---------- the waitlist: the flood guards ----------
    must("update public.waitlist set created_at = now() - interval '2 minutes'")
    r = join("'After A Pause'", "'pause@example.com'", **anon)
    check('S3 entries older than a minute do not count towards the limit', r.returncode == 0)
    must("insert into public.waitlist (org, email) select 'Bot ' || g, 'bot' || g || '@example.com' from generate_series(1, 29) g")
    check('S3 setup: 30 new rows inside the last minute', count(where="where created_at > now() - interval '1 minute'") == 30)
    e = err("select public.join_waitlist('Late School', 'late@example.com')", **anon)
    check('S3 a 31st new entry within a minute is refused with a plain message', 'busy right now' in e and count(where="where email = 'late@example.com'") == 0, e[:200])
    check('S3 an honest repeat of an email already on the list still works and writes nothing', join("'Again'", "'bot1@example.com'", **anon).returncode == 0 and count(where="where org = 'Again'") == 0)
    must("update public.waitlist set created_at = now() - interval '2 minutes'")
    check('S3 a little later it takes entries again', join("'Late School'", "'late@example.com'", **anon).returncode == 0)
    must("update public.waitlist set created_at = now() - interval '2 minutes'")
    must("insert into public.waitlist (org, email, created_at) select 'Old ' || g, 'old' || g || '@example.com', now() - interval '1 day' from generate_series(1, 10000 - (select count(*) from public.waitlist)) g")
    check('S3 setup: the table holds exactly 10,000 rows', count() == 10000, count())
    e = err("select public.join_waitlist('Too Many', 'toomany@example.com')", **anon)
    check('S3 at 10,000 rows no new entry is taken', 'busy right now' in e and count() == 10000, e[:200])
    check('S3 but an email that is already there still gets the normal answer', join("'Again'", "'old1@example.com'", **anon).returncode == 0)
    must("delete from public.waitlist where org like 'Old %' or org like 'Bot %'")
    check('S3 after clearing the junk in the Table Editor it takes entries again', join("'Fresh School'", "'fresh@example.com'", **anon).returncode == 0)

    # ---------- admins ----------
    check('S4 a visitor cannot ask is_admin()', 'permission denied' in err('select public.is_admin()', **anon))
    check('S4 a visitor cannot open admin_overview()', 'permission denied' in err('select public.admin_overview()', **anon))
    check('S4 a signed-in student is not an admin', one('select public.is_admin()', **auth_stu) == 'f')
    e = err('select public.admin_overview()', **auth_stu)
    check('S4 and is refused by admin_overview() with "Admins only."', 'Admins only.' in e and '42501' in e, e[:200])
    check('S4 the owner is an admin', one('select public.is_admin()', **ADM) == 't')
    check('S4 a call with no user id in it is not an admin either', one('select public.is_admin()', role='authenticated') == 'f')
    for who, kw in [('a visitor', anon), ('a signed-in student', auth_stu), ('the admin', ADM)]:
        for label, sql in [('read the admins list', 'select * from public.admins'),
                           ('make someone an admin', f"insert into public.admins (user_id) values ('{STU}')"),
                           ('remove an admin', 'delete from public.admins')]:
            e = err(sql, **kw)
            check(f'S4 {who} cannot {label} through the website', 'permission denied' in e, e[:200])
    check('S4 the admin list is unchanged', count('public.admins') == 1)

    # ---------- what the Admin page gets ----------
    raw = one('select public.admin_overview()', **ADM)
    try:
        J = json.loads(raw)
    except Exception:
        J = {}
        check('S5 admin_overview() returns JSON', False, raw[:300])
    exp_keys = {'accounts', 'accounts_7d', 'quiz_done', 'providers', 'saved', 'doing', 'waitlist', 'daily', 'top_saved', 'schools', 'grades', 'accounts_list', 'waitlist_rows'}
    check('S5 it returns exactly the expected parts and nothing else', set(J) == exp_keys, sorted(set(J) ^ exp_keys))
    check('S5 accounts: 4 in total', J.get('accounts') == 4, J.get('accounts'))
    check('S5 accounts in the last 7 days: 3 (the 40-day-old one is left out)', J.get('accounts_7d') == 3, J.get('accounts_7d'))
    check('S5 finished the quiz: 3 (the one with no answers is left out)', J.get('quiz_done') == 3, J.get('quiz_done'))
    check('S5 providers: 1', J.get('providers') == 1, J.get('providers'))
    check('S5 saved items: 6, "I am doing" items: 1', (J.get('saved'), J.get('doing')) == (6, 1), (J.get('saved'), J.get('doing')))
    check('S5 the waitlist count matches the table', J.get('waitlist') == count(), (J.get('waitlist'), count()))
    check('S5 most saved: school-001 (3), school-002 (2), community-001 (1)', J.get('top_saved', [])[:3] == [{'opp_id': 'school-001', 'n': 3}, {'opp_id': 'school-002', 'n': 2}, {'opp_id': 'community-001', 'n': 1}], J.get('top_saved'))
    check('S5 "doing" items are not counted as saved', all(t['opp_id'] != 'school-003' for t in J.get('top_saved', [])))
    check('S5 schools: The Village School 2, the other one 1', J.get('schools') == [{'name': 'The Village School', 'n': 2}, {'name': 'Another school (not listed yet)', 'n': 1}], J.get('schools'))
    check('S5 grades: 10th grade 2, 12th grade 1', J.get('grades') == [{'name': '10th grade', 'n': 2}, {'name': '12th grade', 'n': 1}], J.get('grades'))
    d = J.get('daily', [])
    today = datetime.now(timezone.utc).astimezone(ZoneInfo('America/Chicago')).date()
    check('S5 daily: 14 days, oldest first, the last one is today in Houston', len(d) == 14 and d[0]['day'] == (today - timedelta(days=13)).isoformat() and d[-1]['day'] == today.isoformat(), [x['day'] for x in d][:1] + [x['day'] for x in d][-1:])
    exp = {}
    for days_ago in (3, 0, 1, 40):
        day = (datetime.now(timezone.utc) - timedelta(days=days_ago, hours=1)).astimezone(ZoneInfo('America/Chicago')).date().isoformat()
        exp[day] = exp.get(day, 0) + 1
    got = {x['day']: x['n'] for x in d}
    check('S5 daily: each day shows the right number of new accounts', sum(got.values()) == 3 and all(got.get(k, 0) == v for k, v in exp.items() if k >= d[0]['day']), (got, exp))
    rows = J.get('waitlist_rows', [])
    check('S5 waitlist rows: newest first, each with name, email, note, time and whether that email has an account', len(rows) == count() and rows[0]['org'] == 'Fresh School' and set(rows[0]) == {'id', 'org', 'email', 'note', 'created_at', 'has_account'}, rows[:1])
    check('S5 the note a visitor wrote is there', any(x['note'] == 'We have 40 clubs.' and x['email'] == 'teacher@school.org' for x in rows))
    check('S5 no quiz answer text and no password hash leaks into the result', 'secret words' not in raw and 'quiz_answers' not in raw and 'HASH-SECRET' not in raw and 'encrypted_password' not in raw, raw[:300])
    must("insert into public.waitlist (org, email, created_at) select 'Many ' || g, 'many' || g || '@example.com', now() - interval '1 day' - g * interval '1 second' from generate_series(1, 600) g")
    J2 = json.loads(one('select public.admin_overview()', **ADM))
    check('S5 the list holds the newest 500, while the count is the real total', len(J2['waitlist_rows']) == 500 and J2['waitlist'] == count() and J2['waitlist'] > 500, (len(J2['waitlist_rows']), J2['waitlist']))
    must("delete from public.waitlist where org like 'Many %'")

    # ---------- the accounts list: who signed up, and who is on the waitlist ----------
    r = join("'Student Org'", "'Student@Example.com'", **anon)
    check('S5b setup: one of the students also joins the waitlist', r.returncode == 0, r.stderr)
    J3 = json.loads(one('select public.admin_overview()', **ADM))
    acc = J3.get('accounts_list', [])
    order = ['student@example.com', 'kid2@example.com', OWNER, 'old@example.com']
    by_email = {a['email']: a for a in acc}
    check('S5b the accounts list has every account, newest first', [a['email'] for a in acc] == order, [a['email'] for a in acc])
    check('S5b each account has a name, email, role, provider flag, joined time, last log in, quiz flag and waitlist school, and nothing else',
          bool(acc) and all(set(a) == {'name', 'email', 'role', 'provider', 'created_at', 'last_login', 'quiz_done', 'wl_org'} for a in acc), [sorted(a) for a in acc][:1])
    check('S5b the names come from the profiles', [by_email[e]['name'] for e in order] == ['Stu', 'Kid', 'Owner', 'Old'], by_email)
    check('S5b role and provider come from the profile (only the second student is a provider)',
          {e: (a['role'], a['provider']) for e, a in by_email.items()} == {'student@example.com': ('Student', False), 'kid2@example.com': ('Student', True), OWNER: ('Student', False), 'old@example.com': ('Student', False)}, by_email)
    check('S5b quiz finished: yes for three, no for the one with no answers',
          {e: a['quiz_done'] for e, a in by_email.items()} == {'student@example.com': True, 'kid2@example.com': True, OWNER: True, 'old@example.com': False}, by_email)
    check('S5b last log in is there, and empty for the one who never logged in again', [by_email[e]['last_login'] is None for e in order] == [False, True, False, False], by_email)
    check('S5b joined and last log in are real timestamps', all(re.match(r'^\d{4}-\d\d-\d\dT', a['created_at']) for a in acc) and re.match(r'^\d{4}-\d\d-\d\dT', by_email[OWNER]['last_login']) is not None, acc[:1])
    check('S5b the student who joined the waitlist shows the school they typed, the others show none',
          {e: a['wl_org'] for e, a in by_email.items()} == {'student@example.com': 'Student Org', 'kid2@example.com': None, OWNER: None, 'old@example.com': None}, by_email)
    wl = {x['email']: x for x in J3['waitlist_rows']}
    check('S5b and that waitlist entry says it has an account, while another one does not',
          wl['student@example.com']['has_account'] is True and wl['teacher@school.org']['has_account'] is False, (wl.get('student@example.com'), wl.get('teacher@school.org')))
    raw3 = json.dumps(J3)
    check('S5b still no quiz answer text and no password hash anywhere in the result', 'secret words' not in raw3 and 'quiz_answers' not in raw3 and 'HASH-SECRET' not in raw3 and 'encrypted_password' not in raw3)
    NP = user('meta@example.com', 0, 1, {'name': '  Meta Name ', 'role': 'Student', 'provider': True, 'org': 'Chess Club'})
    J4 = json.loads(one('select public.admin_overview()', **ADM))
    a5 = {a['email']: a for a in J4['accounts_list']}.get('meta@example.com', {})
    check('S5b an account with no profile row yet takes its name, role and provider flag from what was typed at sign-up',
          (a5.get('name'), a5.get('role'), a5.get('provider'), a5.get('quiz_done')) == ('Meta Name', 'Student', True, False), a5)
    check('S5b and the account count and the list both grow by one', J4['accounts'] == 5 and len(J4['accounts_list']) == 5, (J4['accounts'], len(J4['accounts_list'])))
    must(f"delete from auth.users where id = '{NP}'")
    must("insert into auth.users (email, created_at) select 'bulk' || g || '@example.com', now() - interval '100 days' - g * interval '1 second' from generate_series(1, 600) g")
    J5 = json.loads(one('select public.admin_overview()', **ADM))
    check('S5b the list holds the newest 500, while the count is the real total (the newest accounts stay at the top)',
          len(J5['accounts_list']) == 500 and J5['accounts'] == 604 and [a['email'] for a in J5['accounts_list']][:4] == order, (len(J5['accounts_list']), J5['accounts']))
    must("delete from auth.users where email like 'bulk%@example.com'")

    # ---------- feedback.sql: the Send feedback form and the Admin page's Feedback box ----------
    FB_SQL = open(REPO + '/supabase/feedback.sql', encoding='utf-8').read()
    check('S9 feedback.sql holds no email address, so nothing private is public', not re.findall(r'[A-Za-z0-9._+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}', FB_SQL))
    r = psql('', file=REPO + '/supabase/feedback.sql')
    check('S9 supabase/feedback.sql runs once admin.sql has been run', r.returncode == 0, r.stderr)
    q = lambda t: "'" + t.replace("'", "''") + "'"
    fbn = lambda: count('public.feedback')
    send = lambda msg, email='null', page='null', **kw: psql(f'select public.submit_feedback({msg}, {email}, {page})', **kw)
    check('S9 a new project has no messages yet', fbn() == 0)
    r = send(q('The robotics page has the wrong day.'), q('Kid@School.EDU'), q('School'), **anon)
    check('S9 a visitor (not signed in) can send a message', r.returncode == 0 and fbn() == 1, r.stderr)
    check('S9 it is stored with the message, the email in lower case and the page', one("select message || '|' || email || '|' || page from public.feedback") == 'The robotics page has the wrong day.|kid@school.edu|School')
    check('S9 and with a time (now), and a number from the table', one("select count(*) from public.feedback where created_at > now() - interval '1 minute' and id is not null") == '1')
    r = send(q('  padded words  '), q('   '), q('   '), **anon)
    check('S9 spaces are trimmed and a blank email or page is stored as empty', r.returncode == 0 and one("select message || '|' || coalesce(email, 'NULL') || '|' || coalesce(page, 'NULL') from public.feedback where message like 'padded%'") == 'padded words|NULL|NULL', r.stderr)
    r = send(q('Long page name'), 'null', q('x' * 60), **anon)
    check('S9 a page name longer than 40 characters is cut, not refused', r.returncode == 0 and one("select length(page) from public.feedback where message = 'Long page name'") == '40', r.stderr)
    r = psql("select public.submit_feedback(p_message => 'named only')", **anon)
    check('S9 it works with just a message (the other two are optional)', r.returncode == 0 and one("select count(*) from public.feedback where message = 'named only' and email is null and page is null") == '1', r.stderr)
    r = psql("select public.submit_feedback(p_page => 'Home', p_email => 'n@x.org', p_message => 'out of order')", **anon)
    check('S9 and with the named values in any order (as PostgREST sends them)', r.returncode == 0 and one("select page || '|' || email from public.feedback where message = 'out of order'") == 'Home|n@x.org', r.stderr)
    r = send(q('Signed in feedback'), 'null', q('Explore'), **auth_stu)
    check('S9 a signed-in student can send one too, and nothing about who they are is stored', r.returncode == 0 and one("select count(*) from public.feedback where message = 'Signed in feedback'") == '1' and one("select count(*) from information_schema.columns where table_schema = 'public' and table_name = 'feedback' and column_name ~ 'user|uid|ip'") == '0', r.stderr)
    r = send(q("Robert'); drop table public.feedback;--"), q('bobby@example.com'), **anon)
    check('S9 odd text is stored as plain text and does nothing', r.returncode == 0 and one("select message from public.feedback where email = 'bobby@example.com'") == "Robert'); drop table public.feedback;--")
    r = send("E'line one\\nline two é\\ttab \U0001F600'", **anon)
    check('S9 line breaks, accents and emoji are kept', r.returncode == 0 and one("select count(*) from public.feedback where message = E'line one\\nline two é\\ttab \U0001F600'") == '1', r.stderr)
    n0 = fbn()
    for label, msg, email, want in [
        ('no message', "''", 'null', 'Write a few words first.'), ('a missing message', 'null', 'null', 'Write a few words first.'),
        ('only spaces', "'      '", 'null', 'Write a few words first.'), ('two letters', "'ab'", 'null', 'Write a few words first.'),
        ('2001 characters', q('x' * 2001), 'null', 'too long'),
        ('an email with no @', "'fine words'", "'nope'", "doesn't look right"), ('an email with no dot after the @', "'fine words'", "'a@b'", "doesn't look right"),
        ('an email with a space inside', "'fine words'", "'a b@c.co'", "doesn't look right"), ('an email with two @', "'fine words'", "'a@b@c.co'", "doesn't look right"),
        ('an email of 255 characters', "'fine words'", "'" + 'a' * 246 + "@bbbb.com'", "doesn't look right")]:
        e = err(f'select public.submit_feedback({msg}, {email})', **anon)
        check(f'S9 refused with a plain message: {label}', want in e and 'P0001' in e and fbn() == n0, e[:200])
    check('S9 a message of exactly 3 characters is fine', send(q('abc'), **anon).returncode == 0)
    check('S9 a message of exactly 2000 characters is fine', send(q('y' * 2000), **anon).returncode == 0 and one("select count(*) from public.feedback where length(message) = 2000") == '1')
    check('S9 an email of exactly 254 characters is fine', send(q('fine words'), q('a' * 245 + '@bbbb.com'), **anon).returncode == 0)
    check('S9 the newest-first index is there', one("select count(*) from pg_indexes where indexname = 'feedback_newest_idx'") == '1')
    r = psql('', file=REPO + '/supabase/feedback.sql'); k = fbn()
    check('S9 running feedback.sql again is safe and keeps every message', r.returncode == 0 and fbn() == k and k > 5, r.stderr)
    # nobody can read or change the table through the website
    k = fbn(); m0 = one("select message from public.feedback order by id limit 1")
    for who, kw in [('a visitor', anon), ('a signed-in student', auth_stu), ('the admin', ADM)]:
        for label, sql in [('read it', 'select * from public.feedback'), ('read one column', 'select email from public.feedback'),
                           ('write to it', "insert into public.feedback (message) values ('Evil message')"),
                           ('change it', "update public.feedback set message = 'x'"), ('delete from it', 'delete from public.feedback'),
                           ('empty it', 'truncate public.feedback')]:
            e = err(sql, **kw)
            check(f'S9 {who} cannot {label} through the website', 'permission denied' in e, e[:200])
    check('S9 so nothing was lost or changed', fbn() == k and one("select message from public.feedback order by id limit 1") == m0)
    # reading them: admins only
    check('S9 a visitor cannot open admin_feedback()', 'permission denied' in err('select public.admin_feedback()', **anon))
    e = err('select public.admin_feedback()', **auth_stu)
    check('S9 a signed-in student is refused by admin_feedback() with "Admins only."', 'Admins only.' in e and '42501' in e, e[:200])
    check('S9 a call with no user id in it is refused too', 'Admins only.' in err('select public.admin_feedback()', role='authenticated'))
    raw = one('select public.admin_feedback()', **ADM)
    try:
        F = json.loads(raw)
    except Exception:
        F = {}; check('S9 admin_feedback() returns JSON for the admin', False, raw[:300])
    check('S9 the admin gets the real count and the rows, and nothing else', set(F) == {'count', 'rows'} and F.get('count') == fbn() and len(F.get('rows', [])) == fbn(), (list(F), F.get('count'), fbn()))
    rows = F.get('rows', [])
    check('S9 each row has an id, the time, the message, the email and the page, and nothing else', bool(rows) and all(set(x) == {'id', 'created_at', 'message', 'email', 'page'} for x in rows), rows[:1])
    check('S9 the newest message is first (the last one sent above, with its 254-character email)', rows[0]['message'] == 'fine words' and rows[0]['email'] == 'a' * 245 + '@bbbb.com', rows[0])
    ids = [x['id'] for x in rows]
    check('S9 rows are newest first (ids go down)', ids == sorted(ids, reverse=True) and len(set(ids)) == len(ids), ids[:5])
    check('S9 the first message sent comes last, with its email and page as stored', rows[-1]['message'] == 'The robotics page has the wrong day.' and rows[-1]['email'] == 'kid@school.edu' and rows[-1]['page'] == 'School', rows[-1])
    check('S9 an empty email or page comes back as null (not a string)', any(x['email'] is None for x in rows) and any(x['page'] is None for x in rows))
    must("insert into public.feedback (message, created_at) select 'Bulk ' || g, now() - interval '1 day' - g * interval '1 second' from generate_series(1, 600) g")
    F2 = json.loads(one('select public.admin_feedback()', **ADM))
    check('S9 600 more messages: the list holds the newest 500, while the count is the real total', len(F2['rows']) == 500 and F2['count'] == fbn() and F2['count'] > 600, (len(F2['rows']), F2['count']))
    check('S9 and the newest ones are the ones kept', all(not x['message'].startswith('Bulk ') for x in F2['rows'][:len(rows)]) and F2['rows'][0]['message'] == rows[0]['message'])
    must("delete from public.feedback where message like 'Bulk %'")
    # the flood guards
    must("update public.feedback set created_at = now() - interval '2 minutes'")
    check('S9 messages older than a minute do not count towards the limit', send(q('After a pause'), **anon).returncode == 0)
    must("insert into public.feedback (message) select 'Bot ' || g from generate_series(1, 29) g")
    check('S9 setup: 30 new rows inside the last minute', count('public.feedback', "where created_at > now() - interval '1 minute'") == 30)
    k = fbn()
    e = err("select public.submit_feedback('Late message')", **anon)
    check('S9 a 31st new message within a minute is refused with a plain message', 'busy right now' in e and fbn() == k, e[:200])
    must("update public.feedback set created_at = now() - interval '2 minutes'")
    check('S9 a little later it takes messages again', send(q('Late message'), **anon).returncode == 0)
    must("update public.feedback set created_at = now() - interval '2 minutes'")
    must("insert into public.feedback (message, created_at) select 'Old ' || g, now() - interval '1 day' from generate_series(1, 10000 - (select count(*) from public.feedback)) g")
    check('S9 setup: the table holds exactly 10,000 rows', fbn() == 10000, fbn())
    e = err("select public.submit_feedback('Too many')", **anon)
    check('S9 at 10,000 rows no new message is taken', 'busy right now' in e and fbn() == 10000, e[:200])
    must("delete from public.feedback where message like 'Old %' or message like 'Bot %'")
    check('S9 after clearing the junk in the Table Editor it takes messages again', send(q('Fresh message'), **anon).returncode == 0)
    # who may run what, and how the functions run
    qq = """select p.proname || ':' || string_agg(distinct a.grantee::regrole::text, ',' order by a.grantee::regrole::text)
            from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
            where n.nspname = 'public' and p.proname in ('submit_feedback', 'admin_feedback') and a.privilege_type = 'EXECUTE'
            group by p.proname order by 1"""
    got = one(qq)
    check('S9 who may run each function: submit_feedback visitors and signed-in people, admin_feedback signed-in people only, never "public"',
          got.splitlines() == ['admin_feedback:authenticated,postgres,service_role', 'submit_feedback:anon,authenticated,postgres,service_role'], got)
    check('S9 the table has row-level security turned on, and the website roles have no rights on it', one("select relrowsecurity from pg_class where relname = 'feedback'") == 't' and one("select count(*) from information_schema.role_table_grants where table_schema = 'public' and table_name = 'feedback' and grantee in ('anon', 'authenticated')") == '0')
    check('S9 both functions run with the owner\'s rights and an empty search path', one("select count(*) from pg_proc where proname in ('submit_feedback', 'admin_feedback') and prosecdef and proconfig @> array['search_path=\"\"']") == '2')
    check('S9 the table is not tied to accounts (no link to auth.users)', one("select count(*) from pg_constraint where conrelid = 'public.feedback'::regclass and contype = 'f'") == '0')
    must("delete from public.feedback where message not in ('The robotics page has the wrong day.', 'padded words')")
    n_fb = fbn()

    # ---------- admin_matches.sql: tap an email on the Admin page to see that person's top matches ----------
    AM_SQL = open(REPO + '/supabase/admin_matches.sql', encoding='utf-8').read()
    check('S10 admin_matches.sql holds no email address, so nothing private is public', not re.findall(r'[A-Za-z0-9._+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}', AM_SQL))
    r = psql('', file=REPO + '/supabase/admin_matches.sql')
    check('S10 supabase/admin_matches.sql runs once admin.sql has been run', r.returncode == 0, r.stderr)
    r = psql('', file=REPO + '/supabase/admin_matches.sql')
    check('S10 running it a second time is safe', r.returncode == 0, r.stderr)
    am = lambda email, **kw: one(f"select public.admin_user_answers({email})", **kw)
    n_users, n_prof, n_act = count('auth.users'), count('public.profiles'), count('public.activity')
    A = json.loads(am(q('student@example.com'), **ADM))
    check('S10 the admin gets found and that one person\'s quiz answers, exactly as saved', A == {'found': True, 'answers': {'grade': '10th grade', 'school': 'The Village School', 'learn': 'secret words'}}, A)
    check('S10 only those two keys come back: no id, no password hash, no email, no saved items, no other account',
          set(A) == {'found', 'answers'} and 'HASH-SECRET' not in json.dumps(A) and 'encrypted_password' not in json.dumps(A) and STU not in json.dumps(A) and 'student@example.com' not in json.dumps(A))
    check('S10 and nothing about the other people leaks into it', 'Another school' not in json.dumps(A) and 'The Village School' in json.dumps(A) and 'Owner' not in json.dumps(A))
    A2 = json.loads(am(q('  Student@EXAMPLE.com '), **ADM))
    check('S10 capital letters and spaces around the email do not matter', A2 == A, A2)
    A3 = json.loads(am(q('kid2@example.com'), **ADM))
    check('S10 another person gets their own answers', A3 == {'found': True, 'answers': {'grade': '10th grade', 'school': 'Another school (not listed yet)'}}, A3)
    A4 = json.loads(am(q('old@example.com'), **ADM))
    check('S10 a person with a profile but no quiz answers comes back found, with empty answers', A4 == {'found': True, 'answers': {}}, A4)
    NOP = user('noprofile@example.com', 2)
    A5 = json.loads(am(q('noprofile@example.com'), **ADM))
    check('S10 a person with no profile row yet comes back found, with empty answers', A5 == {'found': True, 'answers': {}}, A5)
    must(f"delete from auth.users where id = '{NOP}'")
    A6 = json.loads(am(q('nobody@example.com'), **ADM))
    check('S10 an email with no account comes back found: false', A6 == {'found': False}, A6)
    for label, arg in [('a blank email', q('')), ('only spaces', q('   ')), ('a missing email', 'null'), ('a percent sign', q('%')), ('a pattern', q('%@example.com')),
                       ('an underscore pattern', q('_tudent@example.com')), ('SQL in the text', q("x' or '1'='1")), ('a half of an address', q('student'))]:
        try:
            got = json.loads(am(arg, **ADM))
        except Exception as e:
            got = 'ERR ' + str(e)
        check(f'S10 {label} finds nobody (exact matches only, so it cannot be used to read everyone)', got == {'found': False}, got)
    must("insert into auth.users (email, created_at, encrypted_password) values ('', now(), 'HASH-SECRET-blank')")
    A7 = json.loads(am(q(''), **ADM))
    check('S10 even an account that has an empty email is not handed out for a blank email', A7 == {'found': False}, A7)
    must("delete from auth.users where email = ''")
    check('S10 reading answers changed nothing: the same number of accounts, profiles and saved items', (count('auth.users'), count('public.profiles'), count('public.activity')) == (n_users, n_prof, n_act))
    # who may ask
    check('S10 a visitor cannot run it', 'permission denied' in err(f"select public.admin_user_answers({q('student@example.com')})", **anon))
    e = err(f"select public.admin_user_answers({q('student@example.com')})", **auth_stu)
    check('S10 a signed-in student is refused with "Admins only." and gets nothing', 'Admins only.' in e and '42501' in e and 'secret words' not in e, e[:200])
    e2 = err(f"select public.admin_user_answers({q('nobody@example.com')})", **auth_stu)
    check('S10 and the refusal is the same whether or not the email has an account, so it cannot be used to find out who is signed up', e.split('\n')[0] == e2.split('\n')[0] and 'Admins only.' in e2, (e[:120], e2[:120]))
    e3 = err(f"select public.admin_user_answers({q('student@example.com')})", role='authenticated')
    check('S10 a call with no user id in it is refused too', 'Admins only.' in e3, e3[:200])
    e4 = err(f"select public.admin_user_answers({q('kid2@example.com')})", role='authenticated', uid=OLD)
    check('S10 a signed-in person asking about someone else is refused (and about themselves, too: it is for admins only)', 'Admins only.' in e4 and 'Admins only.' in err(f"select public.admin_user_answers({q('old@example.com')})", role='authenticated', uid=OLD))
    # how it is built
    qq = """select p.proname || ':' || string_agg(distinct a.grantee::regrole::text, ',' order by a.grantee::regrole::text)
            from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
            where n.nspname = 'public' and p.proname = 'admin_user_answers' and a.privilege_type = 'EXECUTE'
            group by p.proname"""
    got = one(qq)
    check('S10 only signed-in people may run it (and the owner roles), never "public" or visitors', got == 'admin_user_answers:authenticated,postgres,service_role', got)
    check('S10 it runs with the owner\'s rights and an empty search path', one("select count(*) from pg_proc where proname = 'admin_user_answers' and prosecdef and proconfig @> array['search_path=\"\"']") == '1')
    check('S10 it takes exactly one email (so one person at a time) and nothing else', one("select pg_get_function_arguments(p.oid) from pg_proc p where p.proname = 'admin_user_answers'") == 'p_email text')
    check('S10 there is only one version of it', one("select count(*) from pg_proc where proname = 'admin_user_answers'") == '1')
    check('S10 admin_overview() still never returns anyone\'s quiz answers (the new file does not change it)', 'secret words' not in one('select public.admin_overview()', **ADM) and 'quiz_answers' not in one('select public.admin_overview()', **ADM))
    must(f"delete from public.admins where user_id = '{OWN}'")
    check('S10 once the owner is taken off the admins list it refuses them too', 'Admins only.' in err(f"select public.admin_user_answers({q('student@example.com')})", **ADM))
    run_admin()
    check('S10 and works again after section 3 of admin.sql is run again', json.loads(am(q('student@example.com'), **ADM))['found'] is True)

    # ---------- schema.sql and performance.sql: faster access rules and four indexes, with the same answers as before ----------
    PERF_SQL = open(REPO + '/supabase/performance.sql', encoding='utf-8').read()
    EMAIL_RE = r'[A-Za-z0-9._+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}'
    POL = ("select string_agg(tablename || '|' || policyname || '|' || cmd || '|' || coalesce(qual, '') || '|' || coalesce(with_check, ''), chr(10) order by tablename, policyname) "
           "from pg_policies where schemaname = 'public'")
    NEW_IDX = 'friendships_friend_id_idx,messages_from_user_idx,messages_to_user_idx,posts_owner_idx'
    IDX = ("select string_agg(indexname, ',' order by indexname) from pg_indexes where schemaname = 'public' and indexname in "
           "('friendships_friend_id_idx', 'messages_from_user_idx', 'messages_to_user_idx', 'posts_owner_idx')")
    bare = lambda txt: len(re.findall(r'auth\.uid\(\)', txt)) - len(re.findall(r'SELECT auth\.uid\(\)', txt))
    new_rules = one(POL)
    check('S11 schema.sql makes the 10 access rules on the five older tables', len(new_rules.splitlines()) == 10, new_rules)
    check('S11 every rule asks for (select auth.uid()), so Postgres works out the signed-in person once per question and not once per row',
          'SELECT auth.uid()' in new_rules and bare(new_rules) == 0, new_rules)
    check('S11 schema.sql also makes an index on each of the four columns that point at another table', one(IDX) == NEW_IDX, one(IDX))
    check('S11 performance.sql holds no email address, no key and no password, so nothing private is public',
          not re.findall(EMAIL_RE, PERF_SQL) and 'sb_' not in PERF_SQL and 'eyJ' not in PERF_SQL and 'service_role' not in PERF_SQL)
    check('S11 performance.sql changes exactly the 10 rules schema.sql makes, by name',
          sorted(re.findall(r'(?m)^alter policy "([^"]+)"', PERF_SQL)) == sorted(re.findall(r'(?m)^create policy "([^"]+)"', open(REPO + '/supabase/schema.sql', encoding='utf-8').read())) and len(re.findall(r'(?m)^alter policy', PERF_SQL)) == 10)
    # pretend this is the real project before 2026-12-12: the old wording and no indexes
    must('''
alter policy "profiles: own row" on public.profiles using (auth.uid() = id) with check (auth.uid() = id);
alter policy "activity: own rows" on public.activity using (auth.uid() = user_id) with check (auth.uid() = user_id);
alter policy "friends: own rows" on public.friendships using (auth.uid() = user_id) with check (auth.uid() = user_id);
alter policy "posts: read approved or own" on public.posts using (status = 'Approved' or owner = auth.uid());
alter policy "posts: insert own" on public.posts with check (owner = auth.uid());
alter policy "posts: update own" on public.posts using (owner = auth.uid());
alter policy "posts: delete own" on public.posts using (owner = auth.uid());
alter policy "messages: read mine" on public.messages using (auth.uid() in (from_user, to_user));
alter policy "messages: send as me" on public.messages with check (from_user = auth.uid());
alter policy "messages: mark mine read" on public.messages using (to_user = auth.uid());
drop index public.friendships_friend_id_idx, public.messages_from_user_idx, public.messages_to_user_idx, public.posts_owner_idx;''')
    old_rules = one(POL)
    check('S11 (the older project: every rule calls auth.uid() bare and the four indexes are missing)', bare(old_rules) >= 10 and bare(old_rules) == old_rules.count('auth.uid()') and one(IDX) == '', (bare(old_rules), one(IDX)))
    r = psql('', file=REPO + '/supabase/performance.sql')
    check('S11 supabase/performance.sql runs on that older project', r.returncode == 0, r.stderr)
    check('S11 and leaves exactly the rules schema.sql makes (same words, nothing added or lost)', one(POL) == new_rules, one(POL))
    check('S11 and the four indexes are back', one(IDX) == NEW_IDX, one(IDX))
    r = psql('', file=REPO + '/supabase/performance.sql')
    check('S11 running performance.sql a second time is safe and changes nothing', r.returncode == 0 and one(POL) == new_rules and one(IDX) == NEW_IDX, r.stderr)
    # who sees and may change what: the same answers the old rules gave (the live project was checked the same way on 2026-12-12)
    check('S11 a student sees only their own profile and only their own 3 saved items', one('select count(*) from public.profiles', **auth_stu) == '1' and one('select id from public.profiles', **auth_stu) == STU and one('select count(*) from public.activity', **auth_stu) == '3')
    r = psql(f"insert into public.activity (user_id, opp_id, kind) values ('{STU}', 's11-mine', 'saved')", **auth_stu)
    e = err(f"insert into public.activity (user_id, opp_id, kind) values ('{STU2}', 's11-theirs', 'saved')", **auth_stu)
    check('S11 a student can save something for themselves, but not as somebody else', r.returncode == 0 and 'row-level security' in e, (r.stderr, e[:200]))
    check("S11 a student cannot change or remove somebody else's saved items (no rows are touched)",
          one(f"with d as (delete from public.activity where user_id = '{STU2}' returning 1) select count(*) from d", **auth_stu) == '0'
          and one(f"with u as (update public.activity set kind = 'doing' where user_id = '{STU2}' returning 1) select count(*) from u", **auth_stu) == '0'
          and count('public.activity', f"where user_id = '{STU2}'") == 2)
    must(f"insert into public.posts (owner, scope, name, description, status) values ('{STU2}', 'School', 's11-approved', 'd', 'Approved'), ('{STU2}', 'School', 's11-pending', 'd', 'Pending review')")
    seen_posts = lambda who: one("select string_agg(name, ',' order by name) from public.posts where name like 's11-%'", **who)
    check('S11 an approved post is visible to everybody, a pending one only to the person who wrote it',
          seen_posts(anon) == 's11-approved' and seen_posts(auth_stu) == 's11-approved' and seen_posts(dict(role='authenticated', uid=STU2)) == 's11-approved,s11-pending')
    r = psql(f"insert into public.posts (owner, scope, name, description) values ('{STU}', 'School', 's11-mine', 'd')", **auth_stu)
    e = err(f"insert into public.posts (owner, scope, name, description) values ('{STU2}', 'School', 's11-fake', 'd')", **auth_stu)
    e2 = err(f"insert into public.posts (owner, scope, name, description) values ('{STU}', 'School', 's11-anon', 'd')", **anon)
    check('S11 a student can write a post as themselves, not as somebody else, and a visitor cannot write one at all',
          r.returncode == 0 and 'row-level security' in e and ('row-level security' in e2 or 'permission denied' in e2), (r.stderr, e[:150], e2[:150]))
    check("S11 a student can edit and delete their own post but not somebody else's",
          one("with u as (update public.posts set description = 'e' where name = 's11-mine' returning 1) select count(*) from u", **auth_stu) == '1'
          and one("with u as (update public.posts set description = 'e' where name = 's11-approved' returning 1) select count(*) from u", **auth_stu) == '0'
          and one("with d as (delete from public.posts where name = 's11-approved' returning 1) select count(*) from d", **auth_stu) == '0'
          and one("with d as (delete from public.posts where name = 's11-mine' returning 1) select count(*) from d", **auth_stu) == '1')
    r = psql(f"insert into public.friendships (user_id, friend_id) values ('{STU}', '{STU2}')", **auth_stu)
    e = err(f"insert into public.friendships (user_id, friend_id) values ('{STU2}', '{OLD}')", **auth_stu)
    check('S11 a student can add a friend as themselves, not as somebody else', r.returncode == 0 and 'row-level security' in e, (r.stderr, e[:200]))
    check('S11 and only the person who added the friend sees that row',
          one('select count(*) from public.friendships', **auth_stu) == '1' and one('select count(*) from public.friendships', role='authenticated', uid=STU2) == '0' and one('select count(*) from public.friendships', **anon) == '0')
    r = psql(f"insert into public.messages (from_user, to_user, subject, body) values ('{STU}', '{STU2}', 's11-hello', 'b')", **auth_stu)
    e = err(f"insert into public.messages (from_user, to_user, subject, body) values ('{STU2}', '{STU}', 's11-fake', 'b')", **auth_stu)
    check('S11 a student can send a message as themselves, not as somebody else', r.returncode == 0 and 'row-level security' in e, (r.stderr, e[:200]))
    seen_msgs = lambda who: one("select string_agg(subject, ',' order by subject) from public.messages where subject like 's11-%'", **who)
    check('S11 only the sender and the receiver can read a message',
          seen_msgs(auth_stu) == 's11-hello' and seen_msgs(dict(role='authenticated', uid=STU2)) == 's11-hello' and seen_msgs(dict(role='authenticated', uid=OLD)) == '' and seen_msgs(anon) == '')
    mark = "with u as (update public.messages set read = true where subject = 's11-hello' returning 1) select count(*) from u"
    check('S11 only the receiver can mark a message read', one(mark, **auth_stu) == '0' and one(mark, role='authenticated', uid=STU2) == '1')
    check('S11 a visitor sees nothing in the older tables (except approved posts) and a signed-in student sees nothing of the waitlist or the admin list',
          all(one(f'select count(*) from public.{t}', **anon) == '0' for t in ('profiles', 'activity', 'friendships', 'messages')) and 'permission denied' in err('select count(*) from public.waitlist', **auth_stu) and 'permission denied' in err('select count(*) from public.admins', **auth_stu))
    must(f"delete from public.messages where subject like 's11-%'; delete from public.posts where name like 's11-%'; delete from public.friendships where user_id = '{STU}'; delete from public.activity where opp_id like 's11-%'")
    check('S11 the checks above left nothing behind', count('public.messages') == 0 and count('public.posts') == 0 and count('public.friendships') == 0 and count('public.activity', "where opp_id like 's11-%'") == 0)

    # ---------- keepalive.sql: the second daily "stay awake" job, run by Supabase itself (pg_cron and pg_net are not in this stand-in, so they are pretended) ----------
    KEEP_SQL = open(REPO + '/supabase/keepalive.sql', encoding='utf-8').read()
    INDEX_HTML = open(REPO + '/index.html', encoding='utf-8').read()
    sb_url = re.search(r'SB_URL="([^"]+)"', INDEX_HTML).group(1)
    sb_key = re.search(r'SB_KEY="([^"]+)"', INDEX_HTML).group(1)
    check('S12 keepalive.sql turns on pg_cron and pg_net and nothing else', re.findall(r'(?m)^create extension if not exists (\w+)', KEEP_SQL) == ['pg_cron', 'pg_net'], re.findall(r'(?m)^create extension.*', KEEP_SQL))
    urls = re.findall(r"'(https?://[^']+)'", KEEP_SQL)
    check("S12 it only ever opens the project's own web address (the one in index.html), twice, and only reads (GET)",
          len(urls) == 2 and all(u.startswith(sb_url + '/rest/v1/') for u in urls) and 'http_post' not in KEEP_SQL and 'http_delete' not in KEEP_SQL, urls)
    check('S12 the key in it is the public publishable key that index.html already shows, and no secret key or login token is in the file',
          KEEP_SQL.count(sb_key) == 2 and set(re.findall(r'sb_[A-Za-z0-9_]+', KEEP_SQL)) == {sb_key} and 'eyJ' not in KEEP_SQL and 'service_role' not in KEEP_SQL and sb_key.startswith('sb_publishable_'), set(re.findall(r'sb_[A-Za-z0-9_]+', KEEP_SQL)))
    check('S12 and it holds no email address', not re.findall(EMAIL_RE, KEEP_SQL))
    must('''
create schema cron;
create table cron.job (jobname text primary key, schedule text not null, command text not null);
create function cron.schedule(job_name text, schedule text, command text) returns bigint language sql as
  $f$ insert into cron.job values (job_name, schedule, command) on conflict (jobname) do update set schedule = excluded.schedule, command = excluded.command returning 1::bigint $f$;
create schema net;
create table net.sent (url text, headers jsonb, timeout_ms int);
create function net.http_get(url text, params jsonb default '{}', headers jsonb default '{}', timeout_milliseconds int default 5000) returns bigint language sql as
  $f$ insert into net.sent values (url, headers, timeout_milliseconds) returning 1::bigint $f$;
grant usage on schema cron, net to postgres;
grant all on cron.job, net.sent to postgres;''', user='supabase_admin')
    keep_file = DATA + '/keepalive_run.sql'
    open(keep_file, 'w', encoding='utf-8').write(re.sub(r'(?m)^create extension .*;\n', '', KEEP_SQL))
    r = psql('', file=keep_file)
    check('S12 the file runs (with the two extensions pretended)', r.returncode == 0, r.stderr)
    r = psql('', file=keep_file)
    check('S12 running it again is safe: still one job, with the same name', r.returncode == 0 and one('select count(*) from cron.job') == '1' and one('select jobname from cron.job') == 'bulletin-keepalive', r.stderr)
    check('S12 the job runs once a day, at 01:41 UTC', one('select schedule from cron.job') == '41 1 * * *', one('select schedule from cron.job'))
    job_cmd = one('select command from cron.job')
    r = psql(job_cmd)
    sent = json.loads(one("select coalesce(json_agg(json_build_object('url', url, 'key', headers->>'apikey', 'ms', timeout_ms) order by url), '[]'::json) from net.sent"))
    check("S12 the job's own text runs, and asks the profiles list and the activity list once each, with the key in the apikey header only and a 10 second limit",
          r.returncode == 0 and [s['url'] for s in sent] == [sb_url + '/rest/v1/activity?select=opp_id&limit=1', sb_url + '/rest/v1/profiles?select=id&limit=1'] and all(s['key'] == sb_key and s['ms'] == 10000 for s in sent), (r.stderr, sent))
    must('drop schema cron cascade; drop schema net cascade', user='supabase_admin')
    check('S12 the pretend extensions are gone again', one("select count(*) from pg_namespace where nspname in ('cron', 'net')") == '0')

    # ---------- taking admin away, and deleting accounts ----------
    must(f"delete from public.admins where user_id = '{OWN}'")
    check('S6 once removed from the list the owner is refused again', one('select public.is_admin()', **ADM) == 'f' and 'Admins only.' in err('select public.admin_overview()', **ADM))
    run_admin()
    check('S6 and is an admin again after section 3 is run again', one('select public.is_admin()', **ADM) == 't')
    n_wl = count()
    r = psql('select public.delete_my_account()', **ADM)
    check('S6 deleting the admin account (Settings > Delete my account) works and removes the admin row with it', r.returncode == 0 and count('public.admins') == 0 and count('auth.users') == 3 and count('public.profiles') == 3, r.stderr)
    check('S6 the waitlist is not tied to accounts, so it is untouched', count() == n_wl)
    check('S6 and neither is the feedback', count('public.feedback') == n_fb)

    # ---------- the older tables are still closed ----------
    check('S7 a student still sees only their own profile', one('select count(*) from public.profiles', **auth_stu) == '1')
    check('S7 a visitor still sees no profiles and no saved items', one('select count(*) from public.profiles', **anon) == '0' and one('select count(*) from public.activity', **anon) == '0')

    # ---------- the rights on everything the file adds ----------
    q = """select p.proname || ':' || string_agg(distinct a.grantee::regrole::text, ',' order by a.grantee::regrole::text)
           from pg_proc p join pg_namespace n on n.oid = p.pronamespace
           cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
           where n.nspname = 'public' and p.proname in ('join_waitlist', 'is_admin', 'admin_overview') and a.privilege_type = 'EXECUTE'
           group by p.proname order by 1"""
    got = one(q)
    check('S8 who may run each function: join_waitlist visitors and signed-in people, the other two signed-in people only, never "public"',
          got.splitlines() == ['admin_overview:authenticated,postgres,service_role', 'is_admin:authenticated,postgres,service_role', 'join_waitlist:anon,authenticated,postgres,service_role'], got)
    check('S8 both new tables have row-level security turned on', one("select count(*) from pg_class where relname in ('waitlist', 'admins') and relrowsecurity") == '2')
    check('S8 all three functions run with the owner\'s rights and an empty search path', one("select count(*) from pg_proc where proname in ('join_waitlist', 'is_admin', 'admin_overview') and prosecdef and proconfig @> array['search_path=\"\"']") == '3')
    check('S8 the website roles have no rights at all on the two new tables', one("select count(*) from information_schema.role_table_grants where table_schema = 'public' and table_name in ('waitlist', 'admins') and grantee in ('anon', 'authenticated')") == '0')
finally:
    sh(AS + [BIN + '/pg_ctl', '-D', DATA + '/d', '-m', 'immediate', '-w', 'stop'])
    shutil.rmtree(DATA, ignore_errors=True)

bad = [r for r in results if not r[1]]
print('\n==== %d checks, %d failed' % (len(results), len(bad)))
for r in bad:
    print('FAILED:', r[0], '|', str(r[2])[:300])
sys.exit(1 if bad else 0)
