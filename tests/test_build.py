"""Module text rebuild and the English encoder. The disc part is skipped without work/t02.iso."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import en
import font
import modules

assert en.encode("{10:3}Hi{n}{13}") == b"\x103Hi\x0d\x13"
assert en.encode("{10:3}14 men") == b"\x103\x0f14 men"      # a digit after a number code is fenced off
assert en.encode("{1D:2}5") == b"\x1d25" and en.encode("{1D}5") == b"\x1d\x0f5"
assert en.wrap("a" * 20 + " " + "b" * 20) == "a" * 20 + "{n}" + "b" * 20
assert en.wrap("{1D}, then. Thank you very much.") == "{1D}, then.{n}Thank you very much."   # item = 16 letters
assert en.wrap("aaaaaa bbbbbb cccccc dddddd eeee") == "aaaaaa bbbbbb cccccc{n}dddddd eeee"            # no one-word last line
assert en.fit("{1B} h {1B} m") == "{1B} h {1B} m"                                           # numbers in a menu
assert en.fit("a" * 20 + " {!0d0d}  " + "b" * 20) == "a" * 20 + " {!0d0d}  " + "b" * 20     # raw newline, spaces kept
assert en.wrap("{10:3}" + "a b " * 7) == "{10:3}" + "a b " * 6 + "a b"
assert all(len(line) <= en.COLS for line in en.wrap("word " * 40).split("{n}"))
assert len(font.table()) == 96 * 16 and not any(b & 3 for b in font.table())
assert en.encode("Hey{11:10} You") == b"Hey \x1110You"           # the space fills the half cell before the code
assert en.encode("Hey.{11:10} You") == b"Hey.\x1110 You" and en.encode("Hey{n} You") == b"Hey\x0d You"
# word dictionary: codes for the words that pay, and the letters come back
import dictionary

runs = [b"Your Highness, the monsters are gone.", b"Your Highness is here, and the monsters too."] * 4
words = dictionary.train(runs)
assert b"Your" in words and b" monsters" in words and all(len(w) > 2 for w in words)
sub = dictionary.sub(words)
for r in runs:
    assert len(sub(r)) < len(r) and dictionary.expand(sub(r), words) == r
t = dictionary.table(words, 0x7100)
k = words.index(b" monsters")
p = t[(1 + k) * 2] | t[(1 + k) * 2 + 1] << 8
assert t[p - 0x7100:p - 0x7100 + 10] == b" monsters\x00" and len(t) == dictionary.AREA
assert dictionary.sub([]) is None and en.encode("{1F:4D}and", dictionary.sub([b"Mand"])) == b"\x1f\x4dand"

# Other > Tactics prints list E's values (sE000-sE007) in an 8-letter field: a 9th letter wraps and scrolls the menu
rows = dict(l.split("\t", 1) for l in (ROOT / "text/en/main.tsv").read_text().splitlines() if l.startswith("sE"))
assert all(len(rows["sE%03d" % k].strip()) <= 8 for k in range(8)), rows

if not modules.ISO.is_file():
    print("test_build: no work/t02.iso, disc part skipped")
    sys.exit(0)
d = modules.ISO.read_bytes()
iso = bytearray(d)
n = 0
for slot in range(0x80):
    if modules.blocks(d, slot):
        modules.rebuild(iso, slot, {})      # nothing changed: every byte stays
        n += 1
assert iso == d and n > 80, n
# re-compressing a block keeps its messages and the other blocks
bl = modules.blocks(d, 3)
idx, _, _, msgs = bl[0x14 - bl[0][0]] if bl[0x14 - bl[0][0]][0] == 0x14 else next(b for b in bl if b[0] == 0x14)
modules.rebuild(iso, 3, {(idx, 0x3B): b"Hello"})
after = {b[0]: b[3] for b in modules.blocks(iso, 3)}
for i, _, _, m in bl[:-1]:
    assert after[i] == (m[:0x3B] + [b"Hello"] + m[0x3C:] if i == idx else m), hex(i)
print("test_build ok (%d modules)" % n)
