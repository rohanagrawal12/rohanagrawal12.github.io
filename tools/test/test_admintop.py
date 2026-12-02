import datetime, json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE, KEY

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8787
URL = f'http://127.0.0.1:{PORT}/index.html'
HTML = open(REPO + '/index.html', encoding='utf-8').read()
srv = subprocess.Popen(['python3', '-I', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=REPO, stdout=DEVNULL, stderr=DEVNULL)
time.sleep(1.0)

results = []; all_errs = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(detail)[:300]) if (detail != '' and not ok) else ''), flush=True)

PW = 'secret1'
DIALOGS = []; ACCEPT = [True]
D = {'width': 1440, 'height': 900}
P = {'width': 390, 'height': 844}

# ============================================================================================================
# test_admintop.py: on the Admin page, tapping an email in the Accounts list shows that person's top matches.
# The page asks the database (admin_user_answers, from supabase/admin_matches.sql) for ONE person's quiz answers, works the
# matches out with its own matching, shows only the matches and keeps nothing of the answers.
# ============================================================================================================
BOSS = 'boss@example.com'
ALICE, BEN, CARA, DANA, ELI = 'alice@example.com', 'ben@example.com', 'cara@example.com', 'dana@example.com', 'eli@example.com'
MARK = 'ZEBRA-PRIVATE-7731'   # a made-up answer that must never show up anywhere on the Admin page or in the browser's storage
ANS_BOSS = {'grade': '12th grade', 'school': 'The Village School', 'zip': '77095', 'learn': 'photography and film editing', 'want': ['Start something new'], 'why': ['Making things'], 'time': '1-2 hours'}
ANS_A = {'grade': '10th grade', 'school': 'The Village School', 'zip': '77095', 'learn': 'biology and chemistry', 'want': ['Join a club'], 'why': ['Trying new things'], 'time': '3-5 hours', 'zz_marker': MARK}
ANS_B = {'grade': '11th grade', 'school': 'East High School', 'schoolId': '080336001234', 'schoolPlace': 'Denver, CO', 'zip': '80202', 'learn': 'robotics and coding', 'want': ['Join a club', 'Compete'], 'why': ['Trying new things'], 'time': '3-5 hours', 'zz_marker': MARK}
ANS_D = {'grade': 'College sophomore', 'school': 'University of Texas at Austin', 'schoolId': 'c1234', 'schoolPlace': 'Austin, TX', 'zip': '78712', 'learn': 'environmental science and research', 'want': ['Volunteer'], 'why': ['Helping others'], 'time': '1-2 hours', 'zz_marker': MARK}
ANS_E = {'grade': '9th grade', 'school': 'Bellaire High School', 'schoolId': '480000000001', 'schoolPlace': 'Bellaire, TX', 'zip': '77401', 'learn': 'music and theater', 'want': ['Perform'], 'why': ['Meeting people'], 'time': '3-5 hours', 'zz_marker': MARK}
APP = {'stage': 'app', 'tab': 'Admin', 'seen': True, 'done': True, 'theme': 'light', 'ans': ANS_BOSS}
STUDENTS = {ALICE: ANS_A, BEN: ANS_B, DANA: ANS_D, ELI: ANS_E}
TITLES = ['At your school', 'Clubs to look for', 'Near you', 'Groups with branches near you', 'Online and national']

def newpage(b, vp, fake, state=None, sb=None, users=None, visit=True, scheme='light', dsf=1):
    # keep the first-login tour out of the way here (it is covered by test_tour.py): accounts count as having seen it
    if state is not None:
        state = dict(state); state.setdefault('toured', True)
    if users is not None:
        users = {k: dict(v, toured=v.get('toured', True)) for k, v in users.items()}
    mob = vp['width'] < 500
    ctx = b.new_context(viewport=vp, device_scale_factor=dsf, is_mobile=mob, has_touch=mob, color_scheme=scheme)
    js = "try{if(!sessionStorage.getItem('__seed')){sessionStorage.setItem('__seed','1');"
    if state is not None: js += "localStorage.setItem('bl.state',%s);" % json.dumps(json.dumps(state))
    if sb is not None: js += "localStorage.setItem('bl.sb',%s);" % json.dumps(json.dumps(sb))
    if users is not None: js += "localStorage.setItem('bl.users',%s);" % json.dumps(json.dumps(users))
    if visit: js += "sessionStorage.setItem('bl.visit','1');"
    ctx.add_init_script(js + "}}catch(e){}")
    ctx.route(SBRE, fake.handler)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    pg.on('dialog', lambda d: (DIALOGS.append(d.message), d.accept() if ACCEPT[0] else d.dismiss()))
    all_errs.append(errs)
    pg.goto(URL); pg.wait_for_timeout(500)
    return ctx, pg, errs

w = lambda pg, ms=250: pg.wait_for_timeout(ms)
def store(pg):
    return pg.evaluate("Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))")
def logged_in_page(b, vp, fake, email, state=None, adm=None, **kw):
    if email not in fake.users:
        fake.add_user(email, PW, {'name': email.split('@')[0].title(), 'role': 'Student', 'provider': False, 'org': ''})
    uid = fake.users[email]['id']
    sess = fake.session(uid, None)
    seed = fake.sb_seed(sess)
    if adm is not None: seed['adm'] = adm   # what an earlier visit remembered about this person being an admin
    st = dict(state if state is not None else APP, me=email)
    u = {email: {'name': fake.profiles[uid]['name'], 'email': email, 'role': 'Student', 'provider': False, 'org': '', 'friends': [], 'sb': 1}}
    ctx, pg, errs = newpage(b, vp, fake, state=st, sb=seed, users=u, **kw)
    return ctx, pg, errs, uid, sess
def wait_ok(pg, js, ms=8000):
    try:
        pg.wait_for_function(js, timeout=ms); return True
    except Exception:
        return False

ADMOK = "!!document.querySelector('#main .ad-stats')"
ACCS = "document.querySelectorAll('#adm_a_list .ad-a').length>0"
SW = "({sw:document.documentElement.scrollWidth,iw:innerWidth})"
TOPJS = "(()=>{const b=document.getElementById('adm_a_top');return b?b.innerText.replace(/\\s+/g,' ').trim():null})()"
READY = "(()=>{const b=document.getElementById('adm_a_top');return !!b&&b.innerText.trim()!==''&&!b.innerText.includes('Loading')})()"

def world(filler=0):
    f = Fake(); f.sql = True; f.am_sql = True; f.fb_sql = True
    bid = f.add_user(BOSS, PW, {'name': 'Boss Person', 'role': 'Teacher', 'provider': False, 'org': ''}); f.make_admin(BOSS)
    f.profiles[bid]['quiz_answers'] = json.loads(json.dumps(ANS_BOSS))   # the admin has taken the quiz too, with answers that no student shares
    for i in range(filler):
        f.add_user(f'filler{i:02d}@example.com', PW, {'name': f'Filler {i:02d}', 'role': 'Student', 'provider': False, 'org': ''})
    for em, an in STUDENTS.items():
        uid = f.add_user(em, PW, {'name': em.split('@')[0].title() + ' Student', 'role': 'Student', 'provider': False, 'org': ''})
        f.profiles[uid]['quiz_answers'] = json.loads(json.dumps(an))
    f.add_user(CARA, PW, {'name': 'Cara NoQuiz', 'role': 'Student', 'provider': False, 'org': ''})   # never took the quiz: quiz_answers stays empty
    return f
def admin_page(b, vp, f, scheme='light', dsf=1, state=None):
    ctx, pg, errs, uid, sess = logged_in_page(b, vp, f, BOSS, state=state or APP, adm=True, scheme=scheme, dsf=dsf)
    wait_ok(pg, ADMOK); wait_ok(pg, ACCS)
    w(pg, 300)
    return ctx, pg, errs
def tap(pg, email, wait=True):
    pg.locator(f'#adm_a_list .ad-e[data-v="{email}"]').click()
    if wait: wait_ok(pg, READY)
    w(pg, 150)
def box(pg):
    """What the box shows: the email, then each group title with its rows (name, kind, match level)."""
    return pg.evaluate("""(()=>{const m=document.querySelector('#adm_a_top .ad-m');if(!m)return null;
      const groups=[];let cur=null;
      for(const e of m.children){
        if(e.className==='ad-mh')continue;
        if(e.classList.contains('ad-mt')){cur={t:e.textContent,rows:[],empty:false};groups.push(cur)}
        else if(e.classList.contains('ad-r')&&cur){const sp=e.querySelector('span');const kind=sp.querySelector('.meta');cur.rows.push({n:sp.firstChild.textContent,k:kind?kind.textContent.replace(/^ · /,''):'',s:e.querySelector('b').textContent})}
        else if(e.classList.contains('empty')&&cur)cur.empty=true;
      }
      return {email:m.querySelector('.ad-mh .em').textContent,label:m.querySelector('.ad-mh .ad-mt').textContent,groups,aria:m.getAttribute('aria-label'),role:m.getAttribute('role'),close:m.querySelectorAll('[data-act=admtopx]').length}})()""")
def home_top(b, f, email, ans):
    """The student's own Home page: 'Your top matches' as that student sees it (title, then name, kind and match level for each row)."""
    ctx, pg, errs, uid, sess = logged_in_page(b, D, f, email, state=dict(APP, tab='Home', ans=ans))
    wait_ok(pg, "document.querySelectorAll('#main .hs .hr').length>0"); w(pg, 400)
    got = pg.evaluate("""[...document.querySelectorAll('#main .hs')].map(s=>({t:(s.querySelector('h3')||{}).textContent,
      rows:[...s.querySelectorAll('.hr')].map(r=>({n:r.querySelector('.hl').textContent,k:r.querySelector('.hn > .meta:not(.hw)').textContent.split(' · ')[0],s:(r.querySelector('.hm')||{}).textContent||''})),
      empty:!!s.querySelector('.empty')}))""")
    got = [g for g in got if g['t'] in TITLES]
    done = pg.evaluate("S.done")
    ctx.close()
    return got, done, errs
def own(pg):
    """The admin's own matching state, to see that it is put back."""
    return pg.evaluate("(()=>{const top=results().slice(0,14).map(r=>r.o.id+':'+r.score);return JSON.stringify({ans:S.ans,ck:ck,top})})()")

try:
  with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- T1: before anything is tapped ----------
    f = world()
    ctx, pg, errs = admin_page(b, D, f)
    n_acc = pg.locator('#adm_a_list .ad-a').count()
    check('T1 the Accounts list has every account (boss, four students, one with no quiz)', n_acc == 6, n_acc)
    info = pg.evaluate("[...document.querySelectorAll('#adm_a_list .ad-a')].map(a=>({btns:a.querySelectorAll('.ad-e').length,e:a.querySelector('.ad-e').textContent,v:a.querySelector('.ad-e').dataset.v,act:a.querySelector('.ad-e').dataset.act,ex:a.querySelector('.ad-e').getAttribute('aria-expanded'),ctl:a.querySelector('.ad-e').getAttribute('aria-controls'),tag:a.querySelector('.ad-e').tagName,type:a.querySelector('.ad-e').parentElement.className}))")
    check('T1 each email is its own button (the only button in its row)', all(i['btns'] == 1 and i['tag'] == 'BUTTON' and i['e'] == i['v'] and i['act'] == 'admtop' for i in info), info)
    check('T1 every email starts closed and points at the box', all(i['ex'] == 'false' and i['ctl'] == 'adm_a_top' for i in info))
    check('T1 the button text is the whole email and nothing else', sorted(i['e'] for i in info) == sorted([BOSS, ALICE, BEN, CARA, DANA, ELI]), [i['e'] for i in info])
    check('T1 the box is there, empty and announced politely', pg.evaluate(TOPJS) == '' and pg.evaluate("document.getElementById('adm_a_top').getAttribute('aria-live')") == 'polite')
    check('T1 the box sits between the "N of M" line and the scrolling list', pg.evaluate("(()=>{const n=document.getElementById('adm_a_n'),t=document.getElementById('adm_a_top'),l=document.getElementById('adm_a_list');return n.nextElementSibling===t&&t.nextElementSibling===l})()"))
    check('T1 nothing has been asked yet', len(f.calls('POST', '/rpc/admin_user_answers')) == 0)
    foot = pg.evaluate("document.querySelector('#main').innerText")
    check('T1 the footer says how to open one and still says answers are not shown', 'Tap an email to see that person’s top matches.' in foot and 'Nobody’s quiz answers or saved items are shown.' in foot)
    check('T1 no errors', errs == [], errs)
    ctx.close()

    # ---------- T2: the box shows what the student sees on their own Home ----------
    f = world()
    ctx, pg, errs = admin_page(b, D, f)
    before = own(pg)
    store_before = store(pg)
    seen = {}; n0 = len(f.log)
    for em, an in STUDENTS.items():
        tap(pg, em)
        seen[em] = box(pg)
    taplog = f.log[n0:]
    check('T2 a tap opens the box with that email, a label and a Close button', all(seen[e] and seen[e]['email'] == e and seen[e]['label'] == 'Top matches' and seen[e]['close'] == 1 for e in STUDENTS), {e: (seen[e] or {}).get('email') for e in STUDENTS})
    check('T2 the box is a labelled region', all(seen[e]['role'] == 'region' and seen[e]['aria'] == 'Top matches for ' + e for e in STUDENTS))
    check('T2 three groups in every box', all(len(seen[e]['groups']) == 3 for e in STUDENTS), {e: [g['t'] for g in seen[e]['groups']] for e in STUDENTS})
    check('T2 a student at The Village School gets "At your school", "Near you" and "Online and national"', [g['t'] for g in seen[ALICE]['groups']] == ['At your school', 'Near you', 'Online and national'], [g['t'] for g in seen[ALICE]['groups']])
    check('T2 a student at another school gets the national titles', [g['t'] for g in seen[BEN]['groups']] == ['Clubs to look for', 'Groups with branches near you', 'Online and national'], [g['t'] for g in seen[BEN]['groups']])
    check('T2 a Houston student at another school gets "Clubs to look for" and "Near you"', [g['t'] for g in seen[ELI]['groups']] == ['Clubs to look for', 'Near you', 'Online and national'], [g['t'] for g in seen[ELI]['groups']])
    check('T2 a college student gets a box too', [g['t'] for g in seen[DANA]['groups']][2] == 'Online and national' and len(seen[DANA]['groups']) == 3, [g['t'] for g in seen[DANA]['groups']])
    for em, an in STUDENTS.items():
        theirs, done, e2 = home_top(b, f, em, an)
        mine = [{'t': g['t'], 'rows': [{'n': r['n'], 'k': r['k'], 's': r['s']} for r in g['rows']], 'empty': g['empty']} for g in seen[em]['groups']]
        theirs2 = [{'t': g['t'], 'rows': g['rows'], 'empty': g['empty']} for g in theirs]
        check(f'T2 {em.split("@")[0]}: the same groups, in the same order, with the same names, kinds and match levels as their own Home', mine == theirs2, (mine, theirs2))
        check(f'T2 {em.split("@")[0]}: their own Home had finished the quiz and loaded without errors', done is True and e2 == [], (done, e2))
    rows_all = [r for e in STUDENTS for g in seen[e]['groups'] for r in g['rows']]
    check('T2 never more than three rows in a group, and every match level is a whole number from 1 to 10', all(len(g['rows']) <= 3 for e in STUDENTS for g in seen[e]['groups']) and all(re.fullmatch(r'(10|[1-9])/10', r['s']) for r in rows_all), [r['s'] for r in rows_all][:12])
    check('T2 groups are ranked: match levels never go up within a group', all([int(r['s'].split('/')[0]) for r in g['rows']] == sorted([int(r['s'].split('/')[0]) for r in g['rows']], reverse=True) for e in STUDENTS for g in seen[e]['groups']))
    flyers = pg.evaluate("DATA.flyers.map(f=>f.name)")
    check('T2 no newsletter flyers in the box (they are not part of Your top matches)', all(r['n'] not in flyers for r in rows_all) and len(flyers) > 0, flyers)
    check('T2 the school group of a Village student is made of Village clubs, a student elsewhere gets national chapters (names differ)', {r['n'] for r in seen[ALICE]['groups'][0]['rows']}.isdisjoint({r['n'] for r in seen[BEN]['groups'][0]['rows']}))
    check('T2 different students get different boxes', json.dumps(seen[ALICE]['groups']) != json.dumps(seen[ELI]['groups']) and json.dumps(seen[BEN]['groups']) != json.dumps(seen[DANA]['groups']))
    check('T2 each tap asked once, for one email, and the box now shows the last one', len(f.calls('POST', '/rpc/admin_user_answers')) == 4 and seen[ELI]['email'] == ELI)
    check('T2 no errors', errs == [], errs)

    # ---------- T3: what the page asked, and what it keeps ----------
    calls = f.calls('POST', '/rpc/admin_user_answers')
    check('T3 the body holds one email and nothing else', all(list(c['body'].keys()) == ['p_email'] for c in calls) and [c['body']['p_email'] for c in calls] == list(STUDENTS), [c['body'] for c in calls])
    boss_tok = [t for t, (uid, exp) in f.access.items() if uid == f.users[BOSS]['id']]
    check('T3 each call carries the boss’s own login as the Bearer, and the publishable key only in apikey', all(c['auth'] and c['auth'].startswith('Bearer ') and c['auth'][7:] in boss_tok for c in calls) and f.violations == [], (f.violations, [c['auth'] for c in calls]))
    check('T3 the taps sent nothing else: no write to profiles, activity or anything, only the four lookups', len(taplog) == 4 and all(c['m'] == 'POST' and c['path'].endswith('/rpc/admin_user_answers') for c in taplog), [(c['m'], c['path']) for c in taplog])
    check('T3 the admin’s own answers are back where they were (answers, saved results and ranking)', own(pg) == before, (before[:200], own(pg)[:200]))
    check('T3 the admin’s own saved state on the device did not change', store(pg).get('bl.state') == store_before.get('bl.state') and json.loads(store(pg)['bl.state'])['ans'] == ANS_BOSS)
    st = store(pg)
    check('T3 nothing of the students’ answers is anywhere in the browser’s storage', all(MARK not in v and 'biology' not in v and 'robotics' not in v for v in st.values()), [k for k, v in st.items() if MARK in v])
    page_text = pg.evaluate("document.querySelector('#main').outerHTML")
    check('T3 nothing of their answers is on the page either (a marker in every answer, and the words they typed)', MARK not in page_text and 'environmental science and research' not in page_text and 'music and theater' not in page_text)
    check('T3 only the matches are kept in memory: no answers in the open box’s state', MARK not in pg.evaluate("JSON.stringify(ADMU)") and pg.evaluate("Object.keys(ADMU).sort().join()") in ('e,s,top',), pg.evaluate("Object.keys(ADMU).join()"))
    check('T3 the rest of the Admin page is still there', pg.locator('#main .ad-stats').count() == 1 and pg.locator('#adm_a_list .ad-a').count() == 6)
    ctx.close()

    # ---------- T4: closing, switching, Refresh, search ----------
    f = world()
    ctx, pg, errs = admin_page(b, D, f)
    tap(pg, ALICE)
    marked = pg.evaluate("[...document.querySelectorAll('#adm_a_list .ad-a')].map(a=>[a.querySelector('.ad-e').dataset.v,a.classList.contains('on'),a.querySelector('.ad-e').getAttribute('aria-expanded')]).filter(x=>x[1]||x[2]==='true')")
    check('T4 the opened email is marked: aria-expanded, a heavier left edge, and the others are not', marked == [[ALICE, True, 'true']], marked)
    tap(pg, BEN)
    check('T4 tapping another email swaps the box and the mark', box(pg)['email'] == BEN and pg.evaluate("[...document.querySelectorAll('#adm_a_list .ad-a.on')].length") == 1 and pg.evaluate("document.querySelector('#adm_a_list .ad-a.on .ad-e').dataset.v") == BEN)
    check('T4 the first one stopped being marked', pg.locator(f'#adm_a_list .ad-e[data-v="{ALICE}"]').get_attribute('aria-expanded') == 'false')
    tap(pg, BEN, wait=False); w(pg, 200)
    check('T4 tapping the same email again closes the box (and the box is empty)', pg.evaluate(TOPJS) == '' and box(pg) is None and pg.evaluate("ADMU") is None)
    check('T4 closing asked nothing new', len(f.calls('POST', '/rpc/admin_user_answers')) == 2)
    check('T4 the keyboard focus is back on that email', pg.evaluate("document.activeElement&&document.activeElement.dataset&&document.activeElement.dataset.v") == BEN)
    check('T4 and no email is marked any more', pg.evaluate("document.querySelectorAll('#adm_a_list .ad-a.on').length") == 0 and pg.evaluate("[...document.querySelectorAll('#adm_a_list .ad-e')].every(x=>x.getAttribute('aria-expanded')==='false')"))
    tap(pg, ALICE)
    pg.click('#adm_a_top [data-act="admtopx"]'); w(pg, 200)
    check('T4 the Close button closes it and puts the focus back on the email', box(pg) is None and pg.evaluate("document.activeElement.dataset.v") == ALICE)
    tap(pg, ALICE)
    pg.click('[data-act="admload"]'); w(pg, 600); wait_ok(pg, ACCS)
    check('T4 Refresh keeps the box open on the same person', box(pg) is not None and box(pg)['email'] == ALICE and pg.locator(f'#adm_a_list .ad-a.on .ad-e[data-v="{ALICE}"]').count() == 1)
    pg.fill('#adm_q_a', 'ben'); w(pg, 300)
    shown = pg.evaluate("[...document.querySelectorAll('#adm_a_list .ad-e')].map(x=>x.dataset.v)")
    check('T4 searching the list does not close the box (the opened person can be filtered out of the list)', shown == [BEN] and box(pg) is not None and box(pg)['email'] == ALICE, (shown, box(pg) and box(pg)['email']))
    check('T4 the cursor stays in the search box while typing', pg.evaluate("document.activeElement&&document.activeElement.id") == 'adm_q_a')
    tap(pg, BEN)
    check('T4 a person found by the search can be opened from the filtered list', box(pg)['email'] == BEN)
    pg.fill('#adm_q_a', ''); w(pg, 300)
    pg.focus(f'#adm_a_list .ad-e[data-v="{ELI}"]'); pg.keyboard.press('Enter'); wait_ok(pg, READY); w(pg, 150)
    check('T4 the keyboard opens one too: Tab to the email and press Enter', box(pg) is not None and box(pg)['email'] == ELI)
    check('T4 no errors', errs == [], errs)
    ctx.close()

    # a long list that has been scrolled: opening one must not redraw it or move it
    f = world(filler=25)
    ctx, pg, errs = admin_page(b, D, f)
    pg.evaluate("document.getElementById('adm_a_list').scrollTop=420"); w(pg, 200)
    top0 = pg.evaluate("document.getElementById('adm_a_list').scrollTop")
    idx = pg.evaluate("""(()=>{const l=document.getElementById('adm_a_list').getBoundingClientRect();const es=[...document.querySelectorAll('#adm_a_list .ad-e')];
       return es.findIndex(x=>{const r=x.getBoundingClientRect();return r.top>l.top+20&&r.bottom<l.bottom-20})})()""")
    want = pg.evaluate("document.querySelectorAll('#adm_a_list .ad-e')[%d].dataset.v" % idx)
    pg.evaluate("document.querySelectorAll('#adm_a_list .ad-e')[%d].click()" % idx); wait_ok(pg, READY); w(pg, 200)
    check('T4 the Accounts list has a scroll position to keep here (more than a screenful of people)', top0 > 100 and idx >= 0, (top0, idx))
    check('T4 opening a person from the middle of a long list does not move the list', abs(pg.evaluate("document.getElementById('adm_a_list').scrollTop") - top0) <= 1, (top0, pg.evaluate("document.getElementById('adm_a_list').scrollTop")))
    check('T4 the list was not redrawn: the same button is still there and is the open one', pg.evaluate("document.querySelector('#adm_a_list .ad-a.on .ad-e').dataset.v") == want and box(pg)['email'] == want)
    ctx.close()

    # ---------- T5: answers that arrive late ----------
    f = world()
    ctx, pg, errs = admin_page(b, D, f)
    pg.evaluate("""(()=>{window.__orig=sbReq;window.__held=[];
      window.sbReq=(p,o)=>{if(p.includes('admin_user_answers')&&o&&o.body&&o.body.p_email==='%s'){return new Promise(res=>{window.__held.push(()=>res(window.__orig(p,o)))})}return window.__orig(p,o)}})()""" % ALICE)
    tap(pg, ALICE, wait=False); w(pg, 200)
    check('T5 while it waits the box says Loading… (announced as a status)', pg.evaluate(TOPJS).endswith('Loading…') and pg.locator('#adm_a_top [role=status]').count() == 1 and pg.evaluate("ADMU.s") == 'load', pg.evaluate(TOPJS))
    tap(pg, BEN)
    check('T5 tapping another person meanwhile shows that person right away', box(pg)['email'] == BEN)
    pg.evaluate("window.__held.forEach(x=>x())"); w(pg, 500)
    check('T5 the slow answer that arrives later for the first person is ignored', box(pg)['email'] == BEN and pg.evaluate("ADMU.e") == BEN and pg.locator(f'#adm_a_list .ad-e[data-v="{ALICE}"]').get_attribute('aria-expanded') == 'false')
    pg.evaluate("window.__held=[]")
    tap(pg, ALICE, wait=False); w(pg, 150)
    pg.click('#adm_a_top [data-act="admtopx"]'); w(pg, 150)
    pg.evaluate("window.__held.forEach(x=>x())"); w(pg, 500)
    check('T5 an answer that arrives after Close does not open the box again', box(pg) is None and pg.evaluate("ADMU") is None)
    pg.evaluate("window.__held=[]")
    tap(pg, ALICE, wait=False); w(pg, 150)
    tap(pg, ALICE, wait=False); w(pg, 150)
    check('T5 tapping the same email while it loads closes it', pg.evaluate("ADMU") is None)
    pg.evaluate("window.__held.forEach(x=>x())"); w(pg, 400)
    check('T5 and its late answer is ignored too', pg.evaluate("ADMU") is None and box(pg) is None)
    pg.evaluate("window.sbReq=window.__orig;0")
    check('T5 no errors', errs == [], errs)
    ctx.close()

    # ---------- T6: every way it can fail, said in plain words ----------
    f = world()
    ctx, pg, errs = admin_page(b, D, f)
    f.am_sql = False
    tap(pg, ALICE)
    t = pg.evaluate(TOPJS)
    check('T6 admin_matches.sql not run: says so, with the file name and what to do', 'Top matches aren’t turned on yet. Run supabase/admin_matches.sql in the Supabase SQL Editor, then tap the email again.' in t, t)
    check('T6 the rest of the Admin page keeps working', pg.locator('#main .ad-stats').count() == 1 and pg.locator('#adm_a_list .ad-a').count() == 6)
    tap(pg, ALICE)
    check('T6 tapping the same email again after that tries again (a second call, then the same note)', len(f.calls('POST', '/rpc/admin_user_answers')) == 2 and 'aren’t turned on yet' in pg.evaluate(TOPJS))
    f.am_sql = True
    tap(pg, ALICE)
    check('T6 once the file is run, the same tap shows the matches', box(pg) is not None and len(box(pg)['groups']) == 3 and box(pg)['email'] == ALICE)
    f.am_fail = True
    tap(pg, BEN)
    check('T6 a server error: a short plain message in an alert, no matches', pg.locator('#adm_a_top .inf[role=alert]').inner_text() == 'Couldn’t load their matches. Please try again.' and box(pg)['groups'] == [], pg.evaluate(TOPJS))
    f.am_fail = False
    tap(pg, BEN)
    check('T6 tapping again after the error tries again and works', box(pg)['email'] == BEN and len(box(pg)['groups']) == 3)
    tap(pg, CARA)
    check('T6 a person who has not taken the quiz: says so, no groups', 'They haven’t taken the quiz yet, so there are no matches to show.' in pg.evaluate(TOPJS) and (box(pg) or {}).get('groups') == [], pg.evaluate(TOPJS))
    for label, val in (('an empty list', []), ('a text', 'junk'), ('a number', 7)):
        f.profiles[f.users[CARA]['id']]['quiz_answers'] = val
        tap(pg, BEN); tap(pg, CARA)
        check(f'T6 odd answers ({label}) are treated as "no quiz yet", with no errors', 'haven’t taken the quiz yet' in pg.evaluate(TOPJS))
    f.profiles[f.users[CARA]['id']]['quiz_answers'] = None
    f.users.pop(ELI)
    tap(pg, ELI)
    check('T6 an account that was removed meanwhile: "That account isn’t there any more."', 'That account isn’t there any more.' in pg.evaluate(TOPJS), pg.evaluate(TOPJS))
    pg.evaluate("window.__s=score;window.score=()=>{throw new Error('boom')};0")
    tap(pg, ALICE)
    check('T6 if the matching itself fails: "Couldn’t work out their matches." (an alert) and nothing breaks', pg.locator('#adm_a_top .inf[role=alert]').inner_text() == 'Couldn’t work out their matches.', pg.evaluate(TOPJS))
    pg.evaluate("window.score=window.__s;0")
    check('T6 and the admin’s own answers are back after that failure too', pg.evaluate("S.ans") == ANS_BOSS, pg.evaluate("S.ans"))
    tap(pg, ALICE)
    check('T6 after the matching works again the same tap shows the matches', box(pg) is not None and len(box(pg)['groups']) == 3)
    f.fail = 'net'
    tap(pg, BEN)
    check('T6 no internet: "Can’t reach the server. Check your internet and try again."', pg.locator('#adm_a_top .inf[role=alert]').inner_text() == 'Can’t reach the server. Check your internet and try again.', pg.evaluate(TOPJS))
    f.fail = None
    tap(pg, BEN)
    check('T6 and it works again when the connection is back', box(pg)['email'] == BEN and len(box(pg)['groups']) == 3)
    check('T6 no errors in the page', errs == [], errs)
    ctx.close()

    # a login that is no longer an admin: the database says no, and the page acts like the Refresh button does
    f = world()
    ctx, pg, errs = admin_page(b, D, f)
    f.admins.discard(f.users[BOSS]['id'])
    tap(pg, ALICE, wait=False); w(pg, 700)
    check('T6 if the database says "Admins only." the Admin page goes away (to Home) and the hint is forgotten', pg.evaluate("S.tab") == 'Home' and pg.evaluate("SBS.adm") is False and pg.locator('#hadm:visible').count() == 0 and pg.evaluate("ADMU") is None, (pg.evaluate("S.tab"), pg.evaluate("SBS.adm")))
    check('T6 and nothing of that person is left on the page', pg.locator('#adm_a_top').count() == 0 and 'alice@' not in pg.evaluate("document.body.innerText"))
    ctx.close()

    # logging out while an answer is on its way
    f = world()
    ctx, pg, errs = admin_page(b, D, f)
    pg.evaluate("""(()=>{window.__orig=sbReq;window.__held=[];window.sbReq=(p,o)=>{if(p.includes('admin_user_answers')){return new Promise(res=>{window.__held.push(()=>res(window.__orig(p,o)))})}return window.__orig(p,o)}})()""")
    tap(pg, ALICE, wait=False); w(pg, 200)
    pg.evaluate("window.sbReq=window.__orig; act('logout')"); w(pg, 900)
    check('T6 logging out clears the open box state', pg.evaluate("ADMU") is None)
    pg.evaluate("window.__held.forEach(x=>x())"); w(pg, 600)
    check('T6 an answer that arrives after logging out is ignored (still on the log in screens, nothing opened, no errors)', pg.evaluate("ADMU") is None and pg.evaluate("S.stage") == 'auth' and 'alice@' not in pg.evaluate("document.body.innerText") and errs == [], errs)
    ctx.close()

    # ---------- T7: odd emails cannot break the page ----------
    f = world()
    evil = 'o\'brien"<img src=x onerror=window.__xss=1>@school.edu'
    uid = f.add_user(evil, PW, {'name': '<b>Evil</b> Name', 'role': 'Student', 'provider': False, 'org': ''}); f.profiles[uid]['quiz_answers'] = dict(ANS_A)
    long_mail = 'a.very.long.email.address.for.checking.the.layout.of.the.box@some-long-school-district-name.example.org'
    uid = f.add_user(long_mail, PW, {'name': 'Long Mail', 'role': 'Student', 'provider': False, 'org': ''}); f.profiles[uid]['quiz_answers'] = dict(ANS_B)
    ctx, pg, errs = admin_page(b, D, f)
    pg.evaluate("window.__xss=0")
    pg.evaluate("[...document.querySelectorAll('#adm_a_list .ad-e')].find(x=>x.textContent.includes('brien')).click()"); wait_ok(pg, READY); w(pg, 200)
    check('T7 an email full of quotes and tags is shown as plain text and the right account opens', box(pg) is not None and box(pg)['email'] == evil and pg.evaluate("window.__xss") == 0 and pg.locator('#adm_a_top img').count() == 0, box(pg) and box(pg)['email'])
    check('T7 the request carried the exact email, so the right account was found', f.calls('POST', '/rpc/admin_user_answers')[-1]['body']['p_email'] == evil and len(box(pg)['groups']) == 3)
    check('T7 the label of the region is escaped too', pg.evaluate("document.querySelector('#adm_a_top .ad-m').getAttribute('aria-label')") == 'Top matches for ' + evil)
    check('T7 no script ran and no errors', errs == [], errs)
    ctx.close()

    # ---------- T8: the look, at five sizes in light and dark ----------
    f = world()
    uid = f.add_user(long_mail, PW, {'name': 'Long Mail', 'role': 'Student', 'provider': False, 'org': ''}); f.profiles[uid]['quiz_answers'] = dict(ANS_B)
    SIZES = [(320, 640), (390, 844), (768, 1024), (1024, 768), (1440, 900)]
    for scheme in ('light', 'dark'):
        for (vw, vh) in SIZES:
            vp = {'width': vw, 'height': vh}
            ctx, pg, errs = admin_page(b, vp, f, scheme=scheme, state=dict(APP, theme=scheme))
            tap(pg, long_mail)
            m = pg.evaluate("(()=>{const m=document.querySelector('#adm_a_top .ad-m');if(!m)return null;const r=m.getBoundingClientRect();return {l:r.left,r:r.right,h:r.height,iw:innerWidth}})()")
            sw = pg.evaluate(SW)
            ee = pg.evaluate("[...document.querySelectorAll('#adm_a_list .ad-e')].map(x=>x.getBoundingClientRect()).map(r=>({h:r.height,r:r.right}))")
            rows_ok = pg.evaluate("[...document.querySelectorAll('#adm_a_top .ad-r')].every(r=>{const b=r.getBoundingClientRect(),pr=document.querySelector('#adm_a_top .ad-m').getBoundingClientRect();return b.left>=pr.left-1&&b.right<=pr.right+1})")
            check(f'T8 {scheme} {vw}px: no sideways scroll, the box fits the screen, its rows stay inside it', sw['sw'] <= sw['iw'] and m and m['l'] >= 0 and m['r'] <= m['iw'] + 0.5 and rows_ok, (sw, m))
            check(f'T8 {scheme} {vw}px: every email is a comfortable tap target (30px or more tall) and fits across', all(x['h'] >= 28 and x['r'] <= vw + 0.5 for x in ee), ee[:3])
            check(f'T8 {scheme} {vw}px: the box is visible without scrolling the list (it is on screen after the tap)', pg.evaluate("(()=>{const r=document.querySelector('#adm_a_top .ad-m').getBoundingClientRect();return r.bottom>0&&r.top<innerHeight})()"))
            if (vw, scheme) in ((320, 'light'), (390, 'light'), (390, 'dark'), (1440, 'light'), (1024, 'dark')):
                pg.evaluate("document.getElementById('adm_a_top').scrollIntoView({block:'center'})"); w(pg, 200)
                pg.screenshot(path=f'{SP}/shots/admintop-{scheme}-{vw}.png')
            check(f'T8 {scheme} {vw}px: no errors', errs == [], errs)
            ctx.close()

    # ---------- T9: who can reach it ----------
    f = world()
    ctx, pg, errs, uid, sess = logged_in_page(b, D, f, ALICE, state=dict(APP, tab='Home', ans=ANS_A))
    wait_ok(pg, "document.querySelectorAll('#main .hs .hr').length>0"); w(pg, 400)
    pg.evaluate("go('School')"); w(pg, 200); pg.evaluate("go('Settings')"); w(pg, 200)
    check('T9 an ordinary student never calls it, and sees no Admin page or email buttons', len(f.calls('POST', '/rpc/admin_user_answers')) == 0 and pg.locator('.ad-e').count() == 0 and pg.locator('[data-tab="Admin"]:visible').count() == 0)
    r = pg.evaluate("""sbReq('/rest/v1/rpc/admin_user_answers',{method:'POST',body:{p_email:'%s'}}).then(r=>({s:r.status,c:r.j&&r.j.code,m:r.j&&r.j.message,leak:JSON.stringify(r.j||{}).includes('%s')}))""" % (BEN, MARK))
    check('T9 even if a student asks the database directly it says "Admins only." and gives nothing', r['s'] == 403 and r['c'] == '42501' and r['m'] == 'Admins only.' and r['leak'] is False, r)
    pg.evaluate("S.tab='Admin'"); pg.evaluate("render()"); w(pg, 300)
    check('T9 and a student who forces the Admin tab is sent back to Home', pg.evaluate("S.tab") == 'Home' and pg.locator('.ad-e').count() == 0)
    pg.evaluate("admTop('%s')" % BEN); w(pg, 400)
    check('T9 calling the tap function by hand as a student does nothing (no request, no box)', len(f.calls('POST', '/rpc/admin_user_answers')) == 1 and pg.evaluate("ADMU") is None, len(f.calls('POST', '/rpc/admin_user_answers')))
    ctx.close()
    # a guest and a device-only visitor never reach it
    f = world()
    ctx, pg, errs = newpage(b, D, f, state=dict(APP, tab='School', ans=ANS_A))
    w(pg, 400)
    pg.evaluate("admTop('%s')" % BEN); w(pg, 300)
    check('T9 a guest cannot open one either (no request at all)', len(f.calls('POST', '/rpc/admin_user_answers')) == 0)
    ctx.close()

    # ---------- T10: View as a student does not touch it ----------
    f = world()
    ctx, pg, errs = admin_page(b, D, f)
    tap(pg, ALICE)
    pg.click('[data-act="uvon"]'); w(pg, 500)
    check('T10 in the student view there are no email buttons and no box', pg.locator('.ad-e').count() == 0 and pg.locator('#adm_a_top').count() == 0)
    pg.evaluate("admTop('%s')" % BEN); w(pg, 300)
    check('T10 and tapping by hand there does nothing', len(f.calls('POST', '/rpc/admin_user_answers')) == 1)
    pg.click('[data-act="uvoff"]'); w(pg, 600); wait_ok(pg, ADMOK)
    check('T10 Back to admin: the Admin page is back and the admin’s own answers are too', pg.evaluate("S.tab") == 'Admin' and pg.evaluate("S.ans.learn") == ANS_BOSS['learn'], pg.evaluate("S.tab"))
    check('T10 no errors', errs == [], errs)
    ctx.close()

    b.close()
finally:
    srv.terminate()

bad = [r for r in results if not r[1]]
flat = [e for errs in all_errs for e in errs]
print(f'\n{len(results)} checks, {len(bad)} failed, {len(flat)} page errors')
for n, ok, d in bad:
    print('FAILED:', n, '|', str(d)[:300])
for e in flat[:10]:
    print('PAGE ERROR:', e[:300])
sys.exit(1 if bad or flat else 0)
