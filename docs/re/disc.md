# Disc and containers

SLPS-01870, one MODE2/2352 data track. PS-X EXE `SLPS_018.70`: load 0x80010000, size 0x13F000, entry 0x800B418C
(RAM address = file offset + 0x8000F800).

**Verified** (mkpsxiso 2.30): `dumpsxiso -x work/disc/tree -s work/disc/layout.xml <cue>` then
`mkpsxiso work/disc/layout.xml` gives an image byte-identical to the dump.

| File | Size | Holds |
|---|---|---|
| SLPS_018.70 | 1.2 MB | code, font, UI text, name tables |
| IV_DAT.EVE | 10 MB | event scripts, 4 KB blocks |
| M_ID.DAT / M_MONS.DAT | 1.8 / 1 MB | items, maps / monsters, incl. developer CSV text |
| SBAT.DAT / SBAT_CHR.DAT | 29 / 34 MB | battle data, textures, monster quote CSV |
| M_DAT.DAT / M_CHR.DAT | 165 / 1.8 MB | map textures / field sprites and menu atlas |
| MOV/*.STR | 180 MB | movies (burned-in text, see graphics.md) |
| DUMMY.DAT | 33 MB | dummy (guess: padding) |

The EXE names each data file as a path (`\M_ID.DAT;1`), so files are looked up by name (guess: CdSearchFile; no
hard-coded LBA seen, not proven).

## Archives (`*.DAT`)

**Verified** (`python -X utf8 tools/mcw.py` and `tests/test_identity.py`: all six end exactly at end of file and
roundtrip byte-identically via `mcw.unpack` / `mcw.pack`): 20-sector (40960-byte) header:

- `0x0000..0x4E20` (20000 B): 5000 `(u16 id, u16 sectors)` entries, unused slots filled with `0xFFFF`.
- `0x4E20..0x9C40` (20000 B): `0x00` filler in `M_*.DAT`, `0xFF` filler in `SBAT*.DAT`.
- `0x9C40..0xA000` (960 B): copy of table bytes `0..960` in `M_*.DAT`, `0x3F` (`?`) filler in `SBAT*.DAT`.

Entries are stored from sector 20 in table order, sector-padded. Textures inside are standard TIMs (`tools/tim.py`).

## Free space

- Archive entries and event blocks are padded to a sector with filler text (`IDEA FACTORY!?`,
  `<< IDEA FACTORY CdMixFile by Minku >>`): seen, room per entry varies.
- Files can grow: mkpsxiso reassigns LBAs (**guess** until a grown file boots).
- EXE zero runs, **candidates only** (file offsets): 0x11A0A1 (0x3357), 0x114172 (0x1352), 0x13C461 (0x106B),
  0x11D431 (0xB8B), 0x112968 (0x4E8). Trap-fill and tour before use.
