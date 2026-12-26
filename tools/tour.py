"""tour.py: play the QA flows of tools/debug/tour.lua on either disc and make their contact sheets.

    python -X utf8 tools/tour.py en|jp [flow ...] [--jobs 6]     (default: every flow)

Shots and text log: work/qa/runs/<side>/<flow>/; sheets: work/qa/tour/<flow>/NN.png (en), work/qa/tour_jp/<flow>/NN.png,
the same shots in the same places on both. A flow starts from a state of tools/debug/scenes.tsv: regenerate those after
a build (docs/status.json, phase 2).
"""
import argparse
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from skill import SCRIPTS

sys.path.append(SCRIPTS)
import pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SIDES = {"en": ("build/monster-complete-world_en.cue", "work/states/scenes", "tour"),
         "jp": ("rom/Monster Complete World (Japan).cue", "work/states/jp", "tour_jp")}
# flow: (state, frames at most, (x, y, w, h) crop or None)
FLOWS = {
    "album": ("dgn_album", 20000, (0, 8, 320, 190)),
    "album_pages": ("dgn_album", 3000, None),
    "items": ("dgn_items", 12000, (0, 8, 320, 210)),
    "skills": ("dgn_monster", 4000, None),
}
# menu walks (tour.lua: WALKS)
FLOWS |= {name: (state, 8000, None) for state, names in {
    "formation": "home_party home_release home_sort", "items": "home_items", "calendar": "home_calendar",
    "trophies": "home_trophies", "dojo_help": "dojo_help", "park": "park_talk", "shop_buy": "shop_buy", "shop_trade": "shop_sell",
    "title": "title_menu title_song title_new", "name_entry": "new_game new_game_30 new_game_29",
    "town": "town_help town_go", "home": "home_out",
    "dojo_talk": "dojo_deposit dojo_download dojo_leave dojo_pickup", "dojo": "dojo_menu dojo_heal", "shop": "shop_talk",
    "dgn_items": "dgn_out", "guild": "guild_menu guild_save", "guild_dungeons": "guild_list", "summon": "summon_menu summon_load",
    "arena": "arena_menu", "arena_apply": "arena_apply", "dgn_config": "dgn_config", "dgn_hero": "dgn_hero",
    "dgn_formation": "dgn_formation", "dgn_monster": "dgn_care dgn_play"}.items() for name in names.split()}
FLOWS |= {f"stress_{n}": FLOWS[n] for n in "home_party home_release home_sort home_items dgn_care dgn_formation "
          "shop_sell dojo_deposit dojo_menu arena_apply".split()}  # widest names, full lists
FLOWS |= {n: ("dungeon", 15000, None) for n in "card_0 card_1 card_2 card_3 card_5 card_reload".split()}
FLOWS |= {f"season_{n}": ("town", 4000, None) for n in range(535, 539)}
FLOWS |= {f"cup_{n}": ("arena_apply", 4000, None) for n in range(967, 981)}
# mashed flows: the two discs drift apart, so their sheets get no Japanese twin, and frames that show nothing new go
MASH = {f"battle_{n}": ("dungeon", 30000, None) for n in "win lose learn refuse swap befriend items defend run".split()}
MASH |= {f"battle_{n}": ("dungeon", 30000, None) for n in "evolve force1 force2 force3".split()}
MASH |= {"stress_battle": ("dungeon", 12000, None)}
MASH |= {f"raise_{n}": ("dgn_monster", 8000, None) for n in "feed cure play".split()}
MASH |= {f"use_{n}": ("dgn_items", 4000, None) for n in range(1, 49)}
MASH |= {f"fx_{n}": ("dungeon", 12000, None) for n in [*range(36), 39, 40, 61, 72, 117, 121, 128, 129, 130, 131, 140, 144]}
MASH |= {f"arena_{n}": ("arena_apply", 45000, None) for n in ("win", "lose")}
MASH |= {f"award_{n}": ("award", 6000, None) for n in range(967, 981)}
MASH |= {f"versus_{n}": ("summon", 25000, None) for n in ("fight", "trade")}  # after card_1, whose save they load
FLOWS |= MASH
SHOT = "[0-9][0-9][0-9][0-9]_*.png"


def fresh(shots, change=0.035):
    """The shots that differ from every kept one in more than `change` of their pixels (a message box is about 5%)."""
    kept, seen = [], []
    for p in shots:
        im = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)[::2, ::2]
        if all(im.shape != s.shape or (np.abs(im - s).max(2) > 40).mean() > change for s in seen):
            kept.append(p)
            seen.append(im)
    return kept


def one_skill_a_sheet(shots):
    """An effect flow: for each skill the menu and five frames spread over its effect."""
    out = []
    for skill in dict.fromkeys(p.stem.split("_")[1] for p in shots if "_fx" in p.stem):
        first = next(i for i, p in enumerate(shots) if p.stem.endswith("_" + skill))
        frames = fresh([p for p in shots if p.stem.endswith("_" + skill)], 0.02)
        out += [shots[first - 1]] + [frames[len(frames) * k // 5] for k in range(5)]
    return out


def sheets(side, flow, out, crop):
    """Six shots a sheet, two across, at twice the size."""
    folder = ROOT / "work/qa" / SIDES[side][2] / flow
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    shots = sorted(out.glob(SHOT))
    if flow in MASH:
        if side == "jp":
            return len(shots)
        shots = one_skill_a_sheet(shots) if flow.startswith("fx_") else fresh(shots)
    for i in range(0, len(shots), 6):
        tiles = []
        for p in shots[i:i + 6]:
            im = Image.open(p).convert("RGB")
            if crop:
                x, y, w, h = crop
                im = im.crop((x, y, x + w, y + h))
            tiles.append(im)
        w, h = max(t.width for t in tiles), max(t.height for t in tiles)
        page = Image.new("RGB", (4 * w + 6, 2 * h * -(-len(tiles) // 2) + 12), (70, 0, 70))
        for n, t in enumerate(tiles):
            page.paste(t.resize((t.width * 2, t.height * 2), Image.NEAREST),
                       (n % 2 * (2 * w + 6), n // 2 * (2 * h + 6)))
        page.save(folder / f"{i // 6 + 1:02d}.png")
    return len(shots)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("side", choices=SIDES)
    ap.add_argument("flows", nargs="*")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--sheets", action="store_true", help="only make the sheets again, from the last runs")
    a = ap.parse_args()
    cue, states, _ = SIDES[a.side]

    def run(flow):
        state, frames, crop = FLOWS[flow]
        out = ROOT / "work/qa/runs" / a.side / flow
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("[0-9]*_*.png"):
            old.unlink()
        code = pool.run_cmd([sys.executable, "-X", "utf8", str(ROOT / "tools/sk.py"), "emu.py", cue, "--out", str(out),
                             "--state-in", f"{states}/{state}.sstate", "--script", "tools/debug/textlog.lua",
                             *(["--script", "tools/debug/onecard.lua", "--sav", f"work/qa/runs/{a.side}/card_1/memcard1.mcd"]
                               if flow.startswith("versus") else []),
                             "--script", "tools/debug/tour.lua", "--var", f"TOUR='{flow}'", "--frames", str(frames)],
                            out / "stdout.txt", 600)
        done = "TOUR done" in (out / "log.txt").read_text(encoding="utf-8", errors="replace")
        n = sheets(a.side, flow, out, crop)
        # a hung game still draws its last picture and lets the script end with exit 0
        last = [p.read_bytes() for p in sorted(out.glob("[0-9]*_*.png"))[-6:]]
        frozen = len(last) == 6 and len(set(last)) == 1
        print(f"{a.side} {flow}: exit {code}, {n} shots" + ("" if done else ", NOT FINISHED")
              + (", FAIL: FROZEN (its last 6 shots are the same)" if frozen else ""), flush=True)
        return code or not done or frozen

    flows = a.flows or list(FLOWS)
    unknown = [f for f in flows if f not in FLOWS]
    if unknown:
        sys.exit(f"no flow {', '.join(unknown)}")
    if a.sheets:
        with ProcessPoolExecutor(a.jobs) as ex:
            for flow, n in zip(flows, ex.map(sheets, [a.side] * len(flows), flows, [
                    ROOT / "work/qa/runs" / a.side / f for f in flows], [FLOWS[f][2] for f in flows])):
                print(f"{flow}: {n} shots on sheets")
        return 0
    result = pool.run_pool(flows, run, workers=a.jobs, cost=lambda f: FLOWS[f][1])
    return sum(bool(re.match("FAIL", r)) for r in result.values())


if __name__ == "__main__":
    sys.exit(main())
