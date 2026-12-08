"""pc98.py: bring Alammo's PC-98 English (ref/pc98-script, used with his permission, 2026-12-08) into the
PC Engine script, aligned by the Japanese.

A PC-98 row is one speech bubble with its speaker apart. A PC Engine message is several speaker turns in a
row, each cut into pages, with labels and page waits as codes, and its pages are smaller than a PC-98 bubble.
So the unit is the turn: `turns` cuts a message at its speaker labels, `key` reduces text to kana, kanji and
letters, and a turn matches the run of consecutive PC-98 rows whose joined keys are closest (RATIO or more).

python3 -X utf8 tools/pc98.py          counts, work/pc98_match.tsv (message, turn, PC-98 ids or -, score)
python3 -X utf8 tools/pc98.py apply    rewrite text/en/slot*.tsv: a matched turn takes the PC-98 English and
                                       keeps the codes around it; anything else keeps the line that was there
python3 -X utf8 tools/pc98.py names    one spelling per name (NAMES) in text/en and glossary.md"""
import difflib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "ref" / "pc98-script" / "LoH2-PC98-JP-EN" / "script.json"
RATIO = 0.9
KEEP = {"m00174"}       # an ending glued at runtime that the lower-case test does not see (pair of m00173)
# Not dialogue: battle and system fragments glued to a name the PC-98 way, name lists, the PC-98 launcher.
# Their English was cut to PC-98 field sizes and does not join the way this engine joins pieces.
SKIP_FILES = {"PROG", "MON", "NAMES", "UTY", "ENDING"}
CUT = re.compile(r"(\{13\}|\{12\})")
LABEL = re.compile(r"^(?:\{n\})*(?:(?:\{16\}.*?\{14\}|\{1C:[0-9A-F]\}|\{18\})(?:\{n\})*(?:\{0F\})?)?", re.S)
SPEAKER = re.compile(r"\{16\}|\{1C:|\{18\}")
# codes a turn's text may hold and still be replaced: line break, colours, number font, raw glyphs, spaces
PLAIN = re.compile(r"\{(?:n|0E|0F|06|04|=[0-9A-F]{4}|\$A0)\}")
EDGE = re.compile(r"^((?:\{[^}]*\})*)(.*?)((?:\{[^}]*\})*)$", re.S)
INSERT = re.compile(r"(X\d) = ([^,]+)")
JAPANESE = re.compile(r"[぀-ヿ一-鿿]")


def rows():
    """The export's rows. A highlighted word is an insert there ({X1}, its value in the notes): `jp` gets the
    value back, and `en` gets its English when a name row gives one (else the row keeps {X1} and is not used)."""
    rs = json.loads(SCRIPT.read_text(encoding="utf-8"))
    names = {"アトラス": "Atlas"}
    for r in rs:
        if "{X" not in r["jp"] and "\n" not in r["jp"] and len(r["jp"]) <= 12:
            names.setdefault(r["jp"], r["en"])
    for r in rs:
        for tag, value in INSERT.findall(r["notes"]) if "{X" in r["jp"] else ():
            value = value.strip()
            if JAPANESE.search(value):
                r["jp"] = r["jp"].replace("{%s}" % tag, value)
                if value in names:
                    r["en"] = r["en"].replace("{%s}" % tag, names[value])
    return rs


def key(s):
    """Kana, kanji, letters and digits only, NFKC: punctuation, spaces, codes and line breaks differ per port."""
    s = re.sub(r"\{[^}]*\}", "", s)
    s = unicodedata.normalize("NFKC", s)
    return "".join(c for c in s if c.isalnum() or "぀" <= c <= "ヿ")


def turns(text):
    """[[lead, body, tail]]: lead = speaker label and codes before the words, body = the words of one speaker
    with the page cuts inside, tail = the cut code that ends the turn. "".join of all parts gives text back."""
    parts = CUT.split(text)
    out = []
    for i in range(0, len(parts), 2):
        piece, cut = parts[i], parts[i + 1] if i + 1 < len(parts) else ""
        lead = LABEL.match(piece).group()
        if out and not SPEAKER.search(lead):
            out[-1][1] += out[-1][2] + piece      # same speaker: another page of the turn
            out[-1][2] = cut
        else:
            out.append([lead, piece[len(lead):], cut])
    return out


class Index:
    def __init__(self, rs):
        self.rows = rs
        self.keys = ["" if r["file"] in SKIP_FILES else key(r["jp"]) for r in rs]
        self.grams = defaultdict(set)
        for n, k in enumerate(self.keys):
            for i in range(len(k) - 2):
                self.grams[k[i:i + 3]].add(n)
        self.whole = defaultdict(list)
        for n, k in enumerate(self.keys):
            self.whole[k].append(n)

    def run(self, k):
        """(first row, last row, score) of the run of rows closest to key k, or None."""
        if k and k in self.whole:
            n = self.whole[k][0]
            return n, n, 1.0
        if len(k) < 4:
            return None
        votes = defaultdict(int)
        for i in range(len(k) - 2):
            for n in self.grams.get(k[i:i + 3], ()):
                votes[n] += 1
        starts = set()
        for n, _ in sorted(votes.items(), key=lambda x: -x[1])[:6]:
            starts.update(range(max(0, n - 3), n + 1))
        best = None
        for a in starts:
            joined = ""
            for b in range(a, min(a + 12, len(self.rows))):
                if self.rows[b]["file"] != self.rows[a]["file"] or not self.keys[b]:
                    break
                joined += self.keys[b]
                if len(joined) > len(k) * 1.3 + 4:
                    break
                if len(joined) < len(k) * 0.7:
                    continue
                r = difflib.SequenceMatcher(None, k, joined, autojunk=False).ratio()
                if not best or r > best[2]:
                    best = (a, b, r)
        return best if best and best[2] >= RATIO else None


def game_messages():
    """{id: Japanese} for the messages of this game's modules, in id order."""
    sys.path.insert(0, str(ROOT / "tools"))
    import modules
    used = set()
    for line in (ROOT / "text/jp/where.tsv").read_text().splitlines():
        slot, _, _, mid = line.split("\t")
        if int(slot, 16) in modules.GAME_SLOTS:
            used.add(mid)
    out = {}
    for line in (ROOT / "text/jp/messages.tsv").read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if p[0] in used:
            out[p[0]] = p[-1]
    return out


def english(rs):
    """The PC-98 English of a run of rows, one text per row, wait marks gone; None when an insert is left."""
    out = []
    for r in rs:
        t = re.sub(r"\{W\d\}", "", r["en"].replace("\n", " ").replace(" / ", " "))
        if "{" in t:
            return None
        out.append(re.sub(r"  +", " ", t).strip())
    return out


def working(code_run):
    """A run of codes without the colours and the number font (they belonged to words that are replaced)."""
    return re.sub(r"\{(?:0E|0F|06|04)\}", "", code_run)


def align():
    """{message id: [(turn, run or None)]}"""
    ix = Index(rows())
    return ix, {mid: [(t, ix.run(key(t[1])) if key(t[1]) else None) for t in turns(text)]
                for mid, text in game_messages().items()}


# One spelling per name, Alammo's most common one, in his lines and in mine (his script has up to five for a
# name). Kept from the old English: Wonleek, Fargesta, Priestess, Captain, and names he only cut to fit PC-98.
NAMES = {
    "Rowel": "Rauel", "Lando": "Rando", "Seora": "Theola", "Hanna": "Hannah", "Orea": "Olea", "Mark": "Marc",
    "Laurence": "Rolance", "Marcey": "Marsay", "Pawel": "Pauel", "Claire": "Clair", "Garry": "Gary",
    "Boad": "Board", "Curs": "Cruz", "Belga": "Berga", "Ranula": "Ranura", "Lanura": "Ranura",
    "Bazunoon": "Baznoon", "Richelle": "Rishell", "Sele": "Sere", "Kaul": "Caul", "Nasur": "Nasool",
    "Nasuul": "Nasool", "Hyul": "Hur", "Hyur": "Hur", "Hyudna": "Hydna", "Stol": "Stall",
    "Farlayne": "Farleyn", "Cubera": "Kubera", "Iselhasa": "Iselharsa", "Jagri": "Jaguri", "Liston": "Riston",
    "Fagesta": "Fargesta", "Nilkid": "Nilgid", "Yold": "Yord", "Celis": "Seris", "Leicia": "Leisha",
    "Garby": "Garvey", "Histora": "Histra", "Riesel": "Liesel", "Liezel": "Liesel", "Sheelas": "Shilas",
    "seerus": "Shilas", "Wonleak": "Wonleek", "Wonreek": "Wonleek", "Wonrique": "Wonleek",
    "Wonriik": "Wonleek", "Wonlik": "Wonleek", "Priest Barbara": "Priestess Barbara",
    "Capt. Naresa": "Captain Naresa", "cast Silence": "cast Sailes",
    # items (list A of text/en/main.tsv, 16 letters): his names, so the menus match the dialogue
    "Small Sword": "Short Sword", "Iron Ball Club": "Iron Mace", "Mighty Spear": "Champion Spear",
    "Deadly Sword": "Lethal Sword", "Warrior's Sword": "Warrior Sword", "Knight's Spear": "Knight Spear",
    "Smiting Sword": "Breaker Sword", "Sword of Justice": "Justice Sword", "Holy Sun Sword": "Solar Blade",
    "Cloth Tunic": "Cloth Robe", "Peerless Shield": "Aegis Shield", "Shield of Hope": "Hope Shield",
    "Staff of Light": "Light Staff", "Warrior's Flute": "Warrior Flute", "Lucky Ring": "Luck Ring",
    "Sage's Ring": "Sage Ring", "Dragon's Tear": "Dragon Tear", "Staff Fragment": "Staff Shard",
    "Broadsword": "Broad Sword",
}


def names():
    """Apply NAMES, whole words, to text/en and the glossary. Safe to run again."""
    pat = re.compile(r"(?<![A-Za-z])(%s)(?![A-Za-z])" % "|".join(map(re.escape, sorted(NAMES, key=len, reverse=True))))
    for f in sorted((ROOT / "text/en").iterdir()) + [ROOT / "glossary.md"]:
        old = f.read_text(encoding="utf-8")
        new, n = pat.subn(lambda m: NAMES[m.group()], old)
        if n:
            f.write_text(new, encoding="utf-8")
            print("%s: %d" % (f.name, n))


def main():
    if sys.argv[1:] == ["names"]:
        return names()
    ix, al = align()
    out, n, hit, chars, got = [], 0, 0, 0, 0
    for mid, ts in al.items():
        for i, (t, run) in enumerate(ts):
            k = key(t[1])
            if not k:
                continue
            n += 1
            chars += len(k)
            hit += bool(run)
            got += len(k) if run else 0
            ids = "%s..%s" % (ix.rows[run[0]]["id"], ix.rows[run[1]]["id"]) if run else "-"
            out.append("%s\t%d\t%s\t%.2f" % (mid, i, ids, run[2] if run else 0))
    (ROOT / "work/pc98_match.tsv").write_text("\n".join(out) + "\n")
    print("turns %d: matched %d, not %d; %d%% of the text by length" % (n, hit, n - hit, 100 * got // chars))
    if sys.argv[1:] == ["apply"]:
        apply(ix, al)


def apply(ix, al):
    done = kept_codes = kept_shape = kept_glue = 0
    jp_text = game_messages()
    ids = sorted(jp_text)
    files = sorted((ROOT / "text/en").glob("slot*.tsv"))
    old_en = dict(line.split("\t", 1) for f in files for line in f.read_text(encoding="utf-8").splitlines()
                  if "\t" in line)
    # Pieces the game glues at runtime, told by the English that was written for them: an empty line (its
    # words moved to a neighbour) keeps itself and the two ids after it, a line whose words open with a
    # space or a lower-case letter keeps itself.
    glued = set()
    for i, mid in enumerate(ids):
        words = re.sub(r"\{[^}]*\}", "", old_en.get(mid, "x"))
        if not words.strip():
            glued.update(ids[i:i + 3])
        elif words[0] == " " or words[0].islower():
            glued.add(mid)
    for f in files:
        lines = f.read_text(encoding="utf-8").splitlines()
        for n, line in enumerate(lines):
            mid, _, text = line.partition("\t")
            if mid not in al or not text:
                continue
            if mid in glued:
                kept_glue += 1
                continue
            mine = turns(text)
            if len(mine) != len(al[mid]):
                kept_shape += sum(1 for _, run in al[mid] if run)
                continue
            for my, (jp, run) in zip(mine, al[mid]):
                if not run:
                    continue
                # Codes that do something (an insert, a choice, a wait, a position) may only open or close the
                # turn: those stay, from the English that was there. A place banner ({10:n}) holds 15 letters.
                head, mid_jp, foot = EDGE.match(jp[1]).groups()
                pages = english(ix.rows[run[0]:run[1] + 1])
                if PLAIN.sub("", CUT.sub("", mid_jp)).count("{") or "{10:" in head or not pages:
                    kept_codes += 1
                    continue
                head, old, foot = EDGE.match(my[1]).groups()
                if not old.strip():
                    kept_codes += 1         # the English was arranged another way here (text moved to a neighbour)
                    continue
                cut = CUT.search(jp[1])
                new = ((cut.group() + "{n}") if cut else " ").join(pages)
                # a space next to an insert code is part of the sentence ("{1B} cast")
                if new[0].islower() or mid in KEEP:
                    kept_glue += 1          # the PC-98 row is the end of a sentence the game glues together
                    continue
                new = " " * (old[0] == " ") + new + " " * (old[-1] == " ")
                my[1] = working(head) + new + working(foot)
                done += 1
            lines[n] = mid + "\t" + "".join("".join(t) for t in mine)
        f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("applied %d turns; kept as they were: %d with working codes, %d in messages whose English has "
          "another number of turns, %d messages glued at runtime" % (done, kept_codes, kept_shape, kept_glue))


if __name__ == "__main__":
    main()
