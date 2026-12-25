"""copies.py: find the inline literal copies in SLPS_018.70, so the build can turn them into calls.

The compiler turned `char buf[] = "..."` and strcpy(buf, "...") into lwl/lwr/swl/swr runs of a fixed byte count, so a
longer English string would be cut without its NUL. find() decodes one run; insert.py replaces it with a call to a stub
that copies up to the NUL and preserves every register but $at and $ra.
"""
import struct

EXE_BASE = 0x8000F800
CODE = (0xD000, 0xFE000)
LOADS = {0x20: 1, 0x21: 2, 0x22: 4, 0x23: 4, 0x24: 1, 0x25: 2, 0x26: 4}  # lb lh lwl lw lbu lhu lwr
STORES = {0x28: 1, 0x29: 2, 0x2A: 4, 0x2B: 4, 0x2E: 4}  # sb sh swl sw swr
RA = 31


def s16(x):
    return x - 0x10000 if x & 0x8000 else x


def dec(w):
    """(op, rs, rt, rd, funct, imm)"""
    return w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, w & 63, s16(w & 0xFFFF)


def is_jump(w):
    op, _, _, _, fn, _ = dec(w)
    return op in (1, 2, 3, 4, 5, 6, 7) or (op == 0 and fn in (8, 9))


def written(w):
    """The general register an ordinary instruction writes, or None."""
    op, rs, rt, rd, fn, _ = dec(w)
    if op == 0:
        return rd or None
    if 8 <= op <= 15 or op in LOADS:
        return rt
    return None


class Copy:
    """src: string's file offset; site: file offset of its addiu; reg: register holding src; size: bytes copied;
    dst: (register, offset); owned: file offsets of the instructions that do the copy."""

    def __init__(self, src, site, reg, size, dst, owned):
        self.src, self.site, self.reg, self.size, self.dst, self.owned = src, site, reg, size, dst, owned


def _straight(ins, i, reg, end):
    """Loads from reg and the stores of the loaded values, from instruction i on. -> (owned, size, dstreg, dstoff)"""
    owned, size, held, stores = [], 0, set(), []
    stop = end
    j = i
    while j < min(stop, end):
        w = ins[j]
        op, rs, rt, rd, fn, imm = dec(w)
        if op in LOADS and rs == reg:
            if rt == reg:
                return None
            size = max(size, (imm - 3 if op == 0x22 else imm) + LOADS[op])
            held.add(rt)
            owned.append(j)
        elif op in STORES and rt in held and rs != reg:
            stores.append((rs, imm - 3 if op == 0x2A else imm))
            owned.append(j)
        elif is_jump(w):
            stop = min(stop, j + 2)  # the delay slot may hold the last store
        else:
            r = written(w)
            if r == reg:
                break
            held.discard(r)
        j += 1
    if not stores or len({r for r, _ in stores}) != 1:
        return None
    return owned, size, stores[0][0], min(o for _, o in stores)


def find(exe, src, lo_site):
    """The copy that starts from `addiu reg, .., lo(src)` at file offset lo_site, or None when it is a plain pointer."""
    n = lo_site // 4
    ins = struct.unpack_from("<120I", exe, lo_site)
    op, _, reg, _, _, _ = dec(ins[0])
    if op != 9:
        return None
    limit = first = None
    test = []
    for j in range(1, 16):
        w = ins[j]
        op, rs, rt, rd, fn, imm = dec(w)
        if op == 0 and fn == 0x25 and reg in (rs, rt) and 0 not in (rs, rt):
            test.append(j)  # or tmp, src, dst: the word-alignment test
        elif test and (op == 12 and imm == 3 or op == 4):
            test.append(j)
        elif op == 9 and rs == reg and rt != reg and imm > 0:
            limit = (j, rt, imm)
        elif op in LOADS and rs == reg:
            first = j
            break
        elif is_jump(w) or written(w) == reg:
            return None
    if first is None:
        return None
    if limit is None:
        got = _straight(ins, first, reg, 60)
        if got is None:
            return None
        owned, size, dr, do = got
        return Copy(src, lo_site, reg, size, (dr, do), [(n + j) * 4 for j in owned])
    # one 16-byte loop, or two behind the alignment test, each closed by a backward bne on the limit register
    ends = []
    for j in range(first, 60):
        op, rs, rt, _, _, imm = dec(ins[j])
        if op == 5 and {rs, rt} == {reg, limit[1]} and imm < 0:
            ends.append(j)
            if len(ends) == (2 if test else 1):
                break
    if len(ends) != (2 if test else 1):
        return None
    dst = {dec(w)[1] for w in ins[first:ends[0]] if dec(w)[0] in STORES}
    if len(dst) != 1:
        return None
    # The tail (last 0-15 bytes) is left alone: with src and dst not advanced it rewrites the first bytes unchanged.
    owned = sorted(set(test + [limit[0]] + list(range(first, ends[-1] + 2))))
    return Copy(src, lo_site, reg, limit[2], (dst.pop(), 0), [(n + j) * 4 for j in owned])


def jump_targets(exe):
    """File offsets every branch and jump in the code can land on."""
    return {target(exe, off) for off in range(CODE[0], CODE[1], 4)} - {None}


def target(exe, off):
    """File offset the branch or jump at off lands on; None for any other instruction."""
    w = struct.unpack_from("<I", exe, off)[0]
    op, _, _, _, _, imm = dec(w)
    if op in (2, 3):
        return (((w & 0x3FFFFFF) << 2) | 0x80000000) - EXE_BASE
    if op in (1, 4, 5, 6, 7):
        return off + 4 + imm * 4
    return None


def check(exe, c, strlen, targets):
    """Why this copy can't become a call, or None."""
    loop = any(dec(struct.unpack_from("<I", exe, o)[0])[0] == 5 for o in c.owned)
    if not (c.size == strlen + 1 or loop and c.size <= strlen + 1 < c.size + 16 + 1):
        return f"copies {c.size} bytes, the string has {strlen + 1}"
    lo, hi = c.owned[0], c.owned[-1]
    inner = set(c.owned[1:]) & targets
    if inner and not loop:
        return "jumped into"
    delay = struct.unpack_from("<I", exe, lo + 4)[0]
    if lo + 4 not in c.owned and (is_jump(delay) or written(delay) in (c.reg, c.dst[0])):
        return "delay slot"
    prev = struct.unpack_from("<I", exe, lo - 4)[0]
    if is_jump(prev):
        return "starts in a delay slot"
    # dst set up after the first load?
    for o in range(lo, hi, 4):
        if o not in c.owned and written(struct.unpack_from("<I", exe, o)[0]) == c.dst[0]:
            return "dst set inside"
    # $ra must be saved by the function
    for o in range(lo, CODE[0], -4):
        w = struct.unpack_from("<I", exe, o)[0]
        if w == 0x03E00008 and o < lo:
            return "leaf function"
        op, rs, rt, _, _, _ = dec(w)
        if op == 0x2B and rs == 29 and rt == RA:
            return None
    return "no saved $ra found"
