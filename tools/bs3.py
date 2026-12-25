"""bs3.py: PlayStation movie frames ("BS" version 3): read one, change some 16x16 blocks, write it back.

Blocks nobody touches keep their coefficients exactly, so repainting a subtitle costs no quality anywhere else.
Checked against ffmpeg's decoder in tests/test_movie.py.
"""
import struct

import numpy as np

# (run, level) -> code without its sign bit: the MPEG-1 table B.14
_AC = """11 0 1|011 1 1|0100 0 2|0101 2 1|00101 0 3|00111 3 1|00110 4 1|000110 1 2|000111 5 1|000101 6 1|000100 7 1
0000110 0 4|0000100 2 2|0000111 8 1|0000101 9 1|00100110 0 5|00100001 0 6|00100101 1 3|00100100 3 2|00100111 10 1
00100011 11 1|00100010 12 1|00100000 13 1|0000001010 0 7|0000001100 1 4|0000001011 2 3|0000001111 4 2|0000001001 5 2
0000001110 14 1|0000001101 15 1|0000001000 16 1|000000011101 0 8|000000011000 0 9|000000010011 0 10|000000010000 0 11
000000011011 1 5|000000010100 2 4|000000011100 3 3|000000010010 4 3|000000011110 6 2|000000010101 7 2|000000010001 8 2
000000011111 17 1|000000011010 18 1|000000011001 19 1|000000010111 20 1|000000010110 21 1|0000000011010 0 12
0000000011001 0 13|0000000011000 0 14|0000000010111 0 15|0000000010110 1 6|0000000010101 1 7|0000000010100 2 5
0000000010011 3 4|0000000010010 5 3|0000000010001 9 2|0000000010000 10 2|0000000011111 22 1|0000000011110 23 1
0000000011101 24 1|0000000011100 25 1|0000000011011 26 1|0000000000010100 6 3|0000000000011010 11 2
0000000000011001 12 2|0000000000011000 13 2|0000000000010111 14 2|0000000000010110 15 2|0000000000010101 16 2
0000000000011111 27 1|0000000000011110 28 1|0000000000011101 29 1|0000000000011100 30 1|0000000000011011 31 1"""
AC = {}
for _row in _AC.replace("\n", "|").split("|"):
    _c, _r, _l = _row.split()
    AC[int(_r), int(_l)] = _c
AC.update({(0, 16 + i): f"{0b11111 - i:014b}" for i in range(16)})
AC.update({(0, 32 + i): f"{0b11000 - i:015b}" for i in range(9)})
AC.update({(1, 8 + i): f"{0b11111 - i:015b}" for i in range(7)})
AC.update({(1, 15 + i): f"{0b10011 - i:016b}" for i in range(4)})
EOB, ESC = "10", "000001"
DC_LUMA = "100 00 01 101 110 1110 11110 111110 1111110".split()
DC_CHROMA = "00 01 10 110 1110 11110 111110 1111110 11111110".split()
ZIGZAG = np.array([0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7,
                   14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39,
                   46, 53, 60, 61, 54, 47, 55, 62, 63])
QUANT = np.array([2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26,
                  27, 29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38,
                  46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83], float)
_k = np.arange(8)
DCT = np.cos((2 * _k[None] + 1) * _k[:, None] * np.pi / 16) * np.where(_k[:, None] == 0, 8 ** -0.5, 0.5)
PEEK = 17  # the longest code with its sign


def _fill(codes):
    table = [None] * (1 << PEEK)
    for code, value in codes:
        lo = int(code, 2) << PEEK - len(code)
        for i in range(lo, lo + (1 << PEEK - len(code))):
            assert table[i] is None
            table[i] = (len(code), value)
    return table


_AC_READ = None


def _tables():
    global _AC_READ
    if _AC_READ is None:
        codes = [(c + s, (r, -v if s == "1" else v)) for (r, v), c in AC.items() for s in "01"]
        _AC_READ = (_fill(codes + [(EOB, None), (ESC, "esc")]),
                    [_fill([(c, n) for n, c in enumerate(t)]) for t in (DC_LUMA, DC_CHROMA)])
    return _AC_READ


class Frame:
    """blocks[(mb, k)]: k 0 Cr, 1 Cb, 2-5 Y; macroblocks run down the columns. dc: 8-bit values, ac: the code bits."""

    def __init__(self, data, width=320, height=240):
        self.count, magic, self.q, version = struct.unpack_from("<4H", data)
        assert magic == 0x3800 and version == 3, (hex(magic), version)
        self.w, self.h, n = width, height, (width // 16) * (height // 16) * 6
        body = data[8:len(data) // 2 * 2]
        raw = np.frombuffer(body, "<u2").byteswap().tobytes()
        bits = "".join(map("{:08b}".format, raw)) + "0" * 32
        ac_read, dc_read = _tables()
        self.dc, self.ac, last, at = [0] * n, [None] * n, [0, 0, 0], 0
        self.levels = np.zeros((n, 64), np.int32)
        for b in range(n):
            k = b % 6
            size, cat = dc_read[k < 2][int(bits[at:at + PEEK], 2)]
            at += size
            if cat:
                v = int(bits[at:at + cat], 2)
                at += cat
                last[min(k, 2)] += v if v >> cat - 1 else v - (1 << cat) + 1
            self.dc[b] = last[min(k, 2)] = (last[min(k, 2)] + 128) % 256 - 128  # the encoder let some wrap round
            start, pos, row = at, 0, self.levels[b]
            while True:
                size, value = ac_read[int(bits[at:at + PEEK], 2)]
                at += size
                if value is None:
                    break
                if value == "esc":
                    run, level = int(bits[at:at + 6], 2), int(bits[at + 6:at + 16], 2)
                    level -= (level & 512) << 1
                    at += 16
                else:
                    run, level = value
                pos += run + 1
                row[ZIGZAG[pos]] = level
            self.ac[b] = bits[start:at]
        self.end = bits[at:at + 10]
        self.used = at

    def planes(self):
        """(Y at full size, Cb, Cr at half size), floats around 0."""
        coef = self.levels * QUANT * self.q / 8
        coef[:, 0] = np.array(self.dc) * 8
        px = DCT.T @ coef.reshape(-1, 8, 8) @ DCT
        mh, mw = self.h // 16, self.w // 16
        px = px.reshape(mw, mh, 6, 8, 8)

        def join(p):
            return p.transpose(1, 2, 0, 3).reshape(self.h // 2, self.w // 2)
        y = np.empty((self.h, self.w))
        for k in range(4):
            y[np.arange(self.h) // 8 % 2 == k // 2] = np.where(
                (np.arange(self.w) // 8 % 2 == k % 2)[None], np.repeat(join(px[:, :, 2 + k]), 1, 0).repeat(2, 1)[:, _spread(self.w)],
                y[np.arange(self.h) // 8 % 2 == k // 2])
        return y, join(px[:, :, 1]), join(px[:, :, 0])

    def rgb(self):
        y, cb, cr = self.planes()
        cb, cr = (c.repeat(2, 0).repeat(2, 1) for c in (cb, cr))
        out = np.stack([y + 1.402 * cr, y - 0.3437 * cb - 0.7143 * cr, y + 1.772 * cb], -1) + 128
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)

    def paint(self, rgb, mask, dead=0.5):
        """Take the macroblocks where mask is set from the picture rgb. dead: smaller levels are dropped (saves bytes)."""
        f = rgb.astype(float)
        y = f @ [0.299, 0.587, 0.114] - 128
        half = f.reshape(self.h // 2, 2, self.w // 2, 2, 3).mean((1, 3))
        ch = half @ np.array([[0.5, -0.1687], [-0.4187, -0.3313], [-0.0813, 0.5]])  # Cr, Cb
        for mx, my in zip(*np.nonzero(mask.reshape(self.h // 16, 16, self.w // 16, 16).any((1, 3)).T)):
            x, t, b = mx * 16, my * 16, (mx * (self.h // 16) + my) * 6
            px = np.stack([ch[t // 2:t // 2 + 8, x // 2:x // 2 + 8, 0], ch[t // 2:t // 2 + 8, x // 2:x // 2 + 8, 1]]
                          + [y[t + j:t + j + 8, x + i:x + i + 8] for j in (0, 8) for i in (0, 8)])
            coef = (DCT @ px @ DCT.T).reshape(6, 64)
            lv = coef * 8 / (QUANT * self.q)
            lv = np.where(np.abs(lv) < dead, 0, np.sign(lv) * np.floor(np.abs(lv) + 1 - min(dead, 1)))
            lv = np.clip(lv, -511, 511).astype(int)
            for k in range(6):
                self.dc[b + k] = int(np.clip(round(coef[k, 0] / 8), -128, 127))
                lv[k, 0] = 0
                self.levels[b + k] = lv[k]
                self.ac[b + k] = _ac_bits(lv[k])

    def pack(self):
        """The frame's bytes, without padding."""
        out, last = [], [0, 0, 0]
        for b, dc in enumerate(self.dc):
            k = b % 6
            diff, last[min(k, 2)] = dc - last[min(k, 2)], dc
            cat = abs(diff).bit_length()
            out.append((DC_CHROMA if k < 2 else DC_LUMA)[cat])
            if cat:
                out.append(f"{diff if diff > 0 else diff + (1 << cat) - 1:0{cat}b}")
            out.append(self.ac[b])
        bits = "".join(out) + self.end
        bits += "0" * (-len(bits) % 16)
        body = np.frombuffer(int(bits, 2).to_bytes(len(bits) // 8, "big"), "<u2").byteswap().tobytes()
        codes = int((self.levels != 0).sum()) + 2 * len(self.dc)  # each block: DC, levels, end
        count = (codes + 1) // 2 + 31 & ~31
        return struct.pack("<4H", count, 0x3800, self.q, 3) + body


def _spread(w):
    """Column i of a full-size row -> its column in a plane whose 8-wide blocks were doubled pixel by pixel."""
    x = np.arange(w)
    return (x // 16 * 8 + x % 8) * 2


def _ac_bits(levels):
    out, run = [], 0
    for v in levels[ZIGZAG[1:]].tolist():
        if not v:
            run += 1
            continue
        code = AC.get((run, abs(v)))
        out.append(code + ("1" if v < 0 else "0") if code else f"{ESC}{run:06b}{v & 1023:010b}")
        run = 0
    return "".join(out) + EOB
