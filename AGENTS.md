# Element Hunters (Nintendo DS) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: the SKILL.md in the folder `python tools/skill.py` prints). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Setup:    `git config core.hooksPath tools/hooks` once per clone; `python -X utf8 tools/setup_check.py` proves the setup
- Build:    `python -X utf8 tools/build.py`        -> build/element-hunters_en.nds (from phase 3; checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint, side by side; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/smoke.py`  (cold boot of the build, or of the dump while there is no build)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" <rom> --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --debugger --frames 3600 --mash 60 --sheet` (scenes: `tools/debug/scenes.tsv`; never ask the user to play to a scene)
- Strings:  `python -X utf8 tools/debug/view.py MessTalk:1-20` (any string in the game's dialogue box)
- Boxes:    `python -X utf8 tools/boxmap.py` (width gate: `docs/boxes.tsv`); shots: `tools/build.py --marker --out work/marker.nds`, then `tools/debug/boxshots.py work/marker.nds work/qa/boxes`
- Text:     `python -X utf8 tools/batches.py lint|fit|fix|chapters` (fixes only through `fix FILE`); reviews: `tools/review.py`
- Graphics: `python -X utf8 tools/gfx.py draw GROUP` (rows in `gfx/<group>.tsv`; before/after in `gfx/out/`)
- Phase 6:  `python -X utf8 tools/translate_check.py` (lint, widths, story verdicts, graphics)
- QA tour:  `python -X utf8 tools/debug/qa_tour.py [GLOB..] [--jp] [--check] [--list]` (sheets in `work/qa/phase8/tour`; redoes only stale ones); menus: `tools/debug/menus.txt`, `lists.py`
- Phase 8:  `python -X utf8 tools/phase8_check.py` (build, smoke, tests, tour, verdicts, string and picture coverage)
- States:   `python -X utf8 tools/debug/regen.py [--resume]` (every scene; `gen_scenes.py` rewrites the list)
- Release:  `python -X utf8 tools/release.py` (from phase 9; patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Element Hunters (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/desmume/` (release `qa-6`, https://github.com/mtlgames/desmume/releases/download/qa-6/desmume-qa-219209b-win64.zip; gitignored; `fetch_emu.py desmume --version qa-6`). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (format set in phase 4). Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Unattended runs: the review agent is the one the harness prompt names (D8), run through the skill's `review_agent.py`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
