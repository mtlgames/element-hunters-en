# Element Hunters English translation

Unofficial English fan translation of **Element Hunters** (エレメントハンター, Nintendo DS, Bandai Namco Games, 2009): the
source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story, tutorial and NPC dialogue | Translated |
| Menus, items, elements, missions, system messages | Translated (the debug menu stays Japanese) |
| Graphics with text | Translated (the title logo and copyright line stay) |
| Name entry | English letters, digits and symbols |
| Title in the DS menu | Translated (since v1.1) |
| Ending text and credits | Translated |
| Songs and any voice clips | Unchanged |

The published Action Replay codes for the Japanese game (Time, HP, S Rank) write to the right places since v1.2.

Tested in DeSmuME, mostly by warping to scenes, and the opening in melonDS. Not tested in DraStic or on a console. Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/element-hunters-en
cd element-hunters-en
# copy your dump to: rom/Element Hunters (Japan).nds
#   (33554432 bytes, SHA-1 6a259aa20f986bea90776ba20dc4118e999ca920; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/element-hunters_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Bandai Namco Games' and is included only so
the translation can be checked against it. Element Hunters is (c) Bandai Namco Games; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
