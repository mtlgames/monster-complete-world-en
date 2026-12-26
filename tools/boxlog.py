"""boxlog.py: measure text boxes from the marker build's text logs (tools/debug/textlog.lua) -> docs/rooms.tsv.

    python -X utf8 tools/boxlog.py work/states/marker/_run work/qa/monkey ...     (folders searched for log.txt)

One row per string seen on screen: how many px it may take there (to the window's frame, from where the string
starts), how many lines still fit, and in which run it was seen. A string seen in several places gets the smallest.
Existing rows are kept and only ever get smaller, so runs add up.
"""
import json
import re
import sys
from pathlib import Path

import fonts

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/rooms.tsv"
HEAD = "# string id\tpx per line\tlines\tseen in (tools/boxlog.py; measured on the marker build)\n"
FRAME = 6       # window frame plus the letters' outline
SCREEN = 156    # right edge, for text without a window (x = 0 is the middle)
CELL, LINE = 13, 15
TAG = re.compile(rb"\[(\d+)\]")
COLOUR = re.compile(rb"\x81\x97..", re.S)
NEWLINE = re.compile(rb"\x0a|\x81\x8f\x82\x8e")
NUMBER = re.compile(rb"(?:\x81\x7b)?((?:\x82[\x4f-\x58]|\x81\xad)*)")  # maybe a plus; digits and their padding


def expand(raw, refs):
    """Replace the 3-byte stand-ins (asm: decode) by the text they stand for."""
    return re.sub(rb"\x0e([\x80-\xfe])([\x80-\xfe])",
                  lambda m: refs[m[1][0] - 0x80 + (m[2][0] - 0x80) * 127], raw, flags=re.S)


def width(raw, g):
    """Pen position after raw, as asm/text.asm counts it."""
    x, i = 0, 0
    raw = COLOUR.sub(b"", raw)
    while i < len(raw):
        c = raw[i]
        if c < 0x20:
            x += c
        elif c < 0x80:
            x += g[chr(c)][0] + 1
        else:
            pair = raw[i:i + 2]
            i += 1
            ch = pair.decode("cp932", "replace")
            if pair == b"\x81\x40":
                x = ((x + CELL - 1) // CELL + 1) * CELL + len(NUMBER.match(raw, i + 1)[1]) // 2 * (CELL - 6)
            elif pair == b"\x81\xad":
                x += 6
            elif "\uff10" <= ch <= "\uff19" or "\uff21" <= ch <= "\uff3a" or "\uff41" <= ch <= "\uff5a":
                x += g[chr(ord(ch) - 0xFEE0)][0] + 1
            else:
                x += CELL
        i += 1
    return x


def tags(part, ids):
    """Numbers of the marker strings in one line. Narrow strings carry a bare number, maybe glued to a game value."""
    found = {int(m[1]) for m in TAG.finditer(part)}
    for run in re.findall(rb"\d{4,}", TAG.sub(b" ", part)):
        found |= {int(n) for n in (run[:4], run[-4:]) if ids.get(n.decode(), ["", ""])[1].startswith(n.decode())}
    return found


def measure(line, refs, ids, g):
    """One TXT log line -> [(number, px, lines)]. px = the string's own marker width + what is left on its line."""
    f = line.split()
    slot, x, y, neighbour, following, window = int(f[2]), int(f[3]), int(f[4]), int(f[5]), int(f[6]), f[7]
    raw = expand(bytes.fromhex(f[8]), refs) if len(f) > 8 else b""
    right, bottom = SCREEN, 116
    if window != "-":
        wx, wy, ww, wh = map(int, window.split(","))
        right, bottom = min(wx + ww - FRAME, SCREEN), wy + wh
    right = min(right, neighbour - 3)
    parts = NEWLINE.split(raw)
    cells = sum(-(-width(p, g) // CELL) for p in parts)
    spare = max(0, (following - slot) * 16 - cells) // len(parts) * CELL  # 16 cells per slot, up to the next text's
    out = []
    for n, part in enumerate(parts):
        slack = min(right - x - width(part, g), spare)
        for tag in tags(part, ids):
            line = next(s for s in ids[str(tag)][1].split("{nl}") if str(tag) in s)
            own = width(re.sub(r"\{\w+\}", "", line).encode("cp932"), g)
            out.append((tag, own + slack, max(1, (bottom - y - n * LINE) // LINE)))
    return out


def read(path=OUT):
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                i, px, lines, seen = line.split("\t")
                rows[i] = (int(px), int(lines), seen)
    return rows


def main(argv):
    if not argv:
        sys.exit(__doc__)
    index = json.loads((ROOT / "work/marker.json").read_text(encoding="utf-8"))
    refs = [bytes.fromhex(r) for r in index["refs"]]
    g, rows, before = fonts.glyphs(), read(), len(read())
    for folder in argv:
        for log in sorted(Path(folder).rglob("log.txt")):
            for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                if "TXT " not in line:
                    continue
                for n, px, lines in measure(line[line.index("TXT "):], refs, index["ids"], g):
                    i = index["ids"][str(n)][0]
                    old = rows.get(i, (10**6, 10**6, log.parent.name))
                    rows[i] = (min(px, old[0]), min(lines, old[1]), old[2])
    OUT.write_text(HEAD + "".join(f"{i}\t{px}\t{n}\t{seen}\n" for i, (px, n, seen) in sorted(rows.items())),
                   encoding="utf-8", newline="\n")
    print(f"{len(rows)} strings measured ({len(rows) - before} new)")


if __name__ == "__main__":
    main(sys.argv[1:])
