import datetime, json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE, KEY

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8782
URL = f'http://127.0.0.1:{PORT}/index.html'
LOCAL = f'http://127.0.0.1:{PORT}/local.html'
HTML = open(REPO + '/index.html', encoding='utf-8').read()
HTML_LOCAL = re.sub(r'const SB_URL="[^"]*"', 'const SB_URL=""', HTML, count=1)
assert HTML_LOCAL != HTML
srv = subprocess.Popen(['python3', '-I', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=REPO, stdout=DEVNULL, stderr=DEVNULL)
time.sleep(1.0)

results = []; all_errs = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(detail)[:300]) if (detail != '' and not ok) else ''), flush=True)

ANS = {'grade': '10th grade', 'school': 'The Village School', 'zip': '77095', 'learn': 'biology and chemistry', 'want': ['Join a club'], 'why': ['Trying new things'], 'time': '3-5 hours'}
APP = {'stage': 'app', 'tab': 'School', 'seen': True, 'done': True, 'theme': 'light', 'ans': ANS}
APP0 = {'stage': 'app', 'tab': 'School', 'seen': True, 'done': False, 'theme': 'light', 'ans': {}}
FILL = """(()=>{for(const q of PAGES[S.step].q){if(q.opt)continue;const o=q.o||[];S.ans[q.id]=q.k==='zip'?'77095':q.k==='school'?'The Village School':q.k==='text'?'I like robotics, biology and helping people':(q.k==='select'||q.k==='radio')?o[0]:q.k==='skills'?(S.ans.skills||{}):[o[0]]}})()"""
PW = 'secret1'
DIALOGS = []; ACCEPT = [True]
# the words on the four account-type cards on the sign-up form
ROLE_TXT = {'Student': 'I’m a student', 'Parent': 'parent or guardian', 'Teacher': 'I’m a teacher', 'Organizer': 'run a club'}

def newpage(b, vp, fake, state=None, sb=None, users=None, visit=True, scheme='light', dsf=1, url=URL, local=False):
    # keep the first-login tour out of the way here (it is covered by test_tour.py): guests and accounts count as having seen it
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
    if local:
        ctx.route('**/local.html', lambda route, request: route.fulfill(status=200, content_type='text/html', body=HTML_LOCAL))
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    pg.on('dialog', lambda d: (DIALOGS.append(d.message), d.accept() if ACCEPT[0] else d.dismiss()))
    all_errs.append(errs)
    pg.goto(LOCAL if local else URL); pg.wait_for_timeout(500)
    return ctx, pg, errs

w = lambda pg, ms=250: pg.wait_for_timeout(ms)
def tab(pg, name):
    pg.locator(f'button[data-tab="{name}"]:visible').first.click(); w(pg)
def store(pg):
    return pg.evaluate("Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))")
def sbs(pg):
    s = pg.evaluate("localStorage.getItem('bl.sb')"); return json.loads(s) if s else None
def lst(pg, k):
    return pg.evaluate("(k)=>JSON.parse(localStorage.getItem(k)||'null')", k)
def open_form(pg, which):
    """Open the log in or the create account form. A guest who has not taken the quiz can only be at the account step; a guest who has is in the app (Settings)."""
    if pg.evaluate("S.stage") == 'auth': pg.click(f'#full [data-act="{which}"]')
    else:
        tab(pg, 'Settings'); pg.click(f'#main [data-act="{which}"]')
    w(pg)
def fill_signup(pg, name, email, pw=PW, role=None, org=None):
    pg.fill('#a_name', name); pg.fill('#a_email', email); pg.fill('#a_pw', pw)
    if role: pg.locator('.role', has_text=ROLE_TXT[role]).click()
    if org is not None: pg.fill('#a_org', org)
def do_quiz(pg, ms=700):
    """From the required-quiz step: open the quiz, answer the four pages, wait for the app (Home)."""
    pg.click('#full [data-act="quiz"]'); w(pg, 200)
    for i in range(4):
        pg.evaluate(FILL); pg.click('[data-act="next"]'); w(pg, 150)
    pg.wait_for_function("S.stage==='app'", timeout=9000)
    pg.evaluate("if(TOUR!==null)tourEnd()")   # a guest's first visit to Home starts the tour: close it so it does not cover the page
    w(pg, ms)
def logged_in_page(b, vp, fake, email, state=None, ttl=None, saved=None, known=None, adm=None, **kw):
    if email not in fake.users:
        fake.add_user(email, PW, {'name': email.split('@')[0].title(), 'role': 'Student', 'provider': False, 'org': ''})
    uid = fake.users[email]['id']
    sess = fake.session(uid, ttl)
    seed = fake.sb_seed(sess)
    if known: seed['known'] = known
    if adm is not None: seed['adm'] = adm   # what an earlier visit remembered about this person being an admin
    st = dict(state if state is not None else APP0, me=email)
    if saved: st['saved'] = saved
    u = {email: {'name': fake.profiles[uid]['name'], 'email': email, 'role': 'Student', 'provider': False, 'org': '', 'friends': [], 'sb': 1}}
    ctx, pg, errs = newpage(b, vp, fake, state=st, sb=seed, users=u, **kw)
    return ctx, pg, errs, uid, sess

D = {'width': 1440, 'height': 900}
P = {'width': 390, 'height': 844}
# ============================================================================================================
# test_userview.py: the Admin page's "View as a student" button (user view).
# An admin sets their own answers and lists aside and sees the app the way a made-up student (Alex) does. Nothing is
# written, nothing is sent online, the actions that touch a real account are switched off, and a reload leaves it.
# ============================================================================================================
BOSS = 'boss@example.com'
OWN_ANS = dict(ANS, learn='ADMIN OWN ANSWER about gardening')
OWN_SAVED = {'school-005': True}
OWN = dict(APP, tab='Admin', ans=OWN_ANS, saved=OWN_SAVED)
H1 = lambda pg: pg.evaluate("(()=>{const e=document.querySelector('#main h1');return e?e.innerText:''})()")
ADMOK = "!!document.querySelector('#main .ad-stats')"
def wait_ok(pg, js, ms=8000):
    try:
        pg.wait_for_function(js, timeout=ms); return True
    except Exception:
        return False
def world():
    f = Fake(); f.sql = True
    f.add_user(BOSS, PW, {'name': 'Boss Person', 'role': 'Teacher', 'provider': False, 'org': ''}); f.make_admin(BOSS)
    f.add_waitlist('Lincoln High', 'principal@lincoln.edu', 'We run 40 clubs', minutes_ago=300)
    return f
def admin_page(b, vp, f, state=None, scheme='light', dsf=1):
    ctx, pg, errs, uid, sess = logged_in_page(b, vp, f, BOSS, state=state or OWN, adm=True, scheme=scheme, dsf=dsf)
    wait_ok(pg, ADMOK); w(pg, 300)
    return ctx, pg, errs
def own_state(pg):
    return pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('bl.state')||'{}');return{learn:(s.ans||{}).learn,saved:s.saved,done:s.done}})()")

try:
  with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- U1: the button, and who can use it ----------
    fake = world()
    ctx, pg, errs = admin_page(b, D, fake)
    check('U1 the Admin page has a View as a student button', pg.locator('#main [data-act="uvon"]').count() == 1 and pg.locator('#main [data-act="uvon"]').inner_text() == 'View as a student', pg.locator('#main .ad-top').inner_text())
    check('U1 no strip at the top before it is switched on', pg.evaluate("document.getElementById('uvb').hidden") is True and pg.evaluate("UV") is None and not pg.evaluate("document.body.classList.contains('uv')"))
    ctx.close()
    fake = Fake(); fake.sql = True
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, 'plain@example.com', state=dict(APP, tab='Home'))
    w(pg, 600)
    pg.evaluate("act('uvon')"); w(pg, 300)
    check('U1 a student who calls it anyway stays out of user view', pg.evaluate("UV") is None and pg.evaluate("document.getElementById('uvb').hidden") is True and pg.evaluate("S.ans.learn") == ANS['learn'])
    ctx.close()
    fake = Fake()
    ctx, pg, errs = newpage(b, D, fake, APP)
    pg.evaluate("act('uvon')"); w(pg, 300)
    check('U1 a guest who calls it anyway stays out of user view', pg.evaluate("UV") is None and pg.evaluate("document.getElementById('uvb').hidden") is True)
    ctx.close()

    # ---------- U2: switching it on ----------
    fake = world()
    ctx, pg, errs = admin_page(b, D, fake)
    n0 = len(fake.log)
    pg.click('#main [data-act="uvon"]'); w(pg, 500)
    check('U2 it opens Home', pg.evaluate("[S.stage,S.tab]") == ['app', 'Home'] and H1(pg) == 'Hi, Alex.', (pg.evaluate("[S.stage,S.tab]"), H1(pg)))
    check('U2 the strip at the top says User view and has a Back to admin button', pg.evaluate("document.getElementById('uvb').hidden") is False and 'User view' in pg.locator('#uvb').inner_text() and pg.locator('#uvb [data-act="uvoff"]').inner_text() == 'Back to admin', pg.locator('#uvb').inner_text())
    check('U2 the page is marked (body.uv)', pg.evaluate("document.body.classList.contains('uv')"))
    check('U2 there is no Admin button and no Sign up button in the top bar', not pg.locator('#hadm').is_visible() and not pg.locator('#hacct').is_visible())
    tiles = pg.evaluate("[...document.querySelectorAll('#main .ht')].map(x=>x.innerText.replace(/\\s+/g,' '))")
    check('U2 Home shows the made-up student: 3 saved, 1 doing, Messages and Friends', tiles[:2] == ['3 Saved', '1 I’m doing'] and len(tiles) == 4, tiles)
    check('U2 Home shows matches for them (At your school, Near you, Online and national)', pg.locator('#main .hs').count() >= 3 and pg.locator('#main .hr').count() >= 6, pg.locator('#main .hs').count())
    check('U2 the admin line and the Admin page link are not shown', 'admin' not in pg.locator('#main').inner_text().lower().replace('view as a student', ''), pg.locator('#main').inner_text()[:200])
    check('U2 switching it on sent nothing online', len(fake.log) == n0, fake.log[n0:])
    check('U2 the admin\'s own answers and saved items are still what is stored on the device', own_state(pg) == {'learn': OWN_ANS['learn'], 'saved': OWN_SAVED, 'done': True}, own_state(pg))
    check('U2 no page errors', errs == [], errs[:3])
    ctx.close()

    # ---------- U3: using the app in user view changes and sends nothing ----------
    fake = world()
    ctx, pg, errs = admin_page(b, D, fake)
    pg.click('#main [data-act="uvon"]'); w(pg, 400)
    n0 = len(fake.log)
    tab(pg, 'School'); w(pg, 200)
    first = pg.locator('#main .it2 [data-act="save"]').first
    first.click(); w(pg, 300)
    pg.locator('#main .it2 [data-act="explore"]').first.click(); w(pg, 200)
    tab(pg, 'Community'); tab(pg, 'Explore'); tab(pg, 'My Activities'); tab(pg, 'Home'); tab(pg, 'Settings')
    pg.evaluate("S.theme='dark';render()"); w(pg, 1600)
    check('U3 saving and browsing in user view sends nothing online (not even after the 600 ms save timer)', len(fake.log) == n0, fake.log[n0:])
    check('U3 the made-up student\'s change stays in memory: their saved list grew', len(pg.evaluate("Object.keys(S.saved).filter(k=>S.saved[k])")) >= 3)
    st = own_state(pg)
    check('U3 but what is stored on the device is still the admin\'s own answers and saved items', st['learn'] == OWN_ANS['learn'] and st['saved'] == OWN_SAVED, st)
    check('U3 and the online login is untouched: nothing of the made-up student is in the lists it remembers from the server, and no dirty flag', (sbs(pg) or {}).get('dirty') is False and sbs(pg)['known'] == {'saved': ['school-005'], 'doing': []}, sbs(pg))
    check('U3 no page errors', errs == [], errs[:3])
    ctx.close()

    # ---------- U4: switching it off ----------
    fake = world()
    ctx, pg, errs = admin_page(b, D, fake)
    pg.click('#main [data-act="uvon"]'); w(pg, 400)
    tab(pg, 'School'); pg.locator('#main .it2 [data-act="save"]').first.click(); w(pg, 300)
    pg.click('#uvb [data-act="uvoff"]'); w(pg, 600)
    check('U4 Back to admin opens the Admin page with its numbers', pg.evaluate("[S.stage,S.tab]") == ['app', 'Admin'] and wait_ok(pg, ADMOK), pg.evaluate("[S.stage,S.tab]"))
    check('U4 the strip is gone and the Admin button is back', pg.evaluate("document.getElementById('uvb').hidden") is True and not pg.evaluate("document.body.classList.contains('uv')") and pg.locator('#hadm').is_visible(), '')
    check('U4 the admin\'s own answers and saved items are back exactly', pg.evaluate("[S.ans.learn,S.saved,S.done]") == [OWN_ANS['learn'], OWN_SAVED, True], pg.evaluate("[S.ans.learn,S.saved,S.done]"))
    ALEX = {'school-001', 'school-002', 'community-001', 'explore-001'}
    check('U4 and nothing the made-up student did reached the account (only the admin\'s own saved item is there; nothing deleted, no tour or password call)', {r['opp_id'] for r in fake.activity} == {'school-005'} and not ({r['opp_id'] for r in fake.activity} & ALEX) and fake.calls('DELETE') == [] and fake.calls('PUT') == [], (fake.activity, [(c['m'], c['path']) for c in fake.log if c['m'] != 'GET'][:6]))
    pg.click('#main [data-act="uvon"]'); w(pg, 300)
    check('U4 it can be switched on again, and the student starts fresh (3 saved, not 4)', pg.evaluate("Object.keys(S.saved).filter(k=>S.saved[k]).length") == 3, pg.evaluate("S.saved"))
    ctx.close()

    # ---------- U5: what is switched off, and leaving by reloading ----------
    fake = world()
    ctx, pg, errs = admin_page(b, D, fake)
    pg.click('#main [data-act="uvon"]'); w(pg, 400)
    tab(pg, 'Settings'); w(pg, 200)
    n0 = len(fake.log); d0 = len(DIALOGS)
    txt = pg.locator('#main').inner_text()
    check('U5 Settings shows the made-up student, not the admin', 'Alex' in txt and BOSS not in txt and 'Boss Person' not in txt, txt[:300])
    for a_ in ['logout', 'del', 'chpw', 'clear', 'msgorg', 'send', 'dopost', 'login', 'signup', 'dologin', 'dosignup', 'waitlist', 'dowl', 'share', 'addfr']:
        pg.evaluate("(a)=>act(a)", a_); w(pg, 60)
        ok = pg.evaluate("UV") is not None and pg.evaluate("S.me") == BOSS and 'Not available here' in pg.locator('#uvb').inner_text() and pg.evaluate("S.stage") == 'app'
        if not ok: check('U5 %s is switched off in user view' % a_, False, (pg.evaluate("[S.stage,S.me]"), pg.locator('#uvb').inner_text())); break
    else:
        check('U5 logging out, deleting, changing the password, clearing data, messages, friends, posts, sign up, log in and the waitlist are all switched off', True)
    check('U5 each one only put a note in the strip: nothing was sent and no question was asked', len(fake.log) == n0 and len(DIALOGS) == d0, (fake.log[n0:], DIALOGS[d0:]))
    check('U5 the login on the device is untouched', sbs(pg) is not None and sbs(pg)['email'] == BOSS and pg.evaluate("localStorage.getItem('bl.users')") is not None and BOSS in pg.evaluate("localStorage.getItem('bl.users')"))
    pg.click('#main .btn >> text=Welcome') if False else None
    tab(pg, 'Home'); w(pg, 200)
    check('U5 the note goes away at the next click', 'Not available here' not in pg.locator('#uvb').inner_text(), pg.locator('#uvb').inner_text())
    pg.evaluate("S.tab='Admin';render()"); w(pg, 200)
    check('U5 the Admin tab cannot be opened from user view', pg.evaluate("S.tab") == 'Home' and H1(pg) == 'Hi, Alex.', (pg.evaluate("S.tab"), H1(pg)))
    # leaving by reloading
    pg.reload(); w(pg, 1500)
    check('U5 reloading leaves user view: no strip, the admin\'s own answers and saved items', pg.evaluate("UV") is None and pg.evaluate("document.getElementById('uvb').hidden") is True and pg.evaluate("[S.ans.learn,S.saved]") == [OWN_ANS['learn'], OWN_SAVED], pg.evaluate("[S.ans.learn,S.saved]"))
    check('U5 and the admin is still the admin (Admin button back)', wait_ok(pg, "!document.getElementById('hadm').hidden"), '')
    check('U5 no page errors', errs == [], errs[:3])
    ctx.close()

    # ---------- U6: the quiz and the tour inside user view ----------
    fake = world()
    ctx, pg, errs = admin_page(b, D, fake)
    pg.click('#main [data-act="uvon"]'); w(pg, 400)
    tab(pg, 'School'); n0 = len(fake.log)
    pg.locator('#main [data-act="quiz"]').first.click(); w(pg, 400)
    check('U6 Retake quiz opens the quiz and the strip stays on top', pg.evaluate("S.stage") == 'quiz' and pg.locator('#uvb').is_visible(), pg.evaluate("S.stage"))
    pg.click('#uvb [data-act="uvoff"]'); w(pg, 600)
    check('U6 Back to admin from inside the quiz goes to the Admin page with the admin\'s answers', pg.evaluate("[S.stage,S.tab,S.ans.learn]") == ['app', 'Admin', OWN_ANS['learn']], pg.evaluate("[S.stage,S.tab,S.ans.learn]"))
    pg.click('#main [data-act="uvon"]'); w(pg, 400)
    tab(pg, 'Settings')
    pg.evaluate("act('tour')"); w(pg, 600)
    check('U6 Settings > Show the tour plays the tour for the made-up student', pg.evaluate("TOUR") is not None and pg.locator('#tour').count() == 1, pg.evaluate("TOUR"))
    pg.evaluate("act('tourskip')"); w(pg, 500)
    check('U6 skipping the tour sends nothing online', len(fake.log) == n0 and fake.meta_puts == [], (fake.log[n0:], fake.meta_puts))
    check('U6 no page errors', errs == [], errs[:3])
    ctx.close()

    # ---------- U7: how the strip looks and sticks ----------
    SH = []
    for label, vp, scheme, dsf in [('320', {'width': 320, 'height': 700}, 'light', 2), ('390-dark', P, 'dark', 2), ('800', {'width': 800, 'height': 900}, 'light', 1), ('1440', D, 'light', 1), ('1440-dark', D, 'dark', 1)]:
        fake = world()
        ctx, pg, errs = admin_page(b, vp, fake, state=dict(OWN, theme='auto' if 'dark' in label else 'light'), scheme=scheme, dsf=dsf)
        pg.click('#main [data-act="uvon"]'); w(pg, 600)
        g = pg.evaluate("""(()=>{const u=document.getElementById('uvb').getBoundingClientRect(),b=document.querySelector('#uvb .btn').getBoundingClientRect(),h=document.querySelector('.hd').getBoundingClientRect();return{uw:u.width|0,uh:u.height|0,ut:u.top|0,br:b.right|0,bl:b.left|0,ht:h.top|0,vw:innerWidth,sw:document.documentElement.scrollWidth,txt:document.querySelector('#uvb .uvt').scrollWidth<=document.querySelector('#uvb .uvt').clientWidth+1}})()""")
        check('U7 %s: the strip is full width and 44 px tall, the button fits, and the header starts right under it' % label, g['uw'] == g['vw'] and g['uh'] == 44 and g['ut'] == 0 and g['br'] <= g['vw'] and g['ht'] == 44 and g['sw'] <= g['vw'], g)
        check('U7 %s: the words in the strip are not cut off' % label, g['txt'], g)
        pg.evaluate("window.scrollTo(0,600)"); w(pg, 200)
        g2 = pg.evaluate("(()=>{const u=document.getElementById('uvb').getBoundingClientRect(),h=document.querySelector('.hd').getBoundingClientRect();return{ut:u.top|0,ht:h.top|0,hb:h.bottom|0}})()")
        check('U7 %s: after scrolling, the strip stays at the very top and the header stays under it' % label, g2['ut'] == 0 and g2['ht'] == 44, g2)
        pg.evaluate("window.scrollTo(0,0)")
        pg.screenshot(path=f'{SP}/shots/uv-home-{label}.png')
        tab(pg, 'Settings'); pg.evaluate("act('logout')"); w(pg, 200)
        g3 = pg.evaluate("document.querySelector('#uvb .uvt').scrollWidth<=document.querySelector('#uvb .uvt').clientWidth+1")
        check('U7 %s: with the note "Not available here" the strip still fits (cut with … if very narrow, never wider than the screen)' % label, pg.evaluate("document.documentElement.scrollWidth") <= vp['width'], pg.evaluate("document.documentElement.scrollWidth"))
        pg.screenshot(path=f'{SP}/shots/uv-note-{label}.png')
        check('U7 %s: no page errors' % label, errs == [], errs[:3])
        ctx.close()
    b.close()
finally:
    srv.terminate()

bad = [r for r in results if not r[1]]
errs_flat = [e for lst_ in all_errs for e in lst_]
print('\n==== %d checks, %d failed, %d page errors' % (len(results), len(bad), len(errs_flat)))
for r in bad: print('FAILED:', r[0], '|', str(r[2])[:300])
for e in errs_flat[:10]: print('ERR:', e[:200])
