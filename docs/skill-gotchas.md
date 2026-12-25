# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `references/setup.md`: `emu.py --selfcheck` at the default 900 frames fails on a slow-booting PS1 game (black until about frame 1300 here), which looks like a broken emulator; take a `--shot-every 300 --sheet` run first and pass a `--frames` past the logos.
