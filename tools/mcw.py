"""mcw.py: the disc's formats (docs/re/README.md). `python -X utf8 tools/mcw.py [tree]` checks every archive.

Archive (*.DAT): two 20000-byte tables of (u16 id, u16 sectors), 0xFFFF = empty slot; entries follow from
sector 20 in table order.
"""
import struct
import sys
from pathlib import Path

SECTOR = 2048
ARCHIVES = ("M_CHR.DAT", "M_DAT.DAT", "M_ID.DAT", "M_MONS.DAT", "SBAT.DAT", "SBAT_CHR.DAT")


def entries(data):
    """[(id, offset, length)] of one archive."""
    out, at = [], 20 * SECTOR
    for i in range(5000):
        ident, sectors = struct.unpack_from("<HH", data, i * 4)
        if ident in (0, 0xFFFF, 0x3F3F):
            continue
        out.append((ident, at, sectors * SECTOR))
        at += sectors * SECTOR
    return out


if __name__ == "__main__":
    tree = Path(sys.argv[1] if len(sys.argv) > 1 else "work/disc/tree")
    for name in ARCHIVES:
        data = (tree / name).read_bytes()
        e = entries(data)
        end = e[-1][1] + e[-1][2]
        print(f"{name}: {len(e)} entries, end {end:#x}, file {len(data):#x}, slack {len(data) - end}")
