"""tour.py ROM OUT SCENE[:FRAMES[:MASH]]... : warp to several scenes side by side; one state and one sheet per scene.

    python -X utf8 tools/debug/tour.py work/marker.nds work/qa/m sc_a00_s001 sc_ev_140:1500:90
FRAMES run from the end of the new game (default 900); MASH presses A every MASH frames. The boot is played once per
ROM and kept as a state (OUT/base_<sha1>.dst), so a scene takes a few seconds. Writes OUT/SCENE.png and OUT/SCENE.dst.
"""
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

NEWGAME = ROOT / "tools/debug/newgame.txt"


def run(script, *args):
    return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/{script}", *map(str, args)], cwd=ROOT,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
    # no timeout here: emu.py has its own, and queueing for a slot behind other repos is not a hang


def base_state(rom, out):
    state = out / f"base_{hashlib.sha1(Path(rom).read_bytes()).hexdigest()[:8]}.dst"
    if not state.is_file():
        r = run("emu.py", rom, "--out", out / "base", "--route", NEWGAME, "--frames", 2280, "--state-out", state)
        if r.returncode or not state.is_file():
            sys.exit(f"base state failed: {r.stdout[-300:]}{r.stderr[-300:]}")
    return state


def visit(rom, out, base, job):
    scene, frames, mash = (job.split(":") + ["900", "0"][job.count(":"):])[:3]
    d = out / scene
    r = run("emu.py", rom, "--out", d, "--state-in", base, "--state-out", out / f"{scene}.dst", "--script",
            ROOT / "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--var", "BASE=1", "--debugger",
            "--frames", frames, "--shot-every", 50, *(["--mash", mash] if mash != "0" else []))
    ok = r.returncode == 0 and "SCENE_OK" in (d / "log.txt").read_text("utf-8", errors="replace")
    run("sheet.py", d, "--changed", "0.02", "--cols", 7, "--div", 1, "--max", 14, "--out", out / f"{scene}.png")
    return scene, ok


def main():
    rom, out = sys.argv[1], Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    base = base_state(rom, out)
    with ThreadPoolExecutor(4) as ex:  # emu.py shares 8 emulator slots with every other repo on this machine
        results = list(ex.map(lambda job: visit(rom, out, base, job), sys.argv[3:]))
    for scene, ok in results:
        print(scene, "ok" if ok else "FAIL")
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    sys.exit(main())
