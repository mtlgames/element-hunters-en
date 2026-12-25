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
            if code > 0xFF:
                assert new.get(chr(code)) == old.glyphs[i], (name, hex(code))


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
