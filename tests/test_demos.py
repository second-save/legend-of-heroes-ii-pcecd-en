"""Chapter demo narration: the pair encoder, and every English line against the disc's strings."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import demos

assert demos.encode("{17}Bo{18}{n}Hi.{00}") == b"\x17Bo\x18\x01Hi. \x00"       # an odd run is padded
assert demos.encode("Hey, {0C:28}you{00}") == b"Hey,\x0c\x28 you\x00"           # or hands its space on
assert demos.encode("Yes...{0C:3c} What?{00}") == b"Yes...\x0c\x3c What?\x00"
assert demos.encode("Yeah...{0C:3c} What{00}") == b"Yeah... \x0c\x3cWhat\x00"   # or takes the next run's
for bad in ("x" * 37 + "{00}", "a{n}b{n}c{n}d{n}e{00}"):
    try:
        demos.encode(bad)
    except AssertionError:
        continue
    raise SystemExit("encode accepted " + bad)

en = dict(line.split("\t", 1) for line in (ROOT / "text/en/demo.tsv").read_text(encoding="utf-8").splitlines())
for text in en.values():
    demos.encode(text)
assert demos.ending_line("{09} Yuji Kudo", 1) == b"\x09 Yuji Kudo" and demos.ending_line("/*", 1) == b"/*"
assert demos.ending_line("{09}Music", 1) == b"\x09Music "        # letters go in pairs
for bad in ("{09}" + "x" * 20, "x" * 23):
    try:
        demos.ending_line(bad, 1)
    except AssertionError:
        continue
    raise SystemExit("ending_line accepted " + bad)
page = 0
for ln in (ROOT / "text/en/ending.txt").read_text(encoding="utf-8")[:-1].split("\n"):
    demos.ending_line(ln, page)
    page += ln == "/*"
iso = ROOT / "work/t02.iso"
if not iso.is_file():
    print("test_demos: no work/t02.iso, disc part skipped")
    sys.exit(0)
d = iso.read_bytes()
ids = {"d%02X%04X" % (s, a) for s in demos.SLOTS
       for a in demos.strings(d[demos.base(s):demos.base(s) + 128 * 2048])}
assert set(en) <= ids, sorted(set(en) - ids)
assert len(ids) == 118, len(ids)
print("test_demos ok (%d of %d strings in English)" % (len(en), len(ids)))
