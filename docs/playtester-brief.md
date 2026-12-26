# Playtester brief - Monster Complete World

You play the translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md`, then return the whole report as your final message.

## How to play
Run from the repo root. `$S` is the folder `python tools/skill.py` prints.
- New session: `python -X utf8 $S/scripts/play.py SESSION --rom build/monster-complete-world_en.cue --state START.sstate`
  (or no `--state` for a cold boot: add `--wait 2400`, then press `start` to skip the movie).
- Next steps: `python -X utf8 $S/scripts/play.py SESSION circle down "right*30" --wait 90`
- One session dir per start state: `work/playtest/<your name>/<start>`. Start states:
  `work/playtest/starts/ev_<block>.sstate` (an event scene), `work/states/scenes/<scene>.sstate` (menus, facilities,
  dungeon, battle).
- Buttons: circle confirms, cross cancels, d-pad moves, triangle/square/l1/r1/start as the screen says.
- Turn budget: 60 calls. Read each shot.

## Watch for
Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word,
a page ending mid-sentence, an empty box; typos, a name that differs from `glossary.md`, a menu label that does not
say what the option does, an answer that does not fit its question; freezes, black screens, dead input.
Open each menu entry once and back out; read every dialogue page.

Known and not to be reported: team, new monster and Karasumaru name fields open blank; the Japanese title logo and
the names inside OP3's battle footage stay Japanese. Event scenes are reached by a debug warp, so the backdrop or
speaker may look out of place. Before filing anything odd, replay the step on the original
(`--rom "rom/Monster Complete World (Japan).cue"`, a separate session, cold boot or JP state in
`work/states/jp/`): if the original does the same, say so in the line.

## Report
`### Route` (what you reached, steps used), `### Issues` (most severe first, one line each:
`- [ ] step NNNN - severity - session - screen - what is wrong - quoted text`; severity blocker/text/wording; write
"none" if none), `### Notes`.
