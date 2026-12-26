# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, done. v1.0 published 2026-12-27 (repo public):
  https://github.com/mtlgames/monster-complete-world-en/releases/tag/v1.0
- **Disk:** cleaned with `tools/clean.py` after publishing: `build/`, `.venv`, the downloaded tools and most of `work/` are
  gone. Fetch the tools again (`AGENTS.md` §Paths) before a build. `work/states` and the QA verdicts are kept.
- **Same bytes:** v1.0 was built with Python 3.12.2, OpenCV 4.11.0, numpy 1.26.4, Pillow 11.3.0, and a fresh clone gives the
  same disc. With OpenCV 5.1, numpy 2.5.5, Pillow 13.0.0 the repainted movies come out with other bytes.
- **Done:** phases 0-9. In phase 9:
  - `tools/release.py` (gates, xdelta, re-apply, audit, zip), README, `docs/release/README.md` (goes in the zip), 4 page
    screenshots.
  - Four agent playtesters on the release candidate (menus and town, dungeon and battle, bosses, all four heroes' rival
    events); reports and rulings in `docs/bugs.md`. Fixed: dashes showing as `?` in empty party slots, the `SEISEKI`
    header, the insert-the-memory-card line. Then toured and reviewed again.
- **Next:** nothing required. Bug reports come in as GitHub issues.
- **Open bugs:** none known.
- **After a change:** code or string changes in the EXE make every state stale: run `tools/retour.sh` (75 min). Films,
  graphics and event text do not. A text change re-opens its story chapter: `batches.py chapters`, `qa_gate.py init`,
  `tools/review.py story`, `qa_gate.py verdict`. Then `tools/release.py --version X.Y`.
- **Shortcuts to replace:** `warp.lua` VIEW_TEXT cuts to the length of the original line; `build.py --set ID=TEXT` has no limit.
- **Not verified:**
  - Film frames without text being byte-identical.
  - A whole playthrough. Later dungeons are only covered through the string viewer and the event warps.
  - Films: the picture is a little soft for a few frames where the Japanese was painted out, most at fades.
  - Name readings nobody confirms: staff and contest winners (Tomohiro Uchiyama, Koichi Jin, Naoto Kubono, "Great King
    Osamu Kuwabara" and others), the band name "Cats".
  - `battle_quote` (444 strings), `tbl_titles` (23) and the teams' `partner` field: nothing found that draws them.
  - Keyboard input in the PCSX-Redux window (scripted input works). Dump hash not compared with Redump. Real hardware.
  - The zip's patch with a patcher other than xdelta3 3.1.0.
- **Known change:** the entry fields for the team's name, a new monster's name and Karasumaru's name (longer than the 8
  cells) open blank instead of holding a suggestion. Left blank, the game still uses the suggested name.
- **Waiting on the user:** nothing.
