# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started. Last build: `build/element-hunters_en.nds` (identity, sha1 `6a259aa20f986bea90776ba20dc4118e999ca920`, smoke ok).
- **Done:** phases 0-1 (setup, recon). Phase 2 (debug tool): `tools/debug/`, 357/357 scenes from cold boot, string
  viewer; hooks in `docs/re/scripts.md`. No save editor: every scene is reached by warp. Phase 3 (identity build):
  `tools/ndsrom.py`, `tools/mess.py`, `tools/build.py`, `tests/test_identity.py` (byte-identical ROM and all 10
  `mess/*.dat` containers; 2,030/2,030 `2d/` LZ10 files and `arm9` BLZ decompress identically after recompression).
- **Next:** phase 4: extract all `mess/*.dat` strings (with control codes and `encode(decode())` roundtrip test).
- **Limits of the debug tool:**
  - Events/talk/bosses are called over the lobby or a mission map, not their own place: backgrounds and actors can differ.
  - About 21 short talk scripts (`tk*_n003/007/008/009` kind) show only the map in their proof shot (line probably
    gated on a flag). Cover their text with the string viewer.
  - Menus: only title, character maker, name entry and the info panel. Mission results, profile, equipment, save/load
    screens have no scene yet: add to `tools/debug/menus.txt` before phase 8.
  - Viewer strings with an embedded `0000` spill their tail into the next name slot.
  - A `regen.py` full run takes ~35 min at 6 jobs; `--resume` skips states newer than the ROM.
- **Seen so far:** game code BELJ (maker AF), 32 MB dump. Title is up by frame 600. Drawn-text suspects on the face
  picker: かおだち, 決定.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
