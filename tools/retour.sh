#!/bin/bash
# retour.sh [films]: all of phase 8's evidence again for the present sources, then the chunks to review (75 min; run it
# in the background, log to a file). Needed after any change to the EXE (code or strings). `films` also plays the four
# films, needed only when gfx/movies.tsv or tools/movie.py changed. Ends with DONE; any other end is a failure.
#   bash tools/retour.sh > work/retour.log 2>&1
#   review: for each work/qa/chunks/*.txt, skill script vqa.py (--brief docs/visual-qa-brief.md --glossary glossary.md
#   --jp work/qa/tour_jp --verdicts work/qa/verdicts), then tools/qa_check.py
T="python -X utf8"
G="$(python tools/skill.py)/scripts/qa_gate.py"
EN=build/monster-complete-world_en.cue
mkdir -p work/qa/old
die() { echo "FAILED: $1"; exit 1; }

$T tools/build.py > work/build.log 2>&1 || die build
$T tools/check.py > work/check.log 2>&1 || die check
$T tools/sk.py scene_states.py regen tools/debug/scenes.tsv --rom $EN --warp tools/debug/warp.lua \
  --out work/states/scenes --jobs 8 > work/regen_en.log 2>&1 || die "scene states"

# a whole tournament, for the state just before the awards (docs/re/debug.md)
$T tools/sk.py emu.py $EN --out work/qa/award --state-in work/states/scenes/arena_apply.sstate \
  --script tools/debug/textlog.lua --script tools/debug/tour.lua --var "TOUR='arena_win'" --frames 27000 \
  --state-every 500 > work/award.txt 2>&1 &
award=$!
$T tools/tour.py en card_1 --jobs 1 || die card_1  # the two-player flows load its save
flows=$($T -c "
import sys
sys.path.insert(0, 'tools')
import tour
print(*[f for f in tour.FLOWS if not f.startswith('award_') and f != 'card_1'])")
$T tools/tour.py en $flows --jobs 7 > work/tour_en.txt 2>&1 || die "tour (work/tour_en.txt)"
wait $award || die "award run"
$T - <<'E' || die "award state"
import glob, re, shutil
hit = "The winner is".encode().hex()
at = next(int(l.split()[1]) for l in open("work/qa/award/log.txt", encoding="utf-8", errors="replace")
          if l.startswith("TXT") and hit in l)
states = {int(re.search(r"s(\d+)\.sstate", p)[1]): p for p in glob.glob("work/qa/award/s*.sstate")}
shutil.copy(states[max(n for n in states if n < at - 60)], "work/states/scenes/award.sstate")
E
$T tools/tour.py en $(seq -f award_%g 967 980) --jobs 8 > work/tour_aw.txt 2>&1 || die "awards (work/tour_aw.txt)"
$T tools/sk.py emu.py $EN --out work/qa/hero --state-in work/states/scenes/home.sstate \
  --script tools/debug/interlude.lua --var TYPE=5 --frames 1800 > work/hero.txt 2>&1 || die hero

if [ "$1" = films ]; then
  play() {
    rm -f work/qa/mov_$1/[0-9]*.png
    $T tools/sk.py emu.py $EN --out work/qa/mov_$1 --script tools/debug/movie.lua --var "MOVIE='$1'" --var "EVERY=$3" \
      --frames $2 > work/mov_$1.txt 2>&1 || echo "FAILED: film $1"
  }
  play ED 8400 60 & play OP1 7000 90 & play OP2 14200 90 & play OP3 8000 90 & wait
  $T tools/film_sheets.py OP1 OP2 OP3 ED || die "film sheets"
fi

# every string in the game's box: the dialogue, docs/viewer_strings.txt, then what random battles missed this time
rm -rf work/qa/view/en/more_p000
$T tools/viewer.py en --jobs 8 > work/viewer_en.txt 2>&1 || die viewer
$T tools/viewer.py en --ids @docs/viewer_strings.txt --jobs 8 > work/viewer_en2.txt 2>&1 || die "viewer strings"
$T tools/viewer.py sheets
$T tools/viewer.py sheets --ids @docs/viewer_strings.txt
$T tools/textcov.py work/qa/runs/en work/qa/view/en --list 2>/dev/null | grep "^[a-z]" | grep -v "^work" > work/more.txt
if [ -s work/more.txt ]; then  # the viewer numbers its runs from loose_p000: keep the first set's aside
  rm -rf work/qa/old/*_keep
  mv work/qa/view/en/loose_p000 work/qa/old/loose_keep
  mv work/qa/tour/strings work/qa/old/strings_keep
  mv work/qa/tour_jp/strings work/qa/old/strings_jp_keep
  $T tools/viewer.py en --ids @work/more.txt --jobs 4 < /dev/null > work/viewer_more.txt 2>&1; more=$?
  $T tools/viewer.py sheets --ids @work/more.txt
  rm -rf work/qa/tour/strings_more work/qa/tour_jp/strings
  mv work/qa/tour/strings work/qa/tour/strings_more
  mv work/qa/view/en/loose_p000 work/qa/view/en/more_p000
  mv work/qa/old/loose_keep work/qa/view/en/loose_p000
  mv work/qa/old/strings_keep work/qa/tour/strings
  mv work/qa/old/strings_jp_keep work/qa/tour_jp/strings
  [ $more = 0 ] || die "viewer, last strings"
fi
$T tools/textcov.py work/qa/runs/en work/qa/view/en > work/textcov.txt 2>&1 || die "strings not shown (work/textcov.txt)"

$T tools/qa_check.py proofs || die proofs  # then look at work/qa/shots/gfx
$T "$G" init work/qa/manifest.tsv work/qa/tour --glob "*.png" --build $EN || die manifest
rm -f work/qa/chunks/*.txt
$T "$G" todo work/qa/manifest.tsv work/qa/verdicts --size 36 --out-dir work/qa/chunks
echo DONE
