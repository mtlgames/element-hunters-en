"""build.py: build build/element-hunters_en.nds from rom/Element Hunters (Japan).nds.

Phase 3: identity build (unpack and repack mess/*.dat with no edits, save via ndsrom.save).
Checks rom.sha1 before reading the dump.
"""
import argparse
import hashlib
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


def build(out_path=OUT_ROM, orig_path=ORIG_ROM, verify_rom=True):
    if verify_rom:
        check_rom()
    orig = Path(orig_path).read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    for path, fid in iter_files(rom.filenames):
        if path.startswith("mess/") and path.endswith(".dat"):
            strings, groups = mess.unpack(rom.files[fid])
            rom.files[fid] = bytearray(mess.pack(strings, groups))
    data = ndsrom.save(rom, orig)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=OUT_ROM, type=Path, help="output .nds path")
    ap.add_argument("--orig", default=ORIG_ROM, type=Path, help="original Japanese .nds path")
    args = ap.parse_args()
    t0 = time.monotonic()
    data = build(args.out, args.orig, verify_rom=True)
    sha1 = hashlib.sha1(data).hexdigest()
    print(f"built {args.out} ({len(data)} bytes, sha1 {sha1}) in {time.monotonic() - t0:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
