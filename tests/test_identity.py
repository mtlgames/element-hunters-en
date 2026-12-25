"""Identity build: unpack and repack the ROM and mess/*.dat tables byte-identically."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import mess  # noqa: E402

ORIG = ROOT / "rom" / "Element Hunters (Japan).nds"
pytestmark = pytest.mark.skipif(not ORIG.is_file(), reason="needs the dump")


def test_identity_build_matches_dump(tmp_path):
    orig = ORIG.read_bytes()
    out = tmp_path / "identity.nds"
    rebuilt = build.build(out_path=out, orig_path=ORIG, verify_rom=True)
    assert out.is_file()
    assert len(rebuilt) == len(orig)
    assert rebuilt == orig


def test_mess_containers_roundtrip():
    import ndspy.rom

    rom = ndspy.rom.NintendoDSRom(ORIG.read_bytes())
    count = 0
    for path, fid in build.iter_files(rom.filenames):
        if path.startswith("mess/") and path.endswith(".dat"):
            raw = bytes(rom.files[fid])
            strings, groups = mess.unpack(raw)
            assert mess.pack(strings, groups) == raw, path
            count += 1
    assert count == 10
