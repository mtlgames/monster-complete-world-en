"""monkey.py: random button presses from saved scene states, to open every menu of the marker build and log its texts.

    python -X utf8 tools/monkey.py --states work/states/marker --out work/qa/monkey --seeds 1,2 [--scenes shop,guild]

Each run loads one state, fills party, bag and album (tools/debug/cheat.lua), presses random buttons and logs every
text (tools/debug/textlog.lua). Then: python -X utf8 tools/boxlog.py work/qa/monkey
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(job):
    state, seed, args = job
    out = args.out / f"{state.stem}_{seed}"
    cmd = [sys.executable, "-X", "utf8", "tools/sk.py", "emu.py", args.rom, "--out", str(out), "--state-in", str(state),
           "--script", "tools/debug/textlog.lua", "--var", f"MONKEY={seed}", "--frames", str(args.frames),
           "--shot-every", str(args.shot_every)]
    if not args.no_cheat:
        cmd += ["--script", "tools/debug/cheat.lua", "--var", f"FIRST_MONSTER={seed * 13 % 180 + 1}",
                "--var", f"FIRST_ITEM={seed * 5 % 98 + 1}"]
    for v in args.var:
        cmd += ["--var", v]
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "stdout.txt", "w", encoding="utf-8") as f:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode
    log = out / "log.txt"
    texts = log.read_text(encoding="utf-8", errors="replace").count("TXT ") if log.exists() else 0
    print(f"{out.name}: exit {rc}, {texts} texts", flush=True)
    return rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="build/marker.cue")
    ap.add_argument("--states", type=Path, default=ROOT / "work/states/marker")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/monkey")
    ap.add_argument("--scenes", help="comma-separated state names (default: all)")
    ap.add_argument("--seeds", default="1")
    ap.add_argument("--frames", type=int, default=5000)
    ap.add_argument("--shot-every", type=int, default=250)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--var", action="append", default=[])
    ap.add_argument("--no-cheat", action="store_true")
    args = ap.parse_args()
    names = args.scenes.split(",") if args.scenes else sorted(p.stem for p in args.states.glob("*.sstate"))
    jobs = [(args.states / f"{n}.sstate", int(s), args) for s in args.seeds.split(",") for n in names]
    with ThreadPoolExecutor(args.jobs) as pool:
        bad = sum(rc != 0 for rc in pool.map(run, jobs))
    print(f"{len(jobs) - bad}/{len(jobs)} runs finished")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
