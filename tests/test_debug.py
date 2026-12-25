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
