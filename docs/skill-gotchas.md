# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `references/setup.md`: `emu.py --selfcheck` at the default 900 frames fails on a slow-booting PS1 game (black until about frame 1300 here), which looks like a broken emulator; take a `--shot-every 300 --sheet` run first and pass a `--frames` past the logos.
- `references/platform-ps1.md`: GCC/Psy-Q inline short `strcpy` and `char buf[] = "..."` as fixed-length `lwl/lwr/swl/swr` runs, so a longer English string is cut without its NUL although its pointer is right; scan for the runs and turn each into a call (`tools/copies.py` here: 546).
- `references/platform-ps1.md`: `strlen` used for layout is sometimes inlined too (a loop on `lbu`/`bnez`), so patching the `jal strlen` calls misses boxes; look for text windows that stay too wide or narrow.
- `references/platform-ps1.md`: an outline font style may pick ink by column (a 16-entry table per row): glyphs wider than the original lose their edge until the table is flattened.
- `references/emulator-qa.md`: `emu.py --var OUT=...` clashes with the driver's own global and is refused; prefix script variables.
- `references/graphics.md`: `ocr_jp.py` writes its tsv only at the end and prints nothing before; ~1800 PS1 textures took over 25 minutes.
