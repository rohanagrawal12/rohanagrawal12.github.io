# Pitch deck tools

These scripts build the Bulletin pitch deck for the class (Swancoat 6.2.1, "Creating your slide deck"). The deck is an
ordinary PowerPoint file (`.pptx`) that Canva and Google Slides can open and edit. Nothing here is part of the website.

## What each file is

- `make_shots.py` takes real pictures of the app (phone size and computer size) with a headless browser. The page runs on a
  small local web server and the pretend Supabase from `tools/test/fake_sb.py` answers, so nothing touches the real project.
  The people on the pictures are made up: Alex Rivera (The Village School), Sam Lee (East High School, Denver) and Jo Kim.
  No number on a picture is invented: the lists, match levels and school search are the app's own.
- `mockups.py` puts a picture into a phone frame or a laptop frame (a soft shadow is part of the picture), so the frames
  look the same in Canva, Google Slides and PowerPoint.
- `make_deck.py` builds the slides. Everything on a slide is a plain text box, shape or picture, so every word and colour
  can be changed in Canva. There are no charts, groups or SmartArt (Canva turns those into flat pictures or skips them).
  The speaker notes hold the script lines, and they match the script document.
- `img/` has the logo tile and the QR code (`qr-yourbulletin.png`, made from `qr-yourbulletin.tex` with the LaTeX `qrcode`
  package; it opens https://yourbulletin.tech).

The 18 pictures made by `make_shots.py` are about 4 MB together and go out of date whenever the look of the app changes,
so they are not kept in the repo. Make them again when you need them (it takes about a minute).

## How to run it

```
python3 tools/deck/make_shots.py tools/deck/shots
python3 -I tools/deck/make_deck.py tools/deck/shots tools/deck/out/Bulletin-pitch-deck.pptx
soffice --headless --convert-to pdf --outdir tools/deck/out tools/deck/out/Bulletin-pitch-deck.pptx
```

It needs `python-pptx`, Pillow, Playwright with Chromium, the Inter font (`/usr/share/fonts/opentype/inter/`) and
LibreOffice for the PDF copy. `tools/deck/shots` and `tools/deck/out` are output folders: do not commit them.

## Rules the script checks (keep them)

1. **10 words or fewer on every slide.** The directions say "No more than 10 words per slide". The script prints the
   words of each slide with their count, and ends with a loud warning line if any slide is over.
2. **No name on the deck.** The owner asked to keep his name off the slides. `NO_NAMES` is checked against the slides, the
   speaker notes, the picture descriptions and the file properties, and the script stops if it finds one. The speaker says
   the name out loud (the notes have a `[your name]` line for it).
3. **Only made-up people on the pictures.** Never use a photo of a real student or a stock photo of a person.
4. **Numbers come from the repo or from a source the script notes name.** `counts()` reads the real totals from
   `index.html` and `data/schools/` (98 school clubs, 31 Houston, 28 online, 37 chapters, 15 groups, 5 flyers, about 40,500
   schools and colleges), and stops if the three original lists change. The survey numbers (11 of 16, 12 of 19), the 8
   classmates who tested and the two outside numbers (15.5 million high schoolers, 95% of teens on phones) are written by
   hand: check them against the survey sheet and the sources in the script document before changing or reusing them.
5. **Honest status.** The partnership is an ask, not a deal. QR posters are "Next", not done. Never put an invented count,
   review or logo on a slide, and never show the Admin page with made-up numbers.
6. **Canva friendly.** The script ends with a check: no grouped objects, nothing off the slide, every picture has a
   description (alt text).

## Canva

Canva's PowerPoint import (canva.com/help/powerpoint-import) is a beta feature that works only on canva.com in a computer
browser. On the home page press **Upload**, pick the `.pptx`, then open the design. Fonts are matched where Canva can, so
Inter may be swapped for a close one. Canva may not show the speaker notes; the script document has the same lines.
