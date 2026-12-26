"""lists.py : the texts of menus that a new game shows one of (names, descriptions, missions, panels), in their own box.

Each LISTS row names a screen (the start map and keys that lead up to it, then the keys to play and shoot) and which of
its strings to swap for which others, so every text of a table shows without an inventory or a finished game. Used by
qa_tour.py; to look at one: python -X utf8 tools/debug/qa_tour.py "list_arms_00*".
"""
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import boxmap  # noqa: E402
import build  # noqa: E402
from boxshots import scenes, start_state  # noqa: E402
from tour import base_state, run  # noqa: E402

BOTTOM = "0,264,256,120"  # the scrolling panel of the bottom screen
TALK = "up@110 a . . . . . a . . . . ."  # lab map: the reception menu
LOAD_SCREEN = {"MessEvent:97", "MessEvent:98"}  # ":" and "%" beside its numbers, no message: see box_load
COUNTER =" ".join(scenes()["box_counter_tab"][1][:33])  # lobby: the counter, up to the choice of an area


@dataclass
class List:
    start: str
    keys: str       # from the start map to one press before the screen
    play: str
    crop: str
    per: int        # rows on one sheet
    cols: int
    slots: list     # [(string the screen shows, [the strings to show there instead])]


def ids(file, first, last):
    return [f"{file}:{i}" for i in range(first, last + 1)]


def mode(*groups):
    return [f"MessMode:{i}" for a, b, g in boxmap.MODE if g in groups for i in range(a, b + 1)]


PROMPTS = ids("MessTalk", 2053, 2053) + ids("MessTalk", 2057, 2063) + ids("MessTalk", 2066, 2078)  # the rest are buttons

LISTS = {
    "arms": List("MAP sc_a00_s005", TALK + " a . . . . a . . . . a . .", "a . !", "24,276,216,50", 32, 2,
                 [("MessName:193", ids("MessName", 0, 480) + mode("storage_label")), ("MessName:482", ids("MessName", 481, 501)),
                  ("MessName:747", ids("MessName", 747, 752))]),
    "element": List("MAP sc_a00_s005", TALK + " down down a . . . . t182,105 .", "a . . ! t18,150 . ! down@24 ! down@24 ! down@24 !",
                    BOTTOM, 3, 2,
                    [("MessName:551", ids("MessName", 502, 621)), ("MessInfo:49", ids("MessInfo", 0, 118)),
                     ("MessInfo:168", ids("MessInfo", 119, 237))]),
    "spec": List("MAP sc_a00_s001", "start@12 . . down a .", "t182,105 a . down@24 ! down@24 !", BOTTOM, 8, 2,
                 [("MessMenu:67", ids("MessMenu", 18, 136)), ("MessName:760", ids("MessName", 753, 769)),
                  ("MessName:777", ids("MessName", 770, 786))]),
    "mission": List("MAP sc_a00_s002", COUNTER, "a . . . a . . . ! a . . . down@24 . ! down@24 . down@24 . ! down@24 . !", BOTTOM, 4, 2,
                    [("MissionTxt:84", ids("MissionTxt", 0, 167)[::2]), ("MissionTxt:85", ids("MissionTxt", 1, 167)[::2]),
                     ("MessName:806", ids("MessName", 802, 883) + ids("MessName", 787, 801) + ids("MessName", 741, 746)),
                     ("MessMode:122", mode("area_name"))]),
    "report": List("MODE 12", "down@40 down@40 a . down@40", "a . . !", "0,192,256,192", 8, 2,
                   [("MessMode:143", mode("report_label")),
                    ("MessMode:160", mode("report_news") + ["MessMode:146", "MessMode:158", "MessMode:29"])]),
    "panel": List("MAP sc_a00_s005", TALK + " a . . . .", "a . . !", "0,0,256,192", 8, 2,
                  [("MessMode:34", mode("head", "head_wide")), ("MessMode:42", mode("line")), ("MessMode:64", mode("body"))]),
    "prompt": List("MAP sc_a00_s002", "down@30 left@75 up@30 .", "a . . . . . . . . . . . . !", "0,120,256,72", 8, 2,
                   [(f"MessTalk:{i}", ids("MessEvent", 0, 83) + PROMPTS) for i in (2070, 2072)]),  # a question runs on into 2072
    "save": List("MODE 22", ". .", "a . !", "0,120,256,72", 8, 2, [("MessEvent:86", ids("MessEvent", 84, 103))]),
    "make": List("MAP sc_a00_s005", TALK + " down .", "a . . . . !", "0,0,256,384", 2, 2,
                 [("MessMode:1", ["MessMode:1", "MessMode:2"])]),
    "talkmenu": List("MAP sc_a00_s005", "up@110 a . . . . .", "a . . . . . !", "0,192,256,192", 6, 2,
                     [(f"MessTalk:{2054 + n}", ids("MessTalk", 2079 + n, 2099)[::3]) for n in range(3)]),
}


def number(sid):
    name, i = sid.split(":")
    return (build.FILE_NO[name] << 16) + int(i)


def rows(name):
    """[{slot id: id to show}], one per shot of the list; shorter tables start over."""
    slots = LISTS[name].slots
    shown = {e["id"] for e in build.entries() if e["jp"]}
    slots = [(slot, [i for i in table if i in shown and i not in LOAD_SCREEN]) for slot, table in slots]
    return [{slot: table[k % len(table)] for slot, table in slots} for k in range(max(len(t) for _, t in slots))]


def screen(rom, out, name):
    """A state on the screen before the list's own."""
    lst = LISTS[name]
    base = base_state(rom, out)
    state = out / f"{base.stem}_list_{name}.dst"
    if not state.is_file():
        start = start_state(rom, out, base, lst.start)
        route = out / f"list_{name}.txt"
        held = [(k.split("@") + ["8"])[:2] for k in lst.keys.split()]
        route.write_text("".join(f"{n} {'-' if k == '.' else k}\n62 -\n" for k, n in held), "utf-8", newline="\n")
        r = run("emu.py", rom, "--out", out / f"list_{name}", "--state-in", start, "--route", route, "--shot-every", 124,
                "--state-out", state)
        if r.returncode or not state.is_file():
            sys.exit(f"list {name}: {r.stdout[-300:]}{r.stderr[-300:]}")
    return state


def show(name, part, rom, out, state):
    """Shoot these rows of the list. Returns ([shots in order], error text)."""
    lst = LISTS[name]
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    table = out / "rows.lua"
    table.write_text("return {\n" + "".join("{" + ", ".join(f"[{number(a)}] = {number(b)}" for a, b in row.items()) + "},\n"
                                            for row in part) + "}\n", "utf-8")
    r = run("emu.py", rom, "--out", out, "--state-in", state, "--frames", 10 ** 6, "--timeout", 600, "--script",
            ROOT / "tools/debug/textlog.lua", "--script", ROOT / "tools/debug/lists.lua", "--var",
            f"ROWS_FILE=[[{table.as_posix()}]]", "--var", f"START=[[{state.as_posix()}]]", "--var", f"PLAY='{lst.play}'",
            "--debugger")
    shots = sorted(out.glob("[0-9]*_*.png"))
    want = len(part) * lst.play.split().count("!")
    log = (out / "log.txt").read_text("utf-8", errors="replace") if (out / "log.txt").is_file() else ""
    missed = [i for row in part for i in row.values() if f"TEXT {number(i):X} " not in log]
    bad = f"exit {r.returncode}, {len(shots)}/{want} shots, never drawn: {missed} {r.stderr[-200:]}"
    return shots, bad if r.returncode or len(shots) != want or missed else ""
