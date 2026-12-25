"""build.py: build build/element-hunters_en.nds from rom/Element Hunters (Japan).nds.

    python -X utf8 tools/build.py                            the English build (script/*.json "en", fonts)
    python -X utf8 tools/build.py --marker --out work/x.nds  every untranslated line replaced by "[id] marker text"
    python -X utf8 tools/build.py --qa MessTalk:3="Hello"    one line replaced (tags as in tools/mess.py), repeatable
Checks rom.sha1 before reading the dump.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import ndspy.rom

from check_rom import ROOT, check as check_rom
import mess
import ndsrom

ORIG_ROM = ROOT / "rom" / "Element Hunters (Japan).nds"
OUT_ROM = ROOT / "build" / "element-hunters_en.nds"


def iter_files(folder, prefix=""):
    for i, name in enumerate(folder.files):
        yield prefix + name, folder.firstID + i
    for name, sub in folder.folders:
        yield from iter_files(sub, prefix + name + "/")


def entries():
    for path in sorted((ROOT / "script").glob("*.json")):
        yield from json.loads(path.read_text("utf-8"))["entries"]


def build(out_path=OUT_ROM, orig_path=ORIG_ROM, verify_rom=True, texts=None):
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
    data = ndsrom.save(rom, orig)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return data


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
    data = build(args.out, args.orig, verify_rom=True, texts=texts)
    sha1 = hashlib.sha1(data).hexdigest()
    print(f"built {args.out} ({len(data)} bytes, sha1 {sha1}) in {time.monotonic() - t0:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
