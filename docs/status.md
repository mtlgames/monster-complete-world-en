# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (not started). Last build: `build/monster-complete-world_en.cue`, cold-boot smoke ok (2026-12-26), all 32 debug scenes reached and looked at (2026-12-25, before the review fixes).
- **Phase 7 done:** `tools/insert_check.py` (build, tests, lint, no writes outside allowed disc ranges, polish
  ticked). Polish Minors applied; second-round story Minors waived, one Important overruled (see the verdict).
  The phase 7 review's 3 Important findings are fixed (lint in the check; tests unpack their own disc and insert the
  shipped English; `romdiff` checks logged EXE writes, narrow name fields, movie sub-headers/audio, asm hooks). Its 4
  Minors are open (`../.harness/reviews/monster-complete-world-en-phase7.md`). Not checked: movie frames without text
  being byte-identical.
  Phase 8 must look at the birthday picker's 29-30 row (`exe_000be8`, not seen in game since the change).
- **Phase 6 review:** its 4 Important findings are fixed (OP3's subtitle and title times, the label rects that left Japanese pixels, Karasumaru's
  full name); its Minors are in `docs/polish.md`.
- **Done:** phase 6: all 9,673 entries are in English (26 batch reviews, story pass over 11 chapters), the graphics
  (`gfx/labels.tsv`, `tools/gfx.py`) and the four movies (`gfx/movies.tsv`, `tools/movie.py`) are redrawn and part of
  the build. `tools/translation_done.py` checks all of it; the story verdicts it reads are in `work/` (not in git).
  Phases 0-5: setup, recon, debug warps, identity build, extraction, English text engine.
- **Next:** phase 8: tour in the emulator, contact sheets, visual-QA verdicts. A text change re-opens its story chapter:
  `batches.py chapters`, `qa_gate.py init`, `tools/review.py story`, `qa_gate.py verdict`.
- **Open bugs:** none known.
- **Shortcuts to replace:** `warp.lua` VIEW_TEXT cuts to the length of the original line; `build.py --set ID=TEXT` has no limit.
- **Not verified:**
  - Little seen in game: wild-battle talks and results, arena results and rounds, healing, two-player screens, raising
    a monster, evolution, the battle effects with redrawn lettering. Phase 8 must tour them.
  - Movies: OP1, OP3 and the first half of OP2 seen in the emulator; the rest of OP2 and ED only decoded with ffmpeg. The seams where the Japanese was
    painted out are visible for 2-3 frames at some fades.
  - Name readings nobody confirms: staff and contest winners (Tomohiro Uchiyama, Koichi Jin, Naoto Kubono, "Great King
    Osamu Kuwabara" and others), the band name "Cats".
  - `battle_quote` (444 strings), `tbl_titles` (23) and the teams' `partner` field: nothing found that draws them.
  - Lines the game glues together from several strings: each part has a budget, the sum was only checked where seen.
  - Keyboard input in the PCSX-Redux window (scripted input works). Dump hash not compared with Redump. Real hardware.
- **Known change:** the entry fields for the team's name, a new monster's name and Karasumaru's name (longer than the 8
  cells) open blank instead of holding a suggestion. Left blank, the game still uses the suggested name.
- **Waiting on the user:** nothing blocking. Question: the repainted movies (OP1, OP2, OP3, ED) make the patch carry
  re-encoded game footage (a trial xdelta was 89 MB). Default until told otherwise: accept the size.
