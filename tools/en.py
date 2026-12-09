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
INSERT = {"1B": 15, "07": 15, "1C": 5, "1D": 16, "1E": 5}   # 1B, 07: the longest monster name is 15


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


# a line break: {n}, or a raw code run with a newline byte in it ({!0d0d}, {!120d}, {!0d01})
BREAK = re.compile(r"(\{n\}|\{!(?:[0-9a-f]{2})*0d(?:[0-9a-f]{2})*\})")


def fit(s, width=COLS):
    """A main-program string: left exactly as written (its spaces lay out a menu) unless a line is too long."""
    lines = re.split(BREAK, s)[::2]
    if re.search(r"\{!0[23]", s):       # it places its own cursor (codes 02, 03): a screen, not the dialogue window
        return s
    return s if all(len(TAG.sub("", line)) <= width for line in lines) else wrap(s, width, {})


def wrap(s, width=COLS, inserts=INSERT):
    """inserts={} for the main program's own strings: there {1B} is a number and the boxes are laid out by
    hand. A raw code that ends in a newline ({!0d0d}, {!120d}) starts a line like {n} does."""
    out, done = [], 0
    paras = re.split(BREAK, s)
    for k in range(0, len(paras), 2):
        lines, cur, n = [], "", 0
        for word in re.findall(r"(?:\{[^}]*\}|[^ {])+| +", paras[k]):
            w = len(TAG.sub("", word)) + sum(inserts.get(t[:2], 0) for t in re.findall(r"\{(1[B-E]|07)", word))
            if word.isspace():
                # spaces that open a paragraph are deliberate (" Book" after a spell name); those left over
                # from a wrap are not
                if (cur or not done + len(lines)) and n + w <= width:
                    cur, n = cur + word, n + w
                continue
            if n + w > width and cur.strip():
                lines.append(cur.rstrip())
                cur, n = "", 0
            cur, n = cur + word, n + w
        lines.append(cur.rstrip())
        # no one-word last line ("...Is that all / right?"): the word before it comes down too, when it fits
        head, _, tail = lines[-2].rpartition(" ") if len(lines) > 1 else ("", "", "")
        if head.strip() and lines[-1] and " " not in lines[-1] and not re.search(r"\{(1[B-E]|07)", tail + lines[-1]) \
                and len(TAG.sub("", tail + lines[-1])) < width:
            lines[-2:] = [head.rstrip(), tail + " " + lines[-1]]
        done += len(lines)
        out.append("{n}".join(lines) + "".join(paras[k + 1:k + 2]))
    return "".join(out)
