# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers for unattended runs (2026-12-25), not from a question about this game.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-25 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order, given name first |
| D2 | 2026-12-25 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-25 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-25 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first |
| D5 | 2026-12-25 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the Japanese logo only if there is no official English version |
| D6 | 2026-12-25 | Specs and plans | need approval, pre-approved | Pre-approved; every checkpoint too. Never create a GitHub release or change the repo's visibility |
| D7 | 2026-12-25 | Saves the user already has | - | None; reach scenes with the debug tool |
| D8 | 2026-12-25 | Review agent | - | `antigravity:gemini-4-neon-high` through the skill's `review_agent.py`; a harness prompt that names another wins |
| D9 | 2026-12-25 | Title logo (applying D5, agent's default) | redraw, keep | Keep the Japanese logo: no official English game release, and the logo already reads ELEMENTHUNTERS |
| D10 | 2026-12-25 | Creature and place names (agent's default) | translate both, romanise both, mix | QEX names stay romanised as in the anime (Dongu, Fuyunoryu); the five areas are translated (Azure Shore), since their archaic Japanese means nothing romanised. 改 = II, 真 = True on Arms |
| D11 | 2026-12-26 | Unit too wide for its box: 秒 on the play-time line, 36 px (agent's default) | "seconds" with an engine change, "sec" | "sec", like the "g" beside it: a unit symbol, not a shortened word |
| D16 | 2026-12-26 | Replaces D11: the profile's Combine field cut the "c" of "120 sec" (agent's default) | "s", engine change to narrow the digits | "s", the SI symbol for seconds, like the "g" beside it |
| D12 | 2026-12-26 | Name-entry pages (agent's default) | keep the kana pages, Latin pages | The two kana pages become `Aa` (all 52 letters) and `1/#` (digits, symbols); the original `a/1` and `A/1` pages stay. Keys are drawn full-width (the grid needs it); every page stores half-width (arm9 patch) |
| D14 | 2026-12-26 | English dialogue over 3 lines (agent's default) | let the box scroll, split into pages | Split at a sentence end or comma, by the build (`mess.pages`): the scrolled page cuts off the tops of its first line, and no Japanese message scrolls |
| D15 | 2026-12-26 | Mission box: 「name」 pieces around a fixed-width name (agent's default) | keep quotes, colons | `BQEX: Dongu`, `Main Element: Ca`: the game prints the name 6 px per letter, so a closing quote floated away from it |
| D13 | 2026-12-26 | Copyright line on `Prt_title`, `Prt_titleOBJ` (agent's default) | redraw, keep | Keep: it is the publisher's legal notice, like the logo beside it (D9) |
| D17 | 2026-12-27 | Publish after the human QA session | - | User: "all good ... publish then clean up": repo public, release v1.0 with the name-entry fix. Overrides D6 for this release only |
| D18 | 2026-12-27 | Title in the DS menu | leave Japanese, English | User approved fixing it and releasing v1.1: `Element Hunters` / `Bandai Namco Games` in all six language slots, nothing else in the game changed |
| D19 | 2027-01-02 | Issue #1, Action Replay codes | adjusted codes only, fix the patch | User approved releasing v1.2 once the full tour passes: the codes' addresses as in the Japanese game, and the header CRC-32 matched for cheat lists if it carries no risk. The user answers on GitHub themselves; the issue stays open until the player confirms |
