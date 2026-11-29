# Demo recording tools

These scripts record the screen demo (`assets/bulletin-demo.mp4` and `assets/bulletin-demo-30s.mp4`) straight from the live `index.html`, so the video always matches the current look of the site. Run them again after any visual change.

Needs: Node with Playwright and its Chromium, Python 3, and ffmpeg.

1. Record (about 95 seconds, writes JPEG frames and `stamps.json` with the time of each step; about 2,000 frames, a few hundred MB, so use a temporary folder and delete it afterwards). It follows the guest path of the current app: the first welcome page, Take the quiz, Continue as a guest, the quiz (the school search box is typed into and a school picked), Home, the School, Community and Explore tabs, one opened card, saving it and My Activities:
   `node tools/demo/record.js /tmp/frames`
2. Build the natural-speed master (1920x1080, 25 fps):
   `python3 tools/demo/compose.py /tmp/frames /tmp/master.mp4`
3. Cut the two versions:
   `python3 tools/demo/cut.py /tmp/frames /tmp/master.mp4 30 assets/bulletin-demo-30s.mp4`
   `python3 tools/demo/cut.py /tmp/frames /tmp/master.mp4 full assets/bulletin-demo.mp4`

Notes
- The page is 1280x720 at a real 1.5x scale, so frames are 1920x1080 and the layout is the normal desktop one. Zooming a 1920 page instead changes the layout, so do not.
- Native dropdowns are not clicked for real (they look wrong in recordings); the value is set after a pretend click.
- The first-login tour is marked as seen just before the matches show (`S.toured`), so its card does not cover Home.
- The school search needs the files in `data/schools/` (the script serves the repo folder, so they are there). The pointer is parked beside the page while the school name is typed, so it does not highlight rows in the list.
- `cut.py` renders each piece in its own ffmpeg run and then joins them: one pass over the whole master with 20 pieces was killed for running out of memory.
- The quiz answers are in `ANS` at the top of `record.js`. The 30 second timing table is `SEG30` in `cut.py` and follows the voiceover (the quiz and school search about 9 s, then Home, clubs, volunteer spots, programs, a card, save, My Activities; 30.6 s in all). The full version is about 53 s.
- The cursor is drawn by the page itself (an arrow that follows the same path as the real mouse).
