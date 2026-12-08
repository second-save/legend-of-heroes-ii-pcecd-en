"""extract.py: every dialogue message of every module -> text/jp/ (not in git: it is the game's script).

  text/jp/messages.tsv  one line per distinct message, in order of first appearance:
                        id (m00001..), uses, first place (slot:block:index, hex), text (tools/textcodec.py form)
  text/jp/where.tsv     every place a message is used: slot, block, index, id

A block counts as dialogue when under 2% of its bytes are bytes the printer could not draw (E0-FF pairs that
are not Shift-JIS, cut-off control codes); the others (each module's event script, block 06) are skipped and
listed in text/jp/skipped.tsv. Prints totals only."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import modules
import textcodec

BAD = re.compile(r"\{(?:=[EF]|!)([0-9A-Fa-f]+)\}")


def is_text(texts, nbytes):
    bad = sum(sum(len(x) // 2 + 1 for x in BAD.findall(t)) for t in texts)
    return bad * 50 < max(nbytes, 1)


def walk(d, tab):
    """(slot, block, [bytes], is_text) for every block of every module."""
    for slot in range(0x80):
        bl = modules.blocks(d, slot)
        mark = max((b[1] for b in bl), default=0)  # the highest pointer is the end mark, not a block
        for idx, p, e, msgs in bl:
            if p == mark:
                continue
            texts = [textcodec.decode(m, tab) for m in msgs]
            yield slot, idx, msgs, texts, is_text(texts, sum(len(m) for m in msgs))


if __name__ == "__main__":
    d = modules.ISO.read_bytes()
    tab = textcodec.load_tables(d)
    out = ROOT / "text" / "jp"
    out.mkdir(parents=True, exist_ok=True)
    ids, first, uses, where, skipped = {}, {}, {}, [], []
    for slot, idx, msgs, texts, ok in walk(d, tab):
        if not ok:
            skipped.append("%02X\t%02X\t%d\t%d" % (slot, idx, len(msgs), sum(len(m) for m in msgs)))
            continue
        for k, (m, t) in enumerate(zip(msgs, texts)):
            if t not in ids:
                ids[t] = "m%05d" % (len(ids) + 1)
                first[t] = "%02X:%02X:%03X" % (slot, idx, k)
            uses[t] = uses.get(t, 0) + 1
            where.append("%02X\t%02X\t%03X\t%s" % (slot, idx, k, ids[t]))
    (out / "messages.tsv").write_text(
        "".join("%s\t%d\t%s\t%s\n" % (ids[t], uses[t], first[t], t) for t in ids), encoding="utf-8")
    (out / "where.tsv").write_text("\n".join(where) + "\n", encoding="utf-8")
    (out / "skipped.tsv").write_text("\n".join(skipped) + "\n", encoding="utf-8")
    print("distinct messages %d (%d characters), places %d, skipped blocks %d" % (
        len(ids), sum(len(t) for t in ids), len(where), len(skipped)))
