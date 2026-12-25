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

## Not reached yet (add when a phase needs them)

Game over, ending scenes (movies are files: check by extracting frames), later dungeons and their events.
