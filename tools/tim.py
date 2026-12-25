"""tim.py OUT [tree]: render every distinct TIM of the disc into numbered contact sheets for the graphics survey.

OUT/sheetNNN.png + OUT/index.tsv (number, file, offset, bpp, width, height, VRAM x, VRAM y, copies).
Also rows 'raw' TIMs that fail the header check are not listed: this finds standard TIMs only.
"""
import hashlib
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

BPP = {0x00: 4, 0x08: 4, 0x01: 8, 0x09: 8, 0x02: 16}


def rgb(v):
    return ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3)


def parse(d, at):
    """(image, info) for a TIM at `at`, or None."""
    if at + 20 > len(d):
        return None
    flags = struct.unpack_from("<I", d, at + 4)[0]
    if flags not in BPP:
        return None
    bpp, p, pal = BPP[flags], at + 8, None
    if flags & 8:
        n, _, _, cw, ch = struct.unpack_from("<IHHHH", d, p)
        if not (0 < cw <= 256 and 0 < ch <= 512 and n == 12 + cw * ch * 2):
            return None
        pal = [rgb(v) for v in struct.unpack_from(f"<{min(cw, 256)}H", d, p + 12)]
        p += n
    elif bpp != 16:
        return None
    if p + 12 > len(d):
        return None
    n, x, y, wh, h = struct.unpack_from("<IHHHH", d, p)
    if not (0 < wh <= 1024 and 0 < h <= 512 and n == 12 + wh * h * 2 and p + n <= len(d)):
        return None
    w = wh * 16 // bpp
    px = d[p + 12:p + n]
    if bpp == 16:
        im = Image.new("RGB", (w, h))
        im.putdata([rgb(v) for v in struct.unpack(f"<{w * h}H", px)])
    else:
        if bpp == 4:
            px = bytes(v for b in px for v in (b & 15, b >> 4))
        im = Image.frombytes("P", (w, h), px)
        flat = [c for col in pal for c in col]
        im.putpalette(flat + [0] * (768 - len(flat)))
        im = im.convert("RGB")
    return im, (bpp, w, h, x, y, p + n - at)


def scan(d):
    at = d.find(b"\x10\x00\x00\x00")
    while at >= 0:
        got = parse(d, at) if at % 4 == 0 else None
        if got:
            yield at, got[0], got[1]
        at = d.find(b"\x10\x00\x00\x00", at + (got[1][5] if got else 1))


def main(out, tree="work/disc/tree"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    seen, rows = {}, []
    for f in sorted(Path(tree).rglob("*")):
        if not f.is_file() or f.suffix == ".STR" or f.name == "DUMMY.DAT":
            continue
        for at, im, info in scan(f.read_bytes()):
            key = hashlib.sha1(im.tobytes() + bytes(str(im.size), "ascii")).digest()
            if key in seen:
                rows[seen[key]][-1] += 1
                continue
            seen[key] = len(rows)
            rows.append([len(rows), f.name, f"{at:x}", *info[:5], im, 1])
    sheet, x, y, row_h, n = None, 0, 0, 0, 0
    W = H = 1024
    for r in rows:
        im = r[8]
        (out / "png").mkdir(exist_ok=True)
        im.save(out / "png" / f"{r[0]:04}.png")
        cw, ch = max(im.width, 40), im.height + 11
        if sheet and x + cw > W:
            x, y, row_h = 0, y + row_h + 2, 0
        if not sheet or y + ch > H:
            if sheet:
                sheet.save(out / f"sheet{n:03}.png")
                n += 1
            sheet = Image.new("RGB", (W, H), (90, 0, 90))
            draw = ImageDraw.Draw(sheet)
            x, y, row_h = 0, 0, 0
        draw.text((x, y), str(r[0]), fill=(255, 255, 0))
        sheet.paste(im, (x, y + 11))
        x, row_h = x + cw + 2, max(row_h, ch)
    if sheet:
        sheet.save(out / f"sheet{n:03}.png")
    with open(out / "index.tsv", "w", encoding="utf-8") as t:
        for r in rows:
            t.write("\t".join(map(str, r[:8] + r[9:])) + "\n")
    print(f"{len(rows)} distinct TIMs, {n + 1 if sheet else 0} sheets")


if __name__ == "__main__":
    if sys.argv[1:] == []:
        sys.exit(__doc__)
    main(*sys.argv[1:])
