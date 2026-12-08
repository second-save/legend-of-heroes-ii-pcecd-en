"""modules.py [SLOT..]: text blocks of the program modules (default: every slot 00-7F that has them).

A module starts with a resource table of 3-byte entries (the first three are JMPs): bank offset, then a 16-bit
value that is a plain offset inside the module from that bank ($4743/$46EF: top 3 bits = bank, low 13 = address).
Resource 4 is the text table: 16-bit module offsets, one per text block, up to the first block. A block is one
LZSS stream (tools/lz.py) of 00-terminated messages; the game opens block $AF and skips N messages ($7DA2).

Prints per slot: blocks, messages, compressed and decoded bytes. `python3 tools/modules.py 03 -v` lists blocks."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lz import decode

ISO = Path(__file__).resolve().parents[1] / "work" / "t02.iso"
SLOT = 128 * 2048
# The slots that are this game's modules (header 4C 15 60 4C 15 60 4C 15 60). Other slots also parse as text
# tables (chapter demo data, another game's leftovers) and must never be rebuilt.
GAME_SLOTS = frozenset([*range(0x02, 0x0F), *range(0x10, 0x14), 0x15, 0x1C, 0x1D])
MARK = bytes(range(16))


def slot_base(n):
    return (n * 128 + 2) * 2048


def text_table(d, n):
    """[(block index, module offset)] or None when the slot has no plausible text table."""
    b = slot_base(n)
    if d[b] != 0x4C or d[b + 3] != 0x4C or d[b + 6] != 0x4C:
        return None
    t = d[b + 12] * 0x2000 + (d[b + 13] | d[b + 14] << 8)
    if not 0x20 <= t < SLOT - 2:
        return None
    # The table ends at the first block that follows it (town modules), or at the bytes 00 01 .. 0F that
    # follow it in the other modules (their blocks are not in table order and may sit before the table).
    # 0000 and a pointer to the table itself = no block.
    lowest = SLOT
    ptrs, o = [], t
    while o < lowest and o < t + 0x400 and d[b + o:b + o + 16] != MARK:
        p = d[b + o] | d[b + o + 1] << 8
        if p > t:
            lowest = min(lowest, p)
        ptrs.append(p)
        o += 2
    if (o != lowest and d[b + o:b + o + 16] != MARK) or len([p for p in ptrs if p]) < 2:
        return None
    return [(i, p) for i, p in enumerate(ptrs) if p and p != t]


def resources(d, n):
    """Module offsets of the header's resources 3, 4 (the text table) and 5 (what follows the text).

    Only these: the 3-byte entries after them are not offsets, and taking them as block ends cut text blocks
    short (a text block runs to the next text pointer)."""
    b = slot_base(n)
    offs, i, lowest = [], 3, SLOT
    while i * 3 < lowest and i < 6:
        o = d[b + i * 3] * 0x2000 + (d[b + i * 3 + 1] | d[b + i * 3 + 2] << 8)
        if o > 9:
            lowest = min(lowest, o)
        offs.append(o)
        i += 1
    return offs


def blocks(d, n):
    """[(index, offset, end, messages)] for each distinct text block of slot n.

    A block ends where the next block or the next resource starts. Bytes decoded after the last 00 are the
    stream's padding bits, not a message, and are dropped."""
    tab = text_table(d, n)
    if not tab:
        return []
    b = slot_base(n)
    starts = sorted(set(p for _, p in tab) | set(resources(d, n)))  # resource 4 = the table itself, a bound too
    out = []
    for i, p in tab:
        if any(o[1] == p for o in out):
            continue
        k = starts.index(p)
        if k + 1 < len(starts):
            raw, e = decode(d, b + p, end=b + starts[k + 1])
        else:
            raw, e = decode(d, b + p, n=0x4000)  # nothing after it: bounded by size only
        out.append((i, p, e - b, raw.split(b"\x00")[:-1]))
    return out


def rebuild(iso, n, new):
    """Rewrite slot n's text in place (iso: bytearray). new = {(block index, message index): bytes without 00}.

    Blocks keep their order on disc; a block with a changed message is re-compressed, the others are copied as
    they are; the table is rewritten. The text may grow into the filler (FF or 00) that follows it, up to the
    next resource or the table, and then into the module's other FF runs. Returns (old size, new size, room).
    A block that moved to another run is followed by filler: `blocks` then reads junk messages after its
    real ones (the game never does: it only skips to the message it wants)."""
    from lz import encode_best as encode
    b = slot_base(n)
    tab = text_table(iso, n)
    t = iso[b + 12] * 0x2000 + (iso[b + 13] | iso[b + 14] << 8)
    bl = sorted(blocks(iso, n), key=lambda x: x[1])
    start, last = bl[0][1], bl[-1][1]          # the last pointer is the end mark: nothing to copy there
    bounds = [x for x in resources(iso, n) + [t, SLOT] if x > last]
    limit, fill = last, iso[b + last]
    while fill in (0, 0xFF) and limit < min(bounds) and iso[b + limit] == fill:
        limit += 1
    # Room: the text's own area, then the module's other FF runs below 64K (pointers are 16 bits). A loaded
    # module is never written to (checked on slot 03: RAM = disc), so FF filler is free.
    from freespace import runs
    regions = [[start, limit]] + [[o, o + ln] for o, ln, v in runs(bytes(iso[b:b + 0x10000]), 256)
                                  if v == 0xFF and (o + ln <= start or o >= limit)]
    room = sum(r[1] - r[0] for r in regions)
    data = []
    for k, (idx, p, e, msgs) in enumerate(bl[:-1]):
        if any((idx, i) in new for i in range(len(msgs))):
            data.append(encode(b"".join(new.get((idx, i), m) + b"\x00" for i, m in enumerate(msgs))))
        else:
            data.append(bytes(iso[b + p:b + bl[k + 1][1]]))
    moved, top = {}, start
    for (idx, p, e, msgs), raw in zip(bl, data):    # plan first: nothing is written when it does not fit
        r = next((r for r in regions if r[0] + len(raw) <= r[1]), None)
        assert r, "slot %02X: text needs %d bytes, %d available" % (n, sum(map(len, data)), room)
        moved[p] = r[0]
        r[0] += len(raw)
        top = max(top, r[0])
    iso[b + start:b + limit] = bytes([fill if fill in (0, 0xFF) else 0xFF]) * (limit - start)
    for (idx, p, e, msgs), raw in zip(bl, data):
        iso[b + moved[p]:b + moved[p] + len(raw)] = raw
    moved[last] = top                       # the end mark stays the highest pointer
    for i, p in tab:
        o = b + t + 2 * i
        iso[o:o + 2] = moved[p].to_bytes(2, "little")
    return last - start, sum(map(len, data)), room


if __name__ == "__main__":
    d = ISO.read_bytes()
    args = [a for a in sys.argv[1:] if a != "-v"]
    verbose = "-v" in sys.argv
    slots = [int(a, 16) for a in args] or range(0x80)
    tot = [0, 0, 0, 0]
    for n in slots:
        bl = blocks(d, n)
        if not bl:
            continue
        msgs = sum(len(m) for _, _, _, m in bl)
        comp = sum(e - p for _, p, e, _ in bl[:-1])
        dec = sum(sum(len(x) + 1 for x in m) for _, _, _, m in bl[:-1])
        tot = [tot[0] + len(bl), tot[1] + msgs, tot[2] + comp, tot[3] + dec]
        print("slot %02X: %3d blocks %5d messages, %6d bytes compressed -> %6d (last block not counted)" % (
            n, len(bl), msgs, comp, dec))
        if verbose:
            for i, p, e, m in bl:
                print("  block %02X at %05X-%05X: %4d messages, %5d bytes" % (i, p, e, len(m), sum(len(x) + 1 for x in m)))
    print("total: %d blocks, %d messages, %d compressed -> %d bytes" % tuple(tot))
