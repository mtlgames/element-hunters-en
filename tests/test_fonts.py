"""English fonts, box map and marker text."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
pytestmark = pytest.mark.skipif(not (ROOT / "rom/Element Hunters (Japan).nds").is_file(), reason="needs the dump")

ASCII = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def test_nftr_rebuild_keeps_every_glyph():
    from fonts import BUILDERS
    from nds_gfx import files
    from nftr import Font
    F = files()
    for name in BUILDERS:
        old = Font(F[name])
        new = Font(old.build())
        assert (new.codes, new.glyphs) == (old.codes, old.glyphs), name


def test_english_fonts_have_latin_and_keep_japanese():
    from fonts import BUILDERS
    from nds_gfx import files
    from nftr import Font
    F = files()
    for name, builder in BUILDERS.items():
        old, new = Font(F[name]), Font(builder(F[name]))
        for ch in ASCII + " !?'(),-./[]" + ("" if name == "LC8.NFTR" else "\"#$%&*+:;<=>_~é"):
            g = new.get(ch)
            assert g, f"{name} lacks {ch!r}"
            assert ch == " " or g.advance == 7 or g.advance == g.left + g.width, (name, ch)
        for code, i in old.codes.items():
            if code > 0xFF and (new.get(chr(code)) or not 0x4E00 <= code < 0xA000):  # some kanji gave up their cells
                assert new.get(chr(code)) == old.glyphs[i], (name, hex(code))


def test_cheat_code_addresses_stay():
    """Issue #1: a bigger LC12 or mission record moves the time, HP and rank that Action Replay codes write to."""
    import build
    import mess
    from code_patches import PATCHES
    from fonts import BUILDERS, KANJI, LC12
    from nds_gfx import files
    F = files()
    for name in LC12:
        assert len(BUILDERS[name](F[name])) == len(F[name]), name
    assert 0x0209CF3C not in {addr for addr, _, _ in PATCHES}  # the record's size
    for e in build.entries():
        text = e["en"] or e["jp"]
        assert not {c for c in text if 0x4E00 <= ord(c) < 0xA000} - set(KANJI), e["id"]
        if e["id"].startswith("MissionTxt:"):  # 16 more: the player's name
            assert len(mess.encode(text)) // 2 + 16 <= (191 if e["idx"] % 2 else 63), e["id"]


def test_line_widths():
    from fonts import line_widths
    assert line_widths("i{nl}00") == [3, 14]
    assert line_widths("{col12}i{/col}{page}") == [3]
    assert line_widths("{player}") == [56] and line_widths("{num:0002}") == [28]


def test_every_string_has_a_box_and_markers_fit():
    import boxmap
    import build
    import marker
    table = boxmap.boxes()
    for e in build.entries():
        if e["status"] == "data":
            continue
        g = boxmap.group(e)
        assert g in table, f"{e['id']}: no row for {g}"
        if g == "name_grid":  # a key types the character at its column: a short row would shift or lose keys
            assert len(e["en"]) == len(e["jp"]) == 11, e["id"]
        elif g not in ("menu_unit", "separator", "element_symbol", "count"):  # the marker keeps the Japanese there
            assert boxmap.lint(e, marker.text(e), table[g]) == [], e["id"]


def test_lint_catches_overflow():
    import boxmap
    table = boxmap.boxes()
    e = {"id": "MessMenu:0", "box": "menu_title"}
    assert boxmap.lint(e, "My Profile", table["button"]) == []
    assert "limit" in boxmap.lint(e, "W" * 40, table["button"])[0]
    assert "lines" in boxmap.lint(e, "a{nl}b", table["button"])[0]
    assert "characters" in boxmap.lint(e, "iiiiiiiii", table["name_default"])[0]
    assert "no glyph" in boxmap.lint(e, "\u4e00\u9fa0", table["button"])[0]
