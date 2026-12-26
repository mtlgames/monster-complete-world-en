# Debug tool (tools/debug/warp.lua, scenes.tsv)

Cold boot -> new game (Start skips the movies) -> the intro lands on the home menu -> menu presses to the scene.
`SCENE='ev_<block>'` plays any IV_DAT block through the dojo's help dialogue; add
`VIEW_TEXT='<cp932 bytes>'` with `ev_932` to show any text in that box (string viewer; cut to the line's length).
Regen all states with proof shots (check of phase 2, about 15 min at `--jobs 6`): command in AGENTS.md.

All addresses verified in the emulator (RAM dumps and writes), original dump.

| Address | Size | What |
|---|---|---|
| 0x8014F184 | u16 | main-loop mode: 0 field, 9 name entry, 7 town and facilities, 4 dungeon, 5 battle |
| 0x8014F1F4 | u8 | mode 7 sub-state: 0x14 = menu idle |
| 0x8014F354 | u8 | screen: 0 home, 1 dojo, 2 park, 3 shop, 4 guild, 5 summon hall, 6 arena, 8 town map |
| 0x8014EE90 | u8 | dungeon command menu: 0 closed, 2 items, 3 formation, 4 monster, 5 hero, 6 album, 8 map, 9 config |
| 0x80134270 | desc | IV_DAT load request: u16 2, u16 3 (file), u32 block (0x80134274), u32 dest |
| 0x8016C780 | 4 KB | loaded event block. Writing the block id before the load plays any block in the game's box |

Code: main 0x8001EA68 (mode table 0x80010048), field state machine 0x800205A8 (u16 0x8014F22C), mode 7 handler
0x800A978C, event-block request 0x800EAC2C(a0 = block, a1 = dest), load poll 0x800B4294.

| 0x8012CBF8 | 6x60 B | party; same record as the monster table 0x80126E38 (HP u16 +0x16/+0x18, stats +0x1A..1D) |
| 0x80129D18 | 60 B each | monster box |
| 0x8012D7BC | 30x26 B | bag; same record as the item table 0x8012DB4C |
| 0x8016C528 | u8 each | album, by monster id: 2 or more = unlocked |
| 0x801E71B8 | 20x52 B | dungeon figures, the hero first: s16 x, y; +0x24 = animation table (enemies share the hero's, items don't). `battle` moves an enemy next to the hero |
| 0x801ECB5C | 17 B | text of the name entry field (hero, team, new monster) |

## Reaching the rest: random play on a filled save

- `tools/debug/cheat.lua` fills party, bag, box and album in RAM. That opens the arena tournament, album pages and
  item help without a save.
- `tools/monkey.py --seeds 1,2 [--scenes arena_apply,...]` loads each saved state, runs the cheat, presses random
  buttons, and logs every text with its place and window (`tools/debug/textlog.lua`), one shot per new text.
- `tools/boxlog.py` turns those logs into `docs/rooms.tsv`; `tools/widths.py --shots RUNS...` picks the proof shots.
  Both need a marker build whose `work/marker.json` belongs to the same build as the logs.

## QA flows and the string viewer (phase 8)

- `tools/tour.py en|jp [flow ...]` plays `tools/debug/tour.lua` flows from the scene states and makes the contact
  sheets. Regenerate the states after every build: a state keeps the old code in RAM.
- `tools/viewer.py en|jp|sheets [--ids PREFIX,...|@FILE]` shows every string in the dojo's box
  (`tools/debug/textview.lua`). A choice's shot also shows the question above it: when a question changes, show its
  answers' ids again too.
- `tools/textcov.py RUNS...`: every string of `script/` was drawn in some run (`docs/text_unshown.tsv` = waived).
- The `award_N` flows start from `work/states/scenes/award.sstate`: run `emu.py` with flow `arena_win` from
  `arena_apply`, `--state-every 500 --frames 27000`, and copy the last state at least 60 frames before the log's first
  line "The winner is" (its frame moves with every engine change).
  The `versus_...` flows load the card that flow `card_1` saves.
- PCSX-Redux has one pad and one card here: two-player flows write pad 2 into RAM, `tools/debug/onecard.lua` sends card
  slot 2 to slot 1.

| Address | What |
|---|---|
| 0x800B4278 | file request: a0 = list of 24-byte entries, u16 at +4 = `SBAT_CHR.DAT` entry. Change the number to see any picture |
| 566 + n | effect file of skill n (skills: 28 bytes each at 0x8012EA7C) |
| 535-538 / 967-980 / 981 | arena sign by season / the 14 cups / round titles |
| 1099 + id / 1332-1396 | monster sprites / big fighters (their monster ids: 0x801258F0) |
| 0x8016A750, +1, +2 | memory card screen: type (0 load, 1 save, 2 battle load, 3 trade save, 5 PocketStation), 0, 0; then mode 1 |
| 0x8016A848, 0x8016A86A | pads 1 and 2: `00 41 lo hi`, FF = unplugged |
| monster +0x1E..21, +0x22 | skills, how many of them are learned |
| monster +0x2E, +0x2F, +0x30 | EXP (100 = level up); hunger and sickness (high and low nibble); rebellion (high nibble) |
| 0x8014EE94, 0x80126D3E | tournament (0 = C rank, 1 = B, 2 = the month's A rank cup), month 0-11 |
| 0x8010E0B0 | movie records, 24 bytes: path, 0, 1, 320, 240, frames. `tools/debug/movie.lua` plays any movie at the title |

Items 97 (Laughing Manju) and 98 (Tofu Sculpture) have no description row in `M_ID.DAT`: the original prints the memory
behind the file, which hung the English engine. `insert.py` adds two blank rows. The same junk is printed by the memory
card's DATA window about a player who was never loaded (only a forced "save trade data" gets there). The engine now
ignores a 0x0E in junk (`enter_ref` in `asm/text.asm`), so it can print letters there but not hang.

Not our bug (the original does the same): monsters poked into the party by some ids (21, 28, 35 ...) fight as garbled
sprites.

## Not reached yet (add when a phase needs them)

Game over, ending scenes (movies are files: check by extracting frames), later dungeons and their events.
