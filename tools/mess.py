"""Parse, decode, encode, and rebuild Element Hunters mess/*.dat string tables.

Container format (verified by byte-identical roundtrip on all 10 files):
  - header (12 bytes): u32 a (= 0x0C), u32 b (end of offset table), u32 c (end of group table)
  - a..b: u32 string offsets in UTF-16LE units from c
  - b..c: u16 group table (first string index per group; kept verbatim)
  - c..end: UTF-16LE strings, each ending with 0x0000 (0x0000 can also be a control-code arg)

Control codes verified from arm9 text expander at 0x02008FF8 (decompressed):
  - 0x0001 (0 args): {num}       -- integer slot 0 (mgr+0x1060)
  - 0x0002 (1 arg):  {num:XXXX}  -- integer slot XXXX (mgr+0x1060+slot*8)
  - 0x0008 (1 arg):  {player} (0), {rank} (1), {var:XXXX} (other)
  - 0x000E (1 arg):  {c0e:XXXX}  -- skips 1 arg unit, emits empty string

Passed through verbatim by expander to renderer (verified 0-arg across all 6,508 strings):
  - 0x000A: {nl}      (newline)
  - 0x000B: {page}    (end of page, wait for button; always last before 0x0000)
  - 0x000F: {prompt}  (end of prompt; always last before 0x0000)
  - 0x0010: {/col}    (colour end)
  - 0x0012: {col12}   (colour start, balanced with 0x0010)
  - 0x0014: {col14}   (colour start, balanced with 0x0010)

Any other unit < 0x0020, surrogate (0xD800..0xDFFF), or non-character (0xFFFE..0xFFFF)
roundtrips as [XXXX] without stopping decoding.
"""
import re
import struct

CTRL_0ARG = {
    0x0001: "num",
    0x000A: "nl",
    0x000B: "page",
    0x000F: "prompt",
    0x0010: "/col",
    0x0012: "col12",
    0x0014: "col14",
}
CTRL_0ARG_ENC = {v: k for k, v in CTRL_0ARG.items()}

CTRL_1ARG = {
    0x0002: "num",
    0x0008: "var",
    0x000E: "c0e",
}
CTRL_1ARG_ENC = {v: k for k, v in CTRL_1ARG.items()}

TOKEN = re.compile(
    r"\{(num|/col|col12|col14|nl|page|prompt|player|rank)\}"
    r"|\{(num|var|c0e):([0-9A-Fa-f]{4})\}"
    r"|\[([0-9A-Fa-f]{4})\]"
)


def decode(raw):
    """Decode one raw UTF-16LE string (including trailing 0x0000 terminator) to tagged text."""
    if len(raw) < 2 or len(raw) % 2 != 0:
        raise ValueError(f"raw string must have even byte length >= 2, got {len(raw)}")
    units = struct.unpack(f"<{len(raw) // 2}H", raw)
    if units[-1] != 0:
        raise ValueError(f"raw string missing 0x0000 terminator: last={units[-1]:#x}")
    body = units[:-1]
    out = []
    i = 0
    while i < len(body):
        u = body[i]
        if u in CTRL_1ARG:
            if i + 1 >= len(body):
                out.append(f"[{u:04X}]")
                i += 1
                continue
            arg = body[i + 1]
            if u == 0x0008 and arg == 0:
                out.append("{player}")
            elif u == 0x0008 and arg == 1:
                out.append("{rank}")
            else:
                out.append(f"{{{CTRL_1ARG[u]}:{arg:04X}}}")
            i += 2
        elif u in CTRL_0ARG:
            out.append(f"{{{CTRL_0ARG[u]}}}")
            i += 1
        elif u < 0x0020 or 0xD800 <= u <= 0xDFFF or u >= 0xFFFE:
            out.append(f"[{u:04X}]")
            i += 1
        else:
            out.append(chr(u))
            i += 1
    return "".join(out)


def encode(text):
    """Encode tagged text back to raw UTF-16LE bytes including trailing 0x0000 terminator."""
    units = []
    i = 0
    n = len(text)
    while i < n:
        m = TOKEN.match(text, i)
        if m:
            if m[1] is not None:
                name = m[1]
                if name == "player":
                    units.extend((0x0008, 0x0000))
                elif name == "rank":
                    units.extend((0x0008, 0x0001))
                else:
                    units.append(CTRL_0ARG_ENC[name])
            elif m[2] is not None:
                units.extend((CTRL_1ARG_ENC[m[2]], int(m[3], 16)))
            else:
                units.append(int(m[4], 16))
            i = m.end()
            continue
        cp = ord(text[i])
        if cp > 0xFFFF:
            raise ValueError(f"non-BMP character {text[i]!r} at {i} in {text!r}")
        units.append(cp)
        i += 1
    units.append(0)
    return struct.pack(f"<{len(units)}H", *units)


def pages(text, lines=3):
    """Dialogue longer than the box as pages of at most `lines` lines, each but the last ending in {page}.

    The game can scroll a longer message, but cuts off the top pixels of the line that ends up first; no Japanese
    message is longer. The build stores the pages joined, as one text: after {page} the patched box (code_patches.py)
    reads on from there, and takes the next id only when nothing follows."""
    rows = text.split("{nl}")
    if len(rows) <= lines:
        return [text]

    def cost(k):
        head = "{nl}".join(rows[:k])
        end = re.sub(r"\{[^}]*\}", "", rows[k - 1]).rstrip("\"')")[-1:]
        open_colour = head.count("{col") != head.count("{/col}")
        return open_colour, 0 if end in ".!?…" else 1 if end in ",;:—-" else 2, abs(len(rows) / 2 - k)

    k = min(range(min(lines, max(1, len(rows) - lines)), lines + 1), key=cost)
    return ["{nl}".join(rows[:k]) + "{page}", *pages("{nl}".join(rows[k:]), lines)]


def unpack(data):
    """Return (strings, groups) where strings is a list of raw UTF-16LE bytes (incl. terminator)."""
    a, b, c = struct.unpack_from("<3I", data)
    if a != 0x0C or (b - a) % 4 != 0 or (c - b) % 2 != 0 or (len(data) - c) % 2 != 0:
        raise ValueError(f"bad mess header: a={a:#x} b={b:#x} c={c:#x} len={len(data):#x}")
    nstr = (b - a) // 4
    ngrp = (c - b) // 2
    offs = struct.unpack_from(f"<{nstr}I", data, a)
    groups = list(struct.unpack_from(f"<{ngrp}H", data, b))
    total_units = (len(data) - c) // 2
    strings = []
    for i, start in enumerate(offs):
        end = offs[i + 1] if i + 1 < nstr else total_units
        if end <= start or end > total_units:
            raise ValueError(f"bad string range [{start}, {end}) at index {i}")
        strings.append(bytes(data[c + start * 2:c + end * 2]))
    return strings, groups


def pack(strings, groups):
    """Rebuild a mess/*.dat byte buffer from (strings, groups)."""
    offs = []
    body = bytearray()
    for s in strings:
        if len(s) % 2 != 0:
            raise ValueError(f"string byte length must be even, got {len(s)}")
        offs.append(len(body) // 2)
        body += s
    a = 0x0C
    b = a + len(offs) * 4
    c = b + len(groups) * 2
    return (
        struct.pack("<3I", a, b, c)
        + struct.pack(f"<{len(offs)}I", *offs)
        + struct.pack(f"<{len(groups)}H", *groups)
        + bytes(body)
    )
