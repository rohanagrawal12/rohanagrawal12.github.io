# Pitch deck tools

These scripts build the Bulletin pitch deck for the class (Swancoat 6.2.1, "Creating your slide deck"). The deck is an
ordinary PowerPoint file (`.pptx`) that Canva and Google Slides can open and edit. Nothing here is part of the website.

## The idea: several versions of every slide, and the owner picks

The owner asked for "multiple versions of each slide so I can decide which ones are best" (2026-11-30) and then for "more
options for every single slide" (2026-12-01). So `make_deck.py` knows 59 versions, each named by its slide number and a
letter: 1A to 1F, 2A to 2F, 3A to 3F, 4A to 4F, 5A to 5F, 6A to 6F, 7A to 7H, 8A to 8F and 9A to 9E, plus an extra slide
"How it started" (WA to WD) that goes right after slide 1 and shows the owner's three values: convenience, community,
future ("how it all started with my why values", 2026-12-01). The first round was A, B and C (slide 9: A and B); the second
round added D to F (slide 7: D to H, slide 9: C to E). The earlier letters never change, so a pick from an earlier round
still works.

Each version has a colour mode: `paper` (Ink on Paper), `ink` (white on Ink) or `red` (white on Pin Red). A slide uses **two**
of the three brand colours, never all three ("i dont need all 3 colors on every slide, as long as its clear what the colors
are"); across the deck all three show. The owner can ask for a colour change on any version (`--mode 3B=red`). A version
that shows a real picture of the app is marked "real screens" on the pick sheet (1C, 1D, WC, 3A, 3C, 3D, 3F, 4C, 4F, 5C, 6C,
7C, 7F, 8C, 8D, 9D): those are also the plan B when the school Wi-Fi blocks the site.

**Where things stand (2026-12-01).** Round 1 picks (Mon 21:13): 1A, 2B, 3C, 4A, 5C, 6C, 8C and 9A, and "for slide 7 say that
customers have positive feedback" (so slide 7 has no round 1 pick: 7D to 7H all say it; 7H uses the owner's own word
"customers", the others say "surveyed" and "testers" because nobody pays yet). Round 2 was sent on 2026-12-01: the pick sheet
`Bulletin-slide-pick-sheet-round-2.pdf` (the pick first, then the new versions, for every slide) and a draft deck
`Bulletin-pitch-deck-draft.pptx` with a PDF copy, built with `--pick 1A,WB,2B,3C,4A,5C,6C,7H,8C,9A` (the choices for slide 7
and the How it started slide are Claude's guess). **Waiting for the owner's answer** ("2E, 7D, WA", or "keep the draft"). Then:
build the final deck with their picks (`Bulletin-pitch-deck.pptx` and a PDF copy), make the script document's "On the slide"
lines match the picked versions, send both, and update the to-do page (task `pitch-pick`) and the notes in `CLAUDE.md`. The
deck is due Thursday, Dec 3 at 11:59 PM; pitches run Dec 4 to 11.

## What each file is

- `make_shots.py` takes real pictures of the app (phone size and computer size) with a headless browser. The page runs on a
  small local web server and the pretend Supabase from `tools/test/fake_sb.py` answers, so nothing touches the real project.
  The people on the pictures are made up: Alex Rivera (The Village School), Sam Lee (East High School, Denver) and Jo Kim.
  No number on a picture is invented: the lists, match levels and school search are the app's own.
- `mockups.py` puts a picture into a phone frame or a laptop frame (a soft shadow is part of the picture), so the frames
  look the same in Canva, Google Slides and PowerPoint.
- `make_deck.py` builds the slides. Each version is a function marked `@variant('2B', 'ink', 'one plain line about it')`
  (an optional `note=` adds one line to the speaker notes when that version is used: 4E says its bars are not to scale).
  Everything on a slide is a plain text box, shape or picture, so every word and colour can be changed in Canva. There are no
  charts, groups or SmartArt (Canva turns those into flat pictures or skips them). A plus or equals sign is a drawn shape,
  not a character, so it is not counted as a word. It writes `OUT.versions.json` (id, slide number, colour mode, the plain
  line, and whether it shows real screens) next to the `.pptx`, and a `parts/` folder of pictures it made on the way.
- `make_picksheet.py` makes the PDF the owner scrolls on a phone to choose: a cover that says what to do, then one page for
  each slide number with its versions stacked (a code box, the plain line, the colour name and "real screens"). With
  `--round2 --picks 1A,2B,...` it uses the round 2 cover and tags the owner's earlier picks "YOUR PICK" in red.
- `notes.json` has the speaker notes (the script lines), one entry for each slide number as text ("1" to "9") and "W" for the
  How it started slide. The script document ("Bulletin pitch: script framework", a Claude doc the owner reads) has the same
  lines; keep the two in step by hand. The notes never hold the owner's name.
- `img/` has `logo-tile.png`, which nothing uses now (the slides draw the logo from `assets/bulletin-logo.svg`, recoloured for
  each background). The QR code was removed on 2026-11-30: the owner said "if its a link to bulletin, remove it nobody will
  have phones".

The 18 pictures made by `make_shots.py` are about 4 MB together and go out of date whenever the look of the app changes,
so they are not kept in the repo. Make them again when you need them (it takes about a minute).

## How to run it

```
python3 tools/deck/make_shots.py tools/deck/shots
# every version, to choose from, and the pick sheet for round 1
python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-all-versions.pptx
python3 tools/deck/make_picksheet.py tools/deck/out/Bulletin-all-versions.pptx
# round 2: the owner's pick first, then the new versions, for each slide (W goes after slide 1)
python3 -I tools/deck/make_deck.py tools/deck/out/round2.pptx --pick 1A,1D,1E,1F,WA,WB,WC,WD,2B,2D,2E,2F,3C,3D,3E,3F,4A,4D,4E,4F,5C,5D,5E,5F,6C,6D,6E,6F,7D,7E,7F,7G,7H,8C,8D,8E,8F,9A,9C,9D,9E
python3 tools/deck/make_picksheet.py tools/deck/out/round2.pptx --round2 --picks 1A,2B,3C,4A,5C,6C,8C,9A
# the deck itself: only the picked versions, in this order (add --mode 3B=red to change a colour)
python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-pitch-deck.pptx --pick 1A,WB,2B,3C,4A,5C,6C,7H,8C,9A
soffice --headless --convert-to pdf --outdir tools/deck/out tools/deck/out/Bulletin-pitch-deck.pptx
```

`--shots DIR` says where the pictures are (the default is `tools/deck/shots`). It needs `python-pptx`, Pillow, Playwright
with Chromium, the Inter font (`/usr/share/fonts/opentype/inter/`), LibreOffice (`soffice`) and `pdftoppm` for the PDF copies
and the pick sheet. `tools/deck/shots` and `tools/deck/out` are output folders: do not commit them. Deck-only changes do not
touch `index.html`, so the 14 browser suites do not need to run again.

## Rules the script checks (keep them)

1. **10 words or fewer on every slide, and two colours at most.** The directions say "No more than 10 words per slide". It is
   a ceiling, not a target ("you dont have to hit all 10 words on every slide"). The script prints the words of each version
   with their count and the brand colours it found, and ends with a loud line if any slide is over or uses all three.
2. **No name on the deck.** The owner asked to keep his name off the slides. `NO_NAMES` is checked against the slides, the
   speaker notes, the picture descriptions and the file properties, and the script stops if it finds one. The speaker says
   the name out loud (the notes have a `[your name]` line for it).
3. **Only made-up people on the pictures.** Never use a photo of a real student or a stock photo of a person.
4. **Numbers come from the repo or from a source the notes name.** `counts()` reads the real totals from `index.html` and
   `data/schools/` and stops if the three original lists change. The slides use **157 opportunities** (98 school clubs and
   teams + 31 Houston + 28 online, the same number the About us page says; the whole app holds 214 entries, which no slide
   uses). The survey numbers are written by hand: **11 of 16** students struggle to find opportunities (8 yes + 3
   "sometimes"), **12 of 19** say Bulletin would help (plain yeses only; 4 more said maybe, 2 no, 1 blank), **63%** is that
   12 of 19 rounded, **8 classmates** tested the prototype (`docs/pitch-answers.md`). Two outside numbers: **15.5 million**
   US public high school students (NCES Fast Facts, https://nces.ed.gov/fastfacts/display.asp?id=372, public schools only,
   fall 2022) and **95%** of teens 13 to 17 who "have or have access to" a smartphone (Pew Research Center, Teens, Social
   Media and Technology 2024, 1,391 teens, surveyed Sept 18 to Oct 10, 2024), which the slide words as "95% smartphone
   access". Check any of them against the survey sheet and the sources in the script document before changing or reusing it.
5. **Honest status.** The partnership is an ask, not a deal. "Positive feedback" on slide 7 means what the owner's notes say:
   most of the 8 testers liked the phone design and the quiz, the top complaint was the quiz length (so it was shortened),
   and 12 of 19 surveyed said Bulletin would help. No percentage, quote, count or logo that cannot be shown is ever put on a
   slide, and the Admin page is never shown with made-up numbers. The funnel bars on 4E are not to scale (its note says so).
   There are no QR posters: they are not planned.
6. **Canva friendly.** The script ends with a check: no grouped objects, nothing off the slide, every picture has a
   description (alt text).

## Canva

Canva's PowerPoint import (canva.com/help/powerpoint-import) is a beta feature that works only on canva.com in a computer
browser. On the home page press **Upload**, pick the `.pptx`, then open the design. Fonts are matched where Canva can, so
Inter may be swapped for a close one. Canva may not show the speaker notes; the script document has the same lines.
