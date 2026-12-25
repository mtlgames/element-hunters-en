# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator, not started. Last build: `build/element-hunters_en.nds` (sha1
  `6996ee1c5472236d6b8d6b7035873abeb3d2afe6`, smoke ok).
- **Phase 7 done** (`tools/phase7_check.py`), its review findings fixed: polish list ticked, story pass `ok` on the new
  text, name entry keys aligned and stored half-width (`docs/re/text.md`), mission info (both target kinds) places names
  by 6 px per character, `tools/check.py` runs lint, widths and the built-ROM write test. The check compares NitroFS files and arm9 words
  (a rebuilt NitroFS makes `romdiff.py`'s byte ranges useless). `work/qa/story/d/rereview.py` and `verdicts.py` redo
  story reviews.
- **Done:** phases 0-5 (setup, recon, debug tool, identity build, extract, fonts and measured boxes). Phase 6 (translate):
  - Text: all 6,508 entries in `script/*.json`; 24 batch reviews and the story pass (22 chapters) have no open
    Critical/Important. Rulings D9-D11 in `docs/decisions.md`.
  - Graphics: `tools/gfx.py` draws `gfx/*.tsv` (9 groups) into the build. `gfx/tut1.tsv` and `tut3.tsv` are written by
    `gfx/gen_tut1.py` and `gen_tut3.py`: edit the script, not the table.
  - Seen in cold boots: title, character creation, name entry, lobby menu, profile, lab storage, mission counter, report,
    load, field HUD (Info/Scan/Combine).
- **Next:** phase 8: QA tour, visual verdicts (review agent), agent playtest later. Include a real normal QEX-hunt
  mission box (only checked with the mission type forced).
- **Not seen in the game yet (phase 8):** tutorial pictures, boss and area banners, battle guide, scan cards, the round
  Set/Scan/Cancel buttons, element-code screen, the results screen (the `result_*_dummy` pictures are kept Japanese as unused
  mock-ups; not proven). Five object sheets grew (colony, game_info, elebile_ver8, savelord, charamaking): watch for
  garbled neighbours.
- **Limits of the debug tool:**
  - Events/talk/bosses are called over the lobby or a mission map, not their own place: backgrounds and actors can differ.
  - Talk scripts (`sc_tk*`) called that way show empty or garbled boxes, in the dump too. Cover their text with the string
    viewer or by talking to the characters.
  - `box_load` ends in a black screen after "data has been loaded", in the dump too.
  - The teacher's help list (`MessTalk:2079-2098`) has no route; its buttons are the same kind as the lab's (`box_talk_button`).
  - Viewer strings with an embedded `0000` spill their tail into the next name slot.
  - A `regen.py` full run takes ~35 min at 6 jobs; `--resume` skips states newer than the ROM.
- **Limits in `docs/boxes.tsv`:** store line breaks (`{nl}`), the game wraps mid-word. Dialogue: 3 lines of 184 px, the third
  168 px. Default player name (`MessMode:191`): 8 characters at most.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
