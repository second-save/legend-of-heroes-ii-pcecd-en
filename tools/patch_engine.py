"""patch_engine.py: assemble tools/asm/halfwidth.s and patch it, with the font, into the main program.

    apply(iso: bytearray) -> list of (offset, length) written. Both disc copies of slot 01 are patched
    (the copy at +0x9000 sectors). Every target must still hold the original bytes (hooks) or FF (free space).
    python3 tools/patch_engine.py  -> self-check"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import font  # noqa: E402

MAIN = 0x41000                 # slot 01 on the data track; bank $68+k at MAIN + k*0x2000
MIRROR = 0x9000 * 2048
# (bank, start, end label or address, original bytes or None for free FF space)
PATCHES = [
    (0x71, 0x69F5, 0x69F8, bytes.fromhex("69e00a")),
    (0x71, 0x73FB, "pair_end", None),
    (0x6C, 0x60D2, 0x60D5, bytes.fromhex("20ea60")),
    (0x6C, 0x7966, "glyph_end", None),
]
ASM_BANK = {0x71: 0, 0x6C: 1}


def assemble():
    with tempfile.TemporaryDirectory() as t:
        obj, link, out = (os.path.join(t, n) for n in ("a.o", "a.link", "a.bin"))
        subprocess.run(["wla-huc6280", "-o", obj, "halfwidth.s"], cwd=HERE / "asm", check=True)
        Path(link).write_text(f"[objects]\n{obj}\n")
        subprocess.run(["wlalink", "-S", "-r", link, out], check=True, capture_output=True)
        binary = bytearray(Path(out).read_bytes())
        sym = {}
        for line in Path(out[:-4] + ".sym").read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and ":" in parts[0]:
                sym[parts[1]] = int(parts[0].split(":")[1], 16)
    assert len(binary) == 0x4000, len(binary)
    f = 0x2000 + sym["font"] - 0x6000
    binary[f:f + 96 * 16] = font.table()
    return binary, sym


def chunks():
    """[(bank, address, bytes, original or None)]"""
    binary, sym = assemble()
    out = []
    for bank, start, end, orig in PATCHES:
        end = sym[end] if isinstance(end, str) else end
        assert start < end <= 0x8000, (hex(start), hex(end))
        o = ASM_BANK[bank] * 0x2000 + start - 0x6000
        out.append((bank, start, bytes(binary[o:o + end - start]), orig))
    return out


def apply(iso):
    written = []
    for bank, addr, data, orig in chunks():
        for base in (MAIN, MAIN + MIRROR):
            o = base + (bank - 0x68) * 0x2000 + addr - 0x6000
            want = orig if orig is not None else b"\xFF" * len(data)
            assert iso[o:o + len(data)] == want, "bank %02X $%04X: unexpected bytes on disc" % (bank, addr)
            iso[o:o + len(data)] = data
            written.append((o, len(data)))
    return written


if __name__ == "__main__":
    for bank, addr, data, orig in chunks():
        print("bank %02X $%04X-$%04X %d bytes" % (bank, addr, addr + len(data), len(data)))
