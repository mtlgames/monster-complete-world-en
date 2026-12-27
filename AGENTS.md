# Monster Complete World (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `python tools/skill.py` prints its folder). Read its SKILL.md before ROM, text or QA work.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 tools/build.py`        -> `build/monster-complete-world_en.cue` + `.bin` (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Insert:   `python -X utf8 tools/insert_check.py` (phase 7: build, check, lint, no writes outside allowed disc ranges, polish ticked)
- Smoke:    `python -X utf8 tools/sk.py emu.py build/monster-complete-world_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (cold boot to the title menu)
- Warp:     `python -X utf8 tools/sk.py emu.py <cue> --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='dojo'" --frames 14000` (names: `tools/debug/scenes.tsv`; `ev_<block>` = any event; `docs/re/debug.md`). All states: `scene_states.py regen` as in `docs/status.json` phase 2. Never ask the user to play to a scene
- Marker:   `python -X utf8 tools/build.py --marker` -> `build/marker.cue`, every text shows its number (`work/marker.json`: number -> string id). `--set ID=TEXT` tries one line
- Widths:   `python -X utf8 tools/widths.py` (the width gate; `--budget ID ...` prints a string's px and lines). Text rules: `docs/re/text.md`
- QA:       `python -X utf8 tools/qa_check.py` (phase 8: smoke, sheet verdicts, every string shown, centring, graphics proof shots)
- Re-tour:  after any change to the EXE (code, strings): `bash tools/retour.sh > work/retour.log 2>&1` (75 min, all QA evidence again; its header says how to review the changed sheets)
- Tours:    by hand: after a build, regenerate the states (Warp), then `python -X utf8 tools/tour.py en|jp [flow ...]` (menus, battles, effects) and `python -X utf8 tools/viewer.py en|jp|sheets [--ids ...]` (every string in the game's box); sheets land in `work/qa/tour`, verdicts by the skill's `qa_gate.py`/`vqa.py` with `docs/visual-qa-brief.md`
- Release:  `python -X utf8 tools/release.py` (written in phase 9: patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original dump: `rom/Monster Complete World (Japan).bin` + `.cue` (SLPS-01870, one data track; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-3`, `python -X utf8 tools/sk.py fetch_emu.py pcsx --version qa-3`; `sk.py` runs any skill script; gitignored; emu.py writes its settings each run). Real BIOS: `tools/sk.py fetch_emu.py psx-bios` -> `tools/bios/scph5500.bin`.
- Tools, same script: `armips` (v0.11.0), `mkpsxiso` (v2.30, also `dumpsxiso`), `xdelta3` (v3.1.0), each in `tools/<name>/`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (from phase 4). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Cold boot is slow: black until about frame 1300, and Start before the opening movie does nothing. Use `--frames 2700` for `--selfcheck` (the default 900 is a black screen).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
