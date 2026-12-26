"""jp_left.py: Japanese left in the built ROM's game text (mess/*.dat, UTF-16). The debug menu ("data" entries) stays.

The skill's jp_left.py scans Shift-JIS or a byte table, so it finds nothing in this game's UTF-16 files."""
import re
import sys
from pathlib import Path

import ndspy.rom

import build
import mess

JAPANESE = re.compile("[぀-ヿ㐀-鿿ｦ-ﾟ]")


def main():
    rom = ndspy.rom.NintendoDSRom(build.OUT_ROM.read_bytes())
    data = {e["id"] for e in build.entries() if e["status"] == "data"}
    left, seen = [], 0
    for path, fid in build.iter_files(rom.filenames):
        if path.startswith("mess/") and path.endswith(".dat"):
            for i, raw in enumerate(mess.unpack(rom.files[fid])[0]):
                key, seen = f"{Path(path).stem}:{i}", seen + 1
                if key not in data and JAPANESE.search(mess.decode(raw)):
                    left.append(key)
    print(f"jp_left: {len(left)} of {seen} strings hold Japanese (debug menu excluded){': ' + ' '.join(left[:20]) if left else ''}")
    return 1 if left or not seen else 0


if __name__ == "__main__":
    sys.exit(main())
