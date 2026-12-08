"""textcodec.py: the dialogue printer's byte format <-> readable text, roundtrip-exact.

Printer = bank $71 `$6709` (docs/re/README.md). Bytes:
  00            end of message (not part of a message here)
  01-1F         control codes, written {XX}, {XX:123} (decimal number, DIGITS) or {1F:hh} (raw byte, ARGS)
  20-7F, A0-DF  one-byte characters: Shift-JIS codes from the tables at $6A82 / $6A02 (bank $71). Hiragana in
                the tables print as katakana while katakana mode is on ({0E} on, {0F} off); shown that way here
  80-9F, E0-FF  Shift-JIS lead byte + trail byte
A double-byte character that the one-byte table also holds is written {=XXXX} so encoding gives the bytes back.

    python3 -X utf8 tools/textcodec.py            print the two character tables
"""
import sys
from pathlib import Path

ISO = Path(__file__).resolve().parents[1] / "work" / "t02.iso"
BANK71 = 0x41000 + 9 * 0x2000  # slot 01, bank $71 mapped at $6000
ARGS = {0x1F: 1}  # raw byte: message number of block 01 to insert here
# Stored messages are not what the printer reads: $7DDA (bank $6E) copies them to the buffer and rewrites the
# codes. A number is written in ASCII digits after the code and read greedily ($7E9C); 1D/1E take one digit.
DIGITS = {0x02: 99, 0x03: 99, 0x10: 99, 0x11: 99, 0x15: 99, 0x1C: 99, 0x1D: 1, 0x1E: 1}
NAMES = {0x0D: "{n}"}  # newline


def tag_bytes(body):
    """Bytes of a tag's inside: 'n', '=XXXX', '$XX', '!hex', 'XX', 'XX:digits' or '1F:hex'."""
    if body == "n":
        return b"\x0d"
    if body[0] in "=$!":
        return bytes.fromhex(body[1:])
    code, _, arg = body.partition(":")
    c = int(code, 16)
    return bytes([c]) + (arg.encode("ascii") if c in DIGITS else bytes.fromhex(arg))


def load_tables(iso=None):
    d = iso if iso is not None else ISO.read_bytes()
    tab = {}
    for first, addr, count in ((0xA0, 0x6A02, 0x40), (0x20, 0x6A82, 0x60)):
        o = BANK71 + addr - 0x6000
        for i in range(count):
            tab[first + i] = d[o + 2 * i:o + 2 * i + 2].decode("cp932")
    return tab


def _kata(ch, on):
    return chr(ord(ch) + 0x60) if on and "ぁ" <= ch <= "ん" else ch


def _rev(tab):
    return {v: k for k, v in sorted(tab.items(), reverse=True) if k != 0x60}  # lowest code wins for duplicates


def decode(b, tab):
    out, i, kata = [], 0, False
    one = set(tab.values())
    rev = _rev(tab)
    while i < len(b):
        c = b[i]
        if c < 0x20:
            n = ARGS.get(c, 0)
            if c == 0x0E:
                kata = True
            elif c == 0x0F:
                kata = False
            args = b[i + 1:i + 1 + n]
            if c in DIGITS:
                j = i + 1
                while j < len(b) and j - i <= DIGITS[c] and 0x30 <= b[j] <= 0x39:
                    j += 1
                out.append("{%02X:%s}" % (c, b[i + 1:j].decode()) if j > i + 1 else "{%02X}" % c)
                i = j
                continue
            if len(args) < n:
                out.append("{!%s}" % b[i:].hex())  # truncated: keep the raw bytes
                break
            out.append(NAMES.get(c) or ("{%02X}" % c if not n else "{%02X:%s}" % (c, ",".join("%02X" % a for a in args))))
            i += 1 + n
        elif c == 0x60:
            out.append(" ")  # $688C: cursor one cell right; the table's entry for 60 is never printed
            i += 1
        elif c < 0x80 or 0xA0 <= c < 0xE0:
            # a code that shares its character with a lower code is written {$XX}
            out.append(_kata(tab[c], kata) if rev[tab[c]] == c else "{$%02X}" % c)
            i += 1
        else:
            pair = b[i:i + 2]
            try:
                ch = pair.decode("cp932")
                ok = len(pair) == 2 and len(ch) == 1 and ch.encode("cp932") == pair and ch not in "{}"
            except UnicodeDecodeError:
                ok = False
            if not ok or ch in one or ch == " ":
                out.append("{=%s}" % pair.hex().upper())
            elif "ァ" <= ch <= "ン" and chr(ord(ch) - 0x60) in one:
                out.append("{=%s}" % pair.hex().upper())  # double-byte katakana whose hiragana is one-byte
            else:
                out.append(ch)
            i += 2
    return "".join(out)


def encode(s, tab):
    rev = _rev(tab)
    out, i = bytearray(), 0
    while i < len(s):
        ch = s[i]
        if ch == "{":
            j = s.index("}", i)
            body = s[i + 1:j]
            i = j + 1
            out += tag_bytes(body)
            continue
        i += 1
        h = chr(ord(ch) - 0x60) if "ァ" <= ch <= "ン" else ch
        if ch == " ":
            out.append(0x60)
        elif ch in rev:
            out.append(rev[ch])
        elif h in rev:
            out.append(rev[h])
        else:
            out += ch.encode("cp932")
    return bytes(out)


if __name__ == "__main__":
    t = load_tables()
    for lo in (0x20, 0x40, 0x60, 0xA0, 0xC0):
        print("%02X: %s" % (lo, " ".join(t[c] for c in range(lo, lo + 0x20))))
