"""Parse and rebuild Element Hunters mess/*.dat string tables.

Container format (verified by byte-identical roundtrip on all 10 files):
  - header (12 bytes): u32 a (= 0x0C), u32 b (end of offset table), u32 c (end of group table)
  - a..b: u32 string offsets in UTF-16LE units from c
  - b..c: u16 group table (first string index per group; kept verbatim)
  - c..end: UTF-16LE strings, each ending with 0x0000 (0x0000 can also be a control-code arg)
"""
import struct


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
