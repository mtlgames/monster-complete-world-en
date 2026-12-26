# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator, done (2026-12-26, `tools/qa_check.py` exits 0). Phase 9 is next.
- **Done:** phases 0-8. In phase 8:
  - `tools/tour.py` (menus, battles, effects, arena, awards, versus, raising), `tools/viewer.py` (every string in the
    game's own box), `tools/textcov.py` (every string was shown), `tools/qa_check.py` (the phase's check).
  - 1,363 contact sheets reviewed by the review agent, none open; 9,391 of 9,391 strings shown in the game's boxes.
  - Fixed from it: a freeze on two items without a description and one in the memory card's DATA window (same cause:
    the engine followed junk), off-centre prompts, columns that did not line up, the placeholder skill's lettering, the
    arena's sign and leftovers in the ending film, smudges in the intro film, and more (git log).
- **Next:** phase 9: `tools/release.py`, agent playtests on the release candidate, README, zip. Never publish.
- **Open bugs:** none known.
- **After a change:** code or string changes in the EXE make every state stale: run `tools/retour.sh` (it was put together
  from the scripts used here; the joined version itself has only had a syntax check). Films, graphics and event text do not. A text change
  re-opens its story chapter: `batches.py chapters`, `qa_gate.py init`, `tools/review.py story`, `qa_gate.py verdict`.
- **Shortcuts to replace:** `warp.lua` VIEW_TEXT cuts to the length of the original line; `build.py --set ID=TEXT` has no limit.
- **Not verified:**
  - Film frames without text being byte-identical.
  - A whole playthrough. Later dungeons are only covered through the string viewer and the event warps.
  - Films: the picture is a little soft for a few frames where the Japanese was painted out, most at fades.
  - Name readings nobody confirms: staff and contest winners (Tomohiro Uchiyama, Koichi Jin, Naoto Kubono, "Great King
    Osamu Kuwabara" and others), the band name "Cats".
  - `battle_quote` (444 strings), `tbl_titles` (23) and the teams' `partner` field: nothing found that draws them.
  - Keyboard input in the PCSX-Redux window (scripted input works). Dump hash not compared with Redump. Real hardware.
- **Known change:** the entry fields for the team's name, a new monster's name and Karasumaru's name (longer than the 8
  cells) open blank instead of holding a suggestion. Left blank, the game still uses the suggested name.
- **Waiting on the user:** nothing blocking. Question: the repainted movies (OP1, OP2, OP3, ED) make the patch carry
  re-encoded game footage (a trial xdelta was 89 MB). Default until told otherwise: accept the size.
