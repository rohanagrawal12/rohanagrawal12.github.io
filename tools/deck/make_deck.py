"""
Builds the Bulletin pitch deck as an editable PowerPoint file (.pptx) that Canva can import.

The slides follow the class directions (Swancoat 6.2.1, "Creating your slide deck"): eight slides, in this order:
1 business name, logo and hook, 2 the problem, 3 the solution, 4 the target audience, 5 evidence, 6 the process and
what broke, 7 outreach and how people get it, 8 the ask. A ninth slide ends the talk ("Thank you"; delete it if the
teacher wants exactly eight). The directions say "No more than 10 words per slide" and "Keywords (2-3)", so 10 is a
ceiling, not a target: most slides here have far fewer. No slide carries a name: the speaker says it out loud.

There are SEVERAL VERSIONS of every slide (1A, 1B ... 2A ...; 58 in all) so the owner can choose. The first round is A, B
and C of every slide; the second round (2026-12-01, "more options for every single slide") added D to F (slide 7 has A to
G), and an extra slide "How it started" (versions WA to WD) that goes right after slide 1 and shows the owner's three
values: convenience, community, future. Each version uses at most two of the three brand colours (Ink, white, Pin Red):
the version's own colour mode is 'paper' (Ink on Paper), 'ink' (white on Ink) or 'red' (white on Pin Red), and the
colour can be swapped on any version (see MODE_OVERRIDE below). A version that shows a real picture of the app is marked
"real screens" on the pick sheet (those also work as the plan B when the school's Wi-Fi blocks the site). Nothing is
decoration: no ribbons, bars, cards or tinted boxes. Slide 7 must say that the feedback was positive: its versions
(7D to 7G) say it, and only in words the owner's own notes support (no percentage and no quote is invented).

    python3 tools/deck/make_shots.py tools/deck/shots                              # real pictures of the app (Playwright)
    python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-all-versions.pptx   # every version, to choose from
    python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-pitch-deck.pptx --pick 1A,WB,2B,3C,4A,5C,6C,7D,8C,9A
    # (add --mode 3B=red,6A=ink to change the colour of a version; --shots DIR says where the pictures are)

Then make the PDF pick sheet and look at it:  python3 tools/deck/make_picksheet.py tools/deck/out/Bulletin-all-versions.pptx
(its --round2 --picks 1A,2B,... cover is the one for a second round). The speaker notes come from notes.json (one entry
for each slide number and 'W'), plus an optional one-line `note=` that a version can add (the funnel version 4E says
that its bars are not to scale).
Everything on a slide is a plain text box, shape or picture, so every word and colour can be edited in Canva. There are no
charts or grouped objects (Canva turns those into flat pictures or skips them). The phone and laptop frames are part of
their pictures (see mockups.py). The script lines are in the speaker notes (NOTES below) and in the script document.
The script prints the words on every slide, warns when a line of text may not fit, stops if a name from NO_NAMES is
anywhere in the file, and checks that no slide uses all three brand colours.
"""
import argparse, glob, json, os, re, subprocess, sys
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

ap = argparse.ArgumentParser()
ap.add_argument('out', help='the .pptx file to write')
ap.add_argument('--shots', default=os.path.join(HERE, 'shots'), help='the folder made by make_shots.py')
ap.add_argument('--pick', default='', help='for example 1B,2A,3C,4A,5A,6B,7A,8A: only these versions, in this order')
ap.add_argument('--mode', default='', help='change the colour of a version, for example 3B=red,6A=ink (paper, ink or red)')
args = ap.parse_args()

IMG = os.path.join(HERE, 'img')
ASSETS = os.path.join(REPO, 'assets')
SHOTS = args.shots
OUT = args.out
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'parts')
os.makedirs(TMP, exist_ok=True)
MODE_OVERRIDE = dict((x.split('=')[0].strip().upper(), x.split('=')[1].strip().lower()) for x in args.mode.split(',') if x.strip())

# the brand colours (docs/brand.md), plus white
INK, GRAY, FOG, PAPER, RED, WHITE = '111113', '6B6B72', 'E1E1E4', 'F3F3F4', 'D6452F', 'FFFFFF'
FONT = 'Inter'
W, H = 13.333, 7.5  # slide size in inches (16:9)
X0 = 0.9            # left margin
NO_NAMES = ('rohan', 'agrawal')     # the owner asked to keep his name off the deck

WARN = []
BOLD_FILE = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'


class Pal:
    """One colour mode of a slide: the background, the main colour, a quieter colour for small text and the colour of
    "empty" icons. A mode uses only two of the three brand colours (grays are neutrals)."""
    def __init__(self, name, bg, fg, soft, dim):
        self.name, self.bg, self.fg, self.soft, self.dim = name, bg, fg, soft, dim


PAL = {
    'paper': Pal('paper', PAPER, INK, '4F4F56', 'C9C9CE'),     # Ink on Paper
    'ink': Pal('ink', INK, WHITE, 'C4C4CA', '4A4A50'),         # white on Ink
    'red': Pal('red', RED, WHITE, WHITE, None),                # white on Pin Red (empty icons are outlines)
}


def measure(text, pt, bold=True):
    """How wide a line of text is in inches (measured with the real Inter font)."""
    f = ImageFont.truetype(BOLD_FILE if bold else BOLD_FILE.replace('Bold', 'Regular'), 200)
    return f.getlength(text) / 200.0 * pt / 72.0


def fit_pt(t, w, bold=True, k=-0.02, maxpt=400):
    """The biggest font size (in points) at which the line `t` is no wider than `w` inches."""
    return min(maxpt, w / (measure(t, 200, bold) / 200.0 + len(t) * k / 72.0))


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
# the same number the About us screen of the site says ("It ranks 157 opportunities for you"): the three lists one student's pages hold
LISTINGS = str(N['school'] + N['community'] + N['explore'])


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
    # warn when a single line is wider than its box (letter spacing counts: a negative one makes a line narrower)
    for line in lines:
        s = ''.join(t for t, _ in line) if isinstance(line, list) else line
        eff = measure(s, size, bold) + len(s) * (spc or 0) / 72
        if eff > w + 0.02:
            WARN.append(f'wide text {eff:.2f}in > {w}in: {s!r}')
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


def big(slide, x, y, w, t, color, maxpt=400, bold=True, k=-0.02, nm=None):
    """One very large line that is made exactly as big as will fit in `w` inches.
    Returns (font size, about where the bottom of the letters is): put the next line a little below that."""
    pt = fit_pt(t, w, bold, k, maxpt)
    em = pt / 72
    text(slide, x, y, w + 0.1, em * 1.2, t, pt, color, bold=bold, spc=k * pt, ls=0.9, wrap=False, nm=nm or f'Big: {t}')
    return pt, y + 0.85 * em


def chip(slide, x, y, t, size, color, h=0.72, pad=0.34, nm=None):
    """A word in an outlined rounded box (the text is inside the shape, so it is one object to edit). Returns its width."""
    w = measure(t, size) + 2 * pad
    sp = rect(slide, x, y, w, h, fill=None, line=color, line_w=2.5, radius=0.12, nm=nm or f'Chip: {t}')
    tf = sp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(tf, [t], size, color, True, 'c')
    return w


def person(slide, cx, top, color, sz=1.0, outline=False, nm='Person'):
    """A simple person icon: a round head over a rounded body. (cx = middle, top = top edge, in inches)"""
    ln = dict(fill=None, line=color, line_w=2.25) if outline else dict(fill=color)
    d = 0.34 * sz
    oval(slide, cx - d / 2, top, d, d, nm=nm, **ln)
    bw, bh = 0.62 * sz, 0.50 * sz
    rect(slide, cx - bw / 2, top + d + 0.05 * sz, bw, bh, radius=0.22 * sz, nm=nm, **ln)


def people(slide, p, x, y, w, h, cols, rows, total, filled, sz=1.0):
    """A grid of `total` people inside the box: the first `filled` are solid, the rest are quiet (or outlines)."""
    cw, ch = w / cols, h / rows
    for i in range(total):
        cx = x + (i % cols + 0.5) * cw
        top = y + (i // cols) * ch + (ch - 0.89 * sz) / 2
        on = i < filled
        person(slide, cx, top, p.fg if on else (p.dim or p.fg), sz, outline=(not on and p.dim is None), nm=f'Person {i + 1}')


def chevron(slide, cx, cy, h, color):
    """A small thick '>' centred on (cx, cy)."""
    w = h * 0.55
    t = h * 0.30
    x = cx - w / 2
    y = cy - h / 2
    poly(slide, [(x, y), (x + t, y), (x + w, cy), (x + t, y + h), (x, y + h), (x + w - t, cy)], color, nm='Arrow')


def arrow(slide, x, cy, w, h, color):
    """A thick arrow pointing right. (x = its left end, cy = its middle)"""
    sh, hd = h * 0.34, h * 0.5                 # half thickness of the stem, length of the head
    y = cy
    poly(slide, [(x, y - sh / 2), (x + w - hd, y - sh / 2), (x + w - hd, y - h / 2), (x + w, y), (x + w - hd, y + h / 2),
                 (x + w - hd, y + sh / 2), (x, y + sh / 2)], color, nm='Arrow')


# ----------------------------------------------------------------------------------------------------------------
# logo pictures (made from assets/bulletin-logo.svg; the tiles and the wordmark change colour with the background)
# ----------------------------------------------------------------------------------------------------------------
LOGO_RATIO = 88.8 / 430.7            # height / width of the logo picture
LOGO_PAD = 0.0149                    # the logo picture has this much empty edge on the left (as a share of its width)


def logo_png(kind):
    """kind: 'ink' (for Paper), 'white' (for Ink) or 'onred' (white, with the red tile and dot turned Ink)."""
    out = os.path.join(TMP, f'logo-{kind}.png')
    if not os.path.exists(out):
        svg = open(os.path.join(ASSETS, 'bulletin-logo.svg'), encoding='utf-8').read()
        if kind in ('white', 'onred'):
            svg = svg.replace('color="#111113"', 'color="#FFFFFF"')
        if kind == 'onred':
            svg = svg.replace('fill="#D6452F"', 'fill="#111113"')
        src = os.path.join(TMP, f'logo-{kind}.svg')
        open(src, 'w', encoding='utf-8').write(svg)
        subprocess.run(['rsvg-convert', '-w', '3200', src, '-o', out], check=True)
    return out


def logo(slide, kind, x, y, w):
    """The full Bulletin logo (four tiles and the word bulletin), `w` inches wide, with its left tile edge at x."""
    alt = 'Bulletin logo: four tiles, one of them ' + ('dark' if kind == 'onred' else 'red') + ', next to the word bulletin'
    picture(slide, logo_png(kind), x - LOGO_PAD * w, y, w=w, h=w * LOGO_RATIO, alt=alt, nm='Logo')
    return w * LOGO_RATIO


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
        size = {'phone': mockups.phone, 'laptop': mockups.laptop}[kind](src, out, **kw)
        _cache[key] = (out, size[0], size[1])
    return _cache[key]


def put(slide, kind, shot, x, y, width, alt, nm, **kw):
    """Puts a framed picture on the slide with the given width in inches. Returns its height in inches."""
    path, pw, ph = device(kind, shot, **kw)
    h = width * ph / pw
    picture(slide, path, x, y, w=width, h=h, alt=alt, nm=nm)
    return h


PHONE_W_PX = 480 + 2 * 16 + 2 * 67        # width of a phone picture made with screen_w=480 (frame and shadow included)


def rising_phone(slide, shot, x, top, width, alt, nm):
    """A phone that rises from the bottom edge of the slide. `top` is where the phone itself (not its shadow) starts."""
    scale = width / PHONE_W_PX
    y = top - 67 * scale                       # the picture starts a little above the phone (room for the shadow)
    crop = int((H - y) / scale)
    path, pw, ph = device('phone', shot, screen_w=480, crop_h=crop)
    picture(slide, path, x, y, w=width, h=width * ph / pw, alt=alt, nm=nm)


# ----------------------------------------------------------------------------------------------------------------
# the deck: three versions of every slide
# ----------------------------------------------------------------------------------------------------------------
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
cp = prs.core_properties
cp.title, cp.subject, cp.author, cp.last_modified_by, cp.keywords, cp.comments, cp.category = 'Bulletin pitch deck', 'Find your thing.', 'Bulletin', 'Bulletin', '', '', ''

V = {}          # version id -> what it is, which colours it uses, how to build it


def variant(vid, mode, why, note=''):
    # `why` is the one plain line the pick sheet shows next to the version's code. `note` (optional) is one more line for the
    # speaker notes, added only when this version is the one used (for example "the bars are not to scale")
    def deco(fn):
        key = vid[:-1]                      # '1' to '9', or 'W' for the extra "How it started" slide (it goes after slide 1)
        V[vid] = dict(n=int(key) if key.isdigit() else 1.5, key=key, mode=mode, why=why, note=note, build=fn)
        return fn
    return deco


def new_slide(p):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(p.bg)
    return s


def eyebrow(s, p, t, y=0.72):
    """A small label at the top left (the name of the slide in the directions: Problem, Solution ...)."""
    text(s, X0, y, 8, 0.4, t.upper(), 22, p.soft, spc=3, wrap=False, nm='Label')


# ---- Slide 1: business name, logo and hook ----------------------------------------------------------------------
@variant('1A', 'ink', 'Only the name and the tagline')
def v1a(s, p):
    h = logo(s, 'white', X0, 1.95, 11.6)
    text(s, X0, 1.95 + h + 0.5, 9, 0.9, 'Find your thing.', 48, p.fg, wrap=False, nm='Tagline')


@variant('1B', 'paper', 'The name, with a one-line hook')
def v1b(s, p):
    h = logo(s, 'ink', X0, 1.8, 11.6)
    text(s, X0, 1.8 + h + 0.55, 11.5, 0.9, '98 clubs. Where do you start?', 46, p.fg, wrap=False, nm='Hook')


@variant('1C', 'red', 'The name and a phone with the real app')
def v1c(s, p):
    h = logo(s, 'onred', X0, 1.75, 8.3)
    text(s, X0, 1.75 + h + 0.5, 8, 0.9, 'Find your thing.', 46, p.fg, wrap=False, nm='Tagline')
    rising_phone(s, 'phone-matches', 9.35, 1.7, 3.55, 'Bulletin on a phone: a student’s top matches with a match level out of 10 and why each one matched', 'Screenshot: top matches')


# ---- Slide 2: the problem and how I know -----------------------------------------------------------------------
@variant('2A', 'paper', 'One giant number, nothing else')
def v2a(s, p):
    eyebrow(s, p, 'Problem')
    pt, base = big(s, X0, 1.6, 11.2, '11 of 16', p.fg, nm='Number: 11 of 16')
    text(s, X0, base + 0.4, 11.5, 1.5, ['surveyed students struggle', 'to find opportunities.'], 38, p.fg, bold=False, ls=1.1, wrap=False, nm='Problem')


@variant('2B', 'ink', 'Sixteen students, eleven lit up')
def v2b(s, p):
    people(s, p, X0, 0.95, 5.2, 5.6, 4, 4, 16, 11, sz=1.3)
    pt, base = big(s, 7.05, 2.0, 5.4, '11 of 16', p.fg, nm='Number: 11 of 16')
    text(s, 7.05, base + 0.3, 5.4, 1.8, ['surveyed students', 'struggle to find', 'opportunities.'], 32, p.soft, bold=False, ls=1.1, wrap=False, nm='Problem')


@variant('2C', 'red', 'The number, with flyers and spreadsheets')
def v2c(s, p):
    pt, base = big(s, X0, 1.2, 8.2, '11 of 16', p.fg, nm='Number: 11 of 16')
    text(s, X0, base + 0.35, 11.5, 0.9, 'students struggle to find opportunities.', 40, p.fg, wrap=False, nm='Problem')
    # the two places the school's own club information lives (the club spreadsheet, and the flyers that come out every week):
    # "students" has to be on the slide so nobody reads 11 of 16 as people in general, which leaves room for two chips only
    x = X0
    for t in ('Flyers', 'Spreadsheets'):
        x += chip(s, x, 5.55, t, 30, p.fg) + 0.3


# ---- Slide 3: the solution -------------------------------------------------------------------------------------
@variant('3A', 'paper', 'Three short lines and a phone')
def v3a(s, p):
    eyebrow(s, p, 'Solution')
    text(s, X0, 2.0, 7.6, 3.6, ['One place.', 'Matched to you.', 'Free.'], 64, p.fg, spc=-1, ls=1.0, wrap=False, nm='Solution')
    rising_phone(s, 'phone-matches', 8.75, 1.35, 3.7, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')


@variant('3B', 'ink', 'Three numbers, no pictures')
def v3b(s, p):
    eyebrow(s, p, 'Solution')
    cols = ((LISTINGS, 'opportunities'), ('1–10', 'match level'), ('Free', 'for students'))
    for i, (b, sm) in enumerate(cols):
        x = X0 + i * 4.05
        if i:
            rect(s, x - 0.35, 2.0, 0.03, 3.6, fill=p.dim, nm='Divider')
        big(s, x, 2.35, 3.4, b, p.fg, maxpt=110, nm=f'Stat: {b}')
        text(s, x + 0.04, 4.35, 3.4, 0.6, sm, 30, p.soft, bold=False, wrap=False, nm=f'Detail: {sm}')


@variant('3C', 'red', 'A laptop with the real app')
def v3c(s, p):
    eyebrow(s, p, 'Solution')
    text(s, X0, 1.85, 4.6, 2.4, ['Matched', 'to you.'], 66, p.fg, spc=-1, ls=1.0, wrap=False, nm='Solution')
    text(s, X0, 4.45, 4.4, 0.7, '1–10. Free.', 36, p.fg, bold=False, wrap=False, nm='Detail')
    put(s, 'laptop', 'desktop-community', 5.2, 1.75, 7.75, 'Bulletin on a laptop: Houston opportunities, each with a match level out of 10 and why it matched', 'Screenshot: community, on a laptop', screen_w=1200)


# ---- Slide 4: the target audience ------------------------------------------------------------------------------
def icon(s, p, kind, x, y):
    """A small line icon (a person, a map pin, a magnifying glass or a phone), about 0.8 inch tall, in the main colour."""
    c = p.fg
    if kind == 'person':
        oval(s, x + 0.2, y, 0.4, 0.4, fill=c, nm='Icon: head')
        rect(s, x + 0.05, y + 0.48, 0.7, 0.32, fill=c, radius=0.16, nm='Icon: body')
    elif kind == 'pin':
        oval(s, x + 0.12, y, 0.56, 0.56, fill=c, nm='Icon: pin')
        poly(s, [(x + 0.14, y + 0.42), (x + 0.66, y + 0.42), (x + 0.4, y + 0.82)], c, nm='Icon: pin point')
        oval(s, x + 0.31, y + 0.19, 0.18, 0.18, fill=p.bg, nm='Icon: pin dot')
    elif kind == 'lens':
        oval(s, x + 0.08, y, 0.5, 0.5, fill=None, line=c, line_w=5, nm='Icon: lens')
        h_ = rect(s, x + 0.5 - 0.02, y + 0.55, 0.36, 0.1, fill=c, nm='Icon: handle')
        h_.rotation = 45
    else:
        rect(s, x + 0.2, y, 0.42, 0.8, fill=None, line=c, line_w=4, radius=0.08, nm='Icon: phone')
        rect(s, x + 0.34, y + 0.64, 0.14, 0.05, fill=c, nm='Icon: button')


@variant('4A', 'paper', 'Four short facts with icons')
def v4a(s, p):
    # no label at the top: with "public" and "smartphone access" spelled out (that is what the two sources say: NCES counts
    # public high schools only, and Pew says teens "have or have access to" a smartphone) the four facts use all ten words
    facts = (('person', '15.5M', ['public', 'high schoolers']), ('pin', 'Houston', ['first']), ('lens', 'Curious', []),
             ('phone', '95%', ['smartphone', 'access']))
    for i, (ic, b, sm) in enumerate(facts):
        x = X0 + i * 2.95
        rect(s, x, 2.0, 2.65, 0.05, fill=p.fg, nm='Rule')
        icon(s, p, ic, x, 2.5)
        text(s, x, 3.75, 2.75, 0.9, b, 42, p.fg, spc=-0.5, wrap=False, nm=f'Stat: {b}')
        if sm:
            text(s, x, 4.6, 2.7, 0.5 * len(sm) + 0.1, sm, 26, p.soft, bold=False, wrap=False, nm=f'Detail: {" ".join(sm)}')


@variant('4B', 'ink', 'One big number, and where we start')
def v4b(s, p):
    eyebrow(s, p, 'Audience')
    pt, base = big(s, X0, 1.3, 8.6, '15.5M', p.fg, nm='Number: 15.5M')
    text(s, X0, base + 0.35, 11.5, 0.8, 'U.S. public high schoolers', 40, p.fg, bold=False, wrap=False, nm='Audience')
    rect(s, X0, 5.85, 1.2, 0.05, fill=p.fg, nm='Rule')
    text(s, X0, 6.1, 11.5, 0.8, 'Starting in Houston.', 40, p.fg, wrap=False, nm='Start')


@variant('4C', 'red', 'Four words and the quiz on a phone')
def v4c(s, p):
    eyebrow(s, p, 'Audience')
    text(s, X0, 1.6, 7.7, 4.8, ['High schoolers', 'Houston first', 'Curious', 'On their phones'], 52, p.fg, spc=-0.8, ls=1.25, wrap=False, nm='Audience')
    rising_phone(s, 'phone-quiz1', 9.0, 1.7, 3.6, 'Bulletin’s quiz on a phone: grade, ZIP code and school', 'Screenshot: the quiz')


# ---- Slide 5: evidence of demand -------------------------------------------------------------------------------
@variant('5A', 'paper', 'One giant number, nothing else')
def v5a(s, p):
    eyebrow(s, p, 'Evidence')
    pt, base = big(s, X0, 1.6, 11.2, '12 of 19', p.fg, nm='Number: 12 of 19')
    text(s, X0, base + 0.4, 11.5, 0.9, 'students say Bulletin would help.', 40, p.fg, bold=False, wrap=False, nm='Evidence')


@variant('5B', 'ink', 'Nineteen squares, twelve lit up')
def v5b(s, p):
    pt, base = big(s, X0, 0.9, 8.8, '12 of 19', p.fg, nm='Number: 12 of 19')
    text(s, X0, base + 0.3, 11.5, 0.8, 'students say Bulletin would help.', 38, p.soft, bold=False, wrap=False, nm='Evidence')
    for i in range(19):
        on = i < 12
        rect(s, X0 + i * 0.6, 5.65, 0.5, 0.5, fill=p.fg if on else None, line=None if on else p.dim, line_w=2.5, radius=0.07, nm=f'Student {i + 1}')


@variant('5C', 'red', 'The number, and the live website')
def v5c(s, p):
    eyebrow(s, p, 'Evidence')
    pt, base = big(s, X0, 1.85, 5.5, '12 of 19', p.fg, nm='Number: 12 of 19')
    text(s, X0, base + 0.3, 5.4, 1.6, ['students say Bulletin', 'would help.'], 32, p.fg, bold=False, ls=1.1, wrap=False, nm='Evidence')
    put(s, 'laptop', 'desktop-home', 6.45, 1.85, 6.5, 'Bulletin on a laptop: a student’s home page with top matches', 'Screenshot: home, on a laptop', screen_w=1200)


# ---- Slide 6: the process, the fails and the fixes -------------------------------------------------------------
@variant('6A', 'paper', 'Four steps on a line')
def v6a(s, p):
    eyebrow(s, p, 'Process')
    words = ('Form', 'Feedback', 'Fixes', 'Website')
    colw = (W - 2 * X0) / 4
    yc, d = 3.15, 0.66
    rect(s, X0 + colw / 2, yc - 0.015, colw * 3, 0.03, fill=p.fg, nm='Line')      # from the first circle to the last
    for i, t in enumerate(words):
        cx = X0 + colw * (i + 0.5)
        node = oval(s, cx - d / 2, yc - d / 2, d, d, fill=p.fg, nm=f'Step {i + 1}')
        tf = node.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_text(tf, [str(i + 1)], 26, p.bg, True, 'c')
        text(s, cx - colw / 2, yc + 0.7, colw, 0.9, t, 44, p.fg, align='c', spc=-0.6, wrap=False, nm=f'Step: {t}')


@variant('6B', 'ink', 'Three things that broke, each fixed')
def v6b(s, p):
    rows = (('Launchpad', 'Bulletin'), ('Long quiz', 'Short quiz'), ('Busy design', 'Simple design'))
    for i, (old, new) in enumerate(rows):
        y = 1.55 + i * 1.8
        if i:
            rect(s, X0, y - 0.28, W - 2 * X0, 0.025, fill=p.dim, nm='Divider')
        text(s, X0, y, 4.6, 0.9, old, 44, p.soft, bold=False, spc=-0.5, wrap=False, nm=f'Before: {old}')
        arrow(s, 5.55, y + 0.5, 0.95, 0.46, p.fg)
        text(s, 6.95, y, 5.6, 0.9, new, 44, p.fg, spc=-0.5, wrap=False, nm=f'After: {new}')


@variant('6C', 'red', 'A numbered list and the finished app')
def v6c(s, p):
    eyebrow(s, p, 'Process')
    for i, t in enumerate(('Form', 'Feedback', 'Fixes', 'Website')):
        y = 1.55 + i * 1.32
        if i:
            rect(s, X0, y - 0.2, 7.3, 0.03, fill=p.fg, nm='Divider')
        text(s, X0, y, 1.0, 1.0, str(i + 1), 52, p.fg, bold=False, wrap=False, nm=f'Number {i + 1}')
        text(s, X0 + 1.2, y, 5.8, 1.0, t, 52, p.fg, spc=-0.8, wrap=False, nm=f'Step: {t}')
    rising_phone(s, 'phone-home', 9.35, 1.6, 3.55, 'Bulletin on a phone: a student’s home page with top matches', 'Screenshot: home')


# ---- Slide 7: outreach and how people get it -------------------------------------------------------------------
@variant('7A', 'paper', 'Two numbers and the address')
def v7a(s, p):
    eyebrow(s, p, 'Outreach')
    for i, (b, sm) in enumerate((('19', 'surveyed'), ('8', 'tested it'))):
        x = X0 + i * 5.6
        pt, base = big(s, x, 1.25, 4.6, b, p.fg, maxpt=215, nm=f'Number: {b}')
        text(s, x + 0.05, base + 0.3, 5, 0.7, sm, 38, p.fg, bold=False, wrap=False, nm=f'Detail: {sm}')
    text(s, X0, 6.1, 7, 0.7, 'yourbulletin.tech', 36, p.fg, spc=-0.4, wrap=False, nm='Web address')
    w = measure('yourbulletin.tech', 36) + 0.4
    sp = rect(s, X0 + w, 6.12, 1.3, 0.62, fill=p.fg, radius=0.1, nm='Free tag')
    tf = sp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(tf, ['Free'], 24, p.bg, True, 'c')


@variant('7B', 'ink', 'The web address, huge')
def v7b(s, p):
    text(s, X0, 1.95, 6, 0.8, 'Live now.', 40, p.soft, bold=False, wrap=False, nm='Status')
    pt, base = big(s, X0, 2.7, 11.4, 'yourbulletin.tech', p.fg, nm='Web address')
    text(s, X0, base + 0.45, 8, 0.8, 'Free. No download.', 40, p.fg, wrap=False, nm='Access')


@variant('7C', 'red', 'The address, a laptop and a phone')
def v7c(s, p):
    eyebrow(s, p, 'Outreach')
    text(s, X0, 2.6, 4.8, 0.8, 'Live now.', 38, p.fg, bold=False, wrap=False, nm='Status')
    text(s, X0, 3.4, 4.9, 0.8, 'yourbulletin.tech', 34, p.fg, spc=-0.4, wrap=False, nm='Web address')
    text(s, X0, 4.4, 5.0, 0.8, 'Free.', 40, p.fg, wrap=False, nm='Access')
    put(s, 'laptop', 'desktop-landing', 5.35, 1.9, 7.4, 'Bulletin’s landing page on a laptop: Find your thing, with a Take the quiz button', 'Screenshot: landing page', screen_w=1200)
    put(s, 'phone', 'phone-landing', 11.15, 3.55, 1.95, 'Bulletin’s landing page on a phone', 'Screenshot: landing page, on a phone', screen_w=480)


# ---- Slide 8: the ask ------------------------------------------------------------------------------------------
@variant('8A', 'ink', 'The ask in big type')
def v8a(s, p):
    eyebrow(s, p, 'The ask')
    text(s, X0, 1.55, 11.5, 3.6, ['Partner with', 'local schools,', 'including Village.'], 72, p.fg, spc=-1.5, ls=1.0, wrap=False, nm='Ask')
    text(s, X0, 5.55, 9, 0.8, 'Passions, organized.', 34, p.soft, bold=False, wrap=False, nm='Result')


@variant('8B', 'paper', 'The ask, very short')
def v8b(s, p):
    eyebrow(s, p, 'The ask')
    # a comma, not a full stop: "including Village." on the next line finishes the same sentence (8A and 8C do the same)
    lines = ['Partner with', 'local schools,']
    pt = min(118, min(fit_pt(l, 11.3) for l in lines))
    text(s, X0, 1.25, 11.6, 3.7, lines, pt, p.fg, spc=-0.02 * pt, ls=0.92, wrap=False, nm='Ask')
    text(s, X0, 4.85, 11.5, 0.9, 'including Village.', 50, p.fg, bold=False, wrap=False, nm='Including')
    text(s, X0, 6.1, 9, 0.6, 'Passions, organized.', 28, p.soft, bold=False, wrap=False, nm='Result')


@variant('8C', 'red', 'The ask and a phone')
def v8c(s, p):
    eyebrow(s, p, 'The ask')
    text(s, X0, 1.7, 8.2, 3.6, ['Partner with', 'local schools,', 'including Village.'], 54, p.fg, spc=-1, ls=1.05, wrap=False, nm='Ask')
    rising_phone(s, 'phone-school', 9.25, 1.6, 3.6, 'Bulletin on a phone: the clubs at The Village School, with the school newsletter’s flyers on top', 'Screenshot: school clubs')


# ---- Slide 9: thank you (an extra: delete it if the teacher wants exactly eight slides) ------------------------------
@variant('9A', 'ink', 'The logo and thank you')
def v9a(s, p):
    h = logo(s, 'white', X0, 0.85, 5.6)
    pt, base = big(s, X0, 2.75, 9.6, 'Thank you.', p.fg, maxpt=130, nm='Thank you')
    text(s, X0, base + 0.45, 9, 0.8, 'Find your thing.', 40, p.fg, bold=False, wrap=False, nm='Tagline')
    text(s, X0, 6.3, 9, 0.6, 'yourbulletin.tech', 28, p.soft, bold=False, wrap=False, nm='Web address')


@variant('9B', 'red', 'Thank you, nothing else')
def v9b(s, p):
    pt, base = big(s, X0, 1.8, 11.4, 'Thank you.', p.fg, maxpt=180, nm='Thank you')
    text(s, X0, base + 0.45, 9, 0.9, 'Find your thing.', 46, p.fg, wrap=False, nm='Tagline')


# ----------------------------------------------------------------------------------------------------------------
# round 2 (2026-12-01): more versions of every slide (D, E, F ...) and the extra "How it started" slide (WA to WD)
# The owner picked 1A, 2B, 3C, 4A, 5C, 6C, 8C and 9A from the first round, asked for slide 7 to say that customers have
# positive feedback, asked for "how it all started" with the three values Convenience, Community and Future, and then asked
# for more options for every slide. Nothing below changes the versions above, so every earlier pick still works.
# ----------------------------------------------------------------------------------------------------------------
VALUES = ('Convenience', 'Community', 'Future')      # the owner's "why" values


def strike(sp):
    """Puts a line through the words of a text box (real text strikethrough, so it stays editable in Canva)."""
    for para in sp.text_frame.paragraphs:
        for r in para.runs:
            r._r.get_or_add_rPr().set('strike', 'sngStrike')


def down_arrow(slide, cx, y, h, color):
    """A thick arrow pointing down. (cx = its middle, y = its top)"""
    w = h * 0.62
    sh, hd = w * 0.34, h * 0.5
    poly(slide, [(cx - sh / 2, y), (cx + sh / 2, y), (cx + sh / 2, y + h - hd), (cx + w / 2, y + h - hd), (cx, y + h),
                 (cx - w / 2, y + h - hd), (cx - sh / 2, y + h - hd)], color, nm='Arrow')


def plus_sign(slide, cx, cy, size, color):
    """A plus drawn from two bars (shapes, not text, so it is not counted as a word)."""
    t = size * 0.2
    rect(slide, cx - size / 2, cy - t / 2, size, t, fill=color, nm='Plus')
    rect(slide, cx - t / 2, cy - size / 2, t, size, fill=color, nm='Plus')


def equals_sign(slide, cx, cy, size, color):
    """An equals sign drawn from two bars."""
    t = size * 0.2
    rect(slide, cx - size / 2, cy - t * 1.6, size, t, fill=color, nm='Equals')
    rect(slide, cx - size / 2, cy + t * 0.6, size, t, fill=color, nm='Equals')


def free_tag(s, p, x, y):
    """A small filled box that says Free."""
    sp = rect(s, x, y, 1.3, 0.62, fill=p.fg, radius=0.1, nm='Free tag')
    tf = sp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_text(tf, ['Free'], 24, p.bg, True, 'c')


# ---- Slide 1: name, logo and hook (more) ------------------------------------------------------------------------
@variant('1D', 'ink', 'The name and the real app on a laptop')
def v1d(s, p):
    h = logo(s, 'white', X0, 0.8, 9.0)
    text(s, X0, 0.8 + h + 0.4, 8, 0.9, 'Find your thing.', 44, p.fg, wrap=False, nm='Tagline')
    put(s, 'laptop', 'desktop-landing', 7.2, 3.7, 5.6, 'Bulletin’s landing page on a laptop: Find your thing, with a Take the quiz button', 'Screenshot: landing page, on a laptop', screen_w=1200)


@variant('1E', 'paper', 'The name, centered')
def v1e(s, p):
    lw = 9.8
    h = logo(s, 'ink', (W - lw) / 2, 2.3, lw)
    text(s, 0, 2.3 + h + 0.5, W, 0.9, 'Find your thing.', 46, p.fg, align='c', wrap=False, nm='Tagline')


@variant('1F', 'paper', 'The name and your three values')
def v1f(s, p):
    h = logo(s, 'ink', X0, 1.7, 11.0)
    y = 1.7 + h + 0.65
    rect(s, X0, y, 1.2, 0.05, fill=p.fg, nm='Rule')
    t = 'Convenience. Community. Future.'
    text(s, X0, y + 0.35, 11.5, 0.9, t, min(46, fit_pt(t, 11.4)), p.fg, wrap=False, nm='Values')


# ---- The extra slide: how it all started, with the three values (it goes right after slide 1) ---------------------
@variant('WA', 'ink', 'Your three words, huge')
def vwa(s, p):
    eyebrow(s, p, 'How it started')
    text(s, X0, 1.5, 11.5, 5.6, list(w + '.' for w in VALUES), 108, p.fg, spc=-2, ls=0.98, wrap=False, nm='Values')


@variant('WB', 'paper', 'Three values with an icon each')
def vwb(s, p):
    eyebrow(s, p, 'How it started')
    colw = 3.95
    pt = min(46, min(fit_pt(w, colw - 0.75) for w in VALUES))
    for i, (ic, t) in enumerate(zip(('phone', 'person', 'lens'), VALUES)):
        x = X0 + i * colw
        rect(s, x, 2.6, colw - 0.3, 0.05, fill=p.fg, nm='Rule')
        icon(s, p, ic, x, 3.15)
        text(s, x, 4.6, colw - 0.4, 1.0, t, pt, p.fg, spc=-0.02 * pt, wrap=False, nm=f'Value: {t}')


@variant('WC', 'red', 'Three words and the real app')
def vwc(s, p):
    eyebrow(s, p, 'How it started')
    text(s, X0, 1.55, 8.4, 5.4, list(w + '.' for w in VALUES), 78, p.fg, spc=-1.5, ls=1.08, wrap=False, nm='Values')
    rising_phone(s, 'phone-home', 9.35, 1.6, 3.55, 'Bulletin on a phone: a student’s home page with top matches', 'Screenshot: home')


@variant('WD', 'paper', 'Three values, each leading to the next')
def vwd(s, p):
    eyebrow(s, p, 'How it started')
    gap = 1.1
    pt = 56
    while sum(measure(w, pt) for w in VALUES) + 2 * gap > W - 2 * X0 and pt > 30:
        pt -= 1
    x, y = X0, 3.2
    for i, w in enumerate(VALUES):
        text(s, x, y, measure(w, pt) + 0.15, 1.2, w, pt, p.fg, spc=-0.02 * pt, wrap=False, nm=f'Value: {w}')
        x += measure(w, pt)
        if i < 2:
            chevron(s, x + gap / 2, y + 0.55 * pt / 72, 0.55, p.fg)
            x += gap


# ---- Slide 2: the problem (more) -------------------------------------------------------------------------------
@variant('2D', 'paper', 'The number, with all 16 students in a row')
def v2d(s, p):
    pt, base = big(s, X0, 0.55, 11.2, '11 of 16', p.fg, nm='Number: 11 of 16')
    people(s, p, X0, base + 0.35, W - 2 * X0, 1.15, 16, 1, 16, 11, sz=1.05)
    text(s, X0, base + 0.35 + 1.15 + 0.4, 11.5, 1.5, ['surveyed students struggle', 'to find opportunities.'], 38, p.fg, bold=False, ls=1.1, wrap=False, nm='Problem')


@variant('2E', 'paper', 'The problem in words, then the number')
def v2e(s, p):
    lines = ['Students', 'struggle to find', 'opportunities.']
    pt = min(88, min(fit_pt(l, 11.3) for l in lines))
    text(s, X0, 0.95, 11.6, 4.6, lines, pt, p.fg, spc=-0.02 * pt, ls=0.98, wrap=False, nm='Problem')
    rect(s, X0, 5.75, 1.2, 0.05, fill=p.fg, nm='Rule')
    text(s, X0, 6.0, 11.5, 0.8, 'Surveyed: 11 of 16.', 36, p.fg, bold=False, wrap=False, nm='Number: 11 of 16')


@variant('2F', 'ink', 'A fraction: 11 over 16')
def v2f(s, p):
    pt = 215
    text(s, X0, 0.28, 4.6, 3.6, '11', pt, p.fg, spc=-5, wrap=False, nm='Number: 11')
    rect(s, X0, 3.5, 4.1, 0.1, fill=p.fg, nm='Fraction line')
    text(s, X0, 3.13, 4.6, 3.6, '16', pt, p.soft, spc=-5, wrap=False, nm='Number: 16')
    text(s, 5.75, 2.25, 6.9, 2.8, ['surveyed students', 'struggle to find', 'opportunities.'], 44, p.fg, bold=False, ls=1.1, wrap=False, nm='Problem')


# ---- Slide 3: the solution (more) ------------------------------------------------------------------------------
@variant('3D', 'ink', 'Answer, match, save: three real screens')
def v3d(s, p):
    steps = (('Answer.', 'phone-quiz2', 'Bulletin’s quiz on a phone: write in your own words what you like'),
             ('Match.', 'phone-matches', 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched'),
             ('Save.', 'phone-activity', 'Bulletin on a phone: My Activities, with saved opportunities'))
    pw = 3.75
    for i, (word, shot, alt) in enumerate(steps):
        x = 0.62 + i * 4.1
        text(s, x + 0.39, 0.9, 3.4, 1.0, word, 54, p.fg, spc=-0.8, wrap=False, nm=f'Step: {word}')
        rising_phone(s, shot, x, 2.15, pw, alt, f'Screenshot: {word}')


@variant('3E', 'paper', 'Flyers, spreadsheets and chats become one list')
def v3e(s, p):
    eyebrow(s, p, 'Solution')
    old = text(s, X0, 2.25, 6.0, 3.8, ['Flyers', 'Spreadsheets', 'Group chats'], 54, p.soft, ls=1.12, wrap=False, nm='Before')
    strike(old)
    arrow(s, 6.55, 3.8, 1.3, 0.8, p.fg)
    big(s, 8.35, 3.05, 4.2, 'One list.', p.fg, maxpt=90, nm='After: One list.')


@variant('3F', 'paper', 'Write a little, get matched: two real screens')
def v3f(s, p):
    eyebrow(s, p, 'Solution')
    lines = ['Write a little.', 'Get matched.']
    pt = min(62, min(fit_pt(l, 6.2) for l in lines))
    text(s, X0, 2.2, 6.0, 3.6, lines, pt, p.fg, spc=-0.02 * pt, ls=1.05, wrap=False, nm='Solution')
    rising_phone(s, 'phone-quiz2', 6.7, 1.55, 3.3, 'Bulletin’s quiz on a phone: write in your own words what you like', 'Screenshot: the quiz')
    rising_phone(s, 'phone-matches', 10.0, 2.25, 3.3, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')


# ---- Slide 4: the target audience (more) -----------------------------------------------------------------------
@variant('4D', 'ink', 'The four audience types, by name')
def v4d(s, p):
    rows = (('Demographic', 'High schoolers'), ('Geographic', 'Houston'), ('Psychographic', 'Curious'), ('Behavioral', 'On phones'))
    for i, (lab, val) in enumerate(rows):
        y = 0.95 + i * 1.55
        if i:
            rect(s, X0, y - 0.22, W - 2 * X0, 0.025, fill=p.dim, nm='Divider')
        text(s, X0, y + 0.36, 4.3, 0.5, lab.upper(), 22, p.soft, spc=3, wrap=False, nm=f'Type: {lab}')
        text(s, 5.35, y, 7.2, 1.1, val, 58, p.fg, spc=-0.8, wrap=False, nm=f'Audience: {val}')


@variant('4E', 'paper', 'From the U.S. down to one school (not to scale)',
         note='The three bars only show narrowing down, from the U.S. to Houston to The Village School. They are not drawn to scale, so do not say they are.')
def v4e(s, p):
    eyebrow(s, p, 'Audience')
    for i, (w, t, solid) in enumerate(((W - 2 * X0, '15.5M U.S. public high schoolers', True), (8.4, 'Houston', True), (6.7, 'The Village School', False))):
        sp = rect(s, X0, 1.65 + i * 1.7, w, 1.35, fill=p.fg if solid else None, line=None if solid else p.fg, line_w=4, nm=f'Bar: {t}')
        tf = sp.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        set_text(tf, [t], 40, p.bg if solid else p.fg, True, 'l', spc=-0.5)
        tf.margin_left = Inches(0.4)


@variant('4F', 'red', 'Meet Alex, a made-up student, and the real app')
def v4f(s, p):
    eyebrow(s, p, 'Audience')
    text(s, X0, 1.5, 7.9, 1.7, 'Meet Alex.', 80, p.fg, spc=-1.6, wrap=False, nm='Persona')
    text(s, X0, 3.4, 7.9, 2.2, ['10th grade.', 'Houston.', 'Curious.'], 40, p.fg, bold=False, ls=1.15, wrap=False, nm='Details')
    text(s, X0, 6.4, 7.5, 0.5, 'A made-up student.', 22, p.fg, bold=False, wrap=False, nm='Note')
    rising_phone(s, 'phone-home', 9.35, 1.6, 3.55, 'Bulletin on a phone: a student’s home page with top matches', 'Screenshot: home')


# ---- Slide 5: evidence (more) ----------------------------------------------------------------------------------
@variant('5D', 'ink', 'Twelve yes, four maybe, all 19 shown')
def v5d(s, p):
    eyebrow(s, p, 'Could Bulletin help you?')
    pt, base = big(s, X0, 2.15, 11.5, '12 yes. 4 maybe.', p.fg, maxpt=130, nm='Answers')
    for i in range(19):
        x = X0 + i * 0.6
        if i < 12:
            rect(s, x, 4.8, 0.5, 0.5, fill=p.fg, radius=0.07, nm=f'Yes {i + 1}')
        elif i < 16:
            rect(s, x, 4.8, 0.5, 0.5, fill=None, line=p.fg, line_w=3.5, radius=0.07, nm=f'Maybe {i - 11}')
        else:
            rect(s, x, 4.8, 0.5, 0.5, fill=None, line=p.dim, line_w=2.5, radius=0.07, nm=f'Other {i - 15}')
    text(s, X0, 5.7, 6, 0.6, '19 students', 28, p.soft, bold=False, wrap=False, nm='Asked')


@variant('5E', 'paper', 'The same answers as a percentage')
def v5e(s, p):
    eyebrow(s, p, 'Evidence')
    pt, base = big(s, X0, 1.5, 9.0, '63%', p.fg, nm='Number: 63%')
    text(s, X0, base + 0.4, 11.5, 0.9, '12 of 19 students say Bulletin would help.', 40, p.fg, bold=False, wrap=False, nm='Evidence')


@variant('5F', 'red', 'Asked, yes, maybe: three numbers')
def v5f(s, p):
    eyebrow(s, p, 'Evidence')
    for i, (b, sm) in enumerate((('19', 'asked'), ('12', 'said yes'), ('4', 'said maybe'))):
        x = X0 + i * 4.05
        if i:
            rect(s, x - 0.35, 2.55, 0.03, 3.7, fill=p.fg, nm='Divider')
        text(s, x, 2.4, 3.6, 3.0, b, 170, p.fg, spc=-3, wrap=False, nm=f'Number: {b}')
        text(s, x + 0.04, 5.2, 3.5, 0.6, sm, 32, p.fg, bold=False, wrap=False, nm=f'Detail: {sm}')


# ---- Slide 6: the process (more) -------------------------------------------------------------------------------
@variant('6D', 'paper', 'Three fixes in three columns')
def v6d(s, p):
    eyebrow(s, p, 'Fixes')
    colw = 3.95
    for i, (lab, old, new) in enumerate((('Name', 'Launchpad', 'Bulletin'), ('Quiz', 'Long', 'Short'), ('Design', 'Busy', 'Simple'))):
        x = X0 + i * colw
        if i:
            rect(s, x - 0.3, 2.35, 0.03, 4.6, fill=p.dim, nm='Divider')
        text(s, x, 2.5, 3.5, 0.5, lab.upper(), 22, p.soft, spc=3, wrap=False, nm=f'Label: {lab}')
        strike(text(s, x, 3.25, 3.5, 0.9, old, 44, p.soft, spc=-0.6, wrap=False, nm=f'Before: {old}'))
        down_arrow(s, x + 0.4, 4.35, 0.7, p.fg)
        text(s, x, 5.25, 3.6, 1.0, new, 56, p.fg, spc=-0.8, wrap=False, nm=f'After: {new}')


@variant('6E', 'ink', 'What broke, each one fixed')
def v6e(s, p):
    eyebrow(s, p, 'Fails')
    lines = [[(f'The {w}. ', p.fg), ('Fixed.', p.soft)] for w in ('name', 'quiz', 'design')]
    pt = min(84, fit_pt('The design. Fixed.', 11.3))
    text(s, X0, 1.55, 11.6, 5.4, lines, pt, p.fg, spc=-0.02 * pt, ls=1.05, wrap=False, nm='Fails')


@variant('6F', 'red', 'Four steps, each one higher')
def v6f(s, p):
    eyebrow(s, p, 'Process')
    for i, t in enumerate(('Form', 'Feedback', 'Fixes', 'Website')):
        h = 1.5 + i * 1.1
        sp = rect(s, X0 + i * 2.95, H - h, 2.75, h, fill=p.fg, nm=f'Step {i + 1}: {t}')
        tf = sp.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.TOP
        set_text(tf, [t], 36, p.bg, True, 'l', spc=-0.5)
        tf.margin_left = Inches(0.3)
        tf.margin_top = Inches(0.3)


# ---- Slide 7: outreach and how people get it, now with the positive feedback (the owner asked for it) ------------
# "Positive feedback" is backed by the owner's own notes: 8 classmates tested the prototype and most liked the phone design
# and the quiz (the top complaint was the length of the quiz, which was shortened), and 12 of 19 surveyed students said
# Bulletin would help. The slides do not claim more than that: no percentage and no quote.
@variant('7D', 'paper', 'Positive feedback, and where it came from')
def v7d(s, p):
    pt, base = big(s, X0, 1.2, 11.4, 'Positive feedback', p.fg, nm='Positive feedback')
    text(s, X0, base + 0.45, 11.5, 0.9, 'from 19 surveyed and 8 testers.', 40, p.fg, bold=False, wrap=False, nm='Where it came from')
    text(s, X0, 6.1, 7, 0.7, 'yourbulletin.tech', 36, p.fg, spc=-0.4, wrap=False, nm='Web address')
    free_tag(s, p, X0 + measure('yourbulletin.tech', 36) + 0.4, 6.12)


@variant('7E', 'ink', 'Surveyed, tested, positive feedback')
def v7e(s, p):
    eyebrow(s, p, 'Outreach')
    for i, (t, c) in enumerate((('19 surveyed.', p.soft), ('8 tested it.', p.soft), ('Positive feedback.', p.fg))):
        text(s, X0, 1.45 + i * 1.5, 11.5, 1.3, t, 76, c, spc=-1.2, wrap=False, nm=f'Line: {t}')
    text(s, X0, 6.3, 6, 0.6, 'yourbulletin.tech', 30, p.soft, bold=False, spc=-0.3, wrap=False, nm='Web address')
    text(s, X0 + measure('yourbulletin.tech', 30, False) + 0.5, 6.3, 3, 0.6, 'Free', 30, p.fg, wrap=False, nm='Free')


@variant('7F', 'red', 'Positive feedback and the real School page')
def v7f(s, p):
    eyebrow(s, p, 'Outreach')
    text(s, X0, 1.6, 5.6, 2.8, ['Positive', 'feedback.'], 66, p.fg, spc=-1.2, ls=1.0, wrap=False, nm='Positive feedback')
    text(s, X0, 4.1, 5.6, 0.8, '19 surveyed. 8 tested.', 30, p.fg, bold=False, wrap=False, nm='Where it came from')
    text(s, X0, 5.3, 5.6, 0.7, 'yourbulletin.tech', 32, p.fg, spc=-0.4, wrap=False, nm='Web address')
    text(s, X0, 5.95, 5.6, 0.7, 'Free.', 32, p.fg, bold=False, wrap=False, nm='Free')
    put(s, 'laptop', 'desktop-school', 6.5, 1.85, 6.45, 'Bulletin on a laptop: the clubs at The Village School, with the newsletter’s flyers on top', 'Screenshot: the School page, on a laptop', screen_w=1200)


@variant('7G', 'paper', 'Positive feedback so far, and what is next')
def v7g(s, p):
    pt, base = big(s, X0, 2.0, 11.4, 'Positive feedback so far.', p.fg, maxpt=130, nm='Positive feedback so far')
    rect(s, X0, base + 0.6, 1.2, 0.05, fill=p.fg, nm='Rule')
    text(s, X0, base + 0.95, 11.5, 1.6, ['Next: student government', 'and activities director.'], 40, p.fg, bold=False, ls=1.1, wrap=False, nm='Next')


# The owner's own wording was "say that customers have positive feedback". The other versions say surveyed and testers (the
# people who answered are students who tried a free site); this one uses the word the owner asked for. The speaker notes
# of slide 7 already say to name who the customers are out loud ("students who tried a free site").
@variant('7H', 'ink', 'Your words: customers have positive feedback')
def v7h(s, p):
    eyebrow(s, p, 'Outreach')
    lines = ['Customers have', 'positive feedback.']
    pt = min(92, min(fit_pt(l, 11.5) for l in lines))
    text(s, X0, 1.85, 11.5, 3.4, lines, pt, p.fg, spc=-0.02 * pt, ls=1.02, wrap=False, nm='Customers have positive feedback')
    text(s, X0, 1.85 + 2 * pt / 72 * 1.1 + 0.65, 9, 0.7, '19 surveyed. 8 tested it.', 36, p.soft, bold=False, wrap=False, nm='Where it came from')


# ---- Slide 8: the ask (more) -----------------------------------------------------------------------------------
@variant('8D', 'paper', 'The ask and the real School page')
def v8d(s, p):
    eyebrow(s, p, 'The ask')
    lines = ['Partner with', 'local schools,', 'including Village.']
    pt = min(46, min(fit_pt(l, 5.5) for l in lines))
    text(s, X0, 1.65, 5.7, 3.6, lines, pt, p.fg, spc=-0.02 * pt, ls=1.1, wrap=False, nm='Ask')
    text(s, X0, 5.35, 5.5, 0.6, 'Passions, organized.', 28, p.soft, bold=False, wrap=False, nm='Result')
    put(s, 'laptop', 'desktop-school', 6.55, 1.75, 6.4, 'Bulletin on a laptop: the clubs at The Village School, with the newsletter’s flyers on top', 'Screenshot: the School page, on a laptop', screen_w=1200)


@variant('8E', 'ink', 'Local schools plus Bulletin equals passions, organized')
def v8e(s, p):
    eyebrow(s, p, 'Partnership')
    pt = 56
    w1, w2 = measure('Local schools', pt), measure('Bulletin', pt)
    em = pt / 72
    y1, y2 = 1.8, 3.95
    text(s, X0, y1, w1 + 0.2, 1.1, 'Local schools', pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Local schools')
    plus_sign(s, X0 + w1 + 0.65, y1 + 0.55 * em + 0.05, 0.62, p.fg)
    text(s, X0 + w1 + 1.3, y1, w2 + 0.2, 1.1, 'Bulletin', pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Bulletin')
    equals_sign(s, X0 + 0.4, y2 + 0.55 * em + 0.05, 0.62, p.fg)
    text(s, X0 + 1.2, y2, 9.5, 1.1, 'Passions, organized.', pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Result')
    text(s, X0, 6.05, 8, 0.6, 'Starting with Village.', 30, p.soft, bold=False, wrap=False, nm='Start')


@variant('8F', 'red', 'The ask and what a partnership means')
def v8f(s, p):
    lines = ['Partner with', 'local schools,', 'including Village.']
    pt = min(66, min(fit_pt(l, 11.0) for l in lines))
    text(s, X0, 1.15, 11.6, 3.7, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Ask')
    x = X0
    for t in ('Share.', 'Update.', 'Announce.'):
        x += chip(s, x, 5.4, t, 30, p.fg) + 0.3


# ---- Slide 9: thank you (more) ---------------------------------------------------------------------------------
@variant('9C', 'paper', 'Thank you and questions')
def v9c(s, p):
    pt, base = big(s, X0, 1.4, 11.4, 'Thank you.', p.fg, maxpt=230, nm='Thank you')
    text(s, X0, base + 0.5, 9, 0.9, 'Questions?', 54, p.soft, bold=False, wrap=False, nm='Questions')
    text(s, X0, 6.5, 9, 0.6, 'yourbulletin.tech', 28, p.soft, bold=False, wrap=False, nm='Web address')


@variant('9D', 'red', 'The tagline and the real landing page')
def v9d(s, p):
    logo(s, 'onred', X0, 0.85, 4.4)
    text(s, X0, 2.3, 7, 0.8, 'Thank you.', 38, p.fg, bold=False, wrap=False, nm='Thank you')
    text(s, X0, 3.1, 8.2, 3.6, ['Find your', 'thing.'], 96, p.fg, spc=-2, ls=0.95, wrap=False, nm='Tagline')
    rising_phone(s, 'phone-landing', 9.2, 1.7, 3.7, 'Bulletin’s landing page on a phone: Find your thing, with a Take the quiz button', 'Screenshot: landing page')


@variant('9E', 'ink', 'The tagline as your last words')
def v9e(s, p):
    text(s, X0, 0.95, 8, 0.8, 'Thank you.', 38, p.soft, bold=False, wrap=False, nm='Thank you')
    big(s, X0, 2.3, 11.4, 'Find your thing.', p.fg, maxpt=200, nm='Tagline')
    text(s, X0, 6.4, 9, 0.6, 'yourbulletin.tech', 28, p.soft, bold=False, wrap=False, nm='Web address')


# ---- the speaker notes (the script lines for each slide; the script document has the same lines) ------------------
NOTES = {}                                  # keyed by slide number as text ('1' to '9'), and 'W' for the extra slide
NOTES_FILE = os.path.join(HERE, 'notes.json')
if os.path.exists(NOTES_FILE):
    NOTES = json.load(open(NOTES_FILE, encoding='utf-8'))

# ----------------------------------------------------------------------------------------------------------------
# build: every version in order, or only the picked ones
# ----------------------------------------------------------------------------------------------------------------
order = [x.strip().upper() for x in args.pick.split(',') if x.strip()] or sorted(V, key=lambda i: (V[i]['n'], i))
for vid in order:
    assert vid in V, f'there is no version {vid}'
built = []
for vid in order:
    v = V[vid]
    mode = MODE_OVERRIDE.get(vid, v['mode'])
    s = new_slide(PAL[mode])
    v['build'](s, PAL[mode])
    note = NOTES.get(v['key'], '') + (f'\nTHIS VERSION: {v["note"]}' if v['note'] else '')
    s.notes_slide.notes_text_frame.text = (f'VERSION {vid}: {v["why"]} ({mode}). Pick one version per slide.\n\n' if not args.pick else '') + note
    # "screens": the slide shows a real picture of the app (the pictures are named "Screenshot: ...")
    built.append(dict(id=vid, n=v['n'], mode=mode, why=v['why'], screens=any(sp.name.startswith('Screenshot') for sp in s.shapes)))
prs.save(OUT)

# ----------------------------------------------------------------------------------------------------------------
# checks: words on each slide, colours, warnings, and no name anywhere
# ----------------------------------------------------------------------------------------------------------------
print('saved', OUT)
OK = True
ns = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
FAMILY = {INK: 'ink', WHITE: 'white', PAPER: 'white', RED: 'red'}
for b, sl in zip(built, prs.slides):
    words = []
    for sp in sl.shapes:
        if sp.has_text_frame and sp.text_frame.text.strip():
            words += sp.text_frame.text.split()
    # the brand colours used on the slide (background, shapes, lines and text); grays are neutrals and not counted
    used = {sl.background.fill.fore_color.rgb.__str__()}
    for sp in sl.shapes:
        if sp.shape_type != 13:
            used |= {e.get('val') for e in sp._element.iter(ns + 'srgbClr')}
    fams = {FAMILY[c] for c in used if c in FAMILY}
    bad = [c for c in used if c not in FAMILY and c not in ('4F4F56', 'C4C4CA', '4A4A50', 'C9C9CE')]
    flag = ''
    if len(words) > 10:
        flag += '  <-- OVER 10 WORDS'
        OK = False
    if len(fams) > 2:
        flag += f'  <-- ALL THREE COLOURS {sorted(fams)}'
        OK = False
    if bad:
        flag += f'  <-- unknown colours {bad}'
        OK = False
    print(f'{b["id"]} ({b["mode"]:5}) {len(words):2d} words, colours {"+".join(sorted(fams)):9}: {" ".join(words)}{flag}')
for wmsg in WARN:
    print('WARNING', wmsg)
print('every slide has 10 words or fewer and uses two brand colours at most' if OK else 'PROBLEMS: see the lines marked with <--')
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
for b, sl in zip(built, prs.slides):
    for sp in sl.shapes:
        if sp.shape_type == 6:
            problems.append(f'{b["id"]}: a group ({sp.name})')
        if sp.left < 0 or sp.top < 0 or sp.left + sp.width > sw + 12 or sp.top + sp.height > sh + 12:
            problems.append(f'{b["id"]}: {sp.name} sticks out of the slide')
        if sp.shape_type == 13 and not sp._element.nvPicPr.cNvPr.get('descr'):
            problems.append(f'{b["id"]}: picture without a description ({sp.name})')
print('Canva check: ' + ('ok (no groups, nothing off the slide, every picture described)' if not problems else '; '.join(problems)))
json.dump(built, open(os.path.splitext(OUT)[0] + '.versions.json', 'w'), indent=1)
