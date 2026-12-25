"""The phase-7 write check must see a change no build step makes."""
import sys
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
    assert phase7_check.stray_writes(orig, rom.save()) == ["arm7 changed"]
