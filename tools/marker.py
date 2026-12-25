"""marker.py: the marker text of a script entry (build.py --marker).

"[T1050 The quick brown fox jumps ...]" : the string's id, then filler up to the exact width docs/boxes.tsv gives its
box, closed by "]". A bracket that is missing or covered on screen means the measured limit is wrong. Line count,
variables and the closing page/prompt code stay.
"""
import functools
import re

import boxmap
import fonts

SHORT = {"MessTalk": "T", "MessScenario": "S", "MessName": "N", "MessInfo": "I", "MessEvent": "E", "MessMenu": "M",
         "MessMode": "O", "MissionTxt": "X", "MessOPED": "P", "MessDeBug": "D"}
FILLER = " The quick brown fox jumps over the lazy dog and runs home again before dark"
KEEP = re.compile(r"\{(?:num|player|rank|var)(?::[0-9A-Fa-f]{4})?\}")
END = re.compile(r"\{(?:page|prompt)\}$")

boxes = functools.cache(boxmap.boxes)


def fill(head, keep, box, limit):
    """head + filler + "]" + keep, as wide as fits in limit."""
    room = limit - boxmap.widths(head + "]" + keep, box)[0]
    if room < 0:
        return head
    adv = fonts.advances(box["font"])
    n = 0
    while n < len(FILLER) and room >= adv[FILLER[n]] + box["gap"]:
        room -= adv[FILLER[n]] + box["gap"]
        n += 1
    return head + FILLER[:n] + "i" * (room // (adv["i"] + box["gap"])) + "]" + keep


def text(entry):
    name, idx = entry["id"].split(":")
    group = boxmap.group(entry)
    if group == "name_default":  # 8 characters; more overruns the name buffer (black screen)
        return "Wwwwwwww"
    if group in ("menu_unit", "separator", "element_symbol", "count", "name_grid"):  # a few px between other fields; keys
        return entry["jp"]
    box = boxes()[group]
    end = END.search(entry["jp"])
    lines = []
    for n, jp in enumerate(END.sub("", entry["jp"]).split("{nl}")):
        head = f"[{SHORT[name]}{idx}" if n == 0 else "abcdefghijklmnop"[n]
        limit = box["last"] if n % box["lines"] == box["lines"] - 1 else box["max"]
        lines.append(fill(head, "".join(KEEP.findall(jp)), box, limit))
    return "{nl}".join(lines) + (end[0] if end else "")
