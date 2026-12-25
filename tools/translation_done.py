"""translation_done.py: phase 6's done-when in one command. Exits 0 only if all of it holds.

- `batches.py check` and `widths.py`: every line in English, nothing breaks the glossary, every line fits its box
- the story pass: every chapter has an ok/fixed verdict for the text as it is now (`qa_gate.py check`)
- every row of docs/re/graphics.md is redrawn, or says why it stays Japanese

    python -X utf8 tools/translation_done.py [--no-story]    (--no-story: work/ is empty, as in a fresh clone)
"""
import re
import subprocess
import sys
from pathlib import Path

import gfx
import movie
from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent


def graphics(text, drawn):
    """Problems in the survey tables. drawn: names of the blocks with English in them."""
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in text.splitlines() if re.match(r"\| (\d|[A-Z]+\d? \|)", line)]
    bad, used = [], set()
    for row in rows:
        kind, _, rest = row[-1].partition(":")
        if kind == "English":
            names = re.sub(r"\(.*", "", rest).split()
            used |= set(names)
            if not names or set(names) - drawn:
                bad.append(f"{row[0]}: not redrawn: {row[-1]}")
        elif kind not in ("kept", "unused") or not rest.strip():
            bad.append(f"{row[0]}: no status: {row[-1]!r}")
    return bad + [f"{n}: redrawn, but in no row" for n in sorted(drawn - used)] + ([] if rows else ["no rows"])


def main(argv):
    drawn = {n for n, _, rows in gfx.load() if any(r[-1] for r in rows)} | {n for n, cues in movie.load().items() if cues}
    bad = graphics((ROOT / "docs/re/graphics.md").read_text(encoding="utf-8"), drawn)
    print("graphics: " + ("every row redrawn or ruled" if not bad else "\n  ".join([f"{len(bad)} problems", *bad])), flush=True)
    runs = [["tools/batches.py", "check"], ["tools/widths.py"]]
    if "--no-story" not in argv:
        runs.append([str(SKILL / "scripts/qa_gate.py"), "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    failed = [r for r in runs if subprocess.run([sys.executable, "-X", "utf8", *r], cwd=ROOT).returncode]
    for r in failed:
        print("FAILED:", " ".join(r))
    return 1 if bad or failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
