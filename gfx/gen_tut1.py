"""Writes gfx/tut1.tsv. Each tile of these pictures has its own palette bank, so backgrounds are rebuilt as
1 px high fill rows (nearest colour of that bank); letters are ordinary text rows."""
import sys
from collections import Counter
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import nds_gfx  # noqa: E402

FILES = nds_gfx.files()
OUT = ["# written by gfx/gen_tut1.py: edit that, not this"]


def rgb(s):
    return tuple(bytes.fromhex(s))


def dist(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b))


class Pic:
    def __init__(self, num):
        self.name = "EH_TUT_EV_" + num
        a = self.a = gfx.Asset(FILES, self.name)
        self.surf = a.surface("scr")
        self.old = {p: a.pal[a.bank[r[0]] * 16 + a.px[r[0]]] for p, r in self.surf.items()}
        self.new = {}  # place -> wanted colour

    def bank(self, p):
        return self.a.bank[self.surf[p][0]]

    def index(self, banks, colour):
        """The one index closest to colour in all these banks, and the worst distance."""
        return min((max(dist(self.a.pal[b * 16 + i], colour) for b in banks), i) for i in range(1, 16))[::-1]

    def cells(self, rect):
        x0, y0, w, h = rect
        return [(x, y) for y in range(y0, y0 + h) for x in range(x0, x0 + w) if (x, y) in self.surf]

    def mask(self, rect, colours=None, grow=0):
        cells = self.cells(rect)
        if colours is None:
            return set(cells)
        want = [rgb(c) for c in colours.split()]
        hit = {p for p in cells if self.old[p] in want}
        return {p for p in cells if any((p[0] + a, p[1] + b) in hit for a in range(-grow, grow + 1) for b in range(-grow, grow + 1))}

    def row_fill(self, rect, colours=None, grow=0):
        """Each masked pixel: blend of the nearest unmasked pixels left and right in its row."""
        mask = self.mask(rect, colours, grow)
        for x, y in mask:
            ends = []
            for step in (-1, 1):
                q = x + step
                while (q, y) in mask:
                    q += step
                if (q, y) in self.surf:
                    ends.append((abs(q - x), self.old[q, y]))
            total = sum(1 / d for d, _ in ends)
            self.new[x, y] = tuple(sum(c[i] / d for d, c in ends) / total for i in range(3))

    def spread(self, rect, colours, grow):
        """For photos: grow the surroundings into the masked pixels."""
        left = self.mask(rect, colours, grow)
        text = [rgb(c) for c in colours.split()]  # only the photo above and beside, never lettering
        known = {p: c for p, c in self.old.items() if p not in left and c not in text and p[1] < rect[1] + rect[3]}
        while left:
            step = {}
            for x, y in left:
                near = [known[x + a, y + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if (x + a, y + b) in known]
                if len(near) >= 2:
                    step[x, y] = tuple(sum(c[i] for c in near) / len(near) for i in range(3))
            known |= step
            self.new |= step
            left -= set(step)

    def rings(self, centre, rects):
        """The attribute discs are concentric: take the commonest colour at the same radius outside the labels."""
        cx, cy = centre
        labels = {p for r in rects for p in self.cells(r)}
        disc = [(hypot(x - cx + .5, y - cy + .5), c) for (x, y), c in self.old.items()
                if (x, y) not in labels and abs(x - cx) < 32 and abs(y - cy) < 32]
        for x, y in labels:
            r = hypot(x - cx + .5, y - cy + .5)
            if r > 31:  # off the disc, so not lettering
                continue
            width = .5
            while not (same := [c for d, c in disc if abs(d - r) <= width]):
                width += .5
            self.new[x, y] = Counter(same).most_common(1)[0][0]

    def plate(self, left, right, y0, rim, body, h=11, round_right=False):
        """A banner plate, h rows, from left up to (not with) right. Its own right end stays unless round_right."""
        for n, inset in enumerate((3, 2, 1, *[0] * (h - 6), 1, 2, 3)):
            end = right - inset if round_right else right
            for x in range(left + inset, end):
                edge = n in (0, h - 1) or x == left + inset or round_right and x == end - 1
                self.new[x, y0 + n] = rgb(rim if edge else body)

    def move(self, rect, dx, colours):
        """Shift the masked drawing right by dx, filling what it leaves."""
        mask = self.mask(rect, colours)
        self.row_fill(rect, colours)
        for x, y in mask:
            self.new[x + dx, y] = self.old[x, y]

    def rows(self, want):
        """Fill rows that turn self.now into want {place: index}, as few big rects as a greedy pass finds."""
        final = self.now | want
        todo = {p for p in want if want[p] != self.now[p]}
        for y, x in sorted((y, x) for x, y in todo):
            if (x, y) not in todo:
                continue
            i = final[x, y]
            w = 1
            while final.get((x + w, y)) == i:
                w += 1
            h = 1
            while all(final.get((a, y + h)) == i for a in range(x, x + w)):
                h += 1
            OUT.append(f"{self.name}\tscr\t{x},{y},{w},{h}\t\tlc8\t0\t-\t{i}\tc")
            todo -= {(a, b) for a in range(x, x + w) for b in range(y, y + h)}
        self.now = final

    def write(self):
        self.now = {p: self.a.px[r[0]] for p, r in self.surf.items()}
        self.rows({p: self.index([self.bank(p)], c)[0] for p, c in self.new.items()})

    def text(self, rect, text, font, ink, edge=None, align="c"):
        """A text row with the best single index, then fill rows for the letters in banks that number colours otherwise."""
        if font.startswith("lc12"):
            rect = (*rect[:3], max(rect[3], 13))  # an edged capital plus descender
        banks = {self.bank(p) for p in self.cells(rect)}
        picks = [self.index(banks, rgb(c))[0] if c else "-" for c in (ink, edge)]
        row = dict(zip(gfx.FIELDS, [self.name, "scr", ",".join(map(str, rect)), text, font, 101, 102 if edge else "-",
                                    "keep", align]))
        scratch = gfx.Asset(FILES, self.name)
        scratch.px = [0] * len(scratch.px)
        gfx.draw_row(scratch, row)
        fix = {}
        for p, refs in self.surf.items():
            v = scratch.px[refs[0]]
            if v:
                colour = ink if v == 101 else edge
                self.now[p] = picks[v - 101]
                fix[p], off = self.index([self.bank(p)], rgb(colour))
                if off > 1500:
                    self.poor[self.name, text, colour, self.bank(p)] = off
        row |= {"ink": picks[0], "edge": picks[1]}
        OUT.append("\t".join(str(row[f]) for f in gfx.FIELDS))
        self.rows(fix)

    poor = {}


def attribute_chart():
    p = Pic("020_A")
    p.row_fill((6, 6, 82, 28), "f8f8f8 7030e8 6830e8 303030 404040 404048 505050", 1)
    for x, y in p.cells((214, 10, 34, 32)):  # flat striped legend: every row is the colour right of the words
        p.new[x, y] = p.old[247, y]
    # white pills: the tiles under 強い have no grey, so the words can't sit straight on the legend
    p.plate(214, 248, 12, "f8f8f8", "f8f8f8", h=12, round_right=True)
    p.plate(214, 248, 27, "f8f8f8", "f8f8f8", h=12, round_right=True)
    discs = [  # centre, then (rect, word, font, ink, edge)
        ((128, 36), [((116, 17, 25, 12), "Gas", "lc12", "f8f8f8", "004000"),
                     ((110, 46, 37, 13), "Oxidize", "lc8b", "98e870", "086000")]),
        ((64, 88), [((45, 68, 39, 12), "Stone", "lc12", "f8f8f8", "503068"),
                    ((37, 98, 55, 13), "Crystallize", "lc8b", "c838f0", "9018b0")]),
        ((192, 88), [((172, 68, 40, 12), "Liquid", "lc12", "f8f8f8", "182068"),
                     ((170, 98, 44, 13), "Cool", "lc8b", "48a8f8", "2840a0")]),
        ((92, 158), [((70, 138, 45, 13), "Rare Metal", "lc8", "f8f8f8", "605860"),
                     ((69, 169, 46, 13), "Electrify", "lc8b", "a8a8a8", "706870")]),
        ((164, 158), [((146, 138, 36, 12), "Metal", "lc12", "f8f8f8", "585800"),
                      ((150, 169, 29, 13), "Heat", "lc8b", "f8b838", "b87820")]),
        ((128, 102), [((106, 82, 44, 12), "Uranium", "lc12", "f8f8f8", "580000")]),
    ]
    for centre, labels in discs:
        p.rings(centre, [rect for rect, *_ in labels])
    p.write()
    # lc12 keeps the title inside the tiles of one bank; the purple has a different index next door
    p.text((8, 12, 72, 13), "Attributes", "lc12b", "404048", "404048")
    p.text((8, 10, 72, 13), "Attributes", "lc12b", "7030e8", "f8f8f8")
    p.text((214, 12, 34, 12), "Strong", "lc8b", "f84848")
    p.text((214, 27, 34, 12), "Weak", "lc8b", "6840f0")
    for _, labels in discs:
        for rect, word, font, ink, edge in labels:
            p.text(rect, word, font, ink, edge)


BLUE = ("48a8f8", "1878c8")
RED = ("e06880", "c03048")
GREEN = ("90e870", "48c018")
WORDS = "80a8d0 88b0d8 a0d0f8 404040"


def banner(p, left, y0, colours, word, over=None):
    """Clear the Japanese over and above the plate, redraw the plate, set the word in the plate's light colour."""
    p.row_fill((80, y0 - 3, 61, 3), f"404040 {colours[0]} {colours[1]}")
    p.plate(left, 139, y0, *colours)
    return lambda: p.text((left + 1, y0, 139 - left, 11), word, "lc8b", colours[0], "404040")


def name_bar(p, word):
    p.row_fill((132, 170, 48, 13))
    return lambda: (p.text((125, 170, 62, 12), word, "lc12", "000000"), p.text((124, 169, 62, 12), word, "lc12", "888890"))


def absorb(p, y, colours=WORDS + " a0c8f8"):
    p.row_fill((158, y - 3, 82, 14), colours)  # None: the whole rect, for a flat background
    ty = y - 1 if y < 16 else y - 2  # the lower line sits a pixel higher against its rule
    return lambda: p.text((160, ty, 80, 14), "to absorb!", "lc12b", "88b0d8", "404040", "l")


def picture(num, *parts):
    p = Pic(num)
    texts = [part(p) for part in parts]
    p.write()
    for t in texts:
        if t:
            t()


def chemical_change(p):
    # a taller plate for two lines: the tiles left of x 80 and below y 15 have no blue
    p.plate(82, 142, 0, *BLUE, h=16, round_right=True)
    p.move((182, 0, 37, 15), 6,"404040 80a8d0 f8f8f8 a0a0a0 706870 888890 585058 88b0d8")
    p.row_fill((144, 1, 38, 14), WORDS)
    return lambda: (p.text((83, 0, 56, 18),"Chemical\\nChange!", "lc8b", BLUE[0], "404040"),
                    p.text((144, 2, 48, 13), "Oxidize", "lc12", "88b0d8", "404040", "l"))  # bold would push the diamond onto grey-less tiles


def chemical_clash(p):
    p.row_fill((143, 18, 113, 13), WORDS)
    return lambda: p.text((145, 18, 108, 13), "Chemical Clash", "lc12b", "88b0d8", "404040", "l")


def combo(p):
    p.row_fill((105, 1, 36, 3), "404040 90e870 48c018")
    for y in range(4, 15):
        for x in range(105, 139):
            p.new[x, y] = rgb(GREEN[0] if y in (4, 14) else GREEN[1])
    return lambda: p.text((105, 4, 35, 11), "Combo!", "lc8b", GREEN[0], "404040")


def ruby(rect):
    return lambda p: p.spread(rect, "f8f8f8 404040", 1)


def side_button(y, word):
    def part(p):
        rect = (5, y, 32, 12)
        (bg, _), (ink, _) = Counter(p.old[c] for c in p.cells(rect)).most_common(2)
        for c in p.cells(rect):
            p.new[c] = bg
        return lambda: p.text(rect, word, "lc12b", bytes(ink).hex())
    return part


def dim_name(p):
    rect = (90, 176, 46, 11)  # the line under the name stays
    (bg, _), (ink, _) = Counter(p.old[c] for c in p.cells(rect)).most_common(2)
    for c in p.cells(rect):
        p.new[c] = bg
    return lambda: p.text((90, 174, 46, 13), "Rhenium", "lc12", bytes(ink).hex())


attribute_chart()
picture("020_B", lambda p: banner(p, 82, 20, RED, "Chance!"), chemical_change, chemical_clash)
picture("020_C", lambda p: name_bar(p, "Hydrogen"))
picture("020_D", lambda p: name_bar(p, "Hydrogen"), ruby((101, 80, 61, 8)))
picture("020_E", combo, lambda p: banner(p, 82, 20, RED, "Chance!"), lambda p: absorb(p, 20, None),
        lambda p: name_bar(p, "Potassium"))
picture("030_D", ruby((102, 81, 51, 9)))
picture("040_A", lambda p: banner(p, 82, 4, RED, "Chance!"), lambda p: absorb(p, 3), lambda p: name_bar(p, "Rhenium"))
picture("040_B", side_button(10, "Info"), side_button(42, "Scan"), dim_name)
picture("040_C", side_button(10, "Info"), side_button(42, "Scan"))
picture("040_D", side_button(10, "Info"), side_button(42, "Scan"))
for (name, text, colour, bank), off in Pic.poor.items():
    print(f"{name} {text!r}: {colour} off by {off} in bank {bank}", file=sys.stderr)
(ROOT / "gfx" / "tut1.tsv").write_text("\n".join(OUT) + "\n", encoding="utf-8", newline="\n")
