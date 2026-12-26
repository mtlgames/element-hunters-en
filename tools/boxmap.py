"""boxmap.py: which box each string is drawn in, and the width gate (phase 5 check).

    python -X utf8 tools/boxmap.py          fail on a group with no measured box or shot, or an English line too wide

docs/boxes.tsv has one row per group: group, wrap, line_max (px), shot, note. The note starts with "lines=N", then
optional "last=PX" (last line of a page: the page arrow sits there), "gap=-1" (menus set letters 1 px tighter than the
font), "font=LC8.NFTR" and "scroll=1" (more lines than N are fine). The skill's boxes.py checks rows and shots, lint() below checks the pixels.
"""
import re
import subprocess
import sys

import build
import fonts
import mess
from check_rom import ROOT
from skill import SCRIPTS

BOXES = ROOT / "docs" / "boxes.tsv"

# MessMode string ranges (first, last, group). Panels: head = title line, line = the line under it, body = the rest.
MODE = [
    (0, 0, "unused"), (1, 2, "button"), (3, 3, "head"), (4, 4, "line"), (5, 5, "body"), (6, 6, "head"), (7, 7, "line"),
    (8, 8, "body"), (9, 11, "button"), (12, 12, "head"), (13, 13, "line"), (14, 14, "body"), (15, 15, "head"),
    (16, 16, "line"), (17, 17, "body"), (18, 18, "head"), (19, 19, "line"), (20, 21, "body"), (22, 28, "storage_label"),
    (29, 29, "count"), (30, 39, "head_wide"), (40, 46, "line"), (47, 97, "body"), (98, 98, "unused"), (99, 108, "counter_label"),
    (109, 109, "head"), (110, 110, "body"), (111, 111, "head"), (112, 112, "body"), (113, 113, "head"), (114, 114, "body"),
    (115, 115, "head"), (116, 116, "body"), (117, 117, "head"), (118, 118, "body"), (119, 119, "head"), (120, 120, "body"),
    (121, 134, "area_name"), (135, 135, "head_wide"), (136, 136, "body"), (137, 137, "head_wide"), (138, 138, "body"),
    (139, 139, "head_wide"), (140, 140, "body"), (141, 141, "head_wide"), (142, 142, "body"), (143, 144, "report_label"),
    (145, 145, "report_label"), (146, 147, "report_result"), (148, 155, "separator"), (156, 158, "report_line"),
    (159, 163, "report_news"), (164, 183, "name_grid"), (184, 186, "name_button"), (187, 190, "name_tab"),
    (191, 191, "name_default"), (192, 195, "prompt"), (196, 196, "head"), (197, 197, "body"), (198, 201, "body"),
    (202, 203, "body"), (204, 210, "separator"), (211, 211, "head"), (212, 213, "body"), (214, 214, "head"), (215, 216, "body"),
    (217, 217, "head"), (218, 219, "body"), (220, 220, "head"), (221, 223, "body"), (224, 224, "head"), (225, 226, "body"),
    (227, 227, "head"), (228, 229, "body"), (230, 230, "head"), (231, 232, "body"), (233, 233, "head"), (234, 235, "body"),
]
# Other boxes keep the name script/*.json gives them, except:
RENAME = {"menu_title": "button", "menu_set": "button", "menu_config": "unused", "menu_guide": "unused", "menu_info_hdr": "unused",
          "menu_action": "unused", "menu_button": "unused", "talk_ui": "prompt", "event_prompt": "prompt", "speaker": "speaker",
          "arms_desc": "info_desc", "ability_desc": "info_desc", "armor_name": "arms_name", "mode_rank": "separator",
          "qex_name": "boss_name", "element_state": "unused", "oped_credit_end": "oped_ed"}


def group(entry):
    name, idx = entry["id"].split(":")
    idx = int(idx)
    if name == "MessMode":
        return next(g for a, b, g in MODE if a <= idx <= b)
    if name == "MessEvent":
        if idx == 35:
            return "info_desc"  # the spec box of an element without arms
        if 84 <= idx <= 96 or 99 <= idx <= 103:
            return "prompt_small"  # save, load and delete screens: 12 px line pitch
        if entry["box"] == "event_label":
            return "mission_type" if idx in (45, 46) else "target_boss" if idx in (48, 52, 53) else "target_label"
        if idx in (55, 58, 97, 98):
            return "separator"
    if name == "MessTalk" and idx in (2054, 2055, 2056, 2064, 2065):
        return "talk_menu"
    return RENAME.get(entry["box"], entry["box"])


def boxes():
    """{group: {max, last, lines, gap, font, shot}}"""
    out = {}
    for line in BOXES.read_text("utf-8").splitlines():
        if line and not line.startswith("#"):
            name, _, width, _, note = line.split("\t")
            opts = dict(re.findall(r"(\w+)=(\S+)", note))
            out[name] = {"max": int(width), "last": int(opts.get("last", width)), "lines": int(opts["lines"]),
                         "gap": int(opts.get("gap", 0)), "font": opts.get("font", "LC12.NFTR"), "scroll": "scroll" in opts,
                         "chars": int(opts.get("chars", 0))}
    return out


def widths(text, box):
    """Pixel width of each line as this box draws it."""
    out = []
    for line, px in zip(text.split("{nl}"), fonts.line_widths(text, box["font"])):
        out.append(px + box["gap"] * len(fonts.TAG.sub("", line)))
    return out


def lint(entry, text, box):
    """Problems of one English string in its box."""
    if entry["box"] == "dialogue" and len(pages := mess.pages(text, box["lines"])) > 1:
        return [p for page in pages for p in lint(entry, page, box)]
    try:
        px = widths(text, box)
    except KeyError as e:
        return [f"{entry['id']}: no glyph for {e.args[0]!r} in {box['font']}"]
    bad = []
    if box["chars"] and len(text) > box["chars"]:
        bad.append(f"{entry['id']}: {len(text)} characters, the buffer holds {box['chars']}")
    if not box["scroll"] and len(px) > box["lines"]:
        bad.append(f"{entry['id']}: {len(px)} lines, box has {box['lines']}")
    for n, w in enumerate(px, 1):
        limit = box["last"] if n % box["lines"] == 0 or (n == len(px) and n >= box["lines"]) else box["max"]
        if w > limit:
            bad.append(f"{entry['id']}: line {n} is {w} px, limit {limit}")
    return bad


def main():
    rows = [e for e in build.entries() if e["status"] != "data"]
    table = boxes()
    clean = lambda s: fonts.TAG.sub("", s.replace("{nl}", "\\n"))  # noqa: E731
    text = ROOT / "work" / "boxes_text.tsv"
    text.parent.mkdir(exist_ok=True)
    text.write_text("# id\tgroup\tjp\ten\n" + "".join(
        f"{e['id']}\t{group(e)}\t{clean(e['jp'])}\t{clean(e['en'])}\n" for e in rows), "utf-8")
    code = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/boxes.py", str(text), str(BOXES), "--root", str(ROOT)],
                          cwd=ROOT).returncode
    bad = [b for e in rows if e["en"] and group(e) in table for b in lint(e, e["en"], table[group(e)])]
    print(*bad, sep="\n", end="\n" if bad else "")
    print(f"{len(rows)} strings, {len({group(e) for e in rows})} groups, {len(bad)} pixel errors")
    return 1 if code or bad else 0


if __name__ == "__main__":
    sys.exit(main())
