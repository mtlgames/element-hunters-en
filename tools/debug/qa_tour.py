"""qa_tour.py [NAME-GLOB..] [--jp] : the phase-8 tour, one sheet per name, for tools/phase8_check.py and the reviewers.

    python -X utf8 tools/debug/qa_tour.py                 every sheet of the English build -> work/qa/phase8/tour
    python -X utf8 tools/debug/qa_tour.py --jp            the same names on the dump       -> work/qa/phase8/tour_jp
    python -X utf8 tools/debug/qa_tour.py "say_MessTalk*"  only these (--list prints the names)
Kinds of name:
    say_<file>_<n>   8 strings in the dialogue box (view.py), one crop per page
    list_<name>_<n>  names, descriptions, missions and panels in their menu, swapped in one after the other (lists.py)
    box_<name>       a menu route of menus.txt
    max_, one_<name> the same route with full lists and the largest numbers, or with a one-letter name (stress.lua)
    cold_<name>      the title, character maker and name entry from a cold boot
    pic_<name>_<n>   pictures of one kind (boss names and scan cards), each shown where the game shows the first
    sc_<name>        a scene of scene_table.lua, played on with A
Each run's log (which strings it showed) goes to work/qa/phase8/cover[_jp]/<name>/. A run is skipped while its own
inputs are unchanged, so a text fix repeats only the sheets that hold it. A full run takes a while: start it in the
background.
"""
import argparse
import hashlib
import re
import shutil
import sys
from fnmatch import fnmatch
from functools import cache
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import boxshots  # noqa: E402
import build  # noqa: E402
import lists  # noqa: E402
import view  # noqa: E402
from nds_gfx import files  # noqa: E402
from skill import SCRIPTS  # noqa: E402
from tour import base_state, run  # noqa: E402

sys.path.append(str(SCRIPTS))
from pool import run_pool  # noqa: E402

SAY = {"dialogue"}  # boxes shown through view.py; the wider prompts (talk_ui, event_prompt) are in lists.py
PER_SHEET = 8
FILE_OF = {n: f for f, n in build.FILE_NO.items()}
QA = ROOT / "work/qa/phase8"
# Scenes that show nothing of their own when called over another map: talk (its text is in say_*) and npc placement.
SKIP_SCENES = ("sc_tk*", "*_visit", "*npc")
SCENE_FRAMES = {"sc_a0": 1000, "sc_ev": 5000, "sc_tu": 5000}  # a map only has to come up; an event is played out
OTHER_FRAMES = 2400
COLD = {"cold_title": "title", "cold_charamake": "charamake", "cold_nameentry": "nameentry", "cold_info": "info"}
# menu routes run again with stress.lua, and the ones that show the player's name with a one-letter name
STRESS = "profile record spec ability mission storage make create bank element counter counter_tab report report_line".split()
SHORT = ["profile", "command"]
# Pictures of one kind, shown where the game shows the first: {name: (scene, frames to keep, that picture, the others)}
BOSSES = [f"boss{n:02}" for n in range(1, 14)] + [f"boss{n}_c" for n in ("02", "03", "04", "07", "13")]
PICTURES = {
    "boss": ("sc_BA_Dead_Daiouabu_00", (1035,), "boss04", BOSSES),  # the scan card and "QEX Breakdown!"
    "name": ("sc_BF_App_Enyu_00", (855,), "boss01", BOSSES),  # "QEX Enyu"
    "area": ("sc_a01_s001", (810,), "area_title_01", [f"area_title_{n:02}" for n in range(1, 7)]),
    "tutbg": ("box_tutorial", (1260,), "tutorial_BG_a", [f"tutorial_BG_{c}" for c in "bcdefgh"]),
}


def say_jobs():
    """{name: [string ids]}"""
    ids = {}
    for e in build.entries():
        if e["box"] in SAY and (e["en"] or e["status"] != "data"):
            ids.setdefault(e["id"].split(":")[0], []).append(e["id"])
    return {f"say_{f}_{i // PER_SHEET:03}": v[i:i + PER_SHEET] for f, v in ids.items() for i in range(0, len(v), PER_SHEET)}


def list_jobs():
    """{name: (list, first row, rows)}"""
    out = {}
    for n, lst in lists.LISTS.items():
        rows = lists.rows(n)
        out |= {f"list_{n}_{i // lst.per:02}": (n, rows[i:i + lst.per]) for i in range(0, len(rows), lst.per)}
    return out


def picture_jobs(ids):
    """{name: (scene, frames to keep, [{file number: file number shown in its place}])}, ids = {"stem.ext": number}"""
    out = {}
    for name, (scene, frames, shown, others) in PICTURES.items():
        swaps = []
        for other in others:
            pairs = [(a, a.replace(shown, other)) for a in ids if a.rsplit(".", 1)[0] in (shown, f"scan_{shown}")]
            swaps.append({ids[a]: ids[b] for a, b in pairs if b in ids})
        out |= {f"pic_{name}_{i // 4}": (scene, frames, swaps[i:i + 4]) for i in range(0, len(swaps), 4)}
    return out


def scene_names():
    names = [ln.split("\t")[0] for ln in (ROOT / "tools/debug/scenes.tsv").read_text("utf-8").splitlines() if ln[0] != "#"]
    return [n for n in names if n.startswith("sc_") and not any(fnmatch(n, p) for p in SKIP_SCENES)]


class Tour:
    def __init__(self, rom, tour, cover):
        self.rom, self.tour, self.cover = rom, tour, cover
        self.states = cover.parent / f"{cover.name}_states"
        for d in (tour, cover, self.states):
            d.mkdir(parents=True, exist_ok=True)
        self.files = files(rom)
        self.say, self.lists, self.boxes, self.scenes = say_jobs(), list_jobs(), boxshots.scenes(), scene_names()
        nds = ndspy.rom.NintendoDSRom(Path(rom).read_bytes())
        self.pics = picture_jobs({p.split("/")[-1]: i for p, i in build.iter_files(nds.filenames) if p.startswith("2d/")})
        self.boxes |= {f"max_{n}": self.boxes[f"box_{n}"] for n in STRESS} | {f"one_{n}": self.boxes[f"box_{n}"] for n in SHORT}
        # what every sheet depends on besides its own strings: the code and the fonts; menus and scenes: all but the text
        code = [bytes(nds.arm9)]
        code += [bytes(self.files[f]) for f in sorted(self.files) if f.endswith(".NFTR")]
        self.engine = hashlib.sha1(b"".join(code)).hexdigest()
        art = b"".join(bytes(self.files[f]) for f in sorted(self.files) if not f.startswith("mess/"))
        self.art = hashlib.sha1(code[0] + art).hexdigest()

    def names(self):
        return [*self.say, *self.lists, *self.boxes, *COLD, *self.pics, *self.scenes]

    def text(self, sid):
        name, i = sid.split(":")
        return view.units(self.files[f"mess/{name}.dat"], int(i))

    def rows(self, name):
        return list(view.parse(self.say[name], self.files))

    def key(self, name):
        if name in self.say:
            what = self.engine + repr(self.rows(name))
        elif name in self.lists:
            n, part = self.lists[name]
            what = self.engine + repr((lists.LISTS[n], part)) + self.drawn(name)
        else:
            what = self.art + repr(self.boxes.get(name)) + self.drawn(name)
            if name in self.pics:
                what += repr(self.pics[name])
            elif name.startswith("sc_tu"):
                what += str(SCENE_FRAMES["sc_tu"])
            elif name.startswith(("max_", "one_")):
                what += (ROOT / "tools/debug/stress.lua").read_text("utf-8")
        return hashlib.sha1(what.encode()).hexdigest()

    def drawn(self, name):
        """The text of every string the last run of this name drew: a text fix elsewhere leaves its sheet alone."""
        logs = [p.read_text("utf-8", errors="replace") for p in (self.cover / name).rglob("log.txt")]
        nos = sorted({int(n, 16) for log in logs for n in re.findall(r"^TEXT (\w+)", log, re.M)})
        return repr([(n, self.text(f"{FILE_OF[n >> 16]}:{n & 0xFFFF}")) for n in nos])

    @cache
    def base(self):
        return base_state(self.rom, self.states)

    def sheet(self, name, shots, *args):
        for old in self.tour.glob(f"{name}.png"), self.tour.glob(f"{name}_[2-9].png"):
            for p in old:
                p.unlink()
        r = run("sheet.py", *shots, *args, "--out", self.tour / f"{name}.png")
        for p in (self.cover / name).glob("*.png"):
            if p.stem != "final":  # tools/phase8_check.py measures the centred texts on it
                p.unlink()
        if r.returncode:
            print(name, r.stderr[-300:], flush=True)
        return r.returncode

    def go(self, name):
        out = self.cover / name
        if name in self.say:
            rows = self.rows(name)
            shots, bad = view.show(rows, self.rom, out, self.event)
            if bad:  # one shot per page can miss the blinking arrow: a second, shifted pass must catch what the first did not
                again, bad2 = view.show(rows[1:] + rows[:1], self.rom, out / "again", self.event)
                first, second = (set(re.findall(r"'([^']+)'", b)) for b in (bad, bad2))
                if first and first <= again.keys() and not first & second:
                    shots |= {i: again[i] for i in first}
                    bad = ""
            shots =[p for ps in shots.values() for p in ps]
            args = ("--crop", view.BOX, "--zoom", 2, "--cols", 1 if len(shots) <= 13 else 2, "--max", 26)
        elif name in self.lists:
            n, part = self.lists[name]
            shots, bad = lists.show(n, part, self.rom, out, self.screens[n])
            args = ("--crop", lists.LISTS[n].crop, "--zoom", 2, "--cols", lists.LISTS[n].cols, "--max", 60)
        elif name in self.pics:
            shots, bad = self.pictures(name, out)
            args = ("--div", 1, "--cols", len(self.pics[name][1]) if len(self.pics[name][1]) > 1 else 4)
        else:
            shots, bad = self.play(name, out)
            args = ("--div", 1, "--cols", 4, "--max", 16, "--changed", 0.03)  # 1544 px high: readers shrink taller ones
        if bad or not shots:
            print(name, bad, flush=True)
            return 1
        return self.sheet(name, shots, *args)

    def play(self, name, out):
        """A menu route or a scene: all its shots."""
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        if name in self.boxes:
            start, keys = self.boxes[name]
            stress = [] if name.startswith("box_") else ["--script", ROOT / "tools/debug/stress.lua"]
            stress += ["--var", "SHORT=1"] if name.startswith("one_") else []
            _, bad = boxshots.shoot(self.rom, self.cover, self.starts[start], name, keys, *stress)
            (self.cover / f"{name}.png").unlink(missing_ok=True)
            return sorted(out.glob("f0*.png")), "" if bad == "ok" else bad
        if name in COLD:
            bad = self.warp(COLD[name], out, 2800, cold=True)
            return sorted(out.glob("f0*.png")), bad
        bad = self.warp(name, out, SCENE_FRAMES.get(name[:5], OTHER_FRAMES), "--mash", 90)
        return [p for p in sorted(out.glob("f0*.png")) if int(p.stem[1:]) >= 640], bad  # the warp's own presses end at 636

    def warp(self, scene, out, frames, *args, cold=False):
        start = [] if cold else ["--state-in", self.base(), "--var", "BASE=1"]
        r = run("emu.py", self.rom, "--out", out, *start, "--script", ROOT / "tools/debug/warp.lua", "--script",
                ROOT / "tools/debug/textlog.lua", "--var", f"SCENE='{scene}'", "--debugger", "--frames", frames,
                "--shot-every", 45, *args)
        log = (out / "log.txt").read_text("utf-8", errors="replace") if (out / "log.txt").is_file() else ""
        ok = r.returncode == 0 and ("SCENE_OK" in log or not scene.startswith("sc_"))
        return "" if ok else f"exit {r.returncode}: {log[-200:]}"

    def pictures(self, name, out):
        """One run per picture, swapped in for the one the scene opens."""
        scene, frames, swaps = self.pics[name]
        shutil.rmtree(out, ignore_errors=True)
        shots = []
        for i, swap in enumerate(swaps):
            d = out / str(i)
            d.mkdir(parents=True)
            lua = "{" + ", ".join(f"[{a}] = {b}" for a, b in swap.items()) + "}"
            bad = self.warp(scene, d, max(frames) + 30, "--var", f"FILESWAP={lua}", cold=scene.startswith("box_"))
            if bad:
                return [], bad
            for f in frames:
                shots.append((d / f"f{f:06}.png").replace(out / f"{i}_{f:06}.png"))
        return shots, ""

    def stale(self, names):
        """The names whose sheet was made from other inputs than today's, or not at all."""
        return [n for n in names if not (self.cover / n / "done").is_file() or not (self.tour / f"{n}.png").is_file()
                or (self.cover / n / "done").read_text("utf-8") != self.key(n)]

    def main(self, names, jobs):
        todo = self.stale(names)
        if any(n in self.say for n in todo):
            self.event = view.event_state(self.rom, self.states)
        self.screens = {n: lists.screen(self.rom, self.states, n) for n in sorted({self.lists[n][0] for n in todo if n in self.lists})}
        self.starts = {s: boxshots.start_state(self.rom, self.states, self.base(), s)
                       for s in sorted({self.boxes[n][0] for n in todo if n in self.boxes})}
        if any(n in self.scenes for n in todo):
            self.base()
        done = run_pool(names, self.go, workers=jobs, key=self.key, marker=lambda n: self.cover / n / "done")
        bad = {n: r for n, r in done.items() if r not in ("ok", "skipped")}
        print(f"{len(done) - len(bad)}/{len(done)} sheets -> {self.tour}", *bad.items(), sep="\n")
        return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("globs", nargs="*", default=["*"])
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--check", action="store_true", help="make nothing; exit 1 when a sheet is missing or out of date")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    end = "_jp" if a.jp else ""
    t = Tour(build.ORIG_ROM if a.jp else build.OUT_ROM, QA / f"tour{end}", QA / f"cover{end}")
    names = [n for n in t.names() if any(fnmatch(n, g) for g in a.globs)]
    if a.list:
        print(*names, sep="\n")
        return 0
    if a.check:
        old = t.stale(names)
        print(f"{len(names) - len(old)}/{len(names)} sheets up to date", *old[:20], sep="\n")
        return 1 if old else 0
    return t.main(names, a.jobs)


if __name__ == "__main__":
    sys.exit(main())
