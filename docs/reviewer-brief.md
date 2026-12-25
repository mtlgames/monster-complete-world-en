# Translation reviewer brief - Monster Complete World

You review one batch of a Japanese to English fan translation of a 1999 PS1 monster-raising RPG (comedy, eccentric
rivals, a light story). Read-only: no edits, no git, no subagents, no commands. The check tool already enforced ids,
control codes, encoding, width (dialogue: 2 lines of about 45 letters), glossary spellings and stub lines: judge
translation quality. Your final message is the report; the controller saves it.

## Inputs (below, in this prompt, or as paths in the dispatch)
- Pairs: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, to the last line,
  `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voices), `docs/synopsis.md` (plot, chapters).
- `{hero}` the player's name, `{c1}..{c0}` coloured words, `{nl}` line break. Other fields in braces are game values.
- Speakers: eve blocks 0-499 run rival by rival; `docs/synopsis.md` names blocks and speakers.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly; honorific relationships stable within a scene.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row: quirks, register (a king's formality, a thug's swagger, a child's
  cuteness) and emotional intensity must come through, not be normalised into neutral prose. Register markers flatten
  most often: old-man じゃ/のう/わし, rough ぜ/ねぇ/っス, feminine かしら/わよ/のね.
- Naturalness, against the glossary's Style rules.
- Menu text: a label or fragment the game glues to a name or number must read right after gluing.

Report only real problems: no praise, no line that is fine, no alternative that is merely different. A suggested line
keeps the codes of the original English and fits: at most two `{nl}`-separated lines of 45 letters in dialogue, no
longer than the current line elsewhere.

## Report (exactly this form)
### Issues
#### Critical
(meaning reversed, broken grammar around a field, wrong speaker)
#### Important
(clear mistranslation, glossary inconsistency, a character's voice flattened, joke dead)
#### Minor
(style; deferred to one polish pass)
Each on one line: `id - JP gist - problem - suggested EN: <the whole new line>`.
### Assessment
Approved | Needs fixes - one sentence why. N entries read.
