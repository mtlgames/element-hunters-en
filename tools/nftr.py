"""nftr.py FONT_NAME CHARS   -- print glyphs of a font in the dump as pixel art ("." = 0, digits = 2bpp values).

Parse and rebuild NFTR (Nitro font) files. Glyphs are {char code: Glyph}; build() keeps the original glyph order and
the FNIF fields, and writes one ASCII map block, then the original table blocks, then one sorted scan block (NitroSDK
takes the first block whose range holds the code, so a new code must live in the block that owns its range).
"""
import struct
import sys
from dataclasses import dataclass


@dataclass
class Glyph:
    rows: list   # cell height rows of cell width pixel values
    left: int
    width: int
    advance: int


class Font:
    def __init__(self, data):
        self.data = bytes(data)
        d = self.data
        if d[:4] != b"RTFN":
            raise ValueError(f"not an NFTR: {d[:4]!r}")
        self.header = d[:16]
        head, blocks = struct.unpack_from("<HH", d, 12)
        self.finf, self.maps, widths, self.glyphs = None, [], {}, []
        o = head
        for _ in range(blocks):
            tag, size = d[o:o + 4], struct.unpack_from("<I", d, o + 4)[0]
            if tag == b"FNIF":
                self.finf = d[o:o + size]
            elif tag == b"PLGC":
                self.cglp = d[o + 8:o + 16]
                self.w, self.h, self.cell = struct.unpack_from("<BBH", d, o + 8)
                self.bpp = d[o + 14]
                self.n_cells = (size - 16) // self.cell
                self.cells = [d[o + 16 + i * self.cell:o + 16 + (i + 1) * self.cell] for i in range(self.n_cells)]
            elif tag == b"HDWC":
                a, b = struct.unpack_from("<HH", d, o + 8)
                for i in range(b - a + 1):
                    widths[a + i] = struct.unpack_from("<bBB", d, o + 16 + i * 3)
            elif tag == b"PAMC":
                self.maps.append(self._map(o))
            o += size
        self.glyphs = [Glyph(self._unpack(self.cells[i]), *widths[i]) for i in sorted(widths)]
        self.codes = {}
        for _, _, _, table in self.maps:
            for code, i in table.items():
                self.codes.setdefault(code, i)
        self.spare = []  # codes whose glyphs new characters may take

    def _map(self, o):
        a, b, kind = struct.unpack_from("<HHH", self.data, o + 8)
        p, table = o + 20, {}
        if kind == 0:
            first, = struct.unpack_from("<H", self.data, p)
            table = {c: first + c - a for c in range(a, b + 1)}
        elif kind == 1:
            for c in range(a, b + 1):
                i, = struct.unpack_from("<H", self.data, p + (c - a) * 2)
                if i != 0xFFFF:
                    table[c] = i
        else:
            n, = struct.unpack_from("<H", self.data, p)
            table = dict(struct.unpack_from("<HH", self.data, p + 2 + i * 4) for i in range(n))
        return a, b, kind, table

    def _unpack(self, cell):
        bits = int.from_bytes(cell, "big")
        total, mask = len(cell) * 8, (1 << self.bpp) - 1
        px = [(bits >> (total - self.bpp * (k + 1))) & mask for k in range(self.w * self.h)]
        return [px[y * self.w:(y + 1) * self.w] for y in range(self.h)]

    def _pack(self, rows):
        bits = 0
        for v in (v for row in rows for v in row):
            bits = bits << self.bpp | v
        return (bits << (self.cell * 8 - self.w * self.h * self.bpp)).to_bytes(self.cell, "big")

    def get(self, ch):
        i = self.codes.get(ord(ch))
        return None if i is None else self.glyphs[i]

    def set(self, ch, glyph):
        """Add a glyph, or replace the one the code already has (a glyph shared by two codes is split)."""
        code = ord(ch)
        i = self.codes.get(code)
        if i is not None and list(self.codes.values()).count(i) == 1:
            self.glyphs[i] = glyph
        elif self.spare:  # no glyph moves: FNIF names the fallback glyph by its number
            self.codes[code] = self.codes.pop(self.spare.pop(0))
            self.glyphs[self.codes[code]] = glyph
        else:
            self.codes[code] = len(self.glyphs)
            self.glyphs.append(glyph)

    def build(self):
        def block(tag, body):
            body += b"\0" * (-len(body) % 4)
            return tag + struct.pack("<I", len(body) + 8) + body

        left = dict(self.codes)
        plan = [(0x20, 0x7E)] + [(a, b) for a, b, kind, _ in self.maps if kind != 2 and a > 0x7E]
        maps = []
        for a, b in plan:
            table = [left.pop(c, 0xFFFF) for c in range(a, b + 1)]
            maps.append((a, b, 1, struct.pack(f"<{len(table)}H", *table)))
        scan = sorted(left.items())
        maps.append((0, 0xFFFF, 2, struct.pack("<H", len(scan)) + b"".join(struct.pack("<HH", *kv) for kv in scan)))

        out = bytearray(self.header + self.finf)
        glyph_at = len(out) + 8
        out += block(b"PLGC", self.cglp + b"".join(self._pack(g.rows) for g in self.glyphs))
        width_at = len(out) + 8
        out += block(b"HDWC", struct.pack("<HHI", 0, len(self.glyphs) - 1, 0)
                     + b"".join(struct.pack("<bBB", g.left, g.width, g.advance) for g in self.glyphs))
        map_at = len(out) + 8
        for k, (a, b, kind, body) in enumerate(maps):
            size = (12 + len(body) + 3 & ~3) + 8
            nxt = 0 if k == len(maps) - 1 else len(out) + size + 8
            out += block(b"PAMC", struct.pack("<HHHHI", a, b, kind, 0, nxt) + body)
        struct.pack_into("<III", out, 16 + 16, glyph_at, width_at, map_at)
        struct.pack_into("<I", out, 8, len(out))
        struct.pack_into("<H", out, 14, 3 + len(maps))
        return bytes(out)


def main():
    from nds_gfx import files
    name, chars = sys.argv[1:]
    font = Font(files()[name])
    for ch in chars:
        g = font.get(ch)
        print(ch, hex(ord(ch)), "missing" if g is None else f"left {g.left} width {g.width} advance {g.advance}")
        for row in g.rows if g else ():
            print("  " + "".join(".123"[v] for v in row))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main()
