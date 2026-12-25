"""dups.py: English for the lines `batches.py split` left out: repeats of a translated line by the same speaker, lines of
dots and marks, and the dummy blocks. Writes work/tl/dups.tsv for `batches.py fix`; lists nothing it can't fill.

    python -X utf8 tools/dups.py && python -X utf8 tools/batches.py fix work/tl/dups.tsv --since none
"""
import re
import sys

import tl_adapter as tl

MARKS = str.maketrans({"！": "!", "？": "?", "．": ".", "　": " ", "。": ".", "、": ",", "「": '"', "」": '"'})


def marks(jp):
    """English for a line without words ("・・・！？" -> "...!?"), None for one that has some."""
    if jp == "ダミー":
        return "Dummy"
    if re.search("[ぁ-んァ-ヺ一-鿿々]", tl.TOKEN.sub("", jp)):
        return None
    return re.sub("[・．]+", "...", re.sub("ー+", "--", jp)).translate(MARKS)


def fill(entries):
    """[(id, English)] for entries without any whose line is known."""
    known = {}
    for e in entries:
        if e["en"]:
            known.setdefault(tl.same_line(e), e["en"])
    rows = [(e["id"], known.get(tl.same_line(e)) or marks(e["jp"])) for e in entries if tl.needs_english(e)]
    return [r for r in rows if r[1]]


def main():
    rows = fill([e for _, _, entries in tl.docs() for e in entries])
    out = tl.SCRIPT.parent / "work/tl/dups.tsv"
    out.write_text("".join(f"{i}\t{en}\n" for i, en in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} lines in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
