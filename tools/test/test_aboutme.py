import datetime, json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE, KEY

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8788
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
PW = 'secret1'
DIALOGS = []; ACCEPT = [True]

def newpage(b, vp, fake, state=None, sb=None, users=None, visit=True, scheme='light', dsf=1, url=URL, local=False, reduced=False):
    # keep the first-login tour out of the way here (it is covered by test_tour.py): guests and accounts count as having seen it
    if state is not None:
        state = dict(state); state.setdefault('toured', True)
    if users is not None:
        users = {k: dict(v, toured=v.get('toured', True)) for k, v in users.items()}
    mob = vp['width'] < 500
    ctx = b.new_context(viewport=vp, device_scale_factor=dsf, is_mobile=mob, has_touch=mob, color_scheme=scheme, reduced_motion='reduce' if reduced else 'no-preference')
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

D = {'width': 1440, 'height': 900}
P = {'width': 390, 'height': 844}
# ============================================================================================================
# test_aboutme.py: the About me page (asked for on 2026-12-02: "add an about me page to the website, somewhere").
# A full-screen page that looks like the welcome pages: who I am, the three values, what I want to build next, a Say hi band
# (Send feedback, online mode only), the sign-up block and the footer. It opens from the footer of the three welcome pages,
# from a link on the About us page and from Settings > More, and Back goes to the place it was opened from. It needs no
# account, it holds nothing but fixed text, and it says nothing about anyone but the owner.
# ============================================================================================================
BOSS = 'boss@example.com'
H1 = lambda pg: pg.evaluate("(()=>{const e=document.querySelector('h1');return e?e.innerText:''})()")
VIEW = lambda pg: pg.evaluate("[S.stage,S.slide,S.tab]")
TITLE = 'Hi, I’m Rohan.'
THANKS = "!!document.querySelector('#full h1')&&document.querySelector('#full h1').textContent==='Thank you.'"
ADMOK = "!!document.querySelector('#main .ad-stats')"
CAPS = "[...document.querySelectorAll('#full .cap')].map(e=>e.innerText.trim())"
# is there a pair of direct children of the element that overlap each other? (the first pair, or null)
OVERLAP = """(sel)=>{const els=[...document.querySelectorAll(sel+' > *')].map(e=>e.getBoundingClientRect()).filter(r=>r.width>0&&r.height>0);
 for(let i=0;i<els.length;i++)for(let j=i+1;j<els.length;j++){const a=els[i],c=els[j];if(a.left<c.right-0.5&&c.left<a.right-0.5&&a.top<c.bottom-0.5&&c.top<a.bottom-0.5)return [i,j]}return null}"""
def wait_ok(pg, js, ms=8000):
    try:
        pg.wait_for_function(js, timeout=ms); return True
    except Exception:
        return False
def gworld():
    f = Fake(); f.fb_sql = True
    return f
def world():
    f = Fake(); f.sql = True
    f.add_user(BOSS, PW, {'name': 'Boss Person', 'role': 'Teacher', 'provider': False, 'org': ''}); f.make_admin(BOSS)
    return f
def welcome_to(pg, k):
    for _ in range(k):
        pg.click('[data-act="snext"]'); w(pg, 450)
def fill_fb(pg, msg, mail=''):
    pg.fill('#f_msg', msg); pg.fill('#f_mail', mail)

try:
  with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- A1: the footer link and the story link, on each welcome page ----------
    for k in (0, 1, 2):
        fake = gworld()
        ctx, pg, errs = newpage(b, D, fake, state=None, visit=False); w(pg, 500)
        welcome_to(pg, k)
        check(f'A1 setup: welcome page {k + 1}', VIEW(pg)[:2] == ['intro', k], VIEW(pg))
        want = 2 if k == 1 else 1
        check(f'A1 welcome page {k + 1} has {want} About me link{"s (the story link and the footer)" if want == 2 else " (in the footer)"}', pg.locator('[data-act="aboutme"]').count() == want, pg.locator('[data-act="aboutme"]').count())
        order = pg.evaluate("[...document.querySelectorAll('.w-foot .w-fl button')].map(e=>e.innerText.trim())")
        check(f'A1 welcome page {k + 1}: the footer links read About me, then Send feedback, together in one group', order == ['About me', 'Send feedback'], order)
        d0 = pg.evaluate("hDepth")
        pg.click('.w-foot [data-act="aboutme"]'); w(pg, 500)
        check(f'A1 welcome page {k + 1}: the footer link opens the About me page', VIEW(pg)[0] == 'aboutme' and H1(pg) == TITLE, (VIEW(pg), H1(pg)))
        check(f'A1 welcome page {k + 1}: it is a new place in the browser history', pg.evaluate("hDepth") == d0 + 1, pg.evaluate("hDepth"))
        check(f'A1 welcome page {k + 1}: the page is not drawn inside the app (no header, no tab bar)', pg.evaluate("document.body.classList.contains('full')") and not pg.locator('header:visible').count() and pg.locator('#bn:visible').count() == 0)
        pg.click('#full .pill[data-act="abmback"]'); w(pg, 900)
        check(f'A1 welcome page {k + 1}: the Back button returns to the same welcome page', VIEW(pg)[:2] == ['intro', k], VIEW(pg))
        pg.click('.w-foot [data-act="aboutme"]'); w(pg, 500)
        pg.go_back(); w(pg, 800)
        check(f'A1 welcome page {k + 1}: the browser Back button also returns to it', VIEW(pg)[:2] == ['intro', k], VIEW(pg))
        pg.go_forward(); w(pg, 800)
        check(f'A1 welcome page {k + 1}: and Forward comes back to About me', VIEW(pg)[0] == 'aboutme' and H1(pg) == TITLE, VIEW(pg))
        if k == 1:
            pg.go_back(); w(pg, 800)
            lnk = pg.locator('.w-more[data-act="aboutme"]')
            check('A1 the About us page has a "More about me ›" link in the story, once', lnk.count() == 1 and lnk.inner_text().strip() == 'More about me ›', lnk.count())
            lnk.click(); w(pg, 500)
            check('A1 the story link opens the About me page', VIEW(pg)[0] == 'aboutme' and H1(pg) == TITLE, VIEW(pg))
            pg.click('#full .pill[data-act="abmback"]'); w(pg, 900)
            check('A1 and Back returns to the About us page', VIEW(pg)[:2] == ['intro', 1], VIEW(pg))
        check(f'A1 welcome page {k + 1}: no errors on the way', errs == [], errs)
        ctx.close()

    # ---------- A2: from Settings ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=dict(APP, tab='Settings')); w(pg, 600)
    names = pg.evaluate("[...[...document.querySelectorAll('#main .pnl')].find(p=>/More/.test(p.querySelector('h2').textContent)).querySelectorAll('button')].map(e=>e.innerText.trim())")
    check('A2 Settings > More has an About me button next to the buttons it already had', {'Friends', 'Messages', 'Welcome screens', 'Show the tour', 'About me', 'Send feedback', 'School waitlist'} <= set(names), names)
    pg.click('#main [data-act="aboutme"]'); w(pg, 500)
    check('A2 it opens the About me page', VIEW(pg)[0] == 'aboutme' and H1(pg) == TITLE, VIEW(pg))
    pg.click('#full .pill[data-act="abmback"]'); w(pg, 900)
    check('A2 Back returns to Settings', VIEW(pg)[0] == 'app' and VIEW(pg)[2] == 'Settings' and pg.locator('#main h1').inner_text() == 'Settings', VIEW(pg))
    pg.click('#main [data-act="aboutme"]'); w(pg, 500)
    pg.go_back(); w(pg, 800)
    check('A2 the browser Back button also returns to Settings', VIEW(pg)[0] == 'app' and VIEW(pg)[2] == 'Settings', VIEW(pg))
    check('A2 no errors on the way', errs == [], errs)
    ctx.close()
    # a signed-in student sees it too
    fake = gworld()
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, 'student@example.com', state=dict(APP, tab='Settings')); w(pg, 800)
    check('A2 a signed-in student has the About me button in Settings, too', pg.locator('#main [data-act="aboutme"]').count() == 1)
    w(pg, 1200); n0 = len(fake.log)
    pg.click('#main [data-act="aboutme"]'); w(pg, 900)
    check('A2 and it opens for them without sending anything to, or asking anything of, the account', VIEW(pg)[0] == 'aboutme' and len(fake.log) == n0 and not fake.violations, (VIEW(pg), fake.log[n0:], fake.violations))
    ctx.close()

    # ---------- A3: what the page says ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=None, visit=False); w(pg, 500)
    welcome_to(pg, 1)
    about_us = pg.evaluate("document.body.innerText")
    pg.click('.w-foot [data-act="aboutme"]'); w(pg, 500)
    txt = pg.evaluate("document.body.innerText")
    caps = pg.evaluate(CAPS)
    check('A3 the four labels, in order', caps == ['ABOUT ME', 'MY VALUES', 'WHAT’S NEXT', 'SAY HI'], caps)
    heads = pg.evaluate("[...document.querySelectorAll('#full h2')].map(e=>e.innerText.replace(/\\s+/g,' ').trim())")
    check('A3 the four headings', heads == ['Three things Bulletin is built around.', 'What I want to build next.', 'Found a mistake? Have an idea?', 'Ready to find your thing?'], heads)
    vals = pg.evaluate("[...document.querySelectorAll('#full .w-card h3')].map(e=>e.innerText.trim())")
    check('A3 the three values are Convenience, Community and Future, in that order', vals == ['Convenience', 'Community', 'Future'], vals)
    nxt = pg.evaluate("[...document.querySelectorAll('#full .w-fix b')].map(e=>e.innerText.trim())")
    check('A3 what is built next: More schools, Tools for club leaders and Jobs', nxt == ['More schools', 'Tools for club leaders', 'Jobs'], nxt)
    check('A3 the jobs line is said as a plan (in the future), never as something Bulletin does now', 'In the future, I want Bulletin to help people find jobs, too.' in txt and 'we help people find jobs' not in txt.lower())
    check('A3 who and where: a student at The Village School in Houston, Texas, who built Bulletin', 'I’m a student at The Village School in Houston, Texas, and I built Bulletin.' in txt)
    check('A3 the story matches the About us page: the Google Form quiz and the 8 classmates are on both', all(x in txt for x in ['Google Form quiz', '8 classmates']) and 'Google Form' in about_us and '8 classmates' in about_us)
    check('A3 it says only that The Village School has a full club list, which is true of the data (98 club entries, all for it)', 'only The Village School has its full club list' in txt and pg.evaluate("ALL.filter(o=>o.scope==='School'&&!o.nat&&!o.fl).length") == 98)
    check('A3 the first name is the only name on the page (no last name, no one else)', 'Rohan' in txt and txt.count('Rohan') == 1 and 'Agrawal' not in txt and not re.search(r'\b(uncle|aunt|mother|father|brother|sister|mom|dad)\b', txt, re.I), txt.count('Rohan'))
    check('A3 no jobs, employers or companies of other people (the reviewers on the pitch slide are never named here)', not re.search(r'(CEO|engineer|IT professional|employer|military|Google LLC|Microsoft)', txt), '')
    check('A3 no email address, link, phone number or number other than the 8 classmates', not re.search(r'@|https?:|www\.|\.com', txt) and re.findall(r'\d+', txt) == ['8'], re.findall(r'\d+', txt))
    check('A3 there are no links or pictures to other sites on the page', pg.locator('#full a[href]').count() == 0 and pg.locator('#full img').count() == 0 and pg.locator('#full [target]').count() == 0)
    check('A3 one h1, one corner button (Back) and no welcome-page controls (no dots, no next button, no sign-up pill)', pg.locator('#full h1').count() == 1 and pg.locator('#full .pill').count() == 1 and pg.locator('#full .pill').inner_text().strip() == '‹ Back' and pg.locator('#full .w-bar, #full [data-act="snext"], #full [data-act="sback"], #full .cta2').count() == 0)
    check('A3 the footer on this page has no About me link (it is already here) but still has Send feedback and where it was made', pg.locator('.w-foot [data-act="aboutme"]').count() == 0 and pg.locator('.w-foot [data-act="feedback"]').count() == 1 and 'Made by a student in Houston' in pg.locator('.w-foot').inner_text())
    bg = pg.evaluate("getComputedStyle(document.querySelector('#full .sl2')).backgroundColor")
    check('A3 it has the light welcome-page look (the same background as welcome page 1)', bg == 'rgb(243, 243, 244)', bg)
    check('A3 no errors on the way', errs == [], errs)
    ctx.close()

    # ---------- A4: without online accounts ----------
    ctx, pg, errs = newpage(b, D, Fake(), state=None, visit=False, local=True); w(pg, 600)
    order = pg.evaluate("[...document.querySelectorAll('.w-foot .w-fl button')].map(e=>e.innerText.trim())")
    check('A4 device-only mode: the welcome footer has About me and no Send feedback', order == ['About me'], order)
    pg.click('.w-foot [data-act="aboutme"]'); w(pg, 500)
    caps = pg.evaluate(CAPS)
    check('A4 the About me page opens without online accounts', VIEW(pg)[0] == 'aboutme' and H1(pg) == TITLE, VIEW(pg))
    check('A4 and it has no Say hi band, no feedback button and no feedback link', caps == ['ABOUT ME', 'MY VALUES', 'WHAT’S NEXT'] and pg.locator('#full [data-act="feedback"]').count() == 0, caps)
    check('A4 it still has the sign-up block (Create a free account and the log in link)', pg.locator('#full .w-red [data-act="signup"]').count() == 1 and pg.locator('#full .w-red [data-act="login"]').count() == 1)
    pg.click('#full .pill[data-act="abmback"]'); w(pg, 900)
    check('A4 Back returns to the welcome page', VIEW(pg)[:2] == ['intro', 0], VIEW(pg))
    check('A4 no errors on the way', errs == [], errs)
    ctx.close()

    # ---------- A5: Send feedback from this page ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=None, visit=False); w(pg, 500)
    pg.click('.w-foot [data-act="aboutme"]'); w(pg, 500)
    check('A5 two ways to send feedback on this page: the Say hi button and the footer link', pg.locator('#full [data-act="feedback"]').count() == 2 and pg.locator('#full .w-line [data-act="feedback"]').count() == 1 and pg.locator('#full .w-foot [data-act="feedback"]').count() == 1)
    pg.click('#full .w-line [data-act="feedback"]'); w(pg)
    check('A5 the Say hi button opens the feedback form', VIEW(pg)[0] == 'feedback' and H1(pg) == 'Send feedback', VIEW(pg))
    fill_fb(pg, 'Nice About me page'); pg.click('[data-act="dofb"]'); wait_ok(pg, THANKS)
    check('A5 the message says it came from the About me page', len(fake.feedback) == 1 and fake.feedback[0]['page'] == 'About me' and fake.feedback[0]['message'] == 'Nice About me page', fake.feedback)
    pg.click('#full [data-act="fbback"]'); w(pg, 900)
    check('A5 Done goes back to the About me page', VIEW(pg)[0] == 'aboutme' and H1(pg) == TITLE, VIEW(pg))
    pg.click('#full .w-foot [data-act="feedback"]'); w(pg)
    fill_fb(pg, 'From the footer'); pg.click('[data-act="dofb"]'); wait_ok(pg, THANKS)
    check('A5 the footer link works the same way', len(fake.feedback) == 2 and fake.feedback[1]['page'] == 'About me' and fake.feedback[1]['message'] == 'From the footer', fake.feedback)
    pg.click('#full [data-act="fbback"]'); w(pg, 900)
    pg.click('#full .pill[data-act="abmback"]'); w(pg, 900)
    check('A5 after all that, Back still goes to the welcome page the person started on', VIEW(pg)[:2] == ['intro', 0], VIEW(pg))
    check('A5 the publishable key was the only key sent, as for any feedback', not fake.violations, fake.violations)
    check('A5 no errors on the way', errs == [], errs)
    ctx.close()
    # the form's own Back link also returns to the About me page
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=None, visit=False); w(pg, 500)
    pg.click('.w-foot [data-act="aboutme"]'); w(pg, 500)
    pg.click('#full .w-line [data-act="feedback"]'); w(pg)
    pg.click('#full button[data-act="fbback"]'); w(pg, 900)
    check('A5 the form\'s Back link returns to the About me page', VIEW(pg)[0] == 'aboutme', VIEW(pg))
    ctx.close()

    # ---------- A6: the sign-up block at the end ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=None, visit=False); w(pg, 500)
    pg.click('.w-foot [data-act="aboutme"]'); w(pg, 500)
    red = pg.evaluate("document.querySelector('#full .w-red').innerText")
    check('A6 a guest sees Ready to find your thing?, Create a free account and the log in link', 'Ready to find your thing?' in red and 'Create a free account' in red and 'I already have an account' in red, red)
    pg.click('#full .w-red [data-act="signup"]'); w(pg, 500)
    check('A6 Create a free account opens the sign-up form', VIEW(pg)[0] == 'signup', VIEW(pg))
    pg.go_back(); w(pg, 800)
    check('A6 Back from the form comes back to the About me page', VIEW(pg)[0] == 'aboutme', VIEW(pg))
    pg.click('#full .w-red [data-act="login"]'); w(pg, 500)
    check('A6 the log in link opens the log in form', VIEW(pg)[0] == 'login', VIEW(pg))
    ctx.close()
    fake = gworld()
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, 'student@example.com', state=dict(APP, stage='aboutme')); w(pg, 900)
    red = pg.evaluate("document.querySelector('#full .w-red').innerText")
    check('A6 a signed-in student who finished the quiz sees Welcome back and a Go to my Home button', 'Welcome back.' in red and pg.locator('#full .w-red [data-act="home"]').count() == 1, red)
    pg.click('#full .w-red [data-act="home"]'); w(pg, 600)
    check('A6 the button goes Home', VIEW(pg)[0] == 'app' and VIEW(pg)[2] == 'Home', VIEW(pg))
    ctx.close()
    fake = gworld()
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, 'new.person@example.com', state={'stage': 'aboutme', 'seen': True, 'theme': 'light', 'done': False, 'ans': {}}); w(pg, 900)
    red = pg.evaluate("document.querySelector('#full .w-red').innerText")
    check('A6 a signed-in account that still owes the quiz sees One last step and a Take the quiz button', 'One last step.' in red and pg.locator('#full .w-red [data-act="start"]').count() == 1, red)
    pg.click('#full .w-red [data-act="start"]'); w(pg, 600)
    check('A6 the button goes to the quiz step, not into the app', VIEW(pg)[0] == 'prompt', VIEW(pg))
    ctx.close()

    # ---------- A7: nothing is saved, and odd ways in ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=dict(APP, stage='aboutme')); w(pg, 600)
    d = store(pg)
    check('A7 nothing new is kept in the browser: the same keys as any visit, and no About me key', set(d) <= {'bl.state', 'bl.users', 'bl.msgs', 'bl.custom', 'bl.sb'} and not any('abm' in k.lower() or 'about' in k.lower() for k in d) and 'ABMBACK' not in ' '.join(d.values()), sorted(d))
    check('A7 a guest on this page sends nothing to the internet', len(fake.log) == 0, fake.log[:3])
    ctx.close()
    ctx, pg, errs = newpage(b, D, gworld(), state=dict(APP, stage='aboutme'), visit=False); w(pg, 600)
    check('A7 a saved About me screen is not where a new visit starts: the welcome pages come first', VIEW(pg)[:2] == ['intro', 0], VIEW(pg))
    ctx.close()
    ctx, pg, errs = newpage(b, D, gworld(), state=dict(APP, stage='aboutme')); w(pg, 600)
    pg.reload(); w(pg, 900)
    check('A7 reloading on the About me page stays on it', VIEW(pg)[0] == 'aboutme' and H1(pg) == TITLE, VIEW(pg))
    pg.click('#full .pill[data-act="abmback"]'); w(pg, 900)
    check('A7 with no earlier page to go back to, Back lands on Home', VIEW(pg)[0] == 'app' and VIEW(pg)[2] == 'Home', VIEW(pg))
    check('A7 no errors on the way', errs == [], errs)
    ctx.close()
    # a guest who never took the quiz is not let into the app by Back
    ctx, pg, errs = newpage(b, D, gworld(), state={'stage': 'aboutme', 'seen': True, 'theme': 'light', 'done': False, 'ans': {}}); w(pg, 600)
    pg.click('#full .pill[data-act="abmback"]'); w(pg, 900)
    check('A7 a guest who has not taken the quiz is held at the account step by Back (the quiz is still required)', VIEW(pg)[0] == 'auth', VIEW(pg))
    ctx.close()

    # ---------- A8: the admin's student view ----------
    fake = world()
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, BOSS, state=dict(APP, tab='Admin'), adm=True)
    wait_ok(pg, ADMOK); w(pg, 300)
    pg.click('#main [data-act="uvon"]'); w(pg, 500)
    tab(pg, 'Settings')
    pg.click('#main [data-act="aboutme"]'); w(pg, 500)
    n0 = len(fake.log)
    check('A8 in the student view the About me page opens', VIEW(pg)[0] == 'aboutme' and H1(pg) == TITLE and pg.evaluate("UV") is not None, VIEW(pg))
    pg.click('#full .pill[data-act="abmback"]'); w(pg, 900)
    check('A8 Back returns to Settings with the student view still on and its strip showing', VIEW(pg)[0] == 'app' and VIEW(pg)[2] == 'Settings' and pg.evaluate("UV") is not None and pg.locator('#uvb').is_visible(), VIEW(pg))
    check('A8 nothing was sent online while the admin looked at it', len(fake.log) == n0, fake.log[n0:])
    ctx.close()

    # ---------- A9: the look at six sizes, light and dark ----------
    for vw, vh in [(320, 640), (375, 667), (390, 844), (768, 1024), (1024, 768), (1440, 900)]:
        for scheme in ['light', 'dark']:
            ctx, pg, errs = newpage(b, {'width': vw, 'height': vh}, gworld(), state=dict(APP, stage='aboutme', theme=scheme), scheme=scheme, dsf=1); w(pg, 500)
            tag = f'{vw} {scheme}'
            m = pg.evaluate("""(()=>{const r=e=>e.getBoundingClientRect(),h=document.querySelector('#full h1'),pl=document.querySelector('#full .pill'),fix=document.querySelector('#full .w-fix');
              return {over:document.documentElement.scrollWidth-document.documentElement.clientWidth,h1r:r(h).right,h1l:r(h).left,h1c:h.scrollWidth-h.clientWidth,pr:r(pl).right,pl:r(pl).left,ph:r(pl).height,fixover:fix.scrollWidth-fix.clientWidth,iw:innerWidth,bands:document.querySelectorAll('#full .w-band').length}})()""")
            check(f'A9 {tag}: no sideways scrolling', m['over'] <= 0, m)
            check(f'A9 {tag}: the heading fits on the screen with a margin', m['h1l'] >= 8 and m['h1r'] <= m['iw'] - 8 and m['h1c'] <= 0, m)
            check(f'A9 {tag}: the Back button is fully on the screen and easy to press', m['pl'] >= 0 and m['pr'] <= m['iw'] and m['ph'] >= 34, m)
            check(f'A9 {tag}: the build-next rows fit, and there are five bands (hero, values, next, say hi, sign up)', m['fixover'] <= 0 and m['bands'] == 5, m)
            check(f'A9 {tag}: the footer and its links never overlap', pg.evaluate(OVERLAP, '#full .w-foot') is None and pg.evaluate(OVERLAP, '#full .w-fl') is None, (pg.evaluate(OVERLAP, '#full .w-foot'), pg.evaluate(OVERLAP, '#full .w-fl')))
            check(f'A9 {tag}: the top row (logo and Back) never overlaps', pg.evaluate(OVERLAP, '#full .top') is None)
            if scheme == 'light' and vw in (390, 1440):
                pg.screenshot(path=f'{SP}/shots/aboutme-{vw}.png', full_page=True)
            check(f'A9 {tag}: no errors', errs == [], errs)
            ctx.close()
    # the welcome pages' own footers at phone widths
    for vw in (320, 390):
        ctx, pg, errs = newpage(b, {'width': vw, 'height': 700}, gworld(), state=None, visit=False); w(pg, 500)
        ok = True; det = []
        for k in (0, 1, 2):
            if k: pg.click('[data-act="snext"]'); w(pg, 450)
            o = pg.evaluate(OVERLAP, '.w-foot'); o2 = pg.evaluate(OVERLAP, '.w-fl'); sw = pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")
            if o or o2 or sw > 0: ok = False; det.append((k, o, o2, sw))
        check(f'A9 {vw} the welcome pages\' footers with two links never overlap or push the page sideways', ok, det)
        ctx.close()

    # ---------- A10: how the code is written ----------
    lines = HTML.split('\n')
    def above(pred):
        i = next(k for k, l in enumerate(lines) if pred(l)); return lines[i - 1].strip()
    check('A10 abmView() has its plain-English comment above it', above(lambda l: l.startswith('const abmView=')).startswith('// abmView():'))
    check('A10 slFoot() has its comment above it, and it names the new link', above(lambda l: l.startswith('const slFoot=')).startswith('// slFoot(skip):') and 'About me' in above(lambda l: l.startswith('const slFoot=')))
    check('A10 the aboutme and abmback actions have a comment above each', above(lambda l: l.startswith(' else if(a==="aboutme")')).startswith('// aboutme:') and above(lambda l: l.startswith(' else if(a==="abmback")')).startswith('// abmback:'))
    check('A10 the two new style rules have a comment above each', above(lambda l: l.startswith('.w-fl{')).startswith('/*') and above(lambda l: l.startswith('.w-more{')).startswith('/*'))
    check('A10 ABMBACK is explained as memory-only and is never written to the browser\'s storage', '// ABMBACK:' in HTML and 'memory only' in HTML[HTML.index('// ABMBACK:'):HTML.index('// ABMBACK:') + 400] and not re.search(r'setItem\([^)]*ABMBACK', HTML))
    i = HTML.index('const abmView=')
    j = HTML.index('// draws one of the three welcome pages', i)
    body = HTML[i:j]
    check('A10 abmView() builds the page from fixed text only: no href, no target, no fetch and no typed text', not re.search(r'href=|target=|fetch\(|sbReq|sbRaw|\bval\(|\bS\.ans', body), '')
    check('A10 the stage list in stageView() and the feedback return both know about the page', 'g==="aboutme"?abmView()' in HTML and 'b.stage==="intro"||b.stage==="aboutme"?b.stage:"app"' in HTML)
    check('A10 the notes in docs/landing-copy.md describe the About me page', 'About me' in open(REPO + '/docs/landing-copy.md', encoding='utf-8').read())

    b.close()
finally:
    srv.terminate()

bad = [r for r in results if not r[1]]
errc = sum(len(e) for e in all_errs)
print('\n==== %d checks, %d failed, %d page errors' % (len(results), len(bad), errc))
for r in bad:
    print('FAILED:', r[0], '|', str(r[2])[:300])
for e in all_errs:
    for m in e:
        print('PAGE ERROR:', m[:300])
sys.exit(1 if bad or errc else 0)
