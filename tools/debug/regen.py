"""regen.py [scene_states args]: state + proof shot for every scene in scenes.tsv, from a cold boot.

scene_states.py has no way to pass --debugger to emu.py, and the warp hooks miss under JIT: add it here.
    python -X utf8 tools/debug/regen.py [--rom R] [--jobs N] [--resume]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import scene_states  # noqa: E402

_run = scene_states.emu_run
scene_states.emu_run = lambda rom, out, *a: _run(rom, out, *a, "--debugger", "--var", "SKIP_RENDER=1")

if __name__ == "__main__":
    built = ROOT / "build" / "element-hunters_en.nds"
    args = sys.argv[1:]
    for flag, value in (("--rom", built if built.is_file() else ROOT / "rom" / "Element Hunters (Japan).nds"),
                        ("--warp", ROOT / "tools/debug/warp.lua"), ("--out", ROOT / "work/states"), ("--jobs", 4)):
        if flag not in args:
            args += [flag, str(value)]
    sys.exit(scene_states.main(["regen", str(ROOT / "tools/debug/scenes.tsv"), *args]))
