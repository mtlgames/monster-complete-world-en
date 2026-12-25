# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Last build: setup copy of the dump (2026-12-25).
- **Done:** Step 0. Emulator, BIOS, armips, mkpsxiso and xdelta3 are in `tools/`; `emu.py --selfcheck --frames 2700` passes on the original (boot, input, Lua); the guard blocks the in-session canary; `tools/routes/boot.txt` reaches the title menu.
- **Next:** phase 1. Seen so far: the title menu and the message box after it are game-drawn text; the opening movie has names of the staff in Japanese drawn into it (credits are to be English, D3); the title logo is Japanese. Two reissues exist (SLPS-02783 Idea Factory Collection, SLPM-87120 SuperLite 1500), as listed by psxdatacenter.com.
- **Open bugs:** none.
- **Shortcuts to replace:** `tools/build.py` only copies the dump until phase 3 puts the mkpsxiso repack there.
- **Not verified:** keyboard input in the PCSX-Redux window (unattended run, needs window focus; scripted input works). Dump hash not compared with Redump.
- **Waiting on the user:** nothing blocking.
