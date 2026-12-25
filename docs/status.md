# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Last build: none yet.
- **Done:** phase 0 (setup). Phase 1 (recon): `docs/re/` (text in `mess/*.dat`, UTF-16; graphics survey; prior work).
- **Next:** phase 2: debug tool. `mess/MessDeBug.dat` holds scene ids and debug menu strings: look for the game's
  leftover debug menu in arm9 first. `Script_data/*.bin` are the scene scripts (names match the ids).
- **Seen so far:** game code BELJ (maker AF), 32 MB dump. Title is up by frame 600; Start then A starts a new game at the
  face/hair picker (`tools/routes/boot.txt`). That screen already has drawn-text suspects: かおだち, 決定.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
