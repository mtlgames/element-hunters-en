# Visual-QA reviewer brief - Element Hunters

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/phase8/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- pixelated pictures of the emulator at 2x: the fonts are 12 px and 7 px high.

How this game's sheets are made (ids say which), and what follows from it:
- `say_*`: each line of the script is put into one event's dialogue box, one crop per page. The yellow speaker name
  is right; the portrait and the scene behind belong to that event and do NOT match the speaker: never an issue. "-" as
  the name means the line has no speaker (a system message). A longer line scrolls inside the box: the next crop then
  repeats two of its lines, as in the original. The last word of a sentence may stand alone on a line, as in the
  original. The box is 3 lines high; the player's name in these runs is "RenAAAAA" (8 letters, the longest allowed).
- In a pair the left half is English, the right half Japanese, in the same order, but English may take more pages, so
  crops drift apart further down. Compare by content, not by row.
- `list_*`: one menu screen with its texts swapped for each entry of a table, so the icon, the picture (a camera), the
  number 49, "Lv1" and the panel title at the top belong to another entry: never an issue. Some crops show the end of a
  scrolled panel and are empty, or cut a line at the panel's edge in mid-scroll: never an issue.
- "...!!" is three dots and two exclamation marks: the font's "!" ends in a dot like the ones before it. Not four dots.
- The weapon icon beside an Arms name touches the name's first letter, as in the original: never an issue while the letter
  can be read. The gap after a narrow name in the `BQEX:` and `Main Element:` lines comes from a fixed width per letter.
- The font's lower-case "j" has a small dot and a tail; it is not a capital. A boss's name after the red QEX stands where
  the original has it, so a short name sits left of the middle.
- A full dialogue line ends 1 px before the frame's right edge, as the Japanese lines do. Report it only when a letter is cut.
- "In" on the dial beside Info/Scan is the element symbol (indium) of the weapon the player holds, as in the original. The
  tiny HP/AT/DF/LE/WE lines on a boss's scan card are the original's own art, too small to read there as well.
- Name entry: the name has 8 cells; a name in half-width letters fills fewer of them, and the light gap between two cells
  shows behind a letter: not a stray pixel. Its keys are wide letters on purpose.
- Every digit has the same 7 px cell, so a "1" has room on both sides ("slot 1 ."): never an issue.
- `max_*`: a save with the largest possible numbers; "999:99" as the play time cannot happen in play.
- `list_prompt_*`, `list_save_*`: the game's messages in one real message box each; some are fragments the game puts
  between numbers or names (`Main Element:`), so they start or end in the middle: never an issue.
- `list_panel_*`: title, first line and body come from different screens: they need not match each other.
- `list_talkmenu_*`: buttons that are not selected are dark on purpose.
- `box_*`, `sc_*`: a route or a scene in time order. Scenes are called over another map, so the place can be wrong, and
  characters can stand still or overlap. Black halves are loading.
- In `sc_*`, a first line cut in half at the top of the box, with the other lines whole below it, is the scroll to the next
  page caught in motion (16 frames, the same on the Japanese ROM). Still report a line cut on the right or at the bottom.
- "QEX", "BQEX", "Arms", "Elebile", "Normaly", "MISSION-", "NEUTRINO SCAN" are correct as spelled. "sec", "g", "p", "Lv",
  "AT", "DF", "ATC", "DFC", "SP" are units and stat names.
- The title logo and the copyright line stay Japanese by decision.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
