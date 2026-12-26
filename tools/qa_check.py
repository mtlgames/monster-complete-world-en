"""qa_check.py: phase 8's done-when in one command. Exits 0 only if all of it holds.

- the build boots cold to its title menu
- every contact sheet of the tours has an ok/fixed verdict, for this build, and docs/polish.md is ticked
- every string of the script was shown in some run
- texts meant to be centred are (docs/centred.tsv: shot, x,y,w,h inside its box; `inkbox.py`)
- every block of gfx/labels.tsv and gfx/movies.tsv has its proof shot, work/qa/shots/gfx/<block>.png

    python -X utf8 tools/qa_check.py        (needs the tours' output in work/qa)
    python -X utf8 tools/qa_check.py proofs (makes the proof shots from docs/gfx_proofs.tsv; look at them)
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import gfx
import movie

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "work/qa/shots"


def missing_proofs(names, shots):
    return sorted(n for n in names if not (shots / f"{n}.png").exists())


def make_proofs():
    """One zoomed picture a block: its crop of each shot, stacked. A shot that is gone fails here."""
    out = SHOTS / "gfx"
    out.mkdir(parents=True, exist_ok=True)
    for line in (ROOT / "docs/gfx_proofs.tsv").read_text(encoding="utf-8").splitlines():
        if not line or line[0] == "#":
            continue
        block, shots, rect = line.split("\t")
        x, y, w, h = (int(v) for v in rect.split(","))
        zoom = 3 if w <= 320 else 1
        parts = [Image.open(ROOT / "work/qa" / s).convert("RGB").crop((x, y, x + w, y + h)) for s in shots.split(";")]
        page = Image.new("RGB", (w, h * len(parts)))
        for i, part in enumerate(parts):
            page.paste(part, (0, h * i))
        page.resize((page.width * zoom, page.height * zoom), Image.NEAREST).save(out / f"{block}.png")


def main():
    sk = ["tools/sk.py"]
    parts = {
        "smoke": sk + ["emu.py", "build/monster-complete-world_en.cue", "--out", "work/qa/smoke", "--route",
                       "tools/routes/boot.txt", "--smoke"],
        "verdicts": sk + ["qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"],
        "strings": ["tools/textcov.py", "work/qa/runs/en", "work/qa/view/en"],
    }
    centred = [line.split("\t") for line in (ROOT / "docs/centred.tsv").read_text(encoding="utf-8").splitlines()
               if line and line[0] != "#"]
    for shot, *rects in centred:
        parts[f"centred: {shot}"] = sk + ["inkbox.py", str(ROOT / "work/qa/runs/en" / shot), *rects]
    with ThreadPoolExecutor(4) as ex:
        runs = ex.map(lambda a: subprocess.run([sys.executable, "-X", "utf8", *a], cwd=ROOT, stdin=subprocess.DEVNULL,
                                               capture_output=True, text=True, encoding="utf-8"), parts.values())
        failed = 0 if centred else 1
        for name, r in zip(parts, runs):
            failed += r.returncode != 0
            last = (r.stdout + r.stderr).strip().splitlines()[-1 if r.returncode == 0 else -6:]
            print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {name}: " + "\n     ".join(last), flush=True)
    names = [n for n, _, rows in gfx.load() if any(r[-1] for r in rows)] + [n for n, cues in movie.load().items() if cues]
    missing = missing_proofs(names, SHOTS / "gfx")
    print(f"{'FAIL' if missing else 'ok  '} proof shots: {len(names) - len(missing)} of {len(names)}; missing: {missing}")
    return bool(failed or missing)


if __name__ == "__main__":
    sys.exit(make_proofs() if sys.argv[1:] == ["proofs"] else main())
