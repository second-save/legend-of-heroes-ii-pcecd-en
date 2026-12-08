"""Every message of every module text block decodes to text and encodes back to the same bytes.
Skipped without work/t02.iso."""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import modules
import textcodec

if not modules.ISO.is_file():
    print("test_textcodec: no work/t02.iso, skipped")
    sys.exit(0)
d = modules.ISO.read_bytes()
tab = textcodec.load_tables(d)
n = bad = 0
raw = Counter()
for slot in range(0x80):
    for idx, p, e, msgs in modules.blocks(d, slot):
        for k, m in enumerate(msgs):
            n += 1
            t = textcodec.decode(m, tab)
            raw.update(x[:2] for x in t.split("{")[1:] if x[0] in "=$!")
            if textcodec.encode(t, tab) != m:
                bad += 1
                if bad <= 3:
                    print("mismatch slot %02X block %02X message %d: %s" % (slot, idx, k, m.hex()))
print("messages %d, mismatches %d, escapes %s" % (n, bad, dict(raw.most_common(8))))
assert n > 10000 and not bad
print("test_textcodec ok")
