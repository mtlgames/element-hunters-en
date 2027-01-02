"""fonts.py: English versions of the game's NFTR fonts (proportional letters, missing punctuation).

Called by build.py. The glyph art is fonts/*.txt; docs/fonts.md has the sources.
"""
import functools
import re

from check_rom import ROOT
from nds_gfx import files
from nftr import Font, Glyph

SPACE = 4  # px; letters are 5 px of ink + 1 px of shadow + 1 px gap
LC12 = ("LC12.NFTR", "LC12_INFO.NFTR", "LC12_OPED.NFTR")
KANJI = "剣銃小大"  # still in the text (MessDeBug)


def read_art(path):
    """{char: (first row, [ink rows])}"""
    art, rows = {}, None
    for line in path.read_text("utf-8").splitlines():
        if line.startswith("= "):
            ch, first = line[2], int(line[3:])
            rows = []
            art[ch] = first, rows
        elif rows is not None and line:
            assert set(line) <= {"#", "."}, f"{path.name}: bad row {line!r}"
            rows.append(line)
    return art


def shadowed(first, ink, w, h):
    """Ink = 1, drop shadow (right, below, diagonal) = 2, as in the game's own glyphs."""
    rows = [[0] * w for _ in range(h)]
    dots = {(first + y, x) for y, row in enumerate(ink) for x, c in enumerate(row) if c == "#"}
    for y, x in dots:
        for dy, dx in ((0, 1), (1, 0), (1, 1)):
            rows[y + dy][x + dx] = 2
    for y, x in dots:
        rows[y][x] = 1
    return Glyph(rows, 1, max(map(len, ink)) + 1, max(map(len, ink)) + 2)


def ink_width(rows):
    return max((x + 1 for row in rows for x, v in enumerate(row) if v), default=0)


def english(data):
    """An LC12 font with proportional ASCII. New characters take the cells of kanji no English text uses, every other
    glyph stays. The file must not outgrow the Japanese one: LC12 is loaded at boot, and its size moves everything
    behind it on the heap, where cheat codes write (issue #1)."""
    font = Font(data)
    font.spare = [c for c in font.codes if 0x4E00 <= c < 0xA000 and chr(c) not in KANJI]
    for ch, (first, ink) in read_art(ROOT / "fonts" / "lc12_extra.txt").items():
        font.set(ch, shadowed(first, ink, font.w, font.h))
    for code in range(0x21, 0x7F):
        g = font.get(chr(code))
        if g and not chr(code).isdigit():  # digits stay 7 px each, so columns of numbers line up
            w = ink_width(g.rows)
            font.set(chr(code), Glyph(g.rows, 1, w, w + 1))
    font.set(" ", Glyph([[0] * font.w for _ in range(font.h)], 0, 0, SPACE))
    for wide in "＇［］":  # name-entry keys the Japanese fonts lack: the ASCII art centred in a full-width cell
        g = font.get(chr(ord(wide) - 0xFEE0))
        if g:
            font.set(wide, Glyph(g.rows, (13 - g.width) // 2, g.width, 13))
    return font.build().ljust(len(data), b"\0")


def latin_lc8(data):
    """LC8 (7x7, 1 bit, no shadow) with the Latin letters added; its katakana stay."""
    font = Font(data)
    for ch, (first, ink) in read_art(ROOT / "fonts" / "lc8_latin.txt").items():
        rows = [[0] * font.w for _ in range(font.h)]
        for y, row in enumerate(ink):
            for x, c in enumerate(row):
                rows[first + y][x] = int(c == "#")
        w = max(map(len, ink))
        font.set(ch, Glyph(rows, 1, w, w + 1))
    font.set(" ", Glyph([[0] * font.w for _ in range(font.h)], 0, 0, 3))
    return font.build()


BUILDERS = dict.fromkeys(LC12, english) | {"LC8.NFTR": latin_lc8}

# Widest value a variable can draw: 8 letters of a player name, a 3-character rank, 4 digits.
VARIABLES = {"player": 8 * 7, "rank": 3 * 7, "num": 4 * 7}
TAG = re.compile(r"\{([^{}:]+)(?::[0-9A-Fa-f]{4})?\}")


@functools.cache
def advances(name="LC12.NFTR"):
    font = Font(BUILDERS[name](files()[name]))
    return {chr(code): font.glyphs[i].advance for code, i in font.codes.items()}


def line_widths(text, name="LC12.NFTR"):
    """Pixel width of each {nl} line of a tagged string. A character the font lacks raises KeyError."""
    adv = advances(name)
    return [sum(VARIABLES.get(tag, 0) for tag in TAG.findall(line)) + sum(adv[c] for c in TAG.sub("", line))
            for line in text.split("{nl}")]


def patch(rom):
    for name, builder in BUILDERS.items():
        rom.setFileByName(name, builder(rom.getFileByName(name)))
