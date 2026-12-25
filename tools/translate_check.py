"""translate_check.py: phase 6 is done when this exits 0. Parts run side by side; a failed part prints its output.

Text lint, box widths, the story pass (every chapter's verdict still matches its text), every graphics group redrawn
without errors, and every row of docs/re/graphics.md either redrawn (gfx/*.tsv) or marked kept."""
import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatch
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT / "docs/re/graphics.md"


def survey_gaps(text, edited):
    """Survey rows `| asset, asset | Japanese | screen | state |` whose state is neither 'kept: why' nor true."""
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("| ")][1:]
    out = [] if rows else ["graphics.md: no survey rows found"]
    for names, _, _, state in rows:
        if state.startswith("kept: "):
            continue
        out += [f"graphics.md: {n} is in no gfx/*.tsv" for n in names.split(", ") if not any(fnmatch(e, n) for e in edited)]
    return out


def main():
    groups = sorted(p.stem for p in (ROOT / "gfx").glob("*.tsv"))
    edited = {row[0] for g in groups for row in csv.reader(open(ROOT / f"gfx/{g}.tsv", encoding="utf-8"), delimiter="\t",
                                                          quoting=csv.QUOTE_NONE) if row and not row[0].startswith("#")}
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "chapters"], cwd=ROOT, check=True,
                   stdin=subprocess.DEVNULL,  # the harness has no valid stdin: inheriting it raises WinError 6
                   stdout=subprocess.DEVNULL)  # the verdicts are compared with today's text
    jobs = [["tools/batches.py", "lint"], ["tools/boxmap.py"],
            [str(Path(SKILL) / "scripts/qa_gate.py"), "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"]]
    jobs += [["tools/gfx.py", "check", g] for g in groups]

    def run(job):
        r = subprocess.run([sys.executable, "-X", "utf8", *job], cwd=ROOT, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        name = " ".join([Path(job[0]).name, *job[1:]])
        print(f"{'FAIL' if r.returncode else 'ok  '} {name}" + (f"\n{r.stdout}" if r.returncode else ""), flush=True)
        return r.returncode

    with ThreadPoolExecutor(6) as ex:
        codes = list(ex.map(run, jobs))
    gaps = survey_gaps(SURVEY.read_text(encoding="utf-8"), edited)
    print(*gaps, sep="\n", end="\n" if gaps else "")
    return 1 if any(codes) or gaps else 0


if __name__ == "__main__":
    sys.exit(main())
