# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (not started). Last builds: English (19 strings so far) and marker; both pass the cold-boot smoke (2026-12-25).
- **Done:** phase 5: `asm/text.asm` draws proportional English in every box (`docs/re/text.md`); `tools/insert.py` puts
  `script/*.json` into the disc; `tools/build.py --marker` shows each string's number. The marker reaches all 32 scenes
  from a cold boot, and 112 random-play runs (`tools/monkey.py`) ended without a crash. `tools/widths.py` is the width
  gate: 24 text groups, each with a shot, and a px budget per string. Phases 0-4: setup, recon, debug warps, identity
  build, extraction.
- **Next:** phase 6. Before the first batch read "Rules for the English text" in `docs/re/text.md`, and give translators
  the budgets (`tools/widths.py --budget ID ...`; dialogue: 2 lines of 272 px, about 45 letters each). Copy
  `assets/batches.py` into `tools/`. Redraw the graphics text of `docs/re/graphics.md` beside the script batches.
- **Open bugs:** none known.
- **Shortcuts to replace:** `warp.lua` VIEW_TEXT cuts to the length of the original line; `build.py --set ID=TEXT` has no limit.
- **Not verified:**
  - 682 of 9,560 strings were seen and measured in game; the others take their group's budget. Little seen: wild-battle
    talks and results, arena results, healing, two-player screens, raising a monster, evolution. Phase 8 must tour them.
  - Lines the game glues together from several strings: each part has a budget, the sum has not been checked.
  - `battle_quote` (444 strings) and `tbl_titles` (23): nothing found that draws them. Translate them last.
  - Keyboard input in the PCSX-Redux window (scripted input works). Dump hash not compared with Redump. Real hardware.
- **Known change:** the entry fields for the team's name and a new monster's name open blank instead of holding a
  suggestion. Left blank, the game still uses the suggested name.
- **Waiting on the user:** nothing blocking. Question: OP2 (voiced, Japanese subtitles burned in), OP3, OP1 and ED
  need re-encoded movie frames for English, so the patch would carry re-encoded game footage (tens to ~200 MB).
  Default until told otherwise: subtitle them and accept the size. (Two reissues exist: SLPS-02783 and SLPM-87120, as
  listed by psxdatacenter.com.)
