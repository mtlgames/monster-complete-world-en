# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started). Last build: setup copy of the dump (2026-12-25).
- **Done:** phase 1 (`docs/re/`; `tools/check_recon.py`; `tools/mcw.py` reads the archives, `tools/tim.py` renders
  textures). Unpack -> repack already byte-identical (phase 3 is just the test and build.py). Step 0. Emulator, BIOS, armips, mkpsxiso and xdelta3 are in `tools/`; `emu.py --selfcheck --frames 2700` passes on the original (boot, input, Lua); the guard blocks the in-session canary; `tools/routes/boot.txt` reaches the title menu.
- **Next:** phase 2: warps (`tools/debug/`); start from the event interpreter (IV_DAT block = event id) and
  `work/states/title.state`. A new game asks name, birth date and blood type before the OP2 movie. Two reissues exist (SLPS-02783 Idea Factory Collection, SLPM-87120 SuperLite 1500), as listed by psxdatacenter.com.
- **Open bugs:** none.
- **Shortcuts to replace:** `tools/build.py` only copies the dump until phase 3 puts the mkpsxiso repack there.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run, needs window focus; scripted input works). Dump hash not compared with Redump.
- **Waiting on the user:** nothing blocking. Question: OP2 (voiced, Japanese subtitles burned in), OP3, OP1 and ED
  need re-encoded movie frames for English, so the patch would carry re-encoded game footage (tens to ~200 MB).
  Default until told otherwise: subtitle them and accept the size.
