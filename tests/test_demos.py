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
assert demos.opening_line("Hi") == bytes([122, 7, 2]) + b"Hi\0"          # centred: pixels 121-134
assert demos.opening_line("x" * 40)[:3] == bytes([8, 0, 16])            # the widest line takes all 16 cells
ev = demos.opening_events((ROOT / "text/en/opening.txt").read_text(encoding="utf-8"))
for line in (e[1] for e in ev if e[1]):
    demos.opening_line(line)
assert len(ev) < 128 and all(a[0] < b[0] for a, b in zip(ev, ev[1:])) and ev[-1][1] is None
c0, cells = demos.render("Hi")
assert c0 == 7 and len(cells) == 2 and all(len(c) == 64 for c in cells)
for c in cells:     # letters (plane 0) and outline (plane 1) never overlap, and both are drawn
    assert not any(c[i] & c[i + 32] for i in range(32))
assert any(any(c[:32]) for c in cells) and any(any(c[32:]) for c in cells)
plan = demos.ending_plan((ROOT / "text/en/ending_voice.txt").read_text(encoding="utf-8"))
assert all(a[0] < b[0] for a, b in zip(plan, plan[1:])) and plan[-1][2] is None
for frame, who, line, blocks in plan:
    if line:
        assert who in demos.COLOURS and len(blocks) == demos.opening_line(line)[2]
        assert len(set(blocks)) == len(blocks) and all(64 <= b < 508 for b in blocks)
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
