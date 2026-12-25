"""view.py FILE:ID[-ID]... : show any string in the game's dialogue box, one shot sheet for the lot.

    python -X utf8 tools/debug/view.py MessTalk:1-20 MessScenario:5 "text=Any{nl}line{page}" [--rom R] [--out work/qa/view]
The game's own event sc_ev_140 supplies the boxes; mashing A moves to the next one. log.txt gets "VIEW <id>".
"""
import argparse
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import mess  # noqa: E402
from nds_gfx import files  # noqa: E402
from skill import SCRIPTS  # noqa: E402


def units(data, i):
    a, b, c = struct.unpack_from("<3I", data)
    n = (b - a) // 4
    start, = struct.unpack_from("<I", data, a + i * 4)
    end = struct.unpack_from("<I", data, a + (i + 1) * 4)[0] if i + 1 < n else (len(data) - c) // 2
    return list(struct.unpack_from(f"<{end - start - 1}H", data, c + start * 2))  # without the terminator


def parse(specs, F):
    for n, spec in enumerate(specs):
        if spec.startswith("text="):
            yield f"text{n}", list(struct.unpack(f"<{len(raw := mess.encode(spec[5:])) // 2}H", raw))[:-1]
            continue
        name, ids = spec.split(":")
        first, _, last = ids.partition("-")
        for i in range(int(first), int(last or first) + 1):
            yield f"{name}:{i}", units(F[f"mess/{name}.dat"], i)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    built = ROOT / "build" / "element-hunters_en.nds"
    ap.add_argument("--rom", default=built if built.is_file() else ROOT / "rom" / "Element Hunters (Japan).nds")
    ap.add_argument("--out", default=ROOT / "work/qa/view", type=Path)
    a = ap.parse_args()
    rows = list(parse(a.ids, files(a.rom)))
    a.out.mkdir(parents=True, exist_ok=True)
    table = a.out.resolve() / "strings.lua"
    table.write_text("return {\n" + "".join(
        f'{{id="{i}", units={{{",".join(map(str, u))}}}}},\n' for i, u in rows) + "}\n", "utf-8")
    frames = 3200 + 250 * len(rows)
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(a.rom), "--out", str(a.out),
                        "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/view.lua"),
                        "--var", "SCENE='sc_ev_140'", "--var", f"VIEW_FILE=[[{table.as_posix()}]]", "--debugger",
                        "--frames", str(frames), "--mash", "90", "--shot-every", "75", "--sheet"], cwd=ROOT)
    log = (a.out / "log.txt").read_text("utf-8", errors="replace")
    missed = [i for i, _ in rows if f"VIEW {i} " not in log]
    print(f"{len(rows) - len(missed)}/{len(rows)} shown -> {a.out}")
    return r.returncode or (1 if missed else 0)


if __name__ == "__main__":
    sys.exit(main())
