"""hexview.py ISO OFFSET [LEN]: hex dump with Shift-JIS shown inline (double-byte pairs decoded, others as hex).

usage: python3 -X utf8 tools/hexview.py work/t02.iso 0xEC4800 512
One line per 24 bytes: offset, hex, then the text view (. for non-text bytes)."""
import sys


def text_view(b):
    out, i = [], 0
    while i < len(b):
        c = b[i]
        if i + 1 < len(b) and (0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEA) and 0x40 <= b[i + 1] <= 0xFC:
            try:
                out.append(b[i:i + 2].decode("cp932"))
                i += 2
                continue
            except UnicodeDecodeError:
                pass
        out.append(chr(c) if 0x20 <= c < 0x7F else "<%02X>" % c)
        i += 1
    return "".join(out)


if __name__ == "__main__":
    path, off = sys.argv[1], int(sys.argv[2], 0)
    n = int(sys.argv[3], 0) if len(sys.argv) > 3 else 256
    with open(path, "rb") as f:
        f.seek(off)
        d = f.read(n)
    for i in range(0, len(d), 24):
        row = d[i:i + 24]
        print("%08X  %-72s" % (off + i, row.hex(" ")))
    print(text_view(d))
