"""en.py: English message text -> the bytes the patched printer reads.

Text form = tools/textcodec.py's: control codes as {XX} / {XX:123}, {n} = newline; everything else is a
character of tools/font.py (one byte each; the printer draws two per 12 px cell and pads an odd run itself).

    encode(s) -> bytes (no 00)
    wrap(s, width=COLS) -> s with {n} inserted at word boundaries (existing {n} kept; tags have no width)"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import font
import textcodec

COLS = 28   # 14 cells of 12 px in the dialogue window (measured: docs/re/README.md "English printer")
TAG = re.compile(r"\{[^}]*\}")


def encode(s):
    out, i = bytearray(), 0
    while i < len(s):
        if s[i] == "{":
            j = s.index("}", i)
            b = textcodec.tag_bytes(s[i + 1:j])
            out += b
            i = j + 1
            # the game reads a code's number greedily: {0F} (kana mode off, no effect here) fences off a digit
            if s[i:i + 1].isdigit() and len(b) - 1 < textcodec.DIGITS.get(b[0], 0):
                out.append(0x0F)
            continue
        if s[i] not in font.CODES:
            raise ValueError("no glyph for %r in %r" % (s[i], s))
        out.append(font.CODES[s[i]])
        i += 1
    return bytes(out)


def wrap(s, width=COLS):
    lines = []
    for para in s.split("{n}"):
        cur, n = "", 0
        for word in re.findall(r"(?:\{[^}]*\}|[^ {])+| +", para):
            w = len(TAG.sub("", word))
            if word.isspace():
                if cur and n + w <= width:
                    cur, n = cur + word, n + w
                continue
            if n + w > width and cur.strip():
                lines.append(cur.rstrip())
                cur, n = "", 0
            cur, n = cur + word, n + w
        lines.append(cur.rstrip())
    return "{n}".join(lines)
