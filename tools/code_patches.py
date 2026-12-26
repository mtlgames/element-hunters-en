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
    # The same for a normal QEX hunt's target line: quote, QEX name, then '"x' and the count.
    (0x021239BC, 0xE3A0100E, 0xE3A01005),  # mov r1, #14 -> #5          the opening quote
    (0x02123A1C, 0xE3A0100E, 0xE3A01006),  # mov r1, #14 -> #6          QEX name
    (0x02123A2C, 0xE2400006, 0xE2400000),  # sub r0, r0, #6 -> #0       its tuck under the next glyph
    # The same on the mission counter (thumb), for a boss, a QEX hunt and an element.
    (0x020FB2CC, 0x8829220C, 0x88292206),  # movs r2, #12 -> #6         boss name
    (0x020FA550, 0x220C1C01, 0x22051C01),  # movs r2, #12 -> #5         the opening quote
    (0x020FA594, 0x88E8220C, 0x88E82206),  # movs r2, #12 -> #6         QEX name
    (0x020FA5D4, 0x88E8220C, 0x88E82209),  # movs r2, #12 -> #9         '"x', 17 px
    (0x020FA890, 0x80E8300C, 0x80E83005),  # adds r0, #12 -> #5         the opening quote
    (0x020FA8C8, 0x220C1C01, 0x22061C01),  # movs r2, #12 -> #6         element name
    # {num} in a text (expander 0x02008FF8) wrote full-width digits ("slot 0 ."): call the half-width twin 0x020177F4.
    (0x020091C0, 0xEB00396C, 0xEB00398B),  # bl 0x02017778 -> 0x020177F4
    (0x02009230, 0xEB003950, 0xEB00396F),
    # The mark after an arms name in a list: x = 74 + characters x 12.
    (0x020BB34C, 0x230C2002, 0x23062002),  # movs r3, #12 -> #6
    (0x021338C0, 0x435E260C, 0x435E2606),  # movs r6, #12 -> #6
    # Name entry. The keys are full-width (the keyboard row is one string at a 21 px pitch, so only 13 px glyphs line up);
    # the append method (thumb, 0x0211C484) stores them half-width: FFxx -> xx+0x20, U+3000 (also the Space key) -> U+0020.
    #   ldrh r1,[r4]; lsls r2,r1,#20; bne 1f; movs r1,#0x20; 1: lsrs r2,r1,#8; cmp r2,#0xFF; bne 2f
    #   lsls r1,#24; lsrs r1,#24; adds r1,#0x20; 2: strh r1,[r3]; count += 1
    (0x0211C4B0, 0x22005E2B, 0x005B5E2B),
    (0x0211C4B4, 0x005B56A1, 0x339418EB),
    (0x0211C4B8, 0x339418EB, 0x050A8821),
    (0x0211C4BC, 0x5E2B7019, 0x2120D100),
    (0x0211C4C0, 0x56612101, 0x2AFF0A0A),
    (0x0211C4C4, 0x1C5B005B, 0x0609D102),
    (0x0211C4C8, 0x339418EB, 0x31200E09),
    (0x0211C4CC, 0x5E297019, 0x5E298019),
    (0x0211C4D0, 0x86291C49, 0x86293101),
    (0x0211C4D4, 0x29085E29, 0x29082200),
    # The default-name loader (0x0211B930) counts bytes up to two zeros and halves: a half-width name ends in a zero
    # high byte, so "Ren" counted 2. Round up (r0 already points at the count): ldrh r0,[r0]; adds r0,#1.
    (0x0211B95C, 0x5E202030, 0x30018800),
    # OK on a blank name fills the default (MessMode:191) and sets the length to 2, the length of the Japanese one.
    (0x0211BC3C, 0x21021C28, 0x21031C28),  # movs r1, #2 -> #3         "Ren"
    # Its blank-name check looked for U+3000 or nothing; a space is U+0020 now.
    (0x0211BBC0, 0x2C00561C, 0x2C20561C),  # cmp r4, #0 -> #0x20        low byte
    (0x0211BBC8, 0xD0062930, 0xD0062900),  # cmp r1, #0x30 -> #0        high byte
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
