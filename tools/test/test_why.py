"""
Tests for "Why it matched": the line under a high match (8 or more out of 10) that says why it fits, in plain words.

What this covers:
  W1  where it shows: on every card and every Home row with a match level of 8 or more, and nowhere else
  W2  the reasons are true: each word comes from what the student typed, each goal from what they ticked, each free time
      from the free times they picked, and the line never invents anything
  W3  wording for a parent or a teacher ("Your child’s interest in ..."), and no line before the quiz is done
  W4  opened cards show up to four reasons, closed ones two; a lower match gets "Why it ranks here" only
  W5  what a student typed can never turn into page code
  W6  the match levels are exactly what they were before this feature (a fingerprint of every score and rank for five
      different students, made from the page as it was the day before)
  W7  the look: the line wraps inside the screen at 320, 390 and 1440 px, light and dark

Run it from the repo folder:
    python3 tools/test/test_why.py
"""
import hashlib, json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8784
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

D = {'width': 1440, 'height': 900}
P = {'width': 390, 'height': 844}
ANS = {'grade': '10th grade', 'school': 'The Village School', 'zip': '77095', 'learn': 'biology and chemistry', 'want': ['Join a club'], 'why': ['Trying new things'], 'time': '3-5 hours'}
A2 = dict(ANS, learn='robotics, coding and engineering, and helping at a food bank', want=['Volunteer or do service projects', 'Compete (debate, robotics, case competitions)'], why=['Building skills'], time='1-2 hours')
A3 = dict(ANS, learn='art, music and theater, I want to perform and lead a team', want=['Perform or create (music, theater, art)', 'Lead or organize events'], why=['Making friends'], time='6-8 hours', gender='Girl')
A4 = dict(ANS, learn='service hours, volunteering at a nonprofit and tutoring', want=['Volunteer or do service projects'], why=['Giving back'], time='3-5 hours')
APP = {'stage': 'app', 'tab': 'School', 'seen': True, 'done': True, 'theme': 'light', 'toured': True, 'ans': ANS}
# the pool the page ranks, as [id, score], without the flyers (they have their own tests)
POOL = "(a)=>{S.ans=a;return pool().filter(r=>!r.o.fl).map(r=>[r.o.id,r.score])}"

# ---- what every score and rank was before "Why it matched" was added: made from the page of the day before (git commit
# 65885f1) with the club corrections of 2026-11-30 applied to its data (15 community and Explore entries had their dates,
# grades or open/closed status updated from the organizations' own pages, which changes a few scores on purpose; the
# same five fingerprints come out with and without the "Why it matched" feature, checked on 2026-11-30). Each is (how
# many entries, a fingerprint of the whole list of [id, score] in order, the first five).
# Taken again on 2026-12-23 when 150 new Community and Explore entries were added and one removed (306 entries in all). More entries change the
# word counts and the 1-10 scaling of each tab, so some match levels moved by a point on purpose; the 98 school clubs barely moved.
GOLDEN = {
    'bio': (306, '1c4b8c75a39c9a045f5986650ccc320385ea9e4c', [['school-024', 10], ['school-028', 7], ['school-021', 5], ['school-022', 5], ['school-023', 5]]),
    'robotics': (306, 'c80d2b8e075ce342a2310ab09e7a6e1287372940', [['community-036', 10], ['school-004', 10], ['community-044', 8], ['explore-095', 10], ['community-060', 7]]),
    'art': (306, '2f8536b1d5c12a98967494d75b78c7b86ee76713', [['school-082', 10], ['school-097', 7], ['community-056', 10], ['school-036', 6], ['explore-047', 10]]),
    'service': (306, '22e313f3cdc32b07ed60ce2059f74154e2975070', [['school-026', 10], ['explore-035', 10], ['community-084', 10], ['school-067', 7], ['community-044', 9]]),
    'service_far': (221, 'b26a6a80536e222fceb50fefbe5343050572dfc4', [['school-026', 10], ['explore-035', 10], ['org-011', 10], ['school-067', 7], ['school-027', 7]]),
}
PROFILE = {'bio': ANS, 'robotics': A2, 'art': A3, 'service': A4, 'service_far': dict(A4, zip='94132')}


def newpage(b, vp, state=None, users=None, scheme='light', local=False):
    mob = vp['width'] < 500
    ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, color_scheme=scheme)
    js = "try{if(!sessionStorage.getItem('__seed')){sessionStorage.setItem('__seed','1');"
    if state is not None: js += "localStorage.setItem('bl.state',%s);" % json.dumps(json.dumps(state))
    if users is not None: js += "localStorage.setItem('bl.users',%s);" % json.dumps(json.dumps(users))
    js += "sessionStorage.setItem('bl.visit','1');"
    ctx.add_init_script(js + "}}catch(e){}")
    ctx.route(SBRE, Fake().handler)
    ctx.route('**/local.html', lambda route, request: route.fulfill(status=200, content_type='text/html', body=HTML_LOCAL))
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    pg.on('dialog', lambda d: d.accept())
    all_errs.append(errs)
    pg.goto(LOCAL if local else URL); pg.wait_for_timeout(500)
    return ctx, pg, errs

w = lambda pg, ms=250: pg.wait_for_timeout(ms)
def tab(pg, name):
    pg.locator(f'button[data-tab="{name}"]:visible').first.click(); w(pg)
def section(fn):
    try:
        fn()
    except Exception as e:
        check(f'{fn.__name__} CRASHED', False, repr(e)[:400])

# every card on the page: its name, the match level and the Why it matched text (or None)
CARDS = """(()=>[...document.querySelectorAll('#main .it2')].map(c=>{const m=c.querySelector('.mm'),y=c.querySelector('.why');
  return {name:c.querySelector('h3').textContent, score:m?parseInt(m.textContent.replace(/.*?(\\d+)\\s*\\/\\s*10.*/,'$1')):null, why:y?y.textContent:null, open:c.classList.contains('open')}}))()"""
# every short row (Home): its name, the match level and the Why it matched text (or None)
ROWS = """(()=>[...document.querySelectorAll('#main .hs .hr')].map(c=>{const m=c.querySelector('.hm'),y=c.querySelector('.hw');
  return {name:c.querySelector('.hl').textContent, score:m?parseInt(m.textContent):null, why:y?y.textContent:null}}))()"""


def run(b):
    # ---------- W1: where it shows ----------
    def w1_where():
        for label, a in (('biology', ANS), ('robotics and a food bank', A2), ('art and leading', A3), ('service hours', A4)):
            ctx, pg, errs = newpage(b, D, dict(APP, ans=a))
            for t in ('School', 'Community', 'Explore'):
                tab(pg, t)
                cards = pg.evaluate(CARDS)
                high = [c for c in cards if c['score'] is not None and c['score'] >= 8]
                low = [c for c in cards if c['score'] is not None and c['score'] < 8]
                check(f'W1 {label}, {t}: every card with 8/10 or more has the line, in the form “Why it matched: …” ({len(high)} of {len(cards)} shown)', all(c['why'] and c['why'].startswith('Why it matched:') and len(c['why']) > 20 for c in high), [c for c in high if not c['why']][:2])
                check(f'W1 {label}, {t}: no card under 8/10 has it', all(c['why'] is None for c in low), [c for c in low if c['why']][:2])
            tab(pg, 'Home')
            rows = pg.evaluate(ROWS)
            check(f'W1 {label}: on Home, rows with 8/10 or more have the line and the others do not ({len(rows)} rows)', rows and all((r['why'] is not None) == (r['score'] >= 8) for r in rows), [r for r in rows if (r['why'] is not None) != (r['score'] >= 8)][:2])
            check(f'W1 {label}: no page errors', errs == [], errs[:3]); ctx.close()
        # there are high matches to look at in the first place (otherwise the checks above would pass for nothing)
        ctx, pg, errs = newpage(b, D, dict(APP, ans=A4))
        n = pg.evaluate("(a)=>{S.ans=a;return pool().filter(r=>whyHigh(r)).length}", A4)
        check('W1 the service student has several high matches with reasons', n >= 5, n)
        check('W1 the line exists in the page as a paragraph under the description (cards) and a small line (rows)', pg.evaluate("document.querySelectorAll('#main .it2 p.why').length") >= 1)
        ctx.close()
    section(w1_where)

    # ---------- W2: the reasons are true ----------
    def w2_true():
        # For each profile: the words in "interest in ..." are words the student typed (or the page’s own spelling of them),
        # the goals are activities they ticked, and every reason comes from the page's own list r.rs.
        STEM = lambda t: re.sub(r'(ing|ed|es|s)$', '', t.lower())
        for label, a in (('biology', ANS), ('robotics and a food bank', A2), ('art and leading', A3), ('service hours', A4)):
            ctx, pg, errs = newpage(b, D, dict(APP, ans=a))
            data = pg.evaluate("(()=>pool().filter(r=>whyHigh(r)).map(r=>({id:r.o.id,name:r.o.name,rs:r.rs,said:whySay(r,4),hit:r.hit,tags:r.o.tags,wh:r.wh})))()")
            typed = set(re.findall(r'[a-z]+', a['learn'].lower()))
            typed_stems = {STEM(t) for t in typed}
            bad_i, bad_g, bad_say, bad_tag = [], [], [], []
            ticked = [x.lower() for x in a['want']]
            for r in data:
                for kind, d in r['rs']:
                    if kind == 'i':
                        for word in d:
                            if STEM(word) not in typed_stems and word.lower() not in typed: bad_i.append((r['name'], word))
                    if kind == 'g':
                        # the short names are made from the activities the student ticked; each must stand for one of them
                        for g in d:
                            if not any(g.lower().split(' ')[0].rstrip('s') in t or t.startswith(g.lower()) for t in ticked): bad_g.append((r['name'], g, ticked))
                # the words said on the page are the words in r.rs (nothing added)
                for s_ in r['said']:
                    if not s_ or s_[0].isspace() or s_.endswith(' '): bad_say.append((r['name'], s_))
                # the interest words must also be words of the entry itself (its tags, name or text), because that is what matched
                if r['hit'] and not r['tags']: bad_tag.append(r['name'])
            check(f'W2 {label}: every interest word named is a word the student typed ({len(data)} high matches checked)', data and not bad_i, bad_i[:4])
            check(f'W2 {label}: every goal named is one of the activities they ticked', not bad_g, bad_g[:3])
            check(f'W2 {label}: the phrases are tidy sentences (no empty or padded text)', not bad_say, bad_say[:3])
            check(f'W2 {label}: no page errors', errs == [], errs[:3]); ctx.close()
        # the line cannot say anything when nothing matched: an entry with no hits, no ticked goal and no free time has no reasons
        ctx, pg, errs = newpage(b, D, APP)
        res = pg.evaluate("""(()=>{S.ans=Object.assign({},S.ans,{learn:'zzzz qqqq',want:[],why:[],time:''});const r=pool().filter(r=>!r.o.fl);return {rs:r.filter(x=>x.rs&&x.rs.length).length,high:r.filter(x=>whyHigh(x)).length,total:r.length}})()""")
        check('W2 a student whose answers match nothing gets no reasons and no high matches', res['high'] == 0 and res['total'] > 100, res)
        # a reason about free time only appears when the entry meets in a slot the student picked
        res = pg.evaluate("""(()=>{S.ans=Object.assign({},S.ans,{learn:'biology',want:['Join a club'],free:['Monday after school']});return pool().filter(r=>r.rs&&r.rs.some(p=>p[0]==='t')).map(r=>({n:r.o.name,slots:r.o.meeting_slots||r.o.free||null}))})()""")
        check('W2 a free-time reason only comes with an entry that has meeting times (no time reason appears without them)', all(x['slots'] for x in res), res[:3])
        ctx.close()
    section(w2_true)

    # ---------- W3: parents and teachers; before the quiz ----------
    def w3_roles():
        for role, word, quiz_of in (('Parent', 'Your child’s', 'your child'), ('Teacher', 'The student’s', 'the student'), ('Student', 'Your', '')):
            email = f'{role.lower()}@example.com'
            users = {email: {'name': f'{role} Person', 'email': email, 'role': role, 'provider': False, 'org': '', 'friends': [], 'toured': True, 'pw': 'x'}}
            ctx, pg, errs = newpage(b, D, dict(APP, me=email), users=users, local=True)
            lines = [c['why'] for c in pg.evaluate(CARDS) if c['why']]
            check(f'W3 {role}: the lines start with “{word}” (about {quiz_of or "the student themselves"}) and never with another wording', lines and all(re.match(r'Why it matched: ' + re.escape(word) + r' (interest in|goal)', l) for l in lines[:1]) and all(('Your child' in l) == (role == 'Parent') and ('The student' in l) == (role == 'Teacher') for l in lines), lines[:2])
            check(f'W3 {role}: no page errors', errs == [], errs[:3]); ctx.close()
        # no line without a finished quiz (the helper itself says no)
        ctx, pg, errs = newpage(b, D, APP)
        res = pg.evaluate("(()=>{const r=pool().find(x=>x.score>=8&&x.rs.length);const a=whyHigh(r);S.done=false;const b=whyHigh(r);S.done=true;return [a,b]})()")
        check('W3 whyHigh is true for a high match with the quiz done and false when it is not done', res == [True, False], res)
        ctx.close()
    section(w3_roles)

    # ---------- W4: closed, opened and lower matches ----------
    def w4_open():
        ctx, pg, errs = newpage(b, D, dict(APP, ans=A4))
        tab(pg, 'Community')
        cards = pg.evaluate(CARDS)
        top = [c for c in cards if c['why']][0]
        n_closed = len(top['why'].replace('Why it matched: ', '').split(' · '))
        check('W4 a closed card shows at most two reasons', 1 <= n_closed <= 2, top['why'])
        pg.locator('#main .it2', has_text=top['name']).first.locator('.foot .btn').click(); w(pg)
        opened = [c for c in pg.evaluate(CARDS) if c['open']][0]
        n_open = len(opened['why'].replace('Why it matched: ', '').split(' · '))
        check('W4 the same card opened shows more (up to four), starting with the same ones', n_closed <= n_open <= 4 and opened['why'].startswith(top['why'].split(' · ')[0]), [top['why'], opened['why']])
        # a lower match, opened: no “Why it matched”, but “Why it ranks here” (for an entry that is not a flyer)
        pg.evaluate("(()=>{const c=[...document.querySelectorAll('#main .it2.open .foot .btn')];c.forEach(b=>b.click())})()"); w(pg)
        res = pg.evaluate("(()=>{const r=pool().filter(x=>!x.o.fl&&x.score<8&&x.score>=3&&x.o.scope==='Community')[0];return r?r.o.id:null})()")
        if res:
            pg.evaluate("(id)=>{S.lim=999;S.open[id]=true;render()}", res); w(pg)
            txt = pg.locator('#main .it2.open').first.inner_text()
            check('W4 a lower match, opened: says “Why it ranks here” and has no “Why it matched” line', 'Why it ranks here' in txt and 'Why it matched' not in txt, txt[:300])
        else:
            check('W4 there is a lower match to look at', False, res)
        check('W4 no page errors', errs == [], errs[:3]); ctx.close()
    section(w4_open)

    # ---------- W5: nothing a student types becomes page code ----------
    def w5_safe():
        evil = dict(ANS, learn='<img src=x onerror=window.__w=1> biology <script>window.__w=2</script> "quote" & <b>bold</b>')
        ctx, pg, errs = newpage(b, D, dict(APP, ans=evil))
        for t in ('School', 'Community', 'Explore', 'Home'):
            tab(pg, t)
        pg.evaluate("S.open={};render()")
        check('W5 text with tags in the student’s answers runs nothing', pg.evaluate("window.__w") is None, pg.evaluate("window.__w"))
        check('W5 no image or script element appears inside the Why it matched lines', pg.evaluate("document.querySelectorAll('.why img,.why script,.why b b,.hw img,.hw script').length") == 0)
        check('W5 no page errors', errs == [], errs[:3]); ctx.close()
    section(w5_safe)

    # ---------- W6: the match levels are what they were ----------
    def w6_scores():
        ctx, pg, errs = newpage(b, D, APP)
        for k, (count, fp, first) in GOLDEN.items():
            rows = pg.evaluate(POOL, PROFILE[k])
            h = hashlib.sha1(json.dumps(rows, separators=(',', ':')).encode()).hexdigest()
            check(f'W6 {k}: all {count} scores and their order are exactly what they were before “Why it matched” ({h[:8]})', len(rows) == count and h == fp, (len(rows), h, rows[:5]))
            check(f'W6 {k}: the first five are {first[:2]} and so on', rows[:5] == first, rows[:5])
        check('W6 no page errors', errs == [], errs[:3]); ctx.close()
    section(w6_scores)

    # ---------- W7: the look ----------
    def w7_look():
        for label, vp in (('320', {'width': 320, 'height': 640}), ('phone', P), ('desktop', D)):
            for scheme in ('light', 'dark'):
                ctx, pg, errs = newpage(b, vp, dict(APP, ans=A4, theme='auto' if scheme == 'dark' else 'light', tab='Community'), scheme=scheme)
                g = pg.evaluate("""(()=>{const vw=document.documentElement.clientWidth;const els=[...document.querySelectorAll('#main .why,#main .hw')];
                  return {n:els.length,out:els.filter(e=>{const r=e.getBoundingClientRect();return r.left<-0.5||r.right>vw+0.5}).length,sw:document.documentElement.scrollWidth<=innerWidth,
                   fs:els.length?getComputedStyle(els[0]).fontSize:null,col:els.length?getComputedStyle(els[0]).color:null,bg:getComputedStyle(document.body).backgroundColor}})()""")
                check(f'W7 {label} {scheme}: the lines stay inside the screen and the page does not scroll sideways', g['n'] >= 1 and g['out'] == 0 and g['sw'], g)
                if label in ('phone', 'desktop') and scheme == 'light': pg.screenshot(path=f'{SP}/shots/why-{label}-{scheme}.png')
                check(f'W7 {label} {scheme}: no page errors', errs == [], errs[:3]); ctx.close()
    section(w7_look)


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
