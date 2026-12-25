# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check, not started. Last build: `build/element-hunters_en.nds` (all text and graphics in
  English, sha1 `24544bfbb6b35367a53a0262885e4657d1295c36`, smoke ok).
- **Done:** phases 0-5 (setup, recon, debug tool, identity build, extract, fonts and measured boxes). Phase 6 (translate):
  - Text: all 6,508 entries in `script/*.json`; 24 batch reviews and the story pass (22 chapters) have no open
    Critical/Important. Rulings D9-D11 in `docs/decisions.md`.
  - Graphics: `tools/gfx.py` draws `gfx/*.tsv` (9 groups) into the build. `gfx/tut1.tsv` and `tut3.tsv` are written by
    `gfx/gen_tut1.py` and `gen_tut3.py`: edit the script, not the table.
  - Seen in cold boots: title, character creation, name entry, lobby menu, profile, lab storage, mission counter, report,
    load, field HUD (Info/Scan/Combine).
- **Next:** phase 7:
  - `docs/polish.md`: 54 open `- [ ]` lines. A text change makes that chapter's story verdict stale, so apply all of them
    first (`batches.py fix`), then `batches.py chapters` and review only the changed chapters again.
  - Name entry: the keys are Latin now (D12), but they type full-width letters, 13 px each: a typed 8-letter name is
    ~104 px where the width lint counts 56 (the original `a/1` pages do the same). Turn them into half-width on input.
  - Mission info places the target after its label by character count (`BQEX " Dongu     "`; addresses in `docs/re/text.md`):
    narrow the factors.
  - `romdiff.py` ranges and the one-command phase-7 check.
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
