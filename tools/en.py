"""en.py: English message text -> the bytes the patched printer reads.

Text form = tools/textcodec.py's: control codes as {XX} / {XX:123}, {n} = newline; everything else is a
character of tools/font.py (one byte each; the printer draws two per 12 px cell and pads an odd run itself).

    pieces(s) -> [(is_code, bytes)]   control codes and runs of letters
    encode(s, sub=None) -> bytes (no 00); sub rewrites each run of letters (tools/dictionary.py)
    wrap(s, width=COLS) -> s with {n} inserted at word boundaries (existing {n} kept; tags have no width, except INSERT)"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import font
import textcodec

COLS = 28   # 14 cells of 12 px in the dialogue window (measured: docs/re/README.md "English printer")
TAG = re.compile(r"\{[^}]*\}")
# Letters a code can print at runtime, for wrapping: a fighter's name, a party member's name (list D), an item
# (list A, 16 letters), a number. Seen without it: "Explosive, then. Thank you v / ery much."
INSERT = {"1B": 12, "1C": 5, "1D": 16, "1E": 5}


def pieces(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == "{":
            j = s.index("}", i)
            b = textcodec.tag_bytes(s[i + 1:j])
            i = j + 1
            # the game reads a code's number greedily: {0F} (kana mode off, no effect here) fences off a digit
            if s[i:i + 1].isdigit() and len(b) - 1 < textcodec.DIGITS.get(b[0], 0):
                b += b"\x0f"
            out.append((True, b))
            continue
        if s[i] not in font.CODES:
            raise ValueError("no glyph for %r in %r" % (s[i], s))
        if not out or out[-1][0]:
            out.append((False, b""))
        out[-1] = (False, out[-1][1] + bytes([font.CODES[s[i]]]))
        i += 1
    # The printer pairs letters into cells and a code ends a pair: an odd run before a code leaves half a
    # cell empty. When the text goes on with a space after the code(s), the space joins the run before.
    for a in range(len(out)):
        if not out[a][0] and len(out[a][1]) % 2:
            b = a + 1
            while b < len(out) and out[b][0] and out[b][1][0] != 0x0D:
                b += 1
            if a + 1 < b < len(out) and not out[b][0] and out[b][1][:1] == b" ":
                out[a] = (False, out[a][1] + b" ")
                out[b] = (False, out[b][1][1:])
    return [p for p in out if p[1]]


def encode(s, sub=None):
    return b"".join(b if code or not sub else sub(b) for code, b in pieces(s))


def wrap(s, width=COLS):
    lines = []
    for para in s.split("{n}"):
        cur, n = "", 0
        for word in re.findall(r"(?:\{[^}]*\}|[^ {])+| +", para):
            w = len(TAG.sub("", word)) + sum(INSERT.get(t[:2], 0) for t in re.findall(r"\{(1[B-E])", word))
            if word.isspace():
                # spaces that open a paragraph are deliberate (" Book" after a spell name); those left over
                # from a wrap are not
                if (cur or not lines) and n + w <= width:
                    cur, n = cur + word, n + w
                continue
            if n + w > width and cur.strip():
                lines.append(cur.rstrip())
                cur, n = "", 0
            cur, n = cur + word, n + w
        lines.append(cur.rstrip())
    return "{n}".join(lines)
