"""code_patches.py: the arm9 changes of the English build. Each one names the original instruction, so a wrong ROM fails."""
import struct

# (address, original word, new word)
PATCHES = [
    # The current-mission record (constructor 0x0209CD04, pointer at 0x02188B6C) ends in two 0x100-byte slots: title at
    # +0x480, description at +0x580. A description over 127 characters ran into the next heap block and hung the next
    # screen change. The title's slot is cut to 0x80 bytes (63 characters), so the description gets 0x180 (191). The
    # record must keep its size: a bigger one moves the player's HP, where cheat codes write (issue #1).
    (0x0209D84C, 0xE0800401, 0xE0800381),  # add r0, r0, r1, lsl #8 -> #7   the getter all readers use
    (0x0209DB30, 0xE0870405, 0xE0870385),  # add r0, r7, r5, lsl #8 -> #7   copy
    (0x0209DB3C, 0xE08A0405, 0xE08A0385),  # add r0, sl, r5, lsl #8 -> #7   its end mark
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
    # After {page} the message box fetched the text with the next id (0x02008F94). A text longer than the box now holds
    # several pages (mess.pages): while something follows {page}, the box reads on from there. Its reading position is
    # [r9+0x4C]; the two "expand text (group, index)" routines in front are the same with fewer words, to make the room.
    (0x02008F48, 0xE92D4010, 0xE92D4001),  # push {r0, lr}              expand(mgr, group, index, file), kept as current
    (0x02008F4C, 0xE1A04000, 0xE080C103),  # add r12, r0, r3, lsl #2
    (0x02008F50, 0xE084C103, 0xE5803058),  # str r3, [r0, #0x58]
    (0x02008F54, 0xE5843058, 0xE59C3020),  # ldr r3, [r12, #0x20]
    (0x02008F58, 0xE59C3020, 0xEB0039D7),  # bl 0x020176BC
    (0x02008F5C, 0xEB0039D6, 0xE1A01000),  # mov r1, r0
    (0x02008F60, 0xE1A01000, 0xE8BD4001),  # pop {r0, lr}
    (0x02008F64, 0xE1A00004, 0xEA000023),  # b 0x02008FF8
    (0x02008F68, 0xEB000022, 0xE599104C),  # ldr r1, [r9, #0x4C]        next page: called by {page} only
    (0x02008F6C, 0xE8BD8010, 0xEA000006),  # b 0x02008F8C
    (0x02008F70, 0xE92D4010, 0xE92D4001),  # push {r0, lr}              expand(mgr, group, index, file)
    (0x02008F74, 0xE1A04000, 0xE0803103),  # add r3, r0, r3, lsl #2
    (0x02008F78, 0xE0843103, 0xE5933020),  # ldr r3, [r3, #0x20]
    (0x02008F7C, 0xE5933020, 0xEB0039C2),  # bl 0x0201768C
    (0x02008F80, 0xEB0039C1, 0xE1A01000),  # mov r1, r0
    (0x02008F84, 0xE1A01000, 0xE8BD4001),  # pop {r0, lr}
    (0x02008F88, 0xE1A00004, 0xEA00001A),  # b 0x02008FF8
    (0x02008F8C, 0xEB000019, 0xE1D120B0),  # ldrh r2, [r1]              next page, continued
    (0x02008F90, 0xE8BD8010, 0xE3520000),  # cmp r2, #0
    (0x02008F94, 0xE59FC00C, 0x11A00001),  # movne r0, r1
    (0x02008F98, 0xE8900006, 0x112FFF1E),  # bxne lr
    (0x02008F9C, 0xE5903058, 0xE8900006),  # ldm r0, {r1, r2}           nothing follows: the next id, as before
    (0x02008FA0, 0xE2822001, 0xE5903058),  # ldr r3, [r0, #0x58]
    (0x02008FA4, 0xE12FFF1C, 0xE2822001),  # add r2, r2, #1
    (0x02008FA8, 0x02008F48, 0xEAFFFFE6),  # b 0x02008F48
    (0x020255DC, 0xEBFF8E6C, 0xEBFF8E61),  # bl 0x02008F94 -> 0x02008F68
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
    # The name field is one string over 16 px cells (13 px glyph + 3), so it is drawn full-width: half-width letters, 3-7 px
    # wide, drifted off the cells. Four places cleared and drew the field with the same code (default fill, append, delete,
    # init); each now calls one routine at 0x0211C54E (r0 = keyboard), spread over the room that frees:
    #   push {r4,r5,lr}; sub sp,#0x24; ldr r4,[r0,#0x10]; adds r0,#0x94; add r1,sp,#0x10; b loop
    #   st: strh r2,[r1]; adds r1,#2; cmp r2,#0; bne loop; r0-r3 = (field, 0, 1, 1); bl draw
    #   loop (0x0211C4EA): ldrh r2,[r0]; adds r0,#2; r2 >= 0x80: st; r2 <= 0x20: r2 *= 0x180 (space -> U+3000, 0 -> 0)
    #     else r2 -= 0x120 (= + 0xFEE0); b st
    #   draw (0x0211CDBE): blx clear 0x0200C7A4; blx draw string 0x0200C85C(field, 0, 0, 11, 8, copy, 1, 1); return
    (0x0211BC10, 0x2201692C, 0xF0001C28),
    (0x0211BC14, 0x21001C20, 0xE010FC9C),
    (0x0211C4E0, 0x692CFA1B, 0x1C28FA1B),
    (0x0211C4E4, 0x1C202201, 0xF833F000),
    (0x0211C4E8, 0x1C132100, 0x8802E00F),
    (0x0211C4EC, 0xE95AF6F0, 0x09D33002),
    (0x0211C4F0, 0x90002008, 0x2A20D133),
    (0x0211C4F4, 0x21003594, 0x2360D803),
    (0x0211C4F8, 0x20019501, 0x0092435A),
    (0x0211C4FC, 0x90039002, 0x3AFFE02D),
    (0x0211C500, 0x1C0A1C20, 0xE02A3A21),
    (0x0211C544, 0x692CF9E9, 0x1C28F9E9),
    (0x0211C548, 0x1C202201, 0xF801F000),
    (0x0211C54C, 0x1C132100, 0xB530E00F),
    (0x0211C550, 0xE928F6F0, 0x6904B089),
    (0x0211C554, 0x90002008, 0xA9043094),
    (0x0211C558, 0x21003594, 0x800AE7C7),
    (0x0211C55C, 0x20019501, 0x2A003102),
    (0x0211C560, 0x90039002, 0x1C20D1C3),
    (0x0211C564, 0x1C0A1C20, 0x22012100),
    (0x0211C568, 0xF6F0230B, 0xF0002301),
    (0x0211C56C, 0x2000E978, 0x2000FC28),
    (0x0211CDB4, 0x6920EE9A, 0x1C20EE9A),
    (0x0211CDB8, 0x21002201, 0xFBC9F7FF),
    (0x0211CDBC, 0x900A1C13, 0xF6EFE106),
    (0x0211CDC0, 0xECF0F6EF, 0x2008ECF2),
    (0x0211CDC4, 0x90002008, 0xA8049000),
    (0x0211CDC8, 0x2100980E, 0x20019001),
    (0x0211CDCC, 0x20019001, 0x90039002),
    (0x0211CDD0, 0x90039002, 0x21001C20),
    (0x0211CDD4, 0x1C0A980A, 0x230B2200),
    (0x0211CDD8, 0xF6EF230B, 0xED40F6EF),
    (0x0211CDDC, 0xE0F5ED40, 0xBD30B009),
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
