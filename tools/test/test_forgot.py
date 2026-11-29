"""
Tests for Forgot password: the link on the Log in screen, the code the project emails, and choosing a new password.

How it works on the page: the Log in screen has a Forgot password? link (online accounts only). It opens a screen with one
email box. Send me a code asks the project to email a code (POST /auth/v1/recover; the project answers the same way for every
address). Then one screen takes the code and the new password twice. Save password checks the code
(POST /auth/v1/verify, type recovery), which gives back a login, and uses that login to save the new password
(PUT /auth/v1/user). The person ends up logged in. Everything is checked on the page first, so a typing mistake never uses
up the one-time code, and if the project refuses the password after the code was accepted, the screen only asks for the
password again.

What this covers:
  R1  the whole trip, on a phone and on a computer
  R2  where the link shows (Log in only, online accounts only)
  R3  the email step: bad and unknown addresses, the flood limit, server and network trouble, double clicks
  R4  the code step: mistakes caught on the page, wrong and old codes, spaces and dashes, other code lengths, Enter
  R5  a password the project refuses after a good code
  R6  typing the password the account already has
  R7  send a new code, use a different email, the Log in link
  R8  reload, the browser Back and Forward buttons, opening the link again
  R9  afterwards: old password refused, new one works, quiz answers, admin, organizer, unconfirmed account
  R10 nothing secret is kept, and which calls carry which keys
  R11 leftover screens with nothing to do
  R12 a login from the code that ran out
  R13 looks: phone, small phone and computer, light and dark

It runs the real page in headless Chromium against the pretend Supabase in fake_sb.py. Run it from the repo folder:
    python3 tools/test/test_forgot.py
"""
import json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE, KEY

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8781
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
APP0 = {'stage': 'app', 'tab': 'School', 'seen': True, 'done': False, 'theme': 'light', 'ans': {}}
APPD = {'stage': 'app', 'tab': 'School', 'seen': True, 'done': True, 'theme': 'light', 'ans': ANS}
EMAIL = 'mia@example.com'
OLD = 'oldpass1'
NEW = 'brandnew1'
D = {'width': 1440, 'height': 900}
P = {'width': 390, 'height': 844}
SP5 = {'width': 320, 'height': 640}
WRONG = 'That code didn’t work. Check it, or ask for a new one below.'
NEEDCODE = 'Type the code from the email. It’s made of numbers only.'
FLOOD = 'Too many tries right now. Wait a minute and try again.'
NONET = 'Can’t reach the server. Check your internet and try again.'
SOMETHING = 'Something went wrong. Please try again.'


def newpage(b, vp, fake, state=None, visit=True, scheme='light', local=False):
    mob = vp['width'] < 500
    ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, color_scheme=scheme)
    js = "try{if(!sessionStorage.getItem('__seed')){sessionStorage.setItem('__seed','1');"
    if state is not None: js += "localStorage.setItem('bl.state',%s);" % json.dumps(json.dumps(state))
    if visit: js += "sessionStorage.setItem('bl.visit','1');"
    ctx.add_init_script(js + "}}catch(e){}")
    ctx.route(SBRE, fake.handler)
    if local:
        ctx.route('**/local.html', lambda route, request: route.fulfill(status=200, content_type='text/html', body=HTML_LOCAL))
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    pg.on('dialog', lambda d: d.accept())
    all_errs.append(errs)
    pg.goto(LOCAL if local else URL); pg.wait_for_timeout(500)
    return ctx, pg, errs

w = lambda pg, ms=250: pg.wait_for_timeout(ms)
def txt(pg, sel='#full'): return pg.locator(sel).inner_text()
def stage(pg): return pg.evaluate("S.stage")
def err(pg):
    # the red message above the button; '' when the screen has none
    loc = pg.locator('#full .err')
    return loc.first.inner_text().strip() if loc.count() else ''
def store(pg, k): return json.loads(pg.evaluate(f"localStorage.getItem('{k}')") or 'null')
def everything(pg): return json.dumps(pg.evaluate("Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)]))"))
def add_mia(fake, email=EMAIL, quiz=True, **meta):
    m = {'name': 'Mia Rivera', 'role': 'Student', 'provider': False, 'org': ''}
    m.update(meta)
    uid = fake.add_user(email, OLD, m)
    if quiz: fake.profiles[uid]['quiz_answers'] = ANS
    return uid
def to_login(b, vp, fake, scheme='light', local=False, state=APP0):
    """A guest at the account step opens the Log in form."""
    ctx, pg, errs = newpage(b, vp, fake, state, scheme=scheme, local=local)
    if stage(pg) == 'auth':
        pg.click('#full [data-act="login"]'); w(pg)
    return ctx, pg, errs
def to_email_step(b, vp, fake, email=EMAIL, scheme='light'):
    """From the Log in form, with the email typed there, to the Forgot password screen (the email box)."""
    ctx, pg, errs = to_login(b, vp, fake, scheme)
    pg.fill('#a_email', email)
    pg.click('#full [data-act="forgot"]'); w(pg)
    return ctx, pg, errs
def ask_code(pg, email=None, press=False):
    if email is not None: pg.fill('#f_email', email)
    if press: pg.press('#f_email', 'Enter')
    else: pg.click('[data-act="dofp"]')
    w(pg, 800)
def to_code_step(b, vp, fake, email=EMAIL, scheme='light'):
    """All the way to the code and new password boxes."""
    ctx, pg, errs = to_email_step(b, vp, fake, email, scheme)
    ask_code(pg)
    return ctx, pg, errs
def finish(pg, code, p1=NEW, p2=None, press=False, wait=1200):
    if code is not None: pg.fill('#f_code', code)
    pg.fill('#p_new', p1); pg.fill('#p_new2', p1 if p2 is None else p2)
    if press: pg.press('#p_new2', 'Enter')
    else: pg.click('[data-act="dofpsave"]')
    w(pg, wait)
def verifies(fake): return fake.calls('POST', '/auth/v1/verify')
def puts(fake): return fake.calls('PUT', '/auth/v1/user')
def recovers(fake): return fake.calls('POST', '/auth/v1/recover')
def section(fn):
    try:
        fn()
    except Exception as e:
        check(f'{fn.__name__} CRASHED', False, repr(e)[:400])


def run(b):
    # ---------- R1: the whole trip ----------
    def r1_flow():
        for label, vp in (('phone', P), ('desktop', D)):
            fake = Fake(); uid = add_mia(fake)
            ctx, pg, errs = to_login(b, vp, fake)
            link = pg.locator('#full [data-act="forgot"]')
            check(f'R1 {label}: the Log in screen has a Forgot password? link', link.count() == 1 and link.inner_text().strip() == 'Forgot password?')
            pos = pg.evaluate("(()=>{const a=document.getElementById('a_pw').getBoundingClientRect(),f=document.querySelector('#full [data-act=forgot]').getBoundingClientRect(),l=document.querySelector('#full [data-act=dologin]').getBoundingClientRect();return [a.bottom<=f.top+1,f.bottom<=l.top+1]})")
            check(f'R1 {label}: it sits under the password box and above the Log in button', pos == [True, True], pos)
            pg.fill('#a_email', EMAIL)
            pg.click('#full [data-act="forgot"]'); w(pg)
            check(f'R1 {label}: the link opens the Forgot password screen with the typed email already in the box', stage(pg) == 'forgot' and pg.input_value('#f_email') == EMAIL and 'Forgot your password?' in txt(pg), [stage(pg), txt(pg)[:80]])
            check(f'R1 {label}: opening it logs nobody in and sends nothing', recovers(fake) == [] and fake.calls('POST', '/auth/v1/token') == [] and pg.evaluate("[S.me,SBS]") == [None, None])
            check(f'R1 {label}: there is a Back link and no skip', pg.locator('#full [data-act="back2"]').count() == 1 and 'skip' not in txt(pg).lower())
            ask_code(pg)
            rc = recovers(fake)
            check(f'R1 {label}: Send me a code asks the project for a code, with the address, the publishable key only and no login', len(rc) == 1 and rc[0]['body'] == {'email': EMAIL} and rc[0]['auth'] is None, rc)
            check(f'R1 {label}: the screen now says Check your email and names the address', stage(pg) == 'forgot' and 'Check your email' in txt(pg) and pg.locator('#full b', has_text=EMAIL).count() == 1, txt(pg)[:120])
            check(f'R1 {label}: it says “if” the address has an account, because the project never says which', 'has an account, we sent it a code' in txt(pg), txt(pg)[:200])
            check(f'R1 {label}: the project emailed exactly one code', [(k, e) for k, e, c in fake.emails] == [('recovery', EMAIL)], fake.emails)
            inp = pg.locator('#f_code')
            check(f'R1 {label}: the code box is for numbers and lets the phone offer the emailed code', inp.get_attribute('inputmode') == 'numeric' and inp.get_attribute('autocomplete') == 'one-time-code')
            check(f'R1 {label}: the password boxes ask the browser for a new password and know the email', pg.locator('#p_new').get_attribute('autocomplete') == 'new-password' and pg.locator('#p_new2').get_attribute('autocomplete') == 'new-password' and pg.locator('input[autocomplete="username"]').get_attribute('value') == EMAIL)
            check(f'R1 {label}: still nobody is logged in and the app cannot be reached', pg.evaluate("[S.me,SBS]") == [None, None] and pg.locator('#main').inner_text().strip() == '')
            code = fake.rcodes[EMAIL]
            finish(pg, code)
            vs = verifies(fake); ps = puts(fake)
            check(f'R1 {label}: the code is checked with type recovery, with the address and no login', len(vs) == 1 and vs[0]['body'] == {'type': 'recovery', 'email': EMAIL, 'token': code} and vs[0]['auth'] is None, vs)
            check(f'R1 {label}: the new password is saved with the login the code gave, and nothing else is sent', len(ps) == 1 and ps[0]['body'] == {'password': NEW} and ps[0]['auth'] == 'Bearer ' + (store(pg, 'bl.sb') or {}).get('access', '?'), [ps, store(pg, 'bl.sb')])
            check(f'R1 {label}: the project has the new password now', fake.users[EMAIL]['pw'] == NEW and fake.pw_changes == [EMAIL])
            check(f'R1 {label}: the person is logged in and sees a Password saved panel', stage(pg) == 'forgot' and 'Password saved' in txt(pg) and pg.evaluate("S.me") == EMAIL and (store(pg, 'bl.sb') or {}).get('email') == EMAIL, [stage(pg), txt(pg)[:100]])
            check(f'R1 {label}: the panel names the account and has one Continue button', pg.locator('#full b', has_text=EMAIL).count() == 1 and pg.locator('#full [data-act="fpdone"]').count() == 1 and pg.locator('#full [data-act="dofpsave"]').count() == 0)
            pg.click('#full [data-act="fpdone"]'); w(pg, 900)
            check(f'R1 {label}: Continue goes to Home, with the quiz answers from the account', pg.evaluate("[S.stage,S.tab,S.done]") == ['app', 'Home', True] and pg.evaluate("S.ans.school") == 'The Village School', pg.evaluate("[S.stage,S.tab,S.done]"))
            check(f'R1 {label}: no page errors and no broken fake rules', errs == [] and fake.violations == [], [errs[:2], fake.violations])
            ctx.close()
    section(r1_flow)

    # ---------- R2: where the link shows ----------
    def r2_link():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_login(b, P, fake)
        pg.click('#full [data-act="signup"]'); w(pg)
        check('R2 the Create your account form has no Forgot password? link', stage(pg) == 'signup' and pg.locator('[data-act="forgot"]').count() == 0)
        pg.click('#full [data-act="login"]'); w(pg)
        check('R2 the Log in form does', stage(pg) == 'login' and pg.locator('#full [data-act="forgot"]').count() == 1)
        pg.click('#full [data-act="forgot"]'); w(pg)
        check('R2 the link does not log in or submit the form', stage(pg) == 'forgot' and fake.calls('POST', '/auth/v1/token') == [])
        ctx.close()
        fake = Fake()
        ctx, pg, errs = to_login(b, P, fake, local=True)
        check('R2 device-only mode (no online accounts): the Log in form has no Forgot password? link', stage(pg) == 'login' and pg.locator('[data-act="forgot"]').count() == 0, stage(pg))
        pg.evaluate("act('forgot')"); w(pg)
        check('R2 device-only mode: calling it directly does nothing', stage(pg) == 'login')
        pg.evaluate("act('dofp')"); pg.evaluate("act('dofpsave')"); pg.evaluate("act('fpresend')"); w(pg)
        check('R2 device-only mode: nothing is sent', fake.log == [], fake.log)
        ctx.close()
    section(r2_link)

    # ---------- R3: the email step ----------
    def r3_email():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_email_step(b, P, fake, 'not-an-email')
        ask_code(pg)
        check('R3 an address that is not an email is caught on the page, with nothing sent', stage(pg) == 'forgot' and err(pg) == 'Enter the email you signed up with.' and recovers(fake) == [], [err(pg), len(recovers(fake))])
        check('R3 what was typed stays in the box', pg.input_value('#f_email') == 'not-an-email')
        ask_code(pg, '')
        check('R3 an empty box is caught too', err(pg) == 'Enter the email you signed up with.' and recovers(fake) == [])
        ask_code(pg, 'nobody@example.com')
        check('R3 an address with no account gets the very same next screen (the page never says whether an account exists)', stage(pg) == 'forgot' and 'Check your email' in txt(pg) and 'nobody@example.com' in txt(pg) and 'no account' not in txt(pg).lower() and "doesn’t" not in txt(pg).lower(), txt(pg)[:200])
        check('R3 and nothing was emailed to it', fake.emails == [] and len(recovers(fake)) == 1)
        ctx.close()
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_email_step(b, P, fake, '  MIA@Example.COM ')
        ask_code(pg)
        check('R3 capital letters and spaces are cleaned up before sending', recovers(fake)[0]['body'] == {'email': EMAIL} and fake.emails and fake.emails[0][1] == EMAIL, recovers(fake))
        ctx.close()
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_email_step(b, P, fake)
        fake.recover_wait = True
        ask_code(pg)
        check('R3 asking again too soon gets the plain “wait a minute” message, and stays on the email box', stage(pg) == 'forgot' and err(pg) == FLOOD and not pg.evaluate("S.fpmail") and fake.emails == [], [err(pg), pg.evaluate("S.fpmail")])
        fake.recover_wait = False
        for mode, want in (('net', NONET), ('500', SOMETHING), ('429', FLOOD)):
            fake.fail = mode
            ask_code(pg)
            check(f'R3 server trouble ({mode}) gives a plain message, keeps the email box and the typed address', stage(pg) == 'forgot' and err(pg) == want and pg.input_value('#f_email') == EMAIL and pg.locator('[data-act="dofp"]').is_enabled() and not pg.evaluate("S.fpmail"), [stage(pg), err(pg)])
        fake.fail = None
        ask_code(pg, press=True)
        check('R3 and when it is back, pressing Enter in the box sends the code', 'Check your email' in txt(pg) and len(fake.emails) == 1, [txt(pg)[:80], fake.emails])
        ctx.close()
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_email_step(b, P, fake)
        pg.dblclick('[data-act="dofp"]'); w(pg, 900)
        check('R3 a double click asks for one code, not two', len(recovers(fake)) == 1 and len(fake.emails) == 1, [len(recovers(fake)), fake.emails])
        ctx.close()
    section(r3_email)

    # ---------- R4: the code step ----------
    def r4_code():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]
        pg.fill('#p_new', NEW); pg.fill('#p_new2', NEW)
        pg.click('[data-act="dofpsave"]'); w(pg, 300)
        check('R4 no code typed: caught on the page', err(pg) == NEEDCODE, err(pg))
        pg.fill('#f_code', '123'); pg.click('[data-act="dofpsave"]'); w(pg, 300)
        check('R4 a code that is too short is caught on the page', err(pg) == NEEDCODE, err(pg))
        pg.fill('#f_code', 'abcdef'); pg.click('[data-act="dofpsave"]'); w(pg, 300)
        check('R4 letters do not count as a code', err(pg) == NEEDCODE, err(pg))
        pg.fill('#f_code', code); pg.fill('#p_new', 'abc'); pg.fill('#p_new2', 'abc'); pg.click('[data-act="dofpsave"]'); w(pg, 300)
        check('R4 a password under 6 characters is caught on the page', err(pg) == 'Choose a new password of 6+ characters.', err(pg))
        pg.fill('#p_new', NEW); pg.fill('#p_new2', ''); pg.click('[data-act="dofpsave"]'); w(pg, 300)
        check('R4 an empty second password box is caught', err(pg) == 'Type the new password again.', err(pg))
        pg.fill('#p_new2', NEW + 'x'); pg.click('[data-act="dofpsave"]'); w(pg, 300)
        check('R4 two passwords that differ are caught', err(pg) == 'The two passwords don’t match.', err(pg))
        check('R4 none of those mistakes used up the code: the project was not asked to check it', verifies(fake) == [] and puts(fake) == [] and fake.rcodes.get(EMAIL) == code, [len(verifies(fake)), fake.rcodes])
        check('R4 and what was typed is still in the boxes', pg.input_value('#f_code') == code and pg.input_value('#p_new') == NEW)
        pg.fill('#p_new2', NEW)
        # Show passwords flips both boxes and keeps the text
        pg.click('#full [data-act="showpw"]'); w(pg, 150)
        t1 = pg.evaluate("[document.getElementById('p_new').type,document.getElementById('p_new2').type,document.querySelector('#full [data-act=showpw]').textContent.trim(),document.getElementById('p_new').value]")
        pg.click('#full [data-act="showpw"]'); w(pg, 150)
        t2 = pg.evaluate("[document.getElementById('p_new').type,document.getElementById('p_new2').type,document.querySelector('#full [data-act=showpw]').textContent.trim()]")
        check('R4 Show passwords shows both boxes and keeps what was typed, and Hide passwords puts them back', t1 == ['text', 'text', 'Hide passwords', NEW] and t2 == ['password', 'password', 'Show passwords'], [t1, t2])
        pg.click('[data-act="dofpsave"]'); w(pg, 1200)
        check('R4 with everything right it works', 'Password saved' in txt(pg) and fake.users[EMAIL]['pw'] == NEW, [stage(pg), err(pg)])
        check('R4 the code can be used only once', EMAIL not in fake.rcodes)
        ctx.close()

        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]; wrong = '000000' if code != '000000' else '111111'
        finish(pg, wrong)
        check('R4 a wrong code says so in plain words and stays on the screen', stage(pg) == 'forgot' and err(pg) == WRONG and 'Check your email' in txt(pg), [stage(pg), err(pg)])
        check('R4 what was typed is still in the boxes, and the button works again', pg.input_value('#f_code') == wrong and pg.input_value('#p_new') == NEW and pg.input_value('#p_new2') == NEW and pg.locator('[data-act="dofpsave"]').is_enabled())
        check('R4 a wrong code saved nothing and logged nobody in', puts(fake) == [] and fake.users[EMAIL]['pw'] == OLD and pg.evaluate("[S.me,SBS]") == [None, None])
        check('R4 a wrong code is asked about only once (not retried under another name)', [c['body']['type'] for c in verifies(fake)] == ['recovery'], [c['body'] for c in verifies(fake)])
        fake.rcode_old.add(EMAIL)
        finish(pg, code)
        check('R4 a code that has run out says the same plain thing', err(pg) == WRONG and puts(fake) == [], err(pg))
        fake.rcode_old.discard(EMAIL)
        finish(pg, code[:3] + ' ' + code[3:])
        check('R4 a space in the middle of the code (as in some email apps) is ignored', 'Password saved' in txt(pg), [stage(pg), err(pg)])
        ctx.close()

        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]
        finish(pg, ' ' + code[:3] + '-' + code[3:] + ' ')
        check('R4 a dash and spaces around the code are ignored', 'Password saved' in txt(pg), [stage(pg), err(pg)])
        ctx.close()

        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        finish(pg, fake.rcodes[EMAIL], press=True)
        check('R4 pressing Enter in the last box saves the password', 'Password saved' in txt(pg) and fake.users[EMAIL]['pw'] == NEW, [stage(pg), err(pg)])
        ctx.close()

        fake = Fake(); fake.code_len = 8; add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]
        check('R4 the pretend project is set to 8-digit codes', len(code) == 8, code)
        finish(pg, code[:6])
        check('R4 six digits of an eight-digit code are refused by the project and the person is told', err(pg) == WRONG and puts(fake) == [], err(pg))
        finish(pg, code)
        check('R4 an eight-digit code works', 'Password saved' in txt(pg), [stage(pg), err(pg)])
        ctx.close()

        fake = Fake(); fake.verify_types = ('email',); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        finish(pg, fake.rcodes[EMAIL])
        check('R4 a project that does not know the type “recovery” is retried once with “email” and works', 'Password saved' in txt(pg) and [c['body']['type'] for c in verifies(fake)] == ['recovery', 'email'], [stage(pg), [c['body'] for c in verifies(fake)]])
        ctx.close()

        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]
        for mode, want in (('net', NONET), ('500', SOMETHING), ('429', FLOOD)):
            fake.fail = mode
            finish(pg, code)
            check(f'R4 server trouble ({mode}) gives a plain message and keeps the screen and what was typed', stage(pg) == 'forgot' and err(pg) == want and pg.input_value('#f_code') == code and pg.locator('[data-act="dofpsave"]').is_enabled(), [stage(pg), err(pg)])
        fake.fail = None
        finish(pg, code)
        check('R4 and when it is back the same code still works', 'Password saved' in txt(pg), [stage(pg), err(pg)])
        ctx.close()

        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        pg.fill('#f_code', fake.rcodes[EMAIL]); pg.fill('#p_new', NEW); pg.fill('#p_new2', NEW)
        pg.dblclick('[data-act="dofpsave"]'); w(pg, 1400)
        check('R4 a double click on Save password checks the code once and saves once', len(verifies(fake)) == 1 and len(puts(fake)) == 1, [len(verifies(fake)), len(puts(fake))])
        ctx.close()
    section(r4_code)

    # ---------- R5: the project refuses the password after a good code ----------
    def r5_refused():
        fake = Fake(); fake.min_pw = 8; add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]
        finish(pg, code, 'sixsix6')
        check('R5 a password the project refuses (too short for its rules) shows the project’s own words', stage(pg) == 'forgot' and err(pg) == 'Password should be at least 8 characters.', [stage(pg), err(pg)])
        check('R5 the code was accepted and is used up, so the code box is gone and the screen says so', pg.locator('#f_code').count() == 0 and 'Your code worked' in txt(pg) and 'Choose a new password' in txt(pg), txt(pg)[:200])
        check('R5 there is no send a new code link now, and nobody is logged in', pg.locator('[data-act="fpresend"]').count() == 0 and pg.evaluate("[S.me,SBS]") == [None, None] and fake.users[EMAIL]['pw'] == OLD)
        check('R5 the code was checked once', len(verifies(fake)) == 1 and EMAIL not in fake.rcodes, [len(verifies(fake)), fake.rcodes])
        finish(pg, None, 'longerpass1')
        ps = puts(fake)
        check('R5 a better password saves without asking for the code again', 'Password saved' in txt(pg) and fake.users[EMAIL]['pw'] == 'longerpass1' and len(verifies(fake)) == 1, [stage(pg), err(pg), len(verifies(fake))])
        check('R5 both tries to save used the same login from the one code', len(ps) == 2 and ps[0]['auth'] == ps[1]['auth'] and ps[0]['auth'], ps)
        check('R5 the person is logged in', pg.evaluate("S.me") == EMAIL and (store(pg, 'bl.sb') or {}).get('email') == EMAIL)
        ctx.close()
        # the network drops while saving: the same thing, the code is not asked for again
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]
        orig = fake.handler
        def flaky(route, request):
            if request.method == 'PUT' and '/auth/v1/user' in request.url and not flaky.once:
                flaky.once = True
                return route.abort('failed')
            return orig(route, request)
        flaky.once = False
        pg.context.unroute(SBRE); pg.context.route(SBRE, flaky)
        finish(pg, code)
        check('R5 if the connection drops while saving, the person is told and the screen keeps going without the code box', err(pg) == NONET and pg.locator('#f_code').count() == 0 and fake.users[EMAIL]['pw'] == OLD, [err(pg), pg.locator('#f_code').count()])
        finish(pg, None)
        check('R5 and trying again saves it (one code check in all)', 'Password saved' in txt(pg) and len(verifies(fake)) == 1, [stage(pg), err(pg), len(verifies(fake))])
        ctx.close()
    section(r5_refused)

    # ---------- R6: the password the account already has ----------
    def r6_same():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        finish(pg, fake.rcodes[EMAIL], OLD)
        check('R6 typing the password the account already has counts as saved (the code proved the address)', 'Password saved' in txt(pg) and pg.evaluate("S.me") == EMAIL, [stage(pg), err(pg)])
        check('R6 and nothing changed in the project', fake.pw_changes == [] and fake.users[EMAIL]['pw'] == OLD)
        pg.click('#full [data-act="fpdone"]'); w(pg, 800)
        check('R6 Continue goes to Home', pg.evaluate("[S.stage,S.tab]") == ['app', 'Home'])
        ctx.close()
    section(r6_same)

    # ---------- R7: send a new code, use a different email, Log in ----------
    def r7_more():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        first = fake.rcodes[EMAIL]
        pg.click('#full [data-act="fpresend"]'); w(pg, 800)
        check('R7 Send a new code emails a new code', [k for k, e, c in fake.emails] == ['recovery', 'recovery'] and fake.emails[1][2] != first, fake.emails)
        note = pg.locator('#full .inf').inner_text()
        check('R7 the page says a new code was sent and the old one stops working', f'If {EMAIL} has an account, we sent a new code.' in note and 'old one no longer works' in note, note)
        rs = recovers(fake)
        check('R7 the request names the address and has no login', len(rs) == 2 and rs[1]['body'] == {'email': EMAIL} and rs[1]['auth'] is None, rs)
        finish(pg, first)
        check('R7 the old code is refused', err(pg) == WRONG and puts(fake) == [], err(pg))
        fake.recover_wait = True
        pg.click('#full [data-act="fpresend"]'); w(pg, 700)
        check('R7 asking again too soon gets the plain “wait a minute” message and no new email', err(pg) == FLOOD and len(fake.emails) == 2, [err(pg), len(fake.emails)])
        fake.recover_wait = False
        pg.dblclick('#full [data-act="fpresend"]'); w(pg, 900)
        check('R7 a double click on send a new code sends one', len(fake.emails) == 3, len(fake.emails))
        finish(pg, fake.rcodes[EMAIL])
        check('R7 the newest code works', 'Password saved' in txt(pg), [stage(pg), err(pg)])
        ctx.close()
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake, 'typo@exmaple.com')
        pg.click('#full [data-act="fpchange"]'); w(pg, 500)
        check('R7 Use a different email goes back to the email box with the old address ready to fix', stage(pg) == 'forgot' and 'Forgot your password?' in txt(pg) and pg.input_value('#f_email') == 'typo@exmaple.com' and not pg.evaluate("S.fpmail"), [stage(pg), pg.evaluate("S.fpmail")])
        ask_code(pg, EMAIL)
        check('R7 the corrected address gets its own screen and code', 'Check your email' in txt(pg) and EMAIL in txt(pg) and fake.emails[-1][1] == EMAIL, fake.emails)
        finish(pg, fake.rcodes[EMAIL])
        check('R7 and it works', 'Password saved' in txt(pg) and store(pg, 'bl.sb')['email'] == EMAIL)
        ctx.close()
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_email_step(b, P, fake)
        pg.fill('#f_email', 'someone@else.org')
        pg.click('#full [data-act="fplogin"]'); w(pg, 500)
        check('R7 Remembered it? Log in goes back to the Log in form with the typed email in it', stage(pg) == 'login' and pg.input_value('#a_email') == 'someone@else.org', [stage(pg)])
        ctx.close()
    section(r7_more)

    # ---------- R8: reload, Back and Forward, opening the link again ----------
    def r8_nav():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]
        pg.reload(); w(pg, 800)
        check('R8 a reload keeps the person on the code screen, with the same address', stage(pg) == 'forgot' and 'Check your email' in txt(pg) and pg.locator('#full b', has_text=EMAIL).count() == 1, [stage(pg), txt(pg)[:80]])
        finish(pg, code)
        check('R8 the code still works after the reload', 'Password saved' in txt(pg) and fake.users[EMAIL]['pw'] == NEW, [stage(pg), err(pg)])
        ctx.close()
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        pg.go_back(); w(pg, 500)
        check('R8 the browser Back button goes to the Log in form, with the email still in it', stage(pg) == 'login' and pg.input_value('#a_email') == EMAIL, [stage(pg)])
        pg.go_forward(); w(pg, 500)
        check('R8 Forward comes back to the code screen', stage(pg) == 'forgot' and 'Check your email' in txt(pg), [stage(pg), txt(pg)[:60]])
        pg.click('#full [data-act="back2"]'); w(pg, 600)
        check('R8 the on-screen Back link does the same as the browser Back button', stage(pg) == 'login', stage(pg))
        n = len(recovers(fake))
        pg.click('#full [data-act="forgot"]'); w(pg, 500)
        check('R8 opening Forgot password again with the same address goes straight to the code screen, without a new email', stage(pg) == 'forgot' and 'Check your email' in txt(pg) and len(recovers(fake)) == n, [txt(pg)[:60], n, len(recovers(fake))])
        pg.go_back(); w(pg, 400)
        pg.fill('#a_email', 'other@example.com')
        pg.click('#full [data-act="forgot"]'); w(pg, 500)
        check('R8 opening it with a different address starts again at the email box, with that address in it', 'Forgot your password?' in txt(pg) and pg.input_value('#f_email') == 'other@example.com' and not pg.evaluate("S.fpmail"), [txt(pg)[:60], pg.evaluate("S.fpmail")])
        ctx.close()
    section(r8_nav)

    # ---------- R9: afterwards ----------
    def r9_after():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        finish(pg, fake.rcodes[EMAIL])
        pg.click('#full [data-act="fpdone"]'); w(pg, 800)
        pg.evaluate("act('logout')"); w(pg, 800)
        check('R9 after a reset the person can log out', pg.evaluate("[S.me,SBS]") == [None, None] and stage(pg) == 'auth', pg.evaluate("[S.me,S.stage]"))
        pg.click('#full [data-act="login"]'); w(pg)
        pg.fill('#a_email', EMAIL); pg.fill('#a_pw', OLD); pg.click('[data-act="dologin"]'); w(pg, 800)
        check('R9 the old password no longer works', stage(pg) == 'login' and err(pg) == 'Email or password is incorrect.', [stage(pg), err(pg)])
        pg.fill('#a_pw', NEW); pg.click('[data-act="dologin"]'); w(pg, 1000)
        check('R9 the new password does, and the person lands on Home', pg.evaluate("[S.stage,S.tab,S.me]") == ['app', 'Home', EMAIL], pg.evaluate("[S.stage,S.tab,S.me]"))
        ctx.close()
        # an admin lands on Admin
        fake = Fake(); add_mia(fake); fake.make_admin(EMAIL)
        ctx, pg, errs = to_code_step(b, D, fake)
        finish(pg, fake.rcodes[EMAIL])
        pg.click('#full [data-act="fpdone"]'); w(pg, 1200)
        check('R9 an admin who resets their password lands on Admin', pg.evaluate("[S.stage,S.tab]") == ['app', 'Admin'], pg.evaluate("[S.stage,S.tab]"))
        ctx.close()
        # an organizer goes straight Home
        fake = Fake(); add_mia(fake, quiz=False, role='Organizer', provider=True, org='Houston Robotics Club')
        ctx, pg, errs = to_code_step(b, D, fake)
        finish(pg, fake.rcodes[EMAIL])
        pg.click('#full [data-act="fpdone"]'); w(pg, 1000)
        check('R9 an organizer goes to Home with no quiz', pg.evaluate("[S.stage,S.tab]") == ['app', 'Home'] and 'Post an opportunity' in pg.locator('#main').inner_text(), pg.evaluate("[S.stage,S.tab]"))
        ctx.close()
        # an account that never took the quiz is sent to the quiz step
        fake = Fake(); add_mia(fake, quiz=False)
        ctx, pg, errs = to_code_step(b, P, fake)
        finish(pg, fake.rcodes[EMAIL])
        pg.click('#full [data-act="fpdone"]'); w(pg, 1000)
        check('R9 an account that never took the quiz goes to the quiz step', stage(pg) == 'prompt', stage(pg))
        ctx.close()
        # an account that never typed its sign-up code is confirmed by the reset code (the code proves the address)
        fake = Fake(); fake.confirm = True; add_mia(fake); fake.users[EMAIL]['confirmed'] = False
        ctx, pg, errs = to_code_step(b, P, fake)
        finish(pg, fake.rcodes[EMAIL])
        check('R9 an account that was never confirmed is confirmed by the code, and the person is logged in', 'Password saved' in txt(pg) and fake.users[EMAIL]['confirmed'] is True and pg.evaluate("S.me") == EMAIL, [stage(pg), err(pg)])
        ctx.close()
        # a person who was a guest here keeps their saved items, and the account answers win
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = newpage(b, P, fake, dict(APPD, saved={'v1': True}))
        pg.evaluate("act('login')"); w(pg)
        pg.fill('#a_email', EMAIL); pg.click('#full [data-act="forgot"]'); w(pg)
        ask_code(pg); finish(pg, fake.rcodes[EMAIL])
        pg.click('#full [data-act="fpdone"]'); w(pg, 1000)
        check('R9 what a guest saved on this device before is kept', pg.evaluate("[S.stage,S.tab]") == ['app', 'Home'] and pg.evaluate("!!S.saved.v1"), pg.evaluate("[S.stage,S.tab,JSON.stringify(S.saved)]"))
        ctx.close()
    section(r9_after)

    # ---------- R10: nothing secret is kept; which calls carry which keys ----------
    def r10_secrets():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        code = fake.rcodes[EMAIL]
        mid = everything(pg)
        check('R10 while the code screen is open only the address is kept on the device (not the code, not a password)', '"fpmail"' in json.dumps(store(pg, 'bl.state')) and EMAIL in mid and code not in mid and NEW not in mid, [code in mid])
        pg.fill('#f_code', code); pg.fill('#p_new', NEW); pg.fill('#p_new2', NEW)
        pg.evaluate("document.getElementById('p_new').dispatchEvent(new Event('input',{bubbles:true}))")
        check('R10 typing in the boxes saves nothing', code not in everything(pg) and NEW not in everything(pg))
        pg.click('[data-act="dofpsave"]'); w(pg, 1200)
        al = everything(pg)
        check('R10 after the reset neither the code nor the password is on the device', code not in al and NEW not in al and OLD not in al, [code in al, NEW in al])
        check('R10 the address is forgotten once the password is saved, and the login from the code is not kept in memory', store(pg, 'bl.state').get('fpmail') == '' and pg.evaluate("FPS") is None, [store(pg, 'bl.state').get('fpmail'), pg.evaluate("FPS")])
        check('R10 the address bar holds neither the code nor the password', code not in pg.url and NEW not in pg.url and '#' not in pg.url.split('index.html')[-1].replace('#', '#') or (code not in pg.url and NEW not in pg.url), pg.url)
        check('R10 the project saw the publishable key only on the code calls, and the login only on the password call', all(c['auth'] is None for c in recovers(fake) + verifies(fake)) and all(c['auth'] and c['auth'].startswith('Bearer ') for c in puts(fake)) and fake.violations == [], [fake.violations])
        check('R10 no page errors', errs == [], errs[:2])
        ctx.close()
    section(r10_secrets)

    # ---------- R11: leftover screens ----------
    def r11_left():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = newpage(b, P, fake, dict(APP0, stage='forgot', fpmail=EMAIL))
        check('R11 a reload on the code screen with a guest shows the code screen', stage(pg) == 'forgot' and 'Check your email' in txt(pg), [stage(pg), txt(pg)[:60]])
        ctx.close()
        ctx, pg, errs = newpage(b, P, fake, dict(APPD, stage='forgot', fpmail=EMAIL), local=True)
        check('R11 device-only mode: a Forgot password screen left over from an online visit becomes the account step, not a blank page', stage(pg) == 'auth' and pg.locator('#full').inner_text().strip() != '', [stage(pg), txt(pg)[:40]])
        ctx.close()
        uid = fake.users[EMAIL]['id']
        sess = fake.session(uid)
        ctx, pg, errs = newpage(b, P, fake, dict(APPD, stage='forgot', fpmail=EMAIL, me=EMAIL))
        pg.evaluate("localStorage.setItem('bl.sb',%s)" % json.dumps(json.dumps(fake.sb_seed(sess))))
        pg.evaluate("localStorage.setItem('bl.users',%s)" % json.dumps(json.dumps({EMAIL: {'name': 'Mia Rivera', 'email': EMAIL, 'role': 'Student', 'provider': False, 'org': '', 'sb': 1, 'toured': True, 'friends': []}})))
        pg.reload(); w(pg, 900)
        check('R11 someone already logged in is never shown the Forgot password screen', stage(pg) == 'app', stage(pg))
        ctx.close()
    section(r11_left)

    # ---------- R12: the login from the code ran out ----------
    def r12_expired():
        fake = Fake(); add_mia(fake)
        ctx, pg, errs = to_code_step(b, P, fake)
        fake.force401 = 1
        finish(pg, fake.rcodes[EMAIL])
        check('R12 if the login from the code ran out, the person is told to ask for a new code and the code box is back', stage(pg) == 'forgot' and err(pg) == 'That code has run out. Ask for a new one below.' and pg.locator('#f_code').count() == 1 and pg.locator('[data-act="fpresend"]').count() == 1, [stage(pg), err(pg)])
        pg.click('#full [data-act="fpresend"]'); w(pg, 800)
        finish(pg, fake.rcodes[EMAIL])
        check('R12 a new code finishes the job', 'Password saved' in txt(pg) and fake.users[EMAIL]['pw'] == NEW, [stage(pg), err(pg)])
        ctx.close()
    section(r12_expired)

    # ---------- R13: looks ----------
    def r13_looks():
        LONG = 'a-very-long-email-address-for-testing-the-layout@example-school-district.org'
        for label, vp in (('phone', P), ('narrow', SP5), ('desktop', D)):
            for scheme in ('light', 'dark'):
                fake = Fake(); add_mia(fake, LONG)
                ctx, pg, errs = to_login(b, vp, fake, scheme)
                if scheme == 'dark': pg.evaluate("S.theme='dark';render()"); w(pg, 200)
                pg.screenshot(path=f'{SP}/shots/forgot-{label}-{scheme}-0login.png')
                pg.fill('#a_email', LONG); pg.click('#full [data-act="forgot"]'); w(pg, 400)
                pg.screenshot(path=f'{SP}/shots/forgot-{label}-{scheme}-1email.png')
                shots = []
                def sideways(tag):
                    shots.append((tag, pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), pg.evaluate("[...document.querySelectorAll('#full *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.right>innerWidth+1||r.left<-1)}).map(e=>e.className||e.tagName).slice(0,5)")))
                sideways('email')
                ask_code(pg)
                pg.screenshot(path=f'{SP}/shots/forgot-{label}-{scheme}-2code.png')
                sideways('code')
                pg.fill('#f_code', '000000'); pg.fill('#p_new', NEW); pg.fill('#p_new2', NEW); pg.click('[data-act="dofpsave"]'); w(pg, 700)
                pg.screenshot(path=f'{SP}/shots/forgot-{label}-{scheme}-3error.png')
                sideways('error')
                ok = pg.evaluate("(()=>{const a=document.getElementById('f_code').getBoundingClientRect(),b=document.querySelector('[data-act=dofpsave]').getBoundingClientRect();return a.left>=0&&a.right<=innerWidth&&b.left>=0&&b.right<=innerWidth&&a.width>100&&b.width>100})()")
                check(f'R13 {label} {scheme}: the code box and the Save password button are inside the screen and wide enough', ok)
                finish(pg, fake.rcodes[LONG]); 
                pg.screenshot(path=f'{SP}/shots/forgot-{label}-{scheme}-4saved.png')
                sideways('saved')
                check(f'R13 {label} {scheme}: no sideways scrolling and nothing sticks out past the edge, even with a very long email address', all(s[1] and s[2] == [] for s in shots), shots)
                check(f'R13 {label} {scheme}: it ended on the Password saved panel', 'Password saved' in txt(pg), txt(pg)[:80])
                check(f'R13 {label} {scheme}: no page errors', errs == [], errs[:2])
                ctx.close()
    section(r13_looks)


try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        run(b)
        b.close()
finally:
    srv.terminate()

bad = [r for r in results if not r[1]]
errs_flat = [e for lst_ in all_errs for e in lst_]
print('\n==== %d checks, %d failed, %d page errors' % (len(results), len(bad), len(errs_flat)))
for r in bad: print('FAILED:', r[0], '|', str(r[2])[:300])
for e in errs_flat[:10]: print('ERR:', e[:200])
