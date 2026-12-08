"""survey.py [ISO]: where the Shift-JIS text sits on the data track -> work/survey.tsv, summary on stdout.

A run is 4+ consecutive double-byte Shift-JIS characters, allowing single control bytes < 0x20 between them
(and the two-byte wait code 0C xx). It counts as text only when at least 40% of its characters are kana or
full-width punctuation (lead bytes 81-83): tile maps, sound data and ADPCM match the bare pattern too.
Columns: offset(hex) slot offset-in-slot(hex) length text."""
import re
import sys

ISO = sys.argv[1] if len(sys.argv) > 1 else "work/t02.iso"
PAIR = rb"(?:[\x81-\x83][\x40-\xFC]|[\x88-\x9F][\x40-\xFC]|[\xE0-\xEA][\x40-\xFC])"
RUN = re.compile(rb"(?:" + PAIR + rb"(?:\x0C[\x00-\xFF]|[\x00-\x1F])?){4,}")
KANA = re.compile(rb"[\x81-\x83][\x40-\xFC]")


def is_text(b):
    pairs = re.findall(PAIR, b)
    kana = sum(1 for p in pairs if 0x81 <= p[0] <= 0x83)
    if kana * 10 < len(pairs) * 4:
        return False
    try:
        b.decode("cp932")
    except UnicodeDecodeError:
        return False
    return True


def runs(d):
    """(offset, bytes) of every text run in d."""
    for m in RUN.finditer(d):
        if is_text(m.group()):
            yield m.start(), m.group()


def show(b):
    return "".join(ch if ch >= " " else "<%02X>" % ord(ch) for ch in b.decode("cp932", "replace"))


if __name__ == "__main__":
    d = open(ISO, "rb").read()
    per = {}
    total = 0
    with open("work/survey.tsv", "w", encoding="utf-8") as o:
        for off, b in runs(d):
            slot = (off // 2048 - 2) // 128
            o.write("%07X\t%02X\t%05X\t%d\t%s\n" % (off, slot, off - (slot * 128 + 2) * 2048, len(b), show(b)))
            e = per.setdefault(slot, [0, 0])
            e[0] += 1
            e[1] += len(b)
            total += len(b)
    print("text bytes", total, "in", sum(e[0] for e in per.values()), "runs")
    for slot in sorted(per):
        print("slot %02X: %5d runs %7d bytes" % (slot, per[slot][0], per[slot][1]))
