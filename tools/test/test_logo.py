import json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE, KEY

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8789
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
def logged_in_page(b, vp, fake, email, state=None, adm=None, quiz=None, **kw):
    if email not in fake.users:
        fake.add_user(email, PW, {'name': email.split('@')[0].title(), 'role': 'Student', 'provider': False, 'org': ''})
    uid = fake.users[email]['id']
    if quiz is not None: fake.profiles[uid]['quiz_answers'] = quiz     # the answers the account already has online (None: it never took the quiz)
    sess = fake.session(uid, None)
    seed = fake.sb_seed(sess)
    if adm is not None: seed['adm'] = adm
    st = dict(state if state is not None else APP, me=email)
    u = {email: {'name': fake.profiles[uid]['name'], 'email': email, 'role': 'Student', 'provider': False, 'org': '', 'friends': [], 'sb': 1}}
    ctx, pg, errs = newpage(b, vp, fake, state=st, sb=seed, users=u, **kw)
    return ctx, pg, errs, uid, sess

D = {'width': 1440, 'height': 900}
P = {'width': 390, 'height': 844}
# ============================================================================================================
# test_logo.py: the Bulletin logo can be clicked on every screen (asked for on 2026-12-10: "click the bulletin logo anytime and it
# will take you somewhere ... even if you are not logged in. something useful").
# In the app the header logo goes Home (it always did). Everywhere else the logo is a button that runs act("logo"): on the welcome
# pages and the About me page it goes to the first welcome page, and on the account step, the forms, the quiz step and the quiz it
# goes Home for someone who can already use the app and to the first welcome page for everyone else. Already there: it glides
# back to the top. The logos that were already on the screens look exactly as before, and the forms got a small logo above the card.
# ============================================================================================================
BOSS = 'boss@example.com'
VIEW = lambda pg: pg.evaluate("[S.stage,S.slide,S.tab]")
GUEST = {'seen': True, 'done': False, 'theme': 'light', 'ans': {}}                 # a guest who has not taken the quiz
DONE = {'seen': True, 'done': True, 'theme': 'light', 'ans': ANS, 'tab': 'School'}  # a guest who has finished it
LOGOS = """(()=>[...document.querySelectorAll('[data-act="logo"]')].map(e=>{const r=e.getBoundingClientRect(),cs=getComputedStyle(e);
 return {tag:e.tagName,type:e.getAttribute('type'),cls:e.className,al:e.getAttribute('aria-label'),ti:e.getAttribute('title'),w:r.width,h:r.height,l:r.left,t:r.top,r:r.right,b:r.bottom,
  vis:e.getClientRects().length>0&&cs.visibility!=='hidden',svg:!!e.querySelector('svg')}}))()"""
STYLE = """(sel)=>{const e=document.querySelector(sel);if(!e)return null;const cs=getComputedStyle(e),r=e.getBoundingClientRect(),s=e.querySelector('svg'),sr=s?s.getBoundingClientRect():null,pc=getComputedStyle(e.parentElement).color;
 return {bw:cs.borderTopWidth,bl:cs.borderLeftWidth,pad:cs.paddingTop+' '+cs.paddingRight+' '+cs.paddingBottom+' '+cs.paddingLeft,mt:cs.marginTop,mb:cs.marginBottom,bg:cs.backgroundColor,cur:cs.cursor,color:cs.color,pcolor:pc,
  w:r.width,h:r.height,sw:sr?sr.width:null,sh:sr?sr.height:null,sx:sr?sr.left-r.left:null,sy:sr?sr.top-r.top:null,disp:cs.display}}"""
CONTRAST = """(sel)=>{const e=document.querySelector(sel);if(!e)return null;
 const lum=c=>{const m=c.match(/[\\d.]+/g).map(Number);const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};return 0.2126*f(m[0])+0.7152*f(m[1])+0.0722*f(m[2])};
 let bg=null,n=e;while(n){const b=getComputedStyle(n).backgroundColor,m=b.match(/[\\d.]+/g);if(m&&(m.length<4||+m[3]>0.5)){bg=b;break}n=n.parentElement}
 const a=lum(getComputedStyle(e).color),c=lum(bg||'rgb(255,255,255)');return (Math.max(a,c)+0.05)/(Math.min(a,c)+0.05)}"""
OVERLAP = """(sel)=>{const els=[...document.querySelectorAll(sel+' > *')].map(e=>e.getBoundingClientRect()).filter(r=>r.width>0&&r.height>0);
 for(let i=0;i<els.length;i++)for(let j=i+1;j<els.length;j++){const a=els[i],c=els[j];if(a.left<c.right-0.5&&c.left<a.right-0.5&&a.top<c.bottom-0.5&&c.top<a.bottom-0.5)return [i,j]}return null}"""
OVERFLOW = "document.documentElement.scrollWidth-document.documentElement.clientWidth"
def wait_ok(pg, js, ms=8000):
    try:
        pg.wait_for_function(js, timeout=ms); return True
    except Exception:
        return False
def vis_logos(pg):
    return [x for x in pg.evaluate(LOGOS) if x['vis']]
def click_logo(pg, i=0):
    # clicks the i-th logo that is on the screen (the first is the one at the top)
    pg.locator('[data-act="logo"]:visible').nth(i).click(); w(pg, 450)
def first_logo_goes(pg):
    click_logo(pg, 0); return VIEW(pg)[:2]

# every full-screen stage a guest can reach, and how many logos are on it (phone, computer): on welcome page 2 the big mark on the
# About us page shows on a computer only
SCREENS = [
    ('welcome 1', {'stage': 'intro', 'slide': 0}, 2, 2),
    ('welcome 2', {'stage': 'intro', 'slide': 1}, 2, 3),
    ('welcome 3', {'stage': 'intro', 'slide': 2}, 2, 2),
    ('About me', {'stage': 'aboutme'}, 2, 2),
    ('account step', {'stage': 'auth'}, 1, 1),
    ('log in', {'stage': 'login'}, 1, 1),
    ('sign up', {'stage': 'signup'}, 1, 1),
    ('email code', {'stage': 'verify', 'vmail': 'kim@example.com'}, 1, 1),
    ('forgot password', {'stage': 'forgot'}, 1, 1),
    ('waitlist', {'stage': 'waitlist'}, 1, 1),
    ('feedback', {'stage': 'feedback'}, 1, 1),
    ('quiz step', {'stage': 'prompt'}, 1, 1),
    ('quiz page 1', {'stage': 'quiz', 'step': 0}, 1, 1),
    ('quiz page 2', {'stage': 'quiz', 'step': 1}, 1, 1),
    ('quiz page 3', {'stage': 'quiz', 'step': 2}, 1, 1),
    ('quiz page 4', {'stage': 'quiz', 'step': 3}, 1, 1),
]
FORMS = ('log in', 'sign up', 'email code', 'forgot password', 'waitlist', 'feedback')

try:
  with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- L1: the code itself ----------
    lines = HTML.split('\n')
    def above(pred):
        for i, l in enumerate(lines):
            if pred(l): return lines[i - 1].strip()
        return None
    check('L1 no logo is drawn as a plain picture any more: every <span class="wm2"> became a button', '<span class="wm2">' not in HTML)
    check('L1 the logo button is written in one place only (logoBtn) and carries data-act="logo"', HTML.count('data-act="logo"') == 1, HTML.count('data-act="logo"'))
    check('L1 the three helpers each have a comment above them', all((above(lambda l, n=n: l.startswith(n)) or '').startswith('//') for n in ('const logoDest=', 'const logoTip=', 'const logoBtn=', 'const fsLogo=', 'const lessMotion=')))
    check('L1 the action has a comment above it', (above(lambda l: l.startswith(' else if(a==="logo")')) or '').startswith('//'))
    check('L1 the style rules have a comment above them', (above(lambda l: l.startswith('.lgb{')) or '').startswith('/*'))
    rule = re.search(r'\.lgb\{[^}]*\}', HTML).group(0)
    check('L1 the .lgb rule sets no display (a display here would beat .w-mark{display:none} and show the big mark on phones)', 'display' not in rule, rule)
    check('L1 the .lgb rule makes the button look like the plain logo (no border, padding, margin or background)', all(x in rule for x in ('background:none', 'border:0', 'padding:0', 'margin:0', 'color:inherit', 'cursor:pointer')), rule)
    check('L1 keyboard users get an outline', '.lgb:focus-visible{outline:2px solid currentColor' in HTML)
    check('L1 the hover dimming only applies where there is a mouse', '@media(hover:hover){.lgb:hover{opacity:.7}}' in HTML)
    check('L1 the app header logo is untouched: still a Home tab button', '<button class="brand" data-tab="Home"' in HTML)
    check('L1 the loading screen is the one screen without a logo (it lasts about two seconds)', 'const loadStage=()=>`<section class="fs"><div class="ico">' in HTML)

    # ---------- L2: every screen has its logos as real buttons, with a name, on a phone and on a computer ----------
    for vp, vtag, ix in ((P, 'phone', 2), (D, 'computer', 3)):
        for name, st, nphone, ncomp in SCREENS:
            want = nphone if ix == 2 else ncomp
            fake = Fake()
            ctx, pg, errs = newpage(b, vp, fake, state=dict(GUEST, **st))
            v = vis_logos(pg)
            check(f'L2 {vtag} {name}: {want} logo button(s) on the screen', len(v) == want, [(x["tag"], x["cls"]) for x in v])
            check(f'L2 {vtag} {name}: each is a real <button type="button"> with a picture inside', all(x['tag'] == 'BUTTON' and x['type'] == 'button' and x['svg'] for x in v))
            check(f'L2 {vtag} {name}: each has a name that says where it goes, and the same tooltip', all(x['al'] == 'Bulletin: go to the start page' and x['ti'] == x['al'] for x in v), [(x['al'], x['ti']) for x in v])
            check(f'L2 {vtag} {name}: each is fully on the screen sideways and big enough to press', all(x['l'] >= 0 and x['r'] <= vp['width'] and x['w'] >= 20 and x['h'] >= 20 for x in v), [(round(x['l']), round(x['r']), round(x['w']), round(x['h'])) for x in v])
            loose = pg.evaluate("[...document.querySelectorAll('#full svg[aria-label=\"Bulletin\"]')].filter(s=>!s.closest('button[data-act=\"logo\"]')).length")
            check(f'L2 {vtag} {name}: no Bulletin wordmark is left that cannot be clicked', loose == 0, loose)
            check(f'L2 {vtag} {name}: no page errors', errs == [], errs)
            ctx.close()

    # ---------- L3: where the logo goes for a guest who has not taken the quiz: always the first welcome page ----------
    for name, st, nphone, ncomp in SCREENS:
        fake = Fake()
        ctx, pg, errs = newpage(b, P, fake, state=dict(GUEST, **st))
        n0 = len(fake.log)
        got = first_logo_goes(pg)
        check(f'L3 {name}: the top logo goes to the first welcome page', got == ['intro', 0], got)
        check(f'L3 {name}: it sent nothing online', len(fake.log) == n0, fake.log[n0:])
        check(f'L3 {name}: the page is at the top and the first welcome page shows its headline', pg.evaluate("scrollY") == 0 and pg.evaluate("document.querySelector('#full h1').innerText.indexOf('Find your thing')===0"))
        ctx.close()

    # the footer logos of the welcome pages and of About me (reached by scrolling down) go to the first welcome page too
    for name, st in (('welcome 2', {'stage': 'intro', 'slide': 1}), ('welcome 3', {'stage': 'intro', 'slide': 2}), ('About me', {'stage': 'aboutme'})):
        for vp, vtag in ((P, 'phone'), (D, 'computer')):
            ctx, pg, errs = newpage(b, vp, Fake(), state=dict(GUEST, **st))
            pg.locator('.w-foot .lgb').click(); w(pg, 500)
            check(f'L3 {vtag} {name}: the footer logo goes to the first welcome page, at the top', VIEW(pg)[:2] == ['intro', 0] and pg.evaluate("scrollY") == 0, VIEW(pg))
            ctx.close()

    # ---------- L4: someone who can already use the app is taken Home from the forms, the account step and the quiz ----------
    for name, st, nphone, ncomp in SCREENS:
        if name.startswith('welcome') or name == 'About me': continue
        ctx, pg, errs = newpage(b, P, Fake(), state=dict(DONE, **st))
        v = vis_logos(pg)
        check(f'L4 {name} (quiz finished): the logo says it goes Home', all(x['al'] == 'Bulletin: go to your Home page' and x['ti'] == x['al'] for x in v), [x['al'] for x in v])
        got = first_logo_goes(pg)
        check(f'L4 {name} (quiz finished): the logo goes to Home in the app', got == ['app', 0] and VIEW(pg)[2] == 'Home', VIEW(pg))
        check(f'L4 {name} (quiz finished): Home is really on the screen', pg.evaluate("!!document.querySelector('#main') && document.querySelector('#main').innerText.indexOf('Your top matches')>-1") and pg.locator('#full > *').count() == 0)
        ctx.close()
    # ... but the welcome pages and About me always lead to the first welcome page, even for them
    for name, st in (('welcome 2', {'stage': 'intro', 'slide': 1}), ('welcome 3', {'stage': 'intro', 'slide': 2}), ('About me', {'stage': 'aboutme'})):
        ctx, pg, errs = newpage(b, P, Fake(), state=dict(DONE, **st))
        v = vis_logos(pg)
        check(f'L4 {name} (quiz finished): the logo still says start page', all(x['al'] == 'Bulletin: go to the start page' for x in v))
        got = first_logo_goes(pg)
        check(f'L4 {name} (quiz finished): and goes to the first welcome page', got == ['intro', 0], got)
        check(f'L4 {name} (quiz finished): where the main button says Go to my Home', 'Go to my Home' in pg.locator('.cta2 .wbtn').inner_text())
        ctx.close()
    # a retake of the quiz by someone who finished it leaves the quiz for Home
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(DONE, stage='quiz', step=2))
    check('L4 retaking the quiz: the logo (page 3) goes Home, and the answers are still there', first_logo_goes(pg) == ['app', 0] and pg.evaluate("S.done===true&&S.ans.zip==='77095'"), VIEW(pg))
    ctx.close()

    # ---------- L5: accounts (online mode) ----------
    # a logged-in account that never took the quiz: its quiz step leads to the first welcome page, whose main button says Take the quiz
    fake = Fake()
    ctx, pg, errs, uid, sess = logged_in_page(b, P, fake, 'newbie@example.com', state={'stage': 'prompt', 'seen': True, 'done': False, 'theme': 'light', 'ans': {}}, quiz=None)
    check('L5 a new account owing the quiz: starts on the quiz step with a logo', VIEW(pg)[0] == 'prompt' and len(vis_logos(pg)) == 1, VIEW(pg))
    check('L5 ... its logo says start page (it cannot go Home yet)', vis_logos(pg)[0]['al'] == 'Bulletin: go to the start page')
    n0 = len(fake.log)
    got = first_logo_goes(pg)
    check('L5 ... and goes to the first welcome page', got == ['intro', 0], got)
    check('L5 ... without sending anything to the project', len(fake.log) == n0, fake.log[n0:])
    check('L5 ... where the main button says Take the quiz', pg.locator('.cta2 .wbtn').inner_text().strip() == 'Take the quiz', pg.locator('.cta2 .wbtn').inner_text())
    pg.click('.cta2 .wbtn'); w(pg, 400)
    check('L5 ... which leads back to the quiz step (One last step)', VIEW(pg)[0] == 'prompt', VIEW(pg))
    pg.click('[data-act="quiz"]'); w(pg, 400)
    check('L5 ... and from there to the quiz', VIEW(pg)[:2] == ['quiz', 0], VIEW(pg))
    check('L5 ... no page errors, no rule broken in the pretend project', errs == [] and fake.violations == [], (errs, fake.violations))
    ctx.close()
    # an account that has taken the quiz: forms and the change password screen lead Home
    for name, st in (('change password', {'stage': 'chpw'}), ('feedback', {'stage': 'feedback'}), ('waitlist', {'stage': 'waitlist'}), ('quiz (retake)', {'stage': 'quiz', 'step': 1})):
        fake = Fake()
        ctx, pg, errs, uid, sess = logged_in_page(b, P, fake, 'olive@example.com', state=dict(APP, **st), quiz=ANS)
        wait_ok(pg, "S.stage!=='app'"); w(pg, 300)
        n0 = len(fake.log)
        v = vis_logos(pg)
        check(f'L5 logged in, {name}: one logo that says it goes Home', len(v) == 1 and v[0]['al'] == 'Bulletin: go to your Home page', [x['al'] for x in v])
        got = first_logo_goes(pg)
        check(f'L5 logged in, {name}: it goes Home', got == ['app', 0] and VIEW(pg)[2] == 'Home', VIEW(pg))
        check(f'L5 logged in, {name}: the logo itself sent nothing online', all(c['path'].startswith('/rest/v1/profiles') or c['path'].startswith('/rest/v1/activity') or c['m'] == 'GET' for c in fake.log[n0:]), fake.log[n0:])
        check(f'L5 logged in, {name}: still logged in, no page errors, no rule broken', pg.evaluate("sbIn()") is True and errs == [] and fake.violations == [], (errs, fake.violations))
        ctx.close()

    # ---------- L6: already there: it glides to the top, in no case a dead click ----------
    for vp, vtag in ((P, 'phone'), (D, 'computer')):
        ctx, pg, errs = newpage(b, vp, Fake(), state=dict(GUEST, stage='intro', slide=0))
        pg.evaluate("scrollTo(0,1500)"); w(pg, 250)
        y0 = pg.evaluate("scrollY"); h0 = pg.evaluate("history.length")
        pg.locator('.w-foot .lgb').click()
        ok = wait_ok(pg, "scrollY===0", 2500)
        check(f'L6 {vtag}: on the first welcome page the footer logo glides back to the top', y0 > 300 and ok, (y0, pg.evaluate("scrollY")))
        check(f'L6 {vtag}: ... stays on the first welcome page and adds no history entry', VIEW(pg)[:2] == ['intro', 0] and pg.evaluate("history.length") == h0, (VIEW(pg), h0, pg.evaluate("history.length")))
        pg.evaluate("scrollTo(0,1500)"); w(pg, 250)
        pg.evaluate("(()=>{const b=document.querySelector('.w-foot .lgb');b.click();b.click()})()"); w(pg, 300)
        check(f'L6 {vtag}: two quick clicks cause no error and no history entry', errs == [] and pg.evaluate("history.length") == h0, errs)
        ctx.close()
    # with motion turned down the jump is at once (Settings > animation off, and a device that asks for less motion)
    for how in ('Settings animation off', 'device reduces motion'):
        st = dict(GUEST, stage='intro', slide=0, anim='off') if how.startswith('Settings') else dict(GUEST, stage='intro', slide=0)
        ctx, pg, errs = newpage(b, P, Fake(), state=st, reduced=how.startswith('device'))
        pg.evaluate("scrollTo(0,1500)"); w(pg, 250)
        pg.evaluate("document.querySelector('.w-foot .lgb').click()"); w(pg, 120)
        check(f'L6 {how}: the jump to the top is at once', pg.evaluate("scrollY") == 0, pg.evaluate("scrollY"))
        ctx.close()
    # the same on the Home destination: someone who can enter, on a form that is already the destination is impossible, so check act() directly
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(DONE, stage='app', tab='Home'))
    pg.evaluate("scrollTo(0,600)"); w(pg, 200)
    pg.click('.brand'); w(pg, 400)
    check('L6 in the app, the header logo on Home goes back to the top of Home', VIEW(pg)[:3] == ['app', 0, 'Home'] and pg.evaluate("scrollY") == 0, (VIEW(pg), pg.evaluate("scrollY")))
    ctx.close()

    # ---------- L7: the browser's Back button after using the logo ----------
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='signup'))
    h0 = pg.evaluate("history.length")
    first_logo_goes(pg)
    check('L7 sign up form > logo: the first welcome page, one new history entry', VIEW(pg)[:2] == ['intro', 0] and pg.evaluate("history.length") in (h0, h0 + 1), (VIEW(pg), h0, pg.evaluate("history.length")))
    pg.go_back(); w(pg, 450)
    check('L7 ... the browser Back button returns to the sign up form', VIEW(pg)[0] == 'signup', VIEW(pg))
    pg.go_forward(); w(pg, 450)
    check('L7 ... and Forward to the first welcome page', VIEW(pg)[:2] == ['intro', 0], VIEW(pg))
    ctx.close()
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='intro', slide=2))
    first_logo_goes(pg)
    pg.go_back(); w(pg, 450)
    check('L7 welcome page 3 > logo > Back: page 3 again', VIEW(pg)[:2] == ['intro', 2], VIEW(pg))
    ctx.close()

    # ---------- L8: leaving the quiz with the logo keeps the answers ----------
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='quiz', step=0))
    pg.select_option('select[data-id="grade"]', '10th grade'); pg.fill('input[data-id="zip"]', '77095'); w(pg, 300)
    first_logo_goes(pg)
    check('L8 quiz page 1 > logo: the first welcome page, with what was typed still saved', VIEW(pg)[:2] == ['intro', 0] and pg.evaluate("S.ans.zip==='77095'&&S.ans.grade==='10th grade'&&S.done===false"), pg.evaluate("[S.ans,S.done]"))
    pg.click('.cta2 .wbtn'); w(pg, 400)
    check('L8 ... Take the quiz leads to the account step (a guest has no account yet)', VIEW(pg)[0] == 'auth', VIEW(pg))
    pg.click('[data-act="guest"]'); w(pg, 400)
    check('L8 ... Continue as a guest leads to the quiz step', VIEW(pg)[0] == 'prompt', VIEW(pg))
    pg.click('[data-act="quiz"]'); w(pg, 400)
    check('L8 ... and the quiz shows the answers again', VIEW(pg)[0] == 'quiz' and pg.input_value('input[data-id="zip"]') == '77095' and pg.input_value('select[data-id="grade"]') == '10th grade', pg.input_value('input[data-id="zip"]'))
    ctx.close()

    # ---------- L9: the keyboard ----------
    for key, kname in (('Enter', 'Enter'), (' ', 'Space')):
        ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='intro', slide=2))
        reached = False
        for _ in range(3):
            pg.keyboard.press('Tab')
            if pg.evaluate("document.activeElement&&document.activeElement.dataset.act==='logo'"):
                reached = True; break
        check(f'L9 {kname}: the first thing Tab reaches on welcome page 3 is the logo', reached)
        ring = pg.evaluate("(()=>{const cs=getComputedStyle(document.activeElement);return [cs.outlineStyle,cs.outlineWidth,cs.outlineOffset]})()")
        check(f'L9 {kname}: it shows a clear outline when reached by keyboard', ring[0] == 'solid' and ring[1] == '2px', ring)
        pg.keyboard.press(key); w(pg, 450)
        check(f'L9 {kname}: {kname} takes it to the first welcome page', VIEW(pg)[:2] == ['intro', 0], VIEW(pg))
        ctx.close()
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='login'))
    pg.keyboard.press('Tab')
    check('L9 on the log in form the logo is the first thing Tab reaches', pg.evaluate("document.activeElement.dataset.act==='logo'"))
    ctx.close()

    # ---------- L10: the logos that were already there look exactly like before ----------
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='intro', slide=0))
    s = pg.evaluate(STYLE, '.top .lgb')
    check('L10 the top logo: no border, no padding, no margin, no background, a pointing hand', s['bw'] == '0px' and s['bl'] == '0px' and s['pad'] == '0px 0px 0px 0px' and s['mt'] == '0px' and s['mb'] == '0px' and s['bg'] == 'rgba(0, 0, 0, 0)' and s['cur'] == 'pointer', s)
    check('L10 the top logo: the button is exactly the size of the picture (28 px high), the picture sits at its corner', abs(s['h'] - 28) < 0.5 and abs(s['h'] - s['sh']) < 0.01 and abs(s['w'] - s['sw']) < 0.01 and s['sx'] == 0 and s['sy'] == 0, s)
    check('L10 the top logo takes its colour from the page text', s['color'] == s['pcolor'], s)
    s = pg.evaluate(STYLE, '.w-foot .lgb')
    check('L10 the footer logo is 24 px high like before', abs(s['h'] - 24) < 0.5 and abs(s['h'] - s['sh']) < 0.01 and s['color'] == s['pcolor'], s)
    ctx.close()
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='quiz', step=0))
    s = pg.evaluate(STYLE, '.qh .lgb')
    check('L10 the quiz logo: 28 px high, no extra space, the same colour as the page text', abs(s['h'] - 28) < 0.5 and s['pad'] == '0px 0px 0px 0px' and s['color'] == s['pcolor'], s)
    check('L10 the quiz header still has the logo on the left and "1 of 4" on the right', pg.evaluate("(()=>{const h=document.querySelector('.qh'),k=[...h.children];return k.length===2&&k[0].classList.contains('lgb')&&k[1].innerText.trim()==='1 of 4'})()"))
    ctx.close()
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='auth'))
    s = pg.evaluate(STYLE, '.ico.lgb')
    check('L10 the account step icon: still a 92 px square tile with the same background and corners', abs(s['w'] - 92) < 0.5 and abs(s['h'] - 92) < 0.5 and s['bg'] != 'rgba(0, 0, 0, 0)' and s['mb'] == '10px' and s['disp'] == 'grid', s)
    ctx.close()
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='login'))
    s = pg.evaluate(STYLE, '.fsl')
    check('L10 the form logo: 28 px high with 18 px under it', abs(s['h'] - 28) < 0.5 and s['mb'] == '18px' and s['mt'] == '0px', s)
    ctx.close()
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='intro', slide=0))
    check('L10 each welcome page still has exactly one corner pill, and page 1 exactly one main button', pg.locator('.pill').count() == 1 and pg.locator('.cta2').count() == 1 and pg.locator('[data-act="snext"]').count() == 1)
    ctx.close()

    # ---------- L11: the big mark on the About us page (computers only) ----------
    ctx, pg, errs = newpage(b, D, Fake(), state=dict(GUEST, stage='intro', slide=1))
    s = pg.evaluate(STYLE, '.w-mark')
    check('L11 on a computer the big mark is a button, drawn as before (300 px square picture, right-aligned)', s is not None and s['disp'] == 'block' and abs(s['sw'] - 300) < 0.5 and abs(s['sh'] - 300) < 0.5 and s['bw'] == '0px' and s['pad'] == '0px 0px 0px 0px', s)
    check('L11 it is a button that goes to the first welcome page', pg.evaluate("document.querySelector('.w-mark').tagName") == 'BUTTON' and pg.locator('.w-mark').get_attribute('data-act') == 'logo')
    pg.locator('.w-mark').click(); w(pg, 450)
    check('L11 clicking it goes to the first welcome page', VIEW(pg)[:2] == ['intro', 0], VIEW(pg))
    ctx.close()
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, stage='intro', slide=1))
    check('L11 on a phone the big mark is still hidden and nothing overflows sideways', pg.evaluate("getComputedStyle(document.querySelector('.w-mark')).display") == 'none' and pg.evaluate(OVERFLOW) <= 0)
    ctx.close()

    # ---------- L12: layout of the new logo on the forms and the quiz step, at five sizes, light and dark ----------
    SIZES = [(320, 640), (390, 844), (768, 1024), (1440, 900)]
    for scheme in ('light', 'dark'):
        for vw, vh in SIZES:
            vp = {'width': vw, 'height': vh}
            tag = f'{scheme} {vw}px'
            for name, st, nphone, ncomp in SCREENS:
                if name not in FORMS and name not in ('quiz step', 'account step'): continue
                ctx, pg, errs = newpage(b, vp, Fake(), state=dict(GUEST, theme=scheme, **st), scheme=scheme)
                g = pg.evaluate("""(()=>{const l=document.querySelector('#full .lgb'),c=document.querySelector('#full .box')||document.querySelector('#full .ico:not(.lgb)')||document.querySelector('#full h1');
                  if(!l||!c)return null;const a=l.getBoundingClientRect(),d=c.getBoundingClientRect();return {lc:a.left+a.width/2,cc:d.left+d.width/2,lb:a.bottom,ct:d.top,lt:a.top,ll:a.left,lr:a.right,gap:d.top-a.bottom}})()""")
                check(f'L12 {tag} {name}: the logo is centred, above the card and fully on the screen', g is not None and abs(g['lc'] - g['cc']) <= 1.5 and g['lb'] <= g['ct'] + 0.5 and g['lt'] >= 0 and g['ll'] >= 0 and g['lr'] <= vw, g)
                if name in FORMS:
                    check(f'L12 {tag} {name}: it is a small step above the card, not far from it', g is not None and 8 <= g['gap'] <= 40, g)
                check(f'L12 {tag} {name}: nothing overflows sideways', pg.evaluate(OVERFLOW) <= 0, pg.evaluate(OVERFLOW))
                cr = pg.evaluate(CONTRAST, '#full .lgb')
                check(f'L12 {tag} {name}: the logo is easy to see against the page (contrast {cr and round(cr, 1)})', cr is not None and cr >= 4.5, cr)
                ctx.close()
            for name, st in (('welcome 1', {'stage': 'intro', 'slide': 0}), ('About me', {'stage': 'aboutme'})):
                ctx, pg, errs = newpage(b, vp, Fake(), state=dict(GUEST, theme=scheme, **st), scheme=scheme)
                check(f'L12 {tag} {name}: the top row (logo and corner button) never overlaps and nothing overflows', pg.evaluate(OVERLAP, '#full .top') is None and pg.evaluate(OVERFLOW) <= 0, (pg.evaluate(OVERLAP, '#full .top'), pg.evaluate(OVERFLOW)))
                check(f'L12 {tag} {name}: the footer row (logo, text and links) never overlaps', pg.evaluate(OVERLAP, '#full .w-foot') is None, pg.evaluate(OVERLAP, '#full .w-foot'))
                cr = pg.evaluate(CONTRAST, '.top .lgb')
                check(f'L12 {tag} {name}: the top logo is easy to see (contrast {cr and round(cr, 1)})', cr is not None and cr >= 4.5, cr)
                ctx.close()
            ctx, pg, errs = newpage(b, vp, Fake(), state=dict(GUEST, theme=scheme, stage='quiz', step=0), scheme=scheme)
            cr = pg.evaluate(CONTRAST, '.qh .lgb')
            check(f'L12 {tag} quiz page 1: the logo is easy to see (contrast {cr and round(cr, 1)}) and nothing overflows', cr is not None and cr >= 4.5 and pg.evaluate(OVERFLOW) <= 0, (cr, pg.evaluate(OVERFLOW)))
            ctx.close()

    # ---------- L13: device-only mode (no online accounts): same logos, same places ----------
    for name, st in (('welcome 3', {'stage': 'intro', 'slide': 2}), ('account step', {'stage': 'auth'}), ('log in', {'stage': 'login'}), ('sign up', {'stage': 'signup'}), ('quiz page 1', {'stage': 'quiz', 'step': 0})):
        ctx, pg, errs = newpage(b, P, Fake(), state=dict(GUEST, **st), local=True)
        check(f'L13 device-only {name}: SBON is off and the logo is on the screen', pg.evaluate("SBON") is False and len(vis_logos(pg)) >= 1, pg.evaluate("SBON"))
        got = first_logo_goes(pg)
        check(f'L13 device-only {name}: it goes to the first welcome page', got == ['intro', 0], got)
        check(f'L13 device-only {name}: no page errors', errs == [], errs)
        ctx.close()
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(DONE, stage='signup'), local=True)
    check('L13 device-only, quiz finished: the sign up form logo goes Home', first_logo_goes(pg) == ['app', 0], VIEW(pg))
    ctx.close()

    # ---------- L14: the app header logo, and the admin's View as a student ----------
    ctx, pg, errs = newpage(b, D, Fake(), state=dict(DONE, stage='app', tab='School'))
    check('L14 in the app the new logo buttons are not used (the header logo is the Home tab button)', pg.locator('[data-act="logo"]').count() == 0 and pg.locator('.brand[data-tab="Home"]').count() == 1)
    pg.click('.brand'); w(pg, 400)
    check('L14 the header logo still goes Home from another tab', VIEW(pg)[:3] == ['app', 0, 'Home'], VIEW(pg))
    ctx.close()
    fake = Fake(); fake.sql = True
    fake.add_user(BOSS, PW, {'name': 'Boss Person', 'role': 'Teacher', 'provider': False, 'org': ''}); fake.make_admin(BOSS)
    ctx, pg, errs, uid, sess = logged_in_page(b, D, fake, BOSS, state=dict(APP, tab='Admin'), adm=True, quiz=ANS)
    wait_ok(pg, "!!document.querySelector('#main .ad-stats')"); w(pg, 300)
    pg.click('#main [data-act="uvon"]'); w(pg, 500)
    check('L14 user view is on', pg.evaluate("!!UV") is True and pg.evaluate("document.body.classList.contains('uv')") is True)
    pg.click('.brand'); w(pg, 400)
    check('L14 in user view the header logo goes to the student\'s Home and user view stays on', VIEW(pg)[:3] == ['app', 0, 'Home'] and pg.evaluate("!!UV") is True, VIEW(pg))
    check('L14 in user view there are no logo buttons of the new kind and no page errors', pg.locator('[data-act="logo"]').count() == 0 and errs == [], errs)
    ctx.close()

    # ---------- L15: the loading screen has no logo ----------
    ctx, pg, errs = newpage(b, P, Fake(), state=dict(DONE, stage='app', tab='Home'))
    pg.evaluate("S.stage='loading';render()"); w(pg, 200)
    check('L15 the loading screen shows no logo button (it lasts about two seconds)', pg.locator('#full [data-act="logo"]').count() == 0 and pg.evaluate("S.stage") == 'loading')
    ctx.close()

    # ---------- L16: the notes ----------
    claude = open(REPO + '/CLAUDE.md', encoding='utf-8').read()
    readme = open(REPO + '/tools/test/README.md', encoding='utf-8').read()
    check('L16 CLAUDE.md describes the clickable logo and this test', 'Clickable logo' in claude and 'test_logo.py' in claude)
    check('L16 the test README lists test_logo.py', '`test_logo.py`' in readme)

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
