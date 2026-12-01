"""
Makes the PICK SHEET: one PDF to scroll through on a phone and choose from.

The owner asked for several versions of each slide so they can decide which are best. This takes the file made by
`make_deck.py` (and the .versions.json next to it) and makes a PDF: a cover page that says what to do, then one page for
each slide number with its versions stacked, each one labelled with its code (2A, 2B, 2C) and one plain line about it.
The owner answers with the codes, like "1B, 2A, 3C".

    # round 1: every slide, every version of it
    python3 tools/deck/make_picksheet.py tools/deck/out/Bulletin-all-versions.pptx

    # round 2 (the owner asked for more options after picking): build a deck with the picks and the new versions in the
    # order you want them to appear (make_deck.py --pick 1A,1D,1E,1F,WA,...), then
    python3 tools/deck/make_picksheet.py tools/deck/out/round2.pptx --round2 --picks 1A,2B,3C,4A,5C,6C,8C,9A

It writes <name>-pick-sheet.pdf next to the .pptx (and the pages as pictures in a folder called pick-sheet-pages, to look
at). With --round2 the cover is the round 2 one, and the versions listed in --picks get a red code box and a "YOUR PICK"
tag, so the owner can compare the old pick with the new options. A version that shows a real picture of the app says "real
screens" next to its colours. It needs LibreOffice (soffice) and pdftoppm, the same as the deck's own checks.
Nothing here goes on a slide: the pick sheet is only for choosing.
"""
import argparse, json, os, shutil, subprocess
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('pptx', help='the .pptx made by make_deck.py (with its .versions.json next to it)')
ap.add_argument('--round2', action='store_true', help='use the round 2 cover (more options, with the earlier picks marked)')
ap.add_argument('--picks', default='', help='versions already picked, for example 1A,2B,3C: marked YOUR PICK')
args = ap.parse_args()
PPTX = os.path.abspath(args.pptx)
OUTDIR = os.path.dirname(PPTX)
STEM = os.path.splitext(os.path.basename(PPTX))[0]
VERSIONS = json.load(open(os.path.splitext(PPTX)[0] + '.versions.json', encoding='utf-8'))
PICKS = {x.strip().upper() for x in args.picks.split(',') if x.strip()}
WORK = os.path.join(OUTDIR, 'pick-sheet-pages')
shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK)

# ---- 1. draw every slide with LibreOffice (big, then made smaller below so the text stays sharp) --------------------
subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', WORK, PPTX], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(['pdftoppm', '-r', '168', '-png', os.path.join(WORK, STEM + '.pdf'), os.path.join(WORK, 'slide')], check=True)
os.remove(os.path.join(WORK, STEM + '.pdf'))
shots = sorted(f for f in os.listdir(WORK) if f.startswith('slide') and f.endswith('.png'))
assert len(shots) == len(VERSIONS), f'{len(shots)} pictures but {len(VERSIONS)} versions'

# ---- 2. the look of the sheet: plain, big type, readable on a phone ---------------------------------------------------
PW, M = 1120, 44                       # page width and side margin, in pixels
SW = PW - 2 * M                        # width of each slide picture
INK, GRAY, FOG, PAPER, RED, WHITE = (17, 17, 19), (79, 79, 86), (196, 196, 202), (243, 243, 244), (214, 69, 47), (255, 255, 255)
FD = '/usr/share/fonts/opentype/inter/'


def font(size, bold=False):
    return ImageFont.truetype(FD + ('Inter-Bold.otf' if bold else 'Inter-Regular.otf'), size)


def wrap(d, text, f, width):
    """Cuts a sentence into lines that fit `width`."""
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# what each slide has to do (from the class directions, Swancoat 6.2.1), in plain words
JOBS = {
    1: ('Business name', 'Name, logo and a hook.'),
    1.5: ('How it started', 'Your why: Convenience, Community, Future. An extra slide that goes right after slide 1.'),
    2: ('The problem', 'The problem, and how you know it is one.'),
    3: ('The solution', 'What Bulletin does and why it is worth it.'),
    4: ('Who it is for', 'The students Bulletin is made for.'),
    5: ('Evidence', 'A real number that shows people want it.'),
    6: ('The process', 'What you did, and what broke along the way.'),
    7: ('Reaching people', 'How people hear about it, and the positive feedback so far.'),
    8: ('The ask', 'What you need. Why, and what it will do, you say out loud.'),
    9: ('Thank you', 'Optional last slide. Delete it if the teacher wants exactly eight.'),
}
MODE_NAME = {'paper': 'Paper and Ink', 'ink': 'Ink and white', 'red': 'Pin Red and white'}


def new_page(height):
    return Image.new('RGB', (PW, height), WHITE)


def order_key(vid):
    """Slide order: 1A, 1B ... then the extra slide (WA) after slide 1, then 2A ..."""
    v = next(x for x in VERSIONS if x['id'] == vid)
    return (v['n'], vid)


def steps_block(d, y, steps):
    """The numbered steps on a cover. Returns the new y."""
    for n, t in steps:
        d.rectangle((M, y + 4, M + 52, y + 56), fill=INK)
        d.text((M + 26, y + 30), n, font=font(32, True), fill=WHITE, anchor='mm')
        for ln in wrap(d, t, font(34), PW - 2 * M - 90):
            d.text((M + 76, y + 8), ln, font=font(34), fill=INK)
            y += 46
        y += 24
    return y


def colors_block(d, y, extra):
    """The three colours and the notes under them. Returns the new y."""
    d.line((M, y, PW - M, y), fill=FOG, width=3)
    y += 44
    d.text((M, y), 'THE THREE COLORS', font=font(24, True), fill=GRAY)
    y += 50
    sw = 150
    for i, (name, col) in enumerate([('Ink', INK), ('Paper', PAPER), ('Pin Red', RED)]):
        x = M + i * (sw + 70)
        d.rectangle((x, y, x + sw, y + sw), fill=col, outline=FOG if col == PAPER else col, width=3)
        d.text((x, y + sw + 16), name, font=font(30, True), fill=INK)
    y += sw + 80
    for t in ['No slide uses all three. Each uses two, so nothing is crowded.',
              'Across the deck you see all three, so the brand is clear.',
              'Want a color changed? Say so, like: make 3B red.'] + extra:
        for ln in wrap(d, t, font(32), PW - 2 * M):
            d.text((M, y), ln, font=font(32), fill=INK)
            y += 44
        y += 14
    return y


# ---- 3. the cover -----------------------------------------------------------------------------------------------------
def cover():
    pg = new_page(2000)
    d = ImageDraw.Draw(pg)
    y = 70
    d.text((M, y), 'PITCH DECK', font=font(26, True), fill=RED)
    y += 56
    for ln in ['Pick one version', 'of each slide.']:
        d.text((M, y), ln, font=font(84, True), fill=INK)
        y += 96
    y += 30
    y = steps_block(d, y, [('1', 'Scroll down. Each slide has three versions, A, B and C.'), ('2', 'Send me your picks like this:')])
    # the example box
    d.rectangle((M, y, PW - M, y + 112), outline=INK, width=3)
    d.text((M + 28, y + 56), '1B   2A   3C   4A   5B   6A   7B   8B', font=font(40, True), fill=INK, anchor='lm')
    y += 112 + 44
    y = steps_block(d, y, [('3', 'Slide 9 is a Thank you slide. Say 9A, 9B or none.')])
    y += 26
    y = colors_block(d, y, [])
    y += 20
    d.text((M, y), 'Not sure? Pick the one you can read from the back of the room.', font=font(28), fill=GRAY)
    y += 70
    return pg.crop((0, 0, PW, y))


def cover2():
    pg = new_page(2400)
    d = ImageDraw.Draw(pg)
    y = 70
    d.text((M, y), 'PITCH DECK  ·  ROUND 2', font=font(26, True), fill=RED)
    y += 56
    for ln in ['More options', 'for every slide.']:
        d.text((M, y), ln, font=font(84, True), fill=INK)
        y += 96
    y += 30
    mine = ', '.join(sorted(PICKS, key=order_key)) if PICKS else 'none yet'
    y = steps_block(d, y, [
        ('1', 'Your picks so far are tagged in red: ' + mine + '.'),
        ('2', 'Each page shows your pick first, then the new versions.'),
        ('3', 'Change only the slides you want. Anything you don’t mention stays as it is.'),
        ('4', 'Slide 7 and the new How it started slide still need a pick. Send me, for example:')])
    d.rectangle((M, y, PW - M, y + 112), outline=INK, width=3)
    d.text((M + 28, y + 56), '7D   WA   2E   6F', font=font(40, True), fill=INK, anchor='lm')
    y += 112 + 44
    y = steps_block(d, y, [('5', 'The How it started slide is new and goes right after slide 1. Say none if you don’t want it.')])
    y += 26
    y = colors_block(d, y, ['Versions that say “real screens” show the real app.'])
    y += 20
    d.text((M, y), 'Not sure? Pick the one you can read from the back of the room.', font=font(28), fill=GRAY)
    y += 70
    return pg.crop((0, 0, PW, y))


# ---- 4. one page for each slide number --------------------------------------------------------------------------------
def page_for(n):
    items = [(i, v) for i, v in enumerate(VERSIONS) if v['n'] == n]
    head, jobs = JOBS[n]
    d0 = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    job_lines = wrap(d0, jobs, font(30), PW - 2 * M)
    # (a page whose first version is the owner's pick gets a little more room for the YOUR PICK tag above its code box)
    top = 70 + 36 + 90 + 40 * len(job_lines) + 40 + (34 if any(v['id'] in PICKS for _, v in items) else 0)
    sh = round(SW * 9 / 16)
    row = 76 + sh + 70
    pg = new_page(top + row * len(items) + 20)
    d = ImageDraw.Draw(pg)
    tag = 'EXTRA SLIDE, OPTIONAL' if n == 1.5 else (f'SLIDE {n} OF 8' if n <= 8 else 'SLIDE 9, OPTIONAL')
    d.text((M, 70), tag, font=font(26, True), fill=RED)
    d.text((M, 70 + 36), head, font=font(76, True), fill=INK)
    y = 70 + 36 + 100
    for ln in job_lines:
        d.text((M, y), ln, font=font(30), fill=GRAY)
        y += 40
    y = top
    for i, v in items:
        mine = v['id'] in PICKS
        # the label: the code in a box (red for the owner's own pick), then the one plain line about this version
        if mine:
            d.text((M, y - 34), 'YOUR PICK', font=font(22, True), fill=RED)
        d.rectangle((M, y, M + 104, y + 62), fill=RED if mine else INK)
        d.text((M + 52, y + 33), v['id'], font=font(40, True), fill=WHITE, anchor='mm')
        right = MODE_NAME[v['mode']] + ('  ·  real screens' if v.get('screens') else '')
        # (a long line is made a little smaller so it never runs into the colour name on the right)
        room = PW - M - d.textlength(right, font=font(24)) - 28 - (M + 128)
        size = 34
        while d.textlength(v['why'], font=font(size, True)) > room and size > 22:
            size -= 1
        d.text((M + 128, y + 31), v['why'], font=font(size, True), fill=INK, anchor='lm')
        d.text((PW - M, y + 31), right, font=font(24), fill=GRAY, anchor='rm')
        im = Image.open(os.path.join(WORK, shots[i])).convert('RGB').resize((SW, sh), Image.LANCZOS)
        pg.paste(im, (M, y + 76))
        d.rectangle((M - 1, y + 75, M + SW, y + 76 + sh), outline=RED if mine else FOG, width=4 if mine else 2)
        y += row
    return pg


numbers = sorted({v['n'] for v in VERSIONS})
pages = [cover2() if args.round2 else cover()] + [page_for(n) for n in numbers]
for k, pg in enumerate(pages):
    pg.save(os.path.join(WORK, f'page-{k:02d}.png'))
pdf = os.path.join(OUTDIR, STEM + '-pick-sheet.pdf')
pages[0].save(pdf, 'PDF', resolution=144.0, save_all=True, append_images=pages[1:], quality=90)
for f in shots:
    os.remove(os.path.join(WORK, f))
print('saved', pdf, f'({os.path.getsize(pdf) // 1024} KB, {len(pages)} pages: the cover and slides {numbers})')
