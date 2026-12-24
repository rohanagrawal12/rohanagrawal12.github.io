"""
Tests for the school search box in the quiz, the school and college lists, and the national clubs and groups.

What this covers:
  D1  the list files in data/schools/ (ten ZIP files and the colleges file): shape, content and size
  D2  the national entries (school clubs and community groups): shape, the same data in the page and in the JSON file,
      and who sees them
  D3  the national entries leave the Village School and Houston lists and scores exactly as they were
  S1  quiz page 1: question order, and which file is loaded when (nothing before the question is shown)
  S2  typing: narrowing, ranking by ZIP, Saint/St, apostrophes and accents, "the", the keyboard, screen reader labels
  S3  picking, Change, The Village School quick pick, typing the name by hand
  S4  a list that cannot load, and text from the list never turning into page code
  S5  college students: the colleges file, nicknames (MIT, UCLA), and a grade change clears a school that does not fit
  S6  the school reaches the account (pretend Supabase) and comes back on another device
  S7  phone and desktop layout

Most checks use a small pretend school list (so the answers never change when the real list is rebuilt); D1, one check in S1
and one in S2 use the real files. Run it from the repo folder:
    python3 tools/test/test_school.py
"""
import json, os, re, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8780
URL = f'http://127.0.0.1:{PORT}/index.html'
srv = subprocess.Popen(['python3', '-I', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=REPO, stdout=DEVNULL, stderr=DEVNULL)
time.sleep(1.0)

results = []; all_errs = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(detail)[:300]) if (detail != '' and not ok) else ''), flush=True)

D = {'width': 1440, 'height': 900}
P = {'width': 390, 'height': 844}
PW = 'secret1'
QUIZ0 = {'stage': 'quiz', 'step': 0, 'seen': True, 'done': False, 'theme': 'light', 'ans': {}}
ANS = {'grade': '10th grade', 'school': 'The Village School', 'zip': '77095', 'learn': 'biology and chemistry', 'want': ['Join a club'], 'why': ['Trying new things'], 'time': '3-5 hours'}
APP = {'stage': 'app', 'tab': 'School', 'seen': True, 'done': True, 'theme': 'light', 'ans': ANS}
# pages 2 to 4 of the quiz, filled in quickly (page 1 is done by hand in the tests that need it)
FILL = """(()=>{for(const q of PAGES[S.step].q){if(q.opt)continue;const o=q.o||[];S.ans[q.id]=q.k==='text'?'I like robotics, biology and helping people':(q.k==='select'||q.k==='radio')?o[0]:q.k==='skills'?(S.ans.skills||{}):[o[0]]}})()"""

# ---- a small pretend school list (the files the page asks for are answered from this) ----
SCHOOLS = {
    '7': [
        ["The Village School", "Houston", "TX", "77077", "r", "v1", "https://www.thevillageschool.example.org"],
        ["Lincoln High School", "Houston", "TX", "77004", "p", "l1", ""],
        ["Lincoln High School", "Dallas", "TX", "75211", "p", "l2", ""],
        ["Lincoln Academy", "Austin", "TX", "78701", "r", "l3", ""],
        ["Abraham Lincoln High School", "Fort Worth", "TX", "76102", "p", "l4", ""],
        ["Lincoln Park Academy", "Tulsa", "OK", "74101", "p", "l5", ""],
        ["Lincoln Charter School", "Norman", "OK", "73069", "p", "l6", ""],
        ["Lincoln Elementary and High School of the Arts", "Houston", "TX", "77006", "p", "l7", ""],
        ["St. Mary's Academy", "Houston", "TX", "77002", "r", "m1", ""],
        ["Colegio San José", "San Antonio", "TX", "78201", "r", "j1", ""],
        ["O'Connell High School", "Houston", "TX", "77005", "r", "o1", ""],
        ["Village School of Dallas", "Dallas", "TX", "75201", "r", "v2", ""],
        ["<img src=x onerror=window.__x=1> High School", "Houston", "TX", "77003", "r", "x1", "javascript:window.__y=1"],
        ['Quote "Q" Academy', "Houston", "TX", "77009", "r", "q1", 'https://quote.example.org/a?b="c"'],
        ["Information Technology & Software Engineering Magnet High Sc", "Houston", "TX", "77010", "p", "t1", ""],
    ],
    '9': [
        ["Saint Mary's High School", "Berkeley", "CA", "94705", "r", "m2", ""],
        ["Lincoln High School", "San Francisco", "CA", "94122", "p", "l8", "https://lincoln-sf.example.org"],
    ],
}
COLLEGES = [
    ["Massachusetts Institute of Technology", "Cambridge", "MA", "", "c", "c1", "https://web.mit.edu", "MIT, M.I.T."],
    ["Mitchell College", "New London", "CT", "", "c", "c2", "https://mitchell.example.edu"],
    ["University of Texas at Austin", "Austin", "TX", "", "c", "c3", "https://utexas.example.edu", "UT Austin"],
    ["University of North Texas", "Denton", "TX", "", "c", "c4", "https://unt.example.edu", "UNT"],
    ["University of California - Los Angeles", "Los Angeles", "CA", "", "c", "c5", "", "UCLA"],
]

def newpage(b, vp, fake, state=None, sb=None, users=None, visit=True, scheme='light', schools=SCHOOLS, colleges=COLLEGES, fail=False, strip=False):
    """A fresh page. schools / colleges: the pretend lists to answer with (None: let the real files through). fail: every
    list file answers 500. strip: serve index.html without the national entries. reqs: the list files asked for."""
    if state is not None:
        state = dict(state); state.setdefault('toured', True)
    if users is not None:
        users = {k: dict(v, toured=v.get('toured', True)) for k, v in users.items()}
    mob = vp['width'] < 500
    ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, color_scheme=scheme)
    js = "try{if(!sessionStorage.getItem('__seed')){sessionStorage.setItem('__seed','1');"
    if state is not None: js += "localStorage.setItem('bl.state',%s);" % json.dumps(json.dumps(state))
    if sb is not None: js += "localStorage.setItem('bl.sb',%s);" % json.dumps(json.dumps(sb))
    if users is not None: js += "localStorage.setItem('bl.users',%s);" % json.dumps(json.dumps(users))
    if visit: js += "sessionStorage.setItem('bl.visit','1');"
    ctx.add_init_script(js + "}}catch(e){}")
    ctx.route(SBRE, fake.handler)
    reqs = []
    def files(route):
        name = route.request.url.split('/')[-1]
        reqs.append(name)
        if fail:
            route.fulfill(status=500, body='no'); return
        m = re.fullmatch(r'z(\d)\.json', name)
        rows = SCHOOLS_OR_NONE(schools, colleges, m.group(1) if m else 'c')
        if rows is None:
            route.fulfill(status=404, body='no')
        else:
            route.fulfill(status=200, content_type='application/json', body=json.dumps(rows))
    if schools is not None or fail:
        ctx.route(re.compile(r'.*/data/schools/[^/]+\.json'), files)
    else:
        ctx.route(re.compile(r'.*/data/schools/[^/]+\.json'), lambda route: (reqs.append(route.request.url.split('/')[-1]), route.continue_()))
    if strip:
        def page(route):
            t = open(os.path.join(REPO, 'index.html'), encoding='utf-8').read().split('\n')
            a = next(i for i, l in enumerate(t) if l.startswith('// ---- The national entries'))
            z = next(i for i, l in enumerate(t) if l.startswith('// ---- End of the national entries'))
            t[a:z + 1] = ['DATA.chapters=[];DATA.orgs=[];']
            route.fulfill(status=200, content_type='text/html', body='\n'.join(t))
        ctx.route(re.compile(r'.*/index\.html$'), page)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    pg.on('dialog', lambda d: (errs.append('dialog: ' + d.message), d.accept()))
    all_errs.append(errs)
    pg.goto(URL); pg.wait_for_timeout(500)
    return ctx, pg, errs, reqs

def SCHOOLS_OR_NONE(schools, colleges, key):
    if key == 'c':
        return colleges
    return (schools or {}).get(key)

w = lambda pg, ms=250: pg.wait_for_timeout(ms)
def txt(pg, sel='body'):
    return pg.locator(sel).inner_text()
def opts_raw(pg):
    """Every option as the two lines the page shows: [first line, second line]."""
    return pg.eval_on_selector_all('#sc_list .sco', "els=>els.map(e=>[e.querySelector('b').textContent,e.querySelector('small').textContent])")
def opts(pg):
    """Every option as [name, 'City, ST ZIP'] (a college has no ZIP). The page now shows "name · city, state" on the first line
    (plus the ZIP when two options would read the same) and "ZIP · kind of school" on the second; this puts the pieces back
    together so the checks below can read them the old way. The new look itself is checked in S9."""
    out = []
    for b_, s_ in opts_raw(pg):
        name, _, place = b_.partition(' · ')
        m = re.match(r'^(.*?)( \d{5})?$', place)
        place, zip_dup = m.group(1), (m.group(2) or '').strip()
        zip_ = zip_dup or (s_.split(' · ')[0] if re.match(r'\d{5}', s_) else '')
        out.append([name, (place + ' ' + zip_).strip()])
    return out
def names(pg):
    return [o[0] for o in opts(pg)]
def typ(pg, text):
    pg.fill('#sc_in', text); w(pg, 120)
def note(pg):
    return pg.locator('#sc_note').inner_text()
def quiz_page(b, grade='10th grade', zip_='77095', **kw):
    """A guest on quiz page 1 with the grade and ZIP code filled in."""
    ctx, pg, errs, reqs = newpage(b, kw.pop('vp', P), Fake(), state=QUIZ0, **kw)
    if grade: pg.select_option('select[data-id="grade"]', grade)
    if zip_: pg.fill('input[data-id="zip"]', zip_)
    w(pg, 250)
    return ctx, pg, errs, reqs
def section(fn):
    try:
        fn()
    except Exception as e:
        check(f'{fn.__name__} CRASHED', False, repr(e)[:400])


def load_json(name):
    with open(os.path.join(REPO, 'data', 'schools', name), encoding='utf-8') as f:
        return json.load(f)


def run(b):
    # ---------- D1: the list files ----------
    def d1_files():
        z = {d: load_json('z%d.json' % d) for d in range(10)}
        col = load_json('colleges.json')
        check('D1 all eleven list files exist and are lists', all(isinstance(v, list) and v for v in z.values()) and isinstance(col, list) and col, [len(v) for v in z.values()])
        rows = [(d, r) for d, v in z.items() for r in v]
        check('D1 about 33,000 to 40,000 high schools in total', 30000 <= len(rows) <= 40000, len(rows))
        check('D1 about 5,000 to 8,000 colleges', 5000 <= len(col) <= 8000, len(col))
        bad = [r for d, r in rows if len(r) != 6 or not all(isinstance(x, str) for x in r)]
        check('D1 every school line is exactly six pieces of text: name, city, state, ZIP, kind, id', bad == [], bad[:2])
        bad = [r for d, r in rows if not (re.fullmatch(r'\d{5}', r[3]) and r[3][0] == str(d))]
        check('D1 every school is in the file for the first digit of its ZIP code, with a 5-digit ZIP', bad == [], bad[:2])
        bad = [r for d, r in rows if not (re.fullmatch(r'[A-Z]{2}', r[2]) and r[4] in ('p', 'r') and 0 < len(r[0]) <= 80 and 0 < len(r[1]) <= 40 and 0 < len(r[5]) <= 20)]
        check('D1 every school has a two-letter state, kind p or r, and sensible name, city and id lengths', bad == [], bad[:2])
        bad = [r for d, r in rows if re.search(r'[<>\x00-\x1f\x7f]', ''.join(r)) or r[0] != r[0].strip() or '  ' in r[0] or r[1] != r[1].strip()]
        check('D1 no school has angle brackets, control characters or stray spaces', bad == [], bad[:2])
        keys = [(re.sub(r'[^a-z0-9]+', ' ', r[0].lower()), r[1].lower(), r[2], r[3]) for d, r in rows]
        check('D1 no school is listed twice (same name, city, state and ZIP)', len(keys) == len(set(keys)), len(keys) - len(set(keys)))
        check('D1 no school id is used twice', len({r[5] for d, r in rows}) == len(rows), len(rows) - len({r[5] for d, r in rows}))
        states = {r[2] for d, r in rows}
        S50 = set('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC'.split())
        check('D1 all 50 states and DC have schools', S50 <= states, sorted(S50 - states))
        bad = [r for r in col if not (len(r) in (7, 8) and all(isinstance(x, str) for x in r) and r[3] == '' and r[4] == 'c' and re.fullmatch(r'c\d+', r[5]) and re.fullmatch(r'[A-Z]{2}', r[2]) and 0 < len(r[0]) <= 80)]
        check('D1 every college line has seven or eight pieces: no ZIP, kind c, an id starting with c', bad == [], bad[:2])
        bad = [r for r in col if not (r[6] == '' or re.fullmatch(r'https://[a-z0-9][a-z0-9.-]*\.[a-z]{2,}', r[6])) or (len(r) == 8 and not (0 < len(r[7]) <= 80))]
        check('D1 college web addresses are plain https domains (or empty) and nicknames are short', bad == [], bad[:2])
        bad = [r for r in col if re.search(r'[<>\x00-\x1f\x7f]', ''.join(r))]
        check('D1 no college has angle brackets or control characters', bad == [], bad[:2])
        check('D1 about 4,000 colleges have a web address', sum(1 for r in col if r[6]) > 3500, sum(1 for r in col if r[6]))
        check('D1 all 50 states have colleges', S50 - {'DC'} <= {r[2] for r in col}, sorted(S50 - {r[2] for r in col}))
        check('D1 well-known colleges are there with their nicknames', all(any(r[0] == n and (len(r) == 8 and a in r[7]) for r in col) for n, a in (('Massachusetts Institute of Technology', 'MIT'), ('University of Texas at Austin', 'UT Austin'), ('Texas Southern University', 'TSU'))))
        v = [r for r in z[7] if r[0] == 'The Village School' and r[1] == 'Houston' and r[2] == 'TX']
        check('D1 The Village School in Houston is in the list exactly once, as a private school with a Houston-area ZIP', len(v) == 1 and v[0][4] == 'r' and re.fullmatch(r'77[0-5]\d\d', v[0][3]), v)
        sizes = [os.path.getsize(os.path.join(REPO, 'data', 'schools', n)) for n in os.listdir(os.path.join(REPO, 'data', 'schools')) if n.endswith('.json')]
        check('D1 each file is under 700 KB and together they are under 4 MB (a phone only loads one or two)', max(sizes) < 700_000 and sum(sizes) < 4_000_000, (max(sizes), sum(sizes)))
        readme = open(os.path.join(REPO, 'data', 'schools', 'README.md'), encoding='utf-8').read() if os.path.exists(os.path.join(REPO, 'data', 'schools', 'README.md')) else ''
        check('D1 data/schools/README.md says where the lists come from', 'CyberSkyline' in readme and 'NCES' in readme, readme[:100])
        # added 2026-11-30: a friend saw schools called "Reedy H S" and could not find them by typing "high school"
        short = [r[0] for d, r in rows if re.search(r"(?<![-/\w])(H S|Hs|HS|H\.S\.|SHS|JSHS)(?![-/\w])|( Sch| Schl| Acad| Acads)$", r[0])]
        check('D1 the short forms (H S, Hs, HS, Sch, Acad ...) are written out in full in the high school names', short == [], short[:5])
        check('D1 writing the names out merged no two schools: still 33,760 high schools', len(rows) == 33760, len(rows))
        check('D1 the README says the short forms were written out in full', 'out in full' in readme, '')
    section(d1_files)

    # ---------- D2: the national entries ----------
    def d2_national():
        with open(os.path.join(REPO, 'data', 'opportunities.json'), encoding='utf-8') as f:
            J = json.load(f)
        ch, og = J['chapters'], J['orgs']
        check('D2 the JSON file has 37 national school clubs and 15 national community groups', (len(ch), len(og)) == (37, 15), (len(ch), len(og)))
        allx = ch + og
        check('D2 each one is marked nat:1, has the right scope and an id like chapter-001 or org-001', all(e['nat'] == 1 for e in allx) and all(e['scope'] == 'School' and re.fullmatch(r'chapter-\d{3}', e['id']) for e in ch) and all(e['scope'] == 'Community' and re.fullmatch(r'org-\d{3}', e['id']) for e in og))
        check('D2 ids and names are all different', len({e['id'] for e in allx}) == 52 and len({e['name'] for e in allx}) == 52)
        check('D2 each has an https link, a description, 3 or more tags, 3 or more good-fit phrases and a how-to-join line', all(e['link'].startswith('https://') and e['description'] and len(e['tags']) >= 3 and len(e['good_fit_if_you_are']) >= 3 and e['how_to_join'] for e in allx))
        check('D2 no dollar amounts and no years (they go out of date)', not any('$' in json.dumps(e) or re.search(r'\b(19|20)\d\d\b', json.dumps(e)) for e in allx))
        check('D2 every entry has a short grades line (the page’s grade filters read it: a range like 9-12, “Ages 14-18”, words like “High school”, or Varies)', all(0 < len(e['grades']) <= 80 and '$' not in e['grades'] for e in allx), sorted({e['grades'] for e in allx}))
        ctx, pg, errs, reqs = newpage(b, D, Fake(), state=APP)
        keep = ['id', 'scope', 'name', 'type', 'category', 'description', 'good_fit_if_you_are', 'grades', 'tags', 'activity_keys', 'link', 'how_to_join', 'status', 'nat']
        pj = pg.evaluate("(k)=>JSON.stringify([DATA.chapters,DATA.orgs].map(l=>l.map(o=>Object.fromEntries(k.map(x=>[x,o[x]])))))", keep)
        check('D2 the page holds the same 37 + 15 entries as the JSON file (name, text, grades, tags, link and the rest)', json.loads(pj) == [[{k: e[k] for k in keep} for e in ch], [{k: e[k] for k in keep} for e in og]])
        pg.evaluate("go('Home')"); w(pg, 150)
        t = txt(pg, 'body')
        # who sees what
        def counts(ans):
            return pg.evaluate("""(ans)=>{S.ans=ans;const p=pool();const c=s=>p.filter(r=>r.o.scope===s&&!r.o.nat&&!r.o.fl).length,n=s=>p.filter(r=>r.o.scope===s&&r.o.nat).length;return{school:c('School'),community:c('Community'),explore:c('Explore'),chapters:n('School'),orgs:n('Community')}}""", ans)
        LOW = dict(ANS, school='Lowell High', schoolId='x1', schoolPlace='San Francisco, CA')
        check('D2 Village School + Houston: 98 school clubs, 100 Houston ones, 108 programs, and no national entries', counts(ANS) == dict(school=98, community=100, explore=108, chapters=0, orgs=0), counts(ANS))
        check('D2 another school + Houston: the 37 national clubs, the 100 Houston ones, 108 programs', counts(dict(LOW, zip='77095')) == dict(school=0, community=100, explore=108, chapters=37, orgs=0), counts(dict(LOW, zip='77095')))
        check('D2 another school + far away: the 37 national clubs, the 15 national groups, 108 programs, none of the Houston or Village ones', counts(dict(LOW, zip='94132')) == dict(school=0, community=0, explore=108, chapters=37, orgs=15), counts(dict(LOW, zip='94132')))
        check('D2 Village School + far away: the 98 school clubs and the 15 national groups', counts(dict(ANS, zip='94132')) == dict(school=98, community=0, explore=108, chapters=0, orgs=15), counts(dict(ANS, zip='94132')))
        hs_only = [e['name'] for e in ch if re.search(r'^\d+-\d+$|high school', e['grades'], re.I) and not re.search('college', e['grades'], re.I)]
        c2 = counts(dict(LOW, zip='94132', grade='College freshman'))
        check('D2 a college student is not shown the clubs that are only for school-age students', c2['chapters'] == 37 - len(hs_only) and 0 < len(hs_only) < 37 and c2['orgs'] == 15, (c2, len(hs_only)))
        names_c = pg.evaluate("S.ans=%s;pool().filter(r=>r.o.nat&&r.o.scope==='School').map(r=>r.o.name)" % json.dumps(dict(LOW, zip='94132', grade='College freshman')))
        check('D2 for a college student the hidden ones are exactly those, and others (such as Habitat for Humanity campus chapters) stay', not (set(names_c) & set(hs_only)) and len(names_c) == 37 - len(hs_only), (len(names_c), hs_only[:4]))
        check('D2 no page errors', errs == [], errs[:3])
        ctx.close()
        # the welcome screens still count only the original lists: 98 school clubs, 100 Houston opportunities, 108 programs
        ctx, pg, errs, reqs = newpage(b, D, Fake(), state={'stage': 'intro', 'slide': 2, 'seen': True, 'done': False, 'theme': 'light', 'ans': {}}, visit=True)
        pg.evaluate("S.stage='intro';S.slide=2;render()"); w(pg, 300)
        t3 = txt(pg, '#full')
        nums = pg.evaluate("[...document.querySelectorAll('.w-nums b, .w-nums strong, .w-nums .n')].map(e=>e.textContent)")
        check('D2 the three big numbers on the Get started screen are now 98, 100 and 108', ['98', '100', '108'] == [x for x in nums] or all(x in t3 for x in ('98', '100', '108')), (nums, t3[:300]))
        pg.evaluate("S.slide=1;render()"); w(pg, 300)
        t2 = txt(pg, '#full')
        check('D2 the About us screen still says it ranks 306 opportunities (not 358)', 'ranks 306 opportunities' in t2 and '358' not in t2, re.findall(r'ranks \d+ opportunities', t2))
        ctx.close()
    section(d2_national)

    # ---------- D3: nothing changes for the Village School and Houston ----------
    def d3_isolation():
        A1 = ANS
        A2 = dict(ANS, learn='robotics, coding and engineering, and helping at a food bank', want=['Volunteer', 'Compete'], why=['Building skills'], time='1-2 hours')
        A3 = dict(ANS, learn='art, music and theater, I want to perform and lead a team', want=['Lead'], why=['Making friends'], time='6-8 hours', gender='Girl')
        far = lambda a: dict(a, zip='94132')
        LOW = lambda a: dict(a, school='Lowell High', schoolId='x1', schoolPlace='San Francisco, CA')
        JS = "(ans)=>{S.ans=ans;return JSON.stringify(pool().map(r=>[r.o.id,r.score]))}"
        ctx1, pg1, e1, _ = newpage(b, D, Fake(), state=APP)
        ctx2, pg2, e2, _ = newpage(b, D, Fake(), state=APP, strip=True)
        check('D3 the stripped page really has no national entries and the normal one has 52', pg2.evaluate("DATA.chapters.length+DATA.orgs.length") == 0 and pg1.evaluate("DATA.chapters.length+DATA.orgs.length") == 52)
        is_nat = lambda i: i.startswith('chapter-') or i.startswith('org-')
        for label, a, strip_nat in (('Village + Houston', A1, True), ('Village + Houston (other answers)', A2, True), ('Village + Houston (more answers)', A3, True),
                                    ('Village + far away', far(A1), True), ('Village + far away (other answers)', far(A2), True),
                                    ('another school + Houston', LOW(A1), True), ('another school + Houston (other answers)', LOW(A2), True)):
            n = json.loads(pg1.evaluate(JS, a)); s = json.loads(pg2.evaluate(JS, a))
            n = [x for x in n if not is_nat(x[0])]
            check(f'D3 {label}: every school, Houston and Explore entry keeps exactly the same match score with and without the national entries ({len(s)} entries)', n == s and len(s) > 20, (len(n), len(s), [x for x in n if x not in s][:3]))
        check('D3 no page errors', e1 == [] and e2 == [], (e1 + e2)[:3])
        ctx1.close(); ctx2.close()
    section(d3_isolation)

    # ---------- S1: page 1 and when the files load ----------
    def s1_page():
        ctx, pg, errs, reqs = newpage(b, P, Fake(), state=QUIZ0)
        ids = pg.evaluate("PAGES[0].q.map(q=>q.id)")
        dom = pg.evaluate("[...document.querySelectorAll('#full .q [data-id], #full .q #sc_in')].map(e=>e.dataset.id||e.id)")
        check('S1 quiz page 1 asks grade, ZIP code, school, then (optional) boy or girl, in that order', ids == ['grade', 'zip', 'school', 'gender'] and dom[:3] == ['grade', 'zip', 'sc_in'], (ids, dom))
        check('S1 the school question is a search box, not a long list of choices', pg.locator('#sc_in').count() == 1 and pg.get_attribute('#sc_in', 'role') == 'combobox' and pg.locator('select[data-id="school"]').count() == 0)
        check('S1 nothing is loaded before the person types a ZIP code', reqs == [], reqs)
        pg.select_option('select[data-id="grade"]', '10th grade'); w(pg, 200)
        check('S1 picking a grade loads nothing either', reqs == [], reqs)
        pg.fill('input[data-id="zip"]', '77095'); w(pg, 400)
        check('S1 a ZIP code starting with 7 loads only the file for 7', reqs == ['z7.json'], reqs)
        pg.fill('input[data-id="zip"]', '94122'); w(pg, 400)
        check('S1 changing the ZIP to one starting with 9 loads the file for 9 too, once', reqs == ['z7.json', 'z9.json'], reqs)
        pg.fill('input[data-id="zip"]', '94123'); w(pg, 300)
        check('S1 typing more of the same ZIP loads nothing again', reqs == ['z7.json', 'z9.json'], reqs)
        check('S1 no page errors', errs == [], errs[:3])
        ctx.close()
        for st in ({'stage': 'intro', 'slide': 0}, {'stage': 'auth'}, {'stage': 'prompt'}):
            ctx, pg, errs, reqs = newpage(b, P, Fake(), state=dict(QUIZ0, **st))
            check(f'S1 the {st["stage"]} screen loads no school file', reqs == [], reqs)
            ctx.close()
        # no ZIP yet and two letters typed: every file is loaded, so the search still works
        ctx, pg, errs, reqs = quiz_page(b, zip_=None)
        pg.click('#sc_in'); pg.keyboard.type('lin', delay=20); w(pg, 600)
        check('S1 typing before a ZIP code is given loads all ten files', sorted(reqs) == ['z%d.json' % d for d in range(10)], reqs)
        check('S1 and the search finds schools from every file', 'Lincoln High School' in names(pg), names(pg))
        ctx.close()
        # the real files, no pretend list
        ctx, pg, errs, reqs = quiz_page(b, schools=None, colleges=None)
        pg.click('#sc_in'); pg.keyboard.type('village sch', delay=20); w(pg, 500)
        o = opts(pg)
        check('S1 real list: typing "village sch" in a Houston ZIP puts The Village School, Houston first', o and o[0] == ['The Village School', 'Houston, TX 77077'], o[:3])
        check('S1 real list: only the one file for 7 was loaded', reqs == ['z7.json'], reqs)
        check('S1 real list: no page errors', errs == [], errs[:3])
        ctx.close()
    section(s1_page)

    # ---------- S2: typing ----------
    def s2_typing():
        ctx, pg, errs, reqs = quiz_page(b)
        pg.click('#sc_in')
        check('S2 an empty box shows no list and no note', pg.locator('#sc_list').is_hidden() and note(pg) == '')
        typ(pg, 'l')
        check('S2 one letter shows nothing', opts(pg) == [] and pg.locator('#sc_list').is_hidden() and pg.get_attribute('#sc_in', 'aria-expanded') == 'false')
        typ(pg, '   ')
        check('S2 spaces only show nothing', opts(pg) == [])
        typ(pg, 'li')
        check('S2 two letters show up to five schools, and the list opens', 1 <= len(opts(pg)) <= 5 and pg.locator('#sc_list').is_visible() and pg.get_attribute('#sc_in', 'aria-expanded') == 'true', opts(pg))
        typ(pg, 'lincoln')
        o = opts(pg)
        check('S2 "lincoln" shows exactly five, and says how many there are in all', len(o) == 5 and note(pg) == 'Showing 5 of 7 schools. Keep typing to narrow it down.', (len(o), note(pg)))
        check('S2 each option shows the name, then city, state and ZIP', o[0][1] and re.fullmatch(r'[A-Za-z .]+, [A-Z]{2} \d{5}', o[0][1]), o[0])
        check('S2 for a Houston ZIP the Houston “Lincoln” schools come first', o[0][1].startswith('Houston, TX') and o[1][1].startswith('Houston, TX'), o)
        typ(pg, 'lincoln high')
        check('S2 "lincoln high" narrows it down', set(names(pg)) <= {'Lincoln High School', 'Lincoln Elementary and High School of the Arts', 'Abraham Lincoln High School'} and len(names(pg)) == 4, names(pg))
        typ(pg, 'lincoln high school dallas')
        check('S2 a city name narrows it to one school, and then there is no note', len(opts(pg)) == 1 and opts(pg)[0] == ['Lincoln High School', 'Dallas, TX 75211'] and note(pg) == '', (opts(pg), note(pg)))
        typ(pg, 'lincoln academy')
        check('S2 the exact name comes before longer ones', names(pg)[0] == 'Lincoln Academy', names(pg))
        typ(pg, 'LINCOLN   HIGH')
        check('S2 capitals and extra spaces do not matter', len(opts(pg)) == 4, names(pg))
        typ(pg, 'lincon')
        check('S2 a misspelled word finds nothing and says so, with a link to search every state', opts(pg) == [] and note(pg) == 'No school found. Check the spelling, or search every state.' and pg.locator('#sc_all').is_visible(), (opts(pg), note(pg)))
        typ(pg, 'st mary')
        check('S2 "st mary" finds St. Mary’s Academy', names(pg) == ["St. Mary's Academy"], names(pg))
        typ(pg, 'saint mary')
        check('S2 "saint mary" finds it too (St and Saint are the same)', names(pg) == ["St. Mary's Academy"], names(pg))
        typ(pg, "st. mary's")
        check('S2 "st. mary’s" with the dot and apostrophe finds it', names(pg) == ["St. Mary's Academy"], names(pg))
        for q in ('oconnell', "o'connell", 'o’connell', "O'CONNELL"):
            typ(pg, q)
            check(f'S2 {q!r} finds O’Connell High School', names(pg) == ["O'Connell High School"], names(pg))
        for q in ('jose', 'josé', 'san jose'):
            typ(pg, q)
            check(f'S2 {q!r} finds Colegio San José (accents do not matter)', names(pg) == ['Colegio San José'], names(pg))
        typ(pg, 'village')
        check('S2 "village" lists The Village School first (a Houston ZIP), then Village School of Dallas', names(pg) == ['The Village School', 'Village School of Dallas'], names(pg))
        typ(pg, 'the village')
        check('S2 "the village" finds the same, and a leading “the” does not hide it', names(pg)[0] == 'The Village School', names(pg))
        typ(pg, 'village school of')
        check('S2 "village school of" finds the Dallas one first', names(pg)[0] == 'Village School of Dallas', names(pg))
        typ(pg, 'saint mary')
        check('S2 the school in the other file is not there until that file is loaded', names(pg) == ["St. Mary's Academy"] and reqs == ['z7.json'], (names(pg), reqs))
        typ(pg, 'lincon'); pg.click('#sc_all'); w(pg, 600)
        check('S2 "Search every state" loads the other nine files', sorted(set(reqs)) == ['z%d.json' % d for d in range(10)], reqs)
        check('S2 and the link goes away', pg.locator('#sc_all').is_hidden())
        typ(pg, 'saint mary')
        check('S2 now Saint Mary’s High School in Berkeley is found as well', set(names(pg)) == {"St. Mary's Academy", "Saint Mary's High School"}, names(pg))
        typ(pg, 'lincoln')
        check('S2 and “lincoln” now counts all eight, from every file', 'of 8 schools' in note(pg), note(pg))
        check('S2 no page errors', errs == [], errs[:3])
        ctx.close()
        # ranking follows the ZIP code
        for zip_, city in (('75211', 'Dallas'), ('94123', 'San Francisco'), ('78701', 'Austin')):
            ctx, pg, errs, reqs = quiz_page(b, zip_=zip_)
            pg.click('#sc_in'); typ(pg, 'lincoln')
            w(pg, 400); typ(pg, 'lincoln')
            if zip_ == '94123':
                pg.click('#sc_all') if pg.locator('#sc_all').is_visible() else None
                w(pg, 500); typ(pg, 'lincoln')
            o = opts(pg)
            check(f'S2 with ZIP {zip_} the first “lincoln” is the one in {city}', o and o[0][1].startswith(city + ', '), o[:2])
            ctx.close()
        # the keyboard and the screen reader labels
        ctx, pg, errs, reqs = quiz_page(b, vp=D)
        pg.click('#sc_in'); pg.keyboard.type('lincoln', delay=15); w(pg, 250)
        check('S2 the box is a combobox, the list a listbox and each choice an option', pg.get_attribute('#sc_in', 'role') == 'combobox' and pg.get_attribute('#sc_in', 'aria-controls') == 'sc_list' and pg.get_attribute('#sc_in', 'aria-autocomplete') == 'list' and pg.get_attribute('#sc_list', 'role') == 'listbox' and pg.locator('#sc_list [role=option]').count() == 5)
        check('S2 the box has a label for screen readers', (pg.get_attribute('#sc_in', 'aria-label') or '').startswith('What school'), pg.get_attribute('#sc_in', 'aria-label'))
        check('S2 the note under the box is announced politely', pg.get_attribute('#sc_note', 'aria-live') == 'polite')
        pg.keyboard.press('ArrowDown'); w(pg, 80)
        check('S2 the down arrow highlights the first choice and tells screen readers', pg.get_attribute('#sc_in', 'aria-activedescendant') == 'sc_o0' and pg.get_attribute('#sc_o0', 'aria-selected') == 'true' and 'on' in pg.get_attribute('#sc_o0', 'class'))
        pg.keyboard.press('ArrowDown'); pg.keyboard.press('ArrowDown'); w(pg, 80)
        check('S2 the down arrow moves on', pg.get_attribute('#sc_in', 'aria-activedescendant') == 'sc_o2' and pg.get_attribute('#sc_o0', 'aria-selected') == 'false')
        pg.keyboard.press('ArrowUp'); w(pg, 80)
        check('S2 the up arrow moves back', pg.get_attribute('#sc_in', 'aria-activedescendant') == 'sc_o1')
        pg.keyboard.press('ArrowUp'); pg.keyboard.press('ArrowUp'); w(pg, 80)
        check('S2 the up arrow from the first goes round to the last', pg.get_attribute('#sc_in', 'aria-activedescendant') == 'sc_o4')
        pg.keyboard.press('Escape'); w(pg, 80)
        check('S2 Escape closes the list', pg.locator('#sc_list').is_hidden() and pg.get_attribute('#sc_in', 'aria-expanded') == 'false')
        typ(pg, 'lincoln'); pg.keyboard.press('ArrowDown'); pg.keyboard.press('ArrowDown'); second = names(pg)[1]; second_place = opts(pg)[1][1]
        pg.keyboard.press('Enter'); w(pg, 250)
        check('S2 Enter picks the highlighted school', pg.evaluate("S.ans.school") == second and pg.evaluate("S.ans.schoolPlace") == second_place.rsplit(' ', 1)[0], (pg.evaluate("S.ans.school"), second))
        pg.click('.scc [data-act="schoolchange"]'); w(pg, 200)
        typ(pg, 'village'); pg.keyboard.press('Enter'); w(pg, 250)
        check('S2 Enter with nothing highlighted picks the top choice', pg.evaluate("S.ans.school") == 'The Village School', pg.evaluate("S.ans.school"))
        check('S2 no page errors', errs == [], errs[:3])
        ctx.close()
    section(s2_typing)

    # ---------- S3: picking ----------
    def s3_pick():
        ctx, pg, errs, reqs = quiz_page(b)
        pg.click('#sc_in'); typ(pg, 'lincoln high school houston')
        pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        a = pg.evaluate("S.ans")
        check('S3 picking a school saves its name, id and place (no web address when the list has none)', (a['school'], a['schoolId'], a['schoolPlace']) == ('Lincoln High School', 'l1', 'Houston, TX') and 'schoolWeb' not in a, a)
        card = txt(pg, '.scc')
        check('S3 the question turns into the chosen school with its place and a Change button', 'Lincoln High School' in card and 'Houston, TX' in card and pg.locator('.scc [data-act="schoolchange"]').inner_text() == 'Change' and pg.locator('#sc_in').count() == 0, card)
        pg.click('[data-act="next"]'); w(pg, 250)
        check('S3 with a school picked, Next moves to page 2', pg.evaluate("S.step") == 1, pg.evaluate("S.err"))
        pg.click('.qf [data-act="back"]'); w(pg, 300)
        check('S3 Back to page 1 still shows the chosen school', 'Lincoln High School' in txt(pg, '.scc'))
        pg.click('.scc [data-act="schoolchange"]'); w(pg, 250)
        a = pg.evaluate("S.ans")
        check('S3 Change forgets the school (name, id, place) and brings the search box back, empty', a.get('school') == '' and 'schoolId' not in a and 'schoolPlace' not in a and pg.locator('#sc_in').count() == 1 and pg.input_value('#sc_in') == '', a)
        pg.click('[data-act="next"]'); w(pg, 250)
        check('S3 with no school, Next says to pick one', pg.evaluate("S.step") == 0 and txt(pg, '#full .err') == 'Pick your school from the list, or tap “I can’t find my school” and type it.', txt(pg, '#full .err'))
        # a school with a web address
        typ(pg, 'village'); pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        a = pg.evaluate("S.ans")
        check('S3 picking The Village School from the list saves it under its own name, so its club list shows', (a['school'], a['schoolId'], a['schoolPlace']) == ('The Village School', 'v1', 'Houston, TX') and pg.evaluate("notVillage()") is False, a)
        check('S3 the Village School’s web address from the list is kept (it is a plain https address)', a.get('schoolWeb') == 'https://www.thevillageschool.example.org', a)
        pg.click('.scc [data-act="schoolchange"]'); w(pg, 250)
        typ(pg, 'village school of'); pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        a = pg.evaluate("S.ans")
        check('S3 a school that only has “Village School” in its name, outside Houston, is not The Village School', a['school'] == 'Village School of Dallas' and pg.evaluate("notVillage()") is True and 'schoolWeb' not in a, a)
        pg.click('.scc [data-act="schoolchange"]'); w(pg, 250)
        # the quick pick
        check('S3 the empty search box offers a The Village School quick pick', pg.locator('#sc_chip [data-act="schoolvillage"]').inner_text() == 'The Village School')
        typ(pg, 'li')
        check('S3 the quick pick hides while typing', pg.locator('#sc_chip').is_hidden())
        typ(pg, '')
        check('S3 and comes back when the box is empty', pg.locator('#sc_chip').is_visible())
        pg.click('#sc_chip [data-act="schoolvillage"]'); w(pg, 250)
        a = pg.evaluate("S.ans")
        check('S3 the quick pick saves The Village School in Houston (its list id is the word village, so it works even when the list could not load)', a['school'] == 'The Village School' and a['schoolPlace'] == 'Houston, TX' and a.get('schoolId') == 'village' and 'schoolWeb' not in a and 'The Village School' in txt(pg, '.scc') and pg.evaluate("notVillage()") is False, a)
        pg.click('.scc [data-act="schoolchange"]'); w(pg, 250)
        # a hand-typed name
        pg.click('[data-act="schoolmanual"]'); w(pg, 250)
        check('S3 “I can’t find my school” turns the box into a plain text box with a hint and a way back to the search', pg.locator('#sc_man').count() == 1 and pg.locator('#sc_in').count() == 0 and 'Type the school’s name and city' in txt(pg, '#full') and pg.locator('[data-act="schoolsearch"]').count() == 1)
        pg.fill('#sc_man', 'Westside Prep, Denver'); w(pg, 100)
        check('S3 a hand-typed school is saved as typed, with no list id', pg.evaluate("S.ans.school") == 'Westside Prep, Denver' and pg.evaluate("S.ans.schoolId") is None and pg.evaluate("notVillage()") is True, pg.evaluate("S.ans"))
        pg.click('[data-act="next"]'); w(pg, 250)
        check('S3 and Next accepts it', pg.evaluate("S.step") == 1)
        pg.click('.qf [data-act="back"]'); w(pg, 250)
        check('S3 Back to page 1 shows the typed name in the plain text box', pg.input_value('#sc_man') == 'Westside Prep, Denver')
        pg.click('[data-act="schoolsearch"]'); w(pg, 250)
        check('S3 “Search the list instead” goes back to the search box and forgets the typed name', pg.locator('#sc_in').count() == 1 and pg.evaluate("S.ans.school") == '', pg.evaluate("S.ans"))
        pg.click('[data-act="schoolmanual"]'); pg.fill('#sc_man', 'Village School'); pg.click('[data-act="next"]'); w(pg, 250)
        check('S3 a typed “Village School” with a Houston ZIP becomes The Village School, so its clubs show', pg.evaluate("S.ans.school") == 'The Village School', pg.evaluate("S.ans"))
        check('S3 no page errors', errs == [], errs[:3])
        ctx.close()
        # reload keeps what was picked and what was typed in the box
        ctx, pg, errs, reqs = quiz_page(b)
        pg.click('#sc_in'); typ(pg, 'lincoln academy'); pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        pg.reload(); w(pg, 600)
        check('S3 after a reload the picked school is still shown', 'Lincoln Academy' in txt(pg, '.scc') and pg.evaluate("S.ans.schoolId") == 'l3', pg.evaluate("S.ans"))
        ctx.close()
    section(s3_pick)

    # ---------- S4: lists that cannot load, and text that is not trusted ----------
    def s4_safety():
        ctx, pg, errs, reqs = quiz_page(b, fail=True)
        pg.click('#sc_in'); typ(pg, 'lincoln'); w(pg, 300)
        check('S4 when the list cannot be loaded the page says so plainly and points to the typed way', note(pg) == 'We couldn’t load the school list. Tap “I can’t find my school” and type the name.' and opts(pg) == [], note(pg))
        pg.click('[data-act="schoolmanual"]'); pg.fill('#sc_man', 'Westside Prep, Denver'); pg.click('[data-act="next"]'); w(pg, 250)
        check('S4 and the person can still finish page 1 by typing the name', pg.evaluate("S.step") == 1)
        check('S4 no page errors from the failed loads', errs == [], errs[:3])
        ctx.close()
        ctx, pg, errs, reqs = quiz_page(b, schools={'7': 'this is not a list'})
        pg.click('#sc_in'); typ(pg, 'lincoln'); w(pg, 300)
        check('S4 a list file that is not a list is treated as a failed load, with no page error', 'couldn’t load the school list' in note(pg) and errs == [], (note(pg), errs[:2]))
        ctx.close()
        # text from the list is only ever text
        ctx, pg, errs, reqs = quiz_page(b)
        pg.click('#sc_in'); typ(pg, 'img src')
        o = opts(pg)
        check('S4 a school name that looks like a web page tag is shown as plain text', o and o[0][0].startswith('<img src=x onerror=') and pg.locator('#sc_list img').count() == 0 and pg.evaluate("window.__x") is None, o)
        pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        a = pg.evaluate("S.ans")
        check('S4 picking it keeps the name as text and refuses its “javascript:” web address', a['school'].startswith('<img') and 'schoolWeb' not in a and pg.locator('.scc img').count() == 0 and pg.evaluate("window.__x") is None, a)
        pg.click('.scc [data-act="schoolchange"]'); w(pg, 250)
        typ(pg, 'quote'); pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        a = pg.evaluate("S.ans")
        check('S4 a name with quotation marks is saved exactly', a['school'] == 'Quote "Q" Academy' and a['schoolWeb'] == 'https://quote.example.org/a?b="c"', a)
        check('S4 no page errors', errs == [], errs[:3])
        ctx.close()
        # the School tab for such a school: links stay links
        for school, web in (('<img src=x onerror=window.__x=1> High School', ''), ('Quote "Q" Academy', 'https://quote.example.org/a?b="c"')):
            ans = dict(ANS, zip='94132', school=school, schoolId='x1', schoolPlace='Houston, TX')
            if web: ans['schoolWeb'] = web
            ctx, pg, errs, reqs = newpage(b, D, Fake(), state=dict(APP, ans=ans))
            h = pg.evaluate("document.querySelector('#main section.qb').innerHTML")
            links = pg.evaluate("[...document.querySelectorAll('#main section.qb a')].map(a=>({t:a.textContent,h:a.getAttribute('href'),n:[...a.attributes].map(x=>x.name).sort().join(',')}))")
            ok = pg.evaluate("window.__x") is None and pg.locator('#main section.qb img').count() == 0 and all(l['n'] == 'class,href,rel,target' and l['h'].startswith(('https://www.google.com/search?q=', 'https://quote.example.org/')) for l in links)
            check(f'S4 the School tab box for {school[:14]!r}: the name is text and the links have only href, target, rel and class', ok, (links, h[:200]))
            if web:
                check('S4 the school website link goes exactly to the saved address', [l['h'] for l in links][1] == web, links)
            ctx.close()
    section(s4_safety)

    # ---------- S5: college students ----------
    def s5_college():
        ctx, pg, errs, reqs = quiz_page(b, grade='College freshman', zip_='78705')
        check('S5 a college grade loads the colleges file and none of the ZIP files', reqs == ['colleges.json'], reqs)
        check('S5 college students do not get the Village School quick pick', pg.locator('#sc_chip').count() == 0)
        pg.click('#sc_in')
        typ(pg, 'mit')
        o = opts(pg)
        check('S5 “mit” finds MIT first (its nickname), above names that only start with those letters', o[0][0] == 'Massachusetts Institute of Technology' and 'Mitchell College' in [x[0] for x in o], o)
        check('S5 a college shows city and state, with no ZIP code', o[0][1] == 'Cambridge, MA', o)
        typ(pg, 'ucla')
        check('S5 “ucla” finds the University of California - Los Angeles', names(pg) == ['University of California - Los Angeles'], names(pg))
        typ(pg, 'ut austin')
        check('S5 “ut austin” finds the University of Texas at Austin', names(pg) == ['University of Texas at Austin'], names(pg))
        typ(pg, 'univ of texas')
        check('S5 “univ of texas” puts the University of Texas at Austin before the University of North Texas', names(pg) == ['University of Texas at Austin', 'University of North Texas'], names(pg))
        typ(pg, 'lincoln')
        check('S5 a college search never shows high schools', opts(pg) == [] and note(pg) == 'No school found. Check the spelling.', (opts(pg), note(pg)))
        check('S5 there is no “search every state” link for colleges', pg.locator('#sc_all').is_hidden())
        typ(pg, 'ut austin'); pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        a = pg.evaluate("S.ans")
        check('S5 picking a college saves its name, id, place and web address', (a['school'], a['schoolId'], a['schoolPlace'], a['schoolWeb']) == ('University of Texas at Austin', 'c3', 'Austin, TX', 'https://utexas.example.edu'), a)
        pg.select_option('select[data-id="grade"]', '10th grade'); w(pg, 350)
        a = pg.evaluate("S.ans")
        check('S5 changing the grade to a school grade forgets the college and brings back the school search', a.get('school') == '' and 'schoolId' not in a and 'schoolWeb' not in a and pg.locator('#sc_in').count() == 1 and pg.locator('#sc_chip').count() == 1, a)
        typ(pg, 'lincoln'); n1 = names(pg); typ(pg, 'mit'); n2 = names(pg)
        check('S5 the search now lists schools (Austin’s first, for this ZIP), not colleges', n1[:1] == ['Lincoln Academy'] and len(n1) == 5 and n2 == [], (n1, n2))
        typ(pg, 'lincoln high school houston'); pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        pg.select_option('select[data-id="grade"]', 'College junior'); w(pg, 350)
        a = pg.evaluate("S.ans")
        check('S5 changing a school student to a college grade forgets the school and offers the college search', a.get('school') == '' and 'schoolId' not in a and pg.locator('#sc_in').count() == 1 and pg.locator('#sc_chip').count() == 0 and 'colleges.json' in reqs, (a, reqs))
        pg.select_option('select[data-id="grade"]', '11th grade'); w(pg, 250)
        pg.click('#sc_chip [data-act="schoolvillage"]'); w(pg, 250)
        pg.select_option('select[data-id="grade"]', 'Graduate student'); w(pg, 350)
        check('S5 The Village School is forgotten too when the grade changes to a college one', pg.evaluate("S.ans.school") == '' and pg.locator('#sc_in').count() == 1, pg.evaluate("S.ans"))
        pg.select_option('select[data-id="grade"]', 'College sophomore'); w(pg, 250)
        pg.click('[data-act="schoolmanual"]'); pg.fill('#sc_man', 'Local Community College'); w(pg, 100)
        pg.select_option('select[data-id="grade"]', 'College senior'); w(pg, 300)
        check('S5 a hand-typed school survives a grade change inside the same kind', pg.evaluate("S.ans.school") == 'Local Community College' and pg.locator('#sc_man').count() == 1)
        check('S5 no page errors', errs == [], errs[:3])
        ctx.close()
        # the School tab for a college student
        ans = dict(ANS, zip='78705', grade='College freshman', school='University of Texas at Austin', schoolId='c3', schoolPlace='Austin, TX', schoolWeb='https://utexas.example.edu')
        ctx, pg, errs, reqs = newpage(b, D, Fake(), state=dict(APP, ans=ans))
        eb, h1 = pg.locator('#main .eyebrow').inner_text(), pg.locator('#main h1').inner_text()
        links = pg.evaluate("[...document.querySelectorAll('#main section.qb a')].map(a=>[a.textContent,a.getAttribute('href')])")
        check('S5 the School tab for a college student names the college and offers Google and the college website', eb == 'UNIVERSITY OF TEXAS AT AUSTIN · AUSTIN, TX' and h1 == 'Clubs and teams' and links == [['Search Google', 'https://www.google.com/search?q=University%20of%20Texas%20at%20Austin%20Austin%2C%20TX%20clubs%20and%20activities'], ['School website', 'https://utexas.example.edu']], (eb, links))
        check('S5 and it lists only the national clubs that are not just for school-age students', 0 < int(pg.locator('#main .cnt span').first.inner_text().split()[0]) < 37, pg.locator('#main .cnt span').first.inner_text())
        ctx.close()
    section(s5_college)

    # ---------- S6: the account ----------
    def s6_account():
        fake = Fake()
        uid = fake.add_user('sam@example.com', PW, {'name': 'Sam Rivera', 'role': 'Student', 'provider': False, 'org': ''})
        seed = fake.sb_seed(fake.session(uid, None))
        users = {'sam@example.com': {'name': 'Sam Rivera', 'email': 'sam@example.com', 'role': 'Student', 'provider': False, 'org': '', 'friends': [], 'sb': 1}}
        ctx, pg, errs, reqs = newpage(b, P, fake, state=dict(QUIZ0, me='sam@example.com'), sb=seed, users=users)
        pg.select_option('select[data-id="grade"]', '10th grade'); pg.fill('input[data-id="zip"]', '94122'); w(pg, 400)
        pg.click('#sc_in'); typ(pg, 'lincoln high'); w(pg, 200)
        pg.locator('#sc_list .sco', has_text='San Francisco').first.click(); w(pg, 250)
        pg.click('[data-act="next"]'); w(pg, 200)
        for i in range(3):
            pg.evaluate(FILL); pg.click('[data-act="next"]'); w(pg, 150)
        pg.wait_for_function("S.stage==='app'", timeout=9000); w(pg, 1800)
        qa = fake.profiles[uid].get('quiz_answers') or {}
        check('S6 the picked school (name, id, place, web address) reaches the account with the quiz answers', (qa.get('school'), qa.get('schoolId'), qa.get('schoolPlace'), qa.get('schoolWeb'), qa.get('zip')) == ('Lincoln High School', 'l8', 'San Francisco, CA', 'https://lincoln-sf.example.org', '94122'), qa)
        check('S6 the School tab then shows national clubs and the Google box for that school', pg.evaluate("S.tab") in ('Home', 'School') and pg.evaluate("notVillage()") is True)
        pg.evaluate("go('School')"); w(pg, 300)
        check('S6 on the School tab the box names the school and links to its website', 'Find the clubs at Lincoln High School' in txt(pg, '#main') and pg.locator('#main section.qb a', has_text='School website').get_attribute('href') == 'https://lincoln-sf.example.org', txt(pg, '#main')[:200])
        check('S6 no page errors', errs == [], errs[:3])
        ctx.close()
        # another device: nothing here yet, the account brings everything back
        ctx, pg, errs, reqs = newpage(b, P, fake, state={'stage': 'app', 'tab': 'Home', 'seen': True, 'done': False, 'theme': 'light', 'ans': {}, 'me': 'sam@example.com'}, sb=seed, users=users)
        w(pg, 1500)
        a = pg.evaluate("S.ans")
        check('S6 on another device the school comes back from the account', (a.get('school'), a.get('schoolId'), a.get('schoolPlace')) == ('Lincoln High School', 'l8', 'San Francisco, CA') and pg.evaluate("S.done") is True, a)
        pg.evaluate("go('School')"); w(pg, 300)
        check('S6 and the School tab there shows the same box', 'Find the clubs at Lincoln High School' in txt(pg, '#main'))
        check('S6 no page errors on the other device', errs == [], errs[:3])
        ctx.close()
    section(s6_account)

    # ---------- S7: layout ----------
    def s7_layout():
        for label, vp in (('phone', P), ('desktop', D)):
            for scheme in ('light', 'dark'):
                ctx, pg, errs, reqs = quiz_page(b, vp=vp, **({'scheme': scheme} if scheme == 'dark' else {}))
                if scheme == 'dark': pg.evaluate("S.theme='dark';render()"); w(pg, 250)
                pg.click('#sc_in'); typ(pg, 'information')
                pg.screenshot(path=f'{SP}/shots/school-search-{label}-{scheme}.png', full_page=True)
                lay = pg.evaluate("(()=>{const l=document.querySelector('#sc_list').getBoundingClientRect(),i=document.querySelector('#sc_in').getBoundingClientRect();return{iw:innerWidth,sw:document.documentElement.scrollWidth,l:[Math.round(l.left),Math.round(l.right)],i:[Math.round(i.left),Math.round(i.right)],h:[...document.querySelectorAll('#sc_list .sco')].map(e=>Math.round(e.getBoundingClientRect().height)),over:[...document.querySelectorAll('#sc_list .sco *')].filter(e=>e.getBoundingClientRect().right>l.right+1).length}})()")
                check(f'S7 {label} {scheme}: the list lines up with the box and stays inside the screen, and a 60-letter name wraps instead of running over', lay['sw'] <= lay['iw'] and lay['l'][0] >= 0 and lay['l'][1] <= lay['iw'] and abs(lay['l'][0] - lay['i'][0]) <= 2 and lay['over'] == 0, lay)
                check(f'S7 {label} {scheme}: every choice is at least 44px tall, easy to tap', lay['h'] and min(lay['h']) >= 44, lay['h'])
                pg.locator('#sc_list .sco').first.click(); w(pg, 250)
                pg.screenshot(path=f'{SP}/shots/school-chosen-{label}-{scheme}.png', full_page=True)
                lay = pg.evaluate("(()=>{const c=document.querySelector('.scc').getBoundingClientRect();return{iw:innerWidth,sw:document.documentElement.scrollWidth,c:[Math.round(c.left),Math.round(c.right)]}})()")
                check(f'S7 {label} {scheme}: the chosen-school card fits the screen', lay['sw'] <= lay['iw'] and lay['c'][0] >= 0 and lay['c'][1] <= lay['iw'], lay)
                check(f'S7 {label} {scheme}: no page errors', errs == [], errs[:3])
                ctx.close()
        # the School and Community pages for someone outside Houston, at both sizes
        for label, vp in (('phone', P), ('desktop', D)):
            ans = dict(ANS, zip='94132', school='Information Technology & Software Engineering Magnet High Sc', schoolId='t1', schoolPlace='San Francisco, CA', schoolWeb='https://lincoln-sf.example.org')
            for tabname in ('School', 'Community', 'Home'):
                ctx, pg, errs, reqs = newpage(b, vp, Fake(), state=dict(APP, tab=tabname, ans=ans))
                pg.screenshot(path=f'{SP}/shots/{tabname.lower()}-outside-{label}.png', full_page=True)
                bad = pg.evaluate("[...document.querySelectorAll('#main *')].filter(e=>{if(e.closest('.chips'))return false;const r=e.getBoundingClientRect();return r.width>0&&(r.right>innerWidth+1||r.left<-1)}).map(e=>e.className||e.tagName).slice(0,5)")
                check(f'S7 {label}: the {tabname} page for someone outside Houston does not scroll sideways or stick out, even with a long school name', pg.evaluate("document.documentElement.scrollWidth<=innerWidth") and bad == [], bad)
                if tabname == 'School' and label == 'phone':
                    bx = pg.locator('#main section.qb .btn').first.bounding_box()
                    check('S7 phone: the Search Google and School website buttons are full width and at least 44px tall', bx and bx['height'] >= 44 and bx['width'] >= 280, bx)
                ctx.close()
    section(s7_layout)

    # ---------- S9: how an option reads (added 2026-11-30 after a friend saw two schools with the same title) ----------
    def s9_option_text():
        ctx, pg, errs, reqs = quiz_page(b)
        pg.click('#sc_in'); typ(pg, 'lincoln high school')
        raw = opts_raw(pg)
        two = [r for r in raw if r[0].startswith('Lincoln High School · Houston, TX')]
        check('S9 a school reads "name · city, state" on the first line', bool(two), raw[:4])
        check('S9 the second line says the kind of school (public, private or college), with the ZIP code', two and re.fullmatch(r'\d{5} · (Public|Private) school', two[0][1]), two)
        check('S9 no two options read exactly the same on the first line', len({r[0] for r in raw}) == len(raw), raw)
        pg.fill('#sc_in', ''); typ(pg, 'lincoln academy')
        raw = opts_raw(pg)
        check('S9 a school with a title of its own keeps its ZIP code on the second line (not repeated on the first)', raw and raw[0][0] == 'Lincoln Academy · Austin, TX' and raw[0][1] == '78701 · Private school', raw[:2])
        ctx.close()
        # two schools with the same name, city and state (only the ZIP code differs)
        dup = {'7': SCHOOLS['7'] + [["Washington High School", "Houston", "TX", "77001", "p", "w1", ""], ["Washington High School", "Houston", "TX", "77099", "p", "w2", ""]], '9': SCHOOLS['9']}
        ctx, pg, errs, reqs = newpage(b, P, Fake(), state=QUIZ0, schools=dup)
        pg.select_option('select[data-id="grade"]', '10th grade'); pg.fill('input[data-id="zip"]', '77095'); w(pg, 250)
        pg.click('#sc_in'); typ(pg, 'washington high')
        raw = opts_raw(pg)
        check('S9 two schools with the same name in the same town are told apart by their ZIP code on the first line', sorted(r[0] for r in raw) == ['Washington High School · Houston, TX 77001', 'Washington High School · Houston, TX 77099'] and all(re.fullmatch(r'(Public|Private) school', r[1]) for r in raw), raw)
        pg.locator('#sc_list .sco').first.click(); w(pg, 250)
        check('S9 picking one of them saves that school (its id) and its place', pg.evaluate("S.ans.schoolId") in ('w1', 'w2') and pg.evaluate("S.ans.schoolPlace") == 'Houston, TX', pg.evaluate("[S.ans.schoolId,S.ans.schoolPlace]"))
        check('S9 no page errors', errs == [], errs[:3])
        ctx.close()
    section(s9_option_text)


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
