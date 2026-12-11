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


def engine(org, ending=False, src="demo.s", end="glyph_end", defs={}):
    """(the glyph routine + font assembled at org, symbols) from tools/asm/demo.s; ending adds `pair`"""
    import os
    import subprocess
    import tempfile
    import font
    with tempfile.TemporaryDirectory() as t:
        obj, link, out = (os.path.join(t, n) for n in ("a.o", "a.link", "a.bin"))
        subprocess.run(["wla-huc6280", "-D", "ORG=%d" % org] + (["-D", "ENDING=1"] if ending else [])
                       + [a for k, v in defs.items() for a in ("-D", "%s=%d" % (k, v))]
                       + ["-o", obj, src], cwd=HERE / "asm", check=True)
        Path(link).write_text(f"[objects]\n{obj}\n")
        subprocess.run(["wlalink", "-S", "-r", link, out], check=True, capture_output=True)
        binary = bytearray(Path(out).read_bytes())
        sym = {p[1]: int(p[0].split(":")[1], 16) for p in
               (line.split() for line in Path(out[:-4] + ".sym").read_text().splitlines())
               if len(p) == 2 and ":" in p[0]}
    if "font" in sym:
        f = sym["font"] - 0x4000
        binary[f:f + 96 * 16] = font.table()
    return bytes(binary[org - 0x4000:sym[end] - 0x4000]), sym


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


# ---- slot 20: subtitles of the voiced opening (tools/asm/opening.s) ---------------------------------------
OP_SLOT, OP_PLAY, OP_FRAME = 0x20, 0x5518, 0x401C
FPS = 59.826        # PC Engine frames per second
def opening_line(text):
    """-> x of the first letter, first sprite cell, cells, ASCII, 0 (one centred line of 6 px letters)"""
    assert len(text) <= 40 and all(0x20 <= ord(c) < 0x7F for c in text), text
    x = (256 - 6 * len(text)) // 2
    c0, c1 = (x - 1) // 16, (x + 6 * len(text)) // 16     # the outline takes a pixel on each side
    return bytes([x, c0, c1 - c0 + 1]) + text.encode() + b"\0"


def timed(text):
    """lines "start s <tab> end s <tab> ... <tab> English" -> [(frame since CD_PLAY, columns after the times, or
    None = hide)]: shown from 0.1 s before the voice to 0.6 s after it or the next line"""
    rows = [ln.split("\t") for ln in text.splitlines() if ln and ln[0] != "#"]
    ev = []
    for k, (start, stop, *rest) in enumerate(rows):
        on, off = round((float(start) - 0.1) * FPS), round((float(stop) + 0.6) * FPS)
        nxt = round((float(rows[k + 1][0]) - 0.1) * FPS) if k + 1 < len(rows) else 1 << 16
        assert not ev or on > ev[-1][0], rest
        ev.append((on, rest))
        if off < nxt:
            ev.append((off, None))
    return ev


def opening_events(text):
    """text/en/opening.txt (start s, end s, English) -> [(frame since CD_PLAY, line or None = hide)]"""
    return [(f, r and r[-1]) for f, r in timed(text)]


def insert_opening(iso, text):
    seg = bytearray(iso[base(OP_SLOT):base(OP_SLOT) + 0xC000])
    assert seg[OP_PLAY - 0x4000:OP_PLAY - 0x3FFD] == bytes.fromhex("2012e0")
    assert seg[OP_FRAME - 0x4000:OP_FRAME - 0x3FFD] == bytes.fromhex("203740")
    a, n = max(((m.start(), m.end() - m.start()) for m in re.finditer(rb"\xff{64,}", bytes(seg[:0x6000]))),
               key=lambda r: r[1])
    code, sym = engine(0x4000 + a, src="opening.s", end="strings")
    code = bytearray(code)      # the font is in (engine fills `font`)
    ev = opening_events(text)
    assert len(ev) < 128
    at = sym["strings"]
    for k, (frame, line) in enumerate(ev):
        ptr = 0
        if line:
            s = opening_line(line)
            code += s
            ptr, at = at, at + len(s)
        for name, val in (("evlo", frame & 255), ("evhi", frame >> 8), ("txlo", ptr & 255), ("txhi", ptr >> 8)):
            code[sym[name] - 0x4000 - a + k] = val
    assert len(code) <= n, "opening subtitles: %d bytes, room %d" % (len(code), n)
    seg[a:a + len(code)] = code
    seg[OP_PLAY - 0x3FFF:OP_PLAY - 0x3FFD] = sym["play"].to_bytes(2, "little")
    seg[OP_FRAME - 0x3FFF:OP_FRAME - 0x3FFD] = sym["frame"].to_bytes(2, "little")
    print("opening: %d lines, %d of %d bytes" % (sum(1 for e in ev if e[1]), len(code), n))
    iso[base(OP_SLOT):base(OP_SLOT) + 0xC000] = seg


# ---- slot 26: subtitles of the voiced start of the ending (tools/asm/ending.s) ------------------------------
# The scene fills RAM and VRAM: lines are pre-rendered here, stored in the unused tail of slot 20 and copied to
# ADPCM RAM before the track plays; each line's sprite cells go to VRAM blocks measured idle while it shows.
END_VOICE, EV_PLAY, EV_CODE, EV_DATA = 0x26, 0x5589, 0x9C8A, 0x9E98   # FF runs of the image: 374 and 344 bytes
EV_LBA = 2 + 0x20 * 128 + 80        # slot 20 reads only its first 53 sectors
EV_P0 = 1779                        # frame CD_PLAY returned in the measurement (tools/asm/ending_vram.txt)
EV_MARGIN = 60                      # frames a block must stay idle before and after its line
COLOURS = {"A": 0x1FF, "F": 0x1ED, "S": 0x1AF, "Y": 0x17F, "L": 0x1FC}   # 9-bit GRB per speaker


def render(text):
    """one line -> (first column, [cell: planes 0-1, 64 bytes as VRAM words low byte first]), like opening.s draws
    it: letters on rows 2-13, colour 1; colour 2 = the 8 pixels around them"""
    import font
    glyphs = font.table()
    x, c0, n = opening_line(text)[:3]
    ink = [0] * 18                  # rows -1..16, bit 255 = pixel 0
    for i, ch in enumerate(text):
        g = glyphs[(ord(ch) - 0x20) * 16:]
        for r in range(12):
            ink[r + 3] |= g[r] << (248 - x - 6 * i)
    full = (1 << 256) - 1
    halo = [(v | v << 1 | v >> 1) & full for v in ink]
    edge = [(halo[r - 1] | halo[r] | halo[r + 1]) & ~ink[r] & full for r in range(1, 17)]
    ink = ink[1:17]
    cells = []
    for c in range(c0, c0 + n):
        words = [(row >> (240 - 16 * c)) & 0xFFFF for row in ink + edge]
        cells.append(b"".join(w.to_bytes(2, "little") for w in words))
    return c0, cells


def ending_plan(text):
    """-> [(frame, speaker, line or None, [VRAM block of each cell])]: the 4 tiles of a block must be neither
    written nor shown from EV_MARGIN frames before the line to EV_MARGIN after it, and their next use must be
    a write (the scene shows some tiles long after loading them)"""
    runs = {}                       # tile -> [(first, last, kind)]
    for ln in (HERE / "asm" / "ending_vram.txt").read_text().splitlines():
        t, _, rest = ln.partition(" W ")
        w, _, s = rest.partition("S")
        runs[int(t)] = sorted([(*map(int, x.split("-")), "W") for x in w.split()]
                              + [(*map(int, x.split("-")), "S") for x in s.split()])
    ev = timed(text)
    plan = []
    for k, (frame, row) in enumerate(ev):
        if not row:
            plan.append((frame, None, None, []))
            continue
        who, line = row
        a = EV_P0 + frame
        z = EV_P0 + (ev[k + 1][0] if k + 1 < len(ev) else frame + 600)
        def idle(b):        # frames free around [a, z], -1 if unusable (BAT = blocks 0-63, SAT = 508-511)
            if b < 64 or b >= 508:
                return -1
            gap = 1 << 16
            for t in range(4 * b, 4 * b + 4):
                r = runs[t]
                if any(x[1] >= a and x[0] <= z for x in r):
                    return -1
                later = [x for x in r if x[0] > z]
                if later and later[0][2] != "W":
                    return -1
                gap = min(gap, min((a - x[1] for x in r if x[1] < a), default=a),
                          later[0][0] - z if later else 1 << 16)
            return gap
        n = opening_line(line)[2]
        best = sorted(range(512), key=idle, reverse=True)[:n]
        assert idle(best[-1]) >= EV_MARGIN, "ending line %r: not enough idle VRAM" % line
        plan.append((frame, who, line, sorted(best)))
    return plan


def insert_ending_voice(iso, text):
    seg = bytearray(iso[base(END_VOICE):base(END_VOICE) + 0xC000])
    assert seg[EV_PLAY - 0x4000:EV_PLAY - 0x3FFD] == bytes.fromhex("2012e0")
    assert seg[OP_FRAME - 0x4000:OP_FRAME - 0x3FFD] == bytes.fromhex("203740")
    assert seg[EV_CODE - 0x4000:0x9E00 - 0x4000] == b"\xff" * (0x9E00 - EV_CODE)
    assert seg[EV_DATA - 0x4000:0x9FF0 - 0x4000] == b"\xff" * (0x9FF0 - EV_DATA)
    plan = ending_plan(text)
    plan.append((0xFFFF, None, None, []))
    head = sum(7 + 5 * len(p[3]) for p in plan) + 5 * 16   # the last fetch reads a whole record's room
    blob, cells = bytearray(), b""
    for frame, who, line, blocks in plan:
        col, data = render(line) if line else (0, [])
        a, colour = 0x6000 + head + len(cells), COLOURS.get(who, 0)
        blob += bytes([frame & 255, frame >> 8, len(data), colour & 255, colour >> 8, a & 255, a >> 8])
        for k, b in enumerate(blocks):
            blob += bytes([b * 64 & 255, b * 64 >> 8, b * 2 & 255, b * 2 >> 8, col + k])
        cells += b"".join(data)
    blob += bytes(head - len(blob)) + cells
    sectors = -(-len(blob) // 2048)
    assert 0x6000 + len(blob) <= 0x10000, "ending subtitles: %d bytes, ADPCM room 40960" % len(blob)
    o = EV_LBA * 2048
    assert not iso[o:o + sectors * 2048].strip(b"\0"), "slot 20 tail is not blank"
    iso[o:o + len(blob)] = blob
    code, sym = engine(EV_CODE, src="ending.s", end="data_end",
                       defs={"DATA": EV_DATA, "LBA": EV_LBA, "SECTORS": sectors})
    assert sym["code_end"] <= 0x9E00 and sym["data_end"] <= 0x9FF0, (hex(sym["code_end"]), hex(sym["data_end"]))
    seg[EV_CODE - 0x4000:sym["code_end"] - 0x4000] = code[:sym["code_end"] - EV_CODE]
    seg[EV_DATA - 0x4000:sym["data_end"] - 0x4000] = code[EV_DATA - EV_CODE:]
    seg[EV_PLAY - 0x3FFF:EV_PLAY - 0x3FFD] = sym["play"].to_bytes(2, "little")
    seg[OP_FRAME - 0x3FFF:OP_FRAME - 0x3FFD] = sym["frame"].to_bytes(2, "little")
    print("ending voice: %d lines, %d sectors, code %d + %d bytes" % (
        sum(1 for p in plan if p[2]), sectors, sym["code_end"] - EV_CODE, sym["data_end"] - EV_DATA))
    iso[base(END_VOICE):base(END_VOICE) + 0xC000] = seg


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
