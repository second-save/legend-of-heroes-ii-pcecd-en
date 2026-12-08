"""dictionary.py: the word dictionary of the English build (engine side: tools/asm/halfwidth.s, `dict`).

In a stored module message F9/FA + n (n = 1-250) stands for a word (often with its leading space and its
comma or full stop). The words come from the English text itself, picked by bytes saved, each build.

    train(runs) -> [bytes]            runs = every run of letters of the module text (en.pieces)
    sub(words) -> function            for en.encode: rewrites a run with the codes
    table(words, base) -> bytes       what the engine reads at `words`: 2 x 256 pointers, then the words"""
import re
from collections import Counter

PAGES, PER = 2, 250
AREA = 0xF00                       # bytes at `words` in bank $6B
TABLE = PAGES * 512
TOKEN = re.compile(rb" ?[A-Za-z']{2,}[,.!?]?")


def train(runs):
    count = Counter()
    for r in runs:
        count.update(TOKEN.findall(r))
    # a word costs its letters + 1 once and saves len - 2 at every use
    gain = sorted(((n * (len(w) - 2) - len(w) - 1, w) for w, n in count.items()), reverse=True)
    words, room = [], AREA - TABLE
    for g, w in gain:
        if g <= 0 or len(words) == PAGES * PER:
            break
        if len(w) + 1 <= room:
            words.append(w)
            room -= len(w) + 1
    return words


def code(k):
    return bytes([0xF9 + k // PER, 1 + k % PER])


def sub(words):
    if not words:
        return None
    codes = {w: code(k) for k, w in enumerate(words)}
    pat = re.compile(b"|".join(re.escape(w) for w in sorted(words, key=len, reverse=True)))
    return lambda run: pat.sub(lambda m: codes[m.group()], run)


def expand(data, words):
    """Inverse of sub on a whole message (for tests): codes back to letters."""
    out, i = bytearray(), 0
    while i < len(data):
        if data[i] >= 0xF9 and i + 1 < len(data):
            out += words[(data[i] - 0xF9) * PER + data[i + 1] - 1]
            i += 2
        else:
            out.append(data[i])
            i += 1
    return bytes(out)


def table(words, base):
    ptr = bytearray(b"\x01" * TABLE)       # 01: not filler, so nothing else is placed here
    body = bytearray()
    for k, w in enumerate(words):
        e = (k // PER) * 512 + (1 + k % PER) * 2
        a = base + TABLE + len(body)
        ptr[e:e + 2] = a.to_bytes(2, "little")
        body += w + b"\x00"
    assert len(body) <= AREA - TABLE, len(body)
    return bytes(ptr + body + b"\x01" * (AREA - TABLE - len(body)))
