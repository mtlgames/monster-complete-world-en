# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, done (2026-12-26): `release/MonsterCompleteWorld_EN_v1.0.zip` built and verified, not published.
- **Done:** phases 0-9. In phase 9:
  - `tools/release.py` (gates, xdelta, re-apply, audit, zip), README, `docs/release/README.md` (goes in the zip), 4 page
    screenshots.
  - Four agent playtesters on the release candidate (menus and town, dungeon and battle, bosses, all four heroes' rival
    events); reports and rulings in `docs/bugs.md`. Fixed: dashes showing as `?` in empty party slots, the `SEISEKI`
    header, the insert-the-memory-card line. Then toured and reviewed again.
- **Next:** nothing required. Publishing is the owner's call (`references/pipeline.md` §Publish of the skill).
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
- **Waiting on the user:** nothing blocking. Question before publishing: the repainted movies make the patch 83 MB of
  mostly re-encoded game footage. Default taken (D13): accept.
