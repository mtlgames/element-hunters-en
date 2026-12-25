# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started. Last build: `build/element-hunters_en.nds` (English fonts and code patch, no
  English text yet, sha1 `f38530adad325230884d745893ef486ad1365d11`, smoke ok).
- **Done:** phases 0-4 (setup, recon, debug tool, identity build, extract). Phase 5 (engine spike, marker build):
  - Fonts: the game reads per-letter widths, so proportional English is a font edit (`tools/fonts.py`, `fonts/`).
  - Code: one patch (`tools/code_patches.py`): the mission description buffer, which hung the game when overrun.
  - Boxes: `docs/boxes.tsv` (40 boxes, a shot each in `docs/re/boxes/`), gate `tools/boxmap.py`: every string mapped to
    a box, English checked in pixels, lines and glyphs. Marker build: `tools/build.py --marker`.
- **Next:** phase 6: glossary, `tools/batches.py` over `script/*.json` (fill `en`), and the graphics-text redraws beside it.
- **For the translators** (limits in `docs/boxes.tsv`):
  - Store line breaks (`{nl}`): the game wraps mid-word. Dialogue: 3 lines of 184 px (~30 letters), the third 168 px;
    longer text pages by itself every 3 lines, so a message may use more lines than the Japanese.
  - Speaker names 103 px (~17 letters). Element names 72 px in the small font.
  - Default player name (`MessMode:191`): 8 characters at most.
- **For phase 7:**
  - Mission info places the target after its label by character count (addresses in `docs/re/text.md`): narrow the factors.
  - The name entry grid types kana first; the tabs `MessMode:187-190` and grid strings decide which letters are offered.
- **Limits of the debug tool:**
  - Events/talk/bosses are called over the lobby or a mission map, not their own place: backgrounds and actors can differ.
  - Talk scripts (`sc_tk*`) called that way show empty or garbled boxes, in the dump too. Cover their text with the string
    viewer or by talking to the characters.
  - The teacher's help list (`MessTalk:2079-2098`) has no route; its buttons are the same kind as the lab's (`box_talk_button`).
  - Viewer strings with an embedded `0000` spill their tail into the next name slot.
  - A `regen.py` full run takes ~35 min at 6 jobs; `--resume` skips states newer than the ROM.
- **Seen so far:** game code BELJ (maker AF), 32 MB dump. Title is up by frame 600. Drawn-text suspects on the face
  picker: かおだち, 決定.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
