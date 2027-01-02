"""ndsrom.py ROM.nds   -- ndspy rebuild with no edits; exit 0 if byte-identical, else print the first diffs, exit 1.

In a build: `out = ndsrom.save(rom, orig)` instead of `rom.save()` (copy this file into tools/). ndspy's save is not
byte-exact against a retail dump; save() undoes it:
  - ndspy writes its RSA-signature offset into the zero gap at 0x1000;
  - it trims the image to the used size, a cart is 0xFF-padded to its full size;
  - it zero-pads the last file to 0x20 and rounds header 0x80 (used size) up, where a retail ROM with no
    signature (0xFF there) ends at the last file's unaligned end. Header 0x80 must still follow an edit (trimmers
    cut at 0x80), so it is recomputed, not copied;
  - the header CRC (0x15E) stays the dump's: nds-bootstrap (anti-piracy fixes) and flashcart menus (AKAIO
    savelist.bin) look games up by game code + header CRC. Two reserved zero bytes (0xBE) are solved so the CRC
    still checks;
  - the CRC-32 of the first 0x200 bytes stays the dump's too, through four reserved zero bytes at 0x170: cheat lists
    (usrcheat.dat in NitroHax, TWiLight Menu++, melonDS, DeSmuME) look games up by game code + that CRC.
"""
import struct
import sys
import zlib

import ndspy.rom
from ndspy import _common


def save(rom, orig):
	out = bytearray(rom.save())
	out[0x1000:0x1004] = orig[0x1000:0x1004]
	used = struct.unpack_from("<I", orig, 0x80)[0]
	if set(orig[used:used + 0x88]) <= {0xFF}:  # no signature: shortcut, a signed (download play) ROM keeps ndspy's layout
		fat, size = struct.unpack_from("<II", out, 0x48)
		end = max(struct.unpack_from("<%dI" % (size // 4), out, fat)[1::2], default=used)
		del out[end:]
		struct.pack_into("<I", out, 0x80, end)
	if orig[0xBE:0xC0] == b"\0\0":  # reserved in retail headers
		out[0xBE:0xC0] = crc_fill(0xA001, _common.crc16(out[:0xBE]), out[0xC0:0x15E], struct.unpack_from("<H", orig, 0x15E)[0])
	struct.pack_into("<H", out, 0x15E, _common.crc16(out[:0x15E]))
	if orig[0x170:0x174] == b"\0\0\0\0":  # reserved, outside the CRC-16, not copied to RAM (GBATEK)
		out[0x170:0x174] = crc_fill(0xEDB88320, ~zlib.crc32(out[:0x170]) & 0xFFFFFFFF, out[0x174:0x200],
									~zlib.crc32(orig[:0x200]) & 0xFFFFFFFF)
	return bytes(out + b"\xff" * (len(orig) - len(out)))


def crc_fill(poly, crc, tail, want):
	"""The bytes that take a reflected CRC's register from `crc` to `want`, with `tail` after them."""
	width = poly.bit_length()

	def back(c, bits):  # undo `bits` zero-input steps
		for _ in range(bits):
			c = ((c ^ poly) << 1 | 1) if c >> width - 1 else c << 1
		return c
	for b in reversed(tail):
		want = back(want, 8) ^ b
	return (back(want, width) ^ crc).to_bytes(width // 8, "little")


if __name__ == "__main__":
	if sys.argv[1:] in (["-h"], ["--help"]):
		sys.exit(print(__doc__))
	if len(sys.argv) != 2:
		sys.exit(__doc__)
	orig = open(sys.argv[1], "rb").read()
	new = save(ndspy.rom.NintendoDSRom(orig), orig)
	if new == orig:
		sys.exit(print("identical"))
	diffs = [c for c in range(0, max(len(new), len(orig)), 0x1000) if new[c:c + 0x1000] != orig[c:c + 0x1000]]
	print("sizes %#x %#x; %d differing 4 KiB blocks, first at %s" % (len(orig), len(new), len(diffs), ", ".join(hex(c) for c in diffs[:8])))
	sys.exit(1)
