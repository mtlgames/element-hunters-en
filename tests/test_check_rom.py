"""check_rom accepts the listed dump and refuses any other."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402

NAME = "rom/Element Hunters (Japan).nds"


@pytest.mark.skipif(not (ROOT / NAME).is_file(), reason="needs the dump")
def test_dump_matches():
    check_rom.check()


def test_other_dump_refused(tmp_path, monkeypatch):
    (tmp_path / "rom").mkdir()
    (tmp_path / NAME).write_bytes(b"not the dump")
    monkeypatch.setattr(check_rom, "ROOT", tmp_path)
    with pytest.raises(SystemExit, match="Wrong revision"):
        check_rom.check(ROOT / "rom.sha1")
