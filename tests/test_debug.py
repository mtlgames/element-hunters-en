"""Debug tool: which scripts are maps, and the string viewer's string slicing."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
pytestmark = pytest.mark.skipif(not (ROOT / "rom/Element Hunters (Japan).nds").is_file(), reason="needs the dump")


def test_maps_and_calls():
    from gen_scenes import LOBBY, table
    names = ["SCM_TEST1", "sc_a00_s001", "sc_a00_visit", "sc_ev_010", "sc_blank"]
    assert table(names, {3: 45}) == {"sc_a00_s001": (1, None), "sc_a00_visit": (LOBBY, 2), "sc_ev_010": (45, 3)}


def test_units():
    from view import units
    body = "ab\0c\0".encode("utf-16le")
    data = struct.pack("<3I2I", 12, 20, 20, 0, 3) + body
    assert units(data, 0) == [97, 98] and units(data, 1) == [99]


def test_page_count():
    from view import PAGE, page_count
    assert page_count([97]) == 1 and page_count([97, 10, 97, 10, 97, 10, 97]) == 2
    assert page_count([97, 10, 97, PAGE, 98, 10, 98]) == 2


def test_picture_jobs(monkeypatch):
    import qa_tour
    monkeypatch.setattr(qa_tour, "PICTURES", {"boss": ("sc_x", (5,), "b1", ["b2", "b3", "b4", "b5", "b6"])})
    ids = {"b1.CNCG": 1, "scan_b1.CNCG": 2, "b2.CNCG": 3, "scan_b2.CNCG": 4, "b10.CNCG": 9}
    jobs = qa_tour.picture_jobs(ids)
    assert list(jobs) == ["pic_boss_0", "pic_boss_1"]  # four pictures a run
    assert jobs["pic_boss_0"] == ("sc_x", (5,), [{1: 3, 2: 4}, {}, {}, {}])


def test_every_changed_picture_must_open():
    from types import SimpleNamespace
    from phase8_check import unopened
    folder = SimpleNamespace(files=[], folders=[("2d", SimpleNamespace(files=["a.CNCG", "b.CNCG", "c.CNCG"], firstID=7, folders=[]))],
                             firstID=0)
    rom, orig = SimpleNamespace(filenames=folder, files={7: 1, 8: 1, 9: 0}), SimpleNamespace(files={7: 0, 8: 0, 9: 0})
    assert unopened(rom, orig, ["FILE 7 frame 3\nFILE 80 frame 4\n"]) == ["2d/b.CNCG"]
