# Translator brief - Monster Complete World (PS1, 1999)

You translate part of the Japanese script into English for a fan patch. A light, funny monster-raising RPG full of
eccentric rivals, with a serious main plot. Work only on the batches named in your dispatch, one at a time in the order
given, each to a passing check before the next. Do all translation yourself, line by line: no subagents, no scripts that
generate the English, no machine translation.
Read files over ~4 KB in parts (Read with offset/limit, about 60 lines at a time); a whole read may come back cut.

## Read first
1. `docs/style-reference.md`: voices and approved pairs. Match them.
2. `build/terms_<batch>.txt`: binding terms for this batch. `glossary.md`: rulings and style rules at the top.
3. `docs/synopsis.md`: plot, who is who, late reveals.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>group<TAB>limit<TAB>Japanese`. The id `eve_0123_004_0` is block 123, line 4: lines with the same
block number are one scene in order, one message box each. "Page to Tina" means Page speaks to the hero Tina; "Page / Tina"
is a dialogue between the two (work out who says each line from its voice). Repeated lines are left out of the batch,
so a scene can have a gap. The limit `272px x2` is the box: about 45 letters per line, 2 lines. `{nl}` breaks a line.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`. You place `{nl}`
yourself: there is no automatic wrapping. Break where a phrase ends, use as few lines as fit, never leave one short word
alone on the second line.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK. It measures
pixels, lines, codes and terms. Dry-run a line: `python -X utf8 tools/batches.py fit "text{nl}more" --id <id>`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible, per the voice table. Neutral prose for a marked voice is an error.
- Terms exactly as in the terms file. Never abbreviate to fit. If a line can't fit without losing meaning, keep the
  meaning as short as you can and report it as `LONG: id`.
- `・・` pauses are `...`; a line of dots is `...`. Keep the pause where the Japanese has it (leading or trailing).
- Copy every code: `{hero}`, `{item}`, `{var_s}`, `{c1}`, `{c0}`. Colour the English of the same words. `{hero}さん` is
  `{hero}-san`. The player is never "he" or "she". No a/an right before `{item}`. `{var_s}` already includes G.
- No `#`, no backquote; no `;` in item and monster descriptions.
- Lines that hold two choices separated by `{nl}` (はい{nl}いいえ) keep both, one per line: `Yes{nl}No`.
- Item and monster descriptions: 1-2 lines, a full sentence with a full stop; the joke in the description must land.
- Announcer lines and menu parts can be the end or the start of a sentence whose other half is a name: when the Japanese
  starts with a particle (の勝利ですっ！), write English that follows a name ("wins it!").

## Consistency
Never edit `glossary.md`, `tools/` or `script/`. For a recurring name or term not in the terms file, pick a form, use it
consistently, and report it. Don't commit.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
