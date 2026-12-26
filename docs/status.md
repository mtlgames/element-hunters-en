# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator, in progress. Last build: `build/element-hunters_en.nds` (sha1
  `b724c4eae1c57c202aac9a814494d9398c0f19be`, smoke ok).
- **Done:** phases 0-7. Text: 6,508 entries in `script/*.json`, reviewed by batch and by chapter
  (`work/qa/story/d/rereview.py` and `verdicts.py` redo a chapter after a text change). Graphics: `gfx/*.tsv` drawn by
  `tools/gfx.py`; `tut1.tsv` and `tut3.tsv` are written by `gfx/gen_tut1.py` and `gen_tut3.py`: edit the script, not the table.
- **Phase 8 so far:** the tour (`tools/debug/qa_tour.py`: every dialogue text, menu text, menu route, scene, area card and
  boss card), the coverage of strings (`docs/text_unshown.tsv` = never drawn) and of pictures (`UNUSED` in
  `tools/phase8_check.py` = never loaded) are in `tools/phase8_check.py`.
- **Next:** finish the tour, then the visual verdicts (`qa_gate.py` options in the phase check's docstring).
- **Limits of the debug tool:**
  - Events, talks and bosses are called over the lobby or a mission map: backgrounds and actors can differ.
  - Talk scripts (`sc_tk*`) called that way show empty or garbled boxes, in the dump too; the viewer covers their text.
  - `box_load` ends in a black screen after "data has been loaded", in the dump too.
  - A full `regen.py` takes ~35 min at 6 jobs, a full tour ~70 min at 16; both redo only what is stale.
- **Limits in `docs/boxes.tsv`:** store line breaks (`{nl}`), the game wraps mid-word. Dialogue: 3 lines of 184 px, the third
  168 px; the build splits longer texts into pages. Default player name (`MessMode:191`): 8 characters at most.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
