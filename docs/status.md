# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, done: v1.0 (build sha1 `e605d46f59eeed65ac3a57c2a261cc23e9ddae0b`, D17) and v1.1 (build sha1
  `d3f89da25360095bc5077ce2eb7329ab338ce22c`, D18), both 2026-12-27. v1.1 differs from v1.0 only in the DS menu banner:
  `MENU_TITLE` in `tools/build.py`, 326 bytes with the banner's CRC.
- `tools/clean.py` deletes `work/qa/manifest.tsv.ok` and `work/qa/phase8/cover`, which `release.py` needs: after a clean,
  the next release needs the tour's runs again.
- **Done:** phases 0-9, agent playtest included (`docs/bugs.md`, all ruled). Text: 6,508 entries in `script/*.json`, reviewed by batch and by chapter
  (`work/qa/story/d/rereview.py` and `verdicts.py` redo a chapter after a text change). Graphics: `gfx/*.tsv` drawn by
  `tools/gfx.py`; `tut1.tsv` and `tut3.tsv` are written by `gfx/gen_tut1.py` and `gen_tut3.py`: edit the script, not the table.
- **Phase 8 QA:** the tour (`tools/debug/qa_tour.py`: every dialogue text, menu text, menu route, scene, area card and
  boss card), the coverage of strings (`docs/text_unshown.tsv` = never drawn) and of pictures (`UNUSED` in
  `tools/phase8_check.py` = never loaded) are in `tools/phase8_check.py`. Gate state: `work/qa/manifest.tsv`,
  `work/qa/verdicts/` (the harness checks that path).
- **After any new build:** `qa_tour.py`, `qa_gate.py init` (command in `tools/phase8_check.py`), `vqa.py` verdicts, then
  `release.py --version X.Y`. Reviewer flags on mid-sentence page breaks are the game's own (Japanese `{page}`).
- **Human QA** (2026-12-27, one report, `docs/bugs.md`): `humanqa.py serve --orca --play-arg=--strings=build/strings.tsv
  --play-arg=--hook=tools/debug/textlog.lua`. An arm9 change makes the whole tour stale: collect fixes, re-tour once.
- **v1.2** (2027-01-02, D19, build sha1 `d9fd72691b745878bfdb19716f4bcd030a3c401b`): issue #1, Action Replay codes hit their
  addresses again, and the header CRC-32 is the dump's, so cheat lists find the game (`docs/re/scripts.md`, Heap and cheat
  codes). Whole tour redone on this build. Issue #1 stays open until the player confirms.
- **Next:** player reports (GitHub issues). Nobody has played the game through: QA reached scenes by warping.
- **Limits of the debug tool:**
  - Events, talks and bosses are called over the lobby or a mission map: backgrounds and actors can differ.
  - Talk scripts (`sc_tk*`) called that way show empty or garbled boxes, in the dump too; the viewer covers their text.
  - `box_load` ends in a black screen after "data has been loaded", in the dump too.
  - A full `regen.py` takes ~35 min at 6 jobs, a full tour ~70 min at 16; both redo only what is stale.
- **Limits in `docs/boxes.tsv`:** store line breaks (`{nl}`), the game wraps mid-word. Dialogue: 3 lines of 184 px, the third
  168 px; the build splits longer texts into pages. Default player name (`MessMode:191`): 8 characters at most.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
