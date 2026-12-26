# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | disc files, `*.DAT` archive, free space | archive and repack verified |
| [text.md](text.md) | encoding, control codes, font, text ranges, pointers | verified: encoding, font, event opcodes, pointers, text ranges |
| [graphics.md](graphics.md) | every Japanese element drawn as graphics | survey of TIMs and movies |
| [debug.md](debug.md) | warps, RAM flags, event viewer | verified |

Prior work: one web search (2026-12-25) found no English patch or tools; no fan patch is used.
