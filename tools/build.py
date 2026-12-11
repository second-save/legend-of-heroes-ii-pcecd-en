"""build.py [--marker SLOT..|all]: original data track -> build/ (patched Track 02 + .cue; other tracks symlinked).

Steps: check the dump, patch the engine (tools/patch_engine.py), rewrite module text from text/en/*.tsv
(id <tab> English; untranslated messages stay Japanese; needs text/jp/ from tools/extract.py), copy slots 00-5F onto
their second copy at +0x9000 sectors, write the track (EDC/ECC resealed for changed sectors).
--marker: instead of the translation, every dialogue message of the given slots (hex) becomes
"bb.nnn The quick brown fox..." with its leading and trailing control codes kept: the marker build."""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import demos
import dictionary
import disc
import en
import extract
import inline
import mainstrings
import modules
import patch_engine
import textcodec

FILLER = os.environ.get("FILLER") or (
    "The quick brown fox jumps over the lazy dog. 0123456789 Pack my box with five dozen liquor jugs!")
DEMO = {}       # id -> English of the chapter demos, filled by english()
LEAD = re.compile(r"^(?:\{[^}]*\})*")
TAIL = re.compile(r"(?:\{[^}]*\})*$")


def marker_messages(iso, slot, tab, filler=FILLER):
    new = {}
    for idx, p, e, msgs in modules.blocks(iso, slot)[:-1]:
        texts = [textcodec.decode(m, tab) for m in msgs]
        if not extract.is_text(texts, sum(len(m) for m in msgs)):
            continue
        for i, t in enumerate(texts):
            lead, tail = LEAD.match(t).group(), TAIL.search(t).group()
            if len(lead) >= len(t):
                continue  # control codes only
            body = en.wrap(("%02X.%03d %s" % (idx, i, filler)).strip())
            new[(idx, i)] = en.encode(lead + body + tail)
    return new


def english():
    """({slot: {(block, index): bytes}}, main program strings, dictionary words) from text/en/*.tsv
    (id <tab> English) through text/jp/where.tsv. Module messages use the word dictionary; the main
    program's own strings do not go through the routine that expands it."""
    wrapped = {}
    for f in sorted((ROOT / "text" / "en").glob("*.tsv")):
        for line in f.read_text(encoding="utf-8").splitlines():
            mid, _, text = line.partition("\t")
            if text and mid[0] == "d":      # chapter demos: own printer and line width (tools/demos.py)
                DEMO[mid] = text
            elif text:
                wrapped[mid] = en.wrap(text) if mid[0] == "m" else en.fit(text)
    words = dictionary.train(b for mid, t in wrapped.items() if mid[0] == "m"
                             for code, b in en.pieces(t) if not code)
    sub = dictionary.sub(words)
    en_text = {mid: en.encode(t, sub if mid[0] == "m" else None) for mid, t in wrapped.items()}
    out = {}
    for line in (ROOT / "text" / "jp" / "where.tsv").read_text().splitlines():
        slot, block, index, mid = line.split("\t")
        if mid in en_text and int(slot, 16) in modules.GAME_SLOTS:
            out.setdefault(int(slot, 16), {})[(int(block, 16), int(index, 16))] = en_text[mid]
    # sA000.. = main program lists (text/jp/main.tsv); i6A630C.. = inline strings (text/jp/inline.tsv)
    return out, {k: v for k, v in en_text.items() if k[0] in "si"}, words


def main_strings(iso, new):
    free = next((addr + len(data), 0x8000) for bank, addr, data, orig in patch_engine.chunks()
                if bank == 0x71 and orig is None)
    moved = mainstrings.insert(iso, new, free)
    print("main program strings: %d changed, lists at %s" % (len(new), " ".join("%04X" % a for a in moved.values())))


def build(marker=()):
    check_rom.check()
    orig = modules.ISO.read_bytes()
    iso = bytearray(orig)
    tab = textcodec.load_tables(orig)
    by_slot, main, words = ({}, {}, []) if marker else english()
    patch_engine.apply(iso, words)
    print("dictionary: %d words, %d bytes" % (len(words), sum(len(w) + 1 for w in words)))
    if marker:
        main_strings(iso, {i: en.encode(i[1:]) for i, m in mainstrings.ids(orig) if m})
        # inline strings: codes kept, each run of text becomes the string's address (as many letters as fit)
        inline.insert(iso, {
            sid: b"".join(sid[3:].encode()[:2 * len(textcodec.decode(b, tab))] if t else b
                          for t, b in inline.parts(orig, inline._off(bank, addr)))
            for sid, (bank, addr, _) in inline.strings(orig).items()})
    else:
        main_strings(iso, {k: v for k, v in main.items() if k[0] == "s"})
        inline.insert(iso, {k: v for k, v in main.items() if k[0] == "i"})
        if not os.environ.get("JPDEMO"):    # debug: JPDEMO=1 leaves the demos Japanese, to compare timing
            demos.insert(iso, DEMO)
            demos.insert_system(iso)
            ending = ROOT / "text" / "en" / "ending.txt"
            if ending.is_file():
                demos.insert_ending(iso, ending.read_text(encoding="utf-8"))
            demos.insert_opening(iso, (ROOT / "text" / "en" / "opening.txt").read_text(encoding="utf-8"))
            demos.insert_ending_voice(iso, (ROOT / "text" / "en" / "ending_voice.txt").read_text(encoding="utf-8"))
        for slot, new in sorted(by_slot.items()):
            old, size, room = modules.rebuild(iso, slot, new)
            print("slot %02X text: %d -> %d bytes (room %d), %d messages" % (slot, old, size, room, len(new)))
    for slot in marker:
        for filler in (FILLER, FILLER[:19], ""):     # a module with little room gets shorter markers
            try:
                old, size, room = modules.rebuild(iso, slot, marker_messages(orig, slot, tab, filler))
            except AssertionError as e:
                if not filler:
                    print("NO ROOM:", e)
                continue
            print("slot %02X text: %d -> %d bytes (room %d, filler %d)" % (slot, old, size, room, len(filler)))
            break
    # nothing outside the main program, this game's modules, the demos and the warning screen may change
    allowed = {0x01, demos.SYS_SLOT, demos.END_SLOT, *demos.SLOTS, *modules.GAME_SLOTS}
    touched = {s for s in range(0x120) if iso[modules.slot_base(s):modules.slot_base(s + 1)]
               != orig[modules.slot_base(s):modules.slot_base(s + 1)]}
    assert marker or touched <= allowed, "build changed slots %s" % sorted("%02X" % s for s in touched - allowed)
    assert iso[:modules.slot_base(0)] == orig[:modules.slot_base(0)]
    out = ROOT / "build"
    swap = os.environ.get("OPENING")
    if swap:  # debug: OPENING=3B plays that chapter demo (3 slots) where a new game plays the opening (slot 2C)
        a, b = modules.slot_base(int(swap, 16)), modules.slot_base(0x2C)
        iso[b:b + 3 * modules.SLOT] = iso[a:a + 3 * modules.SLOT]
        out = ROOT / "work" / "build-demo"
    for slot in range(0x60):  # second copy
        a = modules.slot_base(slot)
        b = a + patch_engine.MIRROR
        iso[b:b + modules.SLOT] = iso[a:a + modules.SLOT]
    cue, changed = disc.build(bytes(iso), out, orig)
    print("built %s (%d sectors changed)" % (cue, changed))
    return cue


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:2] == ["--marker", "all"]:
        d = modules.ISO.read_bytes()
        args[1:] = ["%02X" % s for s in range(0x80) if modules.blocks(d, s)]
    build([int(a, 16) for a in args[1:]] if args[:1] == ["--marker"] else ())
