# Text

Plain Shift-JIS (cp932) everywhere, NUL-terminated or CSV-quoted. No compression seen on text.

## Control codes

Verified by disassembling draw routine `0x80028ED0`, caller `0x80023DC8..0x80023F5C`, and `#` substitution `0x800EAD8C`.

| Code | Bytes | Table token | Meaning | State |
|---|---|---|---|---|
| `￥ｎ` | `818F 828E` | `{nl}` | newline (draw routine returns 1, then 5) | verified |
| `＠０`..`＠９`, `＠ａ`..`＠ｆ` | `8197 824F`..`8286` | `{c0}`..`{cf}` | text colour index (returns 3, then `0x0A..0x19` -> `$fp`) | verified (`＠０`, `＠１` used) |
| `#H` | `23 48` | `{hero}` | hero name at `0x80126D0C` | verified (398x in EVE) |
| `#I` | `23 49` | `{item}` | item name at `0x8012DB4D + idx * 0x1A` | verified (91x in EVE) |
| `#S` | `23 53` | `{var_s}` | integer at `*(i16*)(0x8012DB5E + idx * 0x1A)` + `0x8014EC3C` | verified (95x in EVE) |
| `#D` / `#K` / `#M` / `#n` | `23 44/4B/4D/6E` | `{var_d/k/m/n}` | other substitution slots (`0x800EAD8C`; unknown `#X` prints `＃エラー`) | verified (0x in corpus) |

No other `￥`, `＠`, `＾`, or `#` codes appear anywhere in the extracted corpus.

## Font and drawing (EXE)

- **Verified** (rendered; title-menu patch `はじめから` -> `ＴＥＳＴａ` showed in-game): 1bpp font in the EXE,
  22 bytes per glyph (11 rows of big-endian u16). Non-kanji (SJIS `0x8140-0x84BE`) at `0x8010E3C4` (file `0x0FEBC4`),
  524 glyphs (`0x2D08` B). JIS level 1 kanji (`0x889F-0x9872`) at `0x801110CC` (file `0x1018CC`), 2965 glyphs
  (`0xFEE6` B, ending at `0x1117B2`).
- Draw routine `0x80028ED0` (SJIS -> glyph pointer or control class), index function `0x80029238`, callers
  `0x80023DA0`, `0x80023E0C`, `0x80023E98`.
- Every line goes through `text_open` `0x80023BDC`: one 16x16 cell per character, 13 px apart, up to 16 cells per slot
  (slots `0x801EB684` stride 248, longer lines spill into the next slots). Windows `0x801E780C` stride 100 (10).
  Screen coordinates are centred (x -160..160).

## English engine (`asm/text.asm`, phase 5)

- Proportional: the hook draws the whole line into a 1bpp bitmap, then cuts it into the game's 13 px cells, so colours,
  outline and typewriter still work. Text is ASCII (1 byte), Shift-JIS still works (letters and digits take the English
  glyphs, kana the original ones, kanji a bar). Font: `fonts/en.txt`. Pen limit 272 px per line.
- Room: code and long text live where the kanji font was (`0x801110CC-0x80120F9A`); nothing else reads that font.
- Names longer than their fixed field, and the longest CSV descriptions, are stored as `0E lo hi`, a reference into
  `ref_table`. `tools/insert.py` does this by itself.
- Inline literals: the compiler copied 546 short strings with fixed-length load/store runs, which cut a longer string.
  `tools/copies.py` finds them, `insert.py` turns each into a call that copies up to the NUL.
- Layout code measured text with `strlen` (2 bytes = 13 px): 112 calls and two inlined loops now call `vlen`, and so do
  the line buffer's own `strlen` (`0x80070438`, 38 callers) and its 22 hand-written copies (`buf_len`);
  the skill banner in battle calls `half_px` instead and is centred to the pixel (elsewhere to the 13 px cell).
- After a full-width space the pen moves on by 7 px for each digit (or `0x81AD` pad, after an optional ＋) that follows:
  digits are 6 px wide instead of 13, so columns of numbers padded with `　` still end on one line. `boxlog.width` has
  the same rule. Before a number, pad with `　` as the Japanese line did.
- `team_name` centres the team names over the battle bar (the original starts them 32 px left of the middle).
- `date_num` writes a cup's date without padding; the calendar's "Advance to ...?" box is as wide as its text.
- Battle bar and command labels use the 8x8 menu font (`small_text` `0x800E8E5C`): ASCII about 6 px each, no `[` `]`.
- The stat bar under the party lists is two lines padded with full-width spaces over labels in one picture (1560):
  `stat_row` puts each number at its Japanese column plus a shift (`stat_rows`).
- Name entry keeps one character per cell. For the team and for a new monster the field opens empty instead of holding
  a suggested name (the editor only handles 2-byte letters); leaving it empty gives that name, as in the original.
  The hero's field does the same for a default name in ASCII (`hero_field`): Karasumaru, 10 letters for 8 cells. Chiffon,
  Tina and Blake stay full-width and are filled in. Hero index: `0x80126D2E`, default names: `0x8010E170`.
- References can reach a save (a monster keeps its species name, the bag keeps item records). Before a second release,
  keep the order of `ref_table` or old saves show other names. Names of 16 characters or fewer use none.

Rules for the English text (`insert.py` or a test fails on the first three):

- `#` is not allowed: it starts a substitution code. `;` is not allowed in CSV text (item and monster descriptions):
  the game finds a record by counting them.
- Keep the Japanese line's number of colour codes: window code subtracts 8 bytes per `{c1}...{c0}` pair.
- The keyboard and the default names that fit it (`marker.FIXED`), `mc_title` and `exe_00bf04` stay full-width.
- "`" draws the name entry's OK key.
- A question with Yes/No answers: the answer window opens centred over the text box, so its letters must end before it
  (`widths.py`, `under_answers`).

## Box sizes

`docs/rooms.tsv`: px and lines each string has where it was seen in the marker build. `tools/widths.py` turns that and
the Japanese widths into a budget per string, and is the gate. A budget covers one string: where the game glues several
together (`は{nl}...` after a monster's name) the sum has to be looked at in game (phase 8). Rooms in `rooms.tsv` that
are smaller than the Japanese width come from such lines, where a long marker name took the space.

### Never drawn

- `battle_quote` (`SBAT_CHR` entries 361-508): none of the 69 disc requests in the EXE asks for these entries
  (static search of every request's constant and computed ids), and no text of theirs showed in the random runs.
- `tbl_titles` (`0x80131240`): no code address or pointer leads to the table.
- `mc_title`: the memory card manager shows it, not the game.

## Where the text is (all verified by phase 4 extraction + roundtrip tests)

| Source | Format | Extracted (`script/`) | State |
|---|---|---|---|
| `IV_DAT.EVE` blocks `0..1500` | u16 opcode stream (12 opcodes: `02` str, `03` u32 jump, `05` wait, `06` end, `07`/`08` u16, `09` 4 inline strs, `0A` 0, `0B` u16+u32 block id, `0C` 2 u16, `10` choice str + 3 u32 jumps, `11` 0) + `IDEA FACTORY CdMixFile by Minku ` filler | `eve_0000_0499.json`, `eve_0500_0999.json`, `eve_1000_1500.json` (6,656 strs, 6,556 non-empty) | verified: 1501/1501 blocks roundtrip, 0 bad jumps; blocks `1501..2499` have 0 JP |
| `SLPS_018.70` rodata `0x00800..0x0C600` | NUL-terminated SJIS (32-bit ptrs + `lui`/`addiu` pairs; excludes font `0x0FEBC4..0x1117B2` false ptrs; includes 2 unreffed strings `0x032B8`, `0x08888`) | `exe_rodata.json` (740 strs, 0 overlaps) | verified |
| `SLPS_018.70` sdata `0x13E134..0x13F440` | NUL-terminated SJIS (`$gp = 0x8014D934` relative refs) | `exe_sdata.json` (581 strs, 0 overlaps) | verified |
| `SLPS_018.70` fixed-width tables | quiz grid `0x111A98` (9x21), save defaults `0x11750C` (3x0x50), monsters `0x117639` (181x0x3C, cap 16), init party `0x11D3F9` (1), init items `0x11DFBD` (3x0x1A), item template `0x11E2C9` (1), items `0x11E34D` (99x0x1A, cap 16), skills `0x11F27C` (141x0x1C, cap 16), default team `0x1202D2` (1), teams `0x12033A` (20x0x68: name/leader/title/partner), last team name `0x120B5B` (1), announcer `0x120F35` (60x0x29, cap 39), titles `0x121A40` (23x0x11, cap 16) | `exe_tables.json` (608 strs) | verified |
| `M_ID.DAT` entries `1..365` | binary map record, NUL-terminated name at offset 4 | `mid_maps.json` (365 strs) | verified |
| `M_ID.DAT` entry `900` | CSV `"desc"; /*NNN,name*/` CRLF (137-byte trailing leftover preserved) | `mid_items.json` (97 strs, 96 non-empty) | verified; parsed at runtime (`0x800C3B54`/`0x800CD040`); the file has no row for items 97 and 98, `insert.py` adds two blank ones |
| `M_MONS.DAT` entry `300` | CSV `"desc"; /*NNN,name*/` CRLF | `mmons_desc.json` (181 strs, 180 non-empty) | verified |
| `SBAT_CHR.DAT` entries `361..508` | CSV `"quote"/*0..2*/` CRLF (3 per entry; `SBAT.DAT` has identical 361..508 plus unused 360, EXE never references `\SBAT.DAT;1`) | `sbat_quotes.json` (444 strs, 433 non-empty) | verified |
| `SBAT_CHR.DAT` entry `1329` | `SC\x11\x06` memory-card / PocketStation title (64 B SJIS) | `mc_title.json` (1 str) | verified |

Total: **9,673** extracted entries (**9,560** non-empty), **1,814** EXE references verified, **0** coverage issues, **0** escapes or control chars.

## Pointers (EXE)

Verified by `tools/mcw_text.py` (`verify_exe_refs`): all 32-bit pointer words (outside the font bitmap),
`lui`+`addiu`/`ori`/load/store pairs, and `$gp`-relative (`0x8014D934`) loads decode to their entry's exact RAM
address. Fixed-width tables are indexed by id/stride with no per-string pointers.

`IV_DAT.EVE` opcodes `0x0003` (1 u32) and `0x0010` (3 u32) hold intra-block byte offsets; `build_eve_block()`
relocates all of them automatically when strings change length.
