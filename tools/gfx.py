"""gfx.py: English lettering for text drawn as graphics (2d/*.CNCG), from gfx/*.tsv.

    python -X utf8 tools/gfx.py show ASSET [SURFACE] [--grid]   numbered PNG(s) of the original at 4x in work/gfx/show/
    python -X utf8 tools/gfx.py index ASSET SURFACE X,Y,W,H     palette indices of that rect as text (find ink, edge, fill)
    python -X utf8 tools/gfx.py draw GROUP                      gfx/out/GROUP/<asset>.png, original left, English right
    python -X utf8 tools/gfx.py check                           every group draws, nothing overlaps or runs out of its rect

gfx/GROUP.tsv, one row per piece of text (# starts a comment line):
    asset  surface  rect  text  font  ink  edge  fill  align
  surface  scr (the screen map), a map's name for a sheet in MAPS, raw (the tile sheet, 32 tiles wide),
           or cells: 5 / 5-8 / 5,9 (same edit in each)
  rect     X,Y,W,H on that surface: cleared first, then the text is set inside it. The text must fit.
  text     empty = only clear; \\n = new line
  font     lc12 (the game's 12 px letters), lc12b (bold), lc8 (7 px), lc8b;
           copy (maps in MAPS only): text is a source X,Y,W,H whose tiles fill the rect, repeated; all multiples of 8;
           paste: text is CELL:X,Y,W,H, pixels of another cell of the asset (its drawn letters), same size as the rect
  ink,edge palette indices; edge = 1 px outline, - for none. In 4-bit art the index is 0-15 inside the tile's own bank
  fill     an index (0 = transparent); top (the words are an object of their own: clear it, the plate below shows);
           row (each row takes the pixel just left of the rect); near (nearest pixel around it, for photos); keep
  align    c, l or r
"""
import argparse
import csv
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import ndspy.lz10
from PIL import Image

import nds_gfx
from check_rom import ROOT

TSV = ROOT / "gfx"
FONTS = {"lc12": ("LC12.NFTR", 1), "lc12b": ("LC12.NFTR", 2), "lc8": ("LC8.NFTR", 1), "lc8b": ("LC8.NFTR", 2)}
# Tile sheets drawn by screen maps with other names (2d/*.CNSC). List every map of a sheet: a missing one would show
# English tiles in place of its own.
MAPS = {
    "command_menu_downBG": "command_menu_downBG01 command_menu_downBG02 profile_info keyconfig guidemessage optionBG01 "
                           "optionBG02",
    "labo_down_bg": "labo_down_bg01 labo_down_bg02 labo_down_bg02_arms labo_down_bg02_element labo_down_bg02_element2 "
                    "labo_down_bg02_storage labo_down_bg03",
    "mission_counter_infoBG": "mission_counter_infoBG01a mission_counter_infoBG01b mission_counter_infoBG02_01 "
                              "mission_counter_infoBG02_02 mission_counter_infoBG03 mission_counter_traininginfoBG "
                              "mission_reportBG01 mission_reportBG02",
    "savelord_upBG": "savelord_upBG01 savelord_upBG02",
    "savelord_BG": "savelord_BG savelord_BGwindow",
}
KANA = ({11, 13, 15}, {11, 15})  # colours of a tab label's letter; the sheets also hold such letters that no map shows
FIELDS = ["asset", "surface", "rect", "text", "font", "ink", "edge", "fill", "align"]


class Asset:
    """One 2d/NAME.CNCG with its map or cells. A surface is {(x, y): [pixel numbers, topmost first]}."""

    def __init__(self, files, name):
        self.path = f"2d/{name}.CNCG"
        self.raw = bytearray(nds_gfx.unpack(files[self.path]))
        self.px, self.bpp, _, linear = nds_gfx.ncgr(self.raw)
        assert not linear, name
        self.start = 0x18 + struct.unpack_from("<I", self.raw, 0x2C)[0]
        self.map = nds_gfx.unpack(files[f"2d/{name}.CNSC"]) if f"2d/{name}.CNSC" in files else None
        self.cel = nds_gfx.unpack(files[f"2d/{name}.CNCE"]) if f"2d/{name}.CNCE" in files else None
        key = max((n[:-5] for n in files if n.endswith(".CNCL") and name.startswith(n[3:-5])), key=len, default=None)
        self.pal = nds_gfx.nclr(nds_gfx.unpack(files[key + ".CNCL"])) if key else [(i % 16 * 17,) * 3 for i in range(256)]
        self.bank = {}  # pixel number -> palette bank it was last looked at with
        self.done = {}  # pixel number -> (value written, (surface, place))
        self.seen = {}  # surface() answers; they hold pixel numbers, so only copy_tiles() makes one stale
        self.touched = set()  # surfaces with a row
        self.family = self.maps_packed = None  # the group's sheets in MAPS, set by edit(); repack_maps()'s answer
        self.grew = 0  # tiles added to the file, set by packed()
        self.maps = {m: bytearray(nds_gfx.unpack(files[f"2d/{m}.CNSC"])) for m in MAPS.get(name, "").split()}
        if self.cel:
            self.unshare()
        elif self.maps:
            self.unshare_maps()

    def unshare_maps(self):
        """The same for a tile sheet drawn by several screen maps: each place on each map gets its own tile."""
        self.tiles, self.px, self.places = self.px, [], {}
        self.first = {}  # map -> tile numbers of the original
        for name, d in self.maps.items():
            size, = struct.unpack_from("<I", d, 0x20)
            self.places[name] = []
            self.first[name] = {e & 1023 for (e,) in struct.iter_unpack("<H", d[0x24:0x24 + size])}
            for (e,) in struct.iter_unpack("<H", d[0x24:0x24 + size]):
                self.places[name].append((e, len(self.px)))
                self.px += self.tiles[(e & 1023) * 64:(e & 1023) * 64 + 64]

    def copy_tiles(self, which, rect, source):
        """On a map: fill rect with the tiles of source, repeated (both x, y, w, h in multiples of 8)."""
        x0, y0, w, h = (int(v) // 8 for v in rect.split(","))
        sx, sy, sw, sh = (int(v) // 8 for v in source.split(","))
        places = self.places[which]
        old = [(e, self.px[first:first + 64]) for e, first in places]
        for y in range(h):
            for x in range(w):
                e, px = old[(sy + y % sh) * 32 + sx + x % sw]
                n = (y0 + y) * 32 + x0 + x
                self.px[places[n][1]:places[n][1] + 64] = px
                places[n] = e, places[n][1]
        self.seen.pop(which, None)

    def repack_maps(self):
        """Tiles and maps. Changed places only use letter tiles that nothing else shows: the game may write to the
        sheet's empty ones. The game draws some maps with several sheets (the profile shows a lab map with its own
        sheet), so a map whose tiles are the same on another sheet of the group gets its new ones there too."""
        if self.maps_packed:
            return self.maps_packed
        family = self.family or [self]
        sheet = {a: [tuple(a.tiles[i:i + 64]) for i in range(0, len(a.tiles), 64)] for a in family}
        keep, freed, todo = {a: set() for a in family}, {a: set() for a in family}, []
        maps = {a: {name: bytearray(d) for name, d in a.maps.items()} for a in family}
        for a in family:
            for name, places in a.places.items():
                on = [b for b in family if b is a or all(t < len(sheet[b]) and sheet[a][t] == sheet[b][t]
                                                         for t in a.first[name] if any(sheet[a][t]))]
                for n, (e, first) in enumerate(places):
                    now, t = tuple(a.px[first:first + 64]), e & 1023
                    same = now == sheet[a][t]
                    for b in on:
                        (keep if same else freed)[b].add(t)
                    struct.pack_into("<H", maps[a][name], 0x24 + n * 2, e)  # copy_tiles may have changed it
                    if not same:
                        todo.append((a, name, n, e, now, on))
        free = {a: {t for t, px in enumerate(sheet[a]) if t not in keep[a] and (t in freed[a] or set(px) in KANA)}
                for a in family}
        where = {}  # tile -> its numbers
        for a in family:
            for t in keep[a]:
                where.setdefault(sheet[a][t], set()).add(t)
        for a, name, n, e, now, on in sorted(todo, key=lambda r: -len(r[5])):  # the ones with least choice first
            t = min((t for t in where.get(now, ()) if all(t < len(sheet[b]) and sheet[b][t] == now and t not in free[b]
                                                          for b in on)), default=None)
            if t is None:
                t = min(set.intersection(*(free[b] for b in on)), default=None)
                if t is None:
                    raise ValueError(f"{a.path}: out of tiles at {name} {n % 32 * 8},{n // 32 * 8}; say less")
                where.setdefault(now, set()).add(t)
                for b in on:
                    free[b].remove(t)
                    sheet[b][t] = now
            struct.pack_into("<H", maps[a][name], 0x24 + n * 2, e & ~1023 | t)
        out = {a: ([v for px in sheet[a] for v in px], {f"2d/{name}.CNSC": bytes(d) for name, d in maps[a].items()})
               for a in family}
        for a in self.family or []:  # edit() is over, so the answer stays right
            a.maps_packed = out[a]
        return out[self]

    def unshare(self):
        """Give each object of each cell its own copy of its pixels; packed() puts equal ones back on shared tiles."""
        d = self.cel
        n, attr, off, mapping = struct.unpack_from("<HHII", d, 0x18)
        esz, base = 16 if attr & 1 else 8, 0x18 + off
        self.unit = (32 << (mapping & 3)) // (8 * self.bpp)  # tiles per step of an object's tile number
        self.tiles, self.px, self.cells = self.px, [], []
        for c in range(n):
            count, _, o = struct.unpack_from("<HHI", d, base + c * esz)
            objs = []
            for k in range(count):
                at = base + n * esz + o + k * 6
                a0, a1, a2 = struct.unpack_from("<HHH", d, at)
                w, h = nds_gfx.SIZES[a0 >> 14, a1 >> 14]
                tile = (a2 & 1023) * self.unit
                own = self.tiles[tile * 64:tile * 64 + w * h]
                objs.append({"x": (a1 & 511 ^ 256) - 256, "y": (a0 & 255 ^ 128) - 128, "w": w, "h": h, "tile": tile,
                             "hf": a1 & 0x1000, "vf": a1 & 0x2000, "bank": a2 >> 12, "at": at + 4, "px": len(self.px)})
                self.px += own + [0] * (w * h - len(own))
            self.cells.append(objs)

    def repack(self):
        """Tiles and object tile numbers for the edited cells. Unchanged objects stay where they are."""
        tiles, cel = self.tiles, bytearray(self.cel)
        old = list(tiles)
        used, where, todo = set(), {}, []
        for o in (o for objs in self.cells for o in objs):
            size = o["w"] * o["h"]
            o["now"] = tuple(self.px[o["px"]:o["px"] + size])
            if list(o["now"][:len(old) - o["tile"] * 64]) == old[o["tile"] * 64:o["tile"] * 64 + size]:
                used |= set(range(o["tile"], o["tile"] + size // 64))
                where.setdefault(o["now"], o["tile"])
            else:
                todo.append(o)

        def free(t, count):
            return not any(i in used for i in range(t, t + count))

        def place(o, t):
            count = len(o["now"]) // 64
            if len(tiles) < (t + count) * 64:
                tiles.extend([0] * ((t + count) * 64 - len(tiles)))
            tiles[t * 64:(t + count) * 64] = o["now"]
            used.update(range(t, t + count))
            where[o["now"]] = t

        todo.sort(key=lambda o: (not any(o["now"]), -len(o["now"])))
        for o in todo:  # in place first, so little moves
            if any(o["now"]) and o["now"] not in where and free(o["tile"], len(o["now"]) // 64):
                place(o, o["tile"])
        blank = None
        for o in todo:
            count = len(o["now"]) // 64
            if not any(o["now"]) and blank is not None:  # the biggest empty object came first
                where.setdefault(o["now"], blank)
            if o["now"] not in where:
                place(o, next(t for t in range(0, len(tiles) // 64 + self.unit + 1, self.unit) if free(t, count)))
            if not any(o["now"]) and blank is None:
                blank = where[o["now"]]
            t = where[o["now"]] // self.unit
            assert t < 1024, self.path
            a2, = struct.unpack_from("<H", cel, o["at"])
            struct.pack_into("<H", cel, o["at"], a2 & 0xFC00 | t)
        self.grew = (len(tiles) - len(old)) // 64
        return tiles, bytes(cel)

    def surfaces(self, spec):
        if spec in ("scr", "raw") or spec in self.maps:
            return [spec]
        out = []
        for part in spec.split(","):
            a, _, b = part.partition("-")
            out += range(int(a), int(b or a) + 1)
        return out

    def surface(self, which):
        if which in self.seen:
            return self.seen[which]
        out = self.seen[which] = {}

        def tile_block(x0, y0, w, h, first, hf, vf, bank):
            for y in range(h):
                for x in range(w):
                    i = first + (y // 8 * (w // 8) + x // 8) * 64 + y % 8 * 8 + x % 8
                    if i < len(self.px):
                        out.setdefault((x0 + (w - 1 - x if hf else x), y0 + (h - 1 - y if vf else y)), []).append(i)
                        self.bank[i] = bank

        if which == "raw":
            for t in range(len(self.px) // 64):
                tile_block(t % 32 * 8, t // 32 * 8, 8, 8, t * 64, 0, 0, 0)
        elif which in self.maps:
            for i, (e, first) in enumerate(self.places[which]):
                tile_block(i % 32 * 8, i // 32 * 8, 8, 8, first, e & 0x400, e & 0x800, e >> 12)
        elif which == "scr":
            w, _ = struct.unpack_from("<HH", self.map, 0x18)
            size, = struct.unpack_from("<I", self.map, 0x20)
            assert w == 256
            for i, (e,) in enumerate(struct.iter_unpack("<H", self.map[0x24:0x24 + size])):
                tile_block(i % 32 * 8, i // 32 * 8, 8, 8, (e & 1023) * 64, e & 0x400, e & 0x800, e >> 12)
        else:
            objs = self.cells[which]
            x0, y0 = min(o["x"] for o in objs), min(o["y"] for o in objs)
            for o in objs:
                tile_block(o["x"] - x0, o["y"] - y0, o["w"], o["h"], o["px"], o["hf"], o["vf"], o["bank"])
        return out

    def get(self, refs):
        return next((self.px[i] for i in refs if self.px[i]), 0)

    def put(self, surf, which, new):
        """Write {(x, y): index} into the topmost object at each place, all or nothing. A later row may draw over an
        earlier one at the same place, but one tile shown at two places can't get two pictures."""
        done = {}
        for p, v in new.items():
            i = surf[p][0]
            was, at = done.get(i) or self.done.get(i, (v, None))
            if was != v and at != (which, p):
                raise ValueError(f"pixel {p} is shared with an edit at {at} that wants index {was}, not {v}")
            done[i] = v, (which, p)
        self.done.update(done)
        for p, v in new.items():
            self.px[surf[p][0]] = v

    def image(self, surf):
        w, h = max(x for x, _ in surf) + 1, max(y for _, y in surf) + 1
        img = Image.new("RGB", (w, h), (96, 0, 96))
        for xy, refs in surf.items():
            i = next((i for i in refs if self.px[i]), None)
            if i is not None:
                c = self.px[i] + (self.bank[i] * 16 if self.bpp == 4 else 0)
                img.putpixel(xy, self.pal[c] if c < len(self.pal) else (255, 0, 255))
        return img

    def packed(self):
        """{path: changed file, not yet compressed}"""
        out, px = {}, self.px
        if self.cel:
            px, cel = self.repack()
            out[self.path[:-5] + ".CNCE"] = cel
        elif self.maps:
            px, out = self.repack_maps()
        data = bytes(a | b << 4 for a, b in zip(px[::2], px[1::2])) if self.bpp == 4 else bytes(px)
        raw = bytearray(self.raw)
        size, = struct.unpack_from("<I", raw, 0x28)
        raw[self.start:self.start + size] = data
        for at in (0x08, 0x14, 0x28):  # file, block and pixel-data size
            struct.pack_into("<I", raw, at, struct.unpack_from("<I", raw, at)[0] + len(data) - size)
        out[self.path] = bytes(raw)
        return out


def letters(text, font):
    """(set of ink dots, width, top, bottom) of one line; dots count from the font cell's top."""
    import fonts
    from nftr import Font
    name, bold = FONTS[font]
    if name not in letters.cache:
        letters.cache[name] = Font(fonts.BUILDERS[name](nds_gfx.files()[name]))
    glyphs = letters.cache[name]
    if font == "lc12b" and "bold" not in letters.cache:
        letters.cache["bold"] = fonts.read_art(ROOT / "fonts" / "lc12_bold.txt")
    dots, x = set(), 0
    for ch in text:
        if font == "lc12b" and ch in letters.cache["bold"]:  # letters whose gaps close when every stroke is doubled
            first, art = letters.cache["bold"][ch]
            dots |= {(x + cx, first + y) for y, row in enumerate(art) for cx, c in enumerate(row) if c == "#"}
            x += max(map(len, art)) + 1
            continue
        g = glyphs.get(ch)
        if g is None:
            raise ValueError(f"{font} has no {ch!r}")
        dots |= {(x + cx + b, y) for y, row in enumerate(g.rows) for cx, v in enumerate(row) if v == 1 for b in range(bold)}
        x += g.advance + bold - 1
    return dots, max((x for x, _ in dots), default=-1) + 1


letters.cache = {}
METRICS = {"lc12": (1, 10, 11), "lc8": (0, 7, 8)}  # first row of a capital, rows down to its baseline, line pitch


def draw_row(asset, row):
    x0, y0, w, h = map(int, row["rect"].split(","))
    text = row["text"].replace("\\n", "\n")
    for which in asset.surfaces(row["surface"]):
        asset.touched.add(which)
        if row["font"] == "copy":
            asset.copy_tiles(which, row["rect"], text)
            continue
        if row["font"] == "paste":
            cell, _, at = text.partition(":")
            sx, sy, sw, sh = map(int, at.split(","))
            if (sw, sh) != (w, h):
                raise ValueError(f"paste {text}: source and rect differ in size")
            src = asset.surface(int(cell))
            asset.put(asset.surface(which), which, {(x0 + x, y0 + y): asset.get(src.get((sx + x, sy + y), []))
                                                    for y in range(h) for x in range(w)})
            continue
        surf = asset.surface(which)
        area = [(x, y) for y in range(y0, y0 + h) for x in range(x0, x0 + w)]
        fill = row["fill"]
        if fill != "keep":
            new = {}
            for x, y in area:
                if (x, y) not in surf or fill == "top" and len(surf[x, y]) == 1:
                    continue
                if fill == "row":
                    src = (x0 - 1, y)
                elif fill == "near":
                    src = min(((x0 - 1, y), (x0 + w, y), (x, y0 - 1), (x, y0 + h)),
                              key=lambda p: (p not in surf, abs(p[0] - x) + abs(p[1] - y)))
                else:
                    src = None
                new[x, y] = (0 if fill == "top" else int(fill)) if src is None else asset.get(surf.get(src, []))
        else:
            new = {}
        if text:
            lines = [letters(t, row["font"]) for t in text.split("\n")]
            _, cap, pitch = METRICS[row["font"].rstrip("b")]
            all_dots = [d for dots, _ in lines for d in dots]
            top = min(y for _, y in lines[0][0])
            bottom = max(y + n * pitch for n, (dots, _) in enumerate(lines) for _, y in dots)
            edge = 0 if row["edge"] == "-" else 1
            caps = min(bottom, top + cap - 2 + (len(lines) - 1) * pitch) if len(lines) == 1 else bottom
            oy = y0 + (h - (caps - top + 1)) // 2 - top
            oy = min(oy, y0 + h - 1 - edge - bottom)
            ink = set()
            for n, (dots, tw) in enumerate(lines):
                ox = {"c": x0 + (w - tw) // 2, "l": x0 + edge, "r": x0 + w - tw - edge}[row["align"]]
                ink |= {(ox + x, oy + y + n * pitch) for x, y in dots}
            assert all_dots
            rim = {(x + a, y + b) for x, y in ink for a in (-1, 0, 1) for b in (-1, 0, 1)} - ink if edge else set()
            for p in ink | rim:
                if not (x0 <= p[0] < x0 + w and y0 <= p[1] < y0 + h):
                    wide = max(tw for _, tw in lines) + 2 * edge
                    raise ValueError(f"{text!r} needs {wide} x {bottom - top + 1 + 2 * edge} px, the rect is {w} x {h}")
                if p not in surf:
                    raise ValueError(f"{text!r}: no pixel at {p} on surface {which}")
            new |= {p: int(row["edge"]) for p in rim} | {p: int(row["ink"]) for p in ink}
        asset.put(surf, which, new)


def rows_of(path):
    out = []
    with open(path, encoding="utf-8", newline="") as f:
        for n, line in enumerate(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE), 1):
            if line and not line[0].startswith("#"):
                if len(line) != len(FIELDS):
                    raise ValueError(f"{path.name}:{n}: {len(line)} columns, want {len(FIELDS)}")
                out.append((n, dict(zip(FIELDS, line))))
    return out


def edit(files, group):
    """({asset name: Asset with the English drawn}, [errors])"""
    path = TSV / f"{group}.tsv"
    assets, bad = {}, []
    for n, row in rows_of(path):
        try:
            asset = assets.get(row["asset"]) or assets.setdefault(row["asset"], Asset(files, row["asset"]))
            draw_row(asset, row)
        except (ValueError, KeyError, IndexError) as e:
            bad.append(f"{path.name}:{n}: {row['asset']} {row['surface']}: {e!r}")
    family = [a for a in assets.values() if a.maps]
    for a in family:
        a.family = family
    return assets, bad


def groups():
    return sorted(p.stem for p in TSV.glob("*.tsv"))


def patch(rom):
    files = {f"2d/{name}": rom.getFileByName(f"2d/{name}") for name in rom.filenames["2d"].files}
    seen, new = {}, {}
    with ProcessPoolExecutor(6) as ex:  # one process per group: drawing is pure Python, and the slowest part of a build
        for group, (drawn, bad) in zip(groups(), ex.map(packed_group, [files] * len(groups()), groups()), strict=True):
            if bad:
                raise ValueError("\n".join(bad))
            for name, packed in drawn.items():
                if name in seen:
                    raise ValueError(f"{name} is in both {seen[name]}.tsv and {group}.tsv")
                seen[name] = group
                new.update(packed)
    for path, data in new.items():
        rom.setFileByName(path, ndspy.lz10.compress(data))


def packed_group(files, group):
    assets, bad = edit(files, group)
    return {} if bad else {name: asset.packed() for name, asset in assets.items()}, bad


def pages(asset, wanted=None):
    """[(surface name, surface)] to show"""
    if wanted:
        names = asset.surfaces(wanted)
    elif asset.maps:
        names = list(asset.maps)
    elif asset.map:
        names = ["scr"]
    elif asset.cel:
        names = [i for i in range(struct.unpack_from("<H", asset.cel, 0x18)[0])
                 if struct.unpack_from("<H", asset.cel, 0x18 + struct.unpack_from("<I", asset.cel, 0x1C)[0]
                                       + i * (16 if asset.cel[0x1A] & 1 else 8))[0]]
    else:
        names = ["raw"]
    return [(n, asset.surface(n)) for n in names]


def reread(files, name, asset):
    """Errors if the packed files don't draw every cell as edited (nds_gfx.unpack takes uncompressed files too)."""
    def look(a, surf):
        shown = {p: next((i for i in refs if a.px[i]), None) for p, refs in surf.items()}
        return {p: i if i is None else (a.px[i], a.bank[i]) for p, i in shown.items()}

    try:
        again = Asset(files | asset.packed(), name)
    except ValueError as e:
        return [str(e)]
    return [f"{name} {n}: the packed file draws something else" for (n, want), (_, got) in zip(pages(asset), pages(again))
            if look(asset, want) != look(again, got)]


def label(img, text):
    from PIL import ImageDraw
    out = Image.new("RGB", (max(img.width, 24), img.height + 11), (0, 0, 0))
    out.paste(img, (0, 11))
    ImageDraw.Draw(out).text((0, -1), text, fill=(255, 255, 0))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["show", "index", "draw", "check"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--grid", action="store_true", help="show: a line every 8 px")
    a = ap.parse_args()
    files = nds_gfx.files()
    if a.cmd == "show":
        asset = Asset(files, a.args[0])
        tiles = []
        for name, surf in pages(asset, a.args[1] if len(a.args) > 1 else None):
            img = asset.image(surf)
            img = img.resize((img.width * 4, img.height * 4), Image.NEAREST)
            if a.grid:
                for x in range(0, img.width, 32):
                    img.paste((0, 255, 255), (x, 0, x + 1, img.height))
                for y in range(0, img.height, 32):
                    img.paste((0, 255, 255), (0, y, img.width, y + 1))
            tiles.append(label(img, f"{name}  {img.width // 4}x{img.height // 4}"))
        out = ROOT / "work" / "gfx" / "show" / f"{a.args[0]}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        nds_gfx.flow(tiles, 1400).save(out)
        print(out)
    elif a.cmd == "index":
        asset = Asset(files, a.args[0])
        surf = asset.surface(asset.surfaces(a.args[1])[0])
        x0, y0, w, h = map(int, a.args[2].split(","))
        for y in range(y0, y0 + h):
            row = [asset.get(surf.get((x, y), [])) for x in range(x0, x0 + w)]
            print(f"{y:4} " + ("".join("0123456789abcdef"[v] for v in row) if asset.bpp == 4 else " ".join(f"{v:02x}" for v in row)))
        used = sorted({(asset.bank[r[0]], asset.get(r)) for p, r in surf.items() if x0 <= p[0] < x0 + w and y0 <= p[1] < y0 + h})
        for bank, v in used:
            c = v + (bank * 16 if asset.bpp == 4 else 0)
            print(f"index {v} (bank {bank}) = rgb {asset.pal[c] if c < len(asset.pal) else None}")
    else:
        failed = 0
        for group in a.args or groups():
            assets, bad = edit(files, group)
            bad += [e for name, asset in assets.items() for e in reread(files, name, asset)]
            print(f"{group}: {len(assets)} assets, {len(bad)} errors", *bad,
                  *(f"  {name}: {asset.grew} tiles more" for name, asset in assets.items() if asset.grew), sep="\n")
            failed += len(bad)
            if a.cmd == "draw":
                out = ROOT / "gfx" / "out" / group
                out.mkdir(parents=True, exist_ok=True)
                for name, asset in assets.items():
                    old = Asset(files, name)
                    tiles = []
                    for n in sorted(asset.touched, key=str if asset.maps else None):
                        x, y = old.image(old.surface(n)), asset.image(asset.surface(n))
                        if x.tobytes() != y.tobytes():
                            pair = Image.new("RGB", (x.width * 2 + 4, x.height), (0, 0, 0))
                            pair.paste(x, (0, 0))
                            pair.paste(y, (x.width + 4, 0))
                            tiles.append(label(pair.resize((pair.width * 2, pair.height * 2), Image.NEAREST), str(n)))
                    if tiles:
                        nds_gfx.flow(tiles, 1100).save(out / f"{name}.png")
                        print(out / f"{name}.png")
        return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
