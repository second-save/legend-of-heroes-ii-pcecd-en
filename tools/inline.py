"""inline.py: strings inside the main program's code (menus, prompts; docs/re "Inline strings").

Printed by JSR $4ED5 / BIT addr, JSR $4ED1 / BIT addr and JSR $503E / BIT addr; the string is in the same bank as the call, or in
bank $68 when addr < $6000. Printer buffer format: a code's numbers are raw bytes (ARGS), written {!hex} here.

    python3 -X utf8 tools/inline.py     write text/jp/inline.tsv: id (iBBAAAA = bank, address), text
    insert(iso, new)                    new = {id: bytes}. In place when it fits, else in a filler run of the
                                        same bank (FF or 00, 48+ bytes), with every BIT operand rewritten."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import modules
import textcodec
from freespace import runs

MAIN = 0x41000
BANKS = 0x10
CALLS = (0x4ED5, 0x503E, 0x4ED1)     # $4ED1: found late (level-up lines), same string format
ARGS = {0x02: 1, 0x03: 1, 0x10: 1, 0x11: 1, 0x13: 1, 0x15: 1, 0x16: 4, 0x18: 4, 0x1C: 1, 0x1D: 1, 0x1E: 1}


def _off(bank, addr):
    return MAIN + bank * 0x2000 + addr - (0x4000 if bank == 0 else 0x6000)


def parts(d, o):
    """[(is_text, bytes)] of the string at offset o, without its 00."""
    out, i = [], o
    while d[i]:
        c = d[i]
        n = 1 + ARGS.get(c, 0) if c < 0x20 else 2 if (0x80 <= c < 0xA0 or c >= 0xE0) else 1
        text = c >= 0x20
        if out and out[-1][0] == text and (text or not ARGS.get(c)) and not (not text and len(out[-1][1]) > 1):
            out[-1] = (text, out[-1][1] + d[i:i + n])
        else:
            out.append((text, bytes(d[i:i + n])))
        i += n
        assert i - o < 600, hex(o)
    return out


def strings(d):
    """{id: (bank, addr, [operand offsets])} for every distinct string."""
    found = {}
    for call in CALLS:
        pat = bytes([0x20, call & 0xFF, call >> 8, 0x2C])
        p = d.find(pat, MAIN)
        while 0 <= p < MAIN + BANKS * 0x2000:
            bank = (p - MAIN) // 0x2000
            addr = d[p + 4] | d[p + 5] << 8
            if 0x4000 <= addr < 0x8000 and (bank or addr < 0x6000):
                tb = 0 if addr < 0x6000 else bank
                found.setdefault("i%02X%04X" % (0x68 + tb, addr), (tb, addr, []))[2].append(p + 4)
            p = d.find(pat, p + 1)
    return found


def show(d, o, tab):
    return "".join(textcodec.decode(b, tab) if t or len(b) == 1 else "{!%s}" % b.hex() for t, b in parts(d, o))


def insert(iso, new):
    found = strings(bytes(iso))
    free = {}
    grown = []
    for sid, data in sorted(new.items()):
        bank, addr, refs = found[sid]
        o = _off(bank, addr)
        old = sum(len(b) for _, b in parts(iso, o)) + 1
        data += b"\x00"
        if len(data) <= old:
            iso[o:o + len(data)] = data
            continue
        grown.append((sid, data, old))
    for sid, data, old in sorted(grown, key=lambda g: -len(g[1])):   # biggest first: small ones reuse freed slots
        bank, addr, refs = found[sid]
        if bank not in free:        # filler runs of this bank, 2 bytes kept as a guard after what precedes
            seg = bytes(iso[MAIN + bank * 0x2000:MAIN + (bank + 1) * 0x2000])
            free[bank] = [[a + 2, a + n] for a, n, _ in runs(seg, 48)]
        r = next((r for r in free[bank] if r[0] + len(data) <= r[1]), None)
        assert r, "inline string %s: no room in bank %02X for %d bytes" % (sid, 0x68 + bank, len(data))
        iso[MAIN + bank * 0x2000 + r[0]:MAIN + bank * 0x2000 + r[0] + len(data)] = data
        to = r[0] + (0x4000 if bank == 0 else 0x6000)
        r[0] += len(data)
        for p in refs:
            iso[p], iso[p + 1] = to & 0xFF, to >> 8
        a = addr - (0x4000 if bank == 0 else 0x6000)    # the old copy has no reference left: its bytes are free
        free[bank].append([a, a + old])


if __name__ == "__main__":
    d = modules.ISO.read_bytes()
    tab = textcodec.load_tables(d)
    found = strings(d)
    out = ROOT / "text" / "jp" / "inline.tsv"
    out.write_text("".join("%s\t%s\n" % (sid, show(d, _off(b, a), tab)) for sid, (b, a, _) in sorted(found.items())),
                   encoding="utf-8")
    print("inline strings: %d -> %s" % (len(found), out.relative_to(ROOT)))
