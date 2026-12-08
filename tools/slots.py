"""slots.py [ISO]: the disc's program slots.

The boot program ($3AE7) turns a program number N into LBA N*128+2 and reads up to 128 sectors from there
(sector count from a table at $3B08). ADPCM streams sit at LBA 0x4002+N*128 ($3AB1). This lists every slot:
used sectors (up to the last non-zero one), Shift-JIS text bytes, and whether the copy 0x9000 sectors later
is identical."""
import re
import sys

ISO = sys.argv[1] if len(sys.argv) > 1 else "work/t02.iso"
SLOT = 128
MIRROR = 0x9000
PAIR = rb"(?:[\x81-\x83][\x40-\xFC]|[\x88-\x9F][\x40-\xFC]|[\xE0-\xEA][\x40-\xFC])"
RUN = re.compile(rb"(?:" + PAIR + rb"[\x00-\x1F]?){4,}")


def slot(d, n, base=2):
    return d[(n * SLOT + base) * 2048:((n + 1) * SLOT + base) * 2048]


def used(b):
    return (len(b.rstrip(b"\0")) + 2047) // 2048


if __name__ == "__main__":
    d = open(ISO, "rb").read()
    nsec = len(d) // 2048
    print("sectors", nsec)
    sizes = []
    for n in range((nsec - 2) // SLOT + 1):
        b = slot(d, n)
        u = used(b)
        sizes.append(u)
        if not u:
            continue
        text = sum(len(m.group()) for m in RUN.finditer(b))
        m = slot(d, n, 2 + MIRROR)
        mirror = "mirror=same" if m and m == b[:len(m)] and len(m) == len(b) else ("mirror=DIFF" if any(m) else "")
        print("slot %02X lba %5d used %3d text %6d %s head %s" % (n, n * SLOT + 2, u, text, mirror, b[:12].hex()))
    # is the size table on the disc?
    key = bytes(sizes[0x20:0x30])
    print("size table search:", [hex(m.start()) for m in re.finditer(re.escape(key), d)][:5])
