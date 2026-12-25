"""extract.py: extract all 10 mess/*.dat files to script/*.json without clobbering translations.

    python -X utf8 tools/extract.py [--lang en] [--force] [--rom PATH] [--out DIR]

Writes one JSON file per container (indent=1, ensure_ascii=False, LF newlines) with:
  - file: NitroFS path (e.g. "mess/MessTalk.dat")
  - groups: original u16 group table verbatim
  - entries: list of {id, idx, group, box, [speaker], jp, <lang>, status, notes}

Never overwrites existing script/*.json files unless --force is given.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import ndspy.rom

from check_rom import ROOT, check as check_rom
import build
import mess

ORIG_ROM = ROOT / "rom" / "Element Hunters (Japan).nds"
SCRIPT_DIR = ROOT / "script"

CONTROL_ONLY = re.compile(r"^(?:\{[^{}]+\})+$")
SEPARATORS = re.compile(r"^[\-\s　=－]+$")
ASCII_ONLY = re.compile(r"^[\x20-\x7E]+$")


def build_group_map(nstr, groups):
    """Map each string index to its owning group index (non-monotonic tail entries are ignored)."""
    gmap = [0] * nstr
    valid = [(gi, g) for gi, g in enumerate(groups) if g < nstr]
    # Keep monotonic prefix; preserve exact group indices stored in JSON["groups"].
    mono = []
    last = -1
    for gi, g in valid:
        if g < last:
            break
        mono.append((gi, g))
        last = g
    for k, (gi, start) in enumerate(mono):
        end = mono[k + 1][1] if k + 1 < len(mono) else nstr
        for i in range(start, end):
            gmap[i] = gi
    return gmap


def classify(name, idx, group, jp, group_lens, first_in_group):
    """Return (box, status, notes, speaker_flag)."""
    # MessDeBug: entire file is debug menu, charsets, sound enums, and scene script ids.
    if name == "MessDeBug":
        if idx <= 10:
            return "debug_charset", "data", "charset", False
        if 49 <= idx <= 129:
            return "debug_se", "data", "se-enum", False
        if 130 <= idx <= 234:
            return "debug_bgm", "data", "bgm-enum", False
        if 235 <= idx <= 623:
            return "debug_scene", "data", "scene-id", False
        return "debug_menu", "data", "debug", False

    # MessName: 11 distinct tables.
    if name == "MessName":
        if group == 0:
            box = "arms_name"
        elif group == 1:
            box = "armor_name"
        elif group == 2:
            box = "element_name"
        elif group == 3:
            box = "element_symbol"
            if 622 <= idx <= 739:
                return box, "data", "symbol", False
        elif group == 4:
            box = "element_state"
        elif group == 5:
            box = "element_rank"
        elif group == 6:
            box = "ability_name"
        elif group == 7:
            box = "ability_desc"
        elif group == 8:
            box = "qex_name"
        elif group == 9:
            box = "boss_name"
        else:
            return "debug_fmt", "data", "debug-fmt", False
        if SEPARATORS.match(jp):
            return box, "data", "placeholder", False
        return box, "todo", "", False

    # MessInfo: element descriptions (0..118) and formulas/compounds (119..237).
    if name == "MessInfo":
        box = "info_desc" if group == 0 else "info_formula"
        if SEPARATORS.match(mess.TOKEN.sub("", jp)):
            return box, "data", "separator", False
        return box, "todo", "", False

    # MessOPED: opening (0..45), ending + credits (46..454), Produced by (455..457).
    if name == "MessOPED":
        box = "oped_op" if idx <= 45 else ("oped_ed" if idx <= 454 else "oped_credit_end")
        if jp in ("▼", "〆", "☆"):
            return box, "data", "marker", False
        if jp.strip(" 　") == "":
            return box, "data", "blank", False
        if ASCII_ONLY.match(jp):
            return box, "data", "already-english", False
        return box, "todo", "", False

    # MessMenu: UI labels and arms descriptions (group 8).
    if name == "MessMenu":
        box_map = {
            0: "menu_title",
            1: "menu_info_hdr",
            2: "menu_info_hdr",
            3: "menu_unit",
            4: "menu_unit",
            5: "menu_unit",
            6: "menu_stat",
            7: "menu_unit",
            8: "arms_desc",
            9: "menu_record",
            10: "menu_unit",
            11: "menu_record",
            12: "menu_config",
            13: "menu_guide",
            14: "menu_action",
            15: "menu_button",
            16: "menu_set",
        }
        box = box_map.get(group, "menu")
        if CONTROL_ONLY.match(jp) or jp in ("/", "p", "MAX", "Lv", "AT", "DF", "ATC", "DFC", "SP"):
            return box, "data", "unit-or-code", False
        if re.fullmatch(r"(?:\{[^{}]+\}|[：\s　])+", jp):
            return box, "data", "format-only", False
        return box, "todo", "", False

    # MessMode: menus, name-entry grid, mission status.
    if name == "MessMode":
        if 164 <= idx <= 183:
            return "name_entry_grid", "data", "name-entry-grid", False
        if 204 <= idx <= 209:
            return "mode_rank", "data", "rank-code", False
        if SEPARATORS.match(jp) or jp in ("'", '"', "--'--\"--", "???", "??"):
            return "mode", "data", "placeholder", False
        if CONTROL_ONLY.match(jp) or jp.startswith("MISSION-"):
            return "mode", "data", "format-only", False
        return "mode", "todo", "", False

    # MessEvent: prompts and compact labels.
    if name == "MessEvent":
        box = "event_label" if 44 <= idx <= 58 else "event_prompt"
        if SEPARATORS.match(jp) or jp in ("MISSION-", "QEX", "BQEX「"):
            if jp == "BQEX「":
                return box, "todo", "", False
            return box, "data", "label-or-sep", False
        return box, "todo", "", False

    # MissionTxt: alternating mission title (even) and briefing (odd).
    if name == "MissionTxt":
        box = "mission_title" if idx % 2 == 0 else "mission_desc"
        return box, "todo", "", False

    # MessScenario: every non-empty group starts with speaker name + 1..N dialogue pages.
    if name == "MessScenario":
        is_speaker = first_in_group and group_lens.get(group, 0) >= 2
        if is_speaker:
            if CONTROL_ONLY.match(jp):
                return "speaker", "data", "variable-only", True
            return "speaker", "todo", "", True
        return "dialogue", "todo", "", False

    # MessTalk: groups < 954 are speaker + dialogue; 954..971 are UI prompts/menus.
    if name == "MessTalk":
        if 2079 <= idx <= 2098:
            return "talk_menu", "todo", "", False
        if idx >= 2053:
            return "talk_ui", "todo", "", False
        is_speaker = first_in_group and 2 <= group_lens.get(group, 0) <= 8
        if is_speaker:
            if CONTROL_ONLY.match(jp):
                return "speaker", "data", "variable-only", True
            return "speaker", "todo", "", True
        return "dialogue", "todo", "", False

    return name.lower(), "todo", "", False


def extract_container(path, raw, lang="en"):
    name = path.removeprefix("mess/").removesuffix(".dat")
    strings, groups = mess.unpack(raw)
    gmap = build_group_map(len(strings), groups)
    group_lens = {}
    first_idx = {}
    for idx, g in enumerate(gmap):
        group_lens[g] = group_lens.get(g, 0) + 1
        first_idx.setdefault(g, idx)

    entries = []
    current_speaker = {}
    for idx, sb in enumerate(strings):
        jp = mess.decode(sb)
        group = gmap[idx]
        first_in_group = first_idx[group] == idx
        box, status, notes, is_speaker = classify(name, idx, group, jp, group_lens, first_in_group)
        if is_speaker:
            current_speaker[group] = jp
        entry = {
            "id": f"{name}:{idx}",
            "idx": idx,
            "group": group,
            "box": box,
        }
        if box == "dialogue" and group in current_speaker:
            entry["speaker"] = current_speaker[group]
        entry["jp"] = jp
        entry[lang] = ""
        entry["status"] = status
        entry["notes"] = notes
        entries.append(entry)

    return {
        "file": path,
        "groups": groups,
        "entries": entries,
    }


def extract_all(orig_path=ORIG_ROM, out_dir=SCRIPT_DIR, lang="en", force=False, verify_rom=True):
    if verify_rom:
        check_rom()
    orig = Path(orig_path).read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    targets = [
        (path, fid)
        for path, fid in sorted(build.iter_files(rom.filenames))
        if path.startswith("mess/") and path.endswith(".dat")
    ]
    if not force:
        existing = [
            out_dir / f"{path.removeprefix('mess/').removesuffix('.dat')}.json"
            for path, _ in targets
            if (out_dir / f"{path.removeprefix('mess/').removesuffix('.dat')}.json").exists()
        ]
        if existing:
            names = ", ".join(p.name for p in existing)
            raise FileExistsError(f"refusing to overwrite existing script files without --force: {names}")

    summary = []
    for path, fid in targets:
        name = path.removeprefix("mess/").removesuffix(".dat")
        doc = extract_container(path, bytes(rom.files[fid]), lang=lang)
        dest = out_dir / f"{name}.json"
        dest.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        todo = sum(1 for e in doc["entries"] if e["status"] == "todo")
        data = sum(1 for e in doc["entries"] if e["status"] == "data")
        summary.append((name, len(doc["entries"]), todo, data))
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", default="en", help="target language field name (default: en)")
    ap.add_argument("--force", action="store_true", help="overwrite existing script/*.json files")
    ap.add_argument("--rom", default=ORIG_ROM, type=Path, help="original Japanese .nds path")
    ap.add_argument("--out", default=SCRIPT_DIR, type=Path, help="output directory (default: script/)")
    args = ap.parse_args()
    summary = extract_all(args.rom, args.out, lang=args.lang, force=args.force, verify_rom=True)
    tot = sum(s[1] for s in summary)
    todo = sum(s[2] for s in summary)
    data = sum(s[3] for s in summary)
    for name, n, t, d in summary:
        print(f"  {name:14s}: {n:4d} total ({t:4d} todo, {d:4d} data)")
    print(f"extracted {len(summary)} files: {tot} strings ({todo} todo, {data} data) -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
