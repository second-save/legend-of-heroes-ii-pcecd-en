"""lz.decode on the first town's text block: message 0x3C is the first line of dialogue of a new game
(checked against the bytes the game put in its RAM buffer). Skipped without work/t02.iso."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lz import decode

iso = ROOT / "work" / "t02.iso"
if not iso.is_file():
    print("test_lz: no work/t02.iso, skipped")
    sys.exit(0)
d = iso.read_bytes()
base = (3 * 128 + 2) * 2048 + 0x5251  # slot 03, CPU $9251 with bank $75 at $8000
# the game restarts the decoder at the block start and skips N messages; one pass gives the same bytes
out, end = decode(d, base, n=0x2000)
msgs = out.split(b"\x00")
assert msgs[0x3B].startswith(bytes.fromhex("1033bababc70d7b8ca")), msgs[0x3B][:16].hex()
# the game's source pointer ($31/$32) after that message was $9AF9 (logged with tools/lua/execlog.lua)
n = sum(len(m) + 1 for m in msgs[:0x3C])
assert decode(d, base, n=n)[1] - base == 0x9AF9 - 0x9251
# compressor: decode(encode(x)) == x, and no larger than the original stream
from lz import encode

raw = out[:n]
enc = encode(raw)
assert decode(enc, 0, n=len(raw))[0] == raw
assert len(enc) <= 0x9AF9 - 0x9251, len(enc)
assert encode(b"") == b"" and decode(encode(b"\x00" * 40), 0, n=40)[0] == b"\x00" * 40
# shortest-path parse: same bytes back, never larger than the greedy one
from lz import encode_best

for sample in (raw, raw[:300], b"\x00" * 40, b"abcabcabc" * 50, b""):
    best = encode_best(sample)
    assert decode(best, 0, n=len(sample))[0] == sample
    assert len(best) <= len(encode(sample)), (len(best), len(encode(sample)))
print("greedy %d, shortest path %d bytes" % (len(enc), len(encode_best(raw))))
print("test_lz ok")
