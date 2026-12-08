"""freespace.py [SLOT..]: runs of 256+ identical 00 or FF bytes inside each module's loaded size
(size table at LBA 2). The first 0x50 sectors of a program are resident (banks $73-$86, `$3A6B`); sectors
beyond that go to ADPCM RAM (`$3A8A` -> AD_READ), so they are sound, not program."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modules


def runs(b, least=256):
    i, n = 0, len(b)
    while i < n:
        if b[i] in (0, 0xFF):
            j = i
            while j < n and b[j] == b[i]:
                j += 1
            if j - i >= least:
                yield i, j - i, b[i]
            i = j
        else:
            i += 1


if __name__ == "__main__":
    d = modules.ISO.read_bytes()
    sizes = d[2 * 2048:2 * 2048 + 256]
    for n in [int(a, 16) for a in sys.argv[1:]] or [s for s in range(0x80) if modules.text_table(d, s)]:
        base = modules.slot_base(n)
        size = sizes[n] * 2048
        res = min(size, 0x50 * 2048)
        body = d[base:base + res]
        tab = modules.text_table(d, n)
        text_end = max(e for _, _, e, _ in modules.blocks(d, n)) if tab else 0
        free = list(runs(body))
        print("slot %02X: %3d sectors (%d resident bytes), text ends %05X, free %6d: %s" % (
            n, sizes[n], res, text_end, sum(r[1] for r in free),
            " ".join("%05X+%X" % (o, ln) for o, ln, _ in free[:8])))
