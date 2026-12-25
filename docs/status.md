# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Last build: identity repack via `dumpsxiso` -> `mkpsxiso`, byte-identical (`a73cb63fe9de1d3d0df85edb5e60b2aa04954d24`), smoke ok (2026-12-25).
- **Done:** phase 4 (`tools/tbl.py`, `tbl/jp.tbl`, `tools/mcw_text.py`, `tools/extract.py`, `tests/test_extract.py`; 11 `script/*.json` files with 9,673 entries / 9,560 non-empty, 1,814 EXE refs verified, 0 overlaps, 0 escapes, 0 coverage issues; `IV_DAT.EVE` 1501/1501 blocks roundtrip + jump relocation verified; all CSVs, map names, MC title, and EXE fixed-width tables verified; `docs/re/text.md` updated). phase 3 (`tools/build.py` unpacks/repacks via `dumpsxiso`/`mkpsxiso` with relative `layout.xml` paths; `tools/mcw.py` adds `unpack`/`pack` preserving both `*.DAT` header tail styles; `tests/test_identity.py` proves byte-identical disc roundtrip, marker propagation from the extracted tree, and roundtrip of all six `*.DAT` archives; `docs/re/disc.md` header layout updated). phase 2 (`tools/debug/warp.lua` + `scenes.tsv`, 32 scenes, event viewer; `docs/re/debug.md`, incl.
  screens not reached yet). phase 1 (`docs/re/`; `tools/check_recon.py`; `tools/mcw.py` reads the archives, `tools/tim.py` renders
  textures). Step 0. Emulator, BIOS, armips, mkpsxiso and xdelta3 are in `tools/`; `emu.py --selfcheck --frames 2700` passes on the original (boot, input, Lua); the guard blocks the in-session canary; `tools/routes/boot.txt` reaches the title menu.
- **Next:** phase 5: engine spike (font advance width, ASCII/VWF support, box sizes) and marker build replacing lines with `[id] marker`, cold-boot tour, `docs/boxes.tsv`, and `boxes.py` width gate. A new game asks name, birth date and blood type before the OP2 movie. Two reissues exist
  (SLPS-02783 Idea Factory Collection, SLPM-87120 SuperLite 1500), as listed by psxdatacenter.com.
- **Open bugs:** none.
- **Shortcuts to replace:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run, needs window focus; scripted input works). Dump hash not compared with Redump.
- **Waiting on the user:** nothing blocking. Question: OP2 (voiced, Japanese subtitles burned in), OP3, OP1 and ED
  need re-encoded movie frames for English, so the patch would carry re-encoded game footage (tens to ~200 MB).
  Default until told otherwise: subtitle them and accept the size.
