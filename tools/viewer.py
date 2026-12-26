"""viewer.py: show every event line (dialogue, choices, shop answers) in the game's own box, one shot per line.

    python -X utf8 tools/viewer.py en [--ids eve_0932_000_0,eve_1] [--jobs 7]     -> work/qa/view/en/<part>/<id>.png
    python -X utf8 tools/viewer.py jp                                             -> work/qa/view/jp/...
    python -X utf8 tools/viewer.py sheets [--ids ...]       -> work/qa/tour/dialogue/*.png and work/qa/tour_jp/dialogue/*

The bytes come from the disc's own IV_DAT.EVE (en: work/build_disc, what tools/build.py just packed; jp: work/disc), so
a line is seen as shipped. --ids takes id prefixes. tools/debug/textview.lua does the work in the emulator. A sheet row
is one line's box; lines with the same bytes, name and window share one row.
"""
import argparse
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

import insert
import mcw_text
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VIEW = ROOT / "work/qa/view"
SIDES = {"en": (ROOT / "work/build_disc/tree", "build/monster-complete-world_en.cue", "work/states/scenes"),
         "jp": (ROOT / "work/disc/tree", "rom/Monster Complete World (Japan).cue", "work/states/jp")}
TAIL = 0xF00
PLATE, BOX, CHOICE = (8, 18, 312, 42), (8, 66, 312, 110), (8, 66, 312, 136)  # a row = the name plate over the box
ROWS = 12


def lines(side):
    """[(id, setup ops, op bytes, choice?)]: setup = the speaker (08) and window place (07) ops in force there."""
    data, out = (SIDES[side][0] / "IV_DAT.EVE").read_bytes(), []
    size = mcw_text.EVE_BLOCK_SIZE
    for b in range(mcw_text.EVE_EVENT_COUNT):
        state = {}
        for oi, op in enumerate(mcw_text.parse_eve_block(data[b * size:(b + 1) * size])["ops"]):
            if op["op"] in (7, 8):
                state[op["op"]] = struct.pack("<HH", op["op"], op["args"][0])
            for si, (_, raw) in enumerate(op.get("strs", [])):
                if raw:
                    out.append((f"eve_{b:04d}_{oi:03d}_{si}", b"".join(state[k] for k in sorted(state)), raw,
                                op["kind"] == "choice"))
    return out


def loose(side, wanted):
    """The strings outside the dialogue, in the same shape: two rows a box, <id>~1 and so on for the rest of a long one.
    They come from script/, not the disc: this shows the wording in the game's font, not the string's own window."""
    table, out = mcw_text.load_table(), []
    for entries in insert.load_script().values():
        for e in entries:
            if e["id"] in wanted and e["en"] and not e["id"].startswith("eve_"):
                rows = e[side].split("{nl}")
                for n in range(0, len(rows), 2):
                    raw = insert.encode("{nl}".join(rows[n:n + 2]), table)
                    if raw.strip():
                        out.append((e["id"] + (f"~{n // 2}" if n else ""), bytes.fromhex("08000500") + b"\7\0\1\0",
                                    raw, False))
    return out


def page_file(part, path):
    """Write part's lines as script pages for textview.lua."""
    pages, code, at = [], b"", []
    end = struct.pack("<HI", 3, TAIL)

    def flush():
        if at:
            pages.append("{hex='%s',at={%s}}" % ((code + end).hex(), ",".join(f"{{{o},'{i}'}}" for o, i in at)))

    for ident, setup, raw, choice in part:
        here = len(code) + len(setup)
        if choice:  # the op waits for an answer itself; all three answers go on with the next line
            after = here + 2 + len(raw) + 1 + 12
            op, wait = struct.pack("<H", 0x10) + raw + b"\0" + struct.pack("<III", after, after, after), here
        else:
            op, wait = struct.pack("<H", 2) + raw + b"\0" + struct.pack("<H", 5), here + 2 + len(raw) + 1
        if len(code) + len(setup) + len(op) + len(end) > TAIL:
            flush()
            shift, code, at = len(code), b"", []
            wait -= shift
            if choice:
                op = op[:-12] + struct.pack("<III", *[after - shift] * 3)
        code += setup + op
        at.append((wait, ident))
    flush()
    path.write_text("return {\n" + ",\n".join(pages) + "\n}\n", encoding="ascii")


def show(side, wanted, jobs):
    dialogue = isinstance(wanted, tuple)
    todo = [x for x in lines(side) if x[0].startswith(wanted)] if dialogue else loose(side, wanted)
    per = max(60, -(-len(todo) // (jobs * 2)))
    parts = {f"p{n:03d}": todo[i:i + per] for n, i in enumerate(range(0, len(todo), per))}
    _, cue, states = SIDES[side]

    def run(name):
        out = VIEW / side / (("" if wanted == ("eve_",) else "some_" if dialogue else "loose_") + name)
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*_*.png"):
            old.unlink()
        page_file(parts[name], out / "pages.lua")
        code = pool.run_cmd([sys.executable, "-X", "utf8", str(ROOT / "tools/sk.py"), "emu.py", cue, "--out", str(out),
                             "--state-in", f"{states}/dojo_help.sstate", "--script", "tools/debug/textview.lua",
                             "--var", f"VIEW_DATA=[[{(out / 'pages.lua').as_posix()}]]",
                             "--frames", str(2000 + 200 * len(parts[name]))], out / "stdout.txt", 900)
        missing = [x[0] for x in parts[name] if not (out / f"{x[0]}.png").exists()]
        print(f"{side} {name}: exit {code}, {len(parts[name]) - len(missing)}/{len(parts[name])} lines shown "
              + " ".join(missing[:3]), flush=True)
        return code or bool(missing)

    result = pool.run_pool(parts, run, workers=jobs)
    return sum(r.startswith("FAIL") for r in result.values())


def shots(side):
    """{id: newest shot}"""
    found = {}
    for p in sorted((VIEW / side).glob("*/*_*.png"), key=lambda p: p.stat().st_mtime):
        found[p.stem] = p
    return found


def sheet(group, out):
    """One page: [(id, choice?, shot)] under each other, named after the first."""
    tiles = []
    for ident, choice, shot in group:
        # no shot: a string that needs a second box in English only
        shot = Image.open(shot).convert("RGB") if shot else Image.new("RGB", (320, 240))
        named = ident.startswith("eve_")
        plate, box = shot.crop(PLATE if named else (0, 0, 0, 0)), shot.crop(CHOICE if choice else BOX)
        tile = Image.new("RGB", (box.width, plate.height + box.height))
        tile.paste(plate, (0, 0))
        tile.paste(box, (0, plate.height))
        tiles.append((ident, tile.resize((tile.width * 2, tile.height * 2), Image.NEAREST)))
    page, y = Image.new("RGB", (608, sum(t.height + 12 for _, t in tiles)), "white"), 0
    for ident, tile in tiles:
        ImageDraw.Draw(page).text((2, y), ident, fill="black")
        page.paste(tile, (0, y + 12))
        y += tile.height + 12
    page.save(out / f"{group[0][0]}.png")


def sheets(wanted):
    en, jp = shots("en"), shots("jp")
    seen, rows, dialogue = set(), [], isinstance(wanted, tuple)
    for ident, setup, raw, choice in lines("en") if dialogue else loose("en", wanted):
        if (not dialogue or ident.startswith(wanted)) and (setup, raw, choice) not in seen:
            seen.add((setup, raw, choice))
            rows.append((ident, choice))
    jobs = []
    for have, folder in ((en, "tour"), (jp, "tour_jp")):
        out = ROOT / "work/qa" / folder / ("dialogue" if dialogue else "strings")
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.png") if not dialogue else ():
            old.unlink()
        jobs += [([(i, c, have[i] if dialogue else have.get(i)) for i, c in rows[n:n + ROWS]], out)
                 for n in range(0, len(rows), ROWS)]
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(sheet, *zip(*jobs), chunksize=8))
    print(f"{len(rows)} different lines on {-(-len(rows) // ROWS)} sheets")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["en", "jp", "sheets"])
    ap.add_argument("--ids", default="eve_", help="comma-separated id prefixes, or @FILE: a list of `textcov.py --list`,"
                    " whose strings outside the dialogue are shown (sheets: tour/strings)")
    ap.add_argument("--jobs", type=int, default=7)
    a = ap.parse_args()
    if a.ids.startswith("@"):
        wanted = {line.split("\t")[0] for line in Path(a.ids[1:]).read_text(encoding="utf-8").splitlines()}
    else:
        wanted = tuple(a.ids.split(","))
    if a.what == "sheets":
        return sheets(wanted)
    return show(a.what, wanted, a.jobs)


if __name__ == "__main__":
    sys.exit(main())
