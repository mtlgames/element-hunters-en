"""build.py: build build/element-hunters_en.nds from rom/Element Hunters (Japan).nds.

    python -X utf8 tools/build.py                            the English build (script/*.json "en", fonts)
    python -X utf8 tools/build.py --marker --out work/x.nds  every untranslated line replaced by "[id] marker text"
    python -X utf8 tools/build.py --qa MessTalk:3="Hello"    one line replaced (tags as in tools/mess.py), repeatable
Checks rom.sha1 before reading the dump.
"""
import argparse
import hashlib
import json
import os
import struct
import sys
import time
from pathlib import Path

import ndspy.rom
from ndspy import _common, _lzCommon

from check_rom import ROOT, check as check_rom
import mess
import ndsrom

ORIG_ROM = ROOT / "rom" / "Element Hunters (Japan).nds"
OUT_ROM = ROOT / "build" / "element-hunters_en.nds"
MENU_TITLE = "Element Hunters\nBandai Namco Games"  # at most 3 lines, 127 characters
# the game's own numbers for the text files (arm9 table 0x0217A8F0)
FILE_NO = {n: i for i, n in enumerate(("MessDeBug", "MessMenu", "MessMode", "MessEvent", "MessScenario", "MessTalk",
                                       "MissionTxt", "MessName", "MessInfo", "MessOPED"), 1)}


def cache_compression(folder=ROOT / "work" / "cache" / "lz"):
    """Keep every LZ result on disk, named by the hash of its input: half the build time is compressing the same data."""
    compress = _lzCommon.compress

    def cached(data, *args):
        path = folder / hashlib.sha1(repr(args).encode() + data).hexdigest()
        try:
            raw = path.read_bytes()
            return raw[8:], *struct.unpack_from("<2I", raw)
        except (FileNotFoundError, struct.error):
            out, plain, packed = compress(data, *args)
            folder.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(f".{os.getpid()}")  # builds may run side by side: never leave half a file under the name
            tmp.write_bytes(struct.pack("<2I", plain, packed) + out)
            tmp.replace(path)
            return out, plain, packed
    _lzCommon.compress = cached


cache_compression()


def iter_files(folder, prefix=""):
    for i, name in enumerate(folder.files):
        yield prefix + name, folder.firstID + i
    for name, sub in folder.folders:
        yield from iter_files(sub, prefix + name + "/")


def entries():
    for path in sorted((ROOT / "script").glob("*.json")):
        yield from json.loads(path.read_text("utf-8"))["entries"]


def patch_banner(rom):
    """The title in the DS menu, English in all six language slots; the banner holds its own CRC-16 at +2."""
    banner = bytearray(rom.iconBanner)
    if struct.unpack_from("<H", banner)[0] != 1:
        raise ValueError("the banner is not version 1: it has more titles and checksums")
    for at in range(0x240, 0x840, 0x100):
        banner[at:at + 0x100] = MENU_TITLE.encode("utf-16le").ljust(0x100, b"\0")
    struct.pack_into("<H", banner, 2, _common.crc16(banner[0x20:0x840]))
    rom.iconBanner = bytes(banner)


def build(out_path=OUT_ROM,orig_path=ORIG_ROM, verify_rom=True, texts=None):
    """texts = {id: tagged text}; None = the identity build (no text, font or code change)."""
    if verify_rom:
        check_rom()
    orig = Path(orig_path).read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    left = dict(texts or {})
    for path, fid in iter_files(rom.filenames):
        if path.startswith("mess/") and path.endswith(".dat"):
            strings, groups = mess.unpack(rom.files[fid])
            for i in range(len(strings)):
                text = left.pop(f"{Path(path).stem}:{i}", None)
                if text is not None:
                    strings[i] = mess.encode(text)
            rom.files[fid] = bytearray(mess.pack(strings, groups))
    if left:
        raise KeyError(f"no such string id: {', '.join(left)}")
    if texts is not None:
        import code_patches
        import fonts
        import gfx
        fonts.patch(rom)
        code_patches.patch(rom)
        gfx.patch(rom)
        patch_banner(rom)
    data = ndsrom.save(rom, orig)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return data


def write_tables(rows, texts):
    """For the coverage and re-tour gates: strings.tsv (id, the number textlog.lua logs) and text.tsv (id, group, jp, en)."""
    ids = [f'{e["id"]}\t{(FILE_NO[e["id"].split(":")[0]] << 16) + e["idx"]:X}\n' for e in rows if e["status"] != "data"]
    (OUT_ROM.parent / "strings.tsv").write_text("".join(ids), "utf-8", newline="\n")
    lines = ["\t".join((e["id"], e["box"], e["jp"], texts.get(e["id"], ""))) + "\n" for e in rows]
    (OUT_ROM.parent / "text.tsv").write_text("id\tgroup\tjp\ten\n" + "".join(lines), "utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=OUT_ROM, type=Path, help="output .nds path")
    ap.add_argument("--orig", default=ORIG_ROM, type=Path, help="original Japanese .nds path")
    ap.add_argument("--marker", action="store_true", help="fill untranslated lines with [id] marker text")
    ap.add_argument("--qa", action="append", default=[], metavar="ID=TEXT", help="replace one line")
    args = ap.parse_args()
    t0 = time.monotonic()
    rows = list(entries())
    texts = {e["id"]: e["en"] for e in rows if e["en"]}
    if args.marker:
        import marker
        texts = {e["id"]: marker.text(e) for e in rows if e["status"] != "data"} | texts
    texts |= dict(q.split("=", 1) for q in args.qa)
    dialogue = {e["id"] for e in rows if e["box"] == "dialogue"}
    data = build(args.out, args.orig, verify_rom=True,
                 texts={i: "".join(mess.pages(t)) if i in dialogue else t for i, t in texts.items()})
    sha1 = hashlib.sha1(data).hexdigest()
    if args.out == OUT_ROM:
        write_tables(rows, texts)
    print(f"built {args.out} ({len(data)} bytes, sha1 {sha1}) in {time.monotonic() - t0:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
