# Text

Plain Shift-JIS (cp932) everywhere, NUL-terminated or CSV-quoted. No compression seen on text.

## Control codes

| Code | Bytes | Meaning | State |
|---|---|---|---|
| `￥ｎ` | 818F 828E (full-width) | newline | verified (draw routine returns 1/5) |
| `#H` `#S` `#I` | ASCII | names put in at run time (hero and others) | guess |
| `￥` + letter/digit, `＾ ＠` | full-width | colour or insert codes (`＠０`, `＠１` in the EXE) | guess; list in phase 4 |

## Font and drawing (EXE)

- **Verified** (rendered; title-menu patch `はじめから` -> `ＴＥＳＴａ` showed in-game): 1bpp font in the EXE,
  22 bytes per glyph (11 rows of big-endian u16). Non-kanji (SJIS 0x8140-0x84BE) at 0x8010E3C4, 524 glyphs incl.
  full-width Latin; JIS level 1 kanji (0x889F-0x9872) at 0x801110CC.
- Draw routine 0x80028ED0 (SJIS -> glyph pointer or control class), index function 0x80029238, callers from
  0x80023DA0.
- Advance width, box sizes and ASCII support: unknown, phase 5.

## Where the text is

| Source | Format | Amount (>=3 kana filter, so a floor) | State |
|---|---|---|---|
| IV_DAT.EVE | block `n` at `n * 0x1000` (2500 blocks, 1390 with text); u16 opcode stream (`0005 0002` before a string, `0005 0006` ends) with inline NUL-terminated strings | 6273 strings, ~100k chars | format **guess**: needs the interpreter (phase 4) |
| SLPS_018.70 | NUL-terminated, or fixed-width name records | 1207 strings, ~11k chars | see pointers |
| M_ID.DAT entry 900 | CSV: `/*000,name*/` CRLF `"description";`, names only in comments | item descriptions | guess that the game parses it (only copy found) |
| M_ID.DAT entries 1-735 | binary record, map name at offset 4 | 139 strings | verified by dump |
| M_MONS.DAT entry 300 | same CSV | monster descriptions | same guess |
| SBAT.DAT, SBAT_CHR.DAT (ids ~361-499) | CSV: `"quote"/*N*/` | battle voice lines | verified by dump |
| M_CHR.DAT, other SBAT entries | developer CSV with Japanese comments | not shown (guess) | |

## Pointers (EXE)

Of 1207 strings: 325 have a 32-bit absolute pointer word, 469 are built by `lui` + `addiu`, 413 neither: mostly
fixed-width records indexed by id (monster names from ~0x117500, quiz kana grid 0x111A98). **guess** for the
split until the phase-4 extractor accounts for every string.

Event strings are inline in the block; whether any opcode jumps by offset inside a block is unknown.
