"""
Builds the Bulletin pitch deck as an editable PowerPoint file (.pptx) that Canva can import.

The deck is EXACTLY EIGHT SLIDES, in the order of the class directions (Swancoat 6.2.1, "Creating your slide deck"), and every
version of every slide answers what its item in the directions asks (the owner, 2026-12-01: "each slide [has to be the] exact
format of what is in the directions, it has to answer what the thing asks"):
  1  business name, your logo and a hook that includes your WHY (then you introduce yourself out loud)
  2  the problem, and how you know it is one (a survey)
  3  the solution: how it works, how it meets the need, what it is worth to the customer
  4  the target audience: demographic, geographic, psychographic and behavioral
  5  evidence of demand or viability (survey results, the prototype, customer feedback)
  6  what you did to develop the idea: the process, and the roadblocks and fails
  7  how you reached out to customers, how they get the product, how you communicated with them (positive feedback)
  8  the ask: what you need, why, and what it will accomplish (then you finish your presentation out loud)
The extra "How it started" slide (the owner's why values: Convenience, Community, Future) is now part of slide 1, because the
directions say slide 1 "should include your WHY", and the Thank you slide is gone: the owner asked to "incorporate that new
slide into the amount I'm supposed to have", and the directions list eight slides. The script at the end checks all of this
(REQUIRE below) and stops the deck from being called finished if a version leaves something out.

The directions say "No more than 10 words per slide" and "Keywords (2-3)", so 10 is a ceiling, not a target ("you dont have
to hit all 10 words on every slide"). No slide carries a name: the speaker says it out loud.

There are SEVERAL VERSIONS of every slide (a code like 3G; 54 in all) so the owner can choose ("give me more options for every
single slide", and again on 2026-12-01 after the directions fix: "and still give options for every single slide"). A version
that fails its slide's item in the directions was taken out of this file on 2026-12-01 (the old versions are in git history, in
commits ac771c6 and earlier); the codes of the versions that stayed did not change (2C and 8A, 8D to 8F were rewritten to show
what the directions ask). Round 4 (the same night, after the owner's 20:02 message) took out slide 7's older versions ("the numbers
arent impressive") and added 2G to 2I (real crops of the school newsletter: "im pitching to students from my school"), 5G to 5K,
6L and 6M (6K with a word under every step and a real picture of the app), 7L to 7O and 8J, and slide 8 lost its "Passions,
organized." line. Round 5 (2026-12-01 21:07, sent again 2026-12-02 07:04): "have the text match the problem shown in the images"
(2G to 2I got headlines that name their picture, and 2J is new), "the numbers out of 19 are NOT IMPRESSIVE, either express it as a
percent or find some other way" (every number on slide 5 is now a percent of the 19 who answered, with "of 19 students" kept in
small words so the base is never hidden; 5A to 5C say 63%, 5L and 5M add a bar, 5G and 5J were rewritten and the old "12 of 19"
wording is gone), "fill the slide a littleeee more" (slide 6: taller, wider steps, bigger words and a drawn icon in every step),
"7L, but say experienced engineer" (all of slide 7) and, for slide 8, "reach more students, help them build passions ... add the
word nearby schools" (8D now reads "Partner with Village, nearby schools. Reach more students. Build passions.", and the new 8K
reads "Partner with nearby schools. Reach more students. Help build passions."; the owner's own sentence is 12 or 13 words and the
class limit is 10, so the full sentence is for the speaker's mouth and is in the notes). Each version uses at most two of the three
brand colours (Ink, white, Pin Red): its colour mode is 'paper' (Ink on Paper), 'ink' (white on Ink) or 'red' (white on Pin
Red), and the colour can be swapped on any version (--mode). A version that shows a real picture of the app is marked "real
screens" on the pick sheet (those also work as the plan B when the school's Wi-Fi blocks the site). Nothing is decoration: no
ribbons, bars, cards or tinted boxes. Slide 7 says that the reviews were positive and from whom (most classmates, an IT
professional, an experienced engineer), only in words the owner's own notes support (no percentage, quote or name is invented).

    python3 tools/deck/make_shots.py tools/deck/shots                              # real pictures of the app (Playwright)
    python3 tools/deck/make_news_crops.py --orgs A.png --flyers B.png --hours C.png --out tools/deck/news   # the school newsletter pictures
    python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-all-versions.pptx --news tools/deck/news   # every version, to choose from
    python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-pitch-deck.pptx --news tools/deck/news --pick 1H,2G,3H,4G,5L,6L,7L,8D
    # (add --mode 7L=ink,6L=paper to change the colour of a version; --shots DIR says where the pictures of the app are; --news DIR
    #  where the newsletter pictures are: they are the school's, so they are never committed)

Then make the PDF pick sheet and look at it:  python3 tools/deck/make_picksheet.py tools/deck/out/Bulletin-all-versions.pptx
(add --draft 1H,2G,... to tag the versions that are in the draft deck; --slides, --skip and --locked leave out what is already chosen). The speaker notes come from notes.json (one entry for
each slide number, "1" to "8"), plus an optional one-line `note=` that a version can add (2G to 2J, 5G to 5M, 7L to 7O, 8D, 8J and 8K do).
Everything on a slide is a plain text box, shape or picture, so every word and colour can be edited in Canva. There are no
charts or grouped objects (Canva turns those into flat pictures or skips them). The phone and laptop frames are part of
their pictures (see mockups.py). The script lines are in the speaker notes (NOTES below) and in the script document.
The script prints the words on every slide, warns when a line of text may not fit, stops if a name from NO_NAMES is
anywhere in the file, checks that no slide uses all three brand colours, and checks that every version shows what the
directions ask for on its slide and that a deck made with --pick has exactly eight slides, one for each of slides 1 to 8.
"""
import argparse, glob, json, math, os, re, subprocess, sys
from PIL import Image, ImageFont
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
ap.add_argument('--news', default=os.path.join(HERE, 'news'), help='the folder made by make_news_crops.py (the school newsletter pictures on slides 2 and 5; not in the repository)')
ap.add_argument('--pick', default='', help='for example 1B,2A,3C,4A,5A,6B,7A,8A: only these versions, in this order')
ap.add_argument('--mode', default='', help='change the colour of a version, for example 3B=red,6A=ink (paper, ink or red)')
args = ap.parse_args()

IMG = os.path.join(HERE, 'img')
ASSETS = os.path.join(REPO, 'assets')
SHOTS = args.shots
NEWS = args.news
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


def news_pic(slide, pic, x, y, width, alt, nm):
    """A picture cut out of the school newsletter (make_news_crops.py), in a thin frame. Returns its height in inches."""
    src = os.path.join(NEWS, pic + '.png')
    if not os.path.exists(src):
        raise SystemExit(f'the newsletter picture {src} is missing: run tools/deck/make_news_crops.py first and pass its folder with --news')
    out = os.path.join(TMP, f'news-{pic}.png')
    size = mockups.flat(src, out, w=Image.open(src).width)
    h = width * size[1] / size[0]
    picture(slide, out, x, y, w=width, h=h, alt=alt, nm=nm)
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
# the deck: eight slides, several versions of each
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
        key = vid[:-1]                      # the slide number as text: '1' to '8'
        V[vid] = dict(n=int(key), key=key, mode=mode, why=why, note=note, build=fn)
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



# ----------------------------------------------------------------------------------------------------------------
# helpers shared by the versions
# ----------------------------------------------------------------------------------------------------------------
VALUES = ('Convenience', 'Community', 'Future')      # the owner's "why" values: slide 1 carries them, because the directions say slide 1 "should include your WHY"
HOOK = f"{N['school']} clubs. Where do you start?"   # a hook: 98 is the real number of clubs and teams in the app for The Village School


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


def why_label(s, p, x, y):
    """The small label WHY that goes in front of the three values on slide 1."""
    text(s, x, y, 1.4, 0.4, 'WHY', 22, p.soft, spc=3, wrap=False, nm='Label')


def icon(s, p, kind, x, y, c=None, bg=None):
    """A small icon about 0.8 inch tall, in the main colour, drawn from plain shapes (so Canva can edit it): a person, a map pin,
    a magnifying glass, a phone, a school, two people, a check mark, a clipboard, a speech bubble, and the three places club news
    lives today (a flyer, a spreadsheet, a group chat), a laptop and a gear. `c` and `bg` swap the two colours, for an icon that
    sits inside a filled box (the steps on slide 6): `c` is the colour of the icon, `bg` the colour of its cut-outs."""
    c, bg = c or p.fg, bg or p.bg
    if kind == 'person':
        oval(s, x + 0.2, y, 0.4, 0.4, fill=c, nm='Icon: head')
        rect(s, x + 0.05, y + 0.48, 0.7, 0.32, fill=c, radius=0.16, nm='Icon: body')
    elif kind == 'pin':
        oval(s, x + 0.12, y, 0.56, 0.56, fill=c, nm='Icon: pin')
        poly(s, [(x + 0.14, y + 0.42), (x + 0.66, y + 0.42), (x + 0.4, y + 0.82)], c, nm='Icon: pin point')
        oval(s, x + 0.31, y + 0.19, 0.18, 0.18, fill=bg, nm='Icon: pin dot')
    elif kind == 'lens':
        oval(s, x + 0.08, y, 0.5, 0.5, fill=None, line=c, line_w=5, nm='Icon: lens')
        h_ = rect(s, x + 0.5 - 0.02, y + 0.55, 0.36, 0.1, fill=c, nm='Icon: handle')
        h_.rotation = 45
    elif kind == 'phone':
        rect(s, x + 0.2, y, 0.42, 0.8, fill=None, line=c, line_w=4, radius=0.08, nm='Icon: phone')
        rect(s, x + 0.34, y + 0.64, 0.14, 0.05, fill=c, nm='Icon: button')
    elif kind == 'school':
        poly(s, [(x + 0.0, y + 0.36), (x + 0.4, y + 0.0), (x + 0.8, y + 0.36)], c, nm='Icon: roof')
        rect(s, x + 0.08, y + 0.36, 0.64, 0.44, fill=c, nm='Icon: building')
        rect(s, x + 0.33, y + 0.52, 0.14, 0.28, fill=bg, nm='Icon: door')
    elif kind == 'people':
        person(s, x + 0.28, y, c, sz=0.9, nm='Icon: person')
        person(s, x + 0.9, y, c, sz=0.9, nm='Icon: person')
    elif kind == 'check':
        poly(s, [(x + 0.0, y + 0.44), (x + 0.14, y + 0.30), (x + 0.30, y + 0.46), (x + 0.66, y + 0.04), (x + 0.80, y + 0.18),
                 (x + 0.30, y + 0.76)], c, nm='Icon: check')
    elif kind == 'clipboard':
        rect(s, x + 0.12, y + 0.08, 0.58, 0.72, fill=None, line=c, line_w=4, radius=0.06, nm='Icon: clipboard')
        rect(s, x + 0.28, y, 0.26, 0.16, fill=c, radius=0.04, nm='Icon: clip')
        for k in range(3):
            rect(s, x + 0.24, y + 0.32 + k * 0.14, 0.34, 0.05, fill=c, nm='Icon: line')
    elif kind == 'bubble':
        rect(s, x, y + 0.05, 0.82, 0.58, fill=c, radius=0.14, nm='Icon: bubble')
        poly(s, [(x + 0.14, y + 0.58), (x + 0.4, y + 0.58), (x + 0.12, y + 0.82)], c, nm='Icon: bubble tail')
        for k in range(3):
            oval(s, x + 0.19 + k * 0.2, y + 0.28, 0.1, 0.1, fill=bg, nm='Icon: dot')
    elif kind == 'flyer':
        rect(s, x + 0.1, y, 0.62, 0.8, fill=None, line=c, line_w=4, nm='Icon: flyer')
        rect(s, x + 0.22, y + 0.14, 0.38, 0.12, fill=c, nm='Icon: flyer headline')
        for k in range(3):
            rect(s, x + 0.22, y + 0.38 + k * 0.12, 0.38, 0.04, fill=c, nm='Icon: line')
    elif kind == 'sheet':
        rect(s, x, y + 0.05, 0.9, 0.7, fill=None, line=c, line_w=4, nm='Icon: spreadsheet')
        rect(s, x, y + 0.28, 0.9, 0.04, fill=c, nm='Icon: row')
        rect(s, x, y + 0.5, 0.9, 0.04, fill=c, nm='Icon: row')
        rect(s, x + 0.3, y + 0.05, 0.04, 0.7, fill=c, nm='Icon: column')
        rect(s, x + 0.6, y + 0.05, 0.04, 0.7, fill=c, nm='Icon: column')
    elif kind == 'laptop':
        rect(s, x + 0.08, y + 0.08, 0.66, 0.46, fill=None, line=c, line_w=4, radius=0.05, nm='Icon: laptop screen')
        rect(s, x, y + 0.62, 0.82, 0.09, fill=c, radius=0.04, nm='Icon: laptop base')
    elif kind == 'gear':
        # a ring with eight teeth (each tooth is a small bar turned around the middle of the gear)
        cx, cy = x + 0.43, y + 0.43
        for k in range(8):
            a = math.radians(k * 45)
            t = rect(s, cx + 0.32 * math.sin(a) - 0.07, cy - 0.32 * math.cos(a) - 0.1, 0.14, 0.2, fill=c, nm='Icon: tooth')
            t.rotation = k * 45
        oval(s, cx - 0.27, cy - 0.27, 0.54, 0.54, fill=c, nm='Icon: gear')
        oval(s, cx - 0.12, cy - 0.12, 0.24, 0.24, fill=bg, nm='Icon: gear hole')
    else:
        raise ValueError(kind)


# ---- Slide 1: business name, your logo and a hook that includes your WHY -----------------------------------------
# The directions: "Business name, your logo ... Attention-grabber/hook ... This should include your WHY. Then introduce yourself."
# The why is the owner's three values (Convenience, Community, Future); the bigger story is in the speaker notes. Bulletin is the
# biggest thing on every version ("bulletin should be the biggest thing there").
@variant('1G', 'ink', 'The big logo, a hook and your three values')
def v1g(s, p):
    h = logo(s, 'white', X0, 0.8, 11.6)
    pt = min(50, fit_pt(HOOK, 11.4))
    text(s, X0, 0.8 + h + 0.55, 11.5, 0.95, HOOK, pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Hook')
    y = 5.4
    rect(s, X0, y, W - 2 * X0, 0.03, fill=p.dim, nm='Rule')
    why_label(s, p, X0, y + 0.52)
    sz, gap = 36, 0.9
    ws = [measure(v, sz) for v in VALUES]           # each value gets its real width, so the gaps between them are even
    x = X0 + 1.7
    for i, v in enumerate(VALUES):
        text(s, x, y + 0.34, ws[i] + 0.2, 0.8, v, sz, p.fg, spc=-0.5, wrap=False, nm=f'Why: {v}')
        x += ws[i] + gap

@variant('1H', 'paper', 'The logo, a hook in big type, and your values with icons')
def v1h(s, p):
    h = logo(s, 'ink', X0, 0.7, 9.8)
    lines = [f"{N['school']} clubs.", 'Where do you start?']
    pt = min(56, min(fit_pt(l, 11.3) for l in lines))
    text(s, X0, 0.7 + h + 0.45, 11.6, 2.0, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Hook')
    y, colw = 5.55, 3.7
    for i, (ic, v) in enumerate(zip(('phone', 'person', 'lens'), VALUES)):
        x = X0 + i * (colw + 0.23)
        rect(s, x, y, colw, 0.04, fill=p.fg, nm='Rule')
        icon(s, p, ic, x, y + 0.32)
        text(s, x + 0.95, y + 0.52, colw - 0.95, 0.6, v, 28, p.fg, spc=-0.3, wrap=False, nm=f'Why: {v}')

@variant('1I', 'red', 'The logo, a hook and your values, with the real app')
def v1i(s, p):
    h = logo(s, 'onred', X0, 0.8, 7.4)
    lines = [f"{N['school']} clubs.", 'Where do you start?']
    pt = min(48, min(fit_pt(l, 7.9) for l in lines))
    text(s, X0, 0.8 + h + 0.6, 8.2, 1.7, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Hook')
    y = 5.55
    rect(s, X0, y, 7.9, 0.03, fill=p.fg, nm='Rule')
    why_label(s, p, X0, y + 0.44)
    x = X0 + 1.2
    for v in VALUES:
        text(s, x, y + 0.36, measure(v, 28) + 0.2, 0.7, v, 28, p.fg, spc=-0.3, wrap=False, nm=f'Why: {v}')
        x += measure(v, 28) + 0.4
    rising_phone(s, 'phone-clubs', 9.25, 1.6, 3.6, f"Bulletin on a phone: the list of {N['school']} clubs and teams at The Village School", 'Screenshot: the club list')

@variant('1J', 'ink', 'The big logo, a one-line story as the hook, and your values')
def v1j(s, p):
    h = logo(s, 'white', X0, 0.8, 11.6)
    t = 'So much to try. Hard to find.'
    pt = min(50, fit_pt(t, 11.4))
    text(s, X0, 0.8 + h + 0.55, 11.5, 0.95, t, pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Hook')
    x = X0
    for v in VALUES:
        x += chip(s, x, 5.55, v, 28, p.fg) + 0.3

@variant('1K', 'paper', 'Centered: the logo, a hook and your values')
def v1k(s, p):
    lw = 9.8
    h = logo(s, 'ink', (W - lw) / 2, 0.95, lw)
    pt = min(46, fit_pt(HOOK, 11.4))
    text(s, 0, 0.95 + h + 0.55, W, 0.9, HOOK, pt, p.fg, align='c', spc=-0.02 * pt, wrap=False, nm='Hook')
    text(s, 0, 5.1, W, 0.4, 'WHY', 22, p.soft, align='c', spc=3, wrap=False, nm='Label')
    sz, gap = 34, 0.9
    ws = [measure(v, sz) for v in VALUES]
    x = (W - (sum(ws) + 2 * gap)) / 2
    for i, v in enumerate(VALUES):
        text(s, x, 5.65, ws[i] + 0.2, 0.7, v, sz, p.fg, spc=-0.02 * sz, wrap=False, nm=f'Why: {v}')
        x += ws[i]
        if i < 2:
            oval(s, x + gap / 2 - 0.06, 5.65 + 0.27, 0.12, 0.12, fill=p.fg, nm='Dot')
            x += gap


# ---- Slide 2: the problem, and how you know it is one ---------------------------------------------------------------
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

@variant('2C', 'red', 'The number, and the places the news is scattered across')
def v2c(s, p):
    # the three places club news lives today, drawn small: the weekly flyers, the spreadsheet and the group chats
    for i, kind in enumerate(('flyer', 'sheet', 'bubble')):
        icon(s, p, kind, X0 + i * 1.4, 0.8)
    pt, base = big(s, X0, 2.3, 8.2, '11 of 16', p.fg, nm='Number: 11 of 16')
    text(s, X0, base + 0.35, 11.5, 1.5, ['surveyed students struggle', 'to find opportunities.'], 40, p.fg, bold=False, ls=1.1, wrap=False, nm='Problem')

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

# The owner (2026-12-01): "I think there should be somewhere where you utilize images of the problem happening at my school, because I'm
# pitching to students from my school". Versions 2G to 2J show real pictures cut from the school's own weekly newsletter (see
# make_news_crops.py): the Get Involved paragraph that sends a student to "the VHS Orgs spreadsheet" to find a club, and two of the
# flyers. Then (2026-12-01, 21:07): "for slide 2 have the text match the problem shown in the images". So the words that sit with a
# picture now say what that picture shows, in a headline of four words or fewer ("Clubs hide in spreadsheets.", "New flyers every
# week.", "Where are the clubs?", "Flyers. Spreadsheets."), and the survey line keeps its number and the word "surveyed". 2B and 2D (the
# owner's two favourites) are still there without pictures. The survey asked "do you normally have a problem finding opportunities to get
# involved in what you like?": the notes say to say "struggle to find opportunities" out loud, so nobody thinks it asked about spreadsheets.
ORGS_NOTE = ('The school newsletter’s Get Involved section: if you haven’t heard from a club you’re interested in, find its contact '
             'information in the VHS Orgs spreadsheet and reach out, or stop by a meeting')
SURVEY_SAYS = 'Say “struggle to find opportunities” out loud: that is what the survey asked.'


@variant('2G', 'ink', 'Clubs hide in spreadsheets: the newsletter that sends you to one, with 11 of 16 students lit up',
         note='The picture is the school’s own newsletter; the frame is round the sentence that sends a student to the VHS Orgs spreadsheet. ' + SURVEY_SAYS)
def v2g(s, p):
    head = 'Clubs hide in spreadsheets.'
    pt = min(60, fit_pt(head, 11.5))
    text(s, X0, 0.55, 11.7, 1.1, head, pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Problem: clubs hide in spreadsheets')
    pw, y0 = 6.0, 1.95
    h = news_pic(s, 'news-orgs', X0, y0, pw, ORGS_NOTE, 'Picture: the school newsletter, Get Involved')
    # a frame round the last paragraph of the picture (the sentence about the spreadsheet); the picture is white, so the frame is the dark colour
    rect(s, X0 + 0.006 * pw, y0 + 0.734 * h, 0.988 * pw, 0.239 * h, fill=None, line=p.bg, line_w=4, nm='Highlight: the spreadsheet sentence')
    x2, w2 = 7.5, 4.93
    pt2, base = big(s, x2, y0, w2, '11 of 16', p.fg, nm='Number: 11 of 16')
    people(s, p, x2, base + 0.25, w2, 1.4, 8, 2, 16, 11, sz=0.62)
    text(s, x2, base + 0.25 + 1.4 + 0.3, w2, 1.0, ['surveyed students', 'struggle.'], 30, p.soft, bold=False, ls=1.1, wrap=False, nm='Survey')


@variant('2H', 'paper', 'New flyers every week: the number, all 16 students in a row, and two of the weekly flyers',
         note='The pictures are two flyers from this week’s school newsletter. ' + SURVEY_SAYS)
def v2h(s, p):
    lw = 7.6
    lines = ['New flyers', 'every week.']
    pt = min(64, min(fit_pt(l, lw) for l in lines))
    text(s, X0, 0.6, lw + 0.2, 2.2, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Problem: new flyers every week')
    pt2, base = big(s, X0, 3.15, 4.6, '11 of 16', p.fg, nm='Number: 11 of 16')
    people(s, p, X0, base + 0.3, lw, 0.95, 16, 1, 16, 11, sz=0.72)
    text(s, X0, base + 0.3 + 0.95 + 0.35, lw, 0.7, 'surveyed students struggle.', 30, p.fg, bold=False, wrap=False, nm='Survey')
    fw = 2.6
    news_pic(s, 'news-focus', 9.35, 0.6, fw, 'A flyer from the school newsletter: The Focus Factory, a Thursday study event with free pizza', 'Picture: a flyer, The Focus Factory')
    news_pic(s, 'news-tech', 9.35, 3.85, fw, 'A flyer from the school newsletter: Tech Drive, donate your old tech for one service hour', 'Picture: a flyer, Tech Drive')


@variant('2I', 'red', 'Where are the clubs? The newsletter’s own answer sits under the number',
         note='The strip at the bottom is a sentence from this week’s school newsletter: it answers the question. ' + SURVEY_SAYS)
def v2i(s, p):
    q = ['Where are', 'the clubs?']
    pt = min(92, min(fit_pt(l, 7.3) for l in q))
    text(s, X0, 0.55, 7.6, 2.8, q, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Problem: where are the clubs')
    x2, w2 = 8.45, 3.98
    pt2, base = big(s, x2, 0.8, w2, '11 of 16', p.fg, nm='Number: 11 of 16')
    text(s, x2, base + 0.2, w2, 1.2, ['surveyed students', 'struggle.'], 26, p.fg, bold=False, ls=1.1, wrap=False, nm='Survey')
    pw = W - 2 * X0
    path = os.path.join(NEWS, 'news-orgs-line.png')
    h = pw * Image.open(path).height / Image.open(path).width if os.path.exists(path) else 0
    news_pic(s, 'news-orgs-line', X0, H - 0.55 - h, pw, ORGS_NOTE, 'Picture: a sentence from the school newsletter')


@variant('2J', 'paper', 'The words “Flyers. Spreadsheets.” and 69% of surveyed students, with two flyers and the newsletter’s spreadsheet sentence',
         note='The pictures are two flyers and a sentence from this week’s school newsletter. 69% is 11 of 16 (3 of the 11 said “sometimes”), so say “11 of 16” out loud if asked. ' + SURVEY_SAYS)
def v2j(s, p):
    lw = 7.2
    lines = ['Flyers.', 'Spreadsheets.']
    pt = min(80, min(fit_pt(l, lw) for l in lines))
    text(s, X0, 0.6, lw + 0.2, 2.6, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Problem: flyers, spreadsheets')
    text(s, X0, 3.3, lw, 1.7, ['69% of surveyed students', 'struggle to find opportunities.'], 30, p.fg, bold=False, ls=1.15, wrap=False, nm='Survey')
    fw = 2.0
    news_pic(s, 'news-focus', 8.45, 0.6, fw, 'A flyer from the school newsletter: The Focus Factory, a Thursday study event with free pizza', 'Picture: a flyer, The Focus Factory')
    news_pic(s, 'news-tech', 8.45 + fw + 0.2, 0.6, fw, 'A flyer from the school newsletter: Tech Drive, donate your old tech for one service hour', 'Picture: a flyer, Tech Drive')
    pw = W - 2 * X0
    path = os.path.join(NEWS, 'news-orgs-line.png')
    h = pw * Image.open(path).height / Image.open(path).width if os.path.exists(path) else 0
    news_pic(s, 'news-orgs-line', X0, H - 0.55 - h, pw, ORGS_NOTE, 'Picture: a sentence from the school newsletter')


# ---- Slide 3: the solution: how it works, how it meets the need, and what it is worth to the customer -----------------
@variant('3G', 'red', 'Answer, match, join, and why it is worth it: a laptop with the real app')
def v3g(s, p):
    eyebrow(s, p, 'Solution')
    text(s, X0, 1.55, 4.6, 3.3, ['Answer.', 'Match.', 'Join.'], 60, p.fg, spc=-1, ls=1.0, wrap=False, nm='How it works')
    text(s, X0, 4.85, 4.5, 1.7, ['One place.', 'Personalized.', 'Free.'], 30, p.fg, bold=False, ls=1.12, wrap=False, nm='Value')
    put(s, 'laptop', 'desktop-community', 5.2, 1.75, 7.75, 'Bulletin on a laptop: Houston opportunities, each with a match level out of 10 and why it matched', 'Screenshot: community, on a laptop', screen_w=1200)

@variant('3H', 'ink', 'Answer, match, save: three real screens, with what each gives you')
def v3h(s, p):
    steps = (('Answer.', 'Your words', 'phone-quiz2', 'Bulletin’s quiz on a phone: write in your own words what you like'),
             ('Match.', '1–10', 'phone-matches', 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched'),
             ('Save.', 'One place', 'phone-activity', 'Bulletin on a phone: My Activities, with saved opportunities'))
    pw = 3.75
    for i, (word, cap, shot, alt) in enumerate(steps):
        x = 0.62 + i * 4.1
        text(s, x + 0.39, 0.65, 3.4, 0.9, word, 50, p.fg, spc=-0.8, wrap=False, nm=f'Step: {word}')
        text(s, x + 0.39, 1.48, 3.4, 0.5, cap, 26, p.soft, bold=False, wrap=False, nm=f'Detail: {cap}')
        rising_phone(s, shot, x, 2.2, pw, alt, f'Screenshot: {word}')

@variant('3I', 'paper', 'Flyers, spreadsheets and chats become one quiz and one list')
def v3i(s, p):
    eyebrow(s, p, 'Solution')
    old = text(s, X0, 2.25, 6.0, 3.8, ['Flyers', 'Spreadsheets', 'Group chats'], 54, p.soft, ls=1.12, wrap=False, nm='Before')
    strike(old)
    arrow(s, 6.55, 3.8, 1.3, 0.8, p.fg)
    pt = min(62, fit_pt('One quiz.', 4.5))
    text(s, 8.35, 2.7, 4.7, 2.4, ['One quiz.', 'One list.'], pt, p.fg, spc=-0.02 * pt, ls=1.05, wrap=False, nm='After')

@variant('3J', 'paper', 'Write a little, get matched; one place, free: two real screens')
def v3j(s, p):
    eyebrow(s, p, 'Solution')
    lines = ['Write a little.', 'Get matched.']
    pt = min(62, min(fit_pt(l, 6.2) for l in lines))
    text(s, X0, 1.95, 6.0, 2.5, lines, pt, p.fg, spc=-0.02 * pt, ls=1.05, wrap=False, nm='How it works')
    text(s, X0, 4.55, 5.8, 0.7, 'One place. Free.', 34, p.soft, bold=False, wrap=False, nm='Value')
    rising_phone(s, 'phone-quiz2', 6.7, 1.55, 3.3, 'Bulletin’s quiz on a phone: write in your own words what you like', 'Screenshot: the quiz')
    rising_phone(s, 'phone-matches', 10.0, 2.25, 3.3, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')

@variant('3K', 'red', 'Take a quiz, get matched, one place, free: a phone')
def v3k(s, p):
    eyebrow(s, p, 'Solution')
    text(s, X0, 1.75, 7.8, 3.6, ['Take a quiz.', 'Get matched.', 'One place. Free.'], 56, p.fg, spc=-1, ls=1.1, wrap=False, nm='Solution')
    rising_phone(s, 'phone-matches', 9.0, 1.6, 3.7, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')


# ---- Slide 4: the target audience: demographic, geographic, psychographic and behavioral -----------------------------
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

@variant('4C', 'red', 'Four words and the quiz on a phone')
def v4c(s, p):
    eyebrow(s, p, 'Audience')
    text(s, X0, 1.6, 7.7, 4.8, ['High schoolers', 'Houston first', 'Curious', 'On their phones'], 52, p.fg, spc=-0.8, ls=1.25, wrap=False, nm='Audience')
    rising_phone(s, 'phone-quiz1', 9.0, 1.7, 3.6, 'Bulletin’s quiz on a phone: grade, ZIP code and school', 'Screenshot: the quiz')

@variant('4D', 'ink', 'The four audience types, by name')
def v4d(s, p):
    rows = (('Demographic', 'High schoolers'), ('Geographic', 'Houston'), ('Psychographic', 'Curious'), ('Behavioral', 'On phones'))
    for i, (lab, val) in enumerate(rows):
        y = 0.95 + i * 1.55
        if i:
            rect(s, X0, y - 0.22, W - 2 * X0, 0.025, fill=p.dim, nm='Divider')
        text(s, X0, y + 0.36, 4.3, 0.5, lab.upper(), 22, p.soft, spc=3, wrap=False, nm=f'Type: {lab}')
        text(s, 5.35, y, 7.2, 1.1, val, 58, p.fg, spc=-0.8, wrap=False, nm=f'Audience: {val}')

@variant('4G', 'paper', 'Four columns: the four audience types, with icons')
def v4g(s, p):
    cols = (('person', 'Demographic', 'Ages 13–18'), ('pin', 'Geographic', 'Houston'), ('lens', 'Psychographic', 'Curious'),
            ('phone', 'Behavioral', 'On phones'))
    gap = 0.25
    colw = (W - 2 * X0 - 3 * gap) / 4
    pt = min(36, min(fit_pt(v, colw - 0.5) for _, _, v in cols))     # keep a clear gap between one column's words and the next column
    for i, (ic, lab, val) in enumerate(cols):
        x = X0 + i * (colw + gap)
        rect(s, x, 2.15, colw, 0.05, fill=p.fg, nm='Rule')
        icon(s, p, ic, x, 2.65)
        text(s, x, 3.9, colw, 0.5, lab, 22, p.soft, bold=False, wrap=False, nm=f'Type: {lab}')
        text(s, x, 4.45, colw, 0.9, val, pt, p.fg, spc=-0.02 * pt, wrap=False, nm=f'Audience: {val}')

@variant('4H', 'red', 'The four audience types, with the quiz that asks for them')
def v4h(s, p):
    rows = (('Demographic', 'High schoolers'), ('Geographic', 'Houston'), ('Psychographic', 'Curious'), ('Behavioral', 'On phones'))
    for i, (lab, val) in enumerate(rows):
        y = 0.85 + i * 1.58
        if i:
            rect(s, X0, y - 0.14, 7.9, 0.03, fill=p.fg, nm='Divider')
        text(s, X0, y, 7.6, 0.4, lab, 22, p.fg, bold=False, wrap=False, nm=f'Type: {lab}')
        text(s, X0, y + 0.42, 7.8, 0.95, val, 54, p.fg, spc=-0.8, wrap=False, nm=f'Audience: {val}')
    rising_phone(s, 'phone-quiz1', 9.35, 1.7, 3.6, 'Bulletin’s quiz on a phone: grade, ZIP code and school', 'Screenshot: the quiz')


# ---- Slide 5: evidence of demand -------------------------------------------------------------------------------
# The owner (2026-12-01, 21:07): "for 5, the numbers out of 19 are NOT IMPRESSIVE, either express it as a percent or find some other way
# of showing people are interested". So the survey now shows as a percent: 63% = 12 of 19 (the plain yeses), 84% = 16 of 19 (yes or maybe:
# the bar shows the maybes apart) and 21% = 4 of 19 (the ones who mentioned service hours). A percent of 19 students is still a small
# group, so where there is room the words keep "of 19 students", and the notes say "12 of 19" for anyone who asks. Versions that were
# only the same number in another layout (5D to 5F) are gone. 5G, 5H, 5I, 5J and 5K are different kinds of proof (survey plus the
# live product, the school's own service hours rule, the live website, every answer on one bar) and 5L and 5M are new percent layouts.
@variant('5A', 'paper', 'One giant number: 63%')
def v5a(s, p):
    eyebrow(s, p, 'Evidence')
    pt, base = big(s, X0, 1.15, 8.6, '63%', p.fg, nm='Number: 63%')
    text(s, X0, base + 0.4, 11.5, 0.9, 'of 19 students say Bulletin could help.', 40, p.fg, bold=False, wrap=False, nm='Evidence')

@variant('5B', 'ink', '63%, and nineteen squares with twelve lit up')
def v5b(s, p):
    pt, base = big(s, X0, 0.8, 7.0, '63%', p.fg, nm='Number: 63%')
    text(s, X0, base + 0.3, 11.5, 0.8, 'of 19 students say Bulletin could help.', 38, p.soft, bold=False, wrap=False, nm='Evidence')
    for i in range(19):
        on = i < 12
        rect(s, X0 + i * 0.6, 5.85, 0.5, 0.5, fill=p.fg if on else None, line=None if on else p.dim, line_w=2.5, radius=0.07, nm=f'Student {i + 1}')

@variant('5C', 'red', '63%, and the live website')
def v5c(s, p):
    eyebrow(s, p, 'Evidence')
    pt, base = big(s, X0, 1.55, 5.4, '63%', p.fg, nm='Number: 63%')
    text(s, X0, base + 0.3, 5.4, 1.6, ['of 19 students say', 'Bulletin could help.'], 32, p.fg, bold=False, ls=1.1, wrap=False, nm='Evidence')
    put(s, 'laptop', 'desktop-home', 6.45, 1.85, 6.5, 'Bulletin on a laptop: a student’s home page with top matches', 'Screenshot: home, on a laptop', screen_w=1200)


@variant('5G', 'ink', 'Three kinds of proof: 63% say Bulletin could help, 157 opportunities ranked, and it is live',
         note='63% is the survey (12 of 19, plain yeses only), 157 is the number of opportunities the live website ranks, and Live is the website itself.')
def v5g(s, p):
    rows = ((('63%'), 'say Bulletin could help'), (LISTINGS, 'opportunities ranked'), ('Live.', 'yourbulletin.tech'))
    y0, rh = 0.6, 2.1
    for i, (n, t) in enumerate(rows):
        y = y0 + i * rh
        if i:
            rect(s, X0, y - 0.05, W - 2 * X0, 0.025, fill=p.dim, nm='Divider')
        text(s, X0, y, 3.9, rh - 0.1, n, 100, p.fg, spc=-3, align='r', anchor='m', wrap=False, nm=f'Evidence: {n}')
        text(s, X0 + 4.3, y, 7.2, rh - 0.1, t, 40, p.soft, bold=False, anchor='m', wrap=False, nm=f'Evidence: {t}')


@variant('5H', 'paper', 'The school’s own service hours rule, and the share of students who mentioned it',
         note='The picture is the banner from this week’s school newsletter. 21% is 4 of the 19 students surveyed, who mentioned service hours when they said how Bulletin could help.')
def v5h(s, p):
    pw = W - 2 * X0
    text(s, X0, 1.1, 11.5, 1.1, 'Service hours are required.', 60, p.fg, spc=-1, wrap=False, nm='Evidence: required')
    h = news_pic(s, 'news-hours', X0, 2.55, pw, 'The school newsletter’s banner: Graduation Service Hours Requirement, 40 hours for the classes of 2027 and 2028, 60 hours for 2029 and 80 hours for 2030', 'Picture: the service hours banner')
    text(s, X0, 2.55 + h + 0.65, 11.5, 0.9, '21% of 19 students mentioned them.', 40, p.fg, bold=False, wrap=False, nm='Evidence: 21%')


@variant('5I', 'red', 'It’s live: a working website that ranks 157 opportunities',
         note='The MVP result: a real website, live now, that ranks the 157 opportunities in the school, community and online lists.')
def v5i(s, p):
    eyebrow(s, p, 'Evidence')
    pt, base = big(s, X0, 1.7, 7.6, 'It’s live.', p.fg, nm='Evidence: it is live')
    text(s, X0, base + 0.4, 7.9, 0.8, f'{LISTINGS} opportunities ranked.', 36, p.fg, bold=False, wrap=False, nm='Evidence: opportunities ranked')
    text(s, X0, base + 1.25, 7.9, 0.7, 'yourbulletin.tech', 32, p.fg, spc=-0.4, wrap=False, nm='Web address')
    rising_phone(s, 'phone-matches', 9.25, 1.6, 3.6, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')


@variant('5J', 'paper', 'Every answer to the survey as one bar, in percent: yes, maybe, no',
         note='The bar is all 19 answers: 12 yes (63%), 4 maybe (21%), 2 no (11%) and 1 blank (5%, the thin box at the end). Say “19 students” out loud.')
def v5j(s, p):
    text(s, X0, 0.95, 11.5, 0.7, 'Could Bulletin help you?', 40, p.soft, bold=False, wrap=False, nm='Survey question')
    bw, gap, y, h = W - 2 * X0, 0.07, 2.35, 1.6
    x = X0
    starts = []
    for k, n in enumerate((12, 4, 2, 1)):
        w = bw * n / 19 - gap
        starts.append(x)
        if k == 0:
            rect(s, x, y, w, h, fill=p.fg, nm='Answer: yes (12 of 19)')
        elif k == 1:
            rect(s, x, y, w, h, fill=None, line=p.fg, line_w=4, nm='Answer: maybe (4 of 19)')
        else:
            rect(s, x, y, w, h, fill=None, line=p.dim, line_w=3, nm='Answer: ' + ('no (2 of 19)' if k == 2 else 'blank (1 of 19)'))
        x += w + gap
    ly = y + h + 0.25                      # the three labels sit on one baseline (the bottom of their boxes)
    text(s, starts[0], ly, 5, 1.0, '63% yes', 60, p.fg, spc=-1, anchor='b', wrap=False, nm='Answer label: 63% yes')
    text(s, starts[1], ly, 2.4, 1.0, '21% maybe', 26, p.fg, anchor='b', wrap=False, nm='Answer label: 21% maybe')
    text(s, starts[2], ly, 1.9, 1.0, '11% no', 26, p.soft, anchor='b', wrap=False, nm='Answer label: 11% no')


@variant('5K', 'ink', 'The service hours rule and the share of students who mentioned it, in big type',
         note='40 hours for the classes of 2027 and 2028, 60 for 2029 and 80 for 2030, from this week’s school newsletter. 21% is 4 of the 19 students surveyed.')
def v5k(s, p):
    pt, base = big(s, X0, 0.85, 9.2, '40–80', p.fg, nm='Evidence: 40 to 80')
    text(s, X0, base + 0.3, 11.5, 0.9, 'service hours to graduate.', 44, p.fg, bold=False, wrap=False, nm='Evidence: service hours')
    rect(s, X0, base + 1.55, 1.2, 0.05, fill=p.fg, nm='Rule')
    text(s, X0, base + 1.8, 11.5, 0.8, '21% of 19 mentioned them.', 36, p.soft, bold=False, wrap=False, nm='Evidence: 21%')


@variant('5L', 'ink', '63% in giant type, with a bar that is 63% full',
         note='The bar is exactly 12 of 19 full: the plain yeses. Say “12 of 19” out loud if asked, and that 4 more said maybe.')
def v5l(s, p):
    pt, base = big(s, X0, 0.55, 6.6, '63%', p.fg, nm='Number: 63%')
    text(s, X0, base + 0.3, 11.5, 0.9, 'of 19 students say Bulletin could help.', 38, p.soft, bold=False, wrap=False, nm='Evidence')
    bw, y, h = W - 2 * X0, 5.6, 0.95
    rect(s, X0, y, bw, h, fill=None, line=p.dim, line_w=3, nm='Bar: all 19 students')
    rect(s, X0, y, bw * 12 / 19, h, fill=p.fg, nm='Bar: 63% said yes')


@variant('5M', 'red', '84% say yes or maybe: a bar with the yeses solid and the maybes outlined',
         note='84% is 16 of 19: 12 said yes (the solid part) and 4 said maybe or “if it…” (the outlined part). The 2 who said no and the 1 who left it blank are the empty end. Say “yes or maybe” out loud, and “19 students”.')
def v5m(s, p):
    pt, base = big(s, X0, 0.55, 6.6, '84%', p.fg, nm='Number: 84%')
    text(s, X0, base + 0.3, 11.5, 0.9, 'of 19 students say yes or maybe.', 38, p.fg, bold=False, wrap=False, nm='Evidence')
    bw, gap, y, h = W - 2 * X0, 0.07, 5.2, 0.95
    w1, w2 = bw * 12 / 19 - gap, bw * 4 / 19 - gap
    rect(s, X0, y, w1, h, fill=p.fg, nm='Bar: yes (12 of 19)')
    rect(s, X0 + w1 + gap, y, w2, h, fill=None, line=p.fg, line_w=4, nm='Bar: maybe (4 of 19)')
    text(s, X0, y + h + 0.2, 3, 0.6, 'yes', 30, p.fg, wrap=False, nm='Bar label: yes')
    text(s, X0 + w1 + gap, y + h + 0.2, 3, 0.6, 'maybe', 30, p.fg, wrap=False, nm='Bar label: maybe')


# ---- Slide 6: what you did to develop the idea: the process, and the roadblocks and fails ----------------------------
@variant('6G', 'ink', 'Four steps on a line, and the three things that got fixed')
def v6g(s, p):
    eyebrow(s, p, 'Process')
    words = ('Form', 'Feedback', 'Fixes', 'Website')
    colw = (W - 2 * X0) / 4
    yc, d = 2.5, 0.66
    rect(s, X0 + colw / 2, yc - 0.015, colw * 3, 0.03, fill=p.fg, nm='Line')      # from the first circle to the last
    for i, t in enumerate(words):
        cx = X0 + colw * (i + 0.5)
        oval(s, cx - d / 2, yc - d / 2, d, d, fill=p.fg, nm=f'Step {i + 1}')      # no digits inside: a digit counts as a word
        text(s, cx - colw / 2, yc + 0.7, colw, 0.9, t, 44, p.fg, align='c', spc=-0.6, wrap=False, nm=f'Step: {t}')
    cx = X0 + colw * 2.5
    rect(s, cx - 0.015, yc + 1.72, 0.03, 0.45, fill=p.dim, nm='Line')
    for j, t in enumerate(('Name', 'Quiz', 'Design')):
        text(s, cx - colw / 2, yc + 2.3 + j * 0.62, colw, 0.6, t, 32, p.soft, bold=False, align='c', wrap=False, nm=f'Fixed: {t}')

@variant('6H', 'red', 'A numbered list with what got fixed, and the finished app')
def v6h(s, p):
    eyebrow(s, p, 'Process')
    # a vertical timeline: a line with a dot for each step (no digits: a digit counts as a word)
    y0 = 1.55
    rect(s, X0 + 0.17, y0 + 0.45, 0.03, 3 * 1.32, fill=p.fg, nm='Line')
    for i, t in enumerate(('Form', 'Feedback', 'Fixes', 'Website')):
        y = y0 + i * 1.32
        oval(s, X0, y + 0.27, 0.36, 0.36, fill=p.fg, nm=f'Step {i + 1}')
        text(s, X0 + 0.85, y, 5.8, 1.0, t, 52, p.fg, spc=-0.8, wrap=False, nm=f'Step: {t}')
        if t == 'Fixes':
            text(s, X0 + 0.85 + measure('Fixes', 52) + 0.45, y + 0.2, 4.0, 0.6, 'Name, Quiz, Design', 28, p.fg, bold=False, wrap=False, nm='Fixed: Name, Quiz, Design')
    rising_phone(s, 'phone-home', 9.35, 1.6, 3.55, 'Bulletin on a phone: a student’s home page with top matches', 'Screenshot: home')

@variant('6I', 'paper', 'The four steps on a line, then three things fixed')
def v6i(s, p):
    words = ('Form', 'Feedback', 'Fixes', 'Website')
    sz, gap = 30, 0.85
    x = X0
    for i, t in enumerate(words):
        text(s, x, 0.9, measure(t, sz) + 0.2, 0.6, t, sz, p.soft, bold=False, wrap=False, nm=f'Step: {t}')
        x += measure(t, sz, False) + gap / 2
        if i < 3:
            chevron(s, x + 0.08, 0.9 + 0.3, 0.34, p.fg)
            x += gap / 2 + 0.1
    for i, t in enumerate(('Name', 'Quiz', 'Design')):
        y = 2.35 + i * 1.5
        rect(s, X0, y - 0.22, W - 2 * X0, 0.025, fill=p.fg, nm='Divider')
        text(s, X0, y, 11.5, 1.2, [[(f'{t}. ', p.fg), ('Fixed.', p.soft)]], 66, p.fg, spc=-1.2, wrap=False, nm=f'Fixed: {t}')

@variant('6J', 'ink', 'The four steps, then what got fixed in one line')
def v6j(s, p):
    eyebrow(s, p, 'Process')
    words = ('Form', 'Feedback', 'Fixes', 'Website')
    sz, gap = 40, 0.9
    x = X0
    for i, t in enumerate(words):
        text(s, x, 1.75, measure(t, sz) + 0.2, 0.8, t, sz, p.soft, bold=False, wrap=False, nm=f'Step: {t}')
        x += measure(t, sz, False) + gap / 2
        if i < 3:
            chevron(s, x + 0.08, 1.75 + 0.36, 0.42, p.fg)
            x += gap / 2 + 0.1
    lines = ['Fixed:', 'name, quiz, design.']
    pt = min(100, min(fit_pt(l, 11.3) for l in lines))
    text(s, X0, 3.35, 11.6, 3.6, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Fixed: name, quiz, design')

# The owner (2026-12-01): "i would like 6k if there is another image of the homepage or something unique about the website, also theres
# maybe some text under some other places like not only in fixes". 6L and 6M are 6K with a word under every step (Google under Form,
# Classmates under Feedback, Live under Website, besides the three fixes) and a real picture of the website: the home page on a laptop
# (6L) or the school search that finds any of 40,497 US schools (6M). Then (21:07): "6 i like the ideas, but fill the slide a littleeee
# more". So the steps are taller and wider, the words bigger, and each step has a small drawn icon at the top (a clipboard for the
# form, a speech bubble for the feedback, a gear for the fixes, a laptop for the website: shapes, not words, so the ten-word limit is
# untouched), and the picture of the website is as big as the empty corner allows.
STEPS = (('Form', ['Google']), ('Feedback', ['Classmates']), ('Fixes', ['Name', 'Quiz', 'Design']), ('Website', ['Live']))
STEPS_K = (('Form', []), ('Feedback', []), ('Fixes', ['Name', 'Quiz', 'Design']), ('Website', []))      # 6K: only Fixes has words under it
STEP_ICONS = ('clipboard', 'bubble', 'gear', 'laptop')


def stairs(s, p, x0, colw, gap, h0, dh, title_pt, sub_pt, steps=STEPS):
    """Four steps, each one higher than the one before, from the bottom edge of the slide, each with an icon at the top, its name
    and a word or two under the name."""
    tp = min(title_pt, min(fit_pt(t, colw - 0.56) for t, _ in steps))     # the longest name (Feedback) has to fit inside its step
    for i, (t, subs) in enumerate(steps):
        h = h0 + i * dh
        x = x0 + i * (colw + gap)
        sp = rect(s, x, H - h, colw, h, fill=p.fg, nm=f'Step {i + 1}: {t}')
        icon(s, p, STEP_ICONS[i], x + 0.26, H - h + 0.32, c=p.bg, bg=p.fg)
        tf = sp.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.TOP
        set_text(tf, [t], tp, p.bg, True, 'l', spc=-0.5)
        tf.margin_left = Inches(0.26)
        tf.margin_top = Inches(1.4)
        for line in subs:
            para = tf.add_paragraph()
            para.alignment = PP_ALIGN.LEFT
            para.space_before = Pt(8)
            r = para.add_run()
            r.text = line
            style_run(r, sub_pt, p.bg, False)


@variant('6K', 'red', 'Four steps, each one higher, with an icon in each and the fixes inside')
def v6k(s, p):
    eyebrow(s, p, 'Process')
    stairs(s, p, X0, 2.75, 0.177, 2.9, 0.95, 40, 28, steps=STEPS_K)


@variant('6L', 'red', 'Four steps with icons and a word under each, and the real home page on a laptop')
def v6l(s, p):
    # no label at the top: the four steps with a word under each use all ten words
    stairs(s, p, X0, 2.75, 0.177, 3.0, 0.85, 40, 28)
    _, pw, ph = device('laptop', 'desktop-home', screen_w=1200)
    hh = 3.3
    put(s, 'laptop', 'desktop-home', 1.3, 0.2, hh * pw / ph, 'Bulletin on a laptop: a student’s home page with top matches', 'Screenshot: home, on a laptop', screen_w=1200)


@variant('6M', 'red', 'A phone with the school search, and four steps with icons and a word under each')
def v6m(s, p):
    # no label at the top: the four steps with a word under each use all ten words. The phone is on the left and the steps rise to the right.
    rising_phone(s, 'phone-search', X0, 1.1, 3.0, 'Bulletin’s quiz on a phone: typing “east high” in the school box lists matching schools from all over the US', 'Screenshot: the school search')
    stairs(s, p, 4.2, 2.1, 0.08, 2.9, 1.0, 30, 22)


# ---- Slide 7: how you reached out, how people get it, how you talk with them; the feedback is positive ---------------
# The owner (2026-12-01): "the numbers arent impressive for slide 7". They asked for it to say that the reviews were positive: from two
# outside people, one who works in IT and one who is an engineer, and from most of the classmates who tried it. So the slide says who
# gave positive reviews and no longer leads with numbers. It says "an IT professional" and "an experienced engineer", not their employers: a company
# cannot review a website (a person at it did), the owner was not sure about naming an employer, and a school pitch should not name
# someone's employer without their say (the two people are not named anywhere in this repository, which is public). "Most classmates"
# is the 8 classmates who tried the prototype (most liked the phone design and the quiz; the top complaint, the length of the quiz, was
# fixed). No quote and no star rating is shown, because none exists in writing: the owner should ask the two reviewers for one real
# sentence each and may then quote it. Then (21:07): "7L, but say experianced angineer": the engineer is now an "experienced engineer"
# on every version, in the owner's own word (they know the person; the notes say to check that the engineer is fine with "experienced").
REVIEW_NOTE = ('Say who the reviewers are in your own words, and only as much as each one is okay with. Ask each of them for one sentence '
               'you can read out, and check that the engineer is fine with “experienced”.')


@variant('7L', 'paper', 'Positive reviews, and from whom: classmates, an IT professional, an experienced engineer', note=REVIEW_NOTE)
def v7l(s, p):
    pt, base = big(s, X0, 0.75, 10.8, 'Positive reviews', p.fg, nm='Positive reviews')
    cols = (('people', 'Most classmates'), ('laptop', 'IT professional'), ('gear', 'Experienced engineer'))
    gap = 0.25
    colw = (W - 2 * X0 - 2 * gap) / 3
    lp = min(28, min(fit_pt(t, colw - 0.1) for _, t in cols))      # all three labels in the same size, as big as the longest one allows
    for i, (ic, t) in enumerate(cols):
        x = X0 + i * (colw + gap)
        rect(s, x, 3.2, colw, 0.05, fill=p.fg, nm='Rule')
        icon(s, p, ic, x, 3.65)
        text(s, x, 4.85, colw, 0.8, t, lp, p.fg, spc=-0.3, wrap=False, nm=f'Reviewer: {t}')
    text(s, X0, 6.3, 7, 0.6, 'yourbulletin.tech', 30, p.soft, bold=False, spc=-0.3, wrap=False, nm='Web address')


@variant('7M', 'ink', 'Positive reviews, then a check mark for each one who gave one', note=REVIEW_NOTE)
def v7m(s, p):
    text(s, X0, 0.75, 11.5, 1.2, 'Positive reviews:', 64, p.fg, spc=-1, wrap=False, nm='Positive reviews')
    labels = ('Most classmates', 'IT professional', 'Experienced engineer')
    pt = min(54, min(fit_pt(t, 10.0) for t in labels))
    for i, t in enumerate(labels):
        y = 2.3 + i * 1.3
        icon(s, p, 'check', X0, y + 0.12)
        text(s, X0 + 1.25, y, 10, 1.05, t, pt, p.fg, spc=-0.8, anchor='m', wrap=False, nm=f'Reviewer: {t}')
    text(s, X0, 6.35, 7, 0.6, 'yourbulletin.tech', 30, p.soft, bold=False, spc=-0.3, wrap=False, nm='Web address')


@variant('7N', 'red', 'Positive reviews, who gave them, and the live site on a phone', note=REVIEW_NOTE)
def v7n(s, p):
    text(s, X0, 1.3, 8.2, 1.2, 'Positive reviews', 60, p.fg, spc=-1, wrap=False, nm='Positive reviews')
    text(s, X0, 2.75, 8.2, 2.4, ['Most classmates', 'IT professional', 'Experienced engineer'], 36, p.fg, bold=False, ls=1.2, wrap=False, nm='Reviewers')
    text(s, X0, 5.35, 8.2, 0.7, 'yourbulletin.tech', 32, p.fg, spc=-0.4, wrap=False, nm='Web address')
    rising_phone(s, 'phone-landing', 9.25, 1.6, 3.6, 'Bulletin’s front page on a phone: Find your thing, take the quiz, free for students', 'Screenshot: the front page')


@variant('7O', 'ink', 'Positive reviews, with the three who gave them as tags', note=REVIEW_NOTE)
def v7o(s, p):
    lines = ['Positive', 'reviews.']
    pt = min(120, min(fit_pt(l, 7.5) for l in lines))
    text(s, X0, 0.8, 11.5, 3.6, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Positive reviews')
    labels = ('Most classmates', 'IT professional', 'Experienced engineer')
    cp = 26
    while cp > 16 and sum(measure(t, cp) + 0.6 for t in labels) + 0.25 * 2 > W - 2 * X0:       # the three tags have to fit in one row
        cp -= 1
    x = X0
    for t in labels:
        x += chip(s, x, 5.1, t, cp, p.fg, h=0.68, pad=0.3) + 0.25
    text(s, X0, 6.35, 7, 0.6, 'yourbulletin.tech', 30, p.soft, bold=False, spc=-0.3, wrap=False, nm='Web address')


# ---- Slide 8: the ask: what you need, why you need it, and what it will accomplish ---------------------------------
# The directions: "The Ask = what you need + why you need it + what it will accomplish". Every version says all three in ten words or
# fewer. The owner (2026-12-01, 21:07): "dude what is reach students. more students join. make into reach more students, help them
# build passions or something like that. add the word nearby schools, and i like 8d if you replace the text with what i said". Their
# whole sentence is 13 words ("Partner with nearby schools, including Village. Reach more students, help them build passions."), and the
# class limit is 10 words a slide, so the slide says "Partner with Village, nearby schools." (what you need: 5 words), "Reach more
# students." (why: 3 words) and "Build passions." (what it will accomplish: 2 words), and the notes say the whole sentence out loud.
# 8K is the same layout with the other choice of what to cut: "Partner with nearby schools." and "Help build passions." (Village is cut,
# "help" stays). The ask is a partnership, not money: nobody pays for Bulletin, so the notes say that.
ASK_NEED = ['Partner with', 'Village,', 'nearby schools.']         # what you need (5 words)
ASK_WHY = 'Reach more students.'                                    # why you need it (3 words)
ASK_RESULT = 'Build passions.'                                      # what it will accomplish (2 words)
ASK_NEED_B = ['Partner with', 'nearby schools.']                    # the other choice (8K): what you need (4 words) ...
ASK_RESULT_B = 'Help build passions.'                               # ... and what it will accomplish (3 words)
OTHER_SCHOOL = 'Bulletin on a phone: a school that has no club list in Bulletin yet, with a button to search Google for its clubs'
VILLAGE_SCHOOL = 'Bulletin on a phone: the clubs at The Village School, with the school newsletter’s flyers on top'


@variant('8A', 'ink', 'The ask in big type, then why and what it will do')
def v8a(s, p):
    text(s, X0, 1.1, 11.5, 3.6, ASK_NEED, 72, p.fg, spc=-1.5, ls=1.0, wrap=False, nm='Ask: what you need')
    text(s, X0, 5.2, 9, 1.4, [ASK_WHY, ASK_RESULT], 34, p.soft, bold=False, ls=1.2, wrap=False, nm='Why and result')


@variant('8D', 'paper', 'The ask, why, what it will do, and a school that has no club list yet',
         note='The picture is what a student at a school without a partner sees today: Bulletin has no club list for it yet. A partnership fills that in.')
def v8d(s, p):
    pt = min(46, min(fit_pt(l, 5.5) for l in ASK_NEED))
    text(s, X0, 1.35, 5.7, 3.6, ASK_NEED, pt, p.fg, spc=-0.02 * pt, ls=1.1, wrap=False, nm='Ask: what you need')
    text(s, X0, 4.7, 5.5, 1.3, [ASK_WHY, ASK_RESULT], 28, p.soft, bold=False, ls=1.2, wrap=False, nm='Why and result')
    rising_phone(s, 'phone-other-school', 8.4, 1.3, 4.2, OTHER_SCHOOL, 'Screenshot: a school with no club list yet')


@variant('8K', 'paper', 'The same as 8D, with “Help build passions.” and without Village',
         note='The picture is what a student at a school without a partner sees today: Bulletin has no club list for it yet. A partnership fills that in. Say “Village” out loud.')
def v8k(s, p):
    pt = min(46, min(fit_pt(l, 5.5) for l in ASK_NEED_B))
    text(s, X0, 1.35, 5.7, 3.0, ASK_NEED_B, pt, p.fg, spc=-0.02 * pt, ls=1.1, wrap=False, nm='Ask: what you need')
    text(s, X0, 3.9, 5.5, 1.3, [ASK_WHY, ASK_RESULT_B], 28, p.soft, bold=False, ls=1.2, wrap=False, nm='Why and result')
    rising_phone(s, 'phone-other-school', 8.4, 1.3, 4.2, OTHER_SCHOOL, 'Screenshot: a school with no club list yet')


@variant('8J', 'paper', 'The ask, and two phones: a school with no club list yet, and The Village School with its list',
         note='Left: a school without a partner (no club list yet). Right: The Village School, with every club and the newsletter’s flyers.')
def v8j(s, p):
    pt = min(44, min(fit_pt(l, 4.4) for l in ASK_NEED))
    text(s, X0, 1.35, 4.9, 3.4, ASK_NEED, pt, p.fg, spc=-0.02 * pt, ls=1.1, wrap=False, nm='Ask: what you need')
    text(s, X0, 4.55, 4.9, 1.3, [ASK_WHY, ASK_RESULT], 26, p.soft, bold=False, ls=1.2, wrap=False, nm='Why and result')
    rising_phone(s, 'phone-other-school', 5.75, 2.3, 3.7, OTHER_SCHOOL, 'Screenshot: a school with no club list yet')
    rising_phone(s, 'phone-school', 9.3, 1.3, 3.7, VILLAGE_SCHOOL, 'Screenshot: The Village School clubs')


@variant('8F', 'red', 'The ask, with why and what it will do as two tags')
def v8f(s, p):
    pt = min(66, min(fit_pt(l, 11.0) for l in ASK_NEED))
    text(s, X0, 1.0, 11.6, 3.7, ASK_NEED, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Ask: what you need')
    x = X0
    for t in (ASK_WHY, ASK_RESULT):
        x += chip(s, x, 5.35, t, 30, p.fg) + 0.3


@variant('8G', 'red', 'The ask, why, what it will do, and the real app')
def v8g(s, p):
    text(s, X0, 1.3, 8.2, 3.3, ASK_NEED, 54, p.fg, spc=-1, ls=1.05, wrap=False, nm='Ask: what you need')
    text(s, X0, 4.85, 8.2, 1.4, [ASK_WHY, ASK_RESULT], 34, p.fg, bold=False, ls=1.2, wrap=False, nm='Why and result')
    rising_phone(s, 'phone-school', 9.25, 1.6, 3.6, VILLAGE_SCHOOL, 'Screenshot: school clubs')


@variant('8H', 'paper', 'What you need, why, and what it will do, with icons and arrows (without Village)')
def v8h(s, p):
    # no label at the top: the three columns use eight words
    cols = (('school', ['Nearby', 'partner', 'schools']), ('people', ['Reach', 'more', 'students']), ('check', ['Build', 'passions']))
    colw, gap = 3.2, 0.97
    for i, (ic, lines) in enumerate(cols):
        x = X0 + i * (colw + gap)
        icon(s, p, ic, x, 2.15)
        text(s, x, 3.45, colw, 2.6, lines, 48, p.fg, spc=-0.8, ls=1.05, wrap=False, nm=f'Ask: {" ".join(lines)}')
        if i < 2:
            # an arrow in the middle of the space between this column's words and the next column, level with the first two lines
            end = x + max(measure(w, 48) for w in lines)
            nxt = X0 + (i + 1) * (colw + gap)
            arrow(s, (end + nxt) / 2 - 0.3, 4.3, 0.6, 0.34, p.fg)


@variant('8I', 'ink', 'Need, why, result: the ask in three labelled lines (without Village)')
def v8i(s, p):
    rows = (('Need', 'Nearby schools'), ('Why', 'Reach more students'), ('Result', 'Build passions'))
    for i, (lab, val) in enumerate(rows):
        y = 1.0 + i * 2.05
        if i:
            rect(s, X0, y - 0.3, W - 2 * X0, 0.025, fill=p.dim, nm='Divider')
        text(s, X0, y + 0.5, 2.6, 0.5, lab.upper(), 22, p.soft, spc=3, wrap=False, nm=f'Label: {lab}')
        pt = min(66, fit_pt(val, 8.8))
        text(s, X0 + 2.6, y, 9.0, 1.4, val, pt, p.fg, spc=-0.02 * pt, wrap=False, nm=f'Ask: {val}')


# ---- the speaker notes (the script lines for each slide; the script document has the same lines) ------------------
NOTES = {}                                  # keyed by slide number as text ('1' to '8')
NOTES_FILE = os.path.join(HERE, 'notes.json')
if os.path.exists(NOTES_FILE):
    NOTES = json.load(open(NOTES_FILE, encoding='utf-8'))


# ----------------------------------------------------------------------------------------------------------------
# what the directions (Swancoat 6.2.1, "Creating your slide deck") ask of each slide: every version has to show these
# things, or the script says which one is missing. Each entry is (what it is, the words that show it: any one of them is
# enough, matched without caring about capital letters). 'LOGO' means the Bulletin logo picture.
# ----------------------------------------------------------------------------------------------------------------
REQUIRE = {
    # slide 1: "Business name, your logo ... attention-grabber/hook ... This should include your WHY"
    1: [('the logo', 'LOGO'), ('a hook', f"{N['school']} clubs|so much to try"), ('your why: convenience', 'convenience'),
        ('your why: community', 'community'), ('your why: future', 'future')],
    # slide 2: "What problem have you identified and how do you know it is an issue ... (customer interviews, surveys)"
    2: [('the problem', 'struggle'), ('how you know: a survey', 'surveyed')],
    # slide 3: "What is your solution? ... how your business idea works and how it meets a customer need ... value to the customer"
    3: [('how it works', 'answer.|quiz|write a little'), ('what it is worth to the customer', 'one place|one list|free')],
    # slide 4: "Target Audience ... demographics ... geographic ... psychographic ... and behavioral"
    4: [('demographic', 'high schoolers|ages 13|demographic'), ('geographic', 'houston'), ('psychographic', 'curious'),
        ('behavioral', 'phone')],
    # slide 5: "Evidence of demand/viability? (result of MVP, ... results of surveys, potential customer feedback, etc)"
    5: [('a result: the survey, the live product or feedback', '63%|84%|21%|live|positive')],
    # slide 6: "What have you done to develop your idea? ... Walk us through your process. Any roadblocks, fails?"
    6: [('the process: the form', 'form'), ('the process: the website', 'website'), ('a roadblock: the name', 'name'),
        ('a roadblock: the quiz', 'quiz'), ('a roadblock: the design', 'design')],
    # slide 7: "How have you reached out to potential customers? How have you made your product ... available ...? How have you
    # communicated with your customers?" (and the owner's wish, 2026-12-01: positive reviews from students, an IT professional and an experienced engineer)
    7: [('who you reached out to: students', 'classmates|students'), ('who reviewed it: an IT professional', 'it professional'),
        ('who reviewed it: an experienced engineer', 'engineer'), ('how people get it', 'yourbulletin.tech'), ('the feedback is positive', 'positive')],
    # slide 8: "The Ask": what you need + why you need it + what it will accomplish (all three are on every version)
    8: [('what you need: schools', 'school'), ('why you need it: reach more students', 'reach more students'),
        ('what it will accomplish: build passions', 'passions')],
}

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
# every version shows what the directions ask for on its slide
missing = []
for b, sl in zip(built, prs.slides):
    txt = ' '.join(' '.join(sp.text_frame.text.split()) for sp in sl.shapes if sp.has_text_frame).lower()   # line breaks count as spaces
    for what, alts in REQUIRE[b['n']]:
        if alts == 'LOGO':
            found = any(sp.name == 'Logo' for sp in sl.shapes)
        else:
            found = any(a in txt for a in alts.split('|'))
        if not found:
            missing.append(f'{b["id"]}: {what}')
print('directions check: every version shows what its slide has to show' if not missing else 'DIRECTIONS CHECK, MISSING: ' + '; '.join(missing))
if missing:
    OK = False
if args.pick:
    slide_numbers = [V[i]['n'] for i in order]
    if slide_numbers != list(range(1, 9)):
        print(f'PROBLEM: the deck has to be exactly eight slides, one for each of slides 1 to 8 in order, but --pick gives slides {slide_numbers}')
        OK = False
    else:
        print('the deck has exactly eight slides, one for each of slides 1 to 8, in the order of the directions')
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
