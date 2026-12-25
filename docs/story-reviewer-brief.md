# Story reviewer brief - Monster Complete World

You read one chapter of a Japanese to English fan translation of a 1999 PS1 monster-raising RPG straight through, in
story order, the way a player meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents, no commands. Your final message is the report.

## Inputs (below, in this prompt, or as paths in the dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before
  judging, to its last line, `## END - N entries`. A chapter may come in parts: then judge the part you have.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character),
  `glossary.md` (rulings at the top).
- Each event block (eve_NNNN) is a short talk of its own, one of several the player may meet in any order: blocks are
  alternatives, not one long scene. Chapters 10-11 are menus, tables and battle cries: there judge consistent wording,
  glued fragments and each monster's voice.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

Report only real problems: no praise, no line that is fine, no alternative that is merely different. Suggested lines
keep the codes and fit: at most two `{nl}`-separated lines of 45 letters in dialogue, no longer than now elsewhere.

## Already ruled (don't report again)
- 木の実 is the item "Tree Nut", so dialogue says "tree nuts".
- Axel spells 実力 wrong on purpose: S! K! E! L!
- `eve_1038` is Cookie (さん, casual, sleepy), not Lato, who says 様.
- Kuku's ふふっ is "Hehe...".
- `exe_13e608` keeps its blank (the number is right-aligned); `mc_title_1329` is as wide as the console allows.
- The teams' `partner` words are never drawn by the game.
- Glued fragments were checked in the code: `<monster> rebels with <skill> on its own!`, `<hero>: <item> wanted`,
  `Whoa!! <monster>, a mutation!`, `Today: C, B, A rank tournaments are held`.

- `eve_1040`-`eve_1046` are Karasumaru (俺/オレ, ヤツ, おまえ), not Jeda: terse and casual is right.
- Stammer capitals, laughs (Hehe, Heehee) and drawn-out cries were polished once; report them only if they change
  the meaning.

## Report (exactly this form)
### Issues
#### Critical
(continuity break, reveal given away, wrong speaker)
#### Important
(voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor
(deferred to the polish pass)
Each on one line: `id - JP gist - problem - suggested EN: <the whole new line>`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
