"""Writes gfx/tut3.tsv. Banks differ per tile and the tool copies/writes bare indices, so the stripe
clearing is emitted as one constant-index row per (line, bank run), and inks are picked across the banks."""
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
sys.path.insert(0, ROOT + '/tools')
import gfx

files = gfx.nds_gfx.files()
NL = chr(92) + 'n'
assets = {}
out = ['# tut3: tutorial pictures. Written by gfx/gen_tut3.py: edit that, not this. Columns: tools/gfx.py']


def load(name):
    if name not in assets:
        a = gfx.Asset(files, name)
        assets[name] = a, a.surface('scr')
    return assets[name]


def bank(a, s, x, y):
    return a.bank[s[x, y][0]]


def rgb(a, s, x, y):
    return a.pal[bank(a, s, x, y) * 16 + a.get(s[x, y])]


def dist(p, q):
    return sum((i - j) ** 2 for i, j in zip(p, q))


def near_index(a, banks, colour):
    return min(range(1, 16), key=lambda i: (max(dist(a.pal[b * 16 + i], colour) for b in banks),
                                              sum(dist(a.pal[b * 16 + i], colour) for b in banks)))


def clear(name, rect, ref):
    """Each line of rect takes the colour of column ref on that line (or ref itself, if it is a colour)."""
    a, s = load(name)
    x0, y0, w, h = rect
    # one "row" fill for the whole rect, then constant-index patches only where it gets the colour wrong
    # (each TSV row costs ~0.13 s in every build, so fewer is better)
    out.append('\t'.join([name, 'scr', f'{x0},{y0},{w},{h}', '', 'lc8', '0', '-', 'row', 'c']))
    fixes = {}  # (x, n, index) -> lines
    for y in range(y0, y0 + h):
        want = ref if isinstance(ref, tuple) else rgb(a, s, ref, y)
        copied = a.get(s[x0 - 1, y])
        run = None
        for x in range(x0, x0 + w + 1):
            i = None
            if x < x0 + w and dist(a.pal[bank(a, s, x, y) * 16 + copied], want) > TOL:
                i = near_index(a, [bank(a, s, x, y)], want)
            if run and run[1] == i:
                continue
            if run:
                fixes.setdefault((run[0], x - run[0], run[1]), []).append(y)
            run = None if i is None else (x, i)
    for (x, n, i), ys in fixes.items():
        top = ys[0]
        for y, nxt in zip(ys, ys[1:] + [None]):
            if nxt != y + 1:
                out.append('\t'.join([name, 'scr', f'{x},{top},{n},{y - top + 1}', '', 'lc8', '0', '-', str(i), 'c']))
                top = nxt


def text(name, rect, words, font, ink, edge, align, fill='keep'):
    a, s = load(name)
    x0, y0, w, h = rect
    banks = {bank(a, s, x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h)}
    ink_i = near_index(a, banks, ink)
    edge_i = near_index(a, banks, edge) if edge else '-'
    out.append('\t'.join([name, 'scr', ','.join(map(str, rect)), words.replace('|', NL), font,
                          str(ink_i), str(edge_i), str(fill), align]))


TOL = 100  # squared RGB distance: about 6 per channel
WHITE, TAB, DARK = (248, 248, 248), (128, 128, 136), (64, 64, 64)
BLUE, BADGE_BLUE, RED = (136, 176, 224), (72, 168, 248), (224, 104, 128)

n = 'EH_TUT_EV_170_B'
clear(n, (32, 83, 62, 9), 31)
text(n, (30, 84, 66, 8), 'Arms List', 'lc8', TAB, None, 'l')
for y, w in zip((96, 112, 128, 144, 160), ('Normaly', 'Zwein', 'Rapier', 'Great Lance', 'Stiletto')):
    clear(n, (81, y, 90, 12), 200)
    text(n, (81, y, 100, 12), w, 'lc12', WHITE, None, 'l')
clear(n, (81, 176, 90, 9), 200)
text(n, (81, 176, 60, 13), 'Falchion', 'lc12', WHITE, None, 'l')
for y, ink in ((185, 7), (186, 5), (187, 7)):  # the panel's edge cuts this row, as in the original
    out.append('\t'.join([n, 'scr', f'81,{y},60,1', '', 'lc8', '0', '-', str(ink), 'c']))

n = 'EH_TUT_EV_170_C'
clear(n, (41, 11, 144, 16), 40)
text(n, (42, 10, 138, 18), 'Create Arms', 'lc12b', WHITE, None, 'l')
clear(n, (101, 80, 53, 10), 98)

n = 'EH_TUT_EV_170_D'
text(n, (16, 136, 190, 13), 'Choose whether to set', 'lc12', WHITE, None, 'l', 'near')
text(n, (16, 151, 190, 15), 'elements or Arms.', 'lc12', WHITE, None, 'l', 'near')

n = 'EH_TUT_EV_180_C'
for y, w, ink, edge in ((72, 'Ren', WHITE, None), (100, 'None', (144, 136, 136), (48, 48, 48)),
                        (128, 'None', (144, 136, 136), (48, 48, 48))):
    clear(n, (63, y, 40, 13), 200)
    text(n, (63 + (w == 'Ren'), y, 60, 13), w, 'lc12', ink, edge, 'l')

n = 'EH_TUT_EV_200_A'
clear(n, (46, 42, 125, 13), 200)
text(n, (47, 42, 170, 13), 'My Profile', 'lc12', WHITE, None, 'l')
for y, w, words in ((89, 125, 'Element Viewer'), (137, 90, 'Show Guide')):
    clear(n, (46, y, w, 13), 200)
    text(n, (47, y, 170, 13), words, 'lc12', (136, 136, 136), (48, 48, 48), 'l')

n = 'EH_TUT_EV_200_B'
clear(n, (98, 26, 30, 9), 97)
text(n, (98, 26, 30, 8), 'Name', 'lc8', (152, 152, 152), None, 'l')
clear(n, (99, 40, 30, 13), 200)
text(n, (101, 40, 80, 12), 'Ren', 'lc12', WHITE, None, 'l')
clear(n, (98, 59, 57, 10), 200)
text(n, (98, 60, 56, 8), 'Hunter Rank', 'lc8', (152, 152, 152), None, 'l')
for rect, ref, words in (((32, 83, 32, 9), 31, 'Arms'), ((32, 131, 28, 9), 31, 'Rank'),
                         ((88, 131, 68, 9), 87, 'Resolve Points'), ((32, 163, 44, 9), 31, 'Status'),
                         ((120, 163, 42, 9), 119, 'Ability')):
    x, y, w, h = rect
    clear(n, rect, ref)
    text(n, (x + 1, y + 1, w - 1, 8), words, 'lc8', TAB, None, 'l')
clear(n, (75, 94, 64, 14), 200)
text(n, (75, 96, 80, 12), 'Normaly', 'lc12', WHITE, None, 'l')
clear(n, (75, 110, 74, 12), 200)
text(n, (76, 110, 90, 12), 'Average A', 'lc12', WHITE, None, 'l')

n = 'EH_TUT_EV_200_D'
clear(n, (32, 83, 66, 9), 31)
text(n, (33, 84, 66, 8), 'Guide Messages', 'lc8', TAB, None, 'l')
clear(n, (37, 94, 55, 2), 100)
clear(n, (37, 96, 55, 10), (24, 120, 200))
clear(n, (34, 99, 61, 16), (24, 120, 200))  # taller pill: the English takes two lines
clear(n, (36, 115, 57, 1), (72, 168, 248))
text(n, (35, 96, 60, 19), 'Chemical|Change!', 'lc8', BADGE_BLUE, DARK, 'c')
for y, arrow, words, x, w in ((95, 156, 'Electrify', 95, 60), (112, 166, 'Cool', 96, 68), (129, 144, 'Oxidize', 80, 62),
                              (146, 144, 'Heat', 80, 62), (163, 162, 'Crystallize', 80, 82)):
    clear(n, (104, y - 1, arrow - 105, 14 if y < 163 else 13), 100)
    text(n, (x, y, w, 13), words, 'lc12', BLUE, DARK, 'r')
clear(n, (34, 176, 64, 9), 32)
clear(n, (38, 177, 52, 1), (192, 48, 72))  # the red pill, cut off by the screen edge
clear(n, (36, 178, 56, 7), (192, 48, 72))
text(n, (34, 176, 62, 9), 'Chance!', 'lc8', RED, DARK, 'c')
clear(n, (103, 176, 112, 9), 100)
text(n, (102, 176, 116, 9), 'Chemical Clash', 'lc8', BLUE, DARK, 'l')

n = 'tutorial_BG_a'
clear(n, (112, 168, 66, 14), 110)
text(n, (120, 170, 48, 11), 'Manganese', 'lc8', (0, 0, 0), (144, 136, 136), 'c')

for n, scan_ink, info_ink in (('b', 15, 15), ('d', 13, 15), ('e', 7, 7), ('f', 8, 8), ('h', 15, 15)):
    for y, words, ink in ((12, 'Info', info_ink), (44, 'Scan', scan_ink)):
        out.append('\t'.join([f'tutorial_BG_{n}', 'scr', f'3,{y - 2},35,12', words, 'lc12b', str(ink), '-', 'row', 'c']))
out.append('\t'.join(['tutorial_BG_b', 'scr', '94,175,40,9', 'Rhenium', 'lc8', '7', '-', 'row', 'c']))
out.append('\t'.join(['tutorial_BG_g', 'scr', '0,10,40,11', '', 'lc8', '0', '-', '5', 'c']))
out.append('\t'.join(['tutorial_BG_g', 'scr', '1,10,37,11', 'Combine', 'lc8', '13', '-', 'keep', 'c']))

open(ROOT + '/gfx/tut3.tsv', 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print(len(out), 'rows')
