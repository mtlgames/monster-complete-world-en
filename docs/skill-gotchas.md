# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `references/setup.md`: `emu.py --selfcheck` at the default 900 frames fails on a slow-booting PS1 game (black until about frame 1300 here), which looks like a broken emulator; take a `--shot-every 300 --sheet` run first and pass a `--frames` past the logos.
- `references/platform-ps1.md`: GCC/Psy-Q inline short `strcpy` and `char buf[] = "..."` as fixed-length `lwl/lwr/swl/swr` runs, so a longer English string is cut without its NUL although its pointer is right; scan for the runs and turn each into a call (`tools/copies.py` here: 546).
- `references/platform-ps1.md`: `strlen` used for layout is sometimes inlined too (a loop on `lbu`/`bnez`), so patching the `jal strlen` calls misses boxes; look for text windows that stay too wide or narrow.
- `references/platform-ps1.md`: an outline font style may pick ink by column (a 16-entry table per row): glyphs wider than the original lose their edge until the table is flattened.
- `references/emulator-qa.md`: `emu.py --var OUT=...` clashes with the driver's own global and is refused; prefix script variables.
- `references/graphics.md`: `ocr_jp.py` writes its tsv only at the end and prints nothing before; ~1800 PS1 textures took over 25 minutes.
- `references/platform-ps1.md`: burned-in movie subtitles can be repainted without a video encoder: decode "BS" v3 frames, change only the macroblocks under the letters, keep the other coefficients, and fit the old sectors by raising the dead zone of the touched blocks (`tools/bs3.py`, `tools/movie.py` here).
- `references/platform-ps1.md`: `dumpsxiso` unpacks STR files as 2336-byte sectors (sub-header included), and `mkpsxiso` writes their EDC again.
- `references/pipeline.md`: compilers pool equal strings, so 月 can be "Monday" in a table and "month" in a date; list every pointer and lui of short strings before translating them.
- `references/pipeline.md`: a worker of `multiprocessing.Pool` that raises SystemExit (sys.exit, some asserts' wrappers) hangs `imap` forever; raise ValueError.
- `references/graphics.md`: a font's glyph for an accented or brush letter may be wider than its cell: gate every redrawn label on its rect, and look at each one zoomed.
- `references/translation.md`: `qa_gate.py verdict` needs the story report's `### Assessment`; a chapter over ~90 KB sent to the review agent in one prompt gets its end skimmed, so send it in parts.
- `references/pipeline.md`: a text given to one single use of a pooled string needs the same inline-copy unrolling as a moved string, or it is cut at the Japanese length ("Blood Typ").
- `references/translation.md`: story-pass reviewers flip between synonyms round after round ("Hehe"/"Haha"); add an "Already ruled" list to `story-reviewer-brief.md` after round 1 and re-review only chapters with an `issue`.
- `references/graphics.md`: after repainting movie subtitles, look at the original's text box just outside each cue's span: fades over bright pictures end the tracking early and leave Japanese on screen.
- `references/graphics.md`: the same tracking also runs on after the text is gone when the picture behind has edges of its own (a ghost title). Correlating each frame's box with the letters' average, 160 frames either way, finds both faults in every movie in under a minute.
- `references/graphics.md`: run `rectcover.py` on colours, not palette indices (several indices can be the same black), and move a glow rect and its letter rect by the same amount or they no longer line up.
- `references/emulator-qa.md`: `qa_gate.py init` takes only `*sheet*.png` by default; sheets named 01.png need `--glob "*.png"`, else they are silently left out.
- `references/emulator-qa.md`: a string viewer shot of a choice (Yes/No) also holds the question above it, so after changing a question its answer ids must be shown again, or reviewers judge a stale picture.
- `references/platform-ps1.md`: PCSX-Redux scripts have one pad and one card. Second pad: write its buffer in RAM (`00 41 lo hi`). Second card: rewrite the slot argument of the BIOS card calls.
- `references/emulator-qa.md`: savestates keep the old code: regenerate the scene states after every build with an asm change, or the tour shows the bug you just fixed.
- `references/platform-ps1.md`: before redrawing a title made of picture cells, look for a cell two titles share (決勝戦 and １回戦 share 戦): the sheet looks right, the game shows FINAL with the end of ROUND 1.
- `references/emulator-qa.md`: a hung game still ends its tour with exit 0 and all its shots. Fail a flow whose last shots are byte-identical (`tools/tour.py`): 20 shots of a freeze passed as "ok" here.
- `references/emulator-qa.md`: string-viewer shots over an animated background are never pixel-identical, so every sheet needs a new review after a re-tour. Show strings over a still scene.
- `references/graphics.md`: text on a flat object in a film with a moving camera can be redrawn: measure the object's box every 10-15 frames, correct with `cv2.findTransformECC`, smooth, warp the English on (`tools/movie.py` `track`).
- `references/graphics.md`: search effect textures by the ink colour seen in the shot; the survey's montage had missed a placeholder skill's lettering (16 copies).
- `SKILL.md` (TSV edits): an edit string that ends in a tab loses it too, also in the middle of a line. End edit strings inside a column.
- `references/platform-ps1.md` / engine hooks: games print memory that holds no text (an item without a description, a save window without data). A custom control code that jumps somewhere must check its arguments, or such junk hangs the game where the original showed nothing.
- `references/platform-ps1.md`: a redrawn menu font must keep every symbol the game pads with (a full-width minus had no tile and empty slots showed `????`); Latin labels in the EXE may end in their own terminator (`SEISEKI@`), not only NUL.
- `references/pipeline.md` §Release: `release.py` refuses existing release files, so a phase check that is re-run needs `--force`.
- `references/emulator-qa.md`: a reviewer's "this view was never shown in English" is a missing test, not a remark to waive: extending that flow by five presses found a freeze.
