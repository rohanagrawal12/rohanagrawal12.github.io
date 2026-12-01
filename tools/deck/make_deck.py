"""
Builds the Bulletin pitch deck as an editable PowerPoint file (.pptx) that Canva can import.

The slides follow the class directions (Swancoat 6.2.1, "Creating your slide deck"): eight slides, in this order:
1 hook, why and the business name and logo, 2 the problem, 3 the solution, 4 the target audience, 5 evidence,
6 the process and what broke, 7 outreach, 8 the ask. A ninth slide ends the talk ("Thank you" with a code to scan;
delete it if the teacher wants exactly eight). Each slide has 10 words or fewer (the directions say "No more than
10 words per slide"). The slides carry no name: the speaker says it out loud (see the notes of slide 1).

The look is a plain, common pitch-deck template, the kind the directions point to (Slides Carnival): a title at the top
left with a short red bar, white cards, big numbers, phone and laptop pictures with real screenshots of the app, and a
small red bookmark in the corner. Colours and fonts follow the brand board (Ink, Gray, Fog, Paper and Pin Red; Inter Bold
and Inter Regular).

Everything on a slide is a plain text box, shape or picture, so every word and colour can be edited in Canva.
There are no charts or grouped objects that Canva would turn into pictures. The phone and laptop frames are part of
their pictures (see mockups.py). The speaker notes hold the script lines.

    python3 tools/deck/make_shots.py tools/deck/shots        # real pictures of the app (needs Playwright)
    python3 tools/deck/make_deck.py tools/deck/shots tools/deck/out/Bulletin-pitch-deck.pptx

Then look at it:   soffice --headless --convert-to pdf --outdir tools/deck/out tools/deck/out/Bulletin-pitch-deck.pptx
The script prints how many words each slide has (it must be 10 or fewer) and warns if a line of text may not fit.
It also stops if a name from the NO_NAMES list appears anywhere in the file (slides, notes or properties).
"""
import glob, json, os, re, sys
from PIL import ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import mockups

IMG = os.path.join(HERE, 'img')
ASSETS = os.path.join(REPO, 'assets')
SHOTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'shots')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'out', 'Bulletin-pitch-deck.pptx')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
TMP = os.path.join(os.path.dirname(OUT), 'parts')
os.makedirs(TMP, exist_ok=True)

# the brand colours (docs/brand.md), plus white
INK, GRAY, FOG, PAPER, RED, WHITE = '111113', '6B6B72', 'E1E1E4', 'F3F3F4', 'D6452F', 'FFFFFF'
LINE = 'C9C9CE'     # the light gray of cards and empty people
FONT = 'Inter'
W, H = 13.333, 7.5  # slide size in inches (16:9)
M = 0.75            # side margin
NO_NAMES = ('rohan', 'agrawal')     # the owner asked to keep his name off the deck

WARN = []
BOLD_FILE = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'


def measure(text, pt, bold=True):
    """How wide a line of text is in inches (measured with the real Inter font)."""
    f = ImageFont.truetype(BOLD_FILE if bold else BOLD_FILE.replace('Bold', 'Regular'), 200)
    return f.getlength(text) / 200.0 * pt / 72.0


# ----------------------------------------------------------------------------------------------------------------
# the numbers on the slides come from the real files, so they cannot drift from the app
# ----------------------------------------------------------------------------------------------------------------
def counts():
    t = open(os.path.join(REPO, 'index.html'), encoding='utf-8').read()
    # DATA holds the school, community and Explore lists (one long line); the national entries and the flyers sit below it
    s = t.index('{', t.index('DATA='))
    depth, ins, esc = 0, False, False
    for j in range(s, len(t)):
        c = t[j]
        if ins:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                ins = False
        elif c == '"':
            ins = True
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                break
    data = json.loads(t[s:j + 1])
    n = {k: len(data[k]) for k in ('school', 'community', 'explore')}
    for k in ('chapter', 'org', 'flyer'):
        n[k] = len(re.findall(r'^\{"id":"%s-' % k, t, re.M))
    n['listings'] = sum(n.values())
    n['schools'] = sum(len(json.load(open(f, encoding='utf-8'))) for f in glob.glob(os.path.join(REPO, 'data', 'schools', '*.json')))
    return n


N = counts()
print('counts from the app:', N)
assert (N['school'], N['community'], N['explore']) == (98, 31, 28), 'the three original lists changed: check the numbers on the slides'
LISTINGS = str(N['listings'])
SCHOOLS = f"{N['schools'] // 1000 * 1000:,}+"       # 40,497 schools and colleges -> 40,000+


# ----------------------------------------------------------------------------------------------------------------
# small helpers: colours, shapes, text, pictures
# ----------------------------------------------------------------------------------------------------------------
def rgb(h):
    return RGBColor.from_string(h)


def clean(sp):
    """Takes off the theme style (it would add a shadow in some programs) so only what we set is drawn."""
    st = sp._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')
    if st is not None:
        sp._element.remove(st)


def name(sp, nm):
    if nm:
        sp.name = nm


def rect(slide, x, y, w, h, fill=None, line=None, line_w=0, radius=0, nm=None, shape=None):
    """A rectangle (square corners, or rounded when radius is given in inches), or another simple shape."""
    kind = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE)
    sp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = min(0.5, radius / min(w, h))
    if fill:
        sp.fill.solid()
        sp.fill.fore_color.rgb = rgb(fill)
    else:
        sp.fill.background()
    if line:
        sp.line.color.rgb = rgb(line)
        sp.line.width = Pt(line_w)
    else:
        sp.line.fill.background()
    clean(sp)
    name(sp, nm)
    return sp


def oval(slide, x, y, w, h, fill=None, line=None, line_w=0, nm=None):
    return rect(slide, x, y, w, h, fill=fill, line=line, line_w=line_w, nm=nm, shape=MSO_SHAPE.OVAL)


def poly(slide, pts, fill, nm=None):
    """A flat shape with straight sides, from points given in inches."""
    p = [(round(x * 1000), round(y * 1000)) for x, y in pts]
    fb = slide.shapes.build_freeform(p[0][0], p[0][1], scale=914.4)      # 1000 points per inch (914.4 EMU each)
    fb.add_line_segments(p[1:], close=True)
    sp = fb.convert_to_shape(0, 0)
    sp.fill.solid()
    sp.fill.fore_color.rgb = rgb(fill)
    sp.line.fill.background()
    clean(sp)
    name(sp, nm)
    return sp


def style_run(r, size, color, bold=True, spc=None):
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = rgb(color)
    if spc is not None:
        r._r.get_or_add_rPr().set('spc', str(int(round(spc * 100))))


def set_text(tf, lines, size, color, bold=True, align='l', spc=None, ls=None):
    """Puts one or more lines (a list of strings, or of lists of (text, colour) pieces) into a text frame."""
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.auto_size = MSO_AUTO_SIZE.NONE
    first = True
    for line in lines:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[align]
        if ls:
            p.line_spacing = ls
        pieces = line if isinstance(line, list) else [(line, color)]
        for txt, col in pieces:
            r = p.add_run()
            r.text = txt
            style_run(r, size, col, bold, spc)


def text(slide, x, y, w, h, lines, size, color=INK, bold=True, align='l', anchor='t', spc=None, ls=None, wrap=True, nm=None):
    """A text box. `lines` is a list with one entry per line (paragraph)."""
    if isinstance(lines, str):
        lines = [lines]
    sp = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = sp.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}[anchor]
    set_text(tf, lines, size, color, bold, align, spc, ls)
    name(sp, nm)
    # warn when a single line is wider than its box
    for line in lines:
        s = ''.join(t for t, _ in line) if isinstance(line, list) else line
        if measure(s, size, bold) > w + 0.02:
            WARN.append(f'wide text {measure(s, size, bold):.2f}in > {w}in: {s!r}')
    return sp


def label(slide, x, y, w, h, s, size, fill, color, radius=0.08, align='c', spc=None, nm=None, bold=True):
    """A bar or chip with the text inside the shape itself (one object to edit)."""
    sp = rect(slide, x, y, w, h, fill=fill, radius=radius, nm=nm)
    tf = sp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(tf, [s], size, color, bold, align, spc)
    if measure(s, size, bold) > w - 0.1:
        WARN.append(f'label too wide {measure(s, size, bold):.2f}in for {w}in: {s!r}')
    return sp


def picture(slide, path, x, y, w=None, h=None, alt='', nm=None):
    kw = {}
    if w is not None:
        kw['width'] = Inches(w)
    if h is not None:
        kw['height'] = Inches(h)
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), **kw)
    pic._element.nvPicPr.cNvPr.set('descr', alt)
    name(pic, nm)
    return pic


def background(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(color)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


# ----------------------------------------------------------------------------------------------------------------
# the parts every slide shares (the "template"): title, red bar, bookmark in the corner, small logo, cards, people
# ----------------------------------------------------------------------------------------------------------------
def mark(slide, x, y, s, dark=False):
    """The four-tile Bulletin mark drawn from shapes (s = its width and height in inches)."""
    cw, g, tall, short = 0.4545 * s, 0.0909 * s, 0.6136 * s, 0.2955 * s
    r = 0.075 * s
    c = ('FFFFFF', '58585C', '8F8F93', RED) if dark else (INK, 'B4B4B6', '76767A', RED)
    rect(slide, x, y, cw, tall, fill=c[0], radius=r, nm='Logo tile')
    rect(slide, x + cw + g, y, cw, short, fill=c[1], radius=r, nm='Logo tile')
    rect(slide, x, y + tall + g, cw, short, fill=c[2], radius=r, nm='Logo tile')
    rect(slide, x + cw + g, y + short + g, cw, tall, fill=c[3], radius=r, nm='Logo tile')


def title_block(slide, s, dark=False):
    text(slide, M, 0.62, 9.0, 0.85, s, 40, WHITE if dark else INK, spc=-0.5, wrap=False, nm='Title')
    rect(slide, M, 1.5, 0.95, 0.075, fill=RED, nm='Title bar')


def ribbon(slide, dark=False):
    """A red bookmark hanging from the top edge, in the top right corner of the slide."""
    x, w, h = W - 1.35, 0.58, 1.1
    rect(slide, x, 0, w, h, fill=RED, nm='Bookmark')
    poly(slide, [(x, h + 0.01), (x + w / 2, h - 0.34), (x + w, h + 0.01)], INK if dark else PAPER, nm='Bookmark notch')


def footer(slide, dark=False):
    mark(slide, M, H - 0.66, 0.32, dark)


def card(slide, x, y, w, h, fill=WHITE, line=LINE, nm='Card'):
    return rect(slide, x, y, w, h, fill=fill, line=line, line_w=1, radius=0.1, nm=nm)


def person(slide, cx, top, color, s=1.0, nm='Person'):
    """A simple person icon: a round head over a rounded body. (cx = middle, top = top edge, in inches)"""
    d = 0.34 * s
    oval(slide, cx - d / 2, top, d, d, fill=color, nm=nm)
    bw, bh = 0.62 * s, 0.50 * s
    rect(slide, cx - bw / 2, top + d + 0.05 * s, bw, bh, fill=color, radius=0.22 * s, nm=nm)


def people(slide, x, y, w, h, cols, rows, total, filled, s=1.0):
    """A grid of `total` people inside the box, the first `filled` in red and the rest gray."""
    cw, ch = w / cols, h / rows
    for i in range(total):
        cx = x + (i % cols + 0.5) * cw
        top = y + (i // cols) * ch + (ch - 0.89 * s) / 2
        person(slide, cx, top, RED if i < filled else LINE, s, nm=f'Person {i + 1}')


def chevron(slide, cx, cy, h, color=GRAY):
    """A small thick '>' centred on (cx, cy), between two cards."""
    w = h * 0.55
    t = h * 0.30
    x = cx - w / 2
    y = cy - h / 2
    poly(slide, [(x, y), (x + t, y), (x + w, cy), (x + t, y + h), (x, y + h), (x + w - t, cy)], color, nm='Arrow')


# ----------------------------------------------------------------------------------------------------------------
# pictures of the app in frames
# ----------------------------------------------------------------------------------------------------------------
_cache = {}


def device(kind, shot, **kw):
    """Makes (once) the framed picture of one screenshot. Returns (path, width_in_pixels, height_in_pixels)."""
    key = (kind, shot, tuple(sorted(kw.items())))
    if key not in _cache:
        src = os.path.join(SHOTS, shot + '.png')
        out = os.path.join(TMP, f'{kind}-{shot}-{len(_cache)}.png')
        size = {'phone': mockups.phone, 'laptop': mockups.laptop, 'flat': mockups.flat}[kind](src, out, **kw)
        _cache[key] = (out, size[0], size[1])
    return _cache[key]


def put(slide, kind, shot, x, y, width, alt, nm, **kw):
    """Puts a framed picture on the slide with the given width in inches. Returns its height in inches."""
    path, pw, ph = device(kind, shot, **kw)
    h = width * ph / pw
    picture(slide, path, x, y, w=width, h=h, alt=alt, nm=nm)
    return h


# ----------------------------------------------------------------------------------------------------------------
# the deck
# ----------------------------------------------------------------------------------------------------------------
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
cp = prs.core_properties
cp.title, cp.subject, cp.author, cp.last_modified_by, cp.keywords, cp.comments, cp.category = 'Bulletin pitch deck', 'Find your thing.', 'Bulletin', 'Bulletin', '', '', ''


def new_slide(color=PAPER):
    s = prs.slides.add_slide(BLANK)
    background(s, color)
    return s


LOGO_ALT = 'Bulletin logo: four tiles, one of them red, next to the word bulletin'

# ---- Slide 1: the hook, the why, the name and the logo ----------------------------------------------------------
s = new_slide(INK)
rect(s, 7.2, 0, W - 7.2, H, fill=PAPER, nm='Right panel')
rect(s, 9.55, 0.95, 3.2, 3.2, fill=RED, radius=0.2, nm='Accent tile')
picture(s, os.path.join(ASSETS, 'bulletin-logo-white.png'), M - 0.1, 0.62, w=3.6, alt=LOGO_ALT, nm='Logo')
text(s, M, 2.0, 6.3, 1.5, '98 clubs.', 86, WHITE, spc=-2.5, ls=0.9, wrap=False, nm='Hook')
text(s, M, 3.4, 6.3, 1.5, 'Name five.', 86, RED, spc=-2.5, ls=0.9, wrap=False, nm='Hook, second line')
text(s, M, 5.15, 6.2, 1.2, ['Too much to try.', 'Scattered everywhere.'], 27, FOG, bold=False, ls=1.15, wrap=False, nm='Why')
put(s, 'phone', 'phone-matches', 7.35, 0.55, 3.15, 'Bulletin on a phone: a student’s top matches with a match level out of 10 and why each one matched', 'Screenshot: top matches', screen_w=480)
put(s, 'phone', 'phone-clubs', 10.15, 1.35, 3.15, 'Bulletin on a phone: the clubs at a school, each with a match level out of 10', 'Screenshot: clubs', screen_w=480)
notes(s, """SLIDE 1 - HOOK, WHY, NAME (about 25 seconds)
The slide shows: the Bulletin logo, "98 clubs. Name five.", and your why in six words. It does not show your name on purpose, so say it out loud.
SAY (hook, about 10 seconds): "Ninety-eight. That's how many clubs and teams our school has. Name five." Count three seconds on your fingers. "Yeah. I'll wait."
SAY (your why): "I built Bulletin because I had way more I wanted to try than I could keep track of, and the information was scattered: school, online, everywhere. I figured I couldn't be the only one."
SAY (introduce yourself): "I'm [your name], founder of Bulletin: the free website that helps you find your thing."
JOKE (cut if short on time): "I'm the founder, designer, tech support and customer service. The pay is excellent: zero dollars."
DO: stay still for the opener and the intro, then start moving on slide 2.
NUMBERS: 98 = clubs and teams in Bulletin's list for The Village School.
The pictures are real screenshots of the app with a made-up student called Alex.""")

# ---- Slide 2: the problem and how I know ------------------------------------------------------------------------
s = new_slide()
ribbon(s)
title_block(s, 'Problem')
footer(s)
text(s, M - 0.05, 1.95, 6.5, 2.1, '11 of 16', 118, RED, spc=-4, ls=0.9, wrap=False, nm='Number: 11 of 16')
text(s, M, 4.3, 6.4, 1.6, ['surveyed students struggle', 'to find opportunities.'], 33, INK, spc=-0.4, ls=1.05, wrap=False, nm='Problem')
card(s, 7.3, 1.85, 5.3, 4.7, nm='Card: 16 students')
people(s, 7.55, 2.0, 4.8, 4.4, 4, 4, 16, 11, s=1.0)
notes(s, """SLIDE 2 - THE PROBLEM, AND HOW I KNOW (about 25 seconds)
SAY: "We surveyed students: do you normally have a problem finding opportunities to get involved in what you like? 11 of 16 said yes or sometimes. And you can see why. Clubs live on weekly newsletter flyers and a spreadsheet that doesn't list every club. Volunteering is somewhere else. Summer programs are somewhere else again."
JOKE: "Finding a club here is like finding a working pencil sharpener: everyone knows one exists, nobody knows where."
DO: count flyers, spreadsheet, websites on your fingers as you say them.
BE EXACT: say "yes or sometimes" out loud. The slide says "struggle", and 3 of the 11 said only "sometimes".
PROOF IF ASKED: Google Form, Oct 27-28, 2026. Question: "Do you normally have a problem with finding opportunities to get involved with what you like?" 8 said yes, 3 said sometimes, 5 said no (16 answered). The school's club spreadsheet is missing clubs and is not fully up to date, and new flyers come out every week. The Tech Drive flyer was still in the newsletter on Nov 29, three days after it ended on Nov 26.
EXTRA (one sentence, optional): in an Oregon survey of about 9,500 students, only 54% said they regularly take part in school activities (Oregon Department of Education, 2021-22).""")

# ---- Slide 3: the solution --------------------------------------------------------------------------------------
s = new_slide()
ribbon(s)
title_block(s, 'Solution')
footer(s)
text(s, M, 2.05, 4.4, 1.5, ['Matched to you,', '1–10. Free.'], 36, INK, spc=-0.5, ls=1.05, wrap=False, nm='Solution')
for i, (big, small) in enumerate(((LISTINGS, 'listings'), (SCHOOLS, 'schools'))):
    y = 3.85 + i * 1.3
    card(s, M, y, 4.2, 1.05, nm=f'Card: {big} {small}')
    rect(s, M, y, 0.12, 1.05, fill=RED, nm='Card edge')
    text(s, M + 0.4, y + 0.08, 3.7, 0.9, [[(big + ' ', RED), (small, INK)]], 28, spc=-0.3, wrap=False, anchor='m', nm=f'Stat: {big} {small}')
put(s, 'laptop', 'desktop-community', 4.75, 1.85, 7.3, 'Bulletin on a laptop: Houston opportunities, each with a match level out of 10 and why it matched', 'Screenshot: community, on a laptop', screen_w=1200)
put(s, 'phone', 'phone-search', 10.45, 2.35, 2.55, 'Bulletin’s quiz on a phone: typing a school name narrows a list of real US schools', 'Screenshot: school search', screen_w=480)
notes(s, """SLIDE 3 - THE SOLUTION (about 25 seconds)
SAY: "You answer a few questions in your own words. Bulletin ranks every club, volunteer spot and program with a match level from 1 to 10, and tells you why it matched. School, community and online, all in one list. And it is free for students."
VALUE (say two of three): convenience (one place), quality (times, places and deadlines on every card), and the part nobody else has: it matches what you write, not a checkbox menu.
NUMBERS, if asked: %(listings)s listings in the app: %(school)s school clubs, %(community)s Houston opportunities, %(explore)s online programs, %(chapter)s national school clubs and %(org)s national community groups with local branches, and %(flyer)s flyers from the school newsletter. A student at our school gets 157 ranked. In the quiz you can also search %(schools_n)s US high schools and colleges by typing the name.
JOKE: "Think of it as a playlist, but for your Thursdays."
DO: hold your phone up on "one list" and point at the match levels. Pause after the playlist joke.
The pictures are real screenshots of the app with a made-up student called Alex.""" % dict(N, schools_n=f"{N['schools']:,}"))

# ---- Slide 4: the target audience -------------------------------------------------------------------------------
s = new_slide()
ribbon(s)
title_block(s, 'Audience')
footer(s)
cards4 = (('15.5M', 'high schoolers'), ('Houston', 'first'), ('Curious', ''), ('95%', 'on phones'))
for i, (big, small) in enumerate(cards4):
    x, y = M + (i % 2) * 3.35, 2.0 + (i // 2) * 2.3
    card(s, x, y, 3.1, 2.05, nm=f'Card: {big} {small}'.strip())
    # a little red icon square at the top left of each card, drawn from plain shapes
    ix, iy = x + 0.3, y + 0.3
    rect(s, ix, iy, 0.56, 0.56, fill=RED, radius=0.08, nm='Icon square')
    if i == 0:      # a person
        oval(s, ix + 0.2, iy + 0.1, 0.16, 0.16, fill=WHITE, nm='Icon: head')
        rect(s, ix + 0.14, iy + 0.29, 0.28, 0.17, fill=WHITE, radius=0.08, nm='Icon: body')
    elif i == 1:    # a map pin
        oval(s, ix + 0.17, iy + 0.1, 0.22, 0.22, fill=WHITE, nm='Icon: pin')
        poly(s, [(ix + 0.18, iy + 0.26), (ix + 0.38, iy + 0.26), (ix + 0.28, iy + 0.46)], WHITE, nm='Icon: pin point')
        oval(s, ix + 0.24, iy + 0.17, 0.08, 0.08, fill=RED, nm='Icon: pin dot')
    elif i == 2:    # a magnifying glass (curious): a ring and a short handle
        oval(s, ix + 0.12, iy + 0.11, 0.26, 0.26, fill=None, line=WHITE, line_w=2.5, nm='Icon: lens')
        handle = rect(s, ix + 0.405 - 0.085, iy + 0.405 - 0.0275, 0.17, 0.055, fill=WHITE, nm='Icon: handle')
        handle.rotation = 45
    else:           # a phone
        rect(s, ix + 0.17, iy + 0.09, 0.22, 0.38, fill=None, line=WHITE, line_w=2, radius=0.04, nm='Icon: phone')
        rect(s, ix + 0.25, iy + 0.39, 0.06, 0.02, fill=WHITE, nm='Icon: button')
    text(s, x + 0.3, y + 1.0, 2.7, 0.55, big, 28, INK, spc=-0.3, wrap=False, nm=f'Stat: {big}')
    if small:
        text(s, x + 0.3, y + 1.5, 2.7, 0.4, small, 17, GRAY, bold=False, wrap=False, nm=f'Detail: {small}')
put(s, 'phone', 'phone-quiz1', 8.35, 0.7, 3.3, 'Bulletin’s quiz on a phone: grade, ZIP code and school', 'Screenshot: the quiz', screen_w=480)
notes(s, """SLIDE 4 - TARGET AUDIENCE (about 25 seconds)
SAY (all four types in one breath): "Demographic: high school students, with parents and teachers as helpers. There are about 15.5 million public high schoolers in the US. Geographic: Houston first, starting right here. Psychographic: curious, involved or wanting to be, building a college application, collecting service hours. Behavioral: 95% of teens have access to a smartphone, and they ask friends what to join."
JOKE: "Phones every day, ages 13 to 18. [Look around the room.] I notice that describes everyone here."
DO: point at the quiz on the slide and say "the first thing it asks is your grade, your ZIP code and your school", then look at the room on the joke.
SOURCES: 15.5M = public school students in grades 9-12, fall 2022 (NCES Fast Facts, nces.ed.gov/fastfacts/display.asp?id=372). 95% = US teens 13 to 17 with access to a smartphone (Pew Research Center, Teens, Social Media and Technology 2024).""")

# ---- Slide 5: evidence of demand --------------------------------------------------------------------------------
s = new_slide()
ribbon(s)
title_block(s, 'Evidence')
footer(s)
card(s, M, 1.95, 5.5, 4.6, nm='Card: 19 students')
people(s, M + 0.25, 2.1, 5.0, 4.3, 5, 4, 19, 12, s=0.92)
text(s, 6.85, 2.0, 5.9, 2.1, '12 of 19', 110, RED, spc=-4, ls=0.9, wrap=False, nm='Number: 12 of 19')
text(s, 6.9, 4.35, 5.8, 1.6, ['students say Bulletin', 'would help.'], 33, INK, spc=-0.4, ls=1.05, wrap=False, nm='Evidence')
notes(s, """SLIDE 5 - EVIDENCE OF DEMAND (about 25 seconds)
SAY: "We asked 19 students if Bulletin could help them. 12 said yes. Four more said maybe, or yes if it knows their interests. And four of them brought up service hours without being asked."
DO: pause on "12 of 19" and let it land.
DETAILS IF ASKED: Google Form, Oct 27-28, 2026. Question: "Do you feel like the app could help you in any way, and how?" 12 yes, 4 maybe or "if it...", 2 no, 1 left it blank (19 people). Four mentioned service hours. Names are not on the slide on purpose.
WHY 12 AND NOT 13: one of the four was close to a yes. The slide counts only the plain yeses, so nobody can say you rounded up. Say "four more said maybe" out loud.
ALSO TRUE (say if there is time): 8 classmates tested the first prototype (slide 6), and the live website has %(listings)s listings (slide 3).
JOKE (optional): "Two said no. One said 'the worldwide web exists.' Fair."
BIGGER PICTURE (one sentence, optional): in the Oregon survey, the most common reason for not joining was no interest or no interesting options (47%% of coded answers). Bulletin starts from what you are into.
ADD REAL NUMBERS IF YOU HAVE THEM: open your Admin page and read the accounts and quiz-finished tiles. If they are real, say them: "[N] students have already made an account." """ % N)

# ---- Slide 6: the process, the fails and the fixes --------------------------------------------------------------
s = new_slide()
ribbon(s)
title_block(s, 'Process')
footer(s)
CY, CH = 2.0, 4.6
widths = (2.2, 2.2, 3.95, 2.2)
gap = (W - 2 * M - sum(widths)) / 3
xs, x = [], M
for w_ in widths:
    xs.append(x)
    x += w_ + gap
LAB = CY + CH - 0.85         # the label under each picture
for i in range(4):
    card(s, xs[i], CY, widths[i], CH, nm=f'Card: step {i + 1}')
    if i < 3:
        chevron(s, xs[i] + widths[i] + gap / 2, CY + CH / 2, 0.4)
MID = CY + 1.72              # the middle of the picture area of each card
# step 1: a form with ticks
fw_, fh_ = 1.25, 1.7
fx, fy = xs[0] + (widths[0] - fw_) / 2, MID - fh_ / 2
rect(s, fx, fy, fw_, fh_, fill=PAPER, line=LINE, line_w=1.5, radius=0.1, nm='Icon: form')
for k in range(3):
    rect(s, fx + 0.5, fy + 0.4 + k * 0.45, 0.56, 0.1, fill=GRAY if k < 2 else LINE, radius=0.04, nm='Icon: form line')
    rect(s, fx + 0.17, fy + 0.35 + k * 0.45, 0.2, 0.2, fill=RED if k < 2 else LINE, radius=0.04, nm='Icon: tick box')
text(s, xs[0], LAB, widths[0], 0.5, 'Form', 25, INK, align='c', wrap=False, nm='Step: Form')
# step 2: two speech bubbles
bx, by = xs[1] + (widths[1] - 1.61) / 2, MID - 1.0
rect(s, bx, by, 1.3, 0.7, fill=INK, radius=0.17, nm='Icon: bubble')
poly(s, [(bx + 0.19, by + 0.69), (bx + 0.5, by + 0.69), (bx + 0.12, by + 0.98)], INK, nm='Icon: bubble tail')
rect(s, bx + 0.31, by + 1.0, 1.3, 0.7, fill=RED, radius=0.17, nm='Icon: bubble')
poly(s, [(bx + 1.12, by + 1.69), (bx + 1.43, by + 1.69), (bx + 1.5, by + 1.99)], RED, nm='Icon: bubble tail')
text(s, xs[1], LAB, widths[1], 0.5, 'Feedback', 25, INK, align='c', wrap=False, nm='Step: Feedback')
# step 3: the three fails, each fixed, each shown by a real picture
tw, tg = 1.1, 0.12                      # width of each little picture and the gap between them
tx0 = xs[2] + (widths[2] - (3 * tw + 2 * tg)) / 2
for k, (cap, kind, shot, alt) in enumerate((
        ('Name', 'logo', None, 'The Bulletin logo, the new name'),
        ('Quiz', 'flat', 'phone-quiz2', 'The shorter quiz in Bulletin'),
        ('Design', 'flat', 'phone-home', 'Bulletin’s simpler design on a phone'))):
    tx = tx0 + k * (tw + tg)
    if kind == 'logo':
        rect(s, tx, CY + 0.35, tw, tw * 1688 / 780, fill=INK, radius=0.08, nm='Logo panel')
        picture(s, os.path.join(IMG, 'logo-tile.png'), tx + 0.05, CY + 0.35 + (tw * 1688 / 780 - (tw - 0.1)) / 2, w=tw - 0.1, h=tw - 0.1, alt=alt, nm='Logo')
    else:
        put(s, 'flat', shot, tx, CY + 0.35, tw, alt, f'Screenshot: {cap.lower()}', w=520)
    text(s, tx, CY + 0.35 + tw * 1688 / 780 + 0.14, tw, 0.35, cap, 15, INK, align='c', wrap=False, nm=f'Fix: {cap}')
text(s, xs[2], LAB, widths[2], 0.5, 'Fails fixed', 25, INK, align='c', wrap=False, nm='Step: Fails fixed')
# step 4: the website
put(s, 'phone', 'phone-community', xs[3] + (widths[3] - 1.85) / 2, MID - 1.72, 1.85, 'Bulletin on a phone: Houston volunteering opportunities with match levels', 'Screenshot: the website', screen_w=480)
text(s, xs[3], LAB, widths[3], 0.5, 'Website', 25, INK, align='c', wrap=False, nm='Step: Website')
notes(s, """SLIDE 6 - HOW IT GOT BUILT, AND WHAT BROKE (about 25 seconds)
SAY: "It started as a Google Form quiz. Eight classmates gave feedback, I fixed what they told me, and then I built a real website that ranks everything. And three things went wrong."
THE THREE FAILS (one picture each, tick them off on your fingers):
1. "The name. I called it Launchpad, and other student programs already had that name. Now it's Bulletin."
2. "The quiz was too long, so I shortened it to four short pages."
3. "My first design had so many boxes it looked like a tax form, so I simplified it."
KEEP THE FEEDBACK COMING: "And it's still happening. A classmate pointed out that my school list had four clubs with the same title, and that my settings button looked like the light-mode button. So I fixed the titles, added a short tour and changed it to a gear." (All three are live on the site once the latest update is published.)
JOKE: "Turns out I wasn't the first person to launch a pad."
DO: slow down on the fails. Audiences like someone who admits a mistake and then fixes it.
NOTE: the three small pictures under Fails fixed are the real logo, quiz and home screen as they look now, not the old versions.""")

# ---- Slide 7: outreach and how people get it ------------------------------------------------------------------
s = new_slide()
ribbon(s)
title_block(s, 'Outreach')
footer(s)
for i, (t, done) in enumerate((('19 surveyed', True), ('8 tested', True), ('Next: QR posters', False))):
    y = 2.1 + i * 0.95
    if done:
        rect(s, M, y + 0.14, 0.36, 0.36, fill=RED, nm='Done marker')
    else:
        rect(s, M + 0.03, y + 0.17, 0.30, 0.30, fill=None, line=INK, line_w=3, nm='Next marker')
    text(s, M + 0.65, y, 4.2, 0.65, t, 30, INK if done else GRAY, spc=-0.3, wrap=False, anchor='m', nm=f'Step: {t}')
text(s, M, 5.3, 4.6, 0.6, 'yourbulletin.tech', 29, RED, spc=-0.3, wrap=False, nm='Web address')
label(s, M, 6.0, 0.95, 0.42, 'Free', 17, INK, WHITE, radius=0.06, nm='Free tag')
put(s, 'laptop', 'desktop-landing', 5.2, 1.85, 7.2, 'Bulletin’s landing page on a laptop: Find your thing, with a Take the quiz button', 'Screenshot: landing page', screen_w=1200)
put(s, 'phone', 'phone-feedback', 10.5, 2.4, 2.5, 'Bulletin’s feedback form on a phone', 'Screenshot: feedback form', screen_w=480)
notes(s, """SLIDE 7 - OUTREACH AND HOW PEOPLE GET IT (about 25 seconds)
SAY: "It's a free link, no download. Open it on any phone and add it to your home screen. So far 19 students have answered my survey and 8 classmates tested the prototype. Every page has a Send feedback button, and what people write shows up on my own admin page. Next come QR posters in the halls, then student government and the activities director."
BE HONEST ABOUT STATUS: surveyed and tested are done. Posters and student council are next. Say "next" out loud so nobody thinks they already happened.
HOW IT REACHES PEOPLE: reached out = the survey and the classmates who tested. Available = the free website at yourbulletin.tech. Communicated = the feedback form (right) and the survey.
JOKE: "I'm the whole marketing department. Also the CEO. Also the person who fixes the bugs at midnight."
DO: point at the web address. The QR code is on the last slide.""")

# ---- Slide 8: the ask ----------------------------------------------------------------------------------------
s = new_slide(INK)
ribbon(s, dark=True)
text(s, M, 1.0, 5.0, 0.5, 'THE ASK', 22, RED, spc=3, wrap=False, nm='Kicker')
text(s, M, 1.65, 6.0, 3.0, ['Partner with', 'local schools,', 'including Village.'], 44, WHITE, spc=-1, ls=1.0, wrap=False, nm='Ask')
text(s, M, 4.95, 5.5, 0.7, 'Passions, organized.', 28, FOG, bold=False, wrap=False, nm='Result')
footer(s, dark=True)
put(s, 'laptop', 'desktop-school', 6.55, 1.55, 6.55, 'Bulletin on a laptop: the clubs at The Village School, each with a match level out of 10', 'Screenshot: school clubs, on a laptop', screen_w=1200)
put(s, 'phone', 'phone-other-school', 11.1, 3.2, 2.1, 'Bulletin on a phone for a student at a school in Denver: a search for that school’s clubs, plus national clubs', 'Screenshot: a school in another state', screen_w=480)
notes(s, """SLIDE 8 - THE ASK (about 30 seconds)
The formula from class: what you need + why you need it + what it will accomplish.
SAY: "We are asking for partnerships with local schools, including Village. A partnership means a school shares its club list, lets its club leaders keep their listings up to date, and helps us tell students about Bulletin. It will help students organize their passions better, and it replaces a spreadsheet and a pile of weekly flyers with one live list."
MAKE IT YOURS: what a partnership includes (share the club list, club leaders post their own listings, announce Bulletin to students) is a suggestion. Change it to what you really want from schools, and be ready to say what the school gets: one current list, fewer chasing emails for the activities office, and students who find their thing.
BE HONEST ABOUT STATUS: if no school has agreed yet, say "we are asking", not "we have".
JOKE: "Nobody has to hand me lunch money. Okay, maybe a little."
DO: say "partnerships with local schools" slowly, look at the judges, then stop talking for two seconds. The silence is part of the ask.""")

# ---- Slide 9: thank you and scan ---------------------------------------------------------------------------------
s = new_slide(INK)
ribbon(s, dark=True)
picture(s, os.path.join(ASSETS, 'bulletin-logo-white.png'), M - 0.1, 0.62, w=3.3, alt=LOGO_ALT, nm='Logo')
text(s, M, 2.35, 6.4, 1.4, 'Thank you', 80, WHITE, spc=-2.5, ls=0.9, wrap=False, nm='Thank you')
text(s, M, 4.0, 6.4, 0.8, 'Find your thing.', 34, RED, spc=-0.5, wrap=False, nm='Tagline')
text(s, M, 4.9, 6.4, 0.6, 'yourbulletin.tech', 26, FOG, bold=False, wrap=False, nm='Web address')
rect(s, 8.05, 1.55, 4.7, 4.7, fill=WHITE, radius=0.12, nm='QR card')
picture(s, os.path.join(IMG, 'qr-yourbulletin.png'), 8.35, 1.85, w=4.1, h=4.1, alt='QR code that opens yourbulletin.tech', nm='QR code')
notes(s, """SLIDE 9 - THE FINISH (about 15 seconds)
SAY (callback to your opener): "[Snap.] That's how long a club announcement lives in a group chat. [Hold up two fingers.] Two minutes. That's about how long it takes to find your thing."
SAY (last line): "I'm [your name]. This is Bulletin. Find your thing. Thank you." Then stop, smile, and let the room clap before you move.
DO: point at the QR code and say "scan it to try it". If school Wi-Fi blocks the site (it may until about Dec 8), say "or screenshot it for later".
(Time the quiz once before you say "two minutes". If yours takes three, say three. If you used a different opener, still end on "Find your thing.")
This slide is an extra: the class directions list eight slides, so delete it if your teacher wants exactly eight.""")

prs.save(OUT)

# ----------------------------------------------------------------------------------------------------------------
# checks: words on each slide, warnings, and no name anywhere
# ----------------------------------------------------------------------------------------------------------------
print('saved', OUT)
total_ok = True
for n, sl in enumerate(prs.slides, 1):
    words = []
    for sp in sl.shapes:
        if sp.has_text_frame and sp.text_frame.text.strip():
            words += sp.text_frame.text.split()
    flag = '' if len(words) <= 10 else '   <-- OVER 10'
    total_ok &= len(words) <= 10
    print(f'slide {n}: {len(words):2d} words: {" ".join(words)}{flag}')
for wmsg in WARN:
    print('WARNING', wmsg)
print('all slides have 10 words or fewer' if total_ok else 'SOME SLIDES HAVE MORE THAN 10 WORDS')
alltext = ' '.join(sp.text_frame.text for sl in prs.slides for sp in sl.shapes if sp.has_text_frame)
alltext += ' ' + ' '.join(sl.notes_slide.notes_text_frame.text for sl in prs.slides)
alltext += ' ' + ' '.join(str(getattr(cp, a) or '') for a in ('author', 'last_modified_by', 'title', 'subject', 'comments', 'keywords', 'category'))
alltext += ' ' + ' '.join(sp._element.nvPicPr.cNvPr.get('descr', '') for sl in prs.slides for sp in sl.shapes if sp.shape_type == 13)
for bad in NO_NAMES:
    assert bad not in alltext.lower(), f'the name {bad!r} is in the deck'
print('no name anywhere in the deck (slides, notes, picture descriptions, properties)')
# Canva-friendliness: nothing grouped, nothing outside the slide, every picture has a description
sw, sh = prs.slide_width, prs.slide_height
problems = []
for n, sl in enumerate(prs.slides, 1):
    for sp in sl.shapes:
        if sp.shape_type == 6:
            problems.append(f'slide {n}: a group ({sp.name})')
        if sp.left < 0 or sp.top < 0 or sp.left + sp.width > sw + 10 or sp.top + sp.height > sh + 10:
            problems.append(f'slide {n}: {sp.name} sticks out of the slide')
        if sp.shape_type == 13 and not sp._element.nvPicPr.cNvPr.get('descr'):
            problems.append(f'slide {n}: picture without a description ({sp.name})')
print('Canva check: ' + ('ok (no groups, nothing off the slide, every picture described)' if not problems else '; '.join(problems)))
print('pictures per slide:', [sum(1 for sp in sl.shapes if sp.shape_type == 13) for sl in prs.slides])
