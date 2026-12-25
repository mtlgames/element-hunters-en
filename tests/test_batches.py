"""The game-specific half of tools/batches.py: pixel wrapping and repeated strings."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
pytestmark = pytest.mark.skipif(not (ROOT / "rom/Element Hunters (Japan).nds").is_file(), reason="needs the dump")

TALK = {"id": "MessTalk:1", "idx": 1, "box": "dialogue", "speaker": "X", "jp": "あ{page}", "en": "", "status": "todo"}


def test_wrap_fits_the_box_and_keeps_every_word():
    import batches
    import boxmap
    text = "I found the {col14}QEX{/col}, {player}, but it was much bigger than any of us had expected it to be so.{page}"
    out = batches.wrap(TALK, text)
    assert out.replace("{nl}", " ") == text and "{nl}" in out
    assert not boxmap.lint(TALK, out, batches.box_of(TALK))
    assert batches.wrap(TALK, "Short{nl}lines") == "Short{nl}lines"
    name = {**TALK, "id": "MessName:1", "box": "arms_name"}
    long = "A name far too long for its little box"
    assert batches.wrap(name, long) == long and batches.problems(name, long, [])  # one-line boxes: reported, not broken


def test_merge_fills_copies_but_not_reworded_ones(tmp_path, monkeypatch):
    import batches
    rows = [dict(TALK, id=f"MessTalk:{i}", idx=i) for i in range(1, 5)]
    rows[2]["en"] = "Own wording{page}"
    rows[3]["speaker"] = "Y"
    path = tmp_path / "MessTalk.json"
    path.write_text(json.dumps({"entries": rows}), "utf-8")
    monkeypatch.setattr(batches, "SCRIPT", tmp_path)
    batches.merge({"MessTalk:1": "Ah{page}"}, False)
    en = [e["en"] for e in json.loads(path.read_text("utf-8"))["entries"]]
    assert en == ["Ah{page}", "Ah{page}", "Own wording{page}", ""]
