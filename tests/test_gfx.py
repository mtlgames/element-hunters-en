"""tools/gfx.py: edits must not leak between cells or maps that share tiles, and the packed files must draw them."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import nds_gfx  # noqa: E402

FILES = nds_gfx.files()


def row(asset, surface, rect, text, fill="top", font="lc12b", ink="10"):
    return dict(zip(gfx.FIELDS, (asset, surface, rect, text, font, ink, "-", fill, "l")))


def colours(asset, which):
    return asset.image(asset.surface(which)).tobytes()


def test_cells_sharing_tiles_get_different_words():
    a, old = gfx.Asset(FILES, "upscreen_colony_indexOBJ"), gfx.Asset(FILES, "upscreen_colony_indexOBJ")
    gfx.draw_row(a, row("", "0", "8,2,49,18", "Lobby", "2"))
    gfx.draw_row(a, row("", "3", "8,2,34,18", "Lab", "2"))
    assert colours(a, 0) != colours(old, 0) and colours(a, 1) == colours(old, 1)
    assert gfx.reread(FILES, "upscreen_colony_indexOBJ", a) == []


def test_maps_sharing_a_sheet_only_use_letter_tiles():
    a = gfx.Asset(FILES, "savelord_upBG")
    before = list(a.tiles)
    gfx.draw_row(a, row("", "savelord_upBG02", "112,30,32,8", "Name", "row", "lc8", "14"))
    assert gfx.reread(FILES, "savelord_upBG", a) == []
    tiles, _ = a.repack_maps()
    shown = {e & 1023 for places in a.places.values() for e, _ in places}
    assert all(t in shown for t in range(len(tiles) // 64) if tiles[t * 64:t * 64 + 64] != before[t * 64:t * 64 + 64])


def test_map_drawn_with_a_sister_sheet_shows_the_same_words():
    """The profile screen draws labo_down_bg02_arms with the command menu's sheet."""
    assets, bad = gfx.edit(FILES, "panels")
    lab, menu = (assets[n].packed() for n in ("labo_down_bg", "command_menu_downBG"))
    shown = lab["2d/labo_down_bg02_arms.CNSC"]
    tiles = [nds_gfx.ncgr(p[f"2d/{n}.CNCG"])[0] for p, n in ((lab, "labo_down_bg"), (menu, "command_menu_downBG"))]
    for i in range(0x24, 0x24 + 32 * 24 * 2, 2):
        t = int.from_bytes(shown[i:i + 2], "little") & 1023
        assert tiles[0][t * 64:t * 64 + 64] == tiles[1][t * 64:t * 64 + 64]
    assert bad == []


def test_text_wider_than_its_rect_is_refused():
    with pytest.raises(ValueError, match="needs"):
        gfx.draw_row(gfx.Asset(FILES, "upscreen_colony_indexOBJ"), row("", "0", "8,2,20,18", "Lobby", "2"))
