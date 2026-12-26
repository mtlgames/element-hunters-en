# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, not started. Last build: `build/element-hunters_en.nds` (sha1
  `83410fa18934cd0fd09d1610586a12d1716b4168`, smoke ok).
- **Done:** phases 0-8. Text: 6,508 entries in `script/*.json`, reviewed by batch and by chapter
  (`work/qa/story/d/rereview.py` and `verdicts.py` redo a chapter after a text change). Graphics: `gfx/*.tsv` drawn by
  `tools/gfx.py`; `tut1.tsv` and `tut3.tsv` are written by `gfx/gen_tut1.py` and `gen_tut3.py`: edit the script, not the table.
- **Phase 8 QA:** the tour (`tools/debug/qa_tour.py`: every dialogue text, menu text, menu route, scene, area card and
  boss card), the coverage of strings (`docs/text_unshown.tsv` = never drawn) and of pictures (`UNUSED` in
  `tools/phase8_check.py` = never loaded) are in `tools/phase8_check.py`.
- **The visual gate passes with a waiver for this build only** (`work/qa/phase8/manifest.tsv.waive`): the full tour ran on
  build `662a2bf1`; since then only MessTalk 471, 472 and 1995 changed (all other files compared identical), and the 3 sheets
  that show them were re-shot and reviewed. Any new build needs `qa_tour.py`, `qa_gate.py init`, and new verdicts for what
  changed; `qa_gate.py` dates a sheet by its file time, so run a full tour on the release candidate rather than waive again.
- **Next:** phase 9: `tools/release.py`, README placeholders, agent playtest of every chapter on the release candidate.
  Nobody has played the game through yet: QA so far reached scenes by warping.
- **Limits of the debug tool:**
  - Events, talks and bosses are called over the lobby or a mission map: backgrounds and actors can differ.
  - Talk scripts (`sc_tk*`) called that way show empty or garbled boxes, in the dump too; the viewer covers their text.
  - `box_load` ends in a black screen after "data has been loaded", in the dump too.
  - A full `regen.py` takes ~35 min at 6 jobs, a full tour ~70 min at 16; both redo only what is stale.
- **Limits in `docs/boxes.tsv`:** store line breaks (`{nl}`), the game wraps mid-word. Dialogue: 3 lines of 184 px, the third
  168 px; the build splits longer texts into pages. Default player name (`MessMode:191`): 8 characters at most.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
