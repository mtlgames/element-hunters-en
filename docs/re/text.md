# Text, pointers, fonts, free space

## Where text lives (verified: full decode of every file; UTF-16/SJIS scan of the rest)
All game text: 10 files `mess/*.dat` (NitroFS), ~4,850 Japanese strings of 6,508, ~96k characters.
No Japanese text in `Script_data/`, `bindata/`, arm9 (decompressed) or overlay 0 (scan hits are noise).

| File | Strings | Content |
|---|---|---|
| MessTalk | 2100 | NPC talk; speaker name is its own string |
| MessScenario | 1383 | story/tutorial scenes; speaker name is its own string |
| MessName | 886 | element, arms, ability, QEX names |
| MessDeBug | 759 | debug menu, charset strings (0-2), scene ids |
| MessOPED | 458 | opening, ending, credits (`▼` = page strings) |
| MessInfo | 238 | element descriptions (up to 15 lines) |
| MessMode | 236 | mode screens |
| MessMenu | 176 | menus, arms descriptions |
| MissionTxt | 168 | mission title + briefing pairs |
| MessEvent | 104 | system prompts |

## Container (verified: every string of all 10 files ends in 0x0000 exactly at the next offset; `tools/mess.py` byte-identical roundtrip in `tests/test_identity.py`)
- header: u32 `a`=0x0C, `b`, `c`
- `a..b`: u32 string offsets, in UTF-16 units from `c`
- `b..c`: u16 group table: first string index of each group (repeats = empty groups; may end in a zero pad)
- `c..end`: UTF-16LE strings, 0x0000-terminated. A 0x0000 can also be a control-code argument, so split by the offset
  table, never by terminator.

Files can grow: offsets are 32-bit, NitroFS is rebuilt. The group table is u16 string indices, unaffected by length.
Unverified: how Script_data refers to a string (presumably group + index, so keep string count and order).

## Control codes (verified: arm9 expander at `0x02008FF8` + full decode of all 6,508 strings)
Expander `0x02008FF8(mgr, r1 = UTF-16LE ptr)` handles `0x0000`, `0x0001`, `0x0002`, `0x0008`, `0x000E`; every other code passes through verbatim to the renderer. Across all 10 files: 0 unbalanced colour tags, 0 mid-string `0x000B`/`0x000F`, 0 unknown codes `< 0x20`, 0 ASCII `{`/`}`/`[`/`]`.

| Code | Args | Tag (`tools/mess.py`) | Seen / verified as |
|---|---|---|---|
| 0x0001 | 0 | `{num}` | 12×; formats integer at `mgr+0x1060` (slot 0) via `0x02017778` |
| 0x0002 | 1 | `{num:XXXX}` | 9× (args 1–3); formats integer at `mgr+0x1060+slot*8` via `0x02017778` |
| 0x0008 | 1 | `{player}` / `{rank}` / `{var:XXXX}` | 538× arg 0 (player name), 3× arg 1 (hunter rank via `0x02008FBC`); else falls back to player name |
| 0x000E | 1 | `{c0e:XXXX}` | 0× in `mess/*.dat`; skips 1 arg unit, emits empty string |
| 0x000A | 0 | `{nl}` | 4,597×; newline |
| 0x000B | 0 | `{page}` | 540×; end of message page (wait for button), always last before `0x0000` |
| 0x000F | 0 | `{prompt}` | 73×; end of prompt (yes/no?), always last before `0x0000` |
| 0x0012 | 0 | `{col12}` | 41×; colour start (buttons), balanced with `0x0010`; green (verified in-game) |
| 0x0014 | 0 | `{col14}` | 40×; colour start (key terms), balanced with `0x0010`; red (verified in-game) |
| 0x0010 | 0 | `{/col}` | 81×; colour end |

Full-width ！？ are ordinary characters (U+FF01, U+FF1F). Note: `MessTalk:2045` contains literal fullwidth `｛緑：ＬやＲボタン｝` (apparent authoring typo). `MessMode:164..183` hold the name-entry key grid: four pages (tabs `MessMode:187-190`) of 5 rows of 11 characters; a key types the character at its column (verified). On the first two pages column 0 of the top three rows is the ゛ ゜ 小 keys by position and types nothing whatever the string says (verified), so those stay blank. Pages 1 and 2 (164-173) are Latin in the English build; 174-183 are unchanged (marked `data`). `MessEvent.dat` has a non-monotonic tail `[22, 1]` in its group table, preserved verbatim.

## Fonts (NFTR; verified by parsing CMAP/CWDH; which screen uses which is a guess)
| File | Cell | Glyphs | ASCII present |
|---|---|---|---|
| LC12.NFTR | 12x12 2bpp | 656 | space " ' - / 0-9 = > ? A-Z _ a-z |
| LC12_INFO.NFTR | 12x12 2bpp | 542 | space ( ) + - / 0-9 = A-Z a-z |
| LC12_OPED.NFTR | 12x12 2bpp | 483 | space , - . / 0-9 A-Z a-z |
| LC8.NFTR | 7x7 1bpp | 69 | none (katakana) |

**The renderer reads the CWDH advances (verified in-game), so proportional English is a font edit only, no code.**
`tools/fonts.py` builds the English fonts: LC12* get proportional letters (digits stay 7 px) and the missing punctuation
(`fonts/lc12_extra.txt`), LC8 gets a Latin alphabet (`fonts/lc8_latin.txt`). Glyph pixels: 1 = ink, 2 = drop shadow.

- LC8 draws the element names beside the atomic number (bank, viewer, recipes) (verified). Other screens use the 12 px fonts.
- Menus draw letters 1 px tighter than the font says (`gap=-1` in `docs/boxes.tsv`) (measured).
- The dialogue box wraps by itself at the pixel width, mid-word, so breaks must be stored; after 3 lines it waits for a
  button and scrolls on, but the scrolled page cuts off the top pixels of its first line (verified). No Japanese message is
  longer than 3 lines, so the build splits longer English ones into pages (`mess.pages`): after `{page}` the game draws the
  text with the next id (`0x02008F94`). A split text stays one string with `{page}` inside; the routine is patched to read
  on in it while something follows `{page}` (`code_patches.py`, reading position `[box+0x4C]`).
- `{num}` is written by `0x02017778` in full-width digits; `tools/code_patches.py` calls its half-width twin
  `0x020177F4` instead (r2 value, [sp] digits, 0 = as many as needed).
- `{col12}` is green, `{col14}` red (verified).
- The player name holds 8 characters; a longer default name (`MessMode:191`) ends in a black screen (verified).
- The current mission's title and description are copied into a 0x680-byte heap record with 0x100 bytes for each (title
  `+0x480`, description `+0x580`; unchecked copy at `0x0209DB38`). More than 127 characters hangs the next screen change
  (verified). `tools/code_patches.py` moves the description to `+0x500`: title 63, description 191 characters, same record
  size (scripts.md, Heap and cheat codes). Everything else is drawn straight
  from the loaded file, which gets as much memory as it needs (verified: all files at 2-3 times their size).
- Mission info and report place the field after a label by its character count, not its width: count x 14 px (`0x02123EBC`,
  `0x021242E0`), x 12 (`0x021241DC`), x 7 (`0x021238F8`, `0x02124394`). A normal QEX hunt's target line has its own
  three sites (`0x021239BC` quote, `0x02123A1C`/`0x02123A2C` name). `tools/code_patches.py` sets the quote to 5 px and
  the names to 6 px (shot: mission info; the QEX-hunt line with the mission type forced); the two x 7 sites already fit.
  Strings come from `0x02008F70(mgr, group, index, file)`; file 4 = MessEvent, 8 = MessName.
- Name entry: each unselected key row (`MessMode:164-173`) is drawn as ONE string at a 21 px pitch, so keys must be
  full-width (13 px) glyphs; only the highlighted key is drawn alone. The append method `0x0211C484` (thumb, class of
  the keyboard) is patched to store half-width (FFxx -> ASCII, U+3000 and the Space key -> U+0020), on all four pages.
  The name field is one string too (16 px cells = 13 px glyph + 3): `0x0211C54E` (patched in) draws a full-width copy.
- Related name code: the blank check (`0x0211BBC0`), the blank-name default (length hardcoded at `0x0211BC3C`, = length
  of `MessMode:191`: change both together) and the default loader `0x0211B930` (length = bytes / 2, rounded up now).
- Box limits: `docs/boxes.tsv`, checked by `tools/boxmap.py`.

## Code
arm9 is BLZ-compressed (957,260 -> 1,605,176 bytes; `ndspy.codeCompression.decompress`; recompressing matches size and
decompresses identically, differing by 1 header byte at offset 957,252: 0x4C vs 0x49). One overlay (0), 4,896 bytes,
compressed (`ndspy` recompresses to 3,928 bytes). All 2,030 LZ10-compressed `2d/` files decompress identically after
`ndspy.lz10.compress` (15 byte-identical). Load address 0x02000000. No free-space search done: text grows inside NitroFS, so none is needed yet.
