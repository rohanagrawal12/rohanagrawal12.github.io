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

There are SEVERAL VERSIONS of every slide (a code like 3G; 41 in all) so the owner can choose ("give me more options for every
single slide", and again on 2026-12-01 after the directions fix: "and still give options for every single slide"). A version
that fails its slide's item in the directions was taken out of this file on 2026-12-01 (the old versions are in git history, in
commits ac771c6 and earlier). Round 4 (2026-12-01 20:02) added the real crops of the school newsletter ("im pitching to students
from my school"), slide 7's "positive reviews" and slide 8's ask. Round 5 (2026-12-01 21:07, sent again 2026-12-02 07:04) made every
number on slide 5 a percent of the 19 who answered ("the numbers out of 19 are NOT IMPRESSIVE"), gave slide 6 icons and bigger steps,
put "experienced engineer" on slide 7 and "nearby schools" on slide 8.
Round 6 (2026-12-02 07:32) is a new set of versions for slides 2, 3, 4, 5, 6 and 8 (the earlier versions of those slides are in git
history, commit 3be2c71; slides 1 and 7 did not change). The codes carry on from the old ones, so a code is never used for two
different slides: 2K to 2N, 3G to 3K, 4I to 4L (round 7 took out 4J and added 4M to 4P), 5G to 5N (5G, 5H and 5I are rewritten, and
5J and 5K are gone), 6K to 6N, 8A to 8J:
  - slide 2 says "Opportunities are scattered." and shows the spreadsheet and the school newsletter lying around the slide (pictures
    that are a little crooked, like papers on a desk), with "11 of 16 surveyed students struggle." The newsletter pictures are the
    school's (make_news_crops.py); the spreadsheet picture is drawn from the owner's own club list by make_sheet_picture.py, because
    the school's own "VHS Orgs spreadsheet" is not in the workspace (a real screenshot with the teachers' names and emails hidden can
    replace news-sheet.png);
  - "in slides 2-5, there could be a touch of orange somewhere": slides 2 to 5 have a small touch of orange (ORANGE_PAPER and
    ORANGE_INK below), never on a Pin Red slide and never more than 12% of a slide; the checker fails a slide 2 to 5 version that has
    no touch of orange, and any version that has orange outside slides 2 to 5 or too much. "Make the orange match with the bulletin
    orange" (09:24): the orange is the Bulletin orange, the red-orange of the logo's "your match" tile (Pin Red, D6452F). On an Ink
    or Paper slide that touch is not counted as a third colour. It is one setting to turn off (set both to None), or one version can
    be turned red with --mode;
  - slide 3 puts every full stop in orange, and every version of slide 5 has a real picture of the app (or of the school's service
    hours banner);
  - slide 4 is the target audience in the owner's words: "Middle & high school students building passions in the US." (four lines,
    or four labelled rows in 4L); none of the slide 4 versions looks like slide 6;
  - slide 6 starts with the owner's three values (Convenience, Community, Future), then Form, Feedback, Fixes (Name, Quiz, Design)
    and Website;
  - slide 8 reads "Partner with Village & nearby schools." with "Reach more students." and "Build passions." The "&" is a symbol and
    not a word (the word counter skips a token with no letter or digit), so that is ten words; counted with the symbol it would be
    eleven, and the checker prints "(+1 symbol)" next to such a slide so this is never hidden.
Round 7 (2026-12-02 12:19: "2k, 3h(make it a white background), try 4 again, i would like 4j if the us model didnt look so ai,
replace 5g with the 84 percent stat, 6L but make the thing on computer easy to see, 8d"):
  - slide 3: 3H is now on the light Paper background instead of Ink (the deck's own light background, F3F3F4);
  - slide 4: 4J (the sentence and a map made of one square for each state) is gone; 4M to 4P show the same sentence with a real map of
    the United States (us_map.py draws the outlines of the states, with Texas in the Bulletin orange), in four layouts. The map needs
    the file data/us-10m.json of the vega-datasets project, which is NOT in the repository (see us_map.py; pass its path with --usmap);
  - slide 5: 5G says 84% (16 of the 19 students who answered, yes or maybe) in place of 63% (its note says so);
  - slide 6: 6L has a laptop 40% wider that shows the Home page's top matches zoomed in (the shot desktop-matches), so it can be read.
Each version uses at most two of the three
brand colours (Ink, white, Pin Red): its colour mode is 'paper' (Ink on Paper), 'ink' (white on Ink) or 'red' (white on Pin
Red), and the colour can be swapped on any version (--mode). A version that shows a real picture of the app is marked "real
screens" on the pick sheet (those also work as the plan B when the school's Wi-Fi blocks the site). Nothing is decoration: no
ribbons, bars, cards or tinted boxes. Slide 7 says that the reviews were positive and from whom (most classmates, an IT
professional, an experienced engineer), only in words the owner's own notes support (no percentage, quote or name is invented).

    python3 tools/deck/make_shots.py tools/deck/shots                              # real pictures of the app (Playwright)
    python3 tools/deck/make_news_crops.py --orgs A.png --flyers B.png --hours C.png --out tools/deck/news   # the school newsletter pictures
    python3 -I tools/deck/make_sheet_picture.py --xlsx Opportunity_List_for_Developer.xlsx --out tools/deck/news   # the spreadsheet picture (slide 2)
    python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-all-versions.pptx --news tools/deck/news   # every version, to choose from
    python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-pitch-deck.pptx --news tools/deck/news --usmap us-10m.json --pick 1H,2K,3H,4P,5G,6L,7L,8D --notes tools/deck/notes_final.json   # the final deck
    # (add --mode 7L=ink,6L=paper to change the colour of a version; --shots DIR says where the pictures of the app are; --news DIR
    #  where the newsletter pictures are: they are the school's, so they are never committed)

Then make the PDF pick sheet and look at it:  python3 tools/deck/make_picksheet.py tools/deck/out/Bulletin-all-versions.pptx
(add --draft 1H,2K,... to tag the versions that are in the draft deck; --slides, --skip and --locked leave out what is already chosen). The speaker notes come from notes.json (one entry for
each slide number, "1" to "8"), plus an optional one-line `note=` that a version can add (2K to 2N, 5G to 5N, 7L to 7O, 8D and 8J do).
For the final deck, --notes tools/deck/notes_final.json puts notes written for exactly the picked versions in their place (it refuses a
--pick that is not the one named in the file). WAIVED lists the lines of the directions that the owner asked to leave off a version
(4P has no "Phone-first." line): the check prints them each time instead of hiding them.
Everything on a slide is a plain text box, shape or picture, so every word and colour can be edited in Canva. There are no
charts or grouped objects (Canva turns those into flat pictures or skips them). The phone and laptop frames are part of
their pictures (see mockups.py). The script lines are in the speaker notes (NOTES below) and in the script document.
The script prints the words on every slide, warns when a line of text may not fit, stops if a name from NO_NAMES is
anywhere in the file, checks that no slide uses all three brand colours, and checks that every version shows what the
directions ask for on its slide and that a deck made with --pick has exactly eight slides, one for each of slides 1 to 8.
"""
import argparse, glob, json, math, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import mockups
import us_map

ap = argparse.ArgumentParser()
ap.add_argument('out', help='the .pptx file to write')
ap.add_argument('--shots', default=os.path.join(HERE, 'shots'), help='the folder made by make_shots.py')
ap.add_argument('--news', default=os.path.join(HERE, 'news'), help='the folder made by make_news_crops.py (the school newsletter pictures on slides 2 and 5; not in the repository)')
ap.add_argument('--usmap', default=os.path.join(HERE, 'us-10m.json'), help='the TopoJSON file of the US states for the map on slide 4 (not in the repository: see us_map.py for where to get it)')
ap.add_argument('--pick', default='', help='for example 1B,2A,3C,4A,5A,6B,7A,8A: only these versions, in this order')
ap.add_argument('--mode', default='', help='change the colour of a version, for example 3B=red,6A=ink (paper, ink or red)')
ap.add_argument('--notes', default='', help='the notes of the final deck (notes_final.json: one entry for each of slides 1 to 8, made for exactly the versions of its _picks); they replace the notes of all the versions, and --pick has to be the same versions')
args = ap.parse_args()

IMG = os.path.join(HERE, 'img')
ASSETS = os.path.join(REPO, 'assets')
SHOTS = args.shots
NEWS = args.news
USMAP = args.usmap
OUT = args.out
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'parts')
os.makedirs(TMP, exist_ok=True)
MODE_OVERRIDE = dict((x.split('=')[0].strip().upper(), x.split('=')[1].strip().lower()) for x in args.mode.split(',') if x.strip())

# the brand colours (docs/brand.md), plus white
INK, GRAY, FOG, PAPER, RED, WHITE = '111113', '6B6B72', 'E1E1E4', 'F3F3F4', 'D6452F', 'FFFFFF'
# The owner (2026-12-02): "in slides 2-5, there could be a touch of orange somewhere", and then (09:24) "Make the orange match with the
# bulletin orange". The Bulletin orange is the red-orange of the logo's "your match" tile, which is Pin Red (D6452F): the owner calls that
# colour orange, so the touch on slides 2 to 5 is Pin Red itself. (The first try used a different orange, D9650F on Paper and F28C28 on
# Ink, and it did not match the logo.) It is only a touch (a number, a bar, a few dots), only on slides 2 to 5, and never on a Pin Red
# slide (red on red would vanish). Pin Red on Ink or Paper is about 4:1, which is fine for the big type and the shapes it is used for
# (3:1 is the limit for large type), so it is never used for small words. To take the touch out of the whole deck: set both to None.
ORANGE_PAPER, ORANGE_INK = RED, RED
ORANGE_SLIDES = (2, 3, 4, 5)
FONT = 'Inter'
W, H = 13.333, 7.5  # slide size in inches (16:9)
X0 = 0.9            # left margin
NO_NAMES = ('rohan', 'agrawal')     # the owner asked to keep his name off the deck

WARN = []
BOLD_FILE = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'


class Pal:
    """One colour mode of a slide: the background, the main colour, a quieter colour for small text, the colour of
    "empty" icons and the touch of orange (None when the mode has none). A mode uses only two of the three brand colours
    (grays are neutrals); the orange is a touch on top."""
    def __init__(self, name, bg, fg, soft, dim, accent=None):
        self.name, self.bg, self.fg, self.soft, self.dim, self.accent = name, bg, fg, soft, dim, accent


PAL = {
    'paper': Pal('paper', PAPER, INK, '4F4F56', 'C9C9CE', ORANGE_PAPER),   # Ink on Paper
    'ink': Pal('ink', INK, WHITE, 'C4C4CA', '4A4A50', ORANGE_INK),         # white on Ink
    'red': Pal('red', RED, WHITE, WHITE, None, None),                      # white on Pin Red (empty icons are outlines; no orange)
}


def hot(p):
    """The touch of orange for this colour mode. On Pin Red there is none, so a version that is changed to red (--mode) just loses its
    orange and uses the main colour instead."""
    return p.accent or p.fg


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
LOGO_PAD_R = 0.0134                  # ... and this much on the right (as a share of its width)
LOGO_BASE = 0.92                     # the word "bulletin" sits on a line this far down the picture (as a share of its height)
INTER_ASCENT = 0.96875               # Inter's ascent (as a share of the font size): the first line of a text box starts this far above its baseline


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


def logo(slide, kind, x, y, w, right=False, baseline=None):
    """The full Bulletin logo (four tiles and the word bulletin), `w` inches wide, with its left tile edge at x (or, with right=True, the
    right edge of its last letter at x). Its top is at y; or, when `baseline` is given (inches from the top of the slide), y is not used and
    the logo is placed so that the word bulletin sits on that line, which lines it up with a line of text next to it."""
    alt = 'Bulletin logo: four tiles, one of them ' + ('dark' if kind == 'onred' else 'red') + ', next to the word bulletin'
    h = w * LOGO_RATIO
    left = x - (1 - LOGO_PAD_R) * w if right else x - LOGO_PAD * w
    top = baseline - LOGO_BASE * h if baseline is not None else y
    picture(slide, logo_png(kind), left, top, w=w, h=h, alt=alt, nm='Logo')
    return h


# The four tiles alone, without the word (the logo's mark). The owner (2026-12-02, 19:38), about the logo next to the slogan on the last
# slide: "no like the shapes, not the word bulletin. make it just the shape for the last slide". The mark is assets/bulletin-mark.svg
# (and bulletin-mark-white.svg): the tiles fill 6 to 94 of its 100 by 100 box, so the picture has an empty edge of 6% of its width.
MARK_PAD = 0.06
INTER_CAP = 0.727                    # Inter's capital letters are this tall (as a share of the font size)


def mark_png(kind):
    """kind: 'ink' (for Paper) or 'white' (for Ink)."""
    out = os.path.join(TMP, f'mark-{kind}.png')
    if not os.path.exists(out):
        src = os.path.join(ASSETS, 'bulletin-mark.svg' if kind == 'ink' else 'bulletin-mark-white.svg')
        subprocess.run(['rsvg-convert', '-w', '1200', src, '-o', out], check=True)
    return out


def mark(slide, kind, x, y, h):
    """The four-tile Bulletin mark alone, with its tiles `h` inches tall and the top left corner of the tiles at (x, y)."""
    w = h / (1 - 2 * MARK_PAD)
    alt = 'Bulletin logo mark: four tiles, one of them red'
    picture(slide, mark_png(kind), x - MARK_PAD * w, y - MARK_PAD * w, w=w, h=w, alt=alt, nm='Logo mark')
    return h


# ----------------------------------------------------------------------------------------------------------------
# the slogan: "Find your thing." is big text on the first slide and on the last slide, and nowhere else
# ----------------------------------------------------------------------------------------------------------------
# The owner (2026-12-02, 17:31): "make the slogan 'Find your thing' clearer across the slides". Round 9 did that with a small picture of
# the logo and the slogan in a corner of slides 2 to 8 (a function called tag(); commit cd59b3a has it). At 17:54 the owner said: "no bro
# dont put find your thing at the start of every [slide]. make it so that its on the starting and ending slides, and any other slogan,
# like the one on the last slide, is either gone, or in the case of the last slide, replaced with find your thing." So the slogan is real,
# big text on slide 1 (1H) and on slide 8 (8D, where it replaced "Reach more students. Build passions."), and there is none on slides 2 to 7.
SLOGAN = 'Find your thing.'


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


def news_file(pic):
    """The path of a picture of the school's own material: a crop of the newsletter (make_news_crops.py) or the spreadsheet picture
    (make_sheet_picture.py). They are made when needed and never committed."""
    src = os.path.join(NEWS, pic + '.png')
    if not os.path.exists(src):
        raise SystemExit(f'the picture {src} is missing: run tools/deck/make_news_crops.py (the newsletter pictures) or '
                         f'tools/deck/make_sheet_picture.py (news-sheet.png) first and pass its folder with --news')
    return src


def news_pic(slide, pic, x, y, width, alt, nm):
    """A picture cut out of the school newsletter (make_news_crops.py), in a thin frame. Returns its height in inches."""
    src = news_file(pic)
    out = os.path.join(TMP, f'news-{pic}.png')
    size = mockups.flat(src, out, w=Image.open(src).width)
    h = width * size[1] / size[0]
    picture(slide, out, x, y, w=width, h=h, alt=alt, nm=nm)
    return h


def scatter(slide, pic, cx, cy, width, angle, alt, nm, px=1400):
    """A picture lying a little crooked with a soft shadow, like paper dropped on a desk ("opportunities are scattered"). `pic` is
    the name of a picture in the --news folder, `width` the width of the picture itself in inches (the shadow comes on top of
    that), (cx, cy) where its middle goes and `angle` the turn in degrees (clockwise). Returns how tall the picture itself is."""
    src = news_file(pic)
    out = os.path.join(TMP, 'scatter-%s-%s-%d.png' % (pic, ('%+.1f' % angle).replace('.', '_').replace('+', 'p').replace('-', 'm'), px))
    cw, ch = mockups.paper(src, out, w=px, angle=angle)
    k = width / px                                    # inches for each pixel
    picture(slide, out, cx - cw * k / 2, cy - ch * k / 2, w=cw * k, h=ch * k, alt=alt, nm=nm)
    im = Image.open(src)
    return width * im.height / im.width


def icon_k(slide, p, kind, x, y, k=1.0, **kw):
    """The same icon as icon(), made k times as big about its top left corner (x, y) (the shapes are drawn and then scaled)."""
    n = len(slide.shapes)
    icon(slide, p, kind, x, y, **kw)
    if k != 1.0:
        X, Y = Inches(x), Inches(y)
        for sp in list(slide.shapes)[n:]:
            sp.left, sp.top = int(X + (sp.left - X) * k), int(Y + (sp.top - Y) * k)
            sp.width, sp.height = int(sp.width * k), int(sp.height * k)
            if sp.line.fill.type is not None and sp.line.width:
                sp.line.width = int(sp.line.width * k)


_states = {}
MAP_ANCHORS = {}        # where the middle ('hub') and the southern tip ('tip') of Texas are in the last map picture, in inches from its top left


def us_map_picture(slide, p, x, y, width, alt, nm, fill=None, branches=False):
    """A map of the United States, every state in one quiet colour (`fill`, or the mode's quiet colour) and Texas, where Bulletin started,
    in the Bulletin orange. It is one picture (see us_map.py: the real outlines of the states, because the owner said, on 2026-12-02,
    that the grid of squares it had before "looked so ai"). Returns its height in inches."""
    if not _states:
        _states.update(us_map.load_states(USMAP))
    base = fill or p.dim
    out = os.path.join(TMP, f'us-map-{p.name}-{base}{"-branches" if branches else ""}.png')
    pw, ph = us_map.draw(_states, out, 2400, base, hot(p), branches=branches)
    MAP_ANCHORS.clear()
    MAP_ANCHORS.update({k: (ax * width / pw, ay * width / pw) for k, (ax, ay) in us_map.draw.anchors.items()})
    hh = width * ph / pw
    picture(slide, out, x, y, w=width, h=hh, alt=alt, nm=nm)
    return hh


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
    lives today (a flyer, a spreadsheet, a group chat), a laptop, a gear and a briefcase. `c` and `bg` swap the two colours, for an icon that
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
    elif kind == 'briefcase':
        # a handle on top (an outline), a solid case, and a thin band across the middle with a small square clasp (both cut out in the other colour)
        rect(s, x + 0.27, y, 0.3, 0.2, fill=None, line=c, line_w=4, radius=0.05, nm='Icon: handle')
        rect(s, x, y + 0.14, 0.84, 0.6, fill=c, radius=0.08, nm='Icon: case')
        rect(s, x, y + 0.38, 0.84, 0.05, fill=bg, nm='Icon: band')
        rect(s, x + 0.36, y + 0.33, 0.12, 0.15, fill=bg, nm='Icon: clasp')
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

@variant('1H', 'paper', 'Only the logo and the slogan “Find your thing.”')
def v1h(s, p):
    # The owner (2026-12-02, 18:26): "the first slide should be just logo and slogan". The 98 clubs and "where do you start?" moved to
    # slide 2 (the problem), so this slide has nothing else: the hook, the 98 clubs and the three values are said out loud (see WAIVED,
    # below). The big slogan has a rule over it, the same way it ends slide 8, so the deck starts and ends on it.
    lw = 10.8
    h = logo(s, 'ink', X0, 1.5, lw)
    y = 1.5 + h + 0.8
    rect(s, X0, y, lw, 0.04, fill=p.fg, nm='Rule')
    pt = min(80, fit_pt(SLOGAN, 11.2))
    text(s, X0, y + 0.3, 11.6, 1.4, SLOGAN, pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Slogan')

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
# The owner (2026-12-02, round 6): "say opportunities are scattered for slide 2, and then show images of the spreadsheet and the things
# from the newsletter ... in slides 2-5 there could be a touch of orange somewhere". So every version says "Opportunities are scattered."
# (the problem), shows a picture of the club spreadsheet and pictures from the school newsletter (the Get Involved sentence that
# sends a student to "the VHS Orgs spreadsheet", and two flyers), and keeps the survey line ("11 of 16 surveyed students struggle.") as
# the proof that it is a problem, with the 11 of 16 in orange. The pictures lie a little crooked on the slide, like paper dropped
# on a desk: that is "scattered". The newsletter pictures are real crops of the school's own newsletter (make_news_crops.py: no
# names, emails or QR codes). The spreadsheet picture is drawn by make_sheet_picture.py from the owner's own club list (the
# clubs, categories, meeting times, rooms and how to join: no sponsor names or emails), because there is no screenshot of the school's
# own "VHS Orgs spreadsheet" in the workspace: the notes say so, and a real screenshot can replace it. The survey asked "do you normally
# have a problem finding opportunities to get involved in what you like?": 11 of 16 said yes or sometimes (3 of the 11 said only
# sometimes), so the notes say to say "struggle to find opportunities" out loud.
HEAD2 = 'Opportunities are scattered.'                      # the problem (3 words), the older versions 2L to 2N
# The owner (2026-12-02, 18:26), about slides 1 and 2: "the first slide should be just logo and slogan, but second slide should be
# something like (in the script) there are 98 clubs at our school, and most of them are scattered around. For example, (lists examples
# on slide 2 images). Most students dont even know where do you start ... make slide 2 look like however suits this best, but i want
# all the images there still." So the picked version, 2K, now opens with the 98 clubs and says they are scattered around (the problem),
# keeps all four pictures (two flyers, the newsletter's sentence and the spreadsheet) and the survey line (11 of 16, in orange).
HEAD2K = ['98 clubs,', 'scattered around.']                 # the problem in the owner's words (4 words)
ORGS_NOTE = ('The school newsletter’s Get Involved section: if you haven’t heard from a club you’re interested in, find its contact '
             'information in the VHS Orgs spreadsheet and reach out, or stop by a meeting')
SURVEY_SAYS = 'Say “struggle to find opportunities” out loud: that is what the survey asked.'
SHEET_NOTE = ('The spreadsheet is drawn from your own club list (clubs, categories, meeting times, rooms and how to join), not a screenshot of the '
              'school’s own VHS Orgs sheet. If you can screenshot the real one (hide any teacher names and emails), send it and I will swap it in.')
ALT_SHEET = ('A spreadsheet of school clubs: the club, its category, when it meets, where and how to join. Several clubs say “Not provided” '
             'for where they meet, and most say “Contact sponsor to join”')
ALT_FOCUS = 'A flyer from the school newsletter: The Focus Factory, a Thursday study event with free pizza'
ALT_TECH = 'A flyer from the school newsletter: Tech Drive, donate your old tech for one service hour'
NM_SHEET, NM_ORGS = 'Picture: a spreadsheet of clubs', 'Picture: the school newsletter, Get Involved'
NM_LINE, NM_FOCUS, NM_TECH = 'Picture: a sentence from the school newsletter', 'Picture: a flyer, The Focus Factory', 'Picture: a flyer, Tech Drive'


@variant('2K', 'ink', '98 clubs, scattered around: the pictures lie across the right, and 11 of 16 is in orange',
         note=SHEET_NOTE + ' ' + SURVEY_SAYS)
def v2k(s, p):
    pt = min(72, min(fit_pt(l, 7.0) for l in HEAD2K))
    text(s, X0, 0.6, 7.2, 2.6, HEAD2K, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Problem: 98 clubs, scattered around')
    pt2, base = big(s, X0, 3.7, 5.2, '11 of 16', hot(p), nm='Number: 11 of 16')
    text(s, X0, base + 0.3, 6.4, 0.8, 'surveyed students struggle.', 30, p.soft, bold=False, wrap=False, nm='Survey')
    scatter(s, 'news-focus', 9.15, 1.75, 1.8, 5, ALT_FOCUS, NM_FOCUS, px=700)
    scatter(s, 'news-tech', 11.45, 2.0, 1.7, -4, ALT_TECH, NM_TECH, px=700)
    scatter(s, 'news-sheet', 10.2, 4.4, 4.6, -2, ALT_SHEET, NM_SHEET)
    scatter(s, 'news-orgs-line', 10.35, 6.45, 4.4, 2, ORGS_NOTE, NM_LINE)


@variant('2L', 'paper', 'Opportunities are scattered: the spreadsheet, the newsletter and two flyers across the slide, and 11 of 16 in orange under them',
         note=SHEET_NOTE + ' ' + SURVEY_SAYS)
def v2l(s, p):
    pt = min(62, fit_pt(HEAD2, 11.6))
    text(s, X0, 0.45, 11.8, 1.1, HEAD2, pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Problem: opportunities are scattered')
    scatter(s, 'news-sheet', 3.7, 3.85, 5.3, -2, ALT_SHEET, NM_SHEET)
    scatter(s, 'news-orgs', 8.15, 3.55, 3.9, 2.5, ORGS_NOTE, NM_ORGS)
    scatter(s, 'news-focus', 11.2, 2.85, 1.8, -3, ALT_FOCUS, NM_FOCUS, px=700)
    scatter(s, 'news-tech', 11.45, 5.0, 1.7, 4, ALT_TECH, NM_TECH, px=700)
    text(s, X0, 6.3, 11.8, 0.8, [[('11 of 16 ', hot(p)), ('surveyed students struggle.', p.fg)]], 40, p.fg, spc=-0.5, wrap=False, nm='Survey: 11 of 16')


@variant('2M', 'ink', 'Opportunities are scattered: the spreadsheet big, with the newsletter pieces around it',
         note=SHEET_NOTE + ' ' + SURVEY_SAYS)
def v2m(s, p):
    pt = min(56, fit_pt(HEAD2, 11.6))
    text(s, X0, 0.5, 11.8, 1.0, HEAD2, pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Problem: opportunities are scattered')
    scatter(s, 'news-sheet', 4.6, 3.75, 7.0, -1.5, ALT_SHEET, NM_SHEET, px=1600)
    scatter(s, 'news-orgs-line', 10.35, 2.3, 4.2, 2.5, ORGS_NOTE, NM_LINE)
    scatter(s, 'news-focus', 9.55, 4.65, 1.9, 4, ALT_FOCUS, NM_FOCUS, px=700)
    scatter(s, 'news-tech', 11.75, 4.4, 1.7, -3, ALT_TECH, NM_TECH, px=700)
    text(s, X0, 6.5, 11.8, 0.7, [[('11 of 16 ', hot(p)), ('surveyed students struggle.', p.fg)]], 34, p.fg, spc=-0.4, wrap=False, nm='Survey: 11 of 16')


@variant('2N', 'paper', 'Opportunities are scattered: 16 students with 11 in orange, and the pictures',
         note=SHEET_NOTE + ' The orange students are the 11 who struggle. ' + SURVEY_SAYS)
def v2n(s, p):
    lines = ['Opportunities', 'are scattered.']
    pt = min(64, min(fit_pt(l, 6.4) for l in lines))
    text(s, X0, 0.6, 6.8, 2.5, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Problem: opportunities are scattered')
    # sixteen students: the eleven who struggle are orange, the other five are quiet
    for i in range(16):
        cx = X0 + 0.3 + (i % 8) * 0.78
        top = 3.4 + (i // 8) * 1.15
        person(s, cx, top, hot(p) if i < 11 else p.dim, 1.0, nm=f'Student {i + 1}')
    text(s, X0, 5.85, 6.8, 1.2, [[('11 of 16', hot(p)), (' surveyed', p.fg)], 'students struggle.'], 32, p.fg, bold=False, ls=1.1, wrap=False, nm='Survey: 11 of 16')
    scatter(s, 'news-sheet', 10.15, 2.65, 4.8, -2, ALT_SHEET, NM_SHEET)
    scatter(s, 'news-orgs-line', 10.2, 4.7, 4.2, 2, ORGS_NOTE, NM_LINE)
    scatter(s, 'news-focus', 9.2, 6.1, 1.2, -4, ALT_FOCUS, NM_FOCUS, px=600)
    scatter(s, 'news-tech', 11.1, 6.15, 1.2, 4, ALT_TECH, NM_TECH, px=600)


# ---- Slide 3: the solution: how it works, how it meets the need, and what it is worth to the customer -----------------
# Round 6 (2026-12-02): "in slides 2-5, there could be a touch of orange somewhere". On slide 3 the touch is small: every full stop after
# a big word is orange ("Answer." "Match." "Save."), and the two versions that were on Pin Red (3G and 3K) are on Ink and Paper now,
# because orange does not go on red.
def dots(p, t):
    """A line of text with every full stop in orange (the touch of orange on slide 3): a list of (text, colour) pieces."""
    out, cur = [], ''
    for ch in t:
        if ch == '.':
            if cur:
                out.append((cur, p.fg))
            out.append(('.', hot(p)))
            cur = ''
        else:
            cur += ch
    if cur:
        out.append((cur, p.fg))
    return out


@variant('3G', 'ink', 'Answer, match, join, and why it is worth it: a laptop with the real app')
def v3g(s, p):
    eyebrow(s, p, 'Solution')
    text(s, X0, 1.55, 4.6, 3.3, [dots(p, 'Answer.'), dots(p, 'Match.'), dots(p, 'Join.')], 60, p.fg, spc=-1, ls=1.0, wrap=False, nm='How it works')
    text(s, X0, 4.85, 4.5, 1.7, ['One place.', 'Personalized.', 'Free.'], 30, p.soft, bold=False, ls=1.12, wrap=False, nm='Value')
    put(s, 'laptop', 'desktop-community', 5.2, 1.75, 7.75, 'Bulletin on a laptop: Houston opportunities, each with a match level out of 10 and why it matched', 'Screenshot: community, on a laptop', screen_w=1200)

@variant('3H', 'paper', 'Answer, match, save: three real screens, with what each gives you, on a white background (your pick, now light)')
def v3h(s, p):
    steps = (('Answer.', 'Your words', 'phone-quiz2', 'Bulletin’s quiz on a phone: write in your own words what you like'),
             ('Match.', '1–10', 'phone-matches', 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched'),
             ('Save.', 'One place', 'phone-activity', 'Bulletin on a phone: My Activities, with saved opportunities'))
    pw = 3.75
    for i, (word, cap, shot, alt) in enumerate(steps):
        x = 0.62 + i * 4.1
        text(s, x + 0.39, 0.65, 3.4, 0.9, [dots(p, word)], 50, p.fg, spc=-0.8, wrap=False, nm=f'Step: {word}')
        text(s, x + 0.39, 1.48, 3.4, 0.5, cap, 26, p.soft, bold=False, wrap=False, nm=f'Detail: {cap}')
        rising_phone(s, shot, x, 2.2, pw, alt, f'Screenshot: {word}')

@variant('3I', 'paper', 'Flyers, spreadsheets and chats become one quiz and one list')
def v3i(s, p):
    eyebrow(s, p, 'Solution')
    old = text(s, X0, 2.25, 6.0, 3.8, ['Flyers', 'Spreadsheets', 'Group chats'], 54, p.soft, ls=1.12, wrap=False, nm='Before')
    strike(old)
    arrow(s, 6.55, 3.8, 1.3, 0.8, p.fg)
    pt = min(62, fit_pt('One quiz.', 4.5))
    text(s, 8.35, 2.7, 4.7, 2.4, [dots(p, 'One quiz.'), dots(p, 'One list.')], pt, p.fg, spc=-0.02 * pt, ls=1.05, wrap=False, nm='After')

@variant('3J', 'paper', 'Write a little, get matched; one place, free: two real screens')
def v3j(s, p):
    eyebrow(s, p, 'Solution')
    lines = ['Write a little.', 'Get matched.']
    pt = min(62, min(fit_pt(l, 6.2) for l in lines))
    text(s, X0, 1.95, 6.0, 2.5, [dots(p, l) for l in lines], pt, p.fg, spc=-0.02 * pt, ls=1.05, wrap=False, nm='How it works')
    text(s, X0, 4.55, 5.8, 0.7, 'One place. Free.', 34, p.soft, bold=False, wrap=False, nm='Value')
    rising_phone(s, 'phone-quiz2', 6.7, 1.55, 3.3, 'Bulletin’s quiz on a phone: write in your own words what you like', 'Screenshot: the quiz')
    rising_phone(s, 'phone-matches', 10.0, 2.25, 3.3, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')

@variant('3K', 'paper', 'Take a quiz, get matched, one place, free: a phone')
def v3k(s, p):
    eyebrow(s, p, 'Solution')
    text(s, X0, 1.75, 7.8, 3.6, [dots(p, 'Take a quiz.'), dots(p, 'Get matched.'), dots(p, 'One place. Free.')], 56, p.fg, spc=-1, ls=1.1, wrap=False, nm='Solution')
    rising_phone(s, 'phone-matches', 9.0, 1.6, 3.7, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')


# ---- Slide 4: the target audience: demographic, geographic, psychographic and behavioral -----------------------------
# The owner (2026-12-02, round 6): "i dont like slide 4 the words on it, like make it so the target audience is middle to high school
# students, people who wanna build on their passions, and who are in the US. slide 4 and 6 look too similar." So the audience is
# those three things in the owner's own words (demographic: middle & high school students; psychographic: building passions; geographic:
# in the US), the old words (Ages 13-18, Houston, Curious, On phones) are gone, and slide 4 no longer has four icon columns, which made it
# look like slide 6's steps. It is big type (and a map, or a phone) instead. The class directions list four types, so one short
# behavioral word is kept in small type ("Phone-first.": the app is made for phones), which keeps the slide at ten words; delete it if
# you would rather not have it. The ampersand is a symbol and not a word, so it is not counted. (On 2026-12-02 at 13:23 the owner did
# take it off the picked version, 4P: see WAIVED, below.)
# Round 7 (2026-12-02, 12:19): "try 4 again, i would like 4j if the us model didnt look so ai". 4J (the sentence and a map of the United
# States made of one square for each state) is gone, and 4M to 4P have a real map of the United States instead (us_map.py draws the
# outlines of the states from the Census Bureau's boundary files): every state one quiet colour and Texas, where Bulletin started,
# in the Bulletin orange. 4I, 4K and 4L are kept, so a code from an older sheet still works.
AUDIENCE = ['Middle & high', 'school students', 'building passions', 'in the US.']       # the owner's three, as one sentence
ALT_MAP = 'A map of the United States, with Texas in orange: where Bulletin started'
ALT_BRANCHES = 'A map of the United States with Texas in orange and thin lines branching out of Texas to cities all over the country'


def audience_lines(p):
    """The audience as four lines of one sentence, with the US in orange."""
    return AUDIENCE[:3] + [[('in the ', p.fg), ('US', hot(p)), ('.', p.fg)]]


def audience_two_lines(p):
    """The same sentence as two long lines, with the US in orange."""
    return ['Middle & high school students', [('building passions in the ', p.fg), ('US', hot(p)), ('.', p.fg)]]


@variant('4I', 'paper', 'One sentence in big type: middle & high school students building passions in the US, then “Phone-first.”')
def v4i(s, p):
    pt = min(80, min(fit_pt(l, 11.2) for l in AUDIENCE))
    text(s, X0, 0.65, 11.7, 5.2, audience_lines(p), pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Audience')
    text(s, X0, 6.35, 6.0, 0.6, 'Phone-first.', 30, p.soft, bold=False, wrap=False, nm='Behavioral: phone-first')


@variant('4K', 'paper', 'The same sentence, and the school search on a phone that finds schools all over the US')
def v4k(s, p):
    pt = min(58, min(fit_pt(l, 7.5) for l in AUDIENCE))
    text(s, X0, 0.85, 8.0, 4.8, audience_lines(p), pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Audience')
    text(s, X0, 6.15, 6.0, 0.6, 'Phone-first.', 30, p.soft, bold=False, wrap=False, nm='Behavioral: phone-first')
    rising_phone(s, 'phone-search', 8.85, 1.0, 4.3, 'Bulletin’s quiz on a phone: typing “east high” in the school box lists matching schools from all over the US', 'Screenshot: the school search')


@variant('4L', 'ink', 'The four types named, each with its answer (grades 6–12, US, building passions, phone-first)')
def v4l(s, p):
    rows = (('Demographic', 'Grades 6–12'), ('Geographic', 'US'), ('Psychographic', 'Building passions'), ('Behavioral', 'Phone-first'))
    for i, (lab, val) in enumerate(rows):
        y = 0.8 + i * 1.6
        rect(s, X0, y - 0.2, W - 2 * X0, 0.04, fill=hot(p), nm='Rule')
        text(s, X0, y + 0.42, 4.3, 0.5, lab.upper(), 22, p.soft, spc=3, wrap=False, nm=f'Type: {lab}')
        text(s, 5.35, y, 7.4, 1.2, val, 60, p.fg, spc=-0.9, wrap=False, nm=f'Audience: {val}')


@variant('4M', 'ink', 'The same sentence, and a real map of the United States with Texas in orange')
def v4m(s, p):
    pt = min(54, min(fit_pt(l, 6.0) for l in AUDIENCE))
    text(s, X0, 0.85, 6.3, 4.6, audience_lines(p), pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Audience')
    text(s, X0, 6.15, 6.0, 0.6, 'Phone-first.', 30, p.soft, bold=False, wrap=False, nm='Behavioral: phone-first')
    us_map_picture(s, p, 7.2, 1.95, 5.75, ALT_MAP, 'Picture: the United States, Texas in orange')


@variant('4N', 'paper', 'The sentence in two long lines on top, and a real map of the United States below with Texas in orange')
def v4n(s, p):
    pt = min(58, min(fit_pt('Middle & high school students', 11.6), fit_pt('building passions in the US.', 11.6)))
    text(s, X0, 0.55, 11.8, 2.2, audience_two_lines(p), pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Audience')
    text(s, X0, 6.35, 6.0, 0.6, 'Phone-first.', 30, p.soft, bold=False, wrap=False, nm='Behavioral: phone-first')
    us_map_picture(s, p, 6.05, 2.85, 6.9, ALT_MAP, 'Picture: the United States, Texas in orange')


@variant('4O', 'ink', 'A big, dark map of the United States behind the sentence, with Texas in orange')
def v4o(s, p):
    h = 7.1
    w = h * 1.595                                    # the map is 1.595 times as wide as it is tall
    us_map_picture(s, p, (W - w) / 2, 0.2, w, ALT_MAP, 'Picture: the United States, Texas in orange', fill='2B2B30')
    pt = min(66, min(fit_pt(l, 7.6) for l in AUDIENCE))
    text(s, X0, 0.8, 8.2, 4.4, audience_lines(p), pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Audience')
    text(s, W - X0 - 4.5, 6.55, 4.5, 0.6, 'Phone-first.', 30, p.soft, bold=False, align='r', wrap=False, nm='Behavioral: phone-first')


@variant('4P', 'paper', 'A real map of the United States on the left with lines branching out of Texas (in orange), and the sentence on the right (no “Phone-first.” line)')
def v4p(s, p):
    # Round 7 (2026-12-02, 13:23): "remove phone first from slide 4, 4p". So this is the picked version of slide 4 and it has no
    # "Phone-first." line: the sentence sits in the middle of the slide's height, level with the middle of the map, and the speaker says
    # the behavioral type out loud (see WAIVED, below: the directions check knows about this).
    # Round 9 (2026-12-02, 17:31): "make slide 4 clearer that its branching out of texas". Thin orange lines now run out of Texas to cities
    # all over the country (see us_map.py), and the word Texas sits just under the state. That is the tenth word of the slide (the
    # ampersand is a symbol and not a word).
    h = us_map_picture(s, p, 0.55, 1.7, 6.5, ALT_BRANCHES, 'Picture: the United States, branching out of Texas', branches=True)
    tx, ty = MAP_ANCHORS['tip']
    text(s, 0.55 + tx - 0.35, 1.7 + ty + 0.02, 1.8, 0.55, 'Texas', 30, hot(p), spc=-0.4, wrap=False, nm='Label: Texas')
    pt = min(50, min(fit_pt(l, 5.2) for l in AUDIENCE))
    text(s, 7.55, 1.7, 5.4, h, audience_lines(p), pt, p.fg, spc=-0.02 * pt, ls=1.0, anchor='m', wrap=False, nm='Audience')


# ---- Slide 5: evidence of demand -------------------------------------------------------------------------------
# Round 5 (2026-12-01, 21:07): "the numbers out of 19 are NOT IMPRESSIVE, either express it as a percent or find some other way": 63% = 12 of
# 19 (the plain yeses), 84% = 16 of 19 (yes or maybe), 21% = 4 of 19 (the ones who mentioned service hours); the words keep "of 19 students"
# where there is room, and the notes say "12 of 19" for anyone who asks. Round 6 (2026-12-02): "on slide 5, add some image" and "a touch of
# orange": every version now has a real picture (the live website on a phone or a laptop, or the newsletter's service hours banner), and the
# orange is the "yes" part of the data (the filled part of a bar, or the 63%). 5A to 5C, 5J and 5K are gone (no picture, or the same idea
# as another version); 5G is back with a phone, because it shows three different kinds of proof at once.
@variant('5G', 'ink', 'Three kinds of proof: 84% say Bulletin could help, 157 opportunities ranked, and it is live, with the real app',
         note='84% is the survey: 16 of the 19 students who answered said yes or maybe (12 yes and 4 maybe; 2 said no and 1 left it blank). Say “of the 19 students I asked”. 157 is the number of opportunities the live website ranks, and Live is the website itself.')
def v5g(s, p):
    rows = (('84%', 'say Bulletin could help', hot(p)), (LISTINGS, 'opportunities ranked', p.fg), ('Live.', 'yourbulletin.tech', p.fg))
    y0, rh = 0.6, 2.1
    for i, (n, t, col) in enumerate(rows):
        y = y0 + i * rh
        if i:
            rect(s, X0, y - 0.05, 8.2, 0.025, fill=p.dim, nm='Divider')
        text(s, X0, y, 2.9, rh - 0.1, n, 84, col, spc=-2.5, align='r', anchor='m', wrap=False, nm=f'Evidence: {n}')
        text(s, X0 + 3.25, y, 5.0, rh - 0.1, t, 30, p.soft, bold=False, anchor='m', wrap=False, nm=f'Evidence: {t}')
    rising_phone(s, 'phone-matches', 9.35, 1.3, 3.5, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')


@variant('5H', 'paper', 'The school’s own service hours rule, and the share of students who mentioned it',
         note='The picture is the banner from this week’s school newsletter. 21% is 4 of the 19 students surveyed, who mentioned service hours when they said how Bulletin could help.')
def v5h(s, p):
    pw = W - 2 * X0
    text(s, X0, 1.1, 11.5, 1.1, 'Service hours are required.', 60, p.fg, spc=-1, wrap=False, nm='Evidence: required')
    h = news_pic(s, 'news-hours', X0, 2.55, pw, 'The school newsletter’s banner: Graduation Service Hours Requirement, 40 hours for the classes of 2027 and 2028, 60 hours for 2029 and 80 hours for 2030', 'Picture: the service hours banner')
    text(s, X0, 2.55 + h + 0.65, 11.5, 0.9, [[('21%', hot(p)), (' of 19 students mentioned them.', p.fg)]], 40, p.fg, bold=False, wrap=False, nm='Evidence: 21%')


@variant('5I', 'paper', 'It’s live: a working website that ranks 157 opportunities, with the real app',
         note='The MVP result: a real website, live now, that ranks the 157 opportunities in the school, community and online lists.')
def v5i(s, p):
    eyebrow(s, p, 'Evidence')
    pt, base = big(s, X0, 1.7, 7.6, 'It’s live.', p.fg, nm='Evidence: it is live')
    text(s, X0, base + 0.4, 7.9, 0.8, f'{LISTINGS} opportunities ranked.', 36, p.fg, bold=False, wrap=False, nm='Evidence: opportunities ranked')
    text(s, X0, base + 1.25, 7.9, 0.7, 'yourbulletin.tech', 32, hot(p), spc=-0.4, wrap=False, nm='Web address')
    rising_phone(s, 'phone-matches', 9.25, 1.6, 3.6, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')


@variant('5L', 'ink', '63% in giant type, a bar that is 63% full in orange, and the real app on a phone',
         note='The bar is exactly 12 of 19 full: the plain yeses. Say “12 of 19” out loud if asked, and that 4 more said maybe.')
def v5l(s, p):
    pt, base = big(s, X0, 0.55, 6.6, '63%', p.fg, nm='Number: 63%')
    text(s, X0, base + 0.3, 7.8, 1.5, ['of 19 students say', 'Bulletin could help.'], 36, p.soft, bold=False, ls=1.1, wrap=False, nm='Evidence')
    bw, y, h = 7.9, 5.45, 0.95
    rect(s, X0, y, bw, h, fill=None, line=p.dim, line_w=3, nm='Bar: all 19 students')
    rect(s, X0, y, bw * 12 / 19, h, fill=hot(p), nm='Bar: 63% said yes')
    rising_phone(s, 'phone-matches', 9.5, 1.4, 3.4, 'Bulletin on a phone: top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches')


@variant('5M', 'paper', '84% say yes or maybe: a bar with the yeses in orange and the maybes outlined, and the real app on a phone',
         note='84% is 16 of 19: 12 said yes (the orange part) and 4 said maybe or “if it…” (the outlined part). The 2 who said no and the 1 who left it blank are the empty end. Say “yes or maybe” out loud, and “19 students”.')
def v5m(s, p):
    pt, base = big(s, X0, 0.55, 6.2, '84%', p.fg, nm='Number: 84%')
    text(s, X0, base + 0.3, 7.8, 1.5, ['of 19 students say', 'yes or maybe.'], 36, p.fg, bold=False, ls=1.1, wrap=False, nm='Evidence')
    bw, gap, y, h = 7.9, 0.07, 4.9, 0.95
    w1, w2 = bw * 12 / 19 - gap, bw * 4 / 19 - gap
    rect(s, X0, y, w1, h, fill=hot(p), nm='Bar: yes (12 of 19)')
    rect(s, X0 + w1 + gap, y, w2, h, fill=None, line=p.fg, line_w=4, nm='Bar: maybe (4 of 19)')
    text(s, X0, y + h + 0.2, 3, 0.6, 'yes', 30, p.fg, wrap=False, nm='Bar label: yes')
    text(s, X0 + w1 + gap, y + h + 0.2, 3, 0.6, 'maybe', 30, p.fg, wrap=False, nm='Bar label: maybe')
    rising_phone(s, 'phone-home', 9.5, 1.4, 3.4, 'Bulletin on a phone: a student’s home page with top matches', 'Screenshot: home')


@variant('5N', 'ink', '63% and the live website on a laptop, with a small orange bar under the number',
         note='The bar is exactly 12 of 19 full: the plain yeses. Say “12 of 19” out loud if asked, and that 4 more said maybe.')
def v5n(s, p):
    pt, base = big(s, X0, 1.2, 4.9, '63%', p.fg, nm='Number: 63%')
    bw, y, h = 4.9, base + 0.3, 0.42
    rect(s, X0, y, bw, h, fill=None, line=p.dim, line_w=3, nm='Bar: all 19 students')
    rect(s, X0, y, bw * 12 / 19, h, fill=hot(p), nm='Bar: 63% said yes')
    text(s, X0, y + h + 0.35, 5.0, 1.6, ['of 19 students say', 'Bulletin could help.'], 30, p.soft, bold=False, ls=1.1, wrap=False, nm='Evidence')
    put(s, 'laptop', 'desktop-school', 6.2, 1.55, 6.9, 'Bulletin on a laptop: the clubs at The Village School, each with a match level out of 10', 'Screenshot: school clubs, on a laptop', screen_w=1200)


# ---- Slide 6: what you did to develop the idea: the process, and the roadblocks and fails ----------------------------
# The owner (2026-12-02, round 6): "make the stuff on slide 6 start with my values, the 3, then a form, then feedback, fixes, website if possible,
# but i would like to see my values on it" and "slide 4 and 6 look too similar". So the process now starts with the three values
# (Convenience, Community, Future, with the same three icons as slide 1's 1H) and then the four steps: Form, Feedback, Fixes (Name, Quiz,
# Design: the three roadblocks the directions ask for) and Website. That is 10 words, so the words under the steps that earlier rounds
# had (Google, Classmates, Live) had to go; the notes say them out loud. The icons stay (shapes, not words). Slide 4 is big type now,
# so the staircase is only on slide 6 (the owner liked 6K to 6M's idea: "i like the ideas").
# Then (2026-12-02, 14:01), after opening the deck in another program: "detach the middle 2 boxes" and "the form is vertical". So the
# steps are plain blocks with each name in its own text box on top (see stairs()), and the gap between the blocks is 0.2 inch.
STEPS = (('Form', []), ('Feedback', []), ('Fixes', ['Name', 'Quiz', 'Design']), ('Website', []))
STEP_ICONS = ('clipboard', 'bubble', 'gear', 'laptop')
VALUE_ICONS = ('phone', 'person', 'lens')           # the three icons slide 1's 1H gives Convenience, Community and Future


def stairs(s, p, x0, vw, colw, gap, h0, dh, title_pt, sub_pt, val_pt):
    """Five blocks climbing from the bottom edge of the slide. The first one is only an outline and holds the three values; the other
    four are filled and are the steps: each has an icon, its name, and (for Fixes) the three roadblocks under the name.
    The filled blocks hold no text themselves: each name is its own text box on top of its block. When the deck was opened in another
    program, a name inside its block was squeezed into stacked letters ("F", "or", "m") and the blocks grew into each other (the owner,
    2026-12-02, 14:01: "detach the middle 2 boxes", "the form is vertical"). The gap between the blocks is wide enough to stay visible."""
    # the values block
    rect(s, x0, H - h0, vw, h0, fill=None, line=p.fg, line_w=3, nm='Values')
    vp = min(val_pt, min(fit_pt(v, vw - 1.25) for v in VALUES))                  # the longest value (Convenience) keeps a gap before the edge of its box
    for j, (ic, v) in enumerate(zip(VALUE_ICONS, VALUES)):
        yy = H - h0 + 0.4 + j * 0.8
        icon_k(s, p, ic, x0 + 0.24, yy, 0.55)
        text(s, x0 + 0.84, yy + 0.03, vw - 0.9, 0.6, v, vp, p.fg, spc=-0.3, wrap=False, nm=f'Why: {v}')
    # the four names in one size, a little smaller than the block allows, so a wider font in another program still fits inside it
    tp = min(title_pt, min(fit_pt(t, colw - 0.55) for t, _ in STEPS))
    sp_ = min(sub_pt, tp - 2)                                                    # the three roadblocks are a little smaller than the names
    for i, (t, subs) in enumerate(STEPS):
        h = h0 + (i + 1) * dh
        x = x0 + vw + gap + i * (colw + gap)
        rect(s, x, H - h, colw, h, fill=p.fg, nm=f'Step {i + 1}: {t}')
        icon_k(s, p, STEP_ICONS[i], x + 0.22, H - h + 0.32, 1.0, c=p.bg, bg=p.fg)
        ty = H - h + 1.4                                                         # where the name starts, under the icon
        text(s, x + 0.22, ty, colw - 0.3, tp / 72 * 1.3, t, tp, p.bg, spc=-0.5, wrap=False, nm=f'Step: {t}')
        if subs:
            text(s, x + 0.22, ty + tp / 72 * 1.3 + 0.08, colw - 0.3, len(subs) * sp_ / 72 * 1.5, subs, sp_, p.bg, bold=False, ls=1.15, wrap=False,
                 nm=f'Fixed: {", ".join(subs)}')


@variant('6K', 'red', 'Your three values first, then four steps that climb, with an icon in each and the fixes inside')
def v6k(s, p):
    stairs(s, p, 0.4, 3.4, 2.08, 0.2, 3.2, 0.85, 40, 28, 30)


@variant('6L', 'red', 'The same, with the real top matches on a much bigger laptop above the first steps (zoomed in, so you can read them)')
def v6l(s, p):
    # The owner (round 7, 2026-12-02): "6L but make the thing on computer easy to see". The laptop is about 40% wider than before, the
    # picture on its screen is the Home page's "Your top matches" in a smaller window (desktop-matches: 1000 by 625), so the names and
    # the match levels are about twice as big as they were, and the steps are lower so the laptop has the room.
    stairs(s, p, 0.4, 3.4, 2.08, 0.2, 2.9, 0.6, 40, 28, 30)
    put(s, 'laptop', 'desktop-matches', 0.0, 0.08, 6.2, 'Bulletin on a laptop: a student’s top matches, each with a match level out of 10 and why it matched', 'Screenshot: top matches, on a laptop', screen_w=1200)


@variant('6M', 'ink', 'White steps on Ink, with the real School page of the website on a laptop')
def v6m(s, p):
    stairs(s, p, 0.4, 3.4, 2.08, 0.2, 3.2, 0.85, 40, 28, 30)
    _, pw, ph = device('laptop', 'desktop-school', screen_w=1200)
    hh = 3.0
    put(s, 'laptop', 'desktop-school', 0.55, 0.3, hh * pw / ph, 'Bulletin on a laptop: the clubs at The Village School, each with a match level out of 10', 'Screenshot: school clubs, on a laptop', screen_w=1200)


@variant('6N', 'paper', 'Your three values on top, then the four steps in a row with icons and arrows')
def v6n(s, p):
    vp, vgap = 40, 0.6
    while sum(1.0 + measure(v, vp) for v in VALUES) + 2 * vgap > W - 2 * X0 - 0.2:        # the three values and their icons have to fit in one row
        vp -= 1
    x = X0
    for ic, v in zip(VALUE_ICONS, VALUES):
        icon_k(s, p, ic, x, 0.9, 1.0)
        text(s, x + 1.0, 0.98, measure(v, vp) + 0.15, 0.8, v, vp, p.fg, spc=-0.4, wrap=False, nm=f'Why: {v}')
        x += 1.0 + measure(v, vp) + vgap
    rect(s, X0, 2.3, W - 2 * X0, 0.04, fill=p.fg, nm='Rule')
    gap = 0.6
    colw = (W - 2 * X0 - 3 * gap) / 4
    tp = min(44, min(fit_pt(t, colw) for t, _ in STEPS))
    for i, (t, subs) in enumerate(STEPS):
        x = X0 + i * (colw + gap)
        icon_k(s, p, STEP_ICONS[i], x, 3.05, 1.35)
        text(s, x, 4.45, colw + 0.1, 0.9, t, tp, p.fg, spc=-0.6, wrap=False, nm=f'Step: {t}')
        for j, w_ in enumerate(subs):
            text(s, x, 5.35 + j * 0.52, colw, 0.5, w_, 28, p.soft, bold=False, wrap=False, nm=f'Fixed: {w_}')
        if i < 3:
            chevron(s, x + colw + gap / 2, 3.6, 0.5, p.fg)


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
# Then (2026-12-02, 14:04): "adding CEO of a business to slide 7"; and (17:31): "dont mention students from slide 7, change it to ceo of
# business". So the slide shows three outside reviewers and no students: an IT professional, an experienced engineer and a CEO of
# business (with a briefcase icon), which with Positive reviews and the web address is exactly 10 words. The classmates are only off the
# slide: the survey and the 8 testers are still in the script and the notes, because they are how you reached customers, which the
# directions ask (see WAIVED, below). No company is named anywhere.
REVIEW_NOTE = ('Say who the reviewers are in your own words, and only as much as each one is okay with. Ask each of them for one sentence '
               'you can read out, and check that the engineer is fine with “experienced”. The slide says “CEO of business”: say “the CEO of a '
               'business” out loud, and name no company. Students are not on the slide: say the survey and the classmates out loud.')


@variant('7L', 'paper', 'Positive reviews, and from whom: an IT professional, an experienced engineer, a CEO of business', note=REVIEW_NOTE)
def v7l(s, p):
    pt, base = big(s, X0, 0.75, 10.8, 'Positive reviews', p.fg, nm='Positive reviews')
    cols = (('laptop', 'IT professional'), ('gear', 'Experienced engineer'), ('briefcase', 'CEO of business'))
    gap = 0.25
    colw = (W - 2 * X0 - 2 * gap) / 3
    lp = min(28, min(fit_pt(t, colw - 0.1) for _, t in cols))      # all three labels in the same size, as big as the longest one allows
    for i, (ic, t) in enumerate(cols):
        x = X0 + i * (colw + gap)
        rect(s, x, 3.2, colw, 0.05, fill=p.fg, nm='Rule')
        icon(s, p, ic, x, 3.65)
        text(s, x, 4.85, colw, 0.8, t, lp, p.fg, spc=-0.3, wrap=False, nm=f'Reviewer: {t}')
    text(s, X0, 6.3, 7, 0.6, 'yourbulletin.tech', 30, p.soft, bold=False, spc=-0.3, wrap=False, nm='Web address')
    # The owner (2026-12-02, 19:32): "add the logo at the bottom of slide 7". The Bulletin logo sits at the bottom right, on the same line as
    # the web address and ending where the third reviewer's rule ends (the right margin). Logos are pictures, so they add no words.
    logo(s, 'ink', W - X0, None, 2.6, right=True, baseline=6.3 + INTER_ASCENT * 30 / 72)


@variant('7M', 'ink', 'Positive reviews, then a check mark for each one who gave one', note=REVIEW_NOTE)
def v7m(s, p):
    text(s, X0, 0.75, 11.5, 1.2, 'Positive reviews:', 64, p.fg, spc=-1, wrap=False, nm='Positive reviews')
    labels = ('IT professional', 'Experienced engineer', 'CEO of business')
    pt = min(54, min(fit_pt(t, 10.0) for t in labels))
    for i, t in enumerate(labels):
        y = 2.3 + i * 1.3
        icon(s, p, 'check', X0, y + 0.12)
        text(s, X0 + 1.25, y, 10, 1.05, t, pt, p.fg, spc=-0.8, anchor='m', wrap=False, nm=f'Reviewer: {t}')
    text(s, X0, 6.35, 7, 0.6, 'yourbulletin.tech', 30, p.soft, bold=False, spc=-0.3, wrap=False, nm='Web address')


@variant('7N', 'red', 'Positive reviews, who gave them, and the live site on a phone', note=REVIEW_NOTE)
def v7n(s, p):
    text(s, X0, 1.3, 8.2, 1.2, 'Positive reviews', 60, p.fg, spc=-1, wrap=False, nm='Positive reviews')
    text(s, X0, 2.75, 8.2, 2.4, ['IT professional', 'Experienced engineer', 'CEO of business'], 36, p.fg, bold=False, ls=1.2, wrap=False, nm='Reviewers')
    text(s, X0, 5.35, 8.2, 0.7, 'yourbulletin.tech', 32, p.fg, spc=-0.4, wrap=False, nm='Web address')
    rising_phone(s, 'phone-landing', 9.25, 1.6, 3.6, 'Bulletin’s front page on a phone: Find your thing, take the quiz, free for students', 'Screenshot: the front page')


@variant('7O', 'ink', 'Positive reviews, with the three who gave them as tags', note=REVIEW_NOTE)
def v7o(s, p):
    lines = ['Positive', 'reviews.']
    pt = min(120, min(fit_pt(l, 7.5) for l in lines))
    text(s, X0, 0.8, 11.5, 3.6, lines, pt, p.fg, spc=-0.02 * pt, ls=1.0, wrap=False, nm='Positive reviews')
    labels = ('IT professional', 'Experienced engineer', 'CEO of business')
    cp = 26
    while cp > 16 and sum(measure(t, cp) + 0.6 for t in labels) + 0.25 * 2 > W - 2 * X0:       # the three tags have to fit in one row
        cp -= 1
    x = X0
    for t in labels:
        x += chip(s, x, 5.1, t, cp, p.fg, h=0.68, pad=0.3) + 0.25
    text(s, X0, 6.35, 7, 0.6, 'yourbulletin.tech', 30, p.soft, bold=False, spc=-0.3, wrap=False, nm='Web address')


# ---- Slide 8: the ask: what you need, why you need it, and what it will accomplish ---------------------------------
# The directions: "The Ask = what you need + why you need it + what it will accomplish". Every version says all three in ten words or
# fewer, except 8D (the final pick), which ends on the slogan "Find your thing." and so leaves the why and the result to the speaker
# (see WAIVED, below). The owner (2026-12-01, 21:07): "reach more students, help them build passions ... add the word nearby schools"; then (2026-12-02):
# "make it partner with village & nearby schools on slide 8". So what you need is "Partner with Village & nearby schools." (5 words and an
# ampersand), why is "Reach more students." (3 words) and what it will accomplish is "Build passions." (2 words): ten words, because the
# ampersand is a symbol and not a word (counted as a word it would be 11: tell me if the teacher counts it and "with" goes). The versions
# that left Village out (8I and 8K) are gone, because the owner asked for Village on the slide. The ask is a partnership, not money:
# nobody pays for Bulletin, so the notes say that.
ASK_NEED = ['Partner with', 'Village &', 'nearby schools.']        # what you need (5 words and an ampersand)
ASK_WHY = 'Reach more students.'                                    # why you need it (3 words)
ASK_RESULT = 'Build passions.'                                      # what it will accomplish (2 words)
OTHER_SCHOOL = 'Bulletin on a phone: a school that has no club list in Bulletin yet, with a button to search Google for its clubs'
VILLAGE_SCHOOL = 'Bulletin on a phone: the clubs at The Village School, with the school newsletter’s flyers on top'


@variant('8A', 'ink', 'The ask in big type, then why and what it will do')
def v8a(s, p):
    text(s, X0, 1.1, 11.5, 3.6, ASK_NEED, 72, p.fg, spc=-1.5, ls=1.0, wrap=False, nm='Ask: what you need')
    text(s, X0, 5.2, 9, 1.4, [ASK_WHY, ASK_RESULT], 34, p.soft, bold=False, ls=1.2, wrap=False, nm='Why and result')


@variant('8D', 'paper', 'The ask, the slogan, and a school that has no club list yet',
         note='The picture is what a student at a school without a partner sees today: Bulletin has no club list for it yet. A partnership fills that in.')
def v8d(s, p):
    # The owner (2026-12-02, 17:54): "make it so that its on the starting and ending slides, and any other slogan, like the one on the last
    # slide, is either gone, or in the case of the last slide, replaced with find your thing." So "Reach more students. Build passions."
    # (why you need it, and what it will accomplish) is off this slide and the slide ends on the slogan, big, with a rule over it, the same
    # way slide 1 does. The speaker still says the why and the result out loud (see WAIVED, below).
    # Then (19:32): "add the logo next to the slogan on the last slide". The first try put the whole logo (the tiles and the word bulletin) to
    # the right of the slogan; at 19:38 the owner said "no like the shapes, not the word bulletin. make it just the shape for the last
    # slide". So the four-tile mark alone sits to the LEFT of the slogan, level with the capital letters, and the rule over them is as long as
    # the two together. The mark's left edge lines up with the ask above it, and the phone is back where it was (8.4 in).
    pt = min(46, min(fit_pt(l, 5.5) for l in ASK_NEED))
    text(s, X0, 1.35, 5.7, 3.6, ASK_NEED, pt, p.fg, spc=-0.02 * pt, ls=1.1, wrap=False, nm='Ask: what you need')
    sw = measure(SLOGAN, pt) + len(SLOGAN) * (-0.02 * pt) / 72         # how wide the slogan is, in inches
    mh, gap = 0.62, 0.3                                                 # the mark's height (its tiles), and the space between the mark and the slogan
    base = 5.0 + INTER_ASCENT * pt / 72                                 # the line the slogan sits on, in inches from the top of the slide
    mid = base - INTER_CAP * pt / 72 / 2                                # the middle of the slogan's capital letters
    rect(s, X0, 4.75, mh + gap + sw, 0.04, fill=p.fg, nm='Rule')
    mark(s, 'ink', X0, mid - mh / 2, mh)
    text(s, X0 + mh + gap, 5.0, sw + 0.15, 1.0, SLOGAN, pt, p.fg, spc=-0.02 * pt, wrap=False, nm='Slogan')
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


@variant('8H', 'paper', 'What you need, why, and what it will do, with icons and arrows')
def v8h(s, p):
    cols = (('school', ASK_NEED), ('people', ['Reach more', 'students.']), ('check', ['Build', 'passions.']))
    sz = 38
    widths = [max(measure(w, sz) for w in lines) for _, lines in cols]
    gap = (W - 2 * X0 - sum(widths)) / 2                  # the same space between the three columns
    x = X0
    for i, (ic, lines) in enumerate(cols):
        icon(s, p, ic, x, 2.15)
        text(s, x, 3.45, widths[i] + 0.3, 2.6, lines, sz, p.fg, spc=-0.6, ls=1.05, wrap=False, nm=f'Ask: {" ".join(lines)}')
        if i < 2:
            arrow(s, x + widths[i] + gap / 2 - 0.3, 4.2, 0.6, 0.34, p.fg)     # an arrow in the middle of the space before the next column
        x += widths[i] + gap


# ---- the speaker notes (the script lines for each slide; the script document has the same lines) ------------------
NOTES = {}                                  # keyed by slide number as text ('1' to '8')
NOTES_FILE = os.path.join(HERE, 'notes.json')
if os.path.exists(NOTES_FILE):
    NOTES = json.load(open(NOTES_FILE, encoding='utf-8'))
# the final deck (2026-12-02): notes made for exactly the eight versions that were picked, so a slide's notes never talk about a version
# that is not in the deck. They are used only with --notes, and only for the versions named in the file's own _picks.
FINAL_NOTES = json.load(open(args.notes, encoding='utf-8')) if args.notes else None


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
    # (and the owner's wish, 2026-12-02: "opportunities are scattered", with pictures of the spreadsheet and of the newsletter)
    2: [('the problem: opportunities are scattered', 'scattered'), ('how you know: a survey', 'surveyed'),
        ('a picture of the spreadsheet', 'PIC:spreadsheet'), ('a picture from the newsletter', 'PIC:newsletter|PIC:flyer')],
    # slide 3: "What is your solution? ... how your business idea works and how it meets a customer need ... value to the customer"
    3: [('how it works', 'answer.|quiz|write a little'), ('what it is worth to the customer', 'one place|one list|free')],
    # slide 4: "Target Audience ... demographics ... geographic ... psychographic ... and behavioral" (the owner, 2026-12-02: middle to high
    # school students, people who want to build on their passions, and who are in the US; the type name or its answer is enough)
    4: [('demographic: middle and high school students', 'high school|grades 6|demographic'), ('geographic: in the US', 'in the us|geographic'),
        ('psychographic: building passions', 'passions|psychographic'), ('behavioral: phone-first', 'phone|behavioral')],
    # slide 5: "Evidence of demand/viability? (result of MVP, ... results of surveys, potential customer feedback, etc)" (and the owner's wish,
    # 2026-12-02: "add some image")
    5: [('a result: the survey, the live product or feedback', '63%|84%|21%|live|positive'),
        ('a picture (the app, or the newsletter)', 'PIC:Screenshot|PIC:Picture')],
    # slide 6: "What have you done to develop your idea? ... Walk us through your process. Any roadblocks, fails?" (and the owner's wish,
    # 2026-12-02: start with the three values, then the form, feedback, fixes and the website)
    6: [('the values: convenience', 'convenience'), ('the values: community', 'community'), ('the values: future', 'future'),
        ('the process: the form', 'form'), ('the process: the website', 'website'), ('a roadblock: the name', 'name'),
        ('a roadblock: the quiz', 'quiz'), ('a roadblock: the design', 'design')],
    # slide 7: "How have you reached out to potential customers? How have you made your product ... available ...? How have you
    # communicated with your customers?" (and the owner's wish, 2026-12-01: positive reviews from students, an IT professional and an experienced engineer)
    7: [('who you reached out to: students', 'classmates|students'), ('who reviewed it: an IT professional', 'it professional'),
        ('who reviewed it: an experienced engineer', 'engineer'), ('who reviewed it: a CEO of a business', 'ceo of business'),
        ('how people get it', 'yourbulletin.tech'), ('the feedback is positive', 'positive')],
    # slide 8: "The Ask": what you need + why you need it + what it will accomplish (all three are on every version except 8D, whose why and
    # result are waived below; the owner, 2026-12-02: "partner with village & nearby schools")
    8: [('what you need: Village', 'village'), ('what you need: nearby schools', 'nearby schools'),
        ('why you need it: reach more students', 'reach more students'), ('what it will accomplish: build passions', 'passions')],
}

# Lines of REQUIRE that the owner has asked to leave off one version. Every other version still has to show everything. The check below
# does not hide this: it prints it each time it runs, and the speaker notes of the version say what to say instead.
#   4P: "remove phone first from slide 4, 4p" (the owner, Wed 2026-12-02, 13:23 Central). The slide shows who (middle and high school
#   students), where (in the US) and why (building passions); the behavioral type (phone-first) is said out loud.
#   1H: "remove the values from slide 1" (the owner, 17:31). The slide has the logo, the hook and the slogan; the directions say slide 1
#   should include your why, so the three values (Convenience, Community, Future) are said out loud, right after what Bulletin does, and
#   they are the first thing on slide 6.
#   7L to 7O: "dont mention students from slide 7, change it to ceo of business" (17:31). The slide shows the three outside reviewers; the
#   survey and the classmates who tried it are said out loud.
#   1H, again: "the first slide should be just logo and slogan" (18:26). The slide is the logo and the slogan, so the hook is said out loud
#   (an opening question, then what Bulletin does), and the 98 clubs are the first thing on slide 2.
#   8D: "any other slogan, like the one on the last slide, is either gone, or in the case of the last slide, replaced with find your thing"
#   (17:54). "Reach more students. Build passions." was why you need it and what it will accomplish; the slide ends on the slogan now, so
#   the speaker says the why and the result out loud.
WAIVED = {'4P': ('behavioral: phone-first',),
          '1H': ('a hook', 'your why: convenience', 'your why: community', 'your why: future'),
          '8D': ('why you need it: reach more students', 'what it will accomplish: build passions'),
          '7L': ('who you reached out to: students',), '7M': ('who you reached out to: students',),
          '7N': ('who you reached out to: students',), '7O': ('who you reached out to: students',)}

# ----------------------------------------------------------------------------------------------------------------
# build: every version in order, or only the picked ones
# ----------------------------------------------------------------------------------------------------------------
order = [x.strip().upper() for x in args.pick.split(',') if x.strip()] or sorted(V, key=lambda i: (V[i]['n'], i))
for vid in order:
    assert vid in V, f'there is no version {vid}'
if FINAL_NOTES:
    # these notes were written for one set of versions: refuse to put them in a deck made from other ones
    assert order == FINAL_NOTES['_picks'].split(','), f'the notes file is for {FINAL_NOTES["_picks"]}, but --pick is {",".join(order)}'
built = []
for vid in order:
    v = V[vid]
    mode = MODE_OVERRIDE.get(vid, v['mode'])
    s = new_slide(PAL[mode])
    v['build'](s, PAL[mode])
    note = FINAL_NOTES[v['key']] if FINAL_NOTES else NOTES.get(v['key'], '') + (f'\nTHIS VERSION: {v["note"]}' if v['note'] else '')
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
ORANGES = tuple(c for c in (ORANGE_PAPER, ORANGE_INK) if c)
GRAYS = ('4F4F56', 'C4C4CA', '4A4A50', 'C9C9CE')
PML = '{http://schemas.openxmlformats.org/presentationml/2006/main}'


def orange_share(sl, mode):
    """About how much of the slide is orange, as a share of its area: filled shapes count their whole box, orange letters count about
    half of each letter's box. (The touch of orange has to stay a touch.) The orange is Pin Red, so on a Pin Red slide, where the red is
    the background and not a touch, there is none."""
    if mode == 'red':
        return 0.0
    area = 0.0
    for sp in sl.shapes:
        if sp.shape_type == 13:
            continue
        spPr = sp._element.find(PML + 'spPr')
        fill = spPr.find(ns + 'solidFill') if spPr is not None else None
        c = fill.find(ns + 'srgbClr') if fill is not None else None
        if c is not None and c.get('val') in ORANGES:
            area += sp.width * sp.height / 914400.0 ** 2
        if sp.has_text_frame:
            for para in sp.text_frame.paragraphs:
                for r in para.runs:
                    try:
                        if str(r.font.color.rgb) in ORANGES:
                            area += len(r.text.strip()) * (r.font.size.pt / 72.0) ** 2 * 0.5
                    except (AttributeError, TypeError):
                        pass
    return area / (W * H)


for b, sl in zip(built, prs.slides):
    # a word is something with a letter or a digit in it: a lone & or – is a symbol, not a word
    words, symbols = [], []
    for sp in sl.shapes:
        if sp.has_text_frame and sp.text_frame.text.strip():
            for w_ in sp.text_frame.text.split():
                (words if re.search(r'[A-Za-z0-9]', w_) else symbols).append(w_)
    # the brand colours used on the slide (background, shapes, lines and text); grays are neutrals and not counted
    used = {sl.background.fill.fore_color.rgb.__str__()}
    for sp in sl.shapes:
        if sp.shape_type != 13:
            used |= {e.get('val') for e in sp._element.iter(ns + 'srgbClr')}
    # The touch of orange is Pin Red (the Bulletin orange), so on an Ink or Paper slide a Pin Red shape or word is that touch and is not
    # counted as a third colour; on a Pin Red slide the red is the background and counts as one of the two colours.
    orange = [c for c in used if c in ORANGES] if b['mode'] != 'red' else []
    fams = {FAMILY[c] for c in used if c in FAMILY and (b['mode'] == 'red' or c not in ORANGES)}
    bad = [c for c in used if c not in FAMILY and c not in ORANGES and c not in GRAYS]
    share = orange_share(sl, b['mode'])
    flag = ''
    # the touch of orange: on slides 2 to 5 (Ink and Paper versions) and nowhere else, and only a touch
    if ORANGES and b['n'] in ORANGE_SLIDES and b['mode'] != 'red' and not orange:
        flag += '  <-- NO TOUCH OF ORANGE'
        OK = False
    if orange and (b['n'] not in ORANGE_SLIDES or b['mode'] == 'red'):
        flag += '  <-- ORANGE WHERE IT DOES NOT GO'
        OK = False
    if share > 0.12:
        flag += f'  <-- TOO MUCH ORANGE ({share:.0%})'
        OK = False
    if len(words) > 10:
        flag += '  <-- OVER 10 WORDS'
        OK = False
    if len(fams) > 2:
        flag += f'  <-- ALL THREE COLOURS {sorted(fams)}'
        OK = False
    if bad:
        flag += f'  <-- unknown colours {bad}'
        OK = False
    extra = (f' (+{len(symbols)} symbol)' if symbols else '') + (f', orange {share:.1%}' if orange else '')
    print(f'{b["id"]} ({b["mode"]:5}) {len(words):2d} words{extra}, colours {"+".join(sorted(fams)):9}: {" ".join(words)}{flag}')
for wmsg in WARN:
    print('WARNING', wmsg)
print('every slide has 10 words or fewer, uses two brand colours at most, and has its touch of orange only on slides 2 to 5' if OK else 'PROBLEMS: see the lines marked with <--')
# every version shows what the directions ask for on its slide
missing = []
waived = []
for b, sl in zip(built, prs.slides):
    txt = ' '.join(' '.join(sp.text_frame.text.split()) for sp in sl.shapes if sp.has_text_frame).lower()   # line breaks count as spaces
    for what, alts in REQUIRE[b['n']]:
        if what in WAIVED.get(b['id'], ()):
            waived.append(f'{b["id"]}: {what}')              # the owner asked for this line to be left off: say so, don't pretend it is there
            continue
        if alts == 'LOGO':
            found = any(sp.name == 'Logo' for sp in sl.shapes)
        else:
            # 'PIC:word' means a picture on the slide whose name has that word in it; anything else is words on the slide
            found = any((any(a[4:].lower() in sp.name.lower() for sp in sl.shapes if sp.shape_type == 13) if a.startswith('PIC:') else a in txt)
                        for a in alts.split('|'))
        if not found:
            missing.append(f'{b["id"]}: {what}')
print('directions check: every version shows what its slide has to show' if not missing else 'DIRECTIONS CHECK, MISSING: ' + '; '.join(missing))
if waived:
    print('  left off on the owner\u2019s word (not missing by mistake): ' + '; '.join(waived))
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
