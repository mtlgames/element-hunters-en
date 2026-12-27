- emulator-qa.md: `scene_states.py regen` cannot pass `--debugger` to emu.py, and DeSmuME exec hooks miss under JIT; wrap `emu_run` (tools/debug/regen.py).
- emulator-qa.md: DeSmuME Lua `setregister("arm9.r15")` does nothing; to call a function, set r14 at a function's entry and fix the arguments in an exec hook at the target.
- emulator-qa.md: with `scene_states.py` there is no `--mash`: the warp's own route must press every confirm.
- platform-nds.md: NFTR text drawn by the NitroSDK canvas reads CWDH, so a proportional English font can be a font-file edit with no code. A new code must sit in the first CMAP block whose range holds it.
- platform-nds.md: the kanji 回 looks like a box in a box. Compare with the dump before calling a glyph missing.
- emulator-qa.md: emulator slots are shared machine-wide, so a job behind other repos queues for minutes. Never put a subprocess timeout around emu.py (it has its own); after a killed run, stop the orphans by PID.
- emulator-qa.md: a debug menu's list of modes (title, results, ending) points to a "current mode" word: dump RAM in 6-8 known screens, keep small words that differ in each, xref the writer, swap its argument.
- pipeline.md: a filled marker build also finds fixed text buffers: a short marker passed where the filled one hung at the next screen change (heap block after the buffer overwritten). Then build one ROM per text file to find the string.
- pipeline.md: fill marker lines to the measured limit and close them with "]": a bracket missing on screen disproves the limit. Routes need waits, because longer text takes longer to type.
- graphics.md: a survey that renders each tile sheet through the screen map of the same name misses words that only a second map shows (load panel). Also render each sheet's tiles that its map never uses, and every map without a sheet of its name.
- graphics.md: a screen map can be drawn with a sister sheet that holds the same tiles at the same numbers (profile = lab map + command-menu sheet). New tiles for a shared map must get the same numbers on every such sheet; only a cold boot showed it.
- graphics.md: full-screen 4-bit pictures with a palette bank per tile need colour matching per bank; a constant index changes colour at tile borders.
- pipeline.md: `dict.setdefault(key, expensive())` runs the call every time; re-reading a font per row that way made the build 4x slower.
- translation.md: filter work files by exact name: a glob meant to skip prompt files (`*prompt*`) also hid the chapter "screens_and_prompts" from the gate.
- pipeline.md: a harness on Windows may start a check with no valid stdin; `subprocess.run` that redirects only stdout then raises WinError 6. Pass `stdin=subprocess.DEVNULL` in every check script.
- pipeline.md: `batches.py pairs` prints a batch's own `bNNN.out.tsv`, not the merged script: a second review of a batch after `fix` judges stale English. Build the pairs file from the script instead.
- translation.md: the file-edit tool also drops trailing full-width blanks (U+3000) from a line: end fixed-length rows in a visible character.
- pipeline.md: NDS builds that rebuild NitroFS move every offset, so `romdiff.py` ranges can't gate them: compare files
  one by one and arm9 sections word by word.
- emulator-qa.md: vqa.py builds the EN|JP pairs one at a time before its first review call: 500 sheets take ~25 min. Start one
  vqa.py per few chunks instead of one for all.
- emulator-qa.md: `qa_gate.py init` stamps new sheets with the time of the init, so verdicts written before the first init never
  count: run init before the first review, not after.
- emulator-qa.md: a string viewer that shows every text in one box makes texts of a wider box look clipped: give each box kind its
  own screen (`tools/debug/lists.py`: swap the ids a menu asks for).
- emulator-qa.md: hooking "open file by number" (and swapping the number) shows every redrawn picture without a route to each one,
  and the log against the list of changed files proves none was missed.
- pipeline.md: a dialogue box that scrolls a fourth line may cut the scrolled line's top pixels; if the original never has four
  lines, split the text into pages in the build. "Next page" may mean "text with the next id", not "next string in the
  file": check a split text in its own scene. A viewer that swaps every text it is asked for hides that mistake.
- platform-nds.md: number placeholders may be written in full-width digits by a flag; look for the half-width twin function.
- platform-nds.md: a name-entry grid may bind keys by position (dakuten, small kana), so a replaced letter there shows but types nothing: press every key of the special column.
- graphics.md: a sprite with no palette file of its own name previews in greys, so ink can equal the ground in game (six room tabs came out blank): take the ink
  index from the original letters, and look at every such asset in a cold-boot shot before the review.
- emulator-qa.md: a string viewer must fail on a page without its "finished" mark (the page arrow): 43 of 2078 tiles had been
  shot a few letters early and most were passed. Rerun such a page slower than the unaided typing speed.
- emulator-qa.md: a full-screen contact sheet taller than ~1600 px gets shrunk by the review agent: 16 DS screens a sheet, not 20.
- emulator-qa.md: a viewer that takes one shot per page can miss a blinking page arrow (first string of a block): retry with
  the rows rotated and merge both passes (`tools/debug/qa_tour.py`).
- emulator-qa.md: a tour left running by a dead session fails every job with 0xC0000142 and can leave a corrupt PNG that
  crashes the next run: kill its process tree and delete that job's cover dir.
- pipeline.md (Release): `clean.py` deletes `manifest.tsv.ok` and the tour's cover logs, so `qa_gate.py check` and `textcover.py` fail
  on the next hotfix release although nothing they cover changed.
