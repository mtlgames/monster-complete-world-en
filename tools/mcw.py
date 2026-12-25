"""mcw.py: the disc's formats (docs/re/README.md). `python -X utf8 tools/mcw.py [tree]` checks every archive.

Archive (*.DAT): 20-sector (40960-byte) header followed by sector-padded entries in table order.
  0x0000..0x4E20 (20000 B): 5000 (u16 id, u16 sectors) entries, unused slots filled with 0xFFFF.
  0x4E20..0x9C40 (20000 B): 0x00 filler ("mirror", M_*.DAT) or 0xFF filler ("sbat", SBAT*.DAT).
  0x9C40..0xA000 (  960 B): copy of table[0:960] ("mirror") or 0x3F '?' filler ("sbat").
"""
import struct
import sys
from pathlib import Path

SECTOR = 2048
HEADER_SIZE = 20 * SECTOR
TABLE_SIZE = 20000
TAIL_SIZE = HEADER_SIZE - 2 * TABLE_SIZE
MAX_ENTRIES = TABLE_SIZE // 4
ARCHIVES = ("M_CHR.DAT", "M_DAT.DAT", "M_ID.DAT", "M_MONS.DAT", "SBAT.DAT", "SBAT_CHR.DAT")


def pad_sector(data):
    rem = len(data) % SECTOR
    return data if rem == 0 else data + b"\x00" * (SECTOR - rem)


def entries(data):
    """[(id, offset, length)] of one archive."""
    out, at = [], HEADER_SIZE
    for i in range(MAX_ENTRIES):
        ident, sectors = struct.unpack_from("<HH", data, i * 4)
        if ident in (0, 0xFFFF, 0x3F3F):
            continue
        out.append((ident, at, sectors * SECTOR))
        at += sectors * SECTOR
    return out


def unpack(data):
    """Return ([(id, payload_bytes), ...], style) for one *.DAT archive.

    Payloads keep their full sector-padded bytes so pack(*unpack(data)) is byte-identical.
    """
    if len(data) < HEADER_SIZE:
        raise ValueError(f"archive too short: {len(data)} < {HEADER_SIZE}")
    t1 = data[:TABLE_SIZE]
    t2 = data[TABLE_SIZE:2 * TABLE_SIZE]
    tail = data[2 * TABLE_SIZE:HEADER_SIZE]
    if t2 == b"\x00" * TABLE_SIZE and tail == t1[:TAIL_SIZE]:
        style = "mirror"
    elif t2 == b"\xff" * TABLE_SIZE and tail == b"?" * TAIL_SIZE:
        style = "sbat"
    else:
        raise ValueError("unknown archive header tail layout")

    items, at, ended = [], HEADER_SIZE, False
    for i in range(MAX_ENTRIES):
        ident, sectors = struct.unpack_from("<HH", t1, i * 4)
        if ident == 0xFFFF:
            if sectors != 0xFFFF:
                raise ValueError(f"unexpected sector count {sectors:#x} in empty slot {i}")
            ended = True
            continue
        if ended:
            raise ValueError(f"entry {ident} after empty terminator at slot {i}")
        if ident in (0, 0x3F3F):
            raise ValueError(f"unexpected id {ident:#x} at slot {i}")
        size = sectors * SECTOR
        payload = data[at:at + size]
        if len(payload) != size:
            raise ValueError(f"entry {ident} truncated: got {len(payload)}, expected {size}")
        items.append((ident, payload))
        at += size
    if at != len(data):
        raise ValueError(f"archive has {len(data) - at} trailing bytes past last entry")
    return items, style


def pack(items, style):
    """Pack [(id, payload_bytes), ...] back into a *.DAT archive with the given header style."""
    if len(items) > MAX_ENTRIES:
        raise ValueError(f"too many entries: {len(items)} > {MAX_ENTRIES}")
    table = bytearray(b"\xff" * TABLE_SIZE)
    total = HEADER_SIZE
    for i, (ident, payload) in enumerate(items):
        if ident in (0, 0xFFFF, 0x3F3F) or not (0 < ident < 0xFFFF):
            raise ValueError(f"invalid entry id: {ident!r}")
        if len(payload) % SECTOR != 0:
            raise ValueError(f"entry {ident} length {len(payload)} is not sector-aligned")
        sectors = len(payload) // SECTOR
        if sectors >= 0x10000:
            raise ValueError(f"entry {ident} too large: {sectors} sectors")
        struct.pack_into("<HH", table, i * 4, ident, sectors)
        total += len(payload)

    out = bytearray(total)
    out[:TABLE_SIZE] = table
    if style == "mirror":
        out[2 * TABLE_SIZE:HEADER_SIZE] = table[:TAIL_SIZE]
    elif style == "sbat":
        out[TABLE_SIZE:2 * TABLE_SIZE] = b"\xff" * TABLE_SIZE
        out[2 * TABLE_SIZE:HEADER_SIZE] = b"?" * TAIL_SIZE
    else:
        raise ValueError(f"unknown archive header style: {style!r}")

    at = HEADER_SIZE
    for _, payload in items:
        n = len(payload)
        out[at:at + n] = payload
        at += n
    return bytes(out)


if __name__ == "__main__":
    tree = Path(sys.argv[1] if len(sys.argv) > 1 else "work/disc/tree")
    for name in ARCHIVES:
        data = (tree / name).read_bytes()
        e = entries(data)
        end = e[-1][1] + e[-1][2]
        print(f"{name}: {len(e)} entries, end {end:#x}, file {len(data):#x}, slack {len(data) - end}")
