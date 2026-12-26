"""phase8_check.py: phase 8 (QA in the emulator) is done when this exits 0.

Builds, smoke-boots, runs the repo check, then on the tour in work/qa/phase8 (tools/debug/qa_tour.py):
every sheet comes from this build; every one has a visual-QA verdict; every string was drawn (docs/text_unshown.tsv
lists the ones no player can see); every redrawn picture was opened in a run; centred texts are centred
(docs/centred.tsv); every text fits its box (boxmap.py).

After a new tour, before the reviews (S = the skill's scripts/, Q = work/qa/phase8):
    qa_gate.py init work/qa/manifest.tsv Q/tour --glob "*.png" --build build/element-hunters_en.nds --text-src "script/**"
        --export build/text.tsv --cover Q/cover --strings build/strings.tsv --ignore "docs/**" "work/**" "tests/**" "*.md"
        ".*/**" "tools/debug/**" tools/phase8_check.py
    qa_gate.py todo work/qa/manifest.tsv work/qa/verdicts --size 24 --out-dir Q/chunks
    vqa.py AGENT Q/chunks/*.txt --verdicts work/qa/verdicts --batch 6 --jobs 8 (no --jp: full-screen pairs get shrunk)
"""
import re
import subprocess
import sys
from pathlib import Path

import ndspy.rom

import build
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "work/qa/phase8"
UNUSED = {"mode_selectOBJ", "game_info", "keyconfig", "labo_down_bg02"}  # no code loads them (docs/re/graphics.md)
FRESH = {"element_cord_obj": "box_code"}  # opened before that run's log starts: the state it starts from holds it


def unopened(rom, orig, logs):
    """Changed 2d/ pictures that no log says the game opened ("FILE <number>", textlog.lua)."""
    names = {i: p for p, i in build.iter_files(rom.filenames) if p.startswith("2d/")}
    seen = {int(n) for log in logs for n in re.findall(r"^FILE (\d+) frame", log, re.M)}
    stem = lambda p: p.split("/")[-1].rsplit(".", 1)[0]  # noqa: E731
    return [p for i, p in names.items() if rom.files[i] != orig.files[i] and i not in seen
            and stem(p) not in UNUSED | set(FRESH)]


def centred():
    """[inkbox.py arguments], one per line of docs/centred.tsv: run, x,y,w,h inside the box, text colour, what."""
    rows = [ln.split("\t") for ln in (ROOT / "docs/centred.tsv").read_text("utf-8").splitlines() if ln and ln[0] != "#"]
    return [[f"{QA}/cover/{run}/final.png", rect, "--ink", ink] for run, rect, ink, _ in rows]


def main():
    bad = []

    def step(*args):
        print(f"== {' '.join(str(a) for a in args)}", flush=True)
        # stdin: the harness has no valid one, and inheriting it raises WinError 6
        if subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL).returncode:
            bad.append(Path(args[0]).name)

    step("tools/build.py")
    if bad:
        return "the build failed"
    step("tools/smoke.py")
    step("tools/check.py")
    step("tools/boxmap.py")
    step("tools/debug/qa_tour.py", "--check")
    step(f"{SCRIPTS}/qa_gate.py", "check", ROOT / "work/qa/manifest.tsv", ROOT / "work/qa/verdicts")
    step(f"{SCRIPTS}/textcover.py", QA / "cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv")
    for args in centred():
        step(f"{SCRIPTS}/inkbox.py", *args)
    logs = [p.read_text("utf-8", errors="replace") for p in (QA / "cover").rglob("log.txt")]
    rom, orig = (ndspy.rom.NintendoDSRom(Path(p).read_bytes()) for p in (build.OUT_ROM, build.ORIG_ROM))
    left = unopened(rom, orig, logs)
    print(f"== pictures never opened: {left or 'none'}")
    if left:
        bad.append("pictures")
    print(f"phase 8: {'FAILED: ' + ', '.join(bad) if bad else 'ok'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
