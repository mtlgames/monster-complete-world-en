# Visual-QA reviewer brief - Monster Complete World

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- `dialogue` sheets come from a string viewer: every row is one line in the dojo's room, whoever speaks, wherever the
  line belongs in the story. The row's name plate and box are cut from one shot; the wall between them is left out. The
  small black text on white above a row is its id, not the game's. Item names and prices in offers are stand-ins;
- some boxes hold one line of two: the next box goes on with the sentence, as in the original. A line may end with a
  comma or "..." for that reason;
- in a `dialogue` row the name plate is not judged: it shows whoever spoke last in that run of the viewer, so it can be
  missing or different on one side;
- a last line that is only a name or a word for the person spoken to ("...,/Chiffon!", "...,/peasant?") is deliberate:
  the original breaks there too, or the name is the player's own and can be longer. Any other one-word last line counts;
- a short last line after "..." or "," ("I will not lose.../Never...") keeps the original's pause;
- the choice window (Yes/No) covers part of the text box, as in the original. An `issue` only if it covers whole letters:
  its ANS label or cursor may touch the feet of the row above;
- a skill's HELP panel leaves Power or Skill Type blank for skills that have none, as in the original;
- in a cup's results the winner's row has no rank, as in the original;
- a new game's name fields open empty on purpose (the names don't fit the letters of the original's default);
- a HELP window is empty for a moment while its line starts to type out;
- `home_trophies` shows locked trophies; their Memories are the `award_...` and `dialogue` sheets;
- films (`movies`, and the end of every `award_...`): the names and tiny labels inside OP3's filmed battles and the
  logo in OP1 and OP3 stay Japanese by ruling; where Japanese lines were painted out the picture may be a little soft.
  An `issue` only if Japanese strokes can still be made out elsewhere or an English line is hard to read;
- `items`: Laughing Manju and Tofu Sculpture have an empty description (the original prints garbage there);
- `new_game_...`: the chosen day ("15") sits a little left in its box; `raise_play` messages start at a fixed place;
- effects: a big word may run across the whole screen, letter by letter ("We will never forget your courage...");
- `tbl_quiz_grid_...` is the name keyboard's table, drawn for real on `new_game` (its last key reads OK there, whatever
  the `strings` sheet shows); `versus_...`: "L1" is cut by the screen's edge, as in
  the original; "Power: Low None" is what the original shows for Finger Shot Plus; the memory card title is spread out;
- `use_30` shows a lone "1", as in the original;
- `strings` sheets show texts from all over the game in one stand-in box: pieces of sentences ("'s HP went up", " is
  poisoned") and leading spaces are normal there. Judge the wording's letters and glyphs, not the place;
- battles, skill effects (`fx_...`), `use_...`, `raise_...` and `arena_win/lose` are frames of a played scene, without a
  Japanese twin. Numbers, characters and effects in motion may overlap; two frames of one screen may look alike;
- small English labels on window frames (MENU, HELP, STATUS, COMMAND, ANS...) are the original's own;
- greyed-out menu rows and item names look broken up: the original's dimming does that;
- "-kun", "-chan", "-san" are kept on purpose, and so are stretched words ("frieeends", "battleee");
- window titles and questions ("Settings", "Items", "Formation", "What will you do?") start at the window's left edge, and
  a window sized to its text may leave up to 12 px free on the right: boxes grow in steps of 13 px, as in the original;
- the arena's names, titles, VS and round title fly in: letters turned or cut at the screen's edge are in motion;
- a skill's name banner in battle passes over the support bubbles (Guard, Speed, Bute...), as in the original;
- the L1/R1 marks touch the text of a page header ("Big Jar P. 1/33"), as in the original;
- place titles use the short name "Tekkon Dojo"; its long name is Ultimate-Style Tekkon Dojo;
- `dojo_help` only walks the list of topics; their texts are in the `dialogue` and `strings` sheets;
- the title logo keeps its Japanese art, with an English caption under it.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
