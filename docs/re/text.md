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
| 0x0012 | 0 | `{col12}` | 41×; colour start (buttons), balanced with `0x0010` (exact colour unverified) |
| 0x0014 | 0 | `{col14}` | 40×; colour start (key terms), balanced with `0x0010` (exact colour unverified) |
| 0x0010 | 0 | `{/col}` | 81×; colour end |

Full-width ！？ are ordinary characters (U+FF01, U+FF1F). Note: `MessTalk:2045` contains literal fullwidth `｛緑：ＬやＲボタン｝` (apparent authoring typo). `MessMode:164..183` hold the name-entry character grid (marked `data`). `MessEvent.dat` has a non-monotonic tail `[22, 1]` in its group table, preserved verbatim.

## Fonts (NFTR; verified by parsing CMAP/CWDH; which screen uses which is a guess)
| File | Cell | Glyphs | ASCII present |
|---|---|---|---|
| LC12.NFTR | 12x12 2bpp | 656 | space " ' - / 0-9 = > ? A-Z _ a-z |
| LC12_INFO.NFTR | 12x12 2bpp | 542 | space ( ) + - / 0-9 = A-Z a-z |
| LC12_OPED.NFTR | 12x12 2bpp | 483 | space , - . / 0-9 A-Z a-z |
| LC8.NFTR | 7x7 1bpp | 69 | none (katakana) |

ASCII glyphs all advance 7 px (`i` is 2 px wide, advances 7). Missing punctuation must be added. Unverified: whether the
renderer reads CWDH advances (if it does, proportional widths are a font-only edit). Longest Japanese lines: 17-19
characters in Talk/Scenario (12 px each), 3 lines per page.

## Code
arm9 is BLZ-compressed (957,260 -> 1,605,176 bytes; `ndspy.codeCompression.decompress`; recompressing matches size and
decompresses identically, differing by 1 header byte at offset 957,252: 0x4C vs 0x49). One overlay (0), 4,896 bytes,
compressed (`ndspy` recompresses to 3,928 bytes). All 2,030 LZ10-compressed `2d/` files decompress identically after
`ndspy.lz10.compress` (15 byte-identical). Load address 0x02000000. No free-space search done: text grows inside NitroFS, so none is needed yet.
