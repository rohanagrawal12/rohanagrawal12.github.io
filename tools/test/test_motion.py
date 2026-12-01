import datetime, json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE, KEY

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8786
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
# test_motion.py: the small movements added after a friend said pages "just snap" (2026-11-30).
# A page fades in when the screen changes (tab, quiz page, welcome page, Activity section, stage), the tour card fades in,
# buttons press down a little, the tabs ease their underline. Only fades and a tiny press: nothing slides. Settings >
# animation off (or a device set to reduce motion) turns all of it off.
# ============================================================================================================
WATCH = """((id)=>{const m=document.getElementById(id);window.__fx=window.__fx||{};const f=window.__fx[id]={started:0,ended:0};
 m.addEventListener('animationstart',e=>{if(e.target===m&&e.animationName==='pgin')f.started++});
 m.addEventListener('animationend',e=>{if(e.target===m&&e.animationName==='pgin')f.ended++})})"""
def watch(pg, id='main'):
    pg.evaluate(WATCH + f"('{id}')")
def fx(pg, id='main'):
    return pg.evaluate(f"(()=>{{const f=window.__fx['{id}'];return [f.started,f.ended]}})()")
def an(pg, sel):
    return pg.evaluate("(s)=>{const e=document.querySelector(s),c=getComputedStyle(e);return {name:c.animationName,dur:c.animationDuration,op:c.opacity,cls:e.className}}", sel)
def guest(b, state=None, **kw):
    return newpage(b, kw.pop('vp', D), Fake(), state=dict(APP, tab='Home') if state is None else state, **kw)

try:
  with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- M1: the page fades when the tab changes ----------
    ctx, pg, errs = guest(b)
    w(pg, 500)
    watch(pg)
    pg.locator('button[data-tab="School"]:visible').first.click(); w(pg, 60)
    a = an(pg, '#main')
    check('M1 changing the tab fades the page in (the fade class is on #main right after the click)', 'pgin' in a['cls'] and fx(pg)[0] == 1, (a, fx(pg)))
    check('M1 it is a short fade: the animation is called pgin and lasts 0.22 seconds', a['name'] == 'pgin' and a['dur'] == '0.22s', a)
    w(pg, 600)
    a = an(pg, '#main')
    check('M1 when it is over the class is gone, the page is fully visible and nothing is left behind', 'pgin' not in a['cls'] and a['name'] == 'none' and a['op'] == '1' and fx(pg) == [1, 1], (a, fx(pg)))
    # small changes do not fade the whole page
    n = fx(pg)[0]
    pg.locator('#main [data-act="save"]').first.click(); w(pg, 300)
    check('M1 saving something (a small change) does not fade the page', fx(pg)[0] == n, fx(pg))
    pg.evaluate("S.lim=999;render()"); w(pg, 300)
    check('M1 neither does showing more of the list', fx(pg)[0] == n, fx(pg))
    pg.locator('button[data-tab="My Activities"]:visible').first.click(); w(pg, 600)
    n = fx(pg)[0]
    check('M1 going to My Activities fades', n == 2, fx(pg))
    pg.locator('#main [data-act="seg"], #main .seg button').nth(1).click() if pg.locator('#main [data-act="seg"], #main .seg button').count() > 1 else pg.evaluate("S.seg='doing';render()"); w(pg, 600)
    check('M1 switching Saved to I\'m doing inside My Activities fades too', fx(pg)[0] == n + 1, fx(pg))
    pg.locator('button[data-tab="School"]:visible').first.click(); w(pg, 30)
    pg.locator('button[data-tab="Explore"]:visible').first.click(); w(pg, 60)
    a = an(pg, '#main')
    check('M1 two quick tab changes in a row leave a fade playing (it restarts, the page never stays half-visible)', fx(pg)[0] >= n + 2 and a['name'] == 'pgin' and 'pgin' in a['cls'], (fx(pg), a))
    w(pg, 700)
    check('M1 and it still ends clean', an(pg, '#main')['op'] == '1' and 'pgin' not in an(pg, '#main')['cls'])
    # a second change shortly before the first fade's clean-up time must not have its fade cut short by that old timer
    pg.locator('button[data-tab="School"]:visible').first.click(); w(pg, 330)
    pg.locator('button[data-tab="Community"]:visible').first.click(); w(pg, 150)
    a = an(pg, '#main')
    check('M1 a change made 330 ms after the last one still gets its whole fade (the earlier clean-up timer does not cut it short)', 'pgin' in a['cls'] and a['name'] == 'pgin', a)
    w(pg, 600)
    check('M1 and that one also ends clean', an(pg, '#main')['op'] == '1' and 'pgin' not in an(pg, '#main')['cls'])
    check('M1 no errors on the way', errs == [], errs)
    ctx.close()

    # ---------- M2: not on the very first drawing, and welcome pages and forms fade ----------
    fake = Fake()
    ctx = b.new_context(viewport=D, reduced_motion='no-preference')
    ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{window.__first={main:document.getElementById('main').className,full:document.getElementById('full').className}})")
    ctx.route(SBRE, fake.handler)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); w(pg, 600)
    first = pg.evaluate("window.__first")
    check('M2 the first drawing of the page does not fade (nothing to fade from)', first and 'pgin' not in first['main'] and 'pgin' not in first['full'], first)
    watch(pg, 'full')
    check('M2 setup: a new visitor sees the first welcome page', pg.evaluate("[S.stage,S.slide]") == ['intro', 0], pg.evaluate("[S.stage,S.slide]"))
    pg.click('[data-act="snext"]'); w(pg, 60)
    check('M2 the next welcome page fades in', fx(pg, 'full')[0] == 1 and 'pgin' in an(pg, '#full')['cls'], (fx(pg, 'full'), an(pg, '#full')))
    w(pg, 600)
    pg.click('[data-act="snext"]'); w(pg, 600)
    n = fx(pg, 'full')[0]
    pg.evaluate("act('signup')"); w(pg, 60)
    check('M2 opening the sign-up form (a new screen) fades in too', fx(pg, 'full')[0] == n + 1 and pg.evaluate("S.stage") == 'signup', (fx(pg, 'full'), pg.evaluate("S.stage")))
    w(pg, 600)
    pg.fill('#a_name', 'Typing Person'); w(pg, 300)
    check('M2 typing in a form does not fade it (the page is not redrawn)', fx(pg, 'full')[0] == n + 1 and pg.input_value('#a_name') == 'Typing Person')
    check('M2 no errors on the way', errs == [], errs)
    ctx.close()

    # ---------- M3: nothing slides, and buttons press down a little ----------
    ctx, pg, errs = guest(b)
    w(pg, 500)
    kf = pg.evaluate("""(()=>{const out=[];for(const s of document.styleSheets){let rs;try{rs=s.cssRules}catch(e){continue}for(const r of rs){if(r.type===CSSRule.KEYFRAMES_RULE){for(const k of r.cssRules){out.push([r.name,[...k.style].join(',')])}}}}return out})()""")
    check('M3 the only keyframes in the page are the fade, and they change nothing but opacity (so no screen slides and the tour ring stays put)', kf and all(n == 'pgin' and props == 'opacity' for n, props in kf), kf)
    bt = pg.evaluate("(()=>{const e=document.querySelector('#main .btn,#main .cta2');const c=getComputedStyle(e);return {tp:c.transitionProperty,td:c.transitionDuration,tag:e.className}})()")
    check('M3 buttons ease a tiny press (0.08 seconds on transform)', 'transform' in bt['tp'] and bt['td'].startswith('0.08'), bt)
    pg.evaluate("window.__bx=document.querySelector('#main .btn')")
    box = pg.evaluate("(()=>{const r=window.__bx.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    pg.mouse.move(*box); pg.mouse.down(); w(pg, 250)
    tr = pg.evaluate("getComputedStyle(window.__bx).transform")
    pg.mouse.up()
    check('M3 while a button is held down it is 3 percent smaller', tr in ('matrix(0.97, 0, 0, 0.97, 0, 0)',), tr)
    tt = pg.evaluate("(()=>{const e=document.querySelector('#nav button'),c=getComputedStyle(e);return c.transitionProperty+' '+c.transitionDuration})()")
    check('M3 the tabs in the top bar ease their colour and underline', 'border-color' in tt and 'opacity' in tt and '0.15s' in tt, tt)
    ctx.close()

    # ---------- M4: the tour card fades in and stays where it is ----------
    ctx, pg, errs = guest(b, state=dict(APP, tab='Home', toured=False))
    pg.wait_for_selector('#tour', timeout=8000); w(pg, 60)
    a = an(pg, '#tour')
    check('M4 the first-login tour card fades in', a['name'] == 'pgin' and a['dur'] == '0.22s', a)
    w(pg, 350)
    r1 = pg.evaluate("(()=>{const r=document.getElementById('tour').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    w(pg, 700)
    r2 = pg.evaluate("(()=>{const r=document.getElementById('tour').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    check('M4 once it is up it does not move or change size', r1 == r2 and an(pg, '#tour')['op'] == '1', (r1, r2))
    check('M4 no errors on the way', errs == [], errs)
    ctx.close()

    # ---------- M5: switched off when the device asks for less motion, or in Settings ----------
    ctx, pg, errs = guest(b, reduced=True)
    w(pg, 500)
    pg.locator('button[data-tab="School"]:visible').first.click(); w(pg, 60)
    a = an(pg, '#main')
    bt = pg.evaluate("getComputedStyle(document.querySelector('#main .btn,#main .cta2')).transitionDuration")
    check('M5 a device set to reduce motion gets no fade and no button easing (with animation left on "auto")', a['name'] == 'none' and a['op'] == '1' and bt == '0s', (a, bt))
    ctx.close()
    ctx, pg, errs = guest(b, state=dict(APP, tab='Home', anim='off'))
    w(pg, 500)
    pg.locator('button[data-tab="School"]:visible').first.click(); w(pg, 60)
    a = an(pg, '#main')
    bt = pg.evaluate("getComputedStyle(document.querySelector('#main .btn,#main .cta2')).transitionDuration")
    check('M5 with Settings animation switched off there is no fade and no easing, even on a device that allows motion', a['name'] == 'none' and a['op'] == '1' and bt == '0s', (a, bt))
    pg.evaluate("S.anim='auto';render()"); w(pg, 300)
    pg.locator('button[data-tab="Explore"]:visible').first.click(); w(pg, 60)
    check('M5 and switching it back on brings the fade back', an(pg, '#main')['name'] == 'pgin', an(pg, '#main'))
    ctx.close()
    ctx, pg, errs = guest(b, state=dict(APP, tab='Home', anim='on'), reduced=True)
    w(pg, 500)
    pg.locator('button[data-tab="School"]:visible').first.click(); w(pg, 60)
    check('M5 a person who turns animation fully on keeps the fade even if the device prefers less', an(pg, '#main')['name'] == 'pgin', an(pg, '#main'))
    ctx.close()
    # a phone: the same fade on the bottom bar
    ctx, pg, errs = guest(b, vp=P)
    w(pg, 500)
    pg.locator('#bn button[data-tab="Explore"]').click(); w(pg, 60)
    check('M5 on a phone the bottom bar changes the page with the same fade', 'pgin' in an(pg, '#main')['cls'] and pg.evaluate("S.tab") == 'Explore', an(pg, '#main'))
    check('M5 no errors on the way', errs == [], errs)
    ctx.close()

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
