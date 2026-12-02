"""
Makes the PICK SHEET: one PDF to scroll through on a phone and choose from.

The owner asked for several versions of each slide so they can decide which are best ("give me more options for every single
slide"), and on 2026-12-01 asked for each slide to match the class directions exactly ("each slide [has to be the] exact format
of what is in the directions, it has to answer what the thing asks"). This takes the file made by `make_deck.py` (and the
.versions.json next to it) and makes a PDF: a cover page that says what to do and what changed, then one page for each slide
that still has to be chosen. A slide's page starts with what the directions say that slide has to show, then stacks its
versions, each one labelled with its code (2B, 3G) and one plain line about it. The owner answers with the codes, like
"2G, 5G, 7L".

    python3 tools/deck/make_deck.py tools/deck/out/Bulletin-all-versions.pptx --shots tools/deck/shots --news tools/deck/news
    python3 tools/deck/make_picksheet.py tools/deck/out/Bulletin-all-versions.pptx \\
        --draft 1H,2K,3H,4K,5L,6L,7L,8D --locked 1H,7L --slides 2,3,4,5,6,8 \\
        --tags "3H=your pick, now with orange full stops;8D=your pick, with your words"

It writes <name>-pick-sheet.pdf next to the .pptx (and the pages as pictures in a folder called pick-sheet-pages, to look at).
--draft names the versions that are in the draft deck: they get a red code box and an "IN THE DRAFT" tag. --tags adds a few
words after that tag for a version ("code=words", separated by semicolons: where the version came from). --slides gives the
slide numbers that get a page (the default is all eight); --skip names versions that are left off the sheet (they stay in the
.pptx, so a code from an older sheet still works); --locked names versions the owner has already picked: they are shown
small on the cover under "set" and get no page. A version that shows a real picture of the app says "real screens" next to
its colours. It needs LibreOffice (soffice) and pdftoppm, the same as the deck's own checks. Nothing here goes on a slide:
the pick sheet is only for choosing.
"""
import argparse, json, os, shutil, subprocess
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('pptx', help='the .pptx made by make_deck.py (with its .versions.json next to it)')
ap.add_argument('--draft', default='', help='the versions that are in the draft deck, for example 1G,2B,3G: tagged IN THE DRAFT')
ap.add_argument('--tags', default='', help='a few words after the tag, "1G=replaces your pick 1A;2B=your earlier pick"')
ap.add_argument('--slides', default='', help='the slide numbers that get a page, for example 2,5,6,7,8 (default: all eight)')
ap.add_argument('--skip', default='', help='versions left off the sheet (they stay in the .pptx), for example 5A,5B')
ap.add_argument('--locked', default='', help='versions the owner has already picked: shown small on the cover, no page, for example 1H,3H,4G')
args = ap.parse_args()
PPTX = os.path.abspath(args.pptx)
OUTDIR = os.path.dirname(PPTX)
STEM = os.path.splitext(os.path.basename(PPTX))[0]
VERSIONS = json.load(open(os.path.splitext(PPTX)[0] + '.versions.json', encoding='utf-8'))
DRAFT = [x.strip().upper() for x in args.draft.split(',') if x.strip()]
SLIDES = [int(x) for x in args.slides.split(',') if x.strip()] or list(range(1, 9))
SKIP = [x.strip().upper() for x in args.skip.split(',') if x.strip()]
LOCKED = [x.strip().upper() for x in args.locked.split(',') if x.strip()]
TAGS = dict((x.split('=')[0].strip().upper(), x.split('=', 1)[1].strip()) for x in args.tags.split(';') if '=' in x)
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
for vid in DRAFT + SKIP + LOCKED:
    assert any(v['id'] == vid for v in VERSIONS), f'{vid} is named but is not in the file'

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


# what each slide has to show, from the class directions (Swancoat 6.2.1, "Creating your slide deck"), in plain words:
# (the title, what the slide has to show, and one note)
JOBS = {
    1: ('Business name', ['Your business name and your logo', 'A hook that grabs attention', 'Your why: Convenience, Community, Future'],
        'You say your name and introduce yourself out loud: your name is not on any slide.'),
    2: ('The problem', ['The problem you found: opportunities are scattered', 'How you know it is real: the survey (11 of 16)'],
        'Every version shows the spreadsheet and the school newsletter, as you asked. The flyers and the sentence are from your school’s newsletter (no names, emails or QR codes). The spreadsheet is drawn from your club list: it is not a screenshot of the school’s own sheet.'),
    3: ('The solution', ['How Bulletin works', 'How it meets the need', 'What it is worth to a student'],
        'No new ideas here, only orange full stops. 3G and 3K were Pin Red and are now Ink and Paper, because the orange touch would vanish on a red slide.'),
    4: ('Who it is for', ['Demographic: who they are', 'Geographic: where they are', 'Psychographic: what they care about',
                          'Behavioral: what they do'],
        'You asked for: middle and high school students, building their passions, in the US. 4L puts the four type names on the slide. 4I to 4K are the sentence, and you say the four names out loud.'),
    5: ('Evidence', ['Proof that people want it: the results of your survey, your testers or your live website'],
        'Every version has a picture now: the real app on a phone or a laptop, or the school’s service hours banner. Percents are of the 19 students who answered: 63% is the 12 who said yes, 84% adds the 4 who said maybe, 21% is the 4 who mentioned service hours.'),
    6: ('The process', ['Your three values first: Convenience, Community, Future', 'What you did to build it, step by step: Form, Feedback, Fixes, Website',
                         'The roadblocks and fails, and what you changed: Name, Quiz, Design'],
        'You asked to start with your values, so they are the first block on every version. 6K to 6M are steps that climb; 6N is a row, so slide 6 no longer looks like slide 4. “Google”, “classmates” and “live” are in your notes, not on the slide, to stay at 10 words.'),
    7: ('Reaching people', ['Who you reached out to: your classmates', 'Who reviewed it: an IT professional and an experienced engineer',
                            'How people get it: the website', 'The feedback is positive'],
        'The reviewers are described as “IT professional” and “experienced engineer”, not by their employer. Nobody pays yet.'),
    8: ('The ask', ['What you need: Village and nearby schools', 'Why you need it: to reach more students', 'What it will accomplish: students build passions'],
        'Every version says “Partner with Village & nearby schools.” The “&” is a symbol, not a word, so each slide is 10 words. The class limit is 10, so the slides are shorter than your sentence: you say all of it out loud (it is in the notes, with the closing lines).'),
}
MODE_NAME = {'paper': 'Paper and Ink', 'ink': 'Ink and white', 'red': 'Pin Red and white'}


def new_page(height):
    return Image.new('RGB', (PW, height), WHITE)


def steps_block(d, y, steps):
    """The numbered steps on the cover. Returns the new y."""
    for n, t in steps:
        d.rectangle((M, y + 4, M + 52, y + 56), fill=INK)
        d.text((M + 26, y + 30), n, font=font(32, True), fill=WHITE, anchor='mm')
        for ln in wrap(d, t, font(34), PW - 2 * M - 90):
            d.text((M + 76, y + 8), ln, font=font(34), fill=INK)
            y += 46
        y += 24
    return y


def paragraphs(d, y, items, size=32, color=INK, gap=14):
    """Plain paragraphs on the cover. Returns the new y."""
    for t in items:
        for ln in wrap(d, t, font(size), PW - 2 * M):
            d.text((M, y), ln, font=font(size), fill=color)
            y += round(size * 1.38)
        y += gap
    return y


def colors_block(d, y):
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
    return paragraphs(d, y, ['Each slide uses two of your three colors, so nothing is crowded. The one exception is the small touch of orange on slides 2 to 5.',
                             'Across the deck you see all three, so the brand is clear.',
                             'The orange is the Bulletin orange: the red-orange of your logo’s “your match” tile, so it matches your logo and the red slides. It is only a small touch, because you asked for one. Say “no orange” and it goes.',
                             'Want a color changed? Say so, like: make 7L ink.',
                             'Versions that say “real screens” show the real app.'])


# ---- 3. the cover -----------------------------------------------------------------------------------------------------
# What changed since the last sheet. This is the only part of the sheet that is written for one round: change it each round.
# (Round 6, 2026-12-02 07:32 Central: slide 2 says "opportunities are scattered" with pictures of the spreadsheet and the newsletter, a touch of
# orange on slides 2 to 5, an image on slide 5, new words on slide 4 (middle & high school students building passions in the US) that
# do not look like slide 6, "Village & nearby schools" on slide 8, and slide 6 starting with the three values, then Form, Feedback, Fixes,
# Website. Then, 09:24: "Make the orange match with the bulletin orange": the touch of orange is now Pin Red, the red-orange of the logo,
# and the sheet and the draft were sent again as 6b and 5b.)
CHANGED = [
    'New in this version (6b): the orange now matches the Bulletin orange of your logo. Nothing else changed since the first round 6 sheet.',
    'Slide 2: it now says “Opportunities are scattered.” and the pictures lie around the slide like papers on a desk: a spreadsheet of clubs, two flyers and the sentence from your school’s newsletter. “11 of 16 surveyed students struggle.” is under it. The spreadsheet is drawn from your club list, not a screenshot of the school’s own sheet: send me a screenshot (teacher names and emails hidden) and I will swap it in.',
    'Orange: a small touch on slides 2 to 5 (a number, a bar, the full stops, one square on a map). It is the Bulletin orange, the red-orange of your logo’s “your match” tile, so it matches your logo and the red slides. Say “no orange” if you would rather not have it.',
    'Slide 3: only the orange full stops are new. 3H is still your pick.',
    'Slide 4: new words, in yours: “Middle & high school students building passions in the US.” 4L is new and names the four types. None of them looks like slide 6 now.',
    'Slide 5: every version has a picture now (the real app, or the school’s service hours banner). 5N is new: the website on a laptop.',
    'Slide 6: it starts with your three values, then Form, Feedback, Fixes (Name, Quiz, Design) and Website. 6N is a row instead of steps. A heads-up: to stay at 10 words, “Google”, “classmates” and “live” are not on the slide: you say them.',
    'Slide 8: “Partner with Village & nearby schools. Reach more students. Build passions.” The “&” is a symbol, so it is still 10 words.',
]


def cover():
    pg = new_page(4600)
    d = ImageDraw.Draw(pg)
    y = 70
    d.text((M, y), 'PITCH DECK  ·  EXACTLY 8 SLIDES', font=font(26, True), fill=RED)
    y += 56
    many = len(SLIDES)
    for ln in ['Pick one version', 'of each slide.' if many == 8 else f'of {many} slides.']:
        d.text((M, y), ln, font=font(84, True), fill=INK)
        y += 96
    y += 30
    steps = []
    if LOCKED:
        steps.append(('1', 'Set already: ' + ', '.join(LOCKED) + '. You can see them just below the picks box.'))
    steps.append((str(len(steps) + 1), 'Slides ' + ', '.join(str(n) for n in SLIDES[:-1]) + ' and ' + str(SLIDES[-1]) + ' have versions to choose from. '
                  'Each page says what its slide has to show, and every version shows all of it.'))
    steps.append((str(len(steps) + 1), 'Send me your picks like this:'))
    y = steps_block(d, y, steps)
    d.rectangle((M, y, PW - M, y + 112), outline=INK, width=3)
    d.text((M + 28, y + 56), ', '.join(DRAFT) if DRAFT else '1H  2K  3H  4K  5L  6L  7L  8D', font=font(40, True), fill=INK, anchor='lm')
    y += 112 + 40
    y = paragraphs(d, y, ['That is the draft I made, with the slides you already picked in it. Change only the slides you want: anything you don’t mention stays as it is.'], 30, GRAY)
    y += 14
    if LOCKED:
        d.line((M, y, PW - M, y), fill=FOG, width=3)
        y += 44
        d.text((M, y), 'SET ALREADY', font=font(24, True), fill=GRAY)
        y += 50
        gap = 24
        tw = (SW - gap * (len(LOCKED) - 1)) // len(LOCKED)
        th = round(tw * 9 / 16)
        for k, vid in enumerate(LOCKED):
            i = next(j for j, v in enumerate(VERSIONS) if v['id'] == vid)
            x = M + k * (tw + gap)
            d.rectangle((x, y, x + 74, y + 40), fill=INK)
            d.text((x + 37, y + 21), vid, font=font(26, True), fill=WHITE, anchor='mm')
            im = Image.open(os.path.join(WORK, shots[i])).convert('RGB').resize((tw, th), Image.LANCZOS)
            pg.paste(im, (x, y + 52))
            d.rectangle((x - 1, y + 51, x + tw, y + 52 + th), outline=FOG, width=2)
        y += 52 + th + 36
        y = paragraphs(d, y, ['Want one of these changed? Just say so: the other versions are still there.'], 28, GRAY)
        y += 14
    d.line((M, y, PW - M, y), fill=FOG, width=3)
    y += 44
    d.text((M, y), 'WHAT CHANGED', font=font(24, True), fill=GRAY)
    y += 50
    y = paragraphs(d, y, CHANGED)
    y += 6
    y = colors_block(d, y)
    y += 20
    d.text((M, y), 'Not sure? Pick the one you can read from the back of the room.', font=font(28), fill=GRAY)
    y += 70
    return pg.crop((0, 0, PW, y))


# ---- 4. one page for each slide number --------------------------------------------------------------------------------
def page_for(n):
    items = [(i, v) for i, v in enumerate(VERSIONS) if v['n'] == n and v['id'] not in SKIP]
    head, shows, note = JOBS[n]
    d0 = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    show_lines = [wrap(d0, t, font(30), PW - 2 * M - 52) for t in shows]
    note_lines = wrap(d0, note, font(26), PW - 2 * M) if note else []
    top = 70 + 36 + 100 + 44 + sum(40 * len(w) + 8 for w in show_lines) + (14 + 34 * len(note_lines) if note_lines else 0) + 50
    top += 34                                           # room above the first code box for an IN THE DRAFT tag
    sh = round(SW * 9 / 16)
    # each version's label is the code box, then its one plain line (it may take two lines), then its colours in small gray type
    labels = []
    for i, v in items:
        lines = wrap(d0, v['why'], font(32, True), PW - 2 * M - 128)
        right = MODE_NAME[v['mode']] + ('  ·  real screens' if v.get('screens') else '')
        labels.append((lines, right, 10 + 40 * len(lines) + 30))
    pg = new_page(top + sum(h + 8 + sh + 70 for _, _, h in labels) + 20)
    d = ImageDraw.Draw(pg)
    d.text((M, 70), f'SLIDE {n} OF 8', font=font(26, True), fill=RED)
    d.text((M, 70 + 36), head, font=font(76, True), fill=INK)
    y = 70 + 36 + 100
    d.text((M, y), 'THIS SLIDE HAS TO SHOW', font=font(22, True), fill=GRAY)
    y += 44
    for lines in show_lines:
        d.rectangle((M, y + 8, M + 26, y + 34), outline=INK, width=3)          # a check box
        d.line((M + 6, y + 21, M + 12, y + 28), fill=INK, width=4)
        d.line((M + 12, y + 28, M + 22, y + 12), fill=INK, width=4)
        for ln in lines:
            d.text((M + 52, y), ln, font=font(30), fill=INK)
            y += 40
        y += 8
    if note_lines:
        y += 14
        for ln in note_lines:
            d.text((M, y), ln, font=font(26), fill=GRAY)
            y += 34
    y = top
    for (i, v), (lines, right, hh) in zip(items, labels):
        mine = v['id'] in DRAFT
        # the label: the code in a box (red for a version in the draft), then the one plain line about this version
        if mine:
            tag = 'IN THE DRAFT' + (f'  ·  {TAGS[v["id"]]}' if v['id'] in TAGS else '')
            d.text((M, y - 34), tag, font=font(22, True), fill=RED)
        elif v['id'] in TAGS:
            d.text((M, y - 34), TAGS[v['id']].upper(), font=font(22, True), fill=GRAY)
        d.rectangle((M, y, M + 104, y + 62), fill=RED if mine else INK)
        d.text((M + 52, y + 33), v['id'], font=font(40, True), fill=WHITE, anchor='mm')
        ty = y + 4
        for ln in lines:
            d.text((M + 128, ty), ln, font=font(32, True), fill=INK)
            ty += 40
        d.text((M + 128, ty + 2), right, font=font(24), fill=GRAY)
        im = Image.open(os.path.join(WORK, shots[i])).convert('RGB').resize((SW, sh), Image.LANCZOS)
        pg.paste(im, (M, y + hh + 8))
        d.rectangle((M - 1, y + hh + 7, M + SW, y + hh + 8 + sh), outline=RED if mine else FOG, width=4 if mine else 2)
        y += hh + 8 + sh + 70
    return pg


numbers = sorted({v['n'] for v in VERSIONS})
assert numbers == list(range(1, 9)), f'the file has slides {numbers}, not 1 to 8'
for n in SLIDES:
    assert n in numbers, f'slide {n} is not in the file'
    assert any(v['n'] == n and v['id'] not in SKIP for v in VERSIONS), f'every version of slide {n} is skipped'
pages = [cover()] + [page_for(n) for n in SLIDES]
for k, pg in enumerate(pages):
    pg.save(os.path.join(WORK, f'page-{k:02d}.png'))
pdf = os.path.join(OUTDIR, STEM + '-pick-sheet.pdf')
pages[0].save(pdf, 'PDF', resolution=144.0, save_all=True, append_images=pages[1:], quality=90)
for f in shots:
    os.remove(os.path.join(WORK, f))
print('saved', pdf, f'({os.path.getsize(pdf) // 1024} KB, {len(pages)} pages: the cover and slides {SLIDES})')
