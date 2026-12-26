"""gfx.py: text drawn as graphics, redrawn in English over the original textures (gfx/labels.tsv).

    python -X utf8 tools/gfx.py [NAME ...]    preview: work/gfx/out/NAME.png (3x, original above English)
    build.py calls apply(tree): every listed copy of a texture gets the same pixels, same size, in place.

labels.tsv: `@ name<TAB>FILE:hexoffset ...` opens a texture (one TIM, all its copies); then one row per label:
x,y,w,h <TAB> CLUT row (4bpp) <TAB> clear <TAB> style <TAB> text. `|` breaks lines. The rect must hold the whole Japanese label;
nothing outside it changes. clear: `flat` = the commonest colour of the rect's rim, `black` = the darkest, `=N` = palette entry N, `light`/`dark`/`pink` = only pixels of that
kind, filled in from their neighbours, `keep` = draw on top.
Colours are snapped to the palette entries the rect already used, so every palette the game puts on it still works.
"""
import functools
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import fonts

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "gfx/labels.tsv"
ROUND, BLACK, BRUSH = "MPLUSRounded1c-Bold", "MPLUSRounded1c-Black", "KaushanScript-Regular"
WHITE = (248, 248, 248)
SCALE = 4  # letters are drawn 4x and scaled down

# name: font, letter height in px (capitals), fill (one colour, or top and bottom), then outline=(px, colour),
# shadow=colour, blur=px (a soft copy of the letters instead of the letters), glow=(px, colour), skew, align
STYLES = {
    "command": dict(font=ROUND, cap=10, fill=WHITE, outline=(1, (56, 56, 56))),
    "popup": dict(pixel="big", fill=WHITE, around=(80, 0, 0)),
    "up": dict(pixel="big", fill=WHITE, around=(0, 72, 32), align="left"),
    "down": dict(pixel="big", fill=WHITE, around=(80, 0, 0), align="left"),
    "support": dict(pixel="small", fill=WHITE, shadow=(120, 64, 32)),
    "support4": dict(pixel="small", fill=(248, 240, 192), shadow=(112, 112, 88)),
    "green": dict(pixel="small", fill=(96, 240, 152), around=(16, 88, 48)),
    "legend": dict(pixel="small", fill=WHITE, around=(64, 0, 0), align="left"),
    "calendar": dict(pixel="big", fill=WHITE, shadow=(0, 0, 0)),
    "row_front": dict(pixel="big", fill=(0, 0, 0)),
    "row": dict(pixel="big", fill=WHITE),
    "next": dict(font=ROUND, cap=10, fill=(248, 88, 48), outline=(1, (56, 40, 40)), align="left"),
    "town": dict(font=ROUND, cap=10, fill=(88, 232, 48), outline=(1, (40, 56, 40)), align="left"),
    "previous": dict(font=ROUND, cap=10, fill=(96, 152, 248), outline=(1, (40, 40, 56)), align="left"),
    "stage": dict(font=BLACK, cap=9, fill=WHITE),
    "icon": dict(icon=True, fill=WHITE),
    "support4_icon": dict(icon=True, fill=(248, 240, 192), shadow=(112, 112, 88)),
    "plate": dict(icon=True, fill=(248, 200, 96), shadow=(48, 16, 0)),
    "pointer": dict(icon=True, fill=WHITE, shadow=(48, 16, 40)),
    "caption": dict(font=ROUND, cap=8, fill=WHITE),
    "awards": dict(font=BLACK, cap=21, fill=((248, 224, 48), (248, 144, 32)), outline=(2, (112, 40, 0))),
    "winner": dict(font=BLACK, cap=16, fill=WHITE),
    "winner_red": dict(font=BLACK, cap=16, fill=(248, 40, 16), blur=2),
    "winner_gold": dict(font=BLACK, cap=16, fill=(248, 192, 16), blur=2),
    "winner_blue": dict(font=BLACK, cap=16, fill=(16, 224, 248), blur=2),
    "place": dict(font=BLACK, cap=13, fill=(248, 48, 24), outline=(1, (232, 216, 208))),
    "rank": dict(font=BLACK, cap=9, fill=(248, 64, 24)),
    "cup": dict(font=ROUND, cap=11, fill=((248, 248, 248), (200, 224, 240))),
    "cup_blue": dict(font=ROUND, cap=11, fill=(80, 96, 248), blur=2),
    "cup_green": dict(font=ROUND, cap=11, fill=(40, 184, 96), blur=2),
    "cup_gold": dict(font=ROUND, cap=11, fill=(240, 176, 56), blur=2),
    "cup_pink": dict(font=ROUND, cap=11, fill=(248, 72, 200), blur=2),
    "round": dict(font=BLACK, cap=14, fill=(248, 240, 248)),
    "round_glow": dict(font=BLACK, cap=14, fill=(120, 32, 248), blur=2),
    "red_glow": dict(font=BLACK, cap=15, fill=(248, 200, 216), glow=(3, (208, 32, 64))),
    "yellow_glow": dict(font=BLACK, cap=15, fill=(248, 248, 200), glow=(3, (176, 176, 32))),
    "blue_glow": dict(font=BLACK, cap=15, fill=(200, 224, 248), glow=(3, (32, 64, 208))),
    "violet_glow": dict(font=BLACK, cap=15, fill=(240, 200, 248), glow=(3, (160, 32, 208))),
    "mute": dict(font=BLACK, cap=10, fill=(248, 216, 248), glow=(2, (144, 32, 232))),
    "death": dict(font=BLACK, cap=38, fill=WHITE, glow=(7, (16, 96, 232))),
    "sneeze": dict(font=ROUND, cap=26, fill=WHITE),
    "danger": dict(font=BLACK, cap=18, fill=(248, 0, 0)),
    "farewell": dict(font=ROUND, cap=9, fill=WHITE),
    "tan": dict(font=BLACK, cap=12, fill=(224, 200, 144), glow=(2, (112, 80, 32))),
    "blood": dict(font=BRUSH, cap=30, fill=(248, 0, 0)),
    "dummy": dict(font=BLACK, cap=28, fill=(0, 248, 248)),
    "wood": dict(font=BLACK, cap=30, fill=((208, 152, 104), (128, 72, 48)), outline=(2, (72, 40, 24))),
    "ball": dict(font=BRUSH, cap=8, fill=(224, 224, 224), skew=0.1),
    "ball_faint": dict(font=BRUSH, cap=8, fill=(104, 104, 104), skew=0.1),
    "hand": dict(font=BRUSH, cap=24, fill=WHITE),
    "ink": dict(font=BRUSH, cap=13, fill=(16, 16, 16)),
    "sign": dict(font=BLACK, cap=8, fill=(216, 56, 104)),
}

# drawn by hand: pictures for the terrain compass, whose tiles are too small for a word, and two words that need
# narrower letters than the fonts have
ICONS = {
    "guard": ".##...................#/#..#..................#/#....#..#..##..#.#..###/#.##.#..#....#.##..#..#"
             "/#..#.#..#..###.#...#..#/#..#.#..#.#..#.#...#..#/.###..###..###.#....###",
    "moncom": "#...#..##..#..#/##.##.#..#.##.#/#.#.#.#..#.#.##/#...#.#..#.#..#/#...#..##..#..#/..............."
              "/.##...##..#...#/#..#.#..#.##.##/#....#..#.#.#.#/#..#.#..#.#...#/.##...##..#...#",
    "guess": ".###.#..#.####..###..###/#....#..#.#....#....#.../#.##.#..#.###...##...##./#..#.#..#.#.......#....#"
             "/.###..##..####.###..###.",
    "forest": "....##..../...####.../..######../...####.../..######../.########./##########/....##..../....##..../....##....",
    "cave": "..######../.########./###....###/##......##/##......##/##......##/##......##/##......##/##......##/##......##",
    "ruins": ".########./.########./..#....#../..#....#../..#....#../..#....#../..#....#../..#....#../.########./##########",
    "swamp": ".......#../.#..#..#../.#..#..#../.#..#.##../.##.#.#.../..#.#.#.../..#.#.#.../##########/.........."
             "/.########.",
    "ice": "....##..../.#..##..#./..#.##.#../...####.../##########/##########/...####.../..#.##.#../.#..##..#./....##....",
    "sea": "........../..##...##./.#..#.#..#/#....#..../........../..##...##./.#..#.#..#/#....#..../........../..........",
}


def rgb(v):
    return (v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3


class Tim:
    """A 4bpp or 8bpp TIM inside `data`: .px is its index array, .clut the palette rows."""

    def __init__(self, data, at):
        magic, flags = struct.unpack_from("<II", data, at)
        assert magic == 0x10 and flags in (8, 9), f"no 4/8bpp TIM at {at:x}"
        size, _, _, cw, ch = struct.unpack_from("<IHHHH", data, at + 8)
        colours = struct.unpack_from(f"<{cw * ch}H", data, at + 20)
        self.four = flags == 8
        step = 16 if self.four else 256
        self.clut = [np.array([rgb(v) for v in colours[i:i + step]], float) for i in range(0, len(colours), step)]
        block = at + 8 + size
        _, _, _, words, h = struct.unpack_from("<IHHHH", data, block)
        self.at, self.size = block + 12, words * 2 * h
        raw = np.frombuffer(bytes(data[self.at:self.at + self.size]), np.uint8)
        if self.four:
            raw = np.stack([raw & 15, raw >> 4], 1).reshape(-1)
        self.px = raw.reshape(h, -1).copy()

    def pack(self):
        flat = self.px.reshape(-1)
        return (flat[0::2] | flat[1::2] << 4 if self.four else flat).astype(np.uint8).tobytes()

    def image(self, row=0):
        return Image.fromarray(self.clut[row][self.px].astype(np.uint8))


def pixel_text(text, small, g):
    """Mask of a line in the project's pixel font."""
    rows = 8 if small else 10
    cells = [fonts.small_rows(g, c) if small else g[c] for c in text]
    out = np.zeros((rows, sum(w + 1 for w, _ in cells)), bool)
    x = 0
    for w, bits in cells:
        out[:, x:x + w] = np.array(bits)[:rows]
        x += w + 1
    used = np.flatnonzero(out.any(1))
    return out[used[0]:, :-1] if len(used) else out


@functools.lru_cache
def typeface(name, cap):
    """The font at the size where its capitals are `cap` px high."""
    path = str(ROOT / f"fonts/{name}.ttf")
    basic = ImageFont.Layout.BASIC  # the same pixels on machines with and without raqm
    box = ImageFont.truetype(path, 1000, layout_engine=basic).getbbox("H")
    return ImageFont.truetype(path, round(1000 * cap / (box[3] - box[1])), layout_engine=basic)


def ttf_mask(line, st, width):
    """(alpha 0..1 of a line, squeezed to `width` when it is longer), capitals' height st["cap"]."""
    font = typeface(st["font"], st["cap"] * SCALE)
    x0, y0, x1, y1 = font.getbbox(line)
    top, bottom = font.getbbox("H")[1::2]
    pad, side = 8 * SCALE, 40 * SCALE
    im = Image.new("L", (x1 - x0 + 2 * side, bottom - top + 2 * pad))
    ImageDraw.Draw(im).text((side - x0, pad - top), line, fill=255, font=font)
    if st.get("skew"):
        im = im.rotate(degrees(st["skew"]), Image.BICUBIC)
    w = min(x1 - x0, width * SCALE) / SCALE
    w = max(1, round(w))
    full = (w + 16, st["cap"] + 16)
    margin = 8 * (x1 - x0) / w  # 8 px of the result, before squeezing
    if margin > side:
        raise ValueError(f"{line!r} is far too long")
    box = (side - margin, 0, side + x1 - x0 + margin, im.height)
    return np.asarray(im.resize(full, Image.LANCZOS, box=box), float) / 255


def degrees(slope):
    return slope * 57.3


def soften(mask, px):
    im = Image.fromarray((mask * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(px)), float) / 255


def grow(mask, px):
    im = Image.fromarray((mask * 255).astype(np.uint8))
    for _ in range(px):
        im = im.filter(ImageFilter.MaxFilter(3))
    return np.asarray(im, float) / 255


def layers(text, st, w, h):
    """[(alpha h x w, colour or h x w x 3)] back to front."""
    line_list = text.split("|")
    slot = h / len(line_list)
    mask = np.zeros((h, w))
    rim = max(st.get("outline", (0,))[0], st.get("blur", 0), st.get("glow", (0,))[0], 1 if "around" in st else 0)
    fill = np.zeros((h, w, 3))
    for n, line in enumerate(line_list):
        if "icon" in st:
            m, pad = np.array([[c == "#" for c in r] for r in ICONS[line].split("/")], float), 0
        elif "pixel" in st:
            m, pad = pixel_text(line, st["pixel"] == "small", fonts.glyphs()).astype(float), 0
        else:
            m, pad = ttf_mask(line, st, w - 2 * rim), 8
        cap = 7 if st.get("pixel") == "small" else 8 if st.get("pixel") else m.shape[0] - 2 * pad
        tw = m.shape[1] - 2 * pad
        if tw + (2 if "around" in st else 0) > w or cap > slot:
            raise ValueError(f"{line!r}: {tw}x{cap} px, the rect has {w}x{slot:.0f}")
        x = rim if st.get("align") == "left" else (w - tw) // 2
        y = round(n * slot + (slot - cap) / 2)
        for yy in range(m.shape[0]):
            for xx in range(m.shape[1]):
                ty, tx = y - pad + yy, x - pad + xx
                if m[yy, xx] and 0 <= ty < h and 0 <= tx < w:
                    mask[ty, tx] = max(mask[ty, tx], m[yy, xx])
        top, low = st["fill"] if isinstance(st["fill"][0], tuple) else (st["fill"], st["fill"])
        for yy in range(h):
            k = min(max((yy - y) / max(cap - 1, 1), 0), 1)
            if n * slot <= yy < (n + 1) * slot:
                fill[yy] = [a + (b - a) * k for a, b in zip(top, low)]
    if "blur" in st:
        soft = np.clip(soften(grow(mask, st["blur"] - 1), st["blur"] * 0.7) * 1.3, 0, 1)
        return [(soft, fill)]
    out = []
    if "glow" in st:
        px, colour = st["glow"]
        out.append((np.clip(soften(grow(mask, max(1, px // 2)), px / 2) * 1.2, 0, 1), np.array(colour, float)))
    if "outline" in st:
        out.append((grow(mask, st["outline"][0]), np.array(st["outline"][1], float)))
    if "around" in st:
        out.append((grow(mask, 1), np.array(st["around"], float)))
    if "shadow" in st:
        low = np.zeros_like(mask)
        low[1:, 1:] = mask[:-1, :-1]
        out.append((low, np.array(st["shadow"], float)))
    return out + [(mask, fill)]


def lettering(area, kind):
    """True where the original letters are, for the clear modes that keep the artwork."""
    r, g, b = area[..., 0], area[..., 1], area[..., 2]
    if kind == "pink":
        hit = (r > 170) & (r - g > 60) & (b > g)
    else:
        lum = area.mean(-1)
        soft = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.MedianFilter(9)), float)
        hit = lum - soft > 14 if kind == "light" else soft - lum > 14
    return grow(hit.astype(float), 1) > 0


def heal(area, hole):
    """Fill the hole from its edge inward."""
    area, hole = area.copy(), hole.copy()
    while hole.any() and not hole.all():
        known = np.pad(~hole, 1)
        value = np.pad(area, ((1, 1), (1, 1), (0, 0)))
        near = [(y, x) for y in (-1, 0, 1) for x in (-1, 0, 1) if y or x]
        count = sum(np.roll(known, s, (0, 1)) for s in near)[1:-1, 1:-1]
        total = sum(np.roll(value * known[..., None], s, (0, 1)) for s in near)[1:-1, 1:-1]
        ring = hole & (count > 0)
        area[ring] = total[ring] / count[ring][:, None]
        hole &= ~ring
    return area


def draw(tim, rect, row, clear, style, text):
    x, y, w, h = rect
    old = tim.px[y:y + h, x:x + w]
    assert old.shape == (h, w), f"rect {rect} leaves the texture"
    pal = tim.clut[row]
    used = np.array(sorted(set(old.reshape(-1).tolist())))
    was = pal[old]
    flat = clear in ("flat", "black") or clear.startswith("=")
    if flat:
        rim = np.concatenate([old[0], old[-1], old[:, 0], old[:, -1]])  # the inside may be mostly letters
        paper = Counter(rim.tolist()).most_common(1)[0][0]
        if clear == "black":
            paper = min(used.tolist(), key=lambda i: pal[i].sum())
        elif clear != "flat":
            paper = int(clear[1:])
        base = np.full_like(old, paper)
        new = pal[base]
    else:
        new = was if clear == "keep" else heal(was, lettering(was, clear))
        base = old
    same = np.abs(new - was).sum(-1) == 0 if not flat else np.ones((h, w), bool)
    drawn = new
    if text:
        for alpha, colour in layers(text, STYLES[style], w, h):
            drawn = drawn * (1 - alpha[..., None]) + colour * alpha[..., None]
    touched = np.abs(drawn - new).sum(-1) > 24
    near = used[((drawn[:, :, None] - pal[used][None, None]) ** 2).sum(-1).argmin(-1)]
    tim.px[y:y + h, x:x + w] = np.where(touched | ~same, near, base)


def load():
    """[(name, [(file, offset)], [(rect, row, clear, style, text)])]"""
    out = []
    for n, line in enumerate(LABELS.read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        cells = line.split("\t")
        if cells[0].startswith("@ "):
            places = [(f, int(o, 16)) for f, o in (p.split(":") for p in cells[1].split())]
            out.append((cells[0][2:], places, []))
            continue
        assert len(cells) == 5, f"labels.tsv line {n}: {len(cells)} columns"
        rect = tuple(int(v) for v in cells[0].split(","))
        text = "" if cells[4] == "-" else cells[4]
        out[-1][2].append((rect, int(cells[1]), cells[2], cells[3], text))
    return out


def redraw(data, at, rows):
    tim = Tim(data, at)
    for rect, row, clear, style, text in rows:
        try:
            draw(tim, rect, row, clear, style, text)
        except ValueError as e:
            raise ValueError(f"{rect}: {e}") from None
    return tim


def apply(tree):
    """Write every redrawn texture into the extracted disc tree, in place."""
    files, done = {}, {}
    for name, places, rows in load():
        for f, at in places:
            data = files.setdefault(f, bytearray((Path(tree) / f).read_bytes()))
            key = (bytes(data[at:at + 8 + 0x20C]), hash(bytes(data[at:at + 0x14000])), name)
            if key not in done:
                tim = redraw(data, at, rows)
                done[key] = tim.at - at, tim.pack()
            skip, px = done[key]
            data[at + skip:at + skip + len(px)] = px
    for f, data in files.items():
        (Path(tree) / f).write_bytes(data)
    return len(files)


def main(names):
    out = ROOT / "work/gfx/out"
    out.mkdir(parents=True, exist_ok=True)
    cache = {}
    for name, places, rows in load():
        if names and name not in names or not rows:
            continue
        f, at = places[0]
        data = cache.setdefault(f, (ROOT / "work/disc/tree" / f).read_bytes())
        before, after = Tim(data, at), redraw(data, at, rows)
        strips = []
        for rect, row, *_ in rows:
            x, y, w, h = rect
            x0, y0 = max(0, x - 4), max(0, y - 4)
            box = (x0, y0, min(before.px.shape[1], x + w + 4), min(before.px.shape[0], y + h + 4))
            pair = [t.image(row).crop(box) for t in (before, after)]
            im = Image.new("RGB", (pair[0].width, pair[0].height * 2 + 2), (255, 0, 255))
            im.paste(pair[0], (0, 0))
            im.paste(pair[1], (0, pair[0].height + 2))
            strips.append(im.resize((im.width * 3, im.height * 3), Image.NEAREST))
        sheet, x, y, tall = Image.new("RGB", (1200, 3000), (90, 0, 90)), 0, 0, 0
        for im in strips:
            if x + im.width > 1200 and x:
                x, y, tall = 0, y + tall + 6, 0
            sheet.paste(im, (x, y))
            x, tall = x + im.width + 6, max(tall, im.height)
        sheet.crop((0, 0, 1200, y + tall)).save(out / f"{name}.png")
        print(f"{name}: {len(rows)} labels, {out / f'{name}.png'}")


if __name__ == "__main__":
    main(sys.argv[1:])
