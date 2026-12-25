# Translator brief - Element Hunters (Nintendo DS, 2009)

You translate part of the Japanese script of Element Hunters into English for a fan patch. A bright sci-fi action game for
children: young hunters fight element-eating creatures (QEX) in a parallel world; warm, funny, sometimes sad.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents, and don't edit anything but your `.out.tsv` files.
Read files over ~4 KB in parts (Read with offset/limit, about 60 lines at a time); a whole read may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `glossary.md` - rulings, style rules and binding terms (`build/terms_<batch>.txt` lists the rows a batch uses).
3. `docs/synopsis.md` - the plot and the late reveals. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. Lines are in story order: use neighbours for context. The limit is the box:
pixels per line x lines (an average letter is 6 px, so 184px is about 30 letters); `+` = longer text scrolls on by itself.
A string that occurs several times in the same box is given once, so a scene may skip a line you have already translated.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`; no full-width characters
except `×` and `♪`, which stay. Don't add a tab or an empty line.

## Codes and line breaks
- `{nl}` is a line break. **Don't copy the Japanese breaks: write each message as running text and the tool breaks it
  at the box width.** Write `{nl}` yourself only where a break must fall (lists, a heading over a text, a blank line).
- Every other code must appear as often as in the Japanese: `{page}` and `{prompt}` at the very end of the string,
  `{player}`, `{num}`, `{rank}` (drawn by the game), `{col12}...{/col}` and `{col14}...{/col}` around the same words.
- `{player}` is a name the user types: no "a/an" before it. `{num}` can be 1: write "×{num}" or "Uses: {num}", never "{num}th".
- Dialogue (`184px x 3+`): aim for 3 lines, up to 5 when the meaning needs it.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id MessTalk:12`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible: each voice has its English devices in the style reference. Rough ぜ/ねえ, feminine かしら/わよ,
  Yua's Kansai dialect, Fifth's robot speech must not turn into neutral prose.
- Use names and terms exactly as in the glossary; never abbreviate to fit. If a line can't fit without losing meaning,
  shorten the phrasing first; if meaning would go, keep it and report `LONG: id`.
- Honorifics stay, hyphenated: "{player}-kun", "Rick-san". Given name first.
- Japanese that explains kanji readings in brackets (元素（げんそ）, 再生（さいせい）, 刃（は）) is only a reading aid: drop the bracket.
- `ダミー` strings: "Dummy". Kana screens (`あ`, `ア` tabs): `ABC`-style labels are the controller's job; translate the rest.
- System text: short, polite, no exclamation marks the Japanese doesn't have. "Do not turn off the power or remove the
  Game Card." is the fixed wording for でんげんを切ったり カードをぬいたり しないでください.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
