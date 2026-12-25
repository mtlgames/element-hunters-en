"""code_patches.py: the arm9 changes of the English build. Each one names the original instruction, so a wrong ROM fails."""
import struct

# (address, original word, new word)
PATCHES = [
    # The current-mission record (constructor 0x0209CD04, pointer at 0x02188B6C) ends in two 0x100-byte slots: title at
    # +0x480, description at +0x580. A description over 127 characters ran into the next heap block and hung the next
    # screen change. The record grows from 0x680 to 0x900 bytes: room for 447 characters.
    (0x0209CF3C, 0xE3A00D1A, 0xE3A00D24),  # mov r0, #0x680 -> #0x900   allocation
    (0x0209CE34, 0xE3A02C02, 0xE3A02D12),  # mov r2, #0x200 -> #0x480   cleared at start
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
