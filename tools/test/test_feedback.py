import datetime, json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE, KEY

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8785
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
# test_feedback.py: the Send feedback form and the Feedback box on the Admin page.
# Anyone (a guest, a student, an admin) can send a message with the publishable key alone; only an admin reads them.
# ============================================================================================================
BOSS = 'boss@example.com'
FBC = lambda f: f.calls('POST', '/rpc/submit_feedback')
AFC = lambda f: f.calls('POST', '/rpc/admin_feedback')
H1 = lambda pg: pg.evaluate("(()=>{const e=document.querySelector('h1');return e?e.innerText:''})()")
ERR = lambda pg: pg.evaluate("(()=>{const e=document.querySelector('#full .err');return e?e.innerText:''})()")
BTN = lambda pg: pg.evaluate("(()=>{const e=document.querySelector('[data-act=dofb]');return e?e.innerText:'(gone)'})()")
THANKS = "!!document.querySelector('#full h1')&&document.querySelector('#full h1').textContent==='Thank you.'"
SW = "({sw:document.documentElement.scrollWidth,iw:innerWidth})"
ADMOK = "!!document.querySelector('#main .ad-stats')"
FBBOX = "!!document.querySelector('#adm_fb')&&!document.querySelector('#adm_fb').innerText.includes('Loading')"
def wait_ok(pg, js, ms=8000):
    try:
        pg.wait_for_function(js, timeout=ms); return True
    except Exception:
        return False
def gworld():
    f = Fake(); f.fb_sql = True
    return f
def world(rows=True):
    f = Fake(); f.sql = True; f.fb_sql = True
    f.add_user(BOSS, PW, {'name': 'Boss Person', 'role': 'Teacher', 'provider': False, 'org': ''}); f.make_admin(BOSS)
    f.add_waitlist('Lincoln High', 'principal@lincoln.edu', 'We run 40 clubs', minutes_ago=300)
    if rows:
        f.add_feedback('The robotics club page shows last year’s meeting day.\nPlease update it.', 'kid@school.edu', 'School', minutes_ago=300)
        f.add_feedback('<img src=x onerror="window.__xss=1"> hello <b>bold</b>', None, 'Explore', minutes_ago=120)
        f.add_feedback('Love it. Could Community show more volunteering near me?', 'parent@home.org', 'Community', minutes_ago=30)
        f.add_feedback('Quiz was too long', None, None, minutes_ago=5)
    return f
def admin_page(b, vp, f, state=None, scheme='light', dsf=1, wait_box=True):
    st = state or dict(APP, tab='Admin')
    ctx, pg, errs, uid, sess = logged_in_page(b, vp, f, BOSS, state=st, adm=True, scheme=scheme, dsf=dsf)
    wait_ok(pg, ADMOK)
    if wait_box: wait_ok(pg, FBBOX)
    w(pg, 300)
    return ctx, pg, errs
def fb_rows(pg):
    return pg.evaluate("[...document.querySelectorAll('#adm_f_list .ad-f')].map(e=>({msg:e.querySelector('.ad-fm').textContent,meta:e.querySelector('.ad-fh .meta').textContent,tag:(e.querySelector('.ad-t')||{}).textContent||null,email:(e.querySelector('.em')||e.querySelector('.nm')).textContent}))")
def box_titles(pg):
    return pg.evaluate("[...document.querySelectorAll('#main .pnl h2')].map(h=>h.textContent)")
def fill_fb(pg, msg, mail=''):
    pg.fill('#f_msg', msg); pg.fill('#f_mail', mail)
def fresh_form(pg, via='#main .fbl [data-act="feedback"]'):
    """From a page with the quiet link (or from the thank-you screen), get to an empty form."""
    if pg.evaluate("S.stage") == 'feedback' and pg.locator('#f_msg').count() == 0:
        pg.click('#full button[data-act="fbback"]'); w(pg, 700)
    if pg.evaluate("S.stage") != 'feedback':
        pg.click(via); w(pg)

try:
  with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- F1: where the links are ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=APP)
    w(pg, 400)
    ok = True; seen = {}
    for t in ['School', 'Community', 'Explore', 'My Activities']:
        tab(pg, t)
        seen[t] = (pg.locator('#main .fbl [data-act="feedback"]').count(), pg.locator('#main [data-act="feedback"]').count())
    check('F1 the list pages and My Activities end with one quiet Send feedback link', all(v == (1, 1) for v in seen.values()), seen)
    check('F1 the line says what it is for', pg.locator('#main .fbl').inner_text().replace('\n', ' ') == 'Something wrong or missing? Send feedback', pg.locator('#main .fbl').inner_text())
    pg.evaluate("go('Search')"); w(pg, 300)
    check('F1 Search ends with it too', pg.locator('#main .fbl [data-act="feedback"]').count() == 1)
    tab(pg, 'Home')
    check('F1 Home has no feedback link, so the mission statement stays the very last thing there', pg.locator('#main [data-act="feedback"]').count() == 0 and pg.evaluate("document.querySelector('#main').lastElementChild.className") == 'ms')
    pg.evaluate("go('Settings')"); w(pg, 300)
    check('F1 Settings has one Send feedback button (under More) and no extra quiet line', pg.locator('#main [data-act="feedback"]').count() == 1 and pg.locator('#main .fbl').count() == 0 and pg.locator('#main [data-act="feedback"]').inner_text() == 'Send feedback' and pg.locator('#main [data-act="feedback"]').evaluate("e=>e.className.includes('btn')"))
    check('F1 and it sits in the same row as the other More buttons', pg.evaluate("(()=>{const a=document.querySelector('#main [data-act=feedback]'),t=document.querySelector('#main [data-act=tour]');return !!a&&!!t&&a.parentElement===t.parentElement})()"))
    check('F1 no errors on the way', errs == [], errs)
    ctx.close()

    # a guest on the welcome pages finds it in the footer of each page
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=None, visit=False)
    w(pg, 500)
    foot = []
    for i in range(3):
        foot.append((pg.locator('.w-foot [data-act="feedback"]').count(), pg.locator('.w-foot').count()))
        if i < 2: pg.click('[data-act="snext"]'); w(pg, 400)
    check('F1 each of the three welcome pages has Send feedback in its footer', foot == [(1, 1)] * 3, foot)
    check('F1 the footer still has the logo and where it was made', pg.locator('.w-foot .wm2 svg').count() == 1 and 'Made by a student in Houston' in pg.locator('.w-foot').inner_text())
    ctx.close()

    # ---------- F2: the form, as a guest ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=dict(APP, tab='School'))
    w(pg, 500)
    pg.click('#main .fbl [data-act="feedback"]'); w(pg)
    check('F2 the link opens the Send feedback form', pg.evaluate("S.stage") == 'feedback' and H1(pg) == 'Send feedback' and pg.locator('form#af').count() == 1, (pg.evaluate("S.stage"), H1(pg)))
    check('F2 a message box (up to 2000 characters), an optional email box, the button and a Back link', pg.evaluate("(()=>{const m=document.getElementById('f_msg'),e=document.getElementById('f_mail');return m&&m.tagName==='TEXTAREA'&&m.maxLength===2000&&e&&e.type==='email'&&e.maxLength===254})()") and BTN(pg) == 'Send feedback' and pg.locator('#full button[data-act="fbback"]').count() == 1)
    check('F2 the email box says it is optional', 'optional' in pg.locator('label[for="f_mail"]').inner_text())
    check('F2 the page tells people what is saved', 'We save your message and the page you were on. We save your email only if you type it.' in pg.locator('#full').inner_text())
    check('F2 the robot trap box is there but off the screen', pg.evaluate("(()=>{const e=document.getElementById('f_hp');if(!e)return false;const r=e.getBoundingClientRect();return r.right<=0&&e.tabIndex===-1&&e.closest('[aria-hidden=true]')!==null})()"))
    check('F2 the message box has the focus order right: message, then email, then the button', pg.evaluate("(()=>{const f=[...document.querySelectorAll('#full form input,#full form textarea,#full form button')].filter(e=>e.tabIndex>=0).map(e=>e.id||e.dataset.act);return JSON.stringify(f)})()") == '["f_msg","f_mail","dofb"]')
    ex = f'{SP}/shots/feedback_form.png'
    n0 = len(FBC(fake))
    pg.click('[data-act="dofb"]'); w(pg, 300)
    check('F2 an empty message is refused with a plain sentence', ERR(pg) == 'Write a few words first.' and len(FBC(fake)) == n0, ERR(pg))
    pg.fill('#f_msg', 'ab'); pg.click('[data-act="dofb"]'); w(pg, 300)
    check('F2 two letters are not enough either', ERR(pg) == 'Write a few words first.' and len(FBC(fake)) == n0, ERR(pg))
    fill_fb(pg, 'Typed text should stay', 'nope'); pg.click('[data-act="dofb"]'); w(pg, 300)
    check('F2 an email that is not an email is refused', ERR(pg) == 'That email doesn’t look right. Fix it or leave it empty.' and len(FBC(fake)) == n0, ERR(pg))
    check('F2 and what was typed stays, and the button still works', pg.input_value('#f_msg') == 'Typed text should stay' and pg.input_value('#f_mail') == 'nope' and BTN(pg) == 'Send feedback' and pg.locator('[data-act="dofb"]').is_enabled())
    pg.fill('#f_mail', 'a@b'); pg.click('[data-act="dofb"]'); w(pg, 300)
    check('F2 an email with no dot after the @ is refused too', ERR(pg) == 'That email doesn’t look right. Fix it or leave it empty.' and len(FBC(fake)) == n0)
    msg1 = 'The robotics club page is missing its meeting day.\nSecond line: “quotes”, <b>tags</b> & more.'
    fill_fb(pg, msg1, '  Kid@School.EDU '); pg.screenshot(path=ex)
    pg.click('[data-act="dofb"]'); pg.wait_for_function(THANKS, timeout=8000)
    check('F2 a good message is sent and the thank-you screen shows', H1(pg) == 'Thank you.' and pg.locator('#full [data-act="fbback"]').inner_text() == 'Done', H1(pg))
    c = FBC(fake)
    check('F2 exactly one call, with the three values and nothing else', len(c) == n0 + 1 and set(c[-1]['body']) == {'p_message', 'p_email', 'p_page'}, c[-1]['body'] if c else c)
    check('F2 it was saved with the message (line breaks and all), the email tidied, and the page it came from', len(fake.feedback) == 1 and fake.feedback[0]['message'] == msg1 and fake.feedback[0]['email'] == 'kid@school.edu' and fake.feedback[0]['page'] == 'School', fake.feedback)
    check('F2 the call used the publishable key alone, no login (the pretend service saw no rule broken)', fake.violations == [], fake.violations)
    d = store(pg)
    check('F2 neither the message nor the email is kept in the browser', all('robotics' not in v and 'kid@school' not in v.lower() for v in d.values()), [k for k, v in d.items() if 'robotics' in v])
    pg.click('#full [data-act="fbback"]'); w(pg, 800)
    check('F2 Done goes back to the page it was opened from', pg.evaluate("[S.stage,S.tab]") == ['app', 'School'], pg.evaluate("[S.stage,S.tab]"))
    # a second message, no email, from another page
    tab(pg, 'Community'); pg.click('#main .fbl [data-act="feedback"]'); w(pg)
    check('F2 the form is empty again for the next message', pg.input_value('#f_msg') == '' and pg.input_value('#f_mail') == '')
    pg.fill('#f_msg', 'Community needs more tutoring groups'); pg.click('[data-act="dofb"]'); pg.wait_for_function(THANKS, timeout=8000)
    check('F2 with no email it is saved with no email, and the page is Community', len(fake.feedback) == 2 and fake.feedback[1]['email'] is None and fake.feedback[1]['page'] == 'Community' and fake.feedback[1]['message'] == 'Community needs more tutoring groups', fake.feedback[-1])
    pg.click('#full [data-act="fbback"]'); w(pg, 800)
    tab(pg, 'Settings'); pg.click('#main [data-act="feedback"]'); w(pg)
    pg.fill('#f_msg', 'From settings'); pg.click('[data-act="dofb"]'); pg.wait_for_function(THANKS, timeout=8000)
    check('F2 from Settings the page is Settings', fake.feedback[-1]['page'] == 'Settings' and fake.feedback[-1]['message'] == 'From settings', fake.feedback[-1])
    pg.click('#full [data-act="fbback"]'); w(pg, 800)
    check('F2 Done from Settings goes back to Settings', pg.evaluate("[S.stage,S.tab]") == ['app', 'Settings'])
    check('F2 no errors on the way', errs == [], errs)
    ctx.close()

    # ---------- F3: more ways to send, and what goes wrong ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=dict(APP, tab='Explore'))
    w(pg, 500)
    pg.click('#main .fbl [data-act="feedback"]'); w(pg)
    n0 = len(FBC(fake))
    fill_fb(pg, 'Double click test'); pg.dblclick('[data-act="dofb"]'); pg.wait_for_function(THANKS, timeout=8000); w(pg, 300)
    check('F3 a double click on Send sends one message', len(FBC(fake)) == n0 + 1 and len(fake.feedback) == 1, (len(FBC(fake)) - n0, len(fake.feedback)))
    fresh_form(pg)
    fill_fb(pg, 'Enter key test', 'enter@school.edu'); pg.press('#f_mail', 'Enter'); pg.wait_for_function(THANKS, timeout=8000)
    check('F3 pressing Enter in the email box sends the form', any(x['message'] == 'Enter key test' and x['email'] == 'enter@school.edu' for x in fake.feedback))
    fresh_form(pg)
    pg.fill('#f_msg', 'line one'); pg.press('#f_msg', 'End'); pg.keyboard.press('Enter'); pg.keyboard.type('line two'); w(pg, 100)
    check('F3 pressing Enter in the message box starts a new line and does not send', pg.input_value('#f_msg') == 'line one\nline two' and pg.evaluate("S.stage") == 'feedback' and pg.locator('#full h1').inner_text() == 'Send feedback')
    pg.fill('#f_msg', ''); pg.fill('#f_mail', '')
    # a robot that fills the hidden box is thanked and ignored
    fill_fb(pg, 'Bot message', 'bot@spam.example'); pg.evaluate("document.getElementById('f_hp').value='http://spam.example'")
    n1 = len(FBC(fake)); k = len(fake.feedback)
    pg.click('[data-act="dofb"]'); w(pg, 600)
    check('F3 a robot that fills the hidden trap box sees the normal thank-you screen', H1(pg) == 'Thank you.')
    check('F3 but nothing is sent or saved for it', len(FBC(fake)) == n1 and len(fake.feedback) == k, (len(FBC(fake)) - n1, len(fake.feedback) - k))
    # when something goes wrong: a plain message, the typed text stays, the button works again
    def fail_case(name, setup, undo, msg):
        fresh_form(pg)
        fill_fb(pg, 'Err message text', 'err@school.edu')
        setup(); n2 = len(fake.feedback)
        pg.click('[data-act="dofb"]'); w(pg, 900)
        undo()
        check(f'F3 {name}: the plain message is shown', ERR(pg) == msg, ERR(pg))
        check(f'F3 {name}: the typed text is kept and the button works again', pg.input_value('#f_msg') == 'Err message text' and pg.input_value('#f_mail') == 'err@school.edu' and BTN(pg) == 'Send feedback' and pg.locator('[data-act="dofb"]').is_enabled(), (pg.input_value('#f_msg'), BTN(pg)))
        check(f'F3 {name}: nothing was saved', len(fake.feedback) == n2 and not any(x['message'] == 'Err message text' for x in fake.feedback))
    def setattr_(k, v): return lambda: setattr(fake, k, v)
    fail_case('no internet', setattr_('fail', 'net'), setattr_('fail', None), 'Can’t reach the server. Check your internet and try again.')
    fail_case('too many tries', setattr_('fail', '429'), setattr_('fail', None), 'Too many tries right now. Wait a minute and try again.')
    fail_case('the SQL has not been run yet', setattr_('fb_sql', False), setattr_('fb_sql', True), 'Feedback isn’t open yet. Please try again soon.')
    fail_case('the database is busy', setattr_('fb_busy', True), setattr_('fb_busy', False), 'Feedback is busy right now. Please try again in a few minutes.')
    pg.evaluate("document.getElementById('f_msg').value='x'.repeat(2001)")
    pg.click('[data-act="dofb"]'); w(pg, 700)
    check('F3 a message that is too long (pasted past the limit) gets the database message and nothing is saved', ERR(pg) == 'That message is too long. Keep it under 2000 characters.' and not any(len(x['message']) > 2000 for x in fake.feedback), ERR(pg))
    pg.fill('#f_msg', 'x' * 2000); pg.click('[data-act="dofb"]'); pg.wait_for_function(THANKS, timeout=8000)
    check('F3 exactly 2000 characters is fine', any(len(x['message']) == 2000 for x in fake.feedback))
    fresh_form(pg)
    fill_fb(pg, 'After all those errors the form still works', '')
    pg.click('[data-act="dofb"]'); pg.wait_for_function(THANKS, timeout=8000)
    check('F3 after all those errors the form can still be sent', any(x['message'] == 'After all those errors the form still works' for x in fake.feedback))
    check('F3 the fake service saw no rule broken in all of that', fake.violations == [], fake.violations)
    # typed text survives a redraw of the page (quotes and HTML included) and a trip to the Back link
    fresh_form(pg)
    tricky = 'Tom\'s "Best" <b>School</b> & Co\nsecond line'
    fill_fb(pg, tricky, 'tom@x.org'); pg.evaluate("render()"); w(pg, 200)
    check('F3 typed text (quotes and HTML included) is kept when the page redraws', pg.input_value('#f_msg') == tricky and pg.input_value('#f_mail') == 'tom@x.org', pg.input_value('#f_msg'))
    pg.click('#full button[data-act="fbback"]'); w(pg, 800)
    check('F3 the Back link returns to the page it came from', pg.evaluate("[S.stage,S.tab]") == ['app', 'Explore'], pg.evaluate("[S.stage,S.tab]"))
    pg.click('#main .fbl [data-act="feedback"]'); w(pg)
    check('F3 an unsent draft is still there when the form is opened again (memory only)', pg.input_value('#f_msg') == tricky)
    pg.go_back(); w(pg, 700)
    check('F3 the browser Back button also leaves the form for the page before', pg.evaluate("[S.stage,S.tab]") == ['app', 'Explore'], pg.evaluate("[S.stage,S.tab]"))
    pg.click('#main .fbl [data-act="feedback"]'); w(pg)
    d = store(pg)
    check('F3 the draft is not in the browser storage', all('Best' not in v for v in d.values()))
    pg.reload(); w(pg, 800)
    check('F3 reloading on the form shows the empty form again (the draft was only in memory)', pg.evaluate("S.stage") == 'feedback' and pg.input_value('#f_msg') == '' and pg.input_value('#f_mail') == '')
    pg.click('#full button[data-act="fbback"]'); w(pg, 900)
    check('F3 and Back after a reload still leaves the form and lands in the app', pg.evaluate("S.stage") == 'app' and pg.locator('#main h1').count() == 1, pg.evaluate("[S.stage,S.tab]"))
    check('F3 no errors on the way', errs == [], errs)
    ctx.close()
    # a form with nothing before it in the history (a saved feedback screen on a new visit): Back goes to Home
    ctx, pg, errs = newpage(b, D, fake, state=dict(APP, stage='feedback'))
    w(pg, 500)
    check('F3 setup: the saved feedback screen shows the form', pg.evaluate("S.stage") == 'feedback' and H1(pg) == 'Send feedback')
    pg.click('#full button[data-act="fbback"]'); w(pg, 1000)
    check('F3 with no earlier page to go back to, Back lands on Home', pg.evaluate("[S.stage,S.tab]") == ['app', 'Home'], pg.evaluate("[S.stage,S.tab]"))
    ctx.close()

    # ---------- F4: from the welcome pages ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=None, visit=False)
    w(pg, 500)
    pg.click('[data-act="snext"]'); w(pg, 500)
    check('F4 setup: on the About us page', pg.evaluate("[S.stage,S.slide]") == ['intro', 1], pg.evaluate("[S.stage,S.slide]"))
    pg.click('.w-foot [data-act="feedback"]'); w(pg)
    check('F4 the footer link opens the form', pg.evaluate("S.stage") == 'feedback' and H1(pg) == 'Send feedback')
    fill_fb(pg, 'From the About page'); pg.click('[data-act="dofb"]'); pg.wait_for_function(THANKS, timeout=8000)
    check('F4 the page name says which welcome page it came from', fake.feedback and fake.feedback[-1]['page'] == 'Welcome 2' and fake.feedback[-1]['message'] == 'From the About page', fake.feedback)
    pg.click('#full [data-act="fbback"]'); w(pg, 900)
    check('F4 Done goes back to the same welcome page', pg.evaluate("[S.stage,S.slide]") == ['intro', 1], pg.evaluate("[S.stage,S.slide]"))
    check('F4 no errors on the way', errs == [], errs)
    ctx.close()

    # ---------- F5: signed in ----------
    fake = gworld()
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, 'student@example.com', state=dict(APP, tab='Explore'))
    w(pg, 700)
    pg.click('#main .fbl [data-act="feedback"]'); w(pg)
    fill_fb(pg, 'Signed in feedback', 'student@example.com'); pg.click('[data-act="dofb"]'); pg.wait_for_function(THANKS, timeout=8000)
    check('F5 a signed-in student can send it too', fake.feedback and fake.feedback[-1]['message'] == 'Signed in feedback' and fake.feedback[-1]['page'] == 'Explore', fake.feedback)
    check('F5 and the call still carries no login, only the publishable key', fake.violations == [], fake.violations)
    pg.click('#full [data-act="fbback"]'); w(pg, 800)
    check('F5 a student never asks the database for the messages', len(AFC(fake)) == 0)
    check('F5 no errors on the way', errs == [], errs)
    ctx.close()

    # ---------- F6: no online mode, no feedback (device-only) ----------
    fake = gworld()
    ctx, pg, errs = newpage(b, D, fake, state=dict(APP, tab='School'), local=True, url=LOCAL)
    w(pg, 600)
    cnt = {}
    for t in ['School', 'Community', 'Explore', 'My Activities']:
        tab(pg, t); cnt[t] = pg.locator('[data-act="feedback"]').count()
    pg.evaluate("go('Settings')"); w(pg, 300); cnt['Settings'] = pg.locator('[data-act="feedback"]').count()
    check('F6 device-only mode: no feedback link on any page, and no Settings button', all(v == 0 for v in cnt.values()), cnt)
    pg.evaluate("act('feedback')"); w(pg, 300)
    check('F6 device-only mode: even calling the action does nothing', pg.evaluate("S.stage") == 'app' and len(FBC(fake)) == 0)
    ctx.close()
    ctx, pg, errs = newpage(b, D, fake, state=dict(APP, stage='feedback'), local=True, url=LOCAL)
    check('F6 device-only mode: a feedback screen left over from an online visit becomes the app, not a blank page', pg.evaluate("S.stage") == 'app' and pg.locator('#main h1').count() == 1 and pg.locator('#full').inner_text().strip() == '', (pg.evaluate("S.stage"), pg.locator('#full').inner_text()[:60]))
    ctx.close()
    ctx, pg, errs = newpage(b, D, fake, state=dict(APP, stage='feedback', seen=False), local=True, url=LOCAL)
    check('F6 and for someone who has not seen the welcome pages, the welcome pages', pg.evaluate("S.stage") == 'intro', pg.evaluate("S.stage"))
    ctx.close()
    ctx, pg, errs = newpage(b, D, fake, state=None, visit=False, local=True, url=LOCAL)
    w(pg, 400)
    check('F6 device-only mode: no Send feedback in the welcome footer', pg.locator('.w-foot').count() == 1 and pg.locator('.w-foot [data-act="feedback"]').count() == 0)
    ctx.close()

    # ---------- F7: the Admin page ----------
    fake = world()
    ctx, pg, errs = admin_page(b, D, fake)
    check('F7 the Admin page has a Feedback box with the count in its title', box_titles(pg)[0] == 'Feedback (4)', box_titles(pg))
    check('F7 it comes right after the six number boxes, above the Waitlist', pg.evaluate("(()=>{const s=document.querySelector('#main .ad-stats'),f=document.getElementById('adm_fb');return !!s&&!!f&&s.nextElementSibling===f&&f.nextElementSibling.querySelector('h2').textContent.startsWith('Waitlist')})()"), box_titles(pg))
    rows = fb_rows(pg)
    check('F7 messages are listed newest first', [r['msg'] for r in rows] == ['Quiz was too long', 'Love it. Could Community show more volunteering near me?', '<img src=x onerror="window.__xss=1"> hello <b>bold</b>', 'The robotics club page shows last year’s meeting day.\nPlease update it.'], [r['msg'] for r in rows])
    check('F7 each row shows the email, or "No email"', [r['email'] for r in rows] == ['No email', 'parent@home.org', 'No email', 'kid@school.edu'], [r['email'] for r in rows])
    check('F7 and the page it came from as a tag (none when there is none)', [r['tag'] for r in rows] == [None, 'Community', 'Explore', 'School'], [r['tag'] for r in rows])
    check('F7 every row has a readable date', all(re.match(r'^[A-Z][a-z]{2} \d{1,2}, \d{4}', r['meta']) for r in rows), [r['meta'] for r in rows])
    check('F7 line breaks in a message are kept', rows[3]['msg'].count('\n') == 1 and pg.evaluate("getComputedStyle(document.querySelector('#adm_f_list .ad-fm')).whiteSpace") == 'pre-wrap')
    check('F7 text typed by visitors is shown as plain text: no HTML made, no script run', pg.locator('#adm_fb img').count() == 0 and pg.locator('#adm_fb b').count() == 0 and pg.evaluate("window.__xss") is None and '<img src=x' in pg.locator('#adm_f_list').inner_text(), pg.locator('#adm_f_list').inner_text()[:200])
    check('F7 the line above the list says what can be searched', pg.locator('#adm_f_n').inner_text() == 'Type part of a message or an email to find one.', pg.locator('#adm_f_n').inner_text())
    check('F7 the other Admin parts are all still there (Waitlist, Accounts, chart, Most saved, Schools, Grades)', [t for t in box_titles(pg)][1:3] == ['Waitlist (1)', 'Accounts (1)'] and 'Most saved' in box_titles(pg) and 'Grades' in box_titles(pg), box_titles(pg))
    # search
    pg.fill('#adm_q_f', 'volunteering'); w(pg, 250)
    check('F7 searching a word from a message finds it, and the line counts the matches', [r['msg'][:7] for r in fb_rows(pg)] == ['Love it'] and pg.locator('#adm_f_n').inner_text() == '1 of 4 match.', (fb_rows(pg), pg.locator('#adm_f_n').inner_text()))
    pg.fill('#adm_q_f', 'KID@school'); w(pg, 250)
    check('F7 an email can be searched (capital letters do not matter)', len(fb_rows(pg)) == 1 and fb_rows(pg)[0]['email'] == 'kid@school.edu')
    pg.fill('#adm_q_f', 'explore'); w(pg, 250)
    check('F7 the page name can be searched', len(fb_rows(pg)) == 1 and fb_rows(pg)[0]['tag'] == 'Explore')
    pg.fill('#adm_q_f', 'meeting robotics'); w(pg, 250)
    check('F7 every typed word must be in the same message', len(fb_rows(pg)) == 1 and fb_rows(pg)[0]['msg'].startswith('The robotics'))
    pg.fill('#adm_q_f', 'zzz <b>'); w(pg, 250)
    check('F7 nothing found says so (the typed text is shown as text)', pg.locator('#adm_f_list').inner_text() == 'Nothing matches “zzz <b>”.' and pg.locator('#adm_f_n').inner_text() == '0 of 4 match.', pg.locator('#adm_f_list').inner_text())
    pg.fill('#adm_q_f', ''); w(pg, 250)
    check('F7 clearing the box shows every message again', len(fb_rows(pg)) == 4)
    pg.click('#adm_q_f'); pg.keyboard.type('robot', delay=70); w(pg, 200)
    check('F7 typing in the box keeps the cursor there (only the list is redrawn)', pg.evaluate("document.activeElement.id") == 'adm_q_f' and pg.input_value('#adm_q_f') == 'robot' and len(fb_rows(pg)) == 1)
    pg.keyboard.press('Enter'); w(pg, 150)
    check('F7 Enter in the box closes the phone keyboard (the box loses focus)', pg.evaluate("document.activeElement.id") != 'adm_q_f')
    d = store(pg)
    check('F7 the messages and emails are not kept in the browser storage', all('robotics' not in v and 'kid@school' not in v and 'parent@home' not in v for v in d.values()), [k for k, v in d.items() if 'robotics' in v])
    # a second refresh while a search is active keeps the search and the cursor
    pg.fill('#adm_q_f', 'quiz'); w(pg, 200); pg.click('#adm_q_f')
    pg.evaluate("admFeedLoad()"); w(pg, 600)
    check('F7 a refresh of the messages while typing in their box keeps the text and the cursor', pg.input_value('#adm_q_f') == 'quiz' and pg.evaluate("document.activeElement.id") == 'adm_q_f' and len(fb_rows(pg)) == 1, (pg.input_value('#adm_q_f'), pg.evaluate("document.activeElement.id")))
    pg.fill('#adm_q_f', '')
    check('F7 no errors on the way', errs == [], errs)
    shot = f'{SP}/shots/feedback_admin_1440.png'; pg.screenshot(path=shot)
    ctx.close()

    # a message sent by a guest shows up after Refresh (the whole trip)
    fake = world(rows=False)
    ctx, pg, errs = admin_page(b, D, fake)
    check('F7 with no messages yet the box says so, and has no search box', box_titles(pg)[0] == 'Feedback (0)' and pg.locator('#adm_fb .empty').inner_text() == 'No feedback yet.' and pg.locator('#adm_q_f').count() == 0, (box_titles(pg), pg.locator('#adm_fb').inner_text()))
    ctx2, pg2, errs2 = newpage(b, D, fake, state=dict(APP, tab='Community'))
    w(pg2, 500)
    pg2.click('#main .fbl [data-act="feedback"]'); w(pg2)
    fill_fb(pg2, 'Please add a tutoring section', 'guest@home.org'); pg2.click('[data-act="dofb"]'); pg2.wait_for_function(THANKS, timeout=8000)
    pg.click('[data-act="admload"]'); w(pg, 1000)
    rows = fb_rows(pg)
    check('F7 after Refresh the admin sees the message a guest just sent', box_titles(pg)[0] == 'Feedback (1)' and len(rows) == 1 and rows[0]['msg'] == 'Please add a tutoring section' and rows[0]['email'] == 'guest@home.org' and rows[0]['tag'] == 'Community', (box_titles(pg), rows))
    ctx2.close()
    ctx.close()

    # more than 500 messages: the page keeps its size, the box scrolls, and it says where the rest are
    fake = world(rows=False)
    for i in range(520): fake.add_feedback(f'Message number {i + 1} about the quiz', f'p{i}@x.org', 'School', minutes_ago=1000 - i)
    ctx, pg, errs = admin_page(b, D, fake)
    check('F7 520 messages: the title has the real total', box_titles(pg)[0] == 'Feedback (520)', box_titles(pg)[0])
    check('F7 and the line says only the newest 500 are loaded and where the rest are', pg.locator('#adm_f_n').inner_text() == 'Type part of a message or an email to find one. Only the newest 500 of 520 are loaded here. The rest are in Supabase, Table Editor, feedback.', pg.locator('#adm_f_n').inner_text())
    check('F7 500 rows are in the box, the newest at the top', pg.locator('#adm_f_list .ad-f').count() == 500 and pg.locator('#adm_f_list .ad-f').first.locator('.ad-fm').inner_text() == 'Message number 520 about the quiz')
    m = pg.evaluate("(()=>{const l=document.getElementById('adm_f_list'),c=getComputedStyle(l);return {h:l.clientHeight,sh:l.scrollHeight,ov:c.overflowY,mh:c.maxHeight,doc:document.documentElement.scrollHeight}})()")
    check('F7 the list is a scroll box of fixed height, so the page does not grow with every message', m['ov'] == 'auto' and 380 <= m['h'] <= 470 and m['sh'] > m['h'] * 5, m)
    pg.evaluate("document.getElementById('adm_f_list').scrollTop=900"); w(pg, 150)
    check('F7 setup: the box is scrolled down', pg.evaluate("document.getElementById('adm_f_list').scrollTop") > 500)
    pg.fill('#adm_q_f', 'number 5'); w(pg, 300)
    want = sum(1 for r in fake.feedback[-500:] if all(x in ' '.join([r['message'], r['email'] or '', r['page'] or '']).lower() for x in ['number', '5']))
    check('F7 a search runs over all 500 loaded messages (every typed word has to be in the row)', 0 < want < 500 and pg.locator('#adm_f_n').inner_text().startswith(f'{want} of 500 match.') and pg.locator('#adm_f_list .ad-f').count() == want, (want, pg.locator('#adm_f_n').inner_text(), pg.locator('#adm_f_list .ad-f').count()))
    check('F7 and the box scrolls back to the top for the new list', pg.evaluate("document.getElementById('adm_f_list').scrollTop") == 0)
    ctx.close()

    # feedback.sql has not been run yet: the rest of the page works and the box says what to do
    fake = world(rows=False); fake.fb_sql = False
    ctx, pg, errs = admin_page(b, D, fake)
    t = ' '.join(pg.locator('#adm_fb').inner_text().split())
    check('F7 before feedback.sql is run, the box says how to turn it on', t == 'Feedback Feedback isn’t turned on yet. Run supabase/feedback.sql in the Supabase SQL Editor, then tap Refresh.', t)
    check('F7 and the rest of the Admin page works as before', pg.locator('#main .ad-s').count() == 6 and 'Waitlist (1)' in box_titles(pg) and pg.locator('#adm_a_list .ad-a').count() == 1 and pg.locator('#adm_w_list .ad-w').count() == 1, box_titles(pg))
    check('F7 and the page itself shows no error line', pg.locator('#main .inf').count() == 0 and errs == [], (pg.locator('#main .inf').count(), errs))
    fake.fb_sql = True; fake.add_feedback('Now it works', None, 'Home', minutes_ago=1)
    pg.click('[data-act="admload"]'); w(pg, 1000)
    check('F7 after the SQL is run, Refresh turns it on (no page reload needed)', box_titles(pg)[0] == 'Feedback (1)' and len(fb_rows(pg)) == 1 and 'turned on' not in pg.locator('#adm_fb').inner_text(), pg.locator('#adm_fb').inner_text())
    # the messages cannot be loaded: a short error, everything else is fine, and Refresh recovers
    fake.fb_fail = True
    pg.click('[data-act="admload"]'); w(pg, 1000)
    check('F7 when the messages cannot be loaded the box says so and the page stays up', pg.locator('#adm_fb .inf').inner_text() == 'Couldn’t load the feedback. Please try again.' and pg.locator('#main .ad-s').count() == 6 and pg.locator('#adm_w_list .ad-w').count() == 1, pg.locator('#adm_fb').inner_text())
    fake.fb_fail = False
    pg.click('[data-act="admload"]'); w(pg, 1000)
    check('F7 and the next Refresh brings the messages back', pg.locator('#adm_fb .inf').count() == 0 and len(fb_rows(pg)) == 1)
    # logging out removes everything from memory
    pg.fill('#adm_q_f', 'works'); w(pg, 200)
    pg.evaluate("act('logout')"); w(pg, 900)
    mem = pg.evaluate("({f:ADMF,q:ADMQ.f,no:ADMFNO,err:ADMFERR})")
    check('F7 logging out forgets the messages and the search text', mem == {'f': None, 'q': '', 'no': False, 'err': ''}, mem)
    ctx.close()

    # a person who is not an admin never gets the box, even if they try the action
    fake = world()
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, 'plain@example.com', state=dict(APP, tab='Admin'))
    w(pg, 800)
    check('F7 a person who is not an admin is sent away from the Admin page and sees no feedback', pg.evaluate("S.tab") != 'Admin' and pg.locator('#adm_fb').count() == 0 and 'kid@school' not in pg.evaluate("document.body.innerText") and len(AFC(fake)) == 0, (pg.evaluate("S.tab"), len(AFC(fake))))
    pg.evaluate("admFeedLoad()"); w(pg, 400)
    check('F7 and the page code itself does not ask for them either', len(AFC(fake)) == 0 and pg.evaluate("ADMF") is None)
    ctx.close()
    # a person who only thinks they are an admin (an old hint on this device) is refused by the database
    fake = world()
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, 'fake.admin@example.com', state=dict(APP, tab='Admin'), adm=True)
    w(pg, 1000)
    check('F7 the database refuses the messages to anyone not on the admin list, and the page shows none', pg.evaluate("ADMF") is None and 'kid@school' not in pg.evaluate("document.body.innerText") and pg.evaluate("S.tab") != 'Admin', (pg.evaluate("S.tab"), pg.evaluate("ADMF")))
    ctx.close()

    # ---------- F8: the admin cannot send feedback while looking at the student view ----------
    fake = world()
    ctx, pg, errs = admin_page(b, D, fake, state=dict(APP, tab='Admin'))
    pg.click('#main [data-act="uvon"]'); w(pg, 700)
    tab(pg, 'School')
    check('F8 in the student view the page looks like the student\'s, with the quiet link', pg.locator('#main .fbl [data-act="feedback"]').count() == 1)
    n0 = len(FBC(fake))
    pg.click('#main .fbl [data-act="feedback"]'); w(pg, 400)
    check('F8 but pressing it does nothing in the student view, and sends nothing', pg.evaluate("S.stage") == 'app' and len(FBC(fake)) == n0 and len(fake.feedback) == 4, (pg.evaluate("S.stage"), len(FBC(fake)) - n0))
    ctx.close()

    # ---------- F9: layout at five widths, light and dark ----------
    for vw, vh in [(320, 640), (390, 844), (768, 1024), (1024, 768), (1440, 900)]:
        for scheme in ['light', 'dark']:
            fake = gworld()
            ctx, pg, errs = newpage(b, {'width': vw, 'height': vh}, fake, state=dict(APP, tab='School', theme=scheme), scheme=scheme, dsf=1)
            w(pg, 400)
            pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); w(pg, 200)
            link = pg.evaluate("(()=>{const l=document.querySelector('#main .fbl'),bn=document.getElementById('bn');if(!l)return null;const r=l.getBoundingClientRect(),b=getComputedStyle(bn).display!=='none'?bn.getBoundingClientRect().top:innerHeight,cx=r.left+r.width/2,cy=r.top+r.height/2,e=document.elementFromPoint(cx,cy);return {bottom:r.bottom,barTop:b,vis:!!e&&!!e.closest('.fbl'),left:r.left,right:r.right}})()")
            check(f'F9 {vw}px {scheme}: the quiet link is in view above the bottom bar when scrolled to the end', link and link['vis'] and link['bottom'] <= link['barTop'] + 0.5 and link['left'] >= 0 and link['right'] <= vw, link)
            pg.evaluate("act('feedback')"); w(pg, 300)
            fill_fb(pg, 'A longer message to see how the form looks when it has some words in it, on one line and then another.', 'someone@example.com')
            sw = pg.evaluate(SW); bt = pg.evaluate("(()=>{const r=document.querySelector('[data-act=dofb]').getBoundingClientRect(),m=document.getElementById('f_msg').getBoundingClientRect();return {l:r.left,r:r.right,w:r.width,mr:m.right,ml:m.left,mw:m.width}})()")
            check(f'F9 {vw}px {scheme}: the form fits the screen (no sideways scroll), the boxes sit inside the margins and are at least 16px type (so a phone does not zoom in)', sw['sw'] <= sw['iw'] and bt['l'] >= 0 and bt['r'] <= vw and bt['ml'] >= 16 and vw - bt['mr'] >= 16 and bt['mw'] >= 200 and pg.evaluate("parseFloat(getComputedStyle(document.getElementById('f_msg')).fontSize)") >= 16 and pg.evaluate("parseFloat(getComputedStyle(document.getElementById('f_mail')).fontSize)") >= 16, (sw, bt))
            if vw in (390, 1440) or (vw == 320 and scheme == 'light'):
                pg.screenshot(path=f'{SP}/shots/feedback_form_{vw}_{scheme}.png')
            ctx.close()
    # the Admin box with very long unbroken text
    for vw, vh in [(320, 640), (390, 844), (768, 1024), (1440, 900)]:
        for scheme in ['light', 'dark']:
            fake = world(rows=False)
            fake.add_feedback('Supercalifragilistic' * 20, ('long' * 50) + '@' + ('d' * 40) + '.example.com', 'Welcome 3', minutes_ago=3)
            fake.add_feedback('short one', None, 'Search', minutes_ago=2)
            ctx, pg, errs = admin_page(b, {'width': vw, 'height': vh}, fake, state=dict(APP, tab='Admin', theme=scheme), scheme=scheme)
            sw = pg.evaluate(SW)
            lw = pg.evaluate("(()=>{const l=document.getElementById('adm_f_list');return {cw:l.clientWidth,sw:l.scrollWidth}})()")
            check(f'F9 {vw}px {scheme}: the Admin Feedback box holds a very long message and email without sideways scroll', sw['sw'] <= sw['iw'] and lw['sw'] <= lw['cw'], (sw, lw))
            if vw in (390, 1440) and scheme == 'dark' or vw == 320 and scheme == 'light':
                pg.screenshot(path=f'{SP}/shots/feedback_admin_{vw}_{scheme}.png')
            ctx.close()

    # ---------- F10: the SQL file, the page and the pretend service agree ----------
    SQL = open(REPO + '/supabase/feedback.sql', encoding='utf-8').read()
    check('F10 supabase/feedback.sql holds no email address and no key', not re.findall(r'[A-Za-z0-9._+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}', SQL) and 'eyJ' not in SQL and 'service_role' not in SQL.replace('--', ''))
    check('F10 it makes the table and both functions with the names and argument names the page uses', all(x in SQL for x in ['public.feedback', 'function public.submit_feedback(p_message text, p_email text default null, p_page text default null)', 'function public.admin_feedback()']) and all(x in HTML for x in ['/rest/v1/rpc/submit_feedback', 'p_message:msg', 'p_email:mail||null', 'p_page:FBPAGE||null', '/rest/v1/rpc/admin_feedback']))
    check('F10 it never lets visitors read or change the table, and only an admin may read it', 'revoke all on public.feedback from anon, authenticated' in SQL and 'revoke all on function public.admin_feedback() from public, anon' in SQL and 'grant execute on function public.admin_feedback() to authenticated' in SQL and 'public.is_admin()' in SQL)
    check('F10 the messages the database gives are the sentences the page shows when it does not check first', all(x in SQL for x in ['Write a few words first.', 'That message is too long. Keep it under 2000 characters.', 'Feedback is busy right now. Please try again in a few minutes.']))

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
