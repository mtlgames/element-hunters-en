"""phase7_check.py: phase 7 is done when this exits 0.

Builds, then: the build changes only what it means to (NitroFS files compared one by one, since a rebuilt NitroFS moves
every offset and romdiff.py's byte ranges would cover the whole ROM), the repo check, the phase-6 check (lint with
control codes, widths, story verdicts, graphics), and docs/polish.md has no open line."""
import csv
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

import ndspy.rom

import build
import code_patches
import gfx

ROOT = Path(__file__).resolve().parents[1]


def allowed_files():
    """Every file the build may change: text, the lc fonts, and the art (with its cells and maps) named in gfx/*.tsv."""
    out = ["mess/*.dat", "LC*.NFTR"]
    for path in (ROOT / "gfx").glob("*.tsv"):
        with open(path, encoding="utf-8") as f:
            for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                if row and not row[0].startswith("#"):
                    out += [f"2d/{row[0]}.CNCG", f"2d/{row[0]}.CNCE", f"2d/{row[0]}.CNSC"]
                    out += [f"2d/{m}.CNSC" for m in gfx.MAPS.get(row[0], "").split()]
    return out


def stray_writes(orig, new):
    """Differences between two ROM images that no build step accounts for."""
    a, b = ndspy.rom.NintendoDSRom(orig), ndspy.rom.NintendoDSRom(new)
    names = dict(build.iter_files(a.filenames))
    if names != dict(build.iter_files(b.filenames)) or len(a.files) != len(b.files):
        return ["the file table changed"]
    name_of = {fid: name for name, fid in names.items()}
    allowed = allowed_files()
    out = [f"file changed: {name_of.get(i, f'#{i}')}" for i in range(len(a.files))
           if a.files[i] != b.files[i] and not any(fnmatch(name_of.get(i, ""), p) for p in allowed)]
    out += [f"{k} changed" for k in ("arm7", "arm9OverlayTable", "arm7OverlayTable")
            if getattr(a, k) != getattr(b, k)]
    # the banner's CRC (+2) and titles (+0x240 to +0x840) are the build's; its icon and the rest are not
    x, y = a.iconBanner, b.iconBanner
    if (x[:2], x[4:0x240], x[0x840:]) != (y[:2], y[4:0x240], y[0x840:]):
        out.append("iconBanner changed")
    # 0x02000BB4: the module params' end of the compressed arm9, which moves when a patched arm9 packs differently.
    words = {addr for addr, _, _ in code_patches.PATCHES} | {0x02000BB4}
    for x, y in zip(a.loadArm9().sections, b.loadArm9().sections, strict=True):
        if len(x.data) != len(y.data):
            out.append(f"arm9 section {x.ramAddress:08X} changed size")
            continue
        out += [f"arm9 {x.ramAddress + i:08X} changed" for i in range(0, len(x.data), 4)
                if x.data[i:i + 4] != y.data[i:i + 4] and x.ramAddress + i not in words]
    return out


def main():
    def run(*args):
        print(f"== {' '.join(args)}", flush=True)
        # stdin: the harness has no valid one, and inheriting it raises WinError 6
        return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL).returncode

    if run("tools/build.py"):
        return 1
    bad = stray_writes(build.ORIG_ROM.read_bytes(), build.OUT_ROM.read_bytes())
    bad += [f"polish.md open: {line[6:80]}" for line in (ROOT / "docs/polish.md").read_text("utf-8").splitlines()
            if line.lstrip().startswith("- [ ]")]
    print(*bad[:20], f"{len(bad)} stray writes or open polish lines", sep="\n")
    failed = [run("tools/check.py"), run("tools/translate_check.py")]
    return 1 if bad or any(failed) else 0


if __name__ == "__main__":
    sys.exit(main())
