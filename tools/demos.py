"""demos.py: the narration of the chapter demos (slots with header 78 64 F5; docs/re "Chapter demos").

Each demo is its own program loaded at $4000 (file offset = address - $4000). Its printer is called as
`JSR printer / BIT string`; a string is Shift-JIS pairs plus the control codes in ARGS, ended by 00/02/03/09.

    python3 -X utf8 tools/demos.py            -> text/jp/demo.tsv (id d<slot><address>, text)
    strings(seg) -> {address: (length, text, [call sites])}
    insert(iso, en) -> writes text/en ids into both disc copies, moving strings that grow"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SLOTS = [0x20, 0x23, 0x26, 0x29, 0x2C, 0x2F, 0x32, 0x35, 0x38, 0x3B, 0x3E]
MIRROR = 0x9000 * 2048
SIG = bytes.fromhex("a5fc48a5ff48a5fe4820")        # start of the printer
GETFNT = bytes.fromhex("a90185ff2060e060")          # LDA #1 / STA $FF / JSR EX_GETFNT / RTS
ARGS = {0x09: 2, 0x0A: 2, 0x0B: 2, 0x0C: 1, 0x15: 1}  # other codes below 20 take none
ENDS = (0x00, 0x02, 0x03, 0x09)


def base(slot):
    return (2 + slot * 128) * 2048


def parse(seg, addr):
    """-> (length in bytes, text, [addresses of strings it calls or jumps to])"""
    o = addr - 0x4000
    out, subs = [], []
    while True:
        b = seg[o]
        if b >= 0x20:
            pair = seg[o:o + 2]
            if b < 0x80:
                out.append(pair.decode("ascii"))
            else:
                try:
                    out.append(pair.decode("cp932"))
                except UnicodeDecodeError:
                    out.append("{=%s}" % pair.hex())
            o += 2
            continue
        n = ARGS.get(b, 0)
        arg = seg[o + 1:o + 1 + n]
        o += 1 + n
        if b == 0x01:
            out.append("{n}")
        elif b in (0x09, 0x0A):
            t = arg[0] | arg[1] << 8
            subs.append(t)
            out.append("{%02X:%04X}" % (b, t))
        else:
            out.append("{%02X%s}" % (b, ":" + arg.hex() if n else ""))
        if b in ENDS:
            return o - (addr - 0x4000), "".join(out), subs


def strings(seg):
    p = seg.find(SIG)
    if p < 0:
        return {}
    call = bytes([0x20, p & 255, (p >> 8) + 0x40, 0x2C])
    found, todo = {}, []
    for m in re.finditer(re.escape(call), seg[:0xC000]):
        a = seg[m.end()] | seg[m.end() + 1] << 8
        todo.append((a, m.end()))
    while todo:
        a, site = todo.pop()
        if not 0x4000 <= a < 0x10000:
            continue
        if a in found:
            found[a][2].append(site)
            continue
        n, text, subs = parse(seg, a)
        found[a] = (n, text, [site])
        # a string reached from another string: its pointer sits inside that string
        o = a - 0x4000
        for t in subs:
            k = seg.find(bytes([t & 255, t >> 8]), o, o + n)
            todo.append((t, k))
    return found


COLS = 36       # letters per line (18 cells); the box holds 4 lines
TOKEN = re.compile(r"\{[^}]*\}|[^{]+")


def encode(text):
    """English with {codes} -> bytes: letters go in pairs (one 12 px cell); a run of odd length hands its
    trailing space to the next run of the line, or is padded with a space."""
    import font
    items = TOKEN.findall(text)
    out = bytearray()
    width = 0
    for i, it in enumerate(items):
        if it == "{n}":
            out.append(1)
            width = 0
        elif it[0] == "{":
            code, _, arg = it[1:-1].partition(":")
            out.append(int(code, 16))
            out += bytes.fromhex(arg)
        else:
            if len(it) % 2:
                nxt = next((k for k in range(i + 1, len(items)) if items[k][0] != "{" or items[k] == "{n}"), None)
                if it.endswith(" ") and nxt is not None and items[nxt] != "{n}":
                    it, items[nxt] = it[:-1], " " + items[nxt]
                elif nxt is not None and items[nxt].startswith(" "):
                    it, items[nxt] = it + " ", items[nxt][1:]
                else:
                    it += " "
            out += bytes(font.CODES[c] for c in it)
            width += len(it)
            assert width <= COLS, "line of %d letters with padding: %s" % (width, text)
    assert text.count("{n}") < 4, "more than 4 lines: " + text
    return bytes(out)


def engine(org, ending=False):
    """(the glyph routine + font assembled at org, symbols) from tools/asm/demo.s; ending adds `pair`"""
    import os
    import subprocess
    import tempfile
    import font
    with tempfile.TemporaryDirectory() as t:
        obj, link, out = (os.path.join(t, n) for n in ("a.o", "a.link", "a.bin"))
        subprocess.run(["wla-huc6280", "-D", "ORG=%d" % org] + (["-D", "ENDING=1"] if ending else [])
                       + ["-o", obj, "demo.s"], cwd=HERE / "asm", check=True)
        Path(link).write_text(f"[objects]\n{obj}\n")
        subprocess.run(["wlalink", "-S", "-r", link, out], check=True, capture_output=True)
        binary = bytearray(Path(out).read_bytes())
        sym = {p[1]: int(p[0].split(":")[1], 16) for p in
               (line.split() for line in Path(out[:-4] + ".sym").read_text().splitlines())
               if len(p) == 2 and ":" in p[0]}
    f = sym["font"] - 0x4000
    binary[f:f + 96 * 16] = font.table()
    return bytes(binary[org - 0x4000:sym["glyph_end"] - 0x4000]), sym


def insert(iso, en):
    """en = {id: English}. Patches each demo slot that has English: the font hook, then the strings (in place
    when they fit, else in the slot's free FF run, with every `BIT string` operand updated)."""
    for s in SLOTS:
        seg = bytearray(iso[base(s):base(s) + 0xC000])
        found = strings(bytes(seg))
        new = {a: encode(en["d%02X%04X" % (s, a)]) for a in found if "d%02X%04X" % (s, a) in en}
        if not new:
            continue
        g = seg.find(GETFNT)
        # the biggest FF run in the banks the strings live in ($6000-$9FFF)
        a, n = max(((m.start(), m.end() - m.start()) for m in re.finditer(rb"\xff{64,}", bytes(seg[:0x6000]))),
                   key=lambda r: r[1])
        free, end = 0x4000 + a, 0x4000 + a + n
        code, _ = engine(free)
        seg[a:a + len(code)] = code
        seg[g + 5:g + 7] = bytes([free & 255, free >> 8])
        # free regions [address, size]: the rest of the FF run and the old place of every string that moves
        room = [[free + len(code), end - free - len(code)]]
        room += [[addr, found[addr][0]] for addr, data in new.items() if len(data) > found[addr][0]]
        for addr, data in sorted(new.items(), key=lambda kv: -len(kv[1])):
            size, _, sites = found[addr]
            o = addr - 0x4000
            if len(data) <= size:
                seg[o:o + size] = data + bytes(size - len(data))
                continue
            fits = [r for r in room if r[1] >= len(data)]
            assert fits, "slot %02X: no room for the strings (%d bytes short of one run)" % (s, len(data))
            r = min(fits, key=lambda r: r[1])
            seg[r[0] - 0x4000:r[0] - 0x4000 + len(data)] = data
            for site in sites:
                assert seg[site] | seg[site + 1] << 8 == addr
                seg[site:site + 2] = bytes([r[0] & 255, r[0] >> 8])
            r[0] += len(data)
            r[1] -= len(data)
        print("demo %02X: %d strings, %d bytes free" % (s, len(new), sum(r[1] for r in room)))
        iso[base(s):base(s) + 0xC000] = seg


# ---- slot 29: ending narration and staff roll -------------------------------------------------------------
# One block of CR LF lines at $5C88 (pointer: BIT $5C88 at $54FE), ended by 1A. A line "/*" ends a page;
# 09 = tab, 07 = half line down, 01-06 = the program's own 16x16 glyphs, 20-5F = its 8x16 capitals.
END_SLOT, END_TEXT, END_PTR = 0x29, 0x5C88, 0x54FF
CODE = re.compile(r"\{([0-9A-F]{2})\}")


def ending_block(seg):
    o = END_TEXT - 0x4000
    return bytes(seg[o:seg.index(0x1A, o) + 1])


def ending_text(seg):
    """the block as text: one line per line, codes as {hh}"""
    lines = ending_block(seg)[:-1].split(b"\r\n")
    return "\n".join(re.sub(r"[\x01-\x1f]", lambda m: "{%02X}" % ord(m.group()), ln.decode("cp932"))
                     for ln in lines) + "\n"


END_WIDTH = 132     # pixels from the text origin to the screen edge on the pages with a picture (the first
                    # page has none: 240). A tab is 16 px, a letter 6, a Japanese character 12.


def ending_line(ln, page):
    """one line of text/en/ending.txt -> bytes: runs of letters in pairs (padded with a space), codes as is"""
    import font
    if ln == "/*":
        return b"/*"
    out, x = bytearray(), 0
    for it in re.findall(r"\{[0-9A-F]{2}\}|[\x20-\x7a’…]+|[^\x00-\x7f’…]+", ln):
        if it[0] == "{":
            out.append(int(it[1:3], 16))
            x += 16 if it == "{09}" else 0
        elif ord(it[0]) >= 0x80 and it[0] not in "’…":
            out += it.encode("cp932")
            x += 12 * len(it)
        else:
            it += " " * (len(it) % 2)
            out += bytes(font.CODES[c] for c in it)
            x += 6 * len(it)
    assert x <= (END_WIDTH if page else 240), "staff roll line too wide (%d px): %s" % (x, ln)
    return bytes(out)


def insert_ending(iso, text):
    """text = text/en/ending.txt, in the format of ending_text. Letters go through the half-width font (the
    program's own 8 px capitals are too wide for names): hooks at $72CA (reader) and $74A1 (EX_GETFNT)."""
    seg = bytearray(iso[base(END_SLOT):base(END_SLOT) + 0xC000])
    old = ending_block(seg)
    lines, page = [], 0
    for ln in text[:-1].split("\n"):       # the file ends with one newline; the block's last line is empty
        lines.append(ending_line(ln, page))
        page += ln == "/*"
    assert len(lines) == old.count(b"\r\n") + 1, "the staff roll must keep its %d lines" % (old.count(b"\r\n") + 1)
    new = b"\r\n".join(lines) + b"\x1a"
    a, n = max(((m.start(), m.end() - m.start()) for m in re.finditer(rb"\xff{64,}", bytes(seg[:0x6000]))),
               key=lambda r: r[1])
    code, sym = engine(0x4000 + a, ending=True)
    assert seg[0x72CA - 0x4000:0x72CD - 0x4000] == bytes.fromhex("207b75")
    assert seg[0x749D - 0x4000:0x74A5 - 0x4000] == GETFNT
    seg[a:a + len(code)] = code
    seg[0x72CB - 0x4000:0x72CD - 0x4000] = sym["pair"].to_bytes(2, "little")
    seg[0x74A2 - 0x4000:0x74A4 - 0x4000] = sym["glyph"].to_bytes(2, "little")
    o = END_TEXT - 0x4000
    if len(new) > len(old):  # move it after the code and repoint
        assert len(code) + len(new) <= n and seg[END_PTR - 0x4000] | seg[END_PTR - 0x3FFF] << 8 == END_TEXT
        o = a + len(code)
        seg[END_PTR - 0x4000:END_PTR - 0x3FFE] = (0x4000 + o).to_bytes(2, "little")
    seg[o:o + len(new)] = new
    print("ending: %d -> %d bytes" % (len(old), len(new)))
    iso[base(END_SLOT):base(END_SLOT) + 0xC000] = seg


# ---- slot 14: System Card and backup RAM warnings ---------------------------------------------------------
# Four messages of 2 lines x 15 full-width characters (60 bytes each, FF FF after the 1st, 3rd and 4th).
# Kept full-width: this screen asks the System Card for every glyph and has no code of its own to spare.
SYS_SLOT = 0x14
SYS = {     # slot offset: (first two characters of the original, English lines)
    0x12C3: ("　　", ("System Card 3.0", "or later needed")),
    0x1301: ("　シ", ("Wrong System", "Card version")),
    0x133D: ("　バ", ("Backup RAM is", "full...")),
    0x137B: ("　バ", ("Backup RAM not", "initialized")),
}
WIDE = {c: c + 0xFEE0 for c in range(0x21, 0x7F)} | {0x20: 0x3000}


def insert_system(iso):
    for off, (head, lines) in SYS.items():
        o = base(SYS_SLOT) + off
        assert iso[o:o + 4].decode("cp932") == head, "slot 14 message at %X is not where it was" % off
        new = "".join(ln.ljust(15) for ln in lines).translate(WIDE).encode("cp932")
        assert len(new) == 60 and all(len(ln) <= 15 for ln in lines)
        iso[o:o + 60] = new


def main():
    iso = (ROOT / "work/t02.iso").read_bytes()
    (ROOT / "text/jp/ending.txt").write_text(ending_text(iso[base(END_SLOT):base(END_SLOT) + 0xC000]), encoding="utf-8")
    rows = []
    for s in SLOTS:
        seg = iso[base(s):base(s) + 128 * 2048]
        f = strings(seg)
        size = sum(v[0] for v in f.values())
        print("slot %02X: %d strings, %d bytes, getfnt at %s" % (
            s, len(f), size, "$%04X" % (0x4000 + seg.find(GETFNT)) if GETFNT in seg else "?"))
        for a in sorted(f):
            rows.append("d%02X%04X\t%s" % (s, a, f[a][1]))
    out = ROOT / "text/jp/demo.tsv"
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(len(rows), "strings ->", out)


if __name__ == "__main__":
    main()
