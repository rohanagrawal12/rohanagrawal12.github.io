"""
Takes the real pictures of the app that the pitch deck uses (phone size and computer size).

It is the same idea as tools/screens/make_screens.py: the page runs on a small local web server, the pretend Supabase
from tools/test/fake_sb.py answers, and a made-up student called Alex (made-up quiz answers) is logged in. A second
made-up student at a school in another state shows what a person outside Houston sees. Nothing here is a real person
and no number on any of these screens is invented: the lists, match levels and school search are the app's own.
The pictures are PNG files (a pitch deck program cannot read WebP). Phone pictures are twice as sharp as a phone screen
(780 x 1688) and computer pictures are 1440 x 900 at twice the size (2880 x 1800).

    python3 tools/deck/make_shots.py OUT_FOLDER

Needs Playwright with Chromium and the Inter font (both installed in the workspace).
"""
import json, os, subprocess, sys, time
from subprocess import DEVNULL
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'tools', 'test'))
from fake_sb import Fake, SBRE

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'shots')
os.makedirs(OUT, exist_ok=True)
PORT = 8797
URL = f'http://127.0.0.1:{PORT}/index.html'
PW = 'secret1'
# the made-up student at The Village School (about robots, biology and helping people)
ANS = {'grade': '10th grade', 'school': 'The Village School', 'zip': '77095',
       'learn': 'I like biology and robotics because I love figuring out how things work.',
       'learn2': 'Coding, forensics and how businesses start.',
       'free': 'Drawing, soccer and building things with my little brother.',
       'make': 'I like building things and helping people, especially when we build it together.',
       'self': 'I am curious, I like working on a team and I want to try something new this year.',
       'want': ['Join a club', 'Volunteer'], 'why': ['Trying new things', 'Meeting people'], 'time': '3-5 hours'}
# a second made-up student, at a school in Denver (the school is in the app's school list; no web address is saved)
ANS2 = dict(ANS, grade='11th grade', school='East High School', schoolId='x1', schoolPlace='Denver, CO', zip='80202')
# the saved and "I'm doing" items are three of the student's strongest matches (FIRST Robotics, Habitat for Humanity, the
# RODEOHOUSTON art program) and Hack Club
SAVED = {'school-004': True, 'community-018': True, 'community-031': True}
DOING = {'explore-022': True}

srv = subprocess.Popen(['python3', '-I', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=REPO, stdout=DEVNULL, stderr=DEVNULL)
time.sleep(1.0)


def seeded_context(b, state, sb, users, fake, width=390, height=844, dsf=2, mobile=True):
    """A browser with the saved page state put in place before the page starts."""
    ctx = b.new_context(viewport={'width': width, 'height': height}, device_scale_factor=dsf, is_mobile=mobile, has_touch=mobile, color_scheme='light')
    js = "try{if(!sessionStorage.getItem('__seed')){sessionStorage.setItem('__seed','1');"
    js += "localStorage.setItem('bl.state',%s);" % json.dumps(json.dumps(state))
    js += "localStorage.setItem('bl.sb',%s);" % json.dumps(json.dumps(sb))
    js += "localStorage.setItem('bl.users',%s);" % json.dumps(json.dumps(users))
    js += "sessionStorage.setItem('bl.visit','1');}}catch(e){}"
    ctx.add_init_script(js)
    ctx.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(status=200, content_type='text/css', body=''))
    ctx.route(SBRE, fake.handler)
    return ctx


# Scroll so that the first heading matching `pattern` sits just under the sticky header.
SCROLL_TO = """(pat) => { const re = new RegExp(pat, 'i');
  const h = [...document.querySelectorAll('h1,h2,h3,.eyebrow,.hh')].find(x => re.test(x.textContent));
  if (h) window.scrollTo(0, Math.max(0, h.getBoundingClientRect().top + window.scrollY - 150)); }"""


# The same for a computer-size window: the heading sits just under the header (about 70 px tall), so the matches fill the screen.
SCROLL_TO_DESK = """(pat) => { const re = new RegExp(pat, 'i');
  const h = [...document.querySelectorAll('h1,h2,h3,.eyebrow,.hh')].find(x => re.test(x.textContent));
  if (h) window.scrollTo(0, Math.max(0, h.getBoundingClientRect().top + window.scrollY - 96)); }"""


def first_card_id(pg, kind):
    """The id of the first opportunity card on the page that belongs to `kind` (school, community or explore)."""
    return pg.evaluate("(k) => { const b = [...document.querySelectorAll('[data-act=save]')].map(x => x.dataset.id).find(i => i && i.startsWith(k + '-')); return b || null; }", kind)


# name, device, state changes, answers, what to do on the page, and (optional, computer only) the size of the window
SHOTS = [
    # phone, the made-up student at The Village School
    ('phone-home',        'phone', dict(tab='Home'), ANS, lambda pg: None),
    ('phone-matches',     'phone', dict(tab='Home'), ANS, lambda pg: pg.evaluate(SCROLL_TO, 'top matches')),
    ('phone-school',      'phone', dict(tab='School'), ANS, lambda pg: None),
    ('phone-clubs',       'phone', dict(tab='School'), ANS, lambda pg: pg.evaluate('window.scrollTo(0, 700)')),
    ('phone-community',   'phone', dict(tab='Community'), ANS, lambda pg: None),
    ('phone-explore',     'phone', dict(tab='Explore'), ANS, lambda pg: None),
    ('phone-activity',    'phone', dict(tab='My Activities'), ANS, lambda pg: None),
    ('phone-quiz1',       'phone', dict(stage='quiz', step=0, done=False), ANS, lambda pg: None),
    ('phone-quiz2',       'phone', dict(stage='quiz', step=1, done=False), ANS, lambda pg: None),
    ('phone-feedback',    'phone', dict(stage='feedback'), ANS, lambda pg: None),
    ('phone-landing',     'phone', dict(stage='intro', slide=0, seen=False, done=False, me=None), {}, lambda pg: None),
    # phone, the made-up student at a school in Denver: what a person outside Houston sees
    ('phone-other-school', 'phone', dict(tab='School'), ANS2, lambda pg: None),
    ('phone-other-community', 'phone', dict(tab='Community'), ANS2, lambda pg: None),
    # computer
    ('desktop-home',      'desktop', dict(tab='Home'), ANS, lambda pg: None),
    ('desktop-school',    'desktop', dict(tab='School'), ANS, lambda pg: None),
    ('desktop-community', 'desktop', dict(tab='Community'), ANS, lambda pg: None),
    ('desktop-landing',   'desktop', dict(stage='intro', slide=0, seen=False, done=False, me=None), {}, lambda pg: None),
    # computer, in a smaller window (1000 by 625) scrolled to "Your top matches": inside a laptop picture on a slide the writing is
    # about 1.4 times as big as in a 1440 wide window, so the match levels and the reasons can be read (the owner, 2026-12-02: "6L
    # but make the thing on computer easy to see"). It is the same app, just a narrower window.
    ('desktop-matches',   'desktop', dict(tab='Home'), ANS, lambda pg: pg.evaluate(SCROLL_TO_DESK, 'top matches'), (1000, 625)),
]


def search_shot(b, base, who, ans, fake):
    """Quiz page 1 for the student in Denver, with the school box typed into: the list of real US schools narrows as you type."""
    ctx = seeded_context(b, dict(base, stage='quiz', step=0, done=False, ans=ans, me=who['email']), who['seed'], who['users'], fake)
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_timeout(1500)
    pg.click('#sc_in')
    pg.keyboard.type('east high', delay=60)
    pg.wait_for_timeout(1400)
    pg.evaluate("window.scrollTo(0, document.querySelector('#sc_in').getBoundingClientRect().top + window.scrollY - 330)")
    pg.wait_for_timeout(300)
    path = os.path.join(OUT, 'phone-search.png')
    pg.screenshot(path=path, full_page=False)
    print(path)
    ctx.close()


try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        fake = Fake()
        people = {}                          # which pretend account belongs to which set of quiz answers

        def person(email, name, answers):
            uid = fake.add_user(email, PW, {'name': name, 'role': 'Student', 'provider': False, 'org': ''})
            fake.profiles[uid]['quiz_answers'] = answers
            return {'email': email, 'seed': fake.sb_seed(fake.session(uid, None)),
                    'users': {email: {'name': name, 'email': email, 'role': 'Student', 'provider': False, 'org': '', 'friends': [], 'sb': 1, 'toured': True}}}

        ANS3 = {k: v for k, v in ANS2.items() if k not in ('school', 'schoolId', 'schoolPlace')}
        people[id(ANS)] = person('alex@example.com', 'Alex Rivera', ANS)
        people[id(ANS2)] = person('sam@example.com', 'Sam Lee', ANS2)
        people[id(ANS3)] = person('jo@example.com', 'Jo Kim', ANS3)
        base = {'stage': 'app', 'tab': 'Home', 'seen': True, 'done': True, 'toured': True, 'theme': 'light', 'saved': SAVED, 'mine': DOING}
        for name, dev, change, ans, act, *size in SHOTS:
            who = people[id(ans if ans else ANS)]
            st = dict(base, **change)
            st['ans'] = ans if ans else {}
            st['me'] = who['email']
            phone = dev == 'phone'
            guest = change.get('me', 'x') is None      # the welcome pages are shown to a visitor who is not logged in
            if guest:
                st['me'] = None
            ctx = seeded_context(b, st, {} if guest else who['seed'], {} if guest else who['users'], fake, **({} if phone else dict(width=(size[0][0] if size else 1440), height=(size[0][1] if size else 900), dsf=2, mobile=False)))
            pg = ctx.new_page()
            pg.goto(URL)
            pg.wait_for_timeout(1800)
            act(pg)
            pg.wait_for_timeout(400)
            path = os.path.join(OUT, f'{name}.png')
            pg.screenshot(path=path, full_page=False)
            print(path)
            ctx.close()
        search_shot(b, base, people[id(ANS3)], ANS3, fake)
        b.close()
finally:
    srv.terminate()
