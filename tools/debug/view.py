"""view.py FILE:ID[-ID]... : show any string in the game's dialogue box, one shot sheet for the lot.

    python -X utf8 tools/debug/view.py MessTalk:1-20 MessScenario:5 "text=Any{nl}line{page}" [--rom R] [--out work/qa/view]
The game's own event supplies the boxes, with the speaker's name stored before the line. OUT/sheet.png has one crop per
page, OUT/<n>/log.txt "VIEW <id> frame <n>". tools/debug/qa_tour.py runs the whole script through show().
"""
import argparse
import re
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import mess  # noqa: E402
from nds_gfx import files  # noqa: E402
from tour import base_state, run  # noqa: E402

EVENT, AT, BOXES = "sc_ev_060", 700, 24  # the event with the most boxes; a frame before its first; messages per run
STEP = 90  # frames per page: the longest page has typed out by then
BOX = "0,116,256,76"  # the dialogue box, on the top screen
ARROW = (240, 182)
PAGE, PROMPT = 0x0B, 0x0F


def units(data, i):
    a, b, c = struct.unpack_from("<3I", data)
    n = (b - a) // 4
    start, = struct.unpack_from("<I", data, a + i * 4)
    end = struct.unpack_from("<I", data, a + (i + 1) * 4)[0] if i + 1 < n else (len(data) - c) // 2
    return list(struct.unpack_from(f"<{end - start - 1}H", data, c + start * 2))  # without the terminator


def speakers():
    """{dialogue id: id of the name string stored before it}"""
    out, last = {}, None
    for e in build.entries():
        if e["box"] == "speaker":
            last = e["id"]
        elif e["box"] == "dialogue":
            out[e["id"]] = last
    return out


def parse(specs, F):
    """[(id, name units, line units)]"""
    names = speakers()
    get = lambda sid: units(F[f"mess/{sid.split(':')[0]}.dat"], int(sid.split(":")[1]))  # noqa: E731
    for n, spec in enumerate(specs):
        if spec.startswith("text="):
            yield f"text{n}", [ord("-")], list(struct.unpack(f"<{len(raw := mess.encode(spec[5:])) // 2}H", raw))[:-1]
            continue
        name, ids = spec.split(":")
        first, _, last = ids.partition("-")
        for i in range(int(first), int(last or first) + 1):
            sid = f"{name}:{i}"
            yield sid, get(names[sid]) if sid in names else [ord("-")], get(sid)


def event_state(rom, out):
    state = out / f"{base_state(rom, out).stem}_{EVENT}.dst"
    if not state.is_file():
        r = run("emu.py", rom, "--out", out / "event", "--state-in", base_state(rom, out), "--script",
                ROOT / "tools/debug/warp.lua", "--var", f"SCENE='{EVENT}'", "--var", "BASE=1", "--debugger", "--frames", AT,
                "--state-out", state)
        if r.returncode or not state.is_file():
            sys.exit(f"{EVENT}: {r.stdout[-300:]}{r.stderr[-300:]}")
    return state


def complete(shots):
    """The shots with the page arrow, i.e. typed to the end; all of them when none has it, so a fault is still seen."""
    done = [p for p in shots if min(Image.open(p).convert("RGB").getpixel(ARROW)) > 200]
    return done or shots


def split(body):
    """A text the build split into pages (mess.pages) holds a terminator after each {page}: the game asks for each part."""
    out = [[]]
    for i, u in enumerate(body):
        if u == 0 and i and body[i - 1] == PAGE:
            out.append([])
        else:
            out[-1].append(u)
    return out


def number(sid):
    """The id's number in build/strings.tsv, "" for a text= row or a line without a speaker."""
    return f"{(build.FILE_NO[sid.split(':')[0]] << 16) + int(sid.split(':')[1]):X}" if sid and ":" in sid else ""


def show(rows, rom, out, state):
    """Run up to BOXES rows through the box. Returns ({id: [shots, one per page]}, error text)."""
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("f0*.png"):
        old.unlink()
    lines, pages, names = [], 0, speakers()
    for sid, name, body in rows:
        while body and body[-1] in (PAGE, PROMPT):  # {page} would show the next string without its speaker
            body = body[:-1]
        parts = split(body)
        pages += sum(-(-(p.count(10) + 1) // 3) for p in parts)
        lines += [f'{{id="{i}", no="{number(s)}", units={{{",".join(map(str, u))}}}}},\n'
                  for i, s, u in (("name", names.get(sid), name), *((sid if p is parts[0] else "more", sid, p) for p in parts))]
    table = out / "strings.lua"
    table.write_text("return {\n" + "".join(lines) + "}\n", "utf-8")
    presses = 2 * pages + 15
    r = run("emu.py", rom, "--out", out, "--state-in", state, "--frames", STEP * presses, "--script",
            ROOT / "tools/debug/view.lua", "--var", f"VIEW_FILE=[[{table.as_posix()}]]", "--var", f"VIEW_PRESSES={presses}",
            "--var", f"STEP={STEP}", "--debugger", "--shot-every", STEP)
    if not (out / "log.txt").is_file():
        return {}, f"no log: {r.stdout[-300:]}{r.stderr[-300:]}"
    log = (out / "log.txt").read_text("utf-8", errors="replace")
    at = [(i, int(f)) for i, f in re.findall(r"^VIEW (\S+) frame (\d+)", log, re.M) if i not in ("name", "more")]
    if not at:
        return {}, f"exit {r.returncode}, no string shown: {log[-300:]}"
    ends = [f for _, f in at[1:]] + [10 ** 9]
    shots = {i: complete([p for p in sorted(out.glob("f0*.png")) if f < int(p.stem[1:]) <= end])
             for (i, f), end in zip(at, ends, strict=True)}
    missed = [i for i, _, _ in rows if not shots.get(i)]
    return shots, f"exit {r.returncode}, not shown: {missed}" if r.returncode or missed else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--rom", default=build.OUT_ROM if build.OUT_ROM.is_file() else build.ORIG_ROM)
    ap.add_argument("--out", default=ROOT / "work/qa/view", type=Path)
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows, state = list(parse(a.ids, files(a.rom))), event_state(a.rom, out)
    with ThreadPoolExecutor(8) as ex:
        done = list(ex.map(lambda i: show(rows[i:i + BOXES], a.rom, out / str(i // BOXES), state), range(0, len(rows), BOXES)))
    shots = {k: v for part, _ in done for k, v in part.items()}
    run("sheet.py", *(p for ps in shots.values() for p in ps), "--crop", BOX, "--zoom", 2, "--cols", 2, "--max", 24,
        "--out", out / "sheet.png")
    bad = [e for _, e in done if e]
    print(f"{len(shots)}/{len(rows)} shown -> {out}", *bad, sep="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
