"""textcov.py: which strings the QA runs showed on screen, for the skill's textcover.py.

    python -X utf8 tools/textcov.py RUNS_DIR ... [--list]

Reads every log.txt below the folders (textlog.lua's TXT lines, viewer.py's VIEWED lines), finds the script strings in
the drawn text and writes work/qa/cover/<run>/log.txt ("TEXT <number>") and build/strings.tsv (id, number). Then runs
textcover.py with docs/text_unshown.tsv as waivers; its exit code is this script's. --list prints the missing English.

A drawn text is matched by content: two ids with the same English count together, and a string under 4 letters counts
only as a whole line. Names over their field's length sit in the EXE's reference table and are looked up there.
"""
import argparse
import re
import struct
import subprocess
import sys
import unicodedata
from pathlib import Path

import insert
from boxlog import COLOUR, NEWLINE, expand

ROOT = Path(__file__).resolve().parents[1]
COVER, STRINGS, WAIVED = ROOT / "work/qa/cover", ROOT / "build/strings.tsv", ROOT / "docs/text_unshown.tsv"
SUBST = re.compile(r"\{(?:hero|item|var_\w)\}")


def references():
    """The long names of the last build, read back from its EXE."""
    data = (ROOT / "work/build_disc/tree/SLPS_018.70").read_bytes()
    sym = {p[1].lower(): int(p[0], 16) for p in (x.split() for x in (ROOT / "work/asm/text.sym").read_text(
        encoding="utf-8", errors="replace").splitlines()) if len(p) == 2}
    word = lambda addr: struct.unpack_from("<I", data, addr - insert.EXE_BASE)[0]
    at, out = word(sym["ref_table"]), []
    # the table is the last thing in the pool, its strings lie before it
    while insert.FREE <= (ptr := word(at)) < word(sym["ref_table"]):
        start = ptr - insert.EXE_BASE
        out.append(data[start:data.index(b"\0", start)])
        at += 4
    return out


def norm(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip()


def drawn(raw, refs):
    raw = expand(raw, refs) if raw.count(b"\x0e") else raw
    return NEWLINE.sub(b"\n", COLOUR.sub(b"", raw)).decode("cp932", "replace")


def pattern(en):
    """What the string looks like in the pile of drawn texts, where \\0 ends each text and each line."""
    en = re.sub(r"\{c\w\}", "", en)
    parts = [re.escape(norm(p)) for p in SUBST.split(en.replace("{nl}", " "))]
    whole = "[^\0]*?".join(parts)
    return re.compile(f"\0{whole}\0" if len(norm(en)) < 4 else whole)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    entries = [e for es in insert.load_script().values() for e in es if e["en"] and norm(e["en"])]
    number = {e["id"]: n for n, e in enumerate(entries)}
    STRINGS.write_text("".join(f"{i}\t{n:x}\n" for i, n in number.items()), encoding="utf-8")
    menus = [(e["id"], pattern(e["en"])) for e in entries if not e["id"].startswith("eve_")]
    refs = references()
    for folder in a.runs:
        shown, viewed = set(), set()
        for log in folder.rglob("log.txt"):
            for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                f = line.split()
                if f[:1] == ["TXT"] and len(f) == 9:
                    shown.add(f[8])
                elif f[:1] == ["VIEWED"]:
                    viewed.add(f[1])
        pile = {"\0"}
        for text in (drawn(bytes.fromhex(h), refs) for h in shown):
            pile.add(f"\0{norm(text)}\0")
            pile.update(f"\0{norm(part)}\0" for part in text.split("\n"))
        pile = "".join(sorted(pile))
        ids = {i for i in viewed if i in number} | {i for i, p in menus if p.search(pile)}
        out = COVER / folder.resolve().relative_to(ROOT / "work/qa").as_posix().replace("/", "_")
        out.mkdir(parents=True, exist_ok=True)
        (out / "log.txt").write_text("".join(f"TEXT {number[i]:x}\n" for i in sorted(ids)), encoding="utf-8")
        print(f"{folder}: {len(shown)} drawn texts, {len(ids)} strings")
    if a.list:
        have = {int(x.split()[1], 16) for p in COVER.rglob("log.txt") for x in p.read_text(encoding="utf-8").splitlines()}
        for e in entries:
            if number[e["id"]] not in have:
                print(e["id"], e["en"], sep="\t")
        return 0
    WAIVED.touch()
    return subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/sk.py"), "textcover.py", str(COVER),
                           str(STRINGS), "--waive", str(WAIVED)]).returncode


if __name__ == "__main__":
    sys.exit(main())
