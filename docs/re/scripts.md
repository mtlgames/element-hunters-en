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

## Unverified
The leftover debug menu (`MessDeBug` 19-37) is still in the ROM; how to open it was not looked for.
