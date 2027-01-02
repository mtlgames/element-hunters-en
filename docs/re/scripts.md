# Scene scripts, warps, text expander

Addresses are arm9 (decompressed). **verified** = an exec hook there changed what the game did (tools/debug).

## Scene numbers (verified: warps)
`Script_data/*.bin` are opened by file ID through a u16 table at `0x0217ABEC` (388 entries: 34 `SCM_*` test scripts,
then `sc_*`). Scene number N = that index = `MessDeBug` string 235+N. No file names exist in arm9.

| Address | What (verified) |
|---|---|
| `0x0201D8E8` | change scene(engine, r1 = scene number) |
| `0x02018C04` | load script file (r0 = scene number) |
| `0x0201D950` | call a sub-script on the running scene(engine, r1 = scene number) |
| `0x0201DA9C` | engine per-frame tick |
| `0x0201DC3C` | execute opcode(engine, r1 = u16 opcode; group = op & 0xFF80); pc at engine+0x1C, args u16 LE |

- Only map scripts (`sc_aNN_sNNN`) draw on their own. Events, talk, bosses, tutorial and mission flow draw over a
  map; queued at map load they stay black (verified), called after the map is up they show (verified).
- `bindata/SJEvent{A..G}List.bin`: 12-byte records (script, map, door s8, s8, s16, flag s16, s16) checked at map
  load (`0x020AEC1C`) (verified for script and map).

## Text (verified: the viewer)
Every drawn message goes through the expander `0x02008FF8(mgr, r1 = UTF-16 pointer)`, which handles control codes
into a 0x400 buffer. Loaded `mess/*.dat` handles sit at `mgr+0x20+file*4`; file IDs at `0x0217A8F0`.

## Game modes (verified: swapping r1 starts the mode; `MODE n` in tools/debug/menus.txt)
Change mode `0x0201CF40(manager, r1 = mode, r2 = argument)`; next mode `0x021888A6`, current mode `0x021888A8` (s16).

| Mode | Screen | Mode | Screen |
|---|---|---|---|
| 3 | logos, then title | 15 | name entry |
| 4, 5 | title | 17 | tutorial picture |
| 6 | field | 20 (also 9, 16) | character maker |
| 10 | lab | 21 | element code |
| 12 | mission report | 22 | load / delete / save |
| 13 | wireless lobby (developer screen) | 23 | opening |
| 14 | mission select | 24 | ending, credits |
| | | 25 | wireless error |

1, 2, 7, 8, 11, 18, 19 and 26 stayed black from the title.

## Flags (verified: hooks)
`0x02018C78(r0 = struct whose first word is the bitmap, r1 = flag)` = is a flag set (tools/debug/flags.lua logs and sets
them; setting all of them turns the top screen black). START is tested at `0x0201D1xx`; a new game also locks it with bit 3
of the byte at `[0x021888C4] + 0x181` (warp.lua clears it).

## Save data in memory (verified: tools/debug/stress.lua fills it, the menus show it)
Pointer at `0x021888C4`. +0x16A player name (8 UTF-16 units); +0x1A0 Arms storage, 8 bytes a slot (u8 in use, u8 ability
bits, u16 resolve points, u16 element, u16 0); +0x4C0 element bank, 4 bytes an element (u8 found, u8 grams; getter
`0x020C39B4`). Made-up ability bits draw garbled icons, in the original too: leave them 0.
The mode argument of `0x0201CF40` is kept at `0x021888A4`. Mode 17 is a tutorial picture page, 21 the element code screen.

## Heap and cheat codes (verified: allocation logs of both games side by side, issue #1)
One first-fit heap (alloc `0x02154E28`, free `0x02154F30`, new `0x02008B90`). `0x02016E0C` loads a file into a block of its
size, so a file that stays loaded and grew, or a bigger record, moves every block after it. The published Action Replay
codes (libretro-database, usrcheat.dat; game `BELJ`) write to heap blocks at fixed addresses:

| Code | Japanese, and ours after v1.1 | v1.0, v1.1 | Block |
|---|---|---|---|
| Time 99'99"99 | `021E0270 21636300` | `021E05D0 21636300` | scene engine (`0x02019EF0`) |
| HP never decreases | `021EC480 003E8000` | `021ECA60 003E8000` | the player (`0x0201A268`), after the mission record |
| S Rank | `221A4741 00000005` | `221A4AA1 00000005` | made at boot, right after LC12.NFTR |
| Moon Jump | pointer at `0x021888E4` (static) | same | - |

So LC12.NFTR and the mission record keep their Japanese sizes (`tests/test_fonts.py`). Still moved: blocks above
`0x022A8580` on a mission map (`mess/*.dat` and LC8 are bigger), which no published code uses.
S Rank is the Hunter Rank in the save data (+0x181, 5 = S; the profile shows it). All three were seen on screen in the
Japanese game's places and, on v1.1, in the moved ones.
Cheat lists (usrcheat.dat) find the game by code + inverted CRC-32 of the header's first 0x200 bytes (source of NitroHax,
TWiLight Menu++, melonDS, DeSmuME): `9295793E` for the dump, `3E09591E` for v1.0 and v1.1. Since v1.2 `tools/ndsrom.py`
solves four bytes at 0x170 for it: reserved, outside the CRC-16, not copied to RAM (GBATEK); a loader that copies them anyway
puts them at `0x027FFF70`, which the game never reads (verified: no literal, no read in a run).

## Unverified
- Talk scripts (`sc_tk*`) called over a map show empty or garbled boxes, in the dump too: they read their strings on from a
  pointer the call does not set. Reach talk text by talking to the characters, or with the string viewer.
- The leftover debug menu (`MessDeBug` 19-37) is still in the ROM; how to open it was not looked for.
