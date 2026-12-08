"""font.py: the half-width English font for the dialogue printer.

Source: tools/font/latin12.txt (hand-drawn for the Gulliver Boy project, CC0; docs/fonts.md) plus 5-pixel
redraws of M W m w below. Each character sits in a 6 x 12 half cell (5 px of ink + 1 px gap, narrow glyphs
centred); the printer puts two half cells in one of the game's 12 x 12 cells.

    table() -> 96 * 16 bytes: glyph for byte 20-7F, 12 row bytes (bits 7..2 = the 6 pixels) + 4 unused
    CODES: character -> byte (ASCII, plus the few extras)
    python3 tools/font.py  prints the sheet"""
import re
from pathlib import Path

SRC =Path(__file__).resolve().parent / "font" / "latin12.txt"
NARROW = {
    "M": {1: "#...#", 2: "##.##", 3: "#.#.#", 4: "#.#.#", 5: "#...#", 6: "#...#", 7: "#...#", 8: "#...#", 9: "#...#"},
    "W": {1: "#...#", 2: "#...#", 3: "#...#", 4: "#...#", 5: "#...#", 6: "#.#.#", 7: "#.#.#", 8: "##.##", 9: "#...#"},
    "m": {4: "##.#.", 5: "#.#.#", 6: "#.#.#", 7: "#.#.#", 8: "#.#.#", 9: "#.#.#"},
    "w": {4: "#...#", 5: "#...#", 6: "#.#.#", 7: "#.#.#", 8: "#.#.#", 9: ".#.#."},
}
# characters outside ASCII take ASCII codes English text does not need
EXTRA = {"…": "_", "é": "~", "×": "*", "“": "<", "”": ">", "‘": "`"}
CODES = {chr(c): c for c in range(0x20, 0x7F)}
CODES.update({k: ord(v) for k, v in EXTRA.items()})
CODES["’"] = ord("'")
del CODES["`"]  # byte 60 is the game's "one cell right" code, never a glyph


def load():
    """{char: {row: pattern}} from latin12.txt."""
    glyphs, cur = {}, None
    for line in SRC.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        head, _, rest = line.partition(" ")
        if rest.isdigit() and not re.match(r"\d+(-\d+)?:", line):
            name = {"<sp>": " ", "<pad>": None}.get(head, head)
            cur = glyphs.setdefault(name, {}) if name else {}
            continue
        rows, _, pat = line.partition(":")
        a, _, b = rows.partition("-")
        for r in range(int(a), int(b or a) + 1):
            cur[r] = pat
    glyphs.update(NARROW)
    return glyphs


def table():
    glyphs = load()
    out = bytearray(96 * 16)
    for ch, code in CODES.items():
        g = glyphs.get(ch)
        if code == ord("'") and ch != "'" or not g:
            continue
        width = max(len(p.rstrip(".")) for p in g.values())
        assert width <= 5, (ch, width)
        shift = (5 - width) // 2
        for r, pat in g.items():
            bits = int(pat.ljust(5, ".").replace("#", "1").replace(".", "0"), 2) << 3 >> shift
            out[(code - 0x20) * 16 + r] = bits & 0xFC
    return bytes(out)


if __name__ == "__main__":
    t = table()
    for base in range(0x20, 0x80, 16):
        for r in range(12):
            print(" ".join(format(t[(c - 0x20) * 16 + r] >> 2, "06b").replace("0", ".").replace("1", "#")
                           for c in range(base, base + 16)))
        print()
