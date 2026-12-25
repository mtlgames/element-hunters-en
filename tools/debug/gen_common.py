"""Scene names and event-list maps read from the dump."""
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from nds_gfx import files  # noqa: E402

FIRST_NAME, SCENES = 235, 388
F = files()


def strings(name):
    d = F[name]
    a, b, c = struct.unpack_from("<3I", d)
    off = [*struct.unpack_from(f"<{(b - a) // 4}I", d, a), (len(d) - c) // 2]
    return [d[c + s * 2:c + e * 2].decode("utf-16le", "replace").rstrip("\0") for s, e in zip(off, off[1:])]


def names():
    return strings("mess/MessDeBug.dat")[FIRST_NAME:FIRST_NAME + SCENES]


def event_maps():
    """script number -> the first map whose event list runs it"""
    out = {}
    for letter in "ABCDEFG":
        d = F[f"bindata/SJEvent{letter}List.bin"]
        for o in range(len(d) % 12, len(d), 12):
            script, scene = struct.unpack_from("<HH", d, o)
            out.setdefault(script, scene)
    return out
