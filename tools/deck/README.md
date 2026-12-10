# Pitch deck tools

These scripts build the Bulletin pitch deck for the class (Swancoat 6.2.1, "Creating your slide deck"). The deck is an
ordinary PowerPoint file (`.pptx`) that Canva and Google Slides can open and edit. Nothing here is part of the website.

## The idea: exactly 8 slides, several versions of each, and the owner picks

The class directions list eight things a deck has to say, in this order: (1) the business name, the logo and a hook that
includes your why, then you introduce yourself; (2) the problem and how you know it is one; (3) the solution: how it works,
how it meets a need, its value; (4) the target audience: demographic, geographic, psychographic and behavioral; (5) evidence of
demand; (6) the process and the roadblocks or fails; (7) how you reached out, made it available and talked with customers;
(8) the ask (what you need, why you need it, what it will accomplish), and then you finish your presentation. On Tue 2026-12-01
at 19:07 the owner said "i need each slide to be exact format of what is in the directinos, it has to answer what the thing
asks. incroporate that new slide into the amount im supposed to have", and at 19:15 "and still give optinos for every single
slide". So the deck is **exactly 8 slides in that order**. The owner's why (Convenience, Community, Future: "add somewhere how
it all started with my why values", 2026-12-01 10:12) is part of slide 1: there is no separate How it started slide and no Thank
you slide (you finish out loud after the ask; the closing lines are in the slide 8 notes). Every version of every slide shows
everything its item asks for: the `REQUIRE` table in `make_deck.py` lists it, the script prints "directions check" and says
which version leaves something out, and the pick sheet prints the same list at the top of each slide's page.

`make_deck.py` knows 41 versions, each named by its slide number and a letter: 1G to 1K, 2K to 2N, 3G to 3K, 4I, 4K, 4L and 4M to
4P, 5G, 5H, 5I and 5L to 5N, 6K to 6N, 7L to 7O, and 8A, 8D, 8F, 8G, 8H and 8J (until round 5 it knew 54; round 6 replaced the
versions of slides 2, 4, 5, 6 and 8, and round 7 took out 4J and added 4M to 4P, see below). Round 3 (Tue 2026-12-01, evening) took out or rewrote every older version
that left out something its slide has to show. Taken out then: 1A to 1F (no why), 3A to 3F (nothing about how it works), 4B,
4E, 4F, 6A to 6F (each showed only the steps or only the fixes), 7A to 7C, 7G, 7H, 8B and 8C, and slide 9 (9A to 9E) and the extra
slide WA to WD, which went with the Thank you and How it started slides. Round 4 (the same night, after the owner's 20:02
message) took out all of slide 7's older versions (7D, 7E, 7F, 7I, 7J, 7K: "the numbers arent impressive for slide 7") and added:
**2G to 2I** (slide 2 with real crops of the school newsletter, because "im pitching to students from my school"), **5G to 5K**
("we need a new idea for slide 5": the proof in four steps, the school's service hours rule, a bar of every answer),
**6L and 6M** (the owner's pick 6K with a word under every step and a real picture of the app: the home page or the school
search), **7L to 7O** (positive reviews, and from whom: most classmates, an IT professional, an engineer) and **8J** (8D with two
phones). Slide 8 then ended "More students join." and its older third line, "Passions, organized.", was gone ("passions,
organized makes no sense"). **Round 5** (Tue 21:07, sent again Wed 07:04) changed five slides, and took out 5D to 5F and 8E:
- **Slide 2** ("have the etxt match the problem shown in the images"): 2G to 2I each have a headline that says what their picture
  shows (the newsletter that sends you to a spreadsheet; flyers that come every week; the newsletter's own answer to "where are
  the clubs?"), and **2J** is new ("Flyers. Spreadsheets." with 69% of the surveyed students, two flyers and the newsletter's
  spreadsheet sentence).
- **Slide 5** ("the numbers out of 19 are NOT IMPRESSIVE, either express it as a percent or find some other way of showing people
  are interested"): every version now says percents (63% say it would help, 84% say yes or maybe, 21% brought up service hours),
  with "of 19 students" kept in small words so nobody reads it as 63% of the school. 5A to 5C and 5G to 5K were rewritten, and
  **5L** (63% in giant type with a bar) and **5M** (84% yes or maybe: a bar with the yeses solid and the maybes outlined) are new.
- **Slide 6** ("fill the slide a littleeee more"): every step has an icon, and 6L has a bigger laptop and 6M a phone with the
  school search.
- **Slide 7** ("7L, but say experianced angineer"): 7L to 7O say "an experienced engineer".
- **Slide 8** ("what is reach students. more students join. make into reach more students, help them build passions", "add the
  word nearby schools" and "i like 8d if you replace the text with what i said"): 8A, 8D, 8F, 8G and 8J read "Partner with
  Village, nearby schools. Reach more students. Build passions."; **8K** is 8D without Village and with "Help build
  passions."; 8H and 8I say the same without Village.

**Round 6** (Wed 2026-12-02, 07:32) changed slides 2 to 6 and 8 and added a small touch of orange. The owner wrote: "say
opportunities are scattered for slide 2, and then show images of the spreadsheet and the things from the newsletter.in slides
2-5, there could be a touch of orange somewhere. on slide 5, add some image. i dont like slide 4 the words on it, like make it so
the target audience is middle to high school students, people who wanna build on their passions, and who are in the US. slide 4
and 6 look too similar. make it partner with village & nearby schools on slide 8. make the stuff on slide 6 start with my
values, the 3, then a form, then feedback, fixes, website if possible, but i would like to see my values on it". The versions
went from 54 to 38 (the ones of slides 2, 4, 5, 6 and 8 that went are in git history, commit 3be2c71; slides 1 and 7 did not
change; the codes carry on, so a code is never used for two slides):
- **Slide 2** says "Opportunities are scattered." (2K to 2N). The pictures lie a little crooked around the slide like papers on a
  desk (`mockups.paper()`): a spreadsheet of clubs, two flyers and the school newsletter's sentence about the VHS Orgs
  spreadsheet, with "11 of 16 surveyed students struggle." 2K puts the pictures at the right, 2L spreads them across the slide,
  2M makes the spreadsheet big and 2N shows the 16 students with 11 in orange. **The spreadsheet picture is a drawing, not a
  screenshot of the school's sheet**: `make_sheet_picture.py` draws it from the owner's own club list (five columns, no sponsor
  names), because the school's "VHS Orgs spreadsheet" is not in the workspace. The notes tell the speaker to say "a club list
  like this one". A real screenshot with the teachers' names and emails hidden (to-do task `pitch-sheetpic`) replaces it: save it
  as `news-sheet.png` in the news folder and build again.
- **Orange** ("in slides 2-5, there could be a touch of orange somewhere"; then, at 09:24, "Make the orange match with the bulletin
  orange"): a small touch of orange on slides 2 to 5 only (the 11 in "11 of 16", a bar, the full stops of slide 3, one square on a
  map). The Bulletin orange is the red-orange of the logo's "your match" tile, which is Pin Red (D6452F): the first try used a
  different orange (D9650F on Paper, F28C28 on Ink) that did not match the logo, so the touch is Pin Red itself now. On an Ink or
  Paper slide that touch is not counted as a third colour. It is one setting to take out (`ORANGE_PAPER` and `ORANGE_INK` in
  `make_deck.py`: set both to `None`), or one version can be turned red with `--mode`. See rule 8.
- **Slide 3** (3G to 3K): the same versions, with every full stop in orange.
- **Slide 4** (4I to 4L): the owner's words, "Middle & high school students building passions in the US." 4I is the words in
  big type, 4J adds a map of the US with Texas in orange (a grid of squares, one for each state; taken out in round 7, see below),
  4K the school search on a phone that finds schools all over the US,
  and 4L names the four types (demographic, geographic, psychographic, behavioral) each with its answer. None of them looks like
  slide 6. **The quiz's grade list starts at 9th grade**, so a 7th grader cannot pick a grade yet: the slide 4 notes say "high
  school first, middle school next", and adding 6th to 8th grade would be a real website change (to-do task `quiz-middle`; the
  school lists have no middle schools).
- **Slide 5** (5G to 5I, 5L to 5N): every version has a real picture now (the app on a phone or a laptop, or the school's
  service hours banner in 5H). 5N is new: 63% and the live website on a laptop.
- **Slide 6** (6K to 6N): starts with the owner's three values (Convenience, Community, Future), then Form, Feedback, Fixes (Name,
  Quiz, Design) and Website. 6K to 6M are the steps that climb (6L with the home page, 6M with the School page), and 6N is a
  row of steps with arrows instead of a climb.
- **Slide 8** (8A, 8D, 8F, 8G, 8H, 8J): "Partner with Village & nearby schools. Reach more students. Build passions." The `&` is a
  symbol, not a word (the counter skips a token without a letter or digit), so slides 4 and 8 are ten words; the checker prints
  "(+1 symbol)" next to them and the owner was told that counted with the `&` they are eleven.

**Round 7** (Wed 2026-12-02, 12:19) answered the owner's picks in one message: "2k, 3h(make it a white background), try 4 again, i
would like 4j if the us model didnt look so ai, replace 5g with the 84 percent stat, 6L but make the thing on computer easy to
see, 8d". Read like this: slide 1 stays 1H and slide 7 stays 7L (set in round 5 and 4), and
- **Slide 2** is 2K.
- **Slide 3** is 3H "on a white background": 3H was Ink; it is Paper now (the light background the deck already has: Ink on
  Paper, F3F3F4, a very light gray). If pure white (FFFFFF) was meant, changing `PAPER` at the top of `make_deck.py` would turn
  every light slide pure white; white for 3H alone would need a small per-version setting. The owner was told that the deck's
  existing light background was used (not that it is very light gray, and not that pure white is possible: say so if they ask).
- **Slide 4** ("try 4 again, i would like 4j if the us model didnt look so ai"): 4J, the sentence and a map made of one square for
  each state, is gone. 4M to 4P are new and use a **real map of the United States** (`us_map.py`: the actual outlines of the 50
  states and Washington DC from the Census Bureau's boundary files, Albers projection, Alaska and Hawaii in two small boxes at the
  lower left, every state one quiet colour and Texas, where Bulletin started, in the Bulletin orange, thin see-through lines
  between the states). 4M is 4J's layout with the real map (the draft's guess), 4N has the sentence in two long lines on top and the
  map below, 4O a big dark map behind the sentence and 4P the map on the left and the sentence at the right. They all keep the
  owner's sentence and "Phone-first.". 4I, 4K and 4L are kept (a code from an older sheet still works). The grid map is gone
  from the code (`TILES` and `us_tiles`).
- **Slide 5** is 5G with "84%" in place of "63%": 84% is 16 of the 19 students who answered, **the 12 plain yeses and the 4 who said
  maybe**. The slide says "say Bulletin could help"; its note, the cover of the pick sheet and the owner's message say that the
  84% includes the maybes, and that the speaker says "of the 19 students I asked". 5L and 5N still say 63% (plain yeses only) and
  5M shows both with a bar.
- **Slide 6** is 6L ("but make the thing on computer easy to see"): the laptop is about 40% wider (6.2 inches), it shows a new
  picture (`desktop-matches`: the Home page's "Your top matches" in a 1000 by 625 window, so the names and the match levels come
  out about 1.4 times as big inside the laptop frame as the old whole-page picture did) and the steps are lower so it has room.
- **Slide 8** is 8D.
The draft deck, `Bulletin-pitch-deck-draft-6.pptx`, was built with `--pick 1H,2K,3H,4M,5G,6L,7L,8D` (the slides have 9, 9, 8, 10, 10,
10, 9 and 10 words; the checker prints "(+1 symbol)" next to slides 4 and 8). Slide 4 is the only slide the owner still has to
pick (4M to 4P), and the draft uses 4M.

The older versions are in git history (commits ac771c6, 515d950, 5cb5110, 3be2c71 and earlier; the round 6 versions of slides 3
and 4 and the squares map 4J are in commit 8ddffd2), so 2B, 2D, 4A and 4G, which the owner has seen or picked, are still exactly what
they saw.

Each version has a colour mode: `paper` (Ink on Paper), `ink` (white on Ink) or `red` (white on Pin Red). A slide uses **two**
of the three brand colours, never all three ("i dont need all 3 colors on every slide, as long as its clear what the colors
are"); across the deck all three show. The one exception is the small touch of the Bulletin orange on slides 2 to 5 (rule 8). The owner can ask for a colour change on any version (`--mode 3G=ink`). A version that
shows a real picture of the app is marked "real screens" on the pick sheet (1I, 3G, 3H, 3J, 3K, 4K, 5G, 5I, 5L, 5M, 5N, 6L, 6M, 7N,
8D, 8G, 8J): those are also the plan B when the school Wi-Fi blocks the site.

**Where things stand (2026-12-02, after round 9).** Round 1 picks (Mon 21:13): 1A, 2B, 3C, 4A, 5C, 6C, 8C and 9A, and "for slide 7 say
that customers have postive feedabck". Round 2 (Tue morning) added versions and the extra How it started slide. Round 3 (Tue
19:07 and 19:15: "each slide has to be the exact format of what is in the directions" and "still give options for every single
slide") made the deck exactly 8 slides in the order of the directions. Round 4 (Tue 20:02) set 1H and 3H and asked for the
newsletter pictures, a new slide 5 and slide 7's positive reviews; round 5 (Tue 21:07, sent again Wed 07:04) changed slides 2,
5, 6, 7 and 8 (percents, "experienced engineer", "Village, nearby schools"); the owner set 7L there too. **Round 6 (Wed 07:32)**
answered the message above with the changes listed above; the draft was `Bulletin-pitch-deck-draft-5.pptx` (sent again as
`Bulletin-pitch-deck-draft-5b.pptx` and `Bulletin-slide-pick-sheet-round-6b.pdf` after the owner's 09:24 message about the orange).
**Round 7 (Wed 12:19)** is described above. Sent at about 13:05: the pick sheet `Bulletin-slide-pick-sheet-round-7.pdf` (a cover
that says what changed and which slides are set, and one page for slide 4 with 4M to 4P) and a draft deck
`Bulletin-pitch-deck-draft-6.pptx` with a PDF copy, built with `--pick 1H,2K,3H,4M,5G,6L,7L,8D` (1H, 2K, 3H, 5G, 6L, 7L and 8D are
the owner's picks, with the changes asked for; 4M is Claude's guess). **Final picks (Wed 13:23).** The owner wrote: "remove phone first from slide 4, 4p. now give me the full presentation and script",
and, at 13:26, "but slide deck and script comes first". So slide 4 is **4P** with its "Phone-first." line taken off (the map on the
left, the sentence in the middle of the slide's height next to it), and the final deck is built with
`--pick 1H,2K,3H,4P,5G,6L,7L,8D --notes tools/deck/notes_final.json`. The directions list four audience types and the slide now shows
three of them (who, where and why), so `make_deck.py` has a `WAIVED` table (4P: the behavioral line of the directions check): the
check prints "left off on the owner's word" each time it runs instead of pretending the line is there, and the speaker says the
behavioral type out loud (the notes and the script say so). `notes_final.json` (new) has the speaker notes written for exactly these
eight versions (one entry for each slide, nothing about other versions, nothing that says "tell Claude"); `--notes` refuses a
`--pick` that is not its `_picks`. In it, the optional survey joke on slide 5 no longer quotes a student ("Two said no. I'm working on
them."): the earlier joke ("One said 'the worldwide web exists.'") could not be traced to the survey notes. Sent at about 13:35:
`Bulletin-pitch-deck.pptx` (eight slides with speaker notes) and `Bulletin-pitch-deck.pdf`; the words per slide are 9, 9, 8, 9 (+1
symbol), 10, 10, 9 and 10 (+1 symbol), the directions check passes (4P waived on the owner's word), and every slide was looked at
in the PDF. The script is the first tab ("Final script") of the script document, about 665 words (4½ to 5 minutes, 3¾ with the
cut list), also sent as a PDF; the old all-versions notes are its second tab ("Older notes (all versions)"). At 13:36 the owner asked
how to put the slides into Canva or Google Slides: answered in chat (Canva: **Upload** on the home page of canva.com in a computer
browser, beta, 300 MB for a .pptx; Google Slides: **File > Import slides > Upload**, or open it from Drive; Claude could not try
either, and neither help page says whether speaker notes carry over). Then: the owner imports it, checks every slide against the
PDF and hands it in by Thursday (to-do tasks `pitch-canva`, `pitch-numbers`, `pitch-submit`), and practises with the script
(`pitch-practice`); if they want "Phone-first." back, or another change, rebuild with the same command and send the new file. Also waiting: the
owner was asked to check with the two outside reviewers (to-do task `pitch-reviewers`) that they are fine with being mentioned,
and for one real sentence from each (add those sentences to the slide 7 notes and the script document when they come); an
optional step (`pitch-quotes`) asks for two or three real short answers students wrote (no names), from which a slide 5
version could be built; an optional step (`pitch-sheetpic`) asks for a real screenshot of the school's club spreadsheet for slide
2 (see above); and an optional decision (`quiz-middle`) about middle school and the quiz (see Slide 4 above). The deck is due
Thursday, Dec 3 at 11:59 PM; pitches run Dec 4 to 11.

**Round 9 (Wed 2026-12-02, 14:00 to evening): the last fixes before handing in.** The owner wrote from 14:01 to 14:07 that slide
6's middle boxes looked joined and "Form" ran down its box one letter at a time (after importing the deck), to keep the script as
it was with the questions at the bottom, to add "CEO of a business" to slide 7, to say that in the future Bulletin can help people
find jobs, and to make the script easy to paste into speaker notes; and at 17:31: "make slide 4 clearer that its branching out of
texas. make the slogan "Find your thing" clearer across the slides. remove the values from slide 1.dont mention students from slide
7, change it to ceo of business. mkae it so in my pitch, what bulletin does comes before explaining good things about it." The
final picks stay 1H, 2K, 3H, 4P, 5G, 6L, 7L, 8D. Changes in `make_deck.py` and `us_map.py`: **slide 6** (`stairs()`): each step is
a block with no text in it, its name is a separate one-line text box (`wrap=False`), the roadblock words (Name, Quiz, Design) have
their own box and the blocks are 0.2 inch apart, because text inside a shape was squeezed into stacked letters and the shapes ran
into each other when Canva imported the file (only LibreOffice's preview could be looked at here, not Canva). **Slide 4** (4P):
thin orange curved lines run from the middle of Texas to eight cities (`us_map.draw(..., branches=True)`: Seattle, San Francisco,
Denver, Minneapolis, Chicago, New York, Atlanta and Orlando, which are only examples, not partners) and the word "Texas" sits under
the state. **The slogan:** `tag()` added a small logo with "Find your thing." (a picture made by `tag_png()`) to slides 2 to 8
and the owner said "no bro" that evening, so **round 10 (below) took `tag()`, `tag_png()` and `TAG_H` out**; the slogan is big
type on slides 1 and 8 only. **Slide 1** (1H): the values and their icons are off the slide,
so `WAIVED` holds 1H's three "your why" lines (the directions ask slide 1 to include your why: the speaker says the three values
right after what Bulletin does, and slide 6 starts with them). **Slide 7** (7L to 7O): the classmates column became "CEO of
business" (a briefcase, new in `icon()`), so the slide shows three outside reviewers and no students; `WAIVED` holds their "who you
reached out to: students" line and `REQUIRE[7]` now asks for the CEO. The survey and the classmates are said out loud. **Notes and
script:** `notes_final.json` slides 1, 4, 7 and 8 were rewritten (slide 1: the hook, then what Bulletin does, then the why; slide 8
ends its ask with "And in the future, we can help people find jobs, too.", said as a plan, because Bulletin lists no jobs today and
no slide says so). The script document's "Final script" tab was edited in place, not rewritten (about 695 spoken words, about 5
minutes, about 4 with the cut list; a Q&A row "Will Bulletin help people find jobs?"), and `Bulletin-speaker-notes.txt` (plain
text, one block per slide, made from the same lines) was sent with the deck. Words per slide: 9, 9, 8, 10 (+1 symbol), 10, 10, 10,
10 (+1 symbol); the directions check passes with 4P, 1H and 7L to 7O waived on the owner's word; all eight slides were looked at in
the PDF. Honest flags: slide 6 is checked only in LibreOffice's preview; the slogan picture is a judgment call; the CEO is on slide
7 as a positive review on the owner's word only, so the owner has to ask for permission and one real sentence first (no name,
employer or company anywhere: this repository is public); the slide 4 cities are examples.

**Round 10 (Wed 2026-12-02, 17:54 to about 19:00): the slogan only at the start and the end, and slides 1 and 2 stop saying the
same thing.** The owner wrote: "no bro dont put find your thing at the start of every wbesite. make it so that its on the starting
and enging slides, and any other slogan, like the one on the last slide, is either gone, or in the case of the last slide,
replaced with find your thing." and, at 17:56, that the 98 clubs on slide 1 and the problem on slide 2 were "both expressing the
problem on the slide and in the scirpt", but "i do like the 98 clubs cuz of the ending connectino line". Their answer to the one
question asked: "the first slide shoyld be just logo and slogan, but second slide should be something like(in the script) there
are 98 clubs at are school, and most of them are scattered around. for example, (lists examples on slide 2 images). Most students
dont ene know where do you start. something like that .Then we can keep the tie in", and at 18:26: "make slide 2 look like
however suits this best, but i want all the images there still." The final picks stay 1H, 2K, 3H, 4P, 5G, 6L, 7L, 8D. Changes:
- **The slogan** is real type (not a picture) on slide 1 and slide 8 only. `tag()`, `tag_png()` and `TAG_H` are gone, and so is
  the `tag()` call in the build loop; slides 2 to 7 have no slogan. A `SLOGAN` constant holds the words.
- **Slide 1** (1H) is only the logo, a thin rule and "Find your thing." in big type: 3 words. It has no hook, so `WAIVED` holds
  1H's hook line next to the three "your why" lines. The hook is spoken: "What’s your thing?" (see `notes_final.json`).
- **Slide 2** (2K) says "98 clubs, scattered around." (`HEAD2K`; `HEAD2` "Opportunities are scattered." stays for 2L to 2N) with
  "11 of 16" in the Bulletin orange and "surveyed students struggle." under it, and all four pictures at the right as before (two
  flyers, the newsletter's sentence about the VHS Orgs spreadsheet, and the drawn spreadsheet). The 98 is The Village School's
  98 clubs (counted from the page's data). The script says that most of the students we asked (11 of 16, three of whom said
  "sometimes") don't know where to start, then the ending calls back to it: "Earlier I asked: 98 clubs, where do you start?
  [Pause.] Now you know."
- **Slide 8** (8D) is "Partner with Village & nearby schools." with a thin rule, the slogan "Find your thing." in big type and the
  phone picture. "Reach more students." and "Build passions." are not on the slide any more (the slogan replaced them, on the
  owner's word), so `WAIVED` holds 8D's "why you need it" and "what it will accomplish" lines and the speaker says both out loud
  (the notes and the script do). The other slide 8 versions (8A, 8F, 8G, 8H, 8J) are unchanged and still show them.
- **Notes and script**: `notes_final.json` slides 1, 2, 6 and 8 were rewritten (slide 6 says "the same three you said on slide 1";
  slide 8 says "Earlier I asked ..." and points at the slogan). The script document's "Final script" tab was edited in place: about
  706 spoken words, about 5 minutes (about 4 with the cut list), 13 pages as a PDF. `Bulletin-speaker-notes.txt` (made from the
  same lines, [brackets] are things to do, not to say) was made again.
- Words per slide: 3, 10, 8, 10 (+1 symbol), 10, 10, 10 and 8 (+1 symbol); the directions check passes with the waived lines
  printed; orange 10.1%, 0.7%, 0.8% and 2.0% of slides 2 to 5. Honest flags given to the owner: slide 1 has no hook on the slide
  (spoken only), slide 8 does not show the why and the result (spoken only), "most students don’t know where to start" is scoped
  in the script to the students asked, and the spreadsheet picture is still a drawing.

**Round 12 (asked Wed 2026-12-02 at 19:32 and 19:38, done Thu 2026-12-10 when the session came back): the logo on slides 7 and 8.**
The owner wrote "add the logo next to the slgoan on the last slide. add the logo at the bottom of slide 7 aswell" and, six minutes
later, "no like the shapes, not the word bulletin. make it just the shape for the last slide". The picks stay 1H, 2K, 3H, 4P, 5G,
6L, 7L, 8D. Changes (all in `make_deck.py`, plus one line of `notes_final.json`):
- **Slide 8** (8D): the four Bulletin tiles (the logo's shape, no word) sit to the left of "Find your thing." on one line under the
  rule, as tall as the capital letters of the slogan and level with them (`mark()`, `MARK_PAD`, `INTER_CAP`: the picture is made
  from `assets/bulletin-mark.svg` for Ink and `assets/bulletin-mark-white.svg` for the other colour, saved in the temporary folder
  by `mark_png()`), 0.62 in tall with a 0.3 in gap before the slogan, and the rule is as long as mark, gap and slogan together.
  The picture has alt text ("Bulletin logo mark: four tiles, one of them red") and is named "Logo mark".
- **Slide 7** (7L): the full logo (the tiles and the word) at the bottom right, on the same line as the web address, with its right
  edge on the margin (`logo(..., right=True, baseline=...)`: `LOGO_PAD_R`, `LOGO_BASE` and `INTER_ASCENT` line the logo's baseline up
  with the address's). It is the full logo because the owner's "just the shape" sentence said "for the last slide"; the owner was
  asked in one line whether slide 7 should be shapes only too.
- **Notes**: `notes_final.json` slide 8 says "Find your thing." is the big line at the bottom with the four Bulletin tiles next to it
  (point at it as you say it). The script document's Final script tab has the same words in its "On the slide" lines for slides 7
  and 8.
- Checks on the file that was sent: words per slide still 3, 10, 8, 10 (+1 symbol), 10, 10, 10 and 8 (+1 symbol) (a picture is not
  a word), two brand colours at most, orange only on slides 2 to 5, no name anywhere, the Canva check ok; slides 1 to 6 are
  pixel-identical to the deck sent at 19:37 on 2026-12-02, slide 7 differs only where the logo is, and slide 8 only where the shape and
  the rule are. Honest flags: not seen in Canva (the shapes are one picture, so they should stay put); slide 7 has the word and slide
  8 only the shape.

## What each file is

- `make_shots.py` takes real pictures of the app (phone size and computer size) with a headless browser. The page runs on a
  small local web server and the pretend Supabase from `tools/test/fake_sb.py` answers, so nothing touches the real project.
  The people on the pictures are made up: Alex Rivera (The Village School), Sam Lee (East High School, Denver) and Jo Kim.
  No number on a picture is invented: the lists, match levels and school search are the app's own. `desktop-matches` (round 7)
  is the Home page's "Your top matches" in a smaller computer window (1000 by 625, the only shot with its own size): on slide 6
  it is shown inside a laptop frame, and the smaller window makes the writing about 1.4 times as big there.
- `us_map.py` draws the map of the United States on slide 4 (4M to 4P) as a picture with a see-through background: the real
  outlines of the states from the Census Bureau's boundary files (US government data, public domain), Albers equal-area conic
  projection, Alaska and Hawaii in two small boxes at the lower left, every state one quiet colour and Texas in the Bulletin
  orange, thin see-through lines between the states, drawn three times as big and made smaller so the edges are smooth. **The map
  file is not in the repository** (640 KB, and the deck tools are not part of the website): it is `data/us-10m.json` of the open
  project vega-datasets (the same file the us-atlas project publishes). Get it with `git clone --depth 1 --filter=blob:none
  --sparse https://github.com/vega/vega-datasets` and then, inside that folder, `git sparse-checkout set --no-cone
  /data/us-10m.json` (the sandbox cannot reach raw.githubusercontent.com, but an anonymous `git clone` of a public GitHub
  repository works once the repository is attached with `add_repo`). Give its path to the deck with `--usmap`, or save it as
  `tools/deck/us-10m.json` (the default). `python3 -I tools/deck/us_map.py us-10m.json out.png` draws a test picture of the map
  on its own. Without the file, building the versions that need it (4M to 4P) stops with a plain message that says where to get it.
  `draw(..., branches=True)` (used by 4P) also draws thin curved lines in the Bulletin orange from the middle of Texas to eight
  cities, each ending in a dot, and leaves the place of Texas's southern tip in `draw.anchors`, so the word Texas can go under it.
- `mockups.py` puts a picture into a phone frame or a laptop frame (a soft shadow is part of the picture), so the frames
  look the same in Canva, Google Slides and PowerPoint. `paper()` makes a picture lie a little crooked with a soft shadow, like
  a sheet of paper on a desk (slide 2).
- `make_deck.py` builds the slides. Each version is a function marked `@variant('2B', 'ink', 'one plain line about it')`
  (an optional `note=` adds one line to the speaker notes when that version is used: 2K to 2N, 5G to 5N, 7L to 7O, 8D and 8J do).
  Everything on a slide is a plain text box, shape or picture, so every word and colour can be changed in Canva. There are no
  charts, groups or SmartArt (Canva turns those into flat pictures or skips them). A plus or equals sign is a drawn shape,
  not a character, so it is not counted as a word. It writes `OUT.versions.json` (id, slide number, colour mode, the plain
  line, and whether it shows real screens) next to the `.pptx`, and a `parts/` folder of pictures it made on the way.
- `make_picksheet.py` makes the PDF the owner scrolls on a phone to choose: a cover that says what to do and what changed,
  then one page for each slide with a box "This slide has to show" that lists what the directions ask, and its versions stacked
  (a code box, the plain line, the colour name and "real screens"). `--draft 1H,2G,...` marks the versions that are in the draft
  deck with a red code box and "IN THE DRAFT", and `--tags "2G=my guess;8D=your pick"` adds a few words after that tag.
  `--slides 2,3,4,5,6,8` gives pages only to the slides that still have to be chosen, `--skip 5A,5B` leaves versions off the sheet
  (they stay in the `.pptx`, so a code from an older sheet still works) and `--locked 1H,7L` shows the versions the owner has
  already picked small on the cover, with no page. The words on the cover (`CHANGED`) and the "what the directions say"
  lists (`JOBS`) are written for the current round: update them when you make a new sheet.
- `make_news_crops.py` cuts the five pictures of the school newsletter (the VHS Student Newsletter, Nov 30 to Dec 4, 2026)
  that versions 2K to 2N and 5H show: the Get Involved paragraph with its sentence about the VHS Orgs spreadsheet, the Focus
  Factory and Tech Drive flyers, and the Graduation Service Hours banner (40, 60 and 80 hours). It cuts only what is safe to show:
  no student or staff name, no email address, no QR code and no code. It takes the owner's screenshots (`--orgs`, `--flyers`,
  `--hours`, `--out`). The pictures are the school's and this repository is public, so they are **never committed**: make them
  again from the screenshots, and give the folder to the deck with `--news`. A version that uses one stops with a plain message
  if the folder or a picture is missing, so building every version needs the folder.
- `make_sheet_picture.py` draws the spreadsheet picture on slide 2 (`news-sheet.png`: a grid with column letters, row numbers, a
  header row, the first clubs of the owner's club list and three sheet tabs). It reads the owner's club list (`--xlsx`, the sheet
  called School), shows only five columns (Name, Category, Meets / when, Location, Status) and never a sponsor name or email.
  It is drawn from the owner's list, not from the school's own sheet. Like the newsletter pictures it is made from something
  that is not ours to publish, so it is **never committed**: run it into the news folder (`--out tools/deck/news`). A real
  screenshot of the school's sheet, with names and emails hidden, replaces it (same file name).
- `notes.json` has the speaker notes (the script lines), one entry for each slide number as text ("1" to "8"). The script
  document ("Bulletin pitch: script framework", a Claude doc the owner reads) has the same lines; keep the two in step by
  hand. The notes never hold the owner's name.
- `notes_final.json` (added 2026-12-02) has the speaker notes of the final deck: one entry for each slide, written for exactly the
  versions named in its `_picks` (1H, 2K, 3H, 4P, 5G, 6L, 7L, 8D), with nothing about other versions. `make_deck.py --notes
  notes_final.json` uses them instead of `notes.json`, and stops if `--pick` is not the same list. Change a pick and these notes
  have to be rewritten, or the deck has to be built without `--notes` (then it gets the notes of all the versions).
  Round 9 rewrote its slides 1, 4, 7 and 8 (see Round 9 above); `notes.json` got the same slide 7 and slide 8 text.
- `img/` has `logo-tile.png`, which nothing uses now (the slides draw the logo from `assets/bulletin-logo.svg`, recoloured for
  each background). The QR code was removed on 2026-11-30: the owner said "if its a link to bulletin, remove it nobody will
  have phones".

The 19 pictures made by `make_shots.py` are about 4 MB together and go out of date whenever the look of the app changes,
so they are not kept in the repo. Make them again when you need them (it takes about a minute). `tools/deck/us-10m.json`, the map
file for slide 4, is not kept in the repo either.

## How to run it

```
python3 tools/deck/make_shots.py tools/deck/shots
# the school newsletter pictures (needs the owner's screenshots; they are not in the repo)
python3 -I tools/deck/make_news_crops.py --orgs <screenshot> --flyers <screenshot> --hours <screenshot> --out tools/deck/news
# the spreadsheet picture on slide 2, drawn from the owner's club list (not committed; a real screenshot can replace it)
python3 -I tools/deck/make_sheet_picture.py --xlsx Opportunity_List_for_Developer.xlsx --out tools/deck/news
# the US map file for slide 4 (not in the repo; see us_map.py): save it as tools/deck/us-10m.json or pass --usmap <path>
git clone --depth 1 --filter=blob:none --sparse https://github.com/vega/vega-datasets ../vega-datasets
git -C ../vega-datasets sparse-checkout set --no-cone /data/us-10m.json
# every version, to choose from, and the pick sheet (round 7: the draft's versions are tagged; only slide 4 is still open, so only it gets a page)
python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-all-versions.pptx --news tools/deck/news --usmap ../vega-datasets/data/us-10m.json
python3 -I tools/deck/make_picksheet.py tools/deck/out/Bulletin-all-versions.pptx --draft 1H,2K,3H,4M,5G,6L,7L,8D --locked 1H,2K,3H,5G,6L,7L,8D --slides 4 --skip 4I,4K,4L --tags "4M=my guess: the layout of 4J with a real map;5G=your pick, with the 84%"
# the final deck: only the picked versions, exactly one for each of slides 1 to 8, in order, with the notes written for them (add --mode 7L=ink to change a colour)
python3 -I tools/deck/make_deck.py tools/deck/out/Bulletin-pitch-deck.pptx --news tools/deck/news --usmap ../vega-datasets/data/us-10m.json --pick 1H,2K,3H,4P,5G,6L,7L,8D --notes tools/deck/notes_final.json
soffice --headless --convert-to pdf --outdir tools/deck/out tools/deck/out/Bulletin-pitch-deck.pptx
```

`--shots DIR` says where the pictures of the app are (the default is `tools/deck/shots`) and `--news DIR` where the newsletter pictures are (the default is `tools/deck/news`). It needs `python-pptx`, Pillow, Playwright
with Chromium, the Inter font (`/usr/share/fonts/opentype/inter/`), LibreOffice (`soffice`) and `pdftoppm` for the PDF copies
and the pick sheet. `tools/deck/shots`, `tools/deck/news`, `tools/deck/out` and `tools/deck/us-10m.json` (the map file) are not part of the
repository: do not commit them. Deck-only changes do not
touch `index.html`, so the 14 browser suites do not need to run again.

## Rules the script checks (keep them)

1. **10 words or fewer on every slide, and two colours at most.** The directions say "No more than 10 words per slide". It is
   a ceiling, not a target ("you dont have to hit all 10 words on every slide"). The script prints the words of each version
   with their count and the brand colours it found, and ends with a loud line if any slide is over or uses all three. A token
   with no letter or digit (the `&` on slides 4 and 8) is a symbol and is not counted, and the script prints "(+1 symbol)" next
   to such a slide so the owner can be told what a teacher who counts it would get.
2. **No name on the deck.** The owner asked to keep their name off the slides. `NO_NAMES` is checked against the slides, the
   speaker notes, the picture descriptions and the file properties, and the script stops if it finds one. The speaker says
   the name out loud (the notes have a `[your name]` line for it).
3. **Only made-up people on the pictures.** Never use a photo of a real student or a stock photo of a person. The one place
   where real school material shows is the newsletter crops (`make_news_crops.py`): the school's own flyers and sentences, cut
   so that no student or staff name, email address, QR code or code is in them, and never committed. The spreadsheet picture
   on slide 2 (`make_sheet_picture.py`) is drawn from the owner's own club list with no sponsor names, is never committed, and
   is not presented as the school's own sheet.
4. **Numbers come from the repo or from a source the notes name.** `counts()` reads the real totals from `index.html` and
   `data/schools/` and stops if the three original lists change. The slides use **98 clubs** (slide 1's hook: the clubs and
   teams in the app for The Village School). **157 opportunities** (98 school clubs and teams + 31 Houston + 28 online, the
   same number the About us page says) is on no slide now; the notes use it when a judge asks. The whole app holds 214
   entries, which nothing uses. The survey numbers are written by hand (`docs/pitch-answers.md`). Since round 5 the owner said "the
   numbers out of 19 are NOT IMPRESSIVE", so slide 5 shows percents of the **19** students who answered "Do you feel like the
   app could help you in any way, and how?": **63%** said yes (12 of 19, plain yeses only), **84%** said yes or maybe (16 of 19:
   12 yes and 4 who said maybe or "if it ..."), **11%** said no (2 of 19; 1 blank was 5%) and **21%** mentioned service hours
   (4 of 19). On 2026-12-02 (round 7) the owner asked to "replace 5g with the 84 percent stat", so 5G shows **84%** ("say Bulletin
   could help"); its note and the pick sheet say that 84% includes the 4 maybes, the speaker says "of the 19 students I asked", and an
   honest answer to "how many said yes?" is 12 (63%). Slide 2 says **11 of 16** students who answered the problem question (8 yes + 3 "sometimes"; as a percent it
   is 69%, which no slide shows any more). **8 classmates** tested the prototype. A percent is always of the students who answered, so the slides keep "of 19
   students" in small words and the speaker never says "63% of students". The **40, 60 and 80 hours** (classes of 2027 and 2028, 2029, 2030) come from the Graduation
   Service Hours banner in the VHS Student Newsletter of Nov 30 to Dec 4, 2026. One outside number is said out loud and printed
   on no slide now: **95%** of teens 13 to 17 who "have or have access to" a smartphone (Pew Research Center, Teens, Social
   Media and Technology 2024, 1,391 teens, surveyed Sept 18 to Oct 10, 2024; the older 4A, taken out in round 6, printed it as
   "95% smartphone access"). The 15.5 million US public high school students (NCES Fast Facts, fall 2022) were on that
   old slide too and are in no speaker note now. The school count that the slide 4 notes give ("about 40,000 US schools and colleges":
   33,760 high schools and 6,737 colleges) comes from the app's own school lists (`data/schools/README.md`). Check any of them
   against the survey sheet and the sources in the script document before changing or reusing it.
5. **Honest status.** The partnership is an ask, not a deal. Slide 5 says "84% say Bulletin could help": that is 16 of the 19
   students who answered (12 said yes and 4 said maybe), so the speaker says "of the 19 students I asked"; the plain yeses are 12
   of 19, 63%. Slide 2's 11 of 16 counts 3 who said "sometimes". "Positive reviews" on slide 7 means what the people said: the
   slide names three outside reviewers (an IT professional, an experienced engineer and a CEO of business) and no students; the
   speaker also says the 19 surveyed and the 8 classmates who tried the prototype (most liked the phone design and the quiz, the
   top complaint was the quiz length, so it was shortened). The slide names neither a person nor an employer or a company, and
   neither does anything in this repository (it is public). The owner has to ask all three for permission and for one real sentence
   each (to-do task `pitch-reviewers`) before the speaker says more than that. No percentage, quote, count or logo that cannot be
   shown is ever put on a slide, and the Admin page is never shown with made-up numbers. Slide 8 is an ask for partnerships with
   Village and nearby schools, not a deal: no school has agreed, and nobody is asked for money; its last two lines, "Reach more
   students." and "Build passions." (on the slide in 8A, 8F, 8G, 8H and 8J; only said out loud with 8D, the final pick, whose
   slide ends on "Find your thing."), say why a partnership is wanted and what it would do, not a promise of a number. "In the
   future, we can help people find jobs" (said on slide 8, on no slide) is a plan: Bulletin lists no jobs today, so it is always
   said as "in the future". There are no QR posters: they are not planned.
6. **Canva friendly.** The script ends with a check: no grouped objects, nothing off the slide, every picture has a
   description (alt text).
7. **Every version answers what its slide asks, and the deck is exactly 8 slides.** `REQUIRE` in `make_deck.py` has, for each
   slide 1 to 8, the things the directions ask for and the words that show each one (for example slide 8: what you need,
   why you need it, what it will accomplish). The script prints "directions check" and ends with a loud line if a version
   leaves one out, and a deck made with `--pick` has to be slides 1 to 8, one each, in order. When you add or change a
   version, add its words so the check still means something, and keep the pick sheet's `JOBS` lists (in
   `make_picksheet.py`) in step. The one exception is `WAIVED` in `make_deck.py`: a line the owner asked to leave off a version (4P
   has no "Phone-first.", on the owner's word of 2026-12-02 at 13:23; 1H has no values and 7L to 7O no students, on the owner's
   word of 17:31 the same day; 1H has no hook and 8D no why or result, on the owner's words of 17:54 and 18:26). The check prints
   every waived line each time it runs, so nobody mistakes it for a mistake; do not add to it without the owner asking.
8. **Orange is the owner's exception, on slides 2 to 5 only.** The owner asked for "a touch of orange somewhere" in slides 2 to
   5 and then said "Make the orange match with the bulletin orange", so the orange (`ORANGE_PAPER` and `ORANGE_INK` in
   `make_deck.py`) is the red-orange of the logo's "your match" tile: Pin Red, D6452F. (The first try, D9650F on Paper and F28C28
   on Ink, did not match the logo.) A Pin Red touch on an Ink or Paper slide is the one thing rule 1 does not count as a third
   colour. A version of slides 2 to 5 has to have a touch of it, a version of any other slide has none, it is never used on a Pin
   Red slide (there the red is the background), and it is never more than 12% of a slide. It is only used for big type and
   shapes: Pin Red on Ink or Paper is about 4:1, enough for large type but not for small words. The script prints each slide's
   orange share and fails a version that breaks one of these. To remove it, set both constants to `None` (the check that wants a
   touch of orange then switches itself off), or turn a version red with `--mode`.

## Canva

Canva's PowerPoint import (canva.com/help/powerpoint-import) is a beta feature that works only on canva.com in a computer
browser. On the home page press **Upload**, pick the `.pptx`, then open the design. Fonts are matched where Canva can, so
Inter may be swapped for a close one. Canva's help page does not say whether speaker notes carry over, so the script document
has the same lines. (Canva's page, read 2026-12-02: limits of 300 MB for a .pptx and 300 slides, and charts, SmartArt, 3D objects
and WordArt are ignored; the deck has none of those.) Google Slides: **File > Import slides > Upload**, then pick the slides and press
**Import slides**, or upload the file to Drive and open it with Google Slides (Google's help page, read 2026-12-02). Neither has been
tried here.
