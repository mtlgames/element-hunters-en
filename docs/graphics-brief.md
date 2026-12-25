# Graphics brief - Element Hunters (Nintendo DS)

You redraw Japanese text drawn as graphics (banners, plates, menu sheets, tutorial pictures) in English for a fan patch.
Work only on the groups named in your dispatch, one at a time in the order given, each one finished before the next.
Do all the drawing yourself; do not dispatch subagents.

## Read first
1. `work/gfx/<group>.txt` - your assets, what the survey read on them, and the English to use.
2. `python -X utf8 tools/gfx.py --help` and the pilot `gfx/headers.tsv` (result: `gfx/out/headers/`). You only write rows
   in a TSV; the tool clears the rect and sets the letters. Don't invent another way.
3. `glossary.md` - names and terms exactly as there (search it, it is long). Read files over ~4 KB in parts (offset/limit).

## You may write only
- `gfx/<group>.tsv`, `gfx/out/<group>/` (the tool writes it) and scratch files in `work/gfx/<group>/`. Don't edit
  `tools/`, the build, `glossary.md` or another group's files; don't run the build or an emulator; don't commit. If the
  tool can't do something you need, do every other row and describe the need in your report.

## How
- `gfx.py show ASSET` draws the original at 4x with cell numbers (add a surface, e.g. `5-8`, and `--grid` for 8 px lines).
  Then Read the PNG it prints. `gfx.py index ASSET SURFACE X,Y,W,H` prints the palette indices, to find the exact edge of
  the Japanese and the ink, outline and background indices. Measure with it; don't guess from the picture.
- Several cells that say the same get one row (`3-6`), but only if the text sits at the same place in each.
- The rect must cover every pixel of the Japanese (its outline, shadow and ruby too) and nothing that should stay.
  Words set in English go into a rect as wide as the free space around them allows.
- Fill: `top` when the words are objects of their own over a plate; an index on a flat ground; `row` on a ground that
  changes only from row to row; `near` over a photo or drawing. Leftover marks after `near`: split it into smaller rects.
- A small ruby line (kana over an English word) is only cleared: a row with empty text.
- Never write the last column empty: it is c, l or r even for a clearing row. Tabs between columns, 9 columns.

## Style
- Match the original's colour (ink index), outline (edge index) and place; the bold font for thick lettering, plain lc12
  for body text, lc8 for small print. lc8 letters need 8 rows, lc12 letters 11.
- Full words, no abbreviations. If the words can't fit, use the smaller font, then two lines, then a shorter wording with
  the same meaning, and report it.
- Title Case for buttons and labels, sentence case for sentences.

## Check
- `python -X utf8 tools/gfx.py draw <group>` must end with 0 errors. Read every PNG it wrote (original left, English
  right) and fix until each is right: every letter readable, nothing left of the Japanese, no damaged artwork around it.
- Look at small or dense ones enlarged: `python -X utf8 "$(python tools/skill.py)/scripts/sheet.py" --help` (`--crop`, `--zoom`).

## Report (your final message)
Per group: assets done, rows not done and why, new terms (`JP<TAB>EN`), tool changes you need. No other text.
