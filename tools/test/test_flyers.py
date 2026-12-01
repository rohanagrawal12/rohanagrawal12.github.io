"""
Tests for the flyers: things the school newsletter tells students about (competitions, events, programs), shown in the
"Happening soon" box on the School tab and hidden by themselves after their last day.

What this covers:
  F1  the data: the entries file, the page and data/opportunities.json agree, every entry is well formed, and the
      generator (tools/data/make_flyers.py) is repeatable and refuses entries that break the rules
  F2  the dates: which flyers show on which day, and in what order (the clock of the page is set to each day)
  F3  who sees them: The Village School students only, and only on the School tab (plus Search, Coming up and saved lists)
  F4  expired flyers disappear from everywhere, including a saved one (counts, Home and My Activities)
  F5  opening a flyer, Search, Coming up on Home, and the card words that only flyers have (When, Where)
  F6  the club scores are exactly what they were without the flyers
  F7  the look: no sideways scrolling and nothing outside the screen, at five sizes, light and dark
  F8  a flyer that is a good match shows its match level and why; a low match shows neither

The page's clock is fixed with Playwright's clock, so the days in this file are the days the page sees.
Run it from the repo folder:
    python3 tools/test/test_flyers.py
"""
import datetime, filecmp, json, os, re, shutil, subprocess, sys, tempfile, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_sb import Fake, SBRE

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.environ.get('BL_SHOTS', '/tmp/bulletin-test-shots'); os.makedirs(SP + '/shots', exist_ok=True)
PORT = 8783
URL = f'http://127.0.0.1:{PORT}/index.html'
STRIPPED = f'http://127.0.0.1:{PORT}/stripped.html'
HTML = open(REPO + '/index.html', encoding='utf-8').read()
# the same page with no flyers at all (the block between the two marker comments is replaced by an empty list)
HTML_NO_FLYERS, n_sub = re.subn(r'// ---- The flyers: made by .*?// ---- End of the flyers\. ----', 'DATA.flyers=[];', HTML, flags=re.S)
assert n_sub == 1
srv = subprocess.Popen(['python3', '-I', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=REPO, stdout=DEVNULL, stderr=DEVNULL)
time.sleep(1.0)

results = []; all_errs = []
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(detail)[:300]) if (detail != '' and not ok) else ''), flush=True)

D = {'width': 1440, 'height': 900}
P = {'width': 390, 'height': 844}
ANS = {'grade': '10th grade', 'school': 'The Village School', 'zip': '77095', 'learn': 'biology and chemistry', 'want': ['Join a club'], 'why': ['Trying new things'], 'time': '3-5 hours'}
# the same student, but at a school across the country and outside Houston
OTHER = dict(ANS, school='Lowell High School', schoolId='x1', schoolPlace='San Francisco, CA', zip='94132')
APP = {'stage': 'app', 'tab': 'School', 'seen': True, 'done': True, 'theme': 'light', 'toured': True, 'ans': ANS}

# the days the tests use (the newsletter the flyers came from is for the week of Nov 30 to Dec 4, 2026)
DAY_WEEK = '2026-11-30T12:00:00'       # the Monday of that newsletter
DAY_EVENT = '2026-12-10T12:00:00'      # the day of The Focus Factory (still shown that day)
DAY_AFTER = '2026-12-11T12:00:00'      # the day after it
DAY_NAGS = '2027-01-15T12:00:00'       # the NAGS entry deadline (still shown that day)
DAY_NAGS2 = '2027-01-16T12:00:00'      # the day after
DAY_LAST = '2027-05-01T12:00:00'       # the last day to propose an event (still shown that day)
DAY_END = '2027-05-02T12:00:00'        # the day after

# the entries by their short names (the ids follow the order in tools/data/flyer_entries.py)
NAGS, FOCUS, VIKING, PROPOSE, TECH = 'flyer-001', 'flyer-002', 'flyer-003', 'flyer-004', 'flyer-005'
NAME = {NAGS: 'Nord Anglia’s Global Stage (NAGS) competition', FOCUS: 'The Focus Factory', VIKING: 'Viking Outreach (community service at VHS)',
        PROPOSE: 'Propose a campus event, fundraiser or drive', TECH: 'Tech Drive (donate your old tech)'}


def newpage(b, vp, state=None, now=DAY_WEEK, scheme='light', url=URL, fake=None):
    """A page that starts in the given state and thinks today is `now`."""
    mob = vp['width'] < 500
    ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, color_scheme=scheme)
    if now: ctx.clock.set_fixed_time(now)
    js = "try{if(!sessionStorage.getItem('__seed')){sessionStorage.setItem('__seed','1');"
    if state is not None: js += "localStorage.setItem('bl.state',%s);" % json.dumps(json.dumps(state))
    js += "sessionStorage.setItem('bl.visit','1');"
    ctx.add_init_script(js + "}}catch(e){}")
    ctx.route(SBRE, (fake or Fake()).handler)
    ctx.route('**/stripped.html', lambda route, request: route.fulfill(status=200, content_type='text/html', body=HTML_NO_FLYERS))
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    pg.on('dialog', lambda d: d.accept())
    all_errs.append(errs)
    pg.goto(url); pg.wait_for_timeout(500)
    return ctx, pg, errs

w = lambda pg, ms=250: pg.wait_for_timeout(ms)
def tab(pg, name):
    pg.locator(f'button[data-tab="{name}"]:visible').first.click(); w(pg)
# the names in the Happening soon box, top to bottom (a row or an opened card)
BOX = "[...document.querySelectorAll('#main .fly .hr .hl, #main .fly .it2 h3')].map(x=>x.textContent)"
# the names under "Coming up" on Home
COMING = "[...document.querySelectorAll('#main .hcols section:first-child .hl')].map(x=>x.textContent)"
def box(pg): return pg.evaluate(BOX)
def section(fn):
    try:
        fn()
    except Exception as e:
        check(f'{fn.__name__} CRASHED', False, repr(e)[:400])


def run(b):
    # ---------- F1: the data and the generator ----------
    def f1_data():
        ctx, pg, errs = newpage(b, D, APP)
        page_fl = pg.evaluate("DATA.flyers")
        js = json.load(open(REPO + '/data/opportunities.json', encoding='utf-8'))
        fl = js.get('flyers')
        check('F1 data/opportunities.json has the key flyers, with 5 entries', isinstance(fl, list) and len(fl) == 5, type(fl))
        # the page adds working fields to each entry when it loads (the word index and the like), so compare the fields the JSON file has
        same = isinstance(fl, list) and len(fl) == len(page_fl) and all(all(k in e and e[k] == v for k, v in j.items()) for e, j in zip(page_fl, fl))
        check('F1 the page and the JSON file hold exactly the same 5 flyers (every field of the file is the same on the page)', same, [x['name'] for x in page_fl])
        check('F1 ids are flyer-001 to flyer-005 in order, and every one is marked fl:1 and is a School entry for The Village School', [e['id'] for e in page_fl] == [f'flyer-00{i}' for i in range(1, 6)] and all(e['fl'] == 1 and e['scope'] == 'School' and e['school'] == 'The Village School' for e in page_fl), [e['id'] for e in page_fl])
        check('F1 the names are the ones the tests below use', [e['name'] for e in page_fl] == [NAME[i] for i in (NAGS, FOCUS, VIKING, PROPOSE, TECH)], [e['name'] for e in page_fl])
        keys = ['id', 'scope', 'name', 'type', 'category', 'sponsor', 'description', 'good_fit_if_you_are', 'meets', 'location', 'status', 'how_to_join', 'cost', 'tags', 'activity_types', 'activity_keys', 'source', 'fl']
        check('F1 every flyer has the fields the page reads', all(all(k in e and e[k] not in (None, '', []) for k in keys) for e in page_fl), [(e['id'], [k for k in keys if k not in e or e[k] in (None, '', [])]) for e in page_fl if any(k not in e or e[k] in (None, '', []) for k in keys)])
        check('F1 each has 3 or more tags and 3 or more good-fit phrases', all(len(e['tags']) >= 3 and len(e['good_fit_if_you_are']) >= 3 for e in page_fl))
        check('F1 dates are real calendar days, written like 2026-12-10, and when is never after until', all(re.fullmatch(r'\d{4}-\d{2}-\d{2}', e[k]) and datetime.date.fromisoformat(e[k]) for e in page_fl for k in ('when', 'until') if k in e) and all(e['when'] <= e['until'] for e in page_fl if 'when' in e and 'until' in e))
        check('F1 an entry with a date always has an until, so it goes away', all('until' in e for e in page_fl if 'when' in e))
        dated = [e for e in page_fl if 'until' not in e]
        check('F1 only the Viking Outreach entry never expires (it is ongoing)', [e['name'] for e in dated] == [NAME[VIKING]], [e['name'] for e in dated])
        text = json.dumps(page_fl, ensure_ascii=False)
        check('F1 no dollar amounts, no email addresses and no web addresses inside the text (links go in the link field)', '$' not in text and not re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', text) and not re.search(r'https?://', json.dumps([{k: v for k, v in e.items() if k != 'link'} for e in page_fl])), '')
        check('F1 no page errors', errs == [], errs[:3]); ctx.close()
        # the generator: checks pass, running it again changes nothing, and it refuses entries that break the rules
        r = subprocess.run(['python3', '-I', 'tools/data/make_flyers.py', '--check'], cwd=REPO, capture_output=True, text=True)
        check('F1 the generator’s --check passes and says 5 flyers look fine', r.returncode == 0 and '5 flyers look fine' in r.stdout, (r.returncode, r.stdout, r.stderr[:200]))
        tmp = tempfile.mkdtemp(prefix='flyers-')
        try:
            def fresh(name):
                root = os.path.join(tmp, name)
                os.makedirs(root + '/tools/data'); os.makedirs(root + '/data')
                for f in ('flyer_entries.py', 'make_flyers.py'): shutil.copy(f'{REPO}/tools/data/{f}', f'{root}/tools/data/{f}')
                shutil.copy(REPO + '/index.html', root + '/index.html'); shutil.copy(REPO + '/data/opportunities.json', root + '/data/opportunities.json')
                return root
            root = fresh('again')
            r = subprocess.run(['python3', '-I', root + '/tools/data/make_flyers.py'], cwd=root, capture_output=True, text=True)
            same = filecmp.cmp(root + '/index.html', REPO + '/index.html', shallow=False) and filecmp.cmp(root + '/data/opportunities.json', REPO + '/data/opportunities.json', shallow=False)
            check('F1 running the generator again changes neither index.html nor data/opportunities.json (the files are up to date with the entries)', r.returncode == 0 and same, (r.returncode, r.stdout[-200:], r.stderr[-200:]))
            for label, old, new in (('a dollar amount', '"cost": "Free",\n        "key_dates": "Thursday', '"cost": "$5",\n        "key_dates": "Thursday'),
                                    ('an email address', 'ask the Music Lab.', 'ask coach@example.org.'),
                                    ('a date with no until', '"until": "2026-12-10",\n', ''),
                                    ('an until before the date', '"until": "2026-12-10",', '"until": "2026-12-01",'),
                                    ('a web address in the text', 'ask the Music Lab.', 'ask https://example.org.')):
                root = fresh('bad-' + label.split()[1])
                p = root + '/tools/data/flyer_entries.py'; src = open(p, encoding='utf-8').read()
                assert src.count(old) == 1, (label, src.count(old))
                open(p, 'w', encoding='utf-8').write(src.replace(old, new))
                before = open(root + '/index.html', 'rb').read()
                r = subprocess.run(['python3', '-I', root + '/tools/data/make_flyers.py'], cwd=root, capture_output=True, text=True)
                check(f'F1 the generator refuses {label} and writes nothing', r.returncode != 0 and 'PROBLEM' in r.stdout and open(root + '/index.html', 'rb').read() == before, (r.returncode, r.stdout[:200]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    section(f1_data)

    # ---------- F2: the dates ----------
    def f2_dates():
        # (day, the flyers the School tab shows, top to bottom). The dated ones come first, nearest day first; the ongoing ones after, best match first.
        for label, day, want in (('Monday of the newsletter week', DAY_WEEK, [FOCUS, NAGS]),
                                 ('the day of The Focus Factory', DAY_EVENT, [FOCUS, NAGS]),
                                 ('the day after it', DAY_AFTER, [NAGS]),
                                 ('the NAGS deadline day', DAY_NAGS, [NAGS]),
                                 ('the day after the NAGS deadline', DAY_NAGS2, []),
                                 ('the last day to propose an event', DAY_LAST, []),
                                 ('the day after that', DAY_END, [])):
            ctx, pg, errs = newpage(b, D, APP, now=day)
            names = box(pg)
            ongoing = [n for n in names if n in (NAME[VIKING], NAME[PROPOSE])]
            dated = [n for n in names if n not in ongoing]
            # the dated ones, in the order of their days; the ongoing ones last
            check(f'F2 {label}: the dated flyers show in day order, and only those that have not ended', dated == [NAME[i] for i in want], names)
            check(f'F2 {label}: the ongoing ones come after the dated ones', names == dated + ongoing, names)
            live_prop = day <= DAY_LAST
            check(f'F2 {label}: Viking Outreach (no end date) is always there; “Propose a campus event” until May 1, 2027', (NAME[VIKING] in names) and ((NAME[PROPOSE] in names) == live_prop), names)
            check(f'F2 {label}: Tech Drive (it ended on November 26) is never shown', NAME[TECH] not in names and NAME[TECH] not in pg.evaluate("pool().map(r=>r.o.name)"), names)
            check(f'F2 {label}: no page errors', errs == [], errs[:3]); ctx.close()
        # the very first day it shows (the newsletter came out for the week of November 30) and the "today" the page really uses
        ctx, pg, errs = newpage(b, D, APP, now=DAY_WEEK)
        check('F2 the page’s today() is the day the clock says', pg.evaluate("today()") == '2026-11-30', pg.evaluate("today()"))
        check('F2 the box says where the flyers come from', 'From the school newsletter' in pg.locator('#main .fly').inner_text() and pg.locator('#main .fly h3').inner_text() == 'Happening soon')
        ctx.close()
    section(f2_dates)

    # ---------- F3: who sees them ----------
    def f3_who():
        ctx, pg, errs = newpage(b, D, APP)
        check('F3 a Village student: the box is on the School tab', pg.locator('#main .fly').count() == 1)
        for t in ('Community', 'Explore'):
            tab(pg, t)
            check(f'F3 a Village student: no flyers on the {t} tab', pg.locator('#main .fly').count() == 0 and not any(n in pg.locator('#main').inner_text() for n in (NAME[FOCUS], NAME[NAGS], NAME[VIKING])))
        tab(pg, 'School')
        club_names = pg.evaluate("[...document.querySelectorAll('#main .lst .it2 h3')].map(x=>x.textContent)")
        check('F3 the club list on the School tab holds no flyers (they are in their own box)', club_names and not any(n in club_names for n in NAME.values()), club_names[:5])
        tab(pg, 'Home')
        top = pg.evaluate("[...document.querySelectorAll('#main .hs .hl')].map(x=>x.textContent)")
        check('F3 “Your top matches” on Home holds no flyers', top and not any(n in top for n in NAME.values()), top)
        check('F3 the pool the page ranks has them, but the three lists (rowsFor) do not', pg.evaluate("pool().filter(r=>r.o.fl).length") == 4 and pg.evaluate("['School','Community','Explore'].every(t=>rowsFor(t).every(r=>!r.o.fl))"), pg.evaluate("pool().filter(r=>r.o.fl).length"))
        check('F3 no page errors', errs == [], errs[:3]); ctx.close()
        # a student at another school (and a guest with no school): none of it
        ctx, pg, errs = newpage(b, D, dict(APP, ans=OTHER))
        check('F3 another school: no Happening soon box', pg.locator('#main .fly').count() == 0 and pg.evaluate("pool().filter(r=>r.o.fl).length") == 0, pg.evaluate("pool().filter(r=>r.o.fl).length"))
        check('F3 another school: the School tab still has its own box (a search for that school’s clubs)', 'Find the clubs at Lowell High School' in pg.locator('#main').inner_text())
        pg.fill('#q', 'pizza'); w(pg, 500)
        check('F3 another school: searching for “pizza” does not find The Focus Factory', NAME[FOCUS] not in pg.locator('#main').inner_text(), pg.locator('#main').inner_text()[:200])
        tab(pg, 'Home')
        check('F3 another school: Coming up on Home has no flyer', not any(n in NAME.values() for n in pg.evaluate(COMING)), pg.evaluate(COMING))
        check('F3 no page errors', errs == [], errs[:3]); ctx.close()
        # a person who moved from The Village School to another one keeps nothing of it (the same state, new answers)
        ctx, pg, errs = newpage(b, D, APP)
        pg.evaluate("S.ans=Object.assign({},S.ans,{school:'Lowell High School',schoolId:'x1',schoolPlace:'San Francisco, CA'});save();render()"); w(pg)
        check('F3 changing the school answer to another school takes the box away at once', pg.locator('#main .fly').count() == 0)
        ctx.close()
    section(f3_who)

    # ---------- F4: a saved flyer that has ended ----------
    def f4_saved():
        state = dict(APP, tab='Home', saved={FOCUS: True, TECH: True, 'school-001': True}, mine={NAGS: True})
        # while it is live
        ctx, pg, errs = newpage(b, D, state, now=DAY_WEEK)
        tiles = pg.evaluate("[...document.querySelectorAll('#main .hts .ht')].map(t=>t.innerText.replace(/\\s+/g,' '))")
        check('F4 on Monday: Saved counts Focus Factory and the school club, not the ended Tech Drive; I’m doing counts NAGS', tiles[0].startswith('2') and tiles[1].startswith('1'), tiles)
        saved_home = pg.evaluate("[...document.querySelectorAll('#main .hcols section:nth-child(2) .hl')].map(x=>x.textContent)")
        check('F4 on Monday: the Saved list on Home shows the Focus Factory and no Tech Drive', NAME[FOCUS] in saved_home and NAME[TECH] not in saved_home, saved_home)
        pg.click('#main .hts .ht >> nth=0'); w(pg)
        names = pg.evaluate("[...document.querySelectorAll('#main .it2 h3')].map(x=>x.textContent)")
        check('F4 on Monday: My Activities > Saved lists the Focus Factory and not Tech Drive', NAME[FOCUS] in names and NAME[TECH] not in names, names)
        check('F4 no page errors', errs == [], errs[:3]); ctx.close()
        # the day after the event: the saved flyer and the “I’m doing” one are gone everywhere, and the club stays
        ctx, pg, errs = newpage(b, D, state, now=DAY_AFTER)
        tiles = pg.evaluate("[...document.querySelectorAll('#main .hts .ht')].map(t=>t.innerText.replace(/\\s+/g,' '))")
        check('F4 the day after: Saved counts only the school club (1) and I’m doing still counts NAGS (1)', tiles[0].startswith('1') and tiles[1].startswith('1'), tiles)
        pg.click('#main .hts .ht >> nth=0'); w(pg)
        names = pg.evaluate("[...document.querySelectorAll('#main .it2 h3')].map(x=>x.textContent)")
        check('F4 the day after: the ended flyer is not in My Activities > Saved', NAME[FOCUS] not in names and len(names) == 1, names)
        # after the NAGS deadline the “I’m doing” one goes too
        ctx.close()
        ctx, pg, errs = newpage(b, D, state, now=DAY_NAGS2)
        tiles = pg.evaluate("[...document.querySelectorAll('#main .hts .ht')].map(t=>t.innerText.replace(/\\s+/g,' '))")
        check('F4 after the NAGS deadline: I’m doing counts 0', tiles[1].startswith('0'), tiles)
        pg.click('#main .hts .ht >> nth=1'); w(pg)
        check('F4 after the NAGS deadline: nothing from NAGS in My Activities > I’m doing', NAME[NAGS] not in pg.locator('#main').inner_text())
        check('F4 the saved record itself is not deleted (it is only hidden), so nothing is sent or lost', pg.evaluate("S.saved['flyer-002']") is True and pg.evaluate("S.mine['flyer-001']") is True)
        check('F4 no page errors', errs == [], errs[:3]); ctx.close()
    section(f4_saved)

    # ---------- F5: opening one, Search, Coming up, the words only flyers have ----------
    def f5_use():
        ctx, pg, errs = newpage(b, D, APP)
        rows = pg.locator('#main .fly .hr')
        check('F5 each row shows the name, the kind and when it is, and a bookmark; a flyer that is not a good match shows no “1/10”', rows.count() == 4 and all(rows.nth(i).locator('.hl').count() == 1 and rows.nth(i).locator('.hm').count() == 0 and rows.nth(i).locator('.bm').count() == 1 for i in range(4)), [rows.nth(i).locator('.hm').count() for i in range(rows.count())])
        first = pg.locator('#main .fly .hr .hl').first
        check('F5 the first row is The Focus Factory and says when it is', first.inner_text() == NAME[FOCUS] and 'Thursday, December 10, 3:30 to 4:00 PM' in pg.locator('#main .fly .hr').first.inner_text(), pg.locator('#main .fly .hr').first.inner_text())
        first.click(); w(pg)
        check('F5 tapping a name opens its card right there, in the box (the tab does not change)', pg.evaluate("S.tab") == 'School' and pg.locator('#main .fly .it2.open').count() == 1 and pg.locator('#main .fly .it2.open h3').inner_text() == NAME[FOCUS], pg.evaluate("S.tab"))
        txt = pg.locator('#main .fly .it2.open').inner_text()
        check('F5 the opened card says When and Where (not Meets and Room) and shows how to join and the dates', 'When:' in txt and 'Where:' in txt and 'Meets:' not in txt and 'Room:' not in txt and 'The Band Room' in txt and 'QR code' in txt and 'Key dates' in txt, txt[:500])
        check('F5 the opened card has its Hide button, and the other flyers stay rows', pg.locator('#main .fly .it2.open .foot .btn').inner_text() == 'Hide' and pg.locator('#main .fly .hr').count() == 3)
        check('F5 a low match shows no match-level bar and no “Why it ranks here: Not a strong match” line in the opened card', pg.locator('#main .fly .it2.open .mm').count() == 0 and 'Why it ranks here' not in txt and 'Not a strong match' not in txt, txt[-300:])
        pg.locator('#main .fly .it2.open .foot .btn').click(); w(pg)
        check('F5 Hide puts the row back', pg.locator('#main .fly .it2.open').count() == 0 and pg.locator('#main .fly .hr').count() == 4)
        # save one from the box
        pg.locator('#main .fly .hr .bm').first.click(); w(pg)
        check('F5 the bookmark in the box saves the flyer (it is saved by its id)', pg.evaluate("S.saved['flyer-002']") is True and pg.locator('#main .fly .hr .bm.on').count() == 1)
        # Search
        pg.fill('#q', 'pizza'); w(pg, 500)
        check('F5 Search: “pizza” finds The Focus Factory under School', NAME[FOCUS] in pg.locator('#main').inner_text() and 'School (' in pg.locator('#main').inner_text(), pg.locator('#main').inner_text()[:200])
        check('F5 Search: that result card has no match-level bar (it is a low match) but still has Explore', pg.locator('#main .it2 .mm').count() == 0 and pg.locator('#main .it2 .foot .btn').count() >= 1)
        pg.fill('#q', 'service hours'); w(pg, 500)
        t = pg.locator('#main').inner_text()
        check('F5 Search: “service hours” finds Viking Outreach and does not find the ended Tech Drive', NAME[VIKING] in t and NAME[TECH] not in t, t[:300])
        pg.fill('#q', 'competition dance'); w(pg, 500)
        check('F5 Search: “competition dance” finds the NAGS competition', NAME[NAGS] in pg.locator('#main').inner_text())
        # Home: Coming up
        pg.fill('#q', ''); w(pg, 300)
        tab(pg, 'Home')
        coming = pg.evaluate(COMING)
        check('F5 Home > Coming up starts with the dated flyers, nearest first (Focus Factory, then NAGS)', coming[:2] == [NAME[FOCUS], NAME[NAGS]] and len(coming) <= 3, coming)
        check('F5 Coming up shows the flyer’s date line', 'Thursday, December 10' in pg.locator('#main .hcols section:first-child').inner_text(), pg.locator('#main .hcols section:first-child').inner_text()[:300])
        check('F5 the undated Viking Outreach is not listed under Coming up (its dates are rules, not days)', NAME[VIKING] not in coming and NAME[PROPOSE] not in coming, coming)
        pg.locator('#main .hcols section:first-child .hl').first.click(); w(pg)
        check('F5 tapping it in Coming up goes to the School tab with its card open in the box', pg.evaluate("S.tab") == 'School' and pg.locator('#main .fly .it2.open h3').count() == 1 and pg.locator('#main .fly .it2.open h3').inner_text() == NAME[FOCUS], [pg.evaluate("S.tab"), pg.locator('#main .fly .it2.open h3').count()])
        check('F5 no page errors', errs == [], errs[:3]); ctx.close()
        # a person who has not taken the quiz sees them without match levels (and nothing breaks)
        ctx, pg, errs = newpage(b, D, dict(APP, done=False, ans={}, stage='app'))
        # the quiz is required, so this person is sent to the account step instead: nothing of the app shows
        check('F5 before the quiz the app (and the box) is not reachable', pg.evaluate("S.stage") in ('auth', 'prompt') and pg.locator('#main .fly').count() == 0, pg.evaluate("S.stage"))
        ctx.close()
    section(f5_use)

    # ---------- F6: the club scores are untouched ----------
    def f6_scores():
        A2 = dict(ANS, learn='robotics, coding and engineering, and helping at a food bank', want=['Volunteer or do service projects', 'Compete (debate, robotics, case competitions)'], why=['Building skills'], time='1-2 hours')
        A3 = dict(ANS, learn='art, music and theater, I want to perform and lead a team', want=['Perform or create (music, theater, art)', 'Lead or organize events'], why=['Making friends'], time='6-8 hours', gender='Girl')
        A4 = dict(ANS, learn='service hours, volunteering at a nonprofit and tutoring', want=['Volunteer or do service projects'], why=['Giving back'], time='3-5 hours')
        JS = "(ans)=>{S.ans=ans;return JSON.stringify(pool().filter(r=>!r.o.fl).map(r=>[r.o.id,r.score,r.raw===undefined?null:r.raw]))}"
        ctx1, pg1, e1 = newpage(b, D, APP)
        ctx2, pg2, e2 = newpage(b, D, APP, url=STRIPPED)
        check('F6 the page without flyers really has none, and the normal page has 5', pg2.evaluate("DATA.flyers.length") == 0 and pg1.evaluate("DATA.flyers.length") == 5)
        for label, a in (('answers about biology', ANS), ('robotics and a food bank', A2), ('art, music and leading', A3), ('service hours and tutoring (the words the flyers use)', A4),
                         ('the same, outside Houston', dict(A4, zip='94132')), ('at another school', OTHER)):
            n = json.loads(pg1.evaluate(JS, a)); s = json.loads(pg2.evaluate(JS, a))
            check(f'F6 {label}: every club, program and group keeps exactly the same score and rank with and without the flyers ({len(s)} entries)', n == s and len(s) > 20, (len(n), len(s), [x for x in n if x not in s][:3]))
        # the flyers themselves are scored on the same 1 to 10 scale, and are never above 10 or below 1
        sc = pg1.evaluate("(ans)=>{S.ans=ans;return pool().filter(r=>r.o.fl).map(r=>r.score)}", A4)
        check('F6 the flyers’ own match levels are whole numbers from 1 to 10', len(sc) == 4 and all(isinstance(x, int) and 1 <= x <= 10 for x in sc), sc)
        # the words in the flyers do not change how rare a word is (DF counts clubs only): the total used in the rarity math excludes flyers
        check('F6 the rarity table counts clubs, programs and groups only', pg1.evaluate("FLN") == 5 and pg1.evaluate("NATN") == 52, [pg1.evaluate("FLN"), pg1.evaluate("NATN")])
        check('F6 no page errors', e1 == [] and e2 == [], (e1 + e2)[:3]); ctx1.close(); ctx2.close()
    section(f6_scores)

    # ---------- F7: the look ----------
    def f7_look():
        for label, vp in (('320', {'width': 320, 'height': 640}), ('phone', P), ('tablet', {'width': 800, 'height': 1000}), ('desktop', D), ('wide', {'width': 1920, 'height': 1080})):
            for scheme in ('light', 'dark'):
                ctx, pg, errs = newpage(b, vp, dict(APP, theme='auto' if scheme == 'dark' else 'light'), scheme=scheme)
                g = pg.evaluate("""(()=>{const f=document.querySelector('#main .fly');if(!f)return null;const r=f.getBoundingClientRect(),vw=document.documentElement.clientWidth;
                  const bad=[...f.querySelectorAll('*')].filter(e=>{const q=e.getBoundingClientRect();return q.width&&(q.right>vw+0.5||q.left<-0.5)}).length;
                  return {l:r.left,r:r.right,vw,bad,sw:document.documentElement.scrollWidth,iw:innerWidth,h:r.height,rows:f.querySelectorAll('.hr').length}})()""")
                check(f'F7 {label} {scheme}: the box is inside the screen, nothing in it sticks out, and the page does not scroll sideways', g and g['l'] >= -0.5 and g['r'] <= g['vw'] + 0.5 and g['bad'] == 0 and g['sw'] <= g['iw'], g)
                if scheme == 'light' or label in ('phone', 'desktop'): pg.screenshot(path=f'{SP}/shots/flyers-{label}-{scheme}.png')
                # opened card, too
                pg.locator('#main .fly .hr .hl').first.click(); w(pg)
                g2 = pg.evaluate("document.documentElement.scrollWidth<=innerWidth && [...document.querySelectorAll('#main .fly .it2 *')].every(e=>{const q=e.getBoundingClientRect();return !q.width||(q.right<=document.documentElement.clientWidth+0.5&&q.left>=-0.5)})")
                check(f'F7 {label} {scheme}: an opened flyer card also stays inside the screen', g2 is True, g2)
                if label == 'phone' and scheme == 'light': pg.screenshot(path=f'{SP}/shots/flyers-phone-open.png')
                check(f'F7 {label} {scheme}: no page errors', errs == [], errs[:3]); ctx.close()
    section(f7_look)


    # ---------- F8: a flyer that is a good match shows its match level and why (added with “Why it matched”) ----------
    def f8_good_match():
        service = dict(ANS, learn='service hours, volunteering at a nonprofit and tutoring', want=['Volunteer or do service projects'], why=['Giving back'])
        ctx, pg, errs = newpage(b, D, dict(APP, ans=service))
        names = box(pg)
        check('F8 a service-minded student: Viking Outreach moves up inside its group but the dated ones stay first', names[:2] == [NAME[FOCUS], NAME[NAGS]] and NAME[VIKING] in names, names)
        row = pg.locator('#main .fly .hr', has_text='Viking Outreach')
        check('F8 its row shows 10/10', row.locator('.hm').count() == 1 and row.locator('.hm').inner_text().replace('\n', '').replace(' ', '') == '10/10', row.inner_text())
        check('F8 and its row says why it matched (the words the student typed and the activity they ticked)', 'Why it matched:' in row.inner_text() and 'service' in row.inner_text().lower() and 'volunteer' in row.inner_text().lower(), row.inner_text())
        others = [pg.locator('#main .fly .hr', has_text=t) for t in ('Focus Factory', 'Nord Anglia', 'Propose a campus event')]
        check('F8 the other flyers (low matches for this student) show no number and no reasons', all(o.locator('.hm').count() == 0 and 'Why it matched' not in o.inner_text() for o in others), [o.inner_text() for o in others][:1])
        row.locator('.hl').click(); w(pg)
        txt = pg.locator('#main .fly .it2.open').inner_text()
        check('F8 opened, the card shows the match-level bar (10 / 10) and the Why it matched line with up to four reasons', pg.locator('#main .fly .it2.open .mm').count() == 1 and '10 / 10' in txt and 'Why it matched:' in txt, txt[-400:])
        check('F8 no page errors', errs == [], errs[:3]); ctx.close()
        # a performer: the NAGS competition is the good match
        music = dict(ANS, learn='music, dance and theater, I love to perform on stage', want=['Perform or create (music, theater, art)', 'Compete (debate, robotics, case competitions)'], why=['Making friends'])
        ctx, pg, errs = newpage(b, D, dict(APP, ans=music))
        row = pg.locator('#main .fly .hr', has_text='Nord Anglia')
        check('F8 a performer: the NAGS row shows 10/10 and why', row.locator('.hm').count() == 1 and 'Why it matched:' in row.inner_text() and 'music' in row.inner_text().lower(), row.inner_text())
        ctx.close()
    section(f8_good_match)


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
