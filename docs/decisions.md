# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers in the unattended run's prompt.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-25 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-25 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-25 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-25 | Abbreviations | engine work first (default), abbreviate | Skill default, not ruled by the owner: full names and terms, engine work first. |
| D5 | 2026-12-25 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-25 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-25 | Review agent for independent reviews | claude, codex, opencode, antigravity | `antigravity:gemini-4-neon-high` through the skill's `review_agent.py` (the harness's setting). |
| D8 | 2026-12-25 | Publishing | release on GitHub, stop before | Commit and push to main; never run `gh release create` or change the repo's visibility. The run ends at a built, verified release zip. |
| D9 | 2026-12-25 | Title logo (applies D5) | redraw, caption | No official English logo was found: the art stays, with "Monster Complete World" under it on the title screen and at the end of OP3. |
| D10 | 2026-12-25 | Movies | leave Japanese, re-encode the frames | Default taken, not ruled by the owner: the Japanese letters are painted out and English drawn in with the same fades (`tools/movie.py`). The patch carries the changed frames, so it will be large. Also by default (2026-12-26): the names in OP3's filmed battles (clips a few px high) stay Japanese; the arena's sign in the ending film is redrawn as ARENA. |
| D11 | 2026-12-25 | Staff names with more than one reading | leave Japanese, best guess | Hepburn of the most common reading; no source confirms them (list in `docs/status.md`). |
| D12 | 2026-12-25 | One Japanese string with two meanings (月 = Monday and month) | one compromise text, two texts | Two texts: `OTHER_USE` in `tools/insert.py` gives single uses their own English. |
| D13 | 2026-12-26 | Patch size: the repainted movies carry re-encoded game footage (83 MB patch; patchaudit counts 86 MB carried, its limit is 16) | accept, leave the movies Japanese, subtitle at run time | Accept (follows D10), confirmed by the owner 2026-12-27 before publishing; `MAX_CARRY_MB = 96` in `tools/release.py`. |
| D14 | 2026-12-26 | Review agent (replaces D7) | - | `codex`: this run's harness prompt names it and wins over D7. |
| D15 | 2026-12-27 | Publishing v1.0 (replaces D8 for this release) | publish as is, movies stay Japanese, keep private | The owner chose publish as is: repo public, release `v1.0` on GitHub. Later releases still wait for the owner to ask. |
