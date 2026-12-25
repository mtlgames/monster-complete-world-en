"""Movie frames (tools/bs3.py, tools/movie.py): rewritten byte for byte, and a repaint stays inside its blocks."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bs3  # noqa: E402
import build  # noqa: E402
import movie  # noqa: E402


def frames(name, picks):
    tree, _ = build.extract()
    data = (Path(tree) / "MOV" / f"{name}.STR").read_bytes()
    where = movie.video(data)
    order = sorted(where)
    return [movie.frame_bytes(data, where[order[t]]) for t in picks]


def test_frame_roundtrip():
    for data in frames("OP2", (175, 820)) + frames("ED", (552,)):
        new = bs3.Frame(data).pack()
        assert new == data[:len(new)] and not any(data[len(new):])


def test_paint_changes_only_its_blocks():
    data, = frames("OP2", (175,))
    f = bs3.Frame(data)
    before = f.rgb().astype(int)
    mask = np.zeros((240, 320), bool)
    mask[200:210, 100:150] = True
    f.paint(np.where(mask[..., None], 255, before).astype(np.float32), mask, 1)
    after = bs3.Frame(f.pack()).rgb().astype(int)
    assert after[mask].mean() > 235
    changed = np.argwhere((before != after).any(-1))
    assert changed.min(0).tolist() >= [192, 96] and (changed.max(0) < [224, 160]).all()


def test_every_cue_is_in_range():
    for name, cues in movie.load().items():
        for frame, box, style, anchor, text in cues:
            ink, _ = movie.draw(text, style, anchor, (box[0], min(box[1], 200), *box[2:]))
            assert ink.any(), f"{name} {text}"
