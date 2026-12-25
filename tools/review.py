"""Independent text reviews through the review agent (docs/decisions.md D8; a harness prompt that names one wins).

    python -X utf8 tools/review.py SPEC --brief docs/reviewer-brief.md --out work/review/out FILE.txt ... [--jobs 4]

One review_agent.py run per FILE, with the brief, style reference, synopsis, glossary and the file in the prompt.
Writes OUT/<file stem>.md. A report that doesn't exist, is older than its FILE, or lacks an Assessment is (re)done;
the others are skipped. Exit 1 if any is still missing.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
READ = ("docs/style-reference.md", "docs/synopsis.md", "glossary.md")


def current(report, source):
    return (report.exists() and report.stat().st_mtime > source.stat().st_mtime
            and "Assessment" in report.read_text("utf-8"))


def review(spec, brief, out, source):
    report = out / f"{source.stem}.md"
    if current(report, source):
        return report, "kept"
    parts = [(ROOT / brief).read_text("utf-8"), "All inputs are below; read no files."]
    parts += [f"===== {name} =====\n{(ROOT / name).read_text('utf-8')}" for name in READ]
    parts.append(f"===== {source.name}: the text to review =====\n{source.read_text('utf-8')}")
    parts.append("Now write the report, in the brief's format, as your final message.")
    for _ in range(2):  # one retry: the agent sometimes ends without a report
        subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), spec,
                        "--out", str(report)], input="\n\n".join(parts).encode("utf-8"), capture_output=True, cwd=ROOT)
        if current(report, source):
            return report, "done"
    return report, "MISSING"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--brief", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        results = list(pool.map(lambda f: review(a.spec, a.brief, a.out, f), a.files))
    for report, state in results:
        print(state, report)
    sys.exit(any(state == "MISSING" for _, state in results))


if __name__ == "__main__":
    main()
