"""
Cuts the few pictures of the school newsletter that slides 2 and 5 of the pitch deck show (they are the school's own flyers and
sentences about clubs and service hours: the pictures of "the problem happening at the school").

The owner sent screenshots of the newsletter (the VHS Student Newsletter, Nov 30 to Dec 4, 2026). This cuts out only what is safe to
show: the "Get Involved" paragraph, two flyers (without their email address, QR code or teacher name) and the service hours
banner. Nothing with a student or staff name, an email address, a QR code or a code from the newsletter is cut out.

The pictures are NOT kept in the repository (they are the school's, and the repository is public): run this to make them again
from the screenshots, then give the folder to the deck with --news:

    python3 -I tools/deck/make_news_crops.py --orgs <screenshot with Get Involved> --flyers <screenshot with the two flyers> \\
        --hours <screenshot with the service hours banner> --out <folder>
    python3 -I tools/deck/make_deck.py out.pptx --shots <shots> --news <folder>

The boxes below are in pixels of the screenshots the owner sent on 2026-11-30 (about 1600 pixels wide).
"""
import argparse, os
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('--orgs', required=True, help='the screenshot of the Get Involved part (the VHS Orgs spreadsheet sentence)')
ap.add_argument('--flyers', required=True, help='the screenshot with The Focus Factory and Tech Drive flyers side by side')
ap.add_argument('--hours', required=True, help='the screenshot with the Graduation Service Hours Requirement banner')
ap.add_argument('--out', required=True, help='the folder to write the pictures to')
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)

CROPS = [
    # (output name, screenshot, box = left, top, right, bottom, white margin to add = left, top, right, bottom)
    # the newsletter's own background is white, so the added margin is not seen: it only keeps the last line of text off the edge
    ('news-orgs', args.orgs, (290, 338, 1395, 1114), (0, 0, 0, 36)),            # the Get Involved heading, the VHS Orgs logo and the spreadsheet sentence
    ('news-orgs-line', args.orgs, (290, 942, 1395, 1112), (14, 12, 14, 16)),    # only the sentence: "find its contact information in the VHS Orgs spreadsheet ..."
    ('news-focus', args.flyers, (311, 8, 809, 580), (0, 0, 0, 0)),              # The Focus Factory, cut above its contact email and QR code
    ('news-tech', args.flyers, (869, 8, 1365, 535), (0, 0, 0, 0)),              # Tech Drive, cut above the line with a teacher's name
    ('news-hours', args.hours, (326, 50, 1316, 234), (0, 0, 0, 0)),             # the graduation service hours banner (40, 60 and 80 hours)
]
for name, src, box, pad in CROPS:
    im = Image.open(src).convert('RGB').crop(box)
    if any(pad):
        wide = Image.new('RGB', (im.width + pad[0] + pad[2], im.height + pad[1] + pad[3]), (255, 255, 255))
        wide.paste(im, (pad[0], pad[1]))
        im = wide
    im.save(os.path.join(args.out, name + '.png'))
    print('wrote', name, im.width, 'x', im.height)
