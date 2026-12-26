"""movie.py: the text burned into MOV/*.STR, in English. build.py calls apply(); python -X utf8 tools/movie.py [NAME ...] only
paints, into work/mov/en/.

gfx/movies.tsv has one row per piece of text: movie, frame, box, style, English. The frame is one where the Japanese is
fully visible inside the box; its letters are found there, followed both ways until they fade out, healed over with the
picture around them, and the English is drawn with the same fades. Rows whose frame is `roll` sit on the staff roll:
their y is on the roll, which moves 32 px in 15 frames. Only the 16x16 blocks under text are encoded again (tools/bs3.py);
sound, sector layout and every other block stay as they are. Needs opencv (cv2).
"""
import hashlib
import re
import struct
import sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import bs3

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "gfx/movies.tsv"
OUT = ROOT / "work/mov/en"
FONT = ROOT / "fonts/MPLUSRounded1c-Bold.ttf"
SECTOR, HEAD, BODY = 2336, 8, 2016  # sub-header, then the 32-byte video header, then a piece of the frame
W, H = 320, 240
ROLL_NUM, ROLL_DEN, ROLL_STOP, ROLL_BAND = 32, 15, 1446, (29, 210)  # the staff roll's speed, last frame and window
CARD_STOP = 1500  # the maker's card rolls in at the same speed and stops here
# size: font px. anchor: where the box's text hangs (l, c, r). pitch: line distance. The last line sits on the box's
# bottom line for sub, on the first line for the others
STYLES = {
    "sub": dict(size=14.5, pitch=17),
    "lyric": dict(size=13, pitch=15),
    "name": dict(size=15, pitch=19),
    "roll": dict(size=14.5, pitch=18),
    "rollsmall": dict(size=12, pitch=18),
    "caption": dict(size=11, pitch=12, soft=0),
    "title": dict(size=14.5, pitch=16),
    "credit": dict(size=11, pitch=15),
}


def offset(t):
    return round(ROLL_NUM * t / ROLL_DEN)


def load():
    """{movie: [(frame, (x, y, w, h), style, anchor, text)]}"""
    out = {}
    for n, line in enumerate(TABLE.read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        assert len(cols) == 6, f"{TABLE.name}:{n}: {len(cols)} columns"
        name, frame, box, style, anchor, text = cols
        assert style in STYLES and anchor in ("l", "c", "r"), f"{TABLE.name}:{n}: {style} {anchor}"
        out.setdefault(name, []).append((frame, tuple(map(int, box.split(","))), style, anchor, text))
    return out


def video(data):
    """{frame number: [offsets of its sectors in order]}"""
    out = {}
    for at in range(0, len(data) - SECTOR + 1, SECTOR):
        if data[at + HEAD:at + HEAD + 4] == b"\x60\x01\x01\x80":
            out.setdefault(struct.unpack_from("<I", data, at + HEAD + 8)[0], []).append(at)
    return out


def frame_bytes(data, sectors):
    size = struct.unpack_from("<I", data, sectors[0] + HEAD + 12)[0]
    return b"".join(data[s + HEAD + 32:s + HEAD + 32 + BODY] for s in sectors)[:size]


def draw(text, style, anchor, box):
    """(ink, outline) masks 0-1 the size of the picture, for text hung on box."""
    st, k = STYLES[style], 4
    font = ImageFont.truetype(str(FONT), int(st["size"] * k), layout_engine=ImageFont.Layout.BASIC)
    lines, (x, y, w, h) = text.split("|"), box
    ink, edge = (Image.new("L", (W * k, H * k)) for _ in range(2))
    for i, line in enumerate(lines):
        px = font.getlength(line) / k
        left = {"l": x, "c": x + (w - px) / 2, "r": x + w - px}[anchor]
        assert left >= 1 and left + px <= W - 1, f"{line!r}: {px:.0f} px does not fit"
        base = y + h - 4 - (len(lines) - 1 - i) * st["pitch"] if style == "sub" else y + 13 + i * st["pitch"]
        for im, stroke in ((ink, 0), (edge, int(1.5 * k))):
            ImageDraw.Draw(im).text((left * k, base * k), line, font=font, fill=255, anchor="ls", stroke_width=stroke)
    edge = edge.filter(ImageFilter.GaussianBlur(st.get("soft", 0.6) * k))
    return [np.asarray(im.resize((W, H), Image.BOX), np.float32) / 255 for im in (ink, edge)]


def strokes(gray):
    """How far each pixel stands out as a thin bright line."""
    return cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, np.ones((5, 5), np.uint8))


def grow(mask, r):
    return cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0


def follow(gray, frame, box, quoted=False):
    """(letters' mask in the box, {frame: opacity}) for text that stands still around `frame`.

    "629:639-680:690" gives the times by hand, where the picture behind misleads it: comes in from 629, solid 639-680,
    gone at 690."""
    times = [int(n) for n in re.findall(r"\d+", frame)]
    frame = times[len(times) > 1]
    x, y, w, h = box
    cut = np.s_[y:y + h, x:x + w]

    def mask_of(level):
        return cv2.morphologyEx((level > 60).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8)) > 0

    def contrast(t, m, ring):
        g = gray[t][cut].astype(np.float32)
        return g[m].mean() - g[ring].mean()

    m = mask_of(strokes(gray[frame])[cut])
    assert m.sum() > 60, f"no text at frame {frame} {box}"
    for _ in range(2):  # again with the average of the frames that show it: the picture behind moves, the text doesn't
        ring = grow(m, 2) & ~grow(m, 1)
        full, alpha = contrast(frame, m, ring), {}
        for step in (1, -1):
            t, low = frame, 1.0
            # the next subtitle shares some of these pixels: opacity that rises again after a fade is already that one
            while 0 <= t < len(gray) and (a := contrast(t, m, ring) / full) > 0.1 and not (low < 0.6 and a > low + 0.06):
                alpha[t], low = min(1.0, a * 1.05), min(low, a)
                t += step
        if len(times) > 1:
            alpha = {t: float(np.interp(t, times, (0, 1, 1, 0))) for t in range(times[0], times[3] + 1)}
        solid = [t for t, a in alpha.items() if a > 0.8]
        level = np.mean([strokes(gray[t])[cut].astype(np.float32) for t in solid], 0)
        m = mask_of(level)
    if quoted:  # the hero's 『 』 are hollow and faint: look closer just before the first letter and behind the last one
        rows = np.flatnonzero(m.any(1))
        first, last = np.s_[rows[0]:rows[0] + 14], np.s_[rows[-1] - 13:rows[-1] + 1]
        left, right = np.flatnonzero(m[first].any(0))[0], np.flatnonzero(m[last].any(0))[-1]
        for line, side in ((first, np.s_[max(0, left - 11):left]), (last, np.s_[right + 1:right + 12])):
            m[line, side] |= level[line, side] > 12
    if len(times) == 1:  # the faintest traces, below what contrast() can follow
        first, last = min(alpha), max(alpha)
        alpha.update({t: 0.0 for i in (1, 2, 3) for t in (first - i, last + i) if 0 <= t < len(gray)})
    out = np.zeros((H, W), bool)
    out[cut] = m
    return grow(out, 3), alpha


def roll_mask(gray, rows):
    """The letters of the rows that get replaced, on the unrolled staff roll."""
    top, end = ROLL_BAND
    total, seen = np.zeros((offset(ROLL_STOP) + H, W), np.float32), np.full((offset(ROLL_STOP) + H, 1), 1e-6, np.float32)
    for t in range(60, ROLL_STOP):
        total[offset(t) + top:offset(t) + end] += strokes(gray[t])[top:end]
        seen[offset(t) + top:offset(t) + end] += 1
    ink, out = total / seen > 40, np.zeros(total.shape, bool)
    for x, y, w, h in rows:
        out[y:y + h, x:x + w] = ink[y:y + h, x:x + w]
    return grow(out, 3)


def plan(gray, cues):
    """{frame: [(mask, ink, outline, opacity)]}"""
    jobs, rolls = {}, [c for c in cues if c[0] == "roll"]
    for frame, box, style, anchor, text in cues:
        if frame != "roll":
            rolls_in = frame.endswith("r")
            mask, alpha = follow(gray, frame.rstrip("r"), box, style == "sub")
            ink, edge = draw(text, style, anchor, box)
            print(f"  {frame:>19} {min(alpha)}-{max(alpha)} {text}")
            for t, a in alpha.items():
                if not (rolls_in and t < CARD_STOP):
                    jobs.setdefault(t, []).append((mask, ink, edge, a))
            for t in range(CARD_STOP - 1, 0, -1) if rolls_in else ():
                down = offset(CARD_STOP - t)
                if down > ROLL_BAND[1] - box[1]:
                    break
                moved = [np.zeros_like(p) for p in (mask, ink, edge)]
                for new, p in zip(moved, (mask, ink, edge)):
                    new[down:ROLL_BAND[1]] = p[:ROLL_BAND[1] - down]
                jobs.setdefault(t, []).append((*moved, 1.0))
    if rolls:
        mask = roll_mask(gray, [c[1] for c in rolls])
        ink, edge = np.zeros(mask.shape, np.float32), np.zeros(mask.shape, np.float32)
        for _, (x, y, w, h), style, anchor, text in rolls:
            for whole, part in zip((ink, edge), draw(text, style, anchor, (x, 40, w, h))):
                np.maximum(whole[y - 40:y - 40 + H], part[:len(whole) - y + 40], out=whole[y - 40:y - 40 + H])
        window = np.zeros((H, W), bool)
        window[ROLL_BAND[0]:ROLL_BAND[1]] = True
        for t in range(ROLL_STOP):
            o = np.s_[offset(t):offset(t) + H]
            # it fades with the picture at the end: as bright as the roles that stay
            if (mask[o] & window).any() or (edge[o] * window).any():
                jobs.setdefault(t, []).append((mask[o] & window, ink[o] * window, edge[o] * window, 1.0))
    return jobs


def _gray(data):
    return bs3.Frame(data).rgb().min(-1)


def _paint(job):
    data, room, layers = job
    f = bs3.Frame(data)
    rgb = f.rgb()
    mask = np.any([m for m, *_ in layers], 0)
    lit = np.nonzero(np.median(rgb.max(-1), 1) > 8)[0]
    top, end = (lit[0], lit[-1] + 1) if len(lit) and lit[0] < 40 and lit[-1] > 190 else (0, H)
    pic = np.where(mask[..., None], 0, rgb).astype(np.float32)  # in a letterboxed picture the black must not bleed in
    pic[top:end] = cv2.inpaint(rgb[top:end].copy(), mask[top:end].astype(np.uint8), 4, cv2.INPAINT_TELEA)
    # letters almost gone: healing would show more than they do
    much = np.max([m * min(1, 0.7 + 3 * a) for m, _, _, a in layers], 0)[..., None]
    pic = rgb * (1 - much) + pic * much
    touched = mask.copy()
    for _, ink, edge, a in layers:
        pic = pic * (1 - edge[..., None] * a * 0.9)
        pic = pic * (1 - ink[..., None] * a) + 248 * ink[..., None] * a
        if a:
            touched |= edge > 0.02
    for dead in (0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 11, 15, 20):
        f.paint(pic, touched, dead)
        new = f.pack()
        if len(new) <= room:
            return new, dead
    raise ValueError(f"a frame needs {len(new)} bytes, {room} fit (was {len(data)})")  # SystemExit would hang the pool


def repaint(data, cues, pool):
    """The movie's bytes with the English in."""
    data, frames = bytearray(data), video(data)
    order = sorted(frames)
    gray = np.stack(pool.map(_gray, [frame_bytes(data, frames[n]) for n in order], 32))
    jobs = plan(gray, cues)
    del gray
    todo = sorted(jobs)
    work = ((frame_bytes(data, frames[order[t]]), len(frames[order[t]]) * BODY, jobs[t]) for t in todo)
    squeezed = []
    for t, (new, dead) in zip(todo, pool.imap(_paint, work, 8)):
        squeezed += [(dead, t)] * (dead > 1)
        new += b"\0" * (-len(new) % 4)
        for i, s in enumerate(frames[order[t]]):
            struct.pack_into("<I", data, s + HEAD + 12, len(new))
            data[s + HEAD + 20:s + HEAD + 28] = new[:8]
            data[s + HEAD + 32:s + HEAD + 32 + BODY] = new[i * BODY:(i + 1) * BODY].ljust(BODY, b"\0")
    print(f"  {len(todo)} frames painted, {len(squeezed)} short of space (worst: {sorted(squeezed)[-3:]})")
    return bytes(data)


def english(name, original, cues, pool):
    """Path of the repainted movie; painted once for each version of its inputs."""
    h = hashlib.sha1(original + repr(cues).encode())
    for p in (Path(__file__), Path(bs3.__file__), FONT):
        h.update(p.read_bytes())
    path = OUT / f"{name}.{h.hexdigest()[:12]}.STR"
    if not path.exists():
        print(f"painting {name}.STR")
        new = repaint(original, cues, pool())
        OUT.mkdir(parents=True, exist_ok=True)
        for old in OUT.glob(f"{name}.*"):
            old.unlink()
        path.write_bytes(new)
    return path


def apply(tree, only=()):
    """Put the English movies into an unpacked disc tree (only=...: paint those, leave the tree alone)."""
    made = []

    def pool():
        made.append(Pool(8))
        return made[-1]
    try:
        for name, cues in load().items():
            if only and name not in only:
                continue
            path = Path(tree) / "MOV" / f"{name}.STR"
            new = english(name, path.read_bytes(), cues, pool)
            if not only:
                path.write_bytes(new.read_bytes())
    finally:
        for p in made:
            p.terminate()


if __name__ == "__main__":
    apply(ROOT / "work/disc/tree", sys.argv[1:] or tuple(load()))
