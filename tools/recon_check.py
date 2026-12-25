"""recon_check.py: phase 1 done-when. The notes exist and every mess/*.dat still parses as docs/re/text.md says."""
import struct
import sys

from check_rom import ROOT
from nds_gfx import files

if __name__ == "__main__":
    for doc in ("text", "graphics", "prior-work"):
        assert (ROOT / "docs" / "re" / f"{doc}.md").is_file(), doc
    mess = {n: d for n, d in files().items() if n.startswith("mess/")}
    assert len(mess) == 10, len(mess)
    for name, d in mess.items():
        a, b, c = struct.unpack_from("<3I", d)
        off = struct.unpack_from(f"<{(b - a) // 4}I", d, a)
        u = struct.unpack_from(f"<{(len(d) - c) // 2}H", d, c)
        assert a == 12 and all(u[o - 1] == 0 for o in off[1:]) and u[-1] == 0, name
    print("recon ok:", len(mess), "text files")
    sys.exit(0)
