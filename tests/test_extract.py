"""Phase 4 extraction tests: roundtrip, full coverage, control codes, and non-clobber."""
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import extract  # noqa: E402
import mess  # noqa: E402

ORIG = ROOT / "rom" / "Element Hunters (Japan).nds"
SCRIPT = ROOT / "script"
pytestmark = pytest.mark.skipif(not ORIG.is_file(), reason="needs the dump")

HEX_ESCAPE = re.compile(r"\[[0-9A-Fa-f]{4}\]")


def _mess_files():
    rom = ndspy.rom.NintendoDSRom(ORIG.read_bytes())
    return {
        path: bytes(rom.files[fid])
        for path, fid in sorted(build.iter_files(rom.filenames))
        if path.startswith("mess/") and path.endswith(".dat")
    }


def test_extract_covers_all_containers_and_roundtrips():
    orig_files = _mess_files()
    assert len(orig_files) == 10
    json_files = sorted(SCRIPT.glob("*.json"))
    assert len(json_files) == 10

    total_strings = 0
    for path, raw in orig_files.items():
        name = path.removeprefix("mess/").removesuffix(".dat")
        jpath = SCRIPT / f"{name}.json"
        assert jpath.is_file(), f"missing extracted file {jpath}"
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        assert doc["file"] == path

        strings, groups = mess.unpack(raw)
        assert doc["groups"] == groups
        entries = doc["entries"]
        assert len(entries) == len(strings), path

        rebuilt_strings = []
        for idx, (entry, raw_str) in enumerate(zip(entries, strings)):
            assert entry["id"] == f"{name}:{idx}"
            assert entry["idx"] == idx
            assert entry["status"] in ("todo", "done", "data")
            assert (entry["status"] == "done") == bool(entry["en"]), entry["id"]
            jp = entry["jp"]
            assert mess.decode(raw_str) == jp
            assert mess.encode(jp) == raw_str, f"roundtrip failed at {entry['id']}"
            assert not HEX_ESCAPE.search(jp), f"unknown code escape in {entry['id']}: {jp!r}"
            rebuilt_strings.append(mess.encode(jp))

        assert mess.pack(rebuilt_strings, doc["groups"]) == raw, f"container rebuild mismatch: {path}"
        total_strings += len(strings)

    assert total_strings == 6508


def test_control_code_invariants():
    orig_files = _mess_files()
    for path, raw in orig_files.items():
        name = path.removeprefix("mess/").removesuffix(".dat")
        doc = json.loads((SCRIPT / f"{name}.json").read_text(encoding="utf-8"))
        for e in doc["entries"]:
            jp = e["jp"]
            # Colour codes are balanced inside every string.
            opens = jp.count("{col12}") + jp.count("{col14}")
            closes = jp.count("{/col}")
            assert opens == closes, f"unbalanced colour tags in {e['id']}: {jp!r}"
            # {page} and {prompt} only appear at the end of a string.
            if "{page}" in jp:
                assert jp.endswith("{page}"), f"mid-string {{page}} in {e['id']}: {jp!r}"
            if "{prompt}" in jp:
                assert jp.endswith("{prompt}"), f"mid-string {{prompt}} in {e['id']}: {jp!r}"


def test_spaces_and_punctuation_preserved():
    orig_files = _mess_files()
    for path, raw in orig_files.items():
        name = path.removeprefix("mess/").removesuffix(".dat")
        doc = json.loads((SCRIPT / f"{name}.json").read_text(encoding="utf-8"))
        strings, _ = mess.unpack(raw)
        for e, raw_str in zip(doc["entries"], strings):
            units = struct.unpack(f"<{len(raw_str) // 2}H", raw_str)[:-1]
            if units:
                if units[0] in (0x0020, 0x3000):
                    assert e["jp"][0] == chr(units[0]), f"lost leading space in {e['id']}"
                if units[-1] in (0x0020, 0x3000):
                    assert e["jp"][-1] == chr(units[-1]), f"lost trailing space in {e['id']}"
                assert e["jp"] != "", f"non-empty raw decoded to empty in {e['id']}"
    # Spot-check punctuation-only lines count as text, not data.
    talk = json.loads((SCRIPT / "MessTalk.json").read_text(encoding="utf-8"))["entries"]
    assert talk[46]["jp"] == "…………" and talk[46]["status"] != "data"
    scen = json.loads((SCRIPT / "MessScenario.json").read_text(encoding="utf-8"))["entries"]
    assert scen[0]["jp"] == "？？？" and scen[0]["status"] != "data"


def test_codec_edge_cases():
    cases = [
        b"\x00\x00",  # empty
        struct.pack("<5H", 0x0007, 0x0041, 0x001F, 0x0042, 0x0000),  # unknown low codes do not truncate
        struct.pack("<6H", 0x0008, 0x0000, 0x0008, 0x0001, 0x0008, 0x0002) + b"\x00\x00",  # var args
        struct.pack("<5H", 0x0001, 0x0002, 0x0003, 0x000E, 0x1234) + b"\x00\x00",  # num + c0e
        struct.pack("<4H", 0xD800, 0xDFFF, 0xFFFE, 0x0000),  # surrogates / non-char
        struct.pack("<5H", 0x3000, 0x0020, 0x3042, 0x0020, 0x0000),  # leading/trailing spaces
        struct.pack("<3H", 0x007B, 0x007D, 0x0000),  # literal { }
        struct.pack("<3H", 0x005B, 0x005D, 0x0000),  # literal [ ]
    ]
    for raw in cases:
        dec = mess.decode(raw)
        assert mess.encode(dec) == raw, f"{raw.hex()} -> {dec!r}"
    # Unknown code must not truncate subsequent text.
    assert mess.decode(cases[1]) == "[0007]A[001F]B"


def test_pages():
    assert mess.pages("a{nl}b{nl}c{page}") == ["a{nl}b{nl}c{page}"]
    assert mess.pages("a{nl}b{nl}c.{nl}d{page}") == ["a{nl}b{nl}c.{page}", "d{page}"]  # at the sentence end
    assert mess.pages("a{nl}b,{nl}c{nl}d") == ["a{nl}b,{page}", "c{nl}d"]
    assert mess.pages("a{nl}{col14}b{nl}c{/col}{nl}d") == ["a{page}", "{col14}b{nl}c{/col}{nl}d"]  # no page inside a colour
    assert [len(p.split("{nl}")) for p in mess.pages("{nl}".join("abcdefgh"))] == [3, 2, 3]


def test_extract_refuses_overwrite_without_force(tmp_path):
    extract.extract_all(orig_path=ORIG, out_dir=tmp_path, lang="en", force=False, verify_rom=False)
    with pytest.raises(FileExistsError):
        extract.extract_all(orig_path=ORIG, out_dir=tmp_path, lang="en", force=False, verify_rom=False)
    # --force succeeds and supports alternate target language field.
    extract.extract_all(orig_path=ORIG, out_dir=tmp_path, lang="vi", force=True, verify_rom=False)
    sample = json.loads((tmp_path / "MessEvent.json").read_text(encoding="utf-8"))["entries"][0]
    assert "vi" in sample and sample["vi"] == ""
