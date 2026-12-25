"""Render the game's 2D (LZ10 NCGR/NSCR/NCER) and 3D (TEX0) graphics to PNGs for the text survey.

usage: python -X utf8 tools/nds_gfx.py  -> work/gfx_survey/{2d,3d}/*.png
"""
import hashlib
import struct

import ndspy.lz10
import ndspy.rom
from PIL import Image

from check_rom import ROOT

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
         (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def files(path=ROOT / "rom" / "Element Hunters (Japan).nds"):
    rom = ndspy.rom.NintendoDSRom.fromFile(path)
    out = {}

    def walk(folder, prefix):
        for i, name in enumerate(folder.files):
            out[prefix + name] = rom.files[folder.firstID + i]
        for name, sub in folder.folders:
            walk(sub, prefix + name + "/")

    walk(rom.filenames, "")
    return out


def unpack(d):
    return ndspy.lz10.decompress(d) if d[:1] == b"\x10" else bytes(d)


def rgb(data):
    return [((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3) for c, in struct.iter_unpack("<H", data)]


def nclr(d):
    size, off = struct.unpack_from("<II", d, 0x20)
    return rgb(d[0x18 + off:0x18 + off + min(size, len(d) - 0x18 - off) & ~1])


def ncgr(d):
    """-> (pixels per tile in file order, bits per pixel, tiles per row or 0)"""
    h, w, depth = struct.unpack_from("<HHI", d, 0x18)
    size, off = struct.unpack_from("<II", d, 0x28)
    raw = d[0x18 + off:0x18 + off + size]
    bpp = 4 if depth == 3 else 8
    px = [p for b in raw for p in (b & 15, b >> 4)] if bpp == 4 else list(raw)
    return px, bpp, 0 if w == 0xFFFF else w, d[0x24] & 1


def paint(img, x0, y0, px, bpp, pal, start, tw, th, bank=0, hf=False, vf=False, linear=False):
    put = img.putpixel
    for y in range(th):
        for x in range(tw):
            i = start + (y * tw + x if linear else (y // 8 * (tw // 8) + x // 8) * 64 + y % 8 * 8 + x % 8)
            if i >= len(px) or not px[i]:
                continue
            c = px[i] + (bank * 16 if bpp == 4 else 0)
            X, Y = x0 + (tw - 1 - x if hf else x), y0 + (th - 1 - y if vf else y)
            if c < len(pal) and 0 <= X < img.width and 0 <= Y < img.height:
                put((X, Y), pal[c])


def canvas(w, h):
    return Image.new("RGB", (w, h), (96, 0, 96))


def screen(d, chars, pal):
    w, h = struct.unpack_from("<HH", d, 0x18)
    size, = struct.unpack_from("<I", d, 0x20)
    ents = [e for e, in struct.iter_unpack("<H", d[0x24:0x24 + size])]
    px, bpp = chars[0], chars[1]
    img = canvas(w, h)
    for i, e in enumerate(ents):
        # text-mode maps are stored as 256x256 blocks
        bw = min(w, 256) // 8
        blk, j = divmod(i, bw * 32)
        x, y = blk % max(w // 256, 1) * 256 + j % bw * 8, blk // max(w // 256, 1) * 256 + j // bw * 8
        paint(img, x, y, px, bpp, pal, (e & 1023) * 64, 8, 8, e >> 12, e & 0x400, e & 0x800)
    return img


def cells(d, chars, pal):
    """every cell of an NCER, laid out left to right in one strip"""
    px, bpp, _, linear = chars
    n, attr, off, mapping = struct.unpack_from("<HHII", d, 0x18)
    esz = 16 if attr & 1 else 8
    base = 0x18 + off
    oam0 = base + n * esz
    out = []
    for c in range(n):
        noam, _, o = struct.unpack_from("<HHI", d, base + c * esz)
        objs = []
        for k in range(noam):
            a0, a1, a2 = struct.unpack_from("<HHH", d, oam0 + o + k * 6)
            if (a0 >> 14, a1 >> 14) not in SIZES:
                continue
            w, h = SIZES[a0 >> 14, a1 >> 14]
            y, x = (a0 & 255 ^ 128) - 128, (a1 & 511 ^ 256) - 256
            objs.append((x, y, w, h, a1 & 0x1000, a1 & 0x2000, (a2 & 1023) * (32 << (mapping & 3)) * 8 // bpp, a2 >> 12))
        if not objs:
            continue
        x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
        img = canvas(max(o[0] + o[2] for o in objs) - x0, max(o[1] + o[3] for o in objs) - y0)
        for x, y, w, h, hf, vf, start, bank in reversed(objs):
            paint(img, x - x0, y - y0, px, bpp, pal, start, w, h, bank, hf, vf, linear)
        out.append(img)
    return flow(out, 512)


def flow(imgs, width):
    x = y = rowh = 0
    pos = []
    width = max([width] + [i.width for i in imgs])
    for i in imgs:
        if x + i.width > width:
            x, y, rowh = 0, y + rowh + 2, 0
        pos.append((x, y))
        x, rowh = x + i.width + 2, max(rowh, i.height)
    out = Image.new("RGB", (width, max(y + rowh, 1)), (0, 0, 0))
    for i, p in zip(imgs, pos):
        out.paste(i, p)
    return out


def raw_sheet(chars, pal):
    px, bpp, w, linear = chars
    tiles = len(px) // 64
    w = w or 32
    img = canvas(w * 8, max((tiles + w - 1) // w, 1) * 8)
    if linear:
        paint(img, 0, 0, px, bpp, pal, 0, img.width, img.height, linear=True)
    else:
        for t in range(tiles):
            paint(img, t % w * 8, t // w * 8, px, bpp, pal, t * 64, 8, 8)
    return img


def tex0(d):
    """(name, image) for every texture in a BTX0/BMD0 file, each with its first fitting palette"""
    for off, in struct.iter_unpack("<I", d[16:16 + 4 * struct.unpack_from("<H", d, 14)[0]]):
        if d[off:off + 4] == b"TEX0":
            break
    else:
        return
    t = off
    u16 = lambda o: struct.unpack_from("<H", d, t + o)[0]
    u32 = lambda o: struct.unpack_from("<I", d, t + o)[0]
    texdata, cdata, cinfo = t + u32(0x14), t + u32(0x24), t + u32(0x28)
    pdata = t + u32(0x38)

    def table(o):
        n = d[t + o + 1]
        p = t + o + 8 + 4 + n * 4
        esz, = struct.unpack_from("<H", d, p)
        data = p + 4
        names = data + n * esz
        return [(d[names + 16 * i:names + 16 * i + 16].rstrip(b"\0").decode("ascii", "replace"),
                 d[data + i * esz:data + (i + 1) * esz]) for i in range(n)]

    pals = [(name, struct.unpack_from("<H", e)[0] << 3) for name, e in table(u16(0x34))]
    for name, e in table(u16(0x0E)):
        param, = struct.unpack_from("<I", e)
        fmt, w, h = param >> 26 & 7, 8 << (param >> 20 & 7), 8 << (param >> 23 & 7)
        addr = (param & 0xFFFF) << 3
        pal_off = next((p for pn, p in pals if pn.startswith(name[:12])), pals[0][1] if pals else 0)
        pal = rgb(d[pdata + pal_off:][:512 if fmt != 5 else 65536])
        img = canvas(w, h)
        for i in range(w * h):
            if fmt == 7:
                c, = struct.unpack_from("<H", d, texdata + addr + i * 2)
                col = rgb(struct.pack("<H", c))[0] if c & 0x8000 else None
            elif fmt == 5:
                bx, by = i % w // 4, i // w // 4
                blk = by * (w // 4) + bx
                bits, = struct.unpack_from("<I", d, cdata + addr + blk * 4)
                info, = struct.unpack_from("<H", d, cinfo + addr // 2 + blk * 2)
                v = bits >> ((i // w % 4 * 4 + i % 4) * 2) & 3
                k = (info & 0x3FFF) * 2 + v
                col = pal[k] if k < len(pal) and not (v == 3 and info >> 14 < 2) else None
            else:
                bits = {1: 8, 2: 2, 3: 4, 4: 8, 6: 8}.get(fmt)
                if not bits:
                    break
                v = d[texdata + addr + i * bits // 8] >> (i * bits % 8) & ((1 << bits) - 1)
                if fmt == 1:
                    v, alpha = v & 31, v >> 5
                elif fmt == 6:
                    v, alpha = v & 7, v >> 3
                else:
                    alpha = v
                col = pal[v] if alpha and v < len(pal) else None
            if col:
                img.putpixel((i % w, i // w), col)
        yield name, img


def main():
    F = files()
    out = ROOT / "work" / "gfx_survey"
    (out / "2d").mkdir(parents=True, exist_ok=True)
    (out / "3d").mkdir(exist_ok=True)
    stems = {n.rsplit(".", 1)[0] for n in F if n.endswith(".CNCG")}
    failed = []
    for stem in sorted(stems):
        name = stem.rsplit("/", 1)[-1]
        try:
            chars = ncgr(unpack(F[stem + ".CNCG"]))
            pkey = max((n[:-5] for n in F if n.endswith(".CNCL") and name.startswith(n[:-5].rsplit("/", 1)[-1])),
                       key=len, default=None)
            pal = nclr(unpack(F[pkey + ".CNCL"])) if pkey else [(i % 16 * 17,) * 3 for i in range(256)]
            done = False
            if stem + ".CNSC" in F:
                screen(unpack(F[stem + ".CNSC"]), chars, pal).save(out / "2d" / f"{name}.scr.png")
                done = True
            if stem + ".CNCE" in F:
                cells(unpack(F[stem + ".CNCE"]), chars, pal).save(out / "2d" / f"{name}.cell.png")
                done = True
            if not done:
                raw_sheet(chars, pal).save(out / "2d" / f"{name}.raw.png")
        except Exception as e:  # survey: report and keep going
            failed.append(f"{stem}: {e!r}")
    seen = set()
    for n, d in sorted(F.items()):
        if not n.endswith((".nsbtx", ".nsbmd")):
            continue
        try:
            for tname, img in tex0(bytes(d)):
                h = hashlib.sha1(img.tobytes()).digest()
                if h not in seen:
                    seen.add(h)
                    img.save(out / "3d" / f"{n.rsplit('/', 1)[-1].rsplit('.', 1)[0]}.{tname}.png")
        except Exception as e:
            failed.append(f"{n}: {e!r}")
    print("2d", len(list((out / "2d").glob("*.png"))), "3d", len(seen), "failed", len(failed))
    print("\n".join(failed[:20]))


if __name__ == "__main__":
    main()
