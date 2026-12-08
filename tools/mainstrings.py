"""mainstrings.py: the main program's six string lists (bank $71; docs/re "Main program strings").

    python3 -X utf8 tools/mainstrings.py     write text/jp/main.tsv: id (sA000.. = list letter + index), text
    insert(iso, new, free)                   new = {id: bytes}; lists are repacked from $6C86, and the ones
                                             that no longer fit go to the free run (address, end) given
A list is found by index only, and its base is loaded as LDY #hi / LDX #lo: those operands are rewritten."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import modules
import textcodec

BANK = 0x41000 + 9 * 0x2000          # bank $71 of slot 01, mapped at $6000
BASES = [0x6C86, 0x6FF6, 0x70B9, 0x736C, 0x7388, 0x73CD]
END = 0x73FB


def lists(d):
    """[(base, [bytes])]"""
    out = []
    for a, b in zip(BASES, BASES[1:] + [END]):
        raw = d[BANK + a - 0x6000:BANK + b - 0x6000]
        assert raw[-1] == 0, hex(a)
        out.append((a, raw[:-1].split(b"\x00")))
    return out


def ids(d):
    return [("s%s%03d" % ("ABCDEF"[k], i), m) for k, (_, msgs) in enumerate(lists(d)) for i, m in enumerate(msgs)]


def insert(iso, new, free):
    orig = bytes(iso[BANK:BANK + 0x2000])
    regions = [[BASES[0], END], list(free)]
    moved = {}
    for k, (base, msgs) in enumerate(lists(iso)):
        raw = b"".join(new.get("s%s%03d" % ("ABCDEF"[k], i), m) + b"\x00" for i, m in enumerate(msgs))
        r = next((r for r in regions if r[0] + len(raw) <= r[1]), None)
        assert r, "main program strings: no room for list $%04X (%d bytes)" % (base, len(raw))
        iso[BANK + r[0] - 0x6000:BANK + r[0] - 0x6000 + len(raw)] = raw
        moved[base] = r[0]
        r[0] += len(raw)
    for i in range(0x2000 - 3):          # LDY #hi / LDX #lo of each base, in the original code
        base = orig[i + 1] << 8 | orig[i + 3]
        if orig[i] == 0xA0 and orig[i + 2] == 0xA2 and base in moved and not BASES[0] <= 0x6000 + i < END:
            iso[BANK + i + 1], iso[BANK + i + 3] = moved[base] >> 8, moved[base] & 0xFF
    return moved


if __name__ == "__main__":
    d = modules.ISO.read_bytes()
    tab = textcodec.load_tables(d)
    out = ROOT / "text" / "jp" / "main.tsv"
    rows = ids(d)
    out.write_text("".join("%s\t%s\n" % (i, textcodec.decode(m, tab)) for i, m in rows), encoding="utf-8")
    print("main program strings: %d -> %s" % (len(rows), out.relative_to(ROOT)))
