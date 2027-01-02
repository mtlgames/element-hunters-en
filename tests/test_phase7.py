"""The phase-7 write check must see a change no build step makes."""
import struct
import sys
import zlib
from pathlib import Path

import ndspy.rom
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import build  # noqa: E402
import phase7_check  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ORIG_ROM.is_file(), reason="needs the original dump")


def test_stray_writes_are_reported():
    orig = build.ORIG_ROM.read_bytes()
    assert phase7_check.stray_writes(orig, orig) == []
    rom = ndspy.rom.NintendoDSRom(orig)
    rom.arm7 = bytes([rom.arm7[0] ^ 1]) + rom.arm7[1:]
    rom.iconBanner = rom.iconBanner[:0x20] + bytes([rom.iconBanner[0x20] ^ 1]) + rom.iconBanner[0x21:]  # the icon
    assert phase7_check.stray_writes(orig, rom.save()) == ["arm7 changed", "iconBanner changed"]


def test_english_build_writes_only_what_it_means_to(tmp_path):
    orig = build.ORIG_ROM.read_bytes()
    texts = {e["id"]: e["en"] for e in build.entries() if e["en"]}
    new = build.build(tmp_path / "en.nds", texts=texts)
    assert phase7_check.stray_writes(orig, new) == []
    # ndsrom.save's header invariants: same size, the word at 0x1000, the header CRC
    assert len(new) == len(orig)
    assert new[0x1000:0x1004] == orig[0x1000:0x1004]
    assert struct.unpack_from("<H", new, 0x15E)[0] == crc16(new[:0x15E])
    # cheat lists (usrcheat.dat) look the game up by the inverted CRC-32 of the first 0x200 bytes; nothing else may move for it
    assert zlib.crc32(new[:0x200]) ^ 0xFFFFFFFF == 0x9295793E
    assert {i for i in range(0x200) if new[i] != orig[i]} <= {*range(0x2C, 0x30), *range(0x80, 0x84), 0xBE, 0xBF, *range(0x170, 0x174)}
    # the DS menu title: English in all six slots, under the banner's own CRC
    banner = ndspy.rom.NintendoDSRom(new).iconBanner
    titles = {banner[at:at + 0x100].decode("utf-16le").rstrip("\0") for at in range(0x240, 0x840, 0x100)}
    assert titles == {build.MENU_TITLE}
    assert struct.unpack_from("<H", banner, 2)[0] == crc16(banner[0x20:0x840])


def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = crc >> 1 ^ (0xA001 if crc & 1 else 0)
    return crc
