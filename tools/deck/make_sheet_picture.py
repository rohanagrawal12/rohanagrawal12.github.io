"""
Draws a picture of a club spreadsheet for slide 2 ("Opportunities are scattered."): a plain grid with column letters, row
numbers, a header row, the first rows of the club list and a few sheet tabs, like the spreadsheet a student has to open to
find a club.

The owner asked on 2026-12-02 for "images of the spreadsheet and the things from the newsletter". The only spreadsheet of
clubs that exists in the workspace is the owner's own club list (the file they gave Claude with the clubs, meeting times and
rooms), not a screenshot of the school's own "VHS Orgs spreadsheet" that the newsletter points to, so this picture is drawn
from the owner's list. It shows only five columns: the club, its category, when it meets, where and how to join. It never
shows the sponsor names or emails, and it says nothing about being the school's own sheet. If the owner sends a real
screenshot of the school's sheet (with teacher names and emails hidden), that picture replaces this one: save it as
news-sheet.png in the same folder.

The picture is made from the owner's file, so it is kept out of the repository (like the newsletter pictures made by
make_news_crops.py): nothing it draws is committed. Run it from the repository folder:

    python3 -I tools/deck/make_sheet_picture.py --xlsx "Opportunity_List_for_Developer.xlsx" --out tools/deck/news

It writes news-sheet.png (about 2500 x 1500 pixels) into the --out folder, and make_deck.py finds it there (--news).
Needs openpyxl and Playwright with Chromium, which are in the workspace.
"""
import argparse, html, os, tempfile
import openpyxl
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('--xlsx', required=True, help='the club list spreadsheet (the sheet called School is used)')
ap.add_argument('--out', required=True, help='the folder for news-sheet.png (the same one make_deck.py gets with --news)')
ap.add_argument('--rows', type=int, default=15, help='how many clubs to show (the first ones in the sheet)')
ap.add_argument('--sheet', default='School', help='the name of the sheet that holds the clubs')
args = ap.parse_args()

COLUMNS = ('Name', 'Category', 'Meets / when', 'Location', 'Status')      # the headers of the owner's list; nothing else is shown
WIDTHS = (232, 110, 214, 128, 168)                                         # column widths in pixels
LETTERS = 'ABCDE'
TABS = ('School', 'Community', 'Explore')                                  # the tabs of the owner's workbook that hold lists

wb = openpyxl.load_workbook(args.xlsx, data_only=True)
ws = wb[args.sheet]
header = [c.value for c in ws[1]]
ix = [header.index(c) for c in COLUMNS]
rows = []
for r in ws.iter_rows(min_row=2, values_only=True):
    # a real club row has a name and a category (the sheet also holds notes under the list)
    if r[ix[0]] and r[ix[1]]:
        rows.append([str(r[i]) if r[i] is not None else '' for i in ix])
rows = rows[:args.rows]
assert rows, 'no club rows found'

GUTTER = 36
total = GUTTER + sum(WIDTHS)
cols = '<col style="width:%dpx">' % GUTTER + ''.join('<col style="width:%dpx">' % w for w in WIDTHS)
out = ['<tr class="letters"><th class="corner"></th>' + ''.join('<th>%s</th>' % c for c in LETTERS) + '</tr>',
       '<tr class="head"><th class="row">1</th>' + ''.join('<td>%s</td>' % html.escape(c) for c in COLUMNS) + '</tr>']
for n, r in enumerate(rows, start=2):
    out.append('<tr><th class="row">%d</th>' % n + ''.join('<td>%s</td>' % html.escape(c) for c in r) + '</tr>')
tabs = ''.join('<span class="tab%s">%s</span>' % (' on' if t == args.sheet else '', html.escape(t)) for t in TABS)
page = """<!doctype html><meta charset="utf-8"><style>
html,body{margin:0;background:#fff}
body{font:14px/1 'Liberation Sans',Arial,sans-serif;color:#202124;width:%dpx}
table{border-collapse:collapse;table-layout:fixed;width:%dpx}
td,th{border:1px solid #d3d6da;height:27px;padding:0 7px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;box-sizing:border-box}
th{background:#f1f3f4;font-weight:normal;color:#5f6368;text-align:center;padding:0}
tr.letters th{height:24px}
tr.head td{background:#f8f9fa;font-weight:bold}
.tabs{background:#f1f3f4;border:1px solid #d3d6da;border-top:0;height:34px;display:flex;align-items:flex-end;padding-left:%dpx;box-sizing:border-box}
.tab{padding:0 16px;height:28px;line-height:28px;color:#5f6368;font-size:14px}
.tab.on{background:#fff;color:#202124;font-weight:bold;border-bottom:3px solid #5f6368;box-sizing:border-box}
</style><table><colgroup>%s</colgroup>%s</table><div class="tabs">%s</div>""" % (total, total, GUTTER, cols, ''.join(out), tabs)

os.makedirs(args.out, exist_ok=True)
dst = os.path.join(args.out, 'news-sheet.png')
with tempfile.TemporaryDirectory() as tmp:
    src = os.path.join(tmp, 'sheet.html')
    open(src, 'w', encoding='utf-8').write(page)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={'width': total, 'height': 200}, device_scale_factor=3)
        pg.goto('file://' + src)
        pg.screenshot(path=dst, full_page=True)
        b.close()
print('saved', dst)
