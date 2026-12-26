"""boxshots.py ROM OUT [SCENE...] : one shot of every text box (the box_ scenes of menus.txt).

    python -X utf8 tools/build.py --marker --out work/marker.nds
    python -X utf8 tools/debug/boxshots.py work/marker.nds work/qa/boxes          writes OUT/<scene>.png
Used to measure docs/boxes.tsv: in a marker build every line must show its closing "]". The slow part, the warp to a
map or mode, is played once each and kept as a state per ROM; the key presses then run from it, with the text log.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tour import ROOT, base_state, run

MENUS = ROOT / "tools/debug/menus.txt"
LANDED = {"MAP": 1000, "MODE": 1580}  # frames until the start point is up and stands still


def scenes():
    """{name: (start line, DO keys)}"""
    out = {}
    for line in MENUS.read_text("utf-8").splitlines():
        if line.startswith("box_"):
            name, kind, rest = line.split(None, 2)
            start, keys = out.get(name, (None, []))
            out[name] = (start, rest.split()) if kind == "DO" else (f"{kind} {rest}", keys)
    return out


def start_state(rom, out, base, start):
    kind, what = start.split()
    state = out / f"{base.stem}_{what}.dst"
    if not state.is_file():
        # a map is a scene of its own; a mode is reached through any scene that starts there, with its keys cut off
        name = what if kind == "MAP" else next(n for n, (s, _) in scenes().items() if s == start)
        extra = ["--state-in", base, "--var", "BASE=1"] if kind == "MAP" else []
        r = run("emu.py", rom, "--out", out / f"start_{what}", "--script", ROOT / "tools/debug/warp.lua", "--var",
                f"SCENE='{name}'", "--var", "NO_KEYS=1", "--debugger", "--frames", LANDED[kind], "--state-out", state, *extra)
        if r.returncode or not state.is_file():
            sys.exit(f"{start}: {r.stdout[-300:]}{r.stderr[-300:]}")
    return state


def shoot(rom, out, state, name, keys, *extra):
    route = out / f"{name}.txt"
    held = [(k.split("@") + ["8"])[:2] for k in keys]
    route.write_text("".join(f"{n} {'-' if k == '.' else k}\n62 -\n" for k, n in held), "utf-8", newline="\n")
    r = run("emu.py", rom, "--out", out / name, "--state-in", state, "--route", route, "--shot-every", 62,
            "--script", ROOT / "tools/debug/textlog.lua", "--debugger", *extra)
    final = out / name / "final.png"
    if r.returncode or not final.is_file():
        return name, f"FAIL {r.stdout[-200:]}"
    (out / f"{name}.png").write_bytes(final.read_bytes())
    return name, "ok"


def main():
    rom, out = sys.argv[1], Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    todo = {k: v for k, v in scenes().items() if not sys.argv[3:] or k in sys.argv[3:]}
    base = base_state(rom, out)
    with ThreadPoolExecutor(4) as ex:  # emu.py shares 8 emulator slots with every other repo on this machine
        starts = sorted({s for s, _ in todo.values()})
        states = dict(zip(starts, ex.map(lambda s: start_state(rom, out, base, s), starts)))
        results = list(ex.map(lambda kv: shoot(rom, out, states[kv[1][0]], kv[0], kv[1][1]), todo.items()))
    bad = [r for r in results if r[1] != "ok"]
    print(f"{len(results) - len(bad)}/{len(results)} ok -> {out}", *bad, sep="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sys.exit(main())
