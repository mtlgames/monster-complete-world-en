"""Text drawn as graphics (tools/gfx.py): every label fits, and nothing outside its rect changes."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import gfx  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import rectcover  # noqa: E402


def test_labels_redraw_only_their_rects():
    tree, _ = build.extract()
    files = {}
    for name, places, rows in gfx.load():
        for f, at in places[:1]:
            data = files.setdefault(f, (Path(tree) / f).read_bytes())
            before, after = gfx.Tim(data, at), gfx.redraw(data, at, rows)
            assert before.pack() == data[before.at:before.at + before.size], f"{name}: roundtrip"
            changed = before.px != after.px
            for (x, y, w, h), *_ in rows:
                assert changed[y:y + h, x:x + w].any(), f"{name} {x},{y}: nothing drawn"
                changed[y:y + h, x:x + w] = False
            assert not changed.any(), f"{name}: {np.argwhere(changed)[:3]} outside every rect"


def test_rects_cover_the_whole_original_text():
    """Text that touches the artwork around it can't be told from it: spill() says so, and those are checked by eye."""
    tree, _ = build.extract()
    short = []
    for name, places, rows in gfx.load():
        f, at = places[0]
        tim = gfx.Tim((Path(tree) / f).read_bytes(), at)
        for rect, row, *_ in rows:
            *past, joins_art = rectcover.spill([list(map(tuple, line)) for line in tim.clut[row][tim.px].tolist()], rect)
            if any(past) and not joins_art:
                short.append(f"{name} {rect}: past left, right, top, bottom by {past}")
    assert not short, "\n".join(short)


def test_copies_are_the_same_texture():
    """One list of rects serves every copy, so the copies must hold the same letters there (cups differ elsewhere)."""
    files = {}
    tree, _ = build.extract()
    for name, places, rows in gfx.load():
        if len(places) == 1 or name in ("1178_arena_sign", "1260_cups"):  # four seasons; the glow differs by dither
            continue
        tims = [gfx.Tim(files.setdefault(f, (Path(tree) / f).read_bytes()), at) for f, at in places]
        for (x, y, w, h), row, *_ in rows:
            first, *rest = [t.clut[row][t.px[y:y + h, x:x + w]] for t in tims]
            assert all(np.abs(first - r).mean() < 12 for r in rest), f"{name} {x},{y}"
