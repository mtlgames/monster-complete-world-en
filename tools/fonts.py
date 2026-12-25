"""fonts.py: fonts/en.txt -> the tables asm/text.asm includes, and the 8x8 letters in the menu atlas.

`python -X utf8 tools/fonts.py OUT.png "text"` renders a line for a look.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATLAS = 0x9A2840  # TIM 1559 in SBAT_CHR.DAT: 4bpp 256x256, letters and katakana from y = 208
SMALL_TILES = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ" "abcdefghijklmnopqrstuvwxyz" "0123456789.,'!?-:/()&+%\"=*")
SMALL_TOP = 224  # over the katakana; the row at 248 keeps its symbols
ALIAS = {"\x7f": '"'}  # a quote for CSV text, where 0x22 ends the field


def glyphs():
    """{char: (width, [10 rows as bit lists, left first])}"""
    out = {}
    for line in (ROOT / "fonts/en.txt").read_text(encoding="utf-8").splitlines():
        name, _, body = line.partition(" ")
        if name == "#" and not set(body) <= set("./#"):
            continue  # a comment
        if not name:
            continue
        rows = body.split("/")
        width = len(rows[0])
        assert all(len(r) == width for r in rows) and len(rows) <= 10 and 1 <= width <= 7, name
        rows += ["." * width] * (10 - len(rows))
        out[" " if name == "SP" else name] = (width, [[c == "#" for c in r] for r in rows])
    missing = [chr(c) for c in range(0x20, 0x7F) if chr(c) not in out]
    assert not missing, f"no glyph for {missing}"
    for a, b in ALIAS.items():
        out[a] = out[b]
    return out


def advance(ch, g=None):
    return (g or glyphs())[ch][0] + 1


def font_bin(g):
    """96 entries from 0x20: width, then 11 rows (bit 7 = left column); the letters sit on rows 1-10."""
    out = bytearray()
    for c in range(0x20, 0x80):
        width, rows = g[chr(c)]
        out += bytes([width, 0] + [sum(b << (7 - i) for i, b in enumerate(r)) for r in rows])
    return bytes(out)


def small_rows(g, ch):
    """The 8-row version: capitals lose one repeated row, a descender keeps its last row."""
    width, rows = g[ch]
    body, tail = rows[:8], [r for r in rows[8:] if any(r)]
    drop = next((i for i in (5, 4, 3, 2, 1) if body[i] == body[i + 1]), 5)
    body = body[:drop] + body[drop + 1:]
    return width, body + [tail[-1] if tail else [False] * width]


def small_bin(g):
    """96 entries from 0x20: u, v (0 = nothing to draw), advance, 0."""
    out = bytearray()
    for c in range(0x20, 0x80):
        ch = ALIAS.get(chr(c), chr(c))
        if ch == " ":
            out += bytes([0, 0, 4, 0])
            continue
        i = SMALL_TILES.index(ch if ch in SMALL_TILES else "?")
        out += bytes([i % 26 * 8, SMALL_TOP + i // 26 * 8, 6 if ch.isdigit() else g[SMALL_TILES[i]][0] + 1, 0])
    return bytes(out)


def patch_atlas(data, g):
    """Draw the small letters over the katakana tiles of the atlas in SBAT_CHR.DAT (bytearray, in place)."""
    assert struct.unpack_from("<II", data, ATLAS) == (0x10, 8), "menu atlas moved"
    clut = struct.unpack_from("<I", data, ATLAS + 8)[0]
    size, _, _, words, height = struct.unpack_from("<IHHHH", data, ATLAS + 8 + clut)
    assert (words, height) == (64, 256)
    px = ATLAS + 8 + clut + 12

    def get(x, y):
        b = data[px + y * 128 + x // 2]
        return b >> 4 if x & 1 else b & 15

    def put(x, y, v):
        at = px + y * 128 + x // 2
        data[at] = data[at] & 0x0F | v << 4 if x & 1 else data[at] & 0xF0 | v

    # ink and shadow as the old letters use them: the two colours of the "A" at (8, 208)
    count = {}
    for y in range(208, 216):
        for x in range(8, 208):
            count[get(x, y)] = count.get(get(x, y), 0) + 1
    blank, *rest = sorted(count, key=count.get, reverse=True)
    ink, shadow = rest[0], rest[1]
    assert len(SMALL_TILES) == 78
    for i, ch in enumerate(SMALL_TILES):
        ox, oy = i % 26 * 8, SMALL_TOP + i // 26 * 8
        width, rows = small_rows(g, ch)
        on = {(x, y) for y, r in enumerate(rows) for x, b in enumerate(r) if b}
        for y in range(8):
            for x in range(8):
                put(ox + x, oy + y, ink if (x, y) in on else shadow if (x - 1, y - 1) in on else blank)
    return ink, shadow, blank


if __name__ == "__main__":
    from PIL import Image

    g = glyphs()
    x, im = 4, Image.new("L", (320, 32))
    for ch in sys.argv[2]:
        for y, r in enumerate(g[ch][1]):
            for i, b in enumerate(r):
                if b:
                    im.putpixel((x + i, y + 4), 255)
        for y, r in enumerate(small_rows(g, ch)[1]):
            for i, b in enumerate(r):
                if b:
                    im.putpixel((x + i, y + 18), 255)
        x += g[ch][0] + 1
    im.resize((1280, 128), 0).save(sys.argv[1])
