# Monster Complete World English translation

Unofficial English fan translation of **Monster Complete World** (モンスターコンプリワールド, PlayStation, Idea Factory,
1999, SLPS-01870): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, items, skills, system messages | Translated |
| Pictures with text | Translated; the title logo stays Japanese, with the English title under it |
| Name entry | English letters |
| Movies (intro subtitles, theme lyrics, staff credits) | English |
| Voices | Japanese |

Tested in PCSX-Redux with an SCPH-5500 BIOS; not on real hardware. At start-up the screen stays black for about 20
seconds, as in the original.

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/monster-complete-world-en
cd monster-complete-world-en
# copy your dump to: rom/Monster Complete World (Japan).bin
#   (503,158,656 bytes, CRC32 635FBF5D, SHA-1 a73cb63fe9de1d3d0df85edb5e60b2aa04954d24; the build refuses any
#   other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/monster-complete-world_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Idea Factory's and is included only so
the translation can be checked against it. Monster Complete World is (c) Idea Factory; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
