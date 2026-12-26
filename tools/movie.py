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
    "board": dict(size=19, pitch=19, soft=0.3),
}
# the arena's sign: frame: (left, right, top, bottom) of the board, measured on its right edge; it comes in at the left
# and goes in a dissolve
BOARD = {190: (-138, 7, 35, 90), 195: (-118, 20, 40, 91), 205: (-78, 48.5, 48, 95), 215: (-42, 76, 56, 99.5),
         225: (-7, 101, 64, 103.5), 235: (21, 123.7, 70, 108), 260: (88, 169.5, 85, 115.7), 270: (107.5, 183, 89.7, 119),
         290: (141, 207.5, 99, 123), 300: (154, 217, 102.5, 126), 325: (182, 236.5, 110, 131.5),
         340: (196, 245.7, 115.5, 134.5), 355: (204.7, 253, 117.5, 137.5), 366: (209, 256, 119, 138.5)}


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
    out = grow(out, 3)
    if quoted:  # a gap between two letters holds some of their light, and healing would spread it
        out = cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0
    return out, alpha


def track(gray, ref, box, busy):
    """{frame: 3x3 matrix from frame `ref`} of the flat board in box, and how many were found by looking.
    busy(t): pixels with credits on them. BOARD gives the place, the picture corrects it by a few pixels."""
    x, y, w, h = box
    pad = 9  # the board's frame, a sharper thing to hold on to than the picture on it
    x0, y0 = max(0, x - pad), y - pad
    part = gray[ref][y0:y + h + pad, x0:x + w + pad]
    corners = np.array([[x, y, 1], [x + w, y, 1], [x + w, y + h, 1], [x, y + h, 1]], float).T
    keys, stop = sorted(BOARD), (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-5)
    times = np.arange(keys[0], keys[-1] + 1)
    left, right, top, bottom = (np.interp(times, keys, [BOARD[k][i] for k in keys]) for i in range(4))
    l0, r0, t0, b0 = BOARD[ref]
    guess, off = [], np.full((len(times), 6), np.nan)
    for i, t in enumerate(times):
        sx, sy = (right[i] - left[i]) / (r0 - l0), (bottom[i] - top[i]) / (b0 - t0)
        guess.append(np.array([[sx, 0, right[i] - sx * r0], [0, sy, top[i] - sy * t0]]))
        here = guess[-1] + np.array([[0, 0, guess[-1][0] @ [x0, y0, 0]], [0, 0, guess[-1][1] @ [x0, y0, 0]]])
        try:
            score, new = cv2.findTransformECC(part, gray[t], here.astype(np.float32), cv2.MOTION_AFFINE, stop,
                                              (~busy(t)).astype(np.uint8), 3)
        except cv2.error:
            continue
        new = new - np.array([[0, 0, new[0] @ [x0, y0, 0]], [0, 0, new[1] @ [x0, y0, 0]]])
        if score > 0.75 and np.abs((new - guess[-1]) @ corners).max() < 7:
            off[i] = (new - guess[-1]).ravel()
    good = np.nonzero(~np.isnan(off[:, 0]))[0]
    for c in range(6):  # no jumps: a smooth correction, carried over the frames where the credits hide the board
        off[:, c] = cv2.GaussianBlur(np.interp(np.arange(len(times)), good, off[good, c])[None], (0, 0), 1.5,
                                     borderType=cv2.BORDER_REPLICATE)[0]
    return {int(t): np.vstack([g + o.reshape(2, 3), [0, 0, 1]]) for t, g, o in zip(times, guess, off)}, len(good)


def board(rgb, box, text):
    """(the board as it is, with the English instead, where they differ 0-1) for the frame the row names."""
    x, y, w, h = box
    # the kana are thin outlines, darker or redder than the picture they lie on
    flat = rgb.astype(np.float32)
    line = cv2.morphologyEx(flat[..., 1], cv2.MORPH_BLACKHAT, np.ones((5, 5), np.uint8)) > 9
    old = np.zeros((H, W), bool)
    old[y:y + h, x:x + w] = line[y:y + h, x:x + w]
    clean = cv2.inpaint(rgb.copy(), grow(old, 1).astype(np.uint8), 3, cv2.INPAINT_TELEA).astype(np.float32)
    ink, edge = draw(text, "board", "c", (x, y + h // 2 - 6, w, h))
    colour = np.percentile(flat[old], 25, 0)
    new = clean * (1 - edge[..., None] * 0.6) + 255 * edge[..., None] * 0.6
    new = new * (1 - ink[..., None]) + colour * 0.8 * ink[..., None]
    area = cv2.GaussianBlur(grow(old | (edge > 0.05), 2).astype(np.float32), (0, 0), 0.8)
    return flat, new, area


def set_board(rgb, mask, layer):
    """Lay the English board into one frame; credits stay on top of it. (picture, mask still to heal, changed)"""
    m, old, new, area, keep = layer
    scale = np.sqrt(abs(np.linalg.det(m[:2, :2])))
    if scale < 0.9:
        old, new = (cv2.GaussianBlur(p, (0, 0), 0.4 / scale) for p in (old, new))
    old, new, area = (cv2.warpPerspective(p.astype(np.float32), m, (W, H)) for p in (old, new, area))
    area = np.where(keep, 0, area)
    fit = (area > 0.3) & ~mask
    pic = rgb.astype(np.float32)
    if fit.sum() > 60:  # as bright as the board is in this frame, and as faint while the scene dissolves
        for c in range(3):
            gain, base = np.polyfit(old[fit, c], pic[fit, c], 1)
            new[..., c] = new[..., c] * np.clip(gain, 0, 1.3) + (base if 0 <= gain <= 1.3 else pic[fit, c].mean() - old[fit, c].mean() * np.clip(gain, 0, 1.3))
    pic = pic * (1 - area[..., None]) + new * area[..., None]
    return pic.clip(0, 255).astype(np.uint8), mask & (area < 0.5), area > 0.02


def roll_mask(gray, rows):
    """The letters of the rows that get replaced, on the unrolled staff roll, and the letters that stay."""
    top, end = ROLL_BAND
    total, seen = np.zeros((offset(ROLL_STOP) + H, W), np.float32), np.full((offset(ROLL_STOP) + H, 1), 1e-6, np.float32)
    for t in range(60, ROLL_STOP):
        total[offset(t) + top:offset(t) + end] += strokes(gray[t])[top:end]
        seen[offset(t) + top:offset(t) + end] += 1
    ink, out = total / seen > 40, np.zeros(total.shape, bool)
    for x, y, w, h in rows:
        out[y:y + h, x:x + w] = ink[y:y + h, x:x + w]
    return grow(out, 3), grow(ink & ~grow(out, 3), 2)


def plan(gray, cues):
    """{frame: [(healing 0-1, ink, outline, opacity)]}, {frame: (homography of the board, letters that stay)}"""
    jobs, boards, rolls = {}, {}, [c for c in cues if c[0] == "roll"]
    for frame, box, style, anchor, text in cues:
        if frame != "roll" and style != "board":
            rolls_in = frame.endswith("r")
            mask, alpha = follow(gray, frame.rstrip("r"), box, style == "sub")
            ink, edge = draw(text, style, anchor, box)
            print(f"  {frame:>19} {min(alpha)}-{max(alpha)} {text}")
            for t, a in alpha.items():
                if not (rolls_in and t < CARD_STOP):
                    # how much to heal. Measured fades miss the faintest letters, so not below 70%; times by hand do not
                    jobs.setdefault(t, []).append((mask * min(1, 5 * a if ":" in frame else 0.7 + 3 * a), ink, edge, a))
            for t in range(CARD_STOP - 1, 0, -1) if rolls_in else ():
                down = offset(CARD_STOP - t)
                if down > ROLL_BAND[1] - box[1]:
                    break
                moved = [np.zeros_like(p) for p in (mask, ink, edge)]
                for new, p in zip(moved, (mask, ink, edge)):
                    new[down:ROLL_BAND[1]] = p[:ROLL_BAND[1] - down]
                jobs.setdefault(t, []).append((*moved, 1.0))
    if rolls:
        mask, stays = roll_mask(gray, [c[1] for c in rolls])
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
        for frame, box, style, *_ in cues:
            if style == "board":
                seen, found = track(gray, int(frame), box, lambda t: (mask | stays)[offset(t):offset(t) + H])
                print(f"  board: found in {found} of {len(seen)} frames")
                boards = {t: (seen.get(t), stays[offset(t):offset(t) + H] & window) for t in {*jobs, *seen} if t < ROLL_STOP}
                for t in seen:
                    jobs.setdefault(t, [])
    return jobs, boards


def _gray(data):
    return bs3.Frame(data).rgb().min(-1)


def _paint(job):
    data, room, layers, sign = job
    f = bs3.Frame(data)
    rgb = f.rgb()
    mask = np.any([m > 0 for m, *_ in layers], 0) if layers else np.zeros((H, W), bool)
    laid = stay = np.zeros((H, W), bool)
    if sign:
        stay = grow(sign[-1], 1)
        if sign[0] is not None:
            rgb, mask, laid = set_board(rgb, mask, sign)
    lit = np.nonzero(np.percentile(rgb.max(-1), 95, 1) > 16)[0]  # not the median: the last scene is mostly black
    top, end = (lit[0], lit[-1] + 1) if len(lit) and lit[0] < 40 and lit[-1] > 190 else (0, H)
    pic = np.where(mask[..., None], 0, rgb).astype(np.float32)  # in a letterboxed picture the black must not bleed in
    # letters that stay must not bleed in either
    pic[top:end] = cv2.inpaint(rgb[top:end].copy(), (mask | stay)[top:end].astype(np.uint8), 4, cv2.INPAINT_TELEA)
    # letters almost gone: healing would show more than they do
    much = np.max([m * mask for m, *_ in layers] or [mask], 0)[..., None]
    pic = rgb * (1 - much) + pic * much
    touched = mask | laid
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
    jobs, boards = plan(gray, cues)
    del gray
    todo = sorted(jobs)
    for frame, box, style, _, text in cues:
        if style == "board":
            pictures = board(bs3.Frame(frame_bytes(data, frames[order[int(frame)]])).rgb(), box, text)
            boards = {t: (m, *pictures, keep) for t, (m, keep) in boards.items()}
    work = ((frame_bytes(data, frames[order[t]]), len(frames[order[t]]) * BODY, jobs[t], boards.get(t)) for t in todo)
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
