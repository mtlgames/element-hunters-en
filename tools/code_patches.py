"""code_patches.py: the arm9 changes of the English build. Each one names the original instruction, so a wrong ROM fails."""
import struct

# (address, original word, new word)
PATCHES = [
    # The current-mission record (constructor 0x0209CD04, pointer at 0x02188B6C) ends in two 0x100-byte slots: title at
    # +0x480, description at +0x580. A description over 127 characters ran into the next heap block and hung the next
    # screen change. The record grows from 0x680 to 0x900 bytes: room for 447 characters.
    (0x0209CF3C, 0xE3A00D1A, 0xE3A00D24),  # mov r0, #0x680 -> #0x900   allocation
    (0x0209CE34, 0xE3A02C02, 0xE3A02D12),  # mov r2, #0x200 -> #0x480   cleared at start
    # Mission info and report put the field after a name by its character count x a full-width glyph; English names
    # are at most 6 px per character (lc12).
    (0x02123E64, 0xE280000E, 0xE2800005),  # add r0, r0, #14 -> #5      after the opening quote
    (0x02123EBC, 0xE3A0100E, 0xE3A01006),  # mov r1, #14 -> #6          attribute name
    (0x02123ECC, 0xE2400006, 0xE2400000),  # sub r0, r0, #6 -> #0       its tuck under the next glyph
    (0x021241DC, 0xE3A0100C, 0xE3A01006),  # mov r1, #12 -> #6          QEX name
    (0x021242E0, 0xE3A0100E, 0xE3A01006),  # mov r1, #14 -> #6          'Main Element "' (-10 stays: 74 px for 68)
]


def patch(rom):
    arm9 = rom.loadArm9()
    main = arm9.sections[0]
    for addr, old, new in PATCHES:
        at = addr - main.ramAddress
        found = struct.unpack_from("<I", main.data, at)[0]
        if found != old:
            raise ValueError(f"arm9 {addr:08X}: {found:08X}, expected {old:08X}")
        struct.pack_into("<I", main.data, at, new)
    rom.arm9 = arm9.save(compress=True)
