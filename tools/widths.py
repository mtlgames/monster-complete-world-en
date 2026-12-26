"""widths.py: the width gate. Every text group has a measured box with a shot, and every English line fits.

    python -X utf8 tools/widths.py                    check (exit 1 lists every line that is too wide)
    python -X utf8 tools/widths.py --budget ID ...    px and lines each string may take
    python -X utf8 tools/widths.py --shots RUNS...    pick one shot per group from text logs, write docs/boxes.tsv

Budgets, in px of fonts/en.txt:
  a string's own Japanese width (13 px per character: the original proves it fits), or the room measured in game
  (docs/rooms.tsv, tools/boxlog.py) when that is more; groups in SHARED live in one box, so there the widest
  Japanese line of the group counts for all. No line may pass LINE_MAX, where the engine stops drawing.
boxes.py (skill) checks that each group has its row and its shot.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import boxlog
import fonts
import insert
import marker
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs/boxes.tsv"
SHOTS = ROOT / "work/qa/shots/boxes"
CELL, LINE_MAX = 13, 273  # the text slot is 272 px wide; the last letter's gap may fall outside
NAME_VARS = {"{hero}": 104, "{item}": 104, "{var_s}": 104}  # 8 full-width letters, the longest name in the original

# where the code that draws a string sits -> the screen it belongs to
CODE = ((0x8001E800, "title"), (0x8002C000, "battle"), (0x80069000, "home"), (0x8007EA00, "guild"),
        (0x80087800, "dojo"), (0x8008D900, "shop"), (0x80092C00, "arena"), (0x8009E900, "summon"),
        (0x800A4600, "park"), (0x800A6400, "town"), (0x800AB000, "care"), (0x800BA000, "dungeon"),
        (0x800E5000, "message"), (0x800E9000, "event"), (0x800EB000, None))
# strings reached through a pointer list: the list's file offset -> the screen
LISTS = ((0x1C00, "battle"), (0x2000, "dungeon"), (0x2F00, "title"), (0x4300, "home"), (0x4E00, "guild"),
         (0xFE000, "title"), (0x116500, "home"), (0x116900, "dojo"), (0x116A40, "shop"), (0x116B00, "summon"),
         (0x11E200, "home"), (0x122000, "dungeon"), (0x124000, "message"), (0x124300, "map_name"),
         (0x1248B8, "guild"), (0x13EA60, "message"))  # the last one: memory card slot numbers
# tables drawn in the box of another group
SAME_BOX = {
    "tbl_monsters": "monster_name", "tbl_init_party_mon": "monster_name",
    "tbl_items": "item_name", "tbl_init_items": "item_name", "tbl_item_template": "item_name",
    "tbl_skills": "skill_name", "tbl_announcer": "announcer",
    "tbl_teams_name": "team", "tbl_teams_leader": "team", "tbl_teams_title": "team", "tbl_teams_partner": "team",
    "tbl_default_team_leader": "team", "tbl_default_team_title": "team", "tbl_default_team_partner": "team",
    "tbl_team_name_last": "team", "tbl_save_defaults_hero": "team", "tbl_save_defaults_team": "team",
    "tbl_quiz_grid": "ui_title", "eve_shop_0": "eve_dialogue", "eve_shop_1": "eve_dialogue",
    "eve_shop_2": "eve_dialogue", "eve_shop_3": "eve_dialogue",
}
# no box in the game (evidence: docs/re/text.md, "Never drawn"); their lines are still held to the Japanese width
UNSEEN = {"battle_quote", "tbl_titles", "mc_title"}
SHARED = {"eve_dialogue", "eve_choice", "battle_quote", "item_desc", "monster_desc", "map_name", "monster_name",
          "item_name", "skill_name", "team", "announcer", "tbl_titles"}

# room read off the shots of the marker build where the Japanese left space (px): the box of a dungeon's name grows with
# it (0x800C1D64), its narrowest place is beside the floor map; a team's name has the bar under the battle to itself
ROOM = {"map_name": 110}
TEAM_BAR = 100
# strings that take turns in one place have the room of the widest Japanese one there; a part the game glues into a
# longer line has the room its neighbours leave. (first id, last id, px); docs/re/text.md "Shared places"
SAME_PLACE = (
    ("exe_0025b0", "exe_002638", 118),  # what an item does, battle
    ("exe_0043c0", "exe_004544", 246),  # names of tournaments and trophies
    ("exe_0047f8", "exe_0047f8", 130),  # "3/5: a new day": its box grows with it
    ("exe_004c84", "exe_004d88", 91), ("exe_004dc4", "exe_004e38", 104),  # menus of the guild
    ("exe_0052b8", "exe_0052b8", 78),  # "Star stones: " + n + " to find this dungeon"
    ("exe_005870", "exe_0058ac", 50),  # "Poison,Stone,Sick,Hungry,Rebellious". in one bar of 196 px
    ("exe_0058bc", "exe_0058bc", 130), ("exe_005ce8", "exe_005ce8", 104),  # + number + short rest
    ("exe_13e384", "exe_13e3e4", 75),  # element, power, accuracy and kind of a skill
    ("exe_13e480", "exe_13e480", 52), ("exe_13e4a4", "exe_13e4c8", 52),  # parts of battle lines
    ("exe_13e56c", "exe_13e584", 22),  # weekday
    ("exe_13e608", "exe_13e608", 78),  # "Star stones (" + n + ")"
    ("exe_13e75c", "exe_13e784", 116), ("exe_13e85c", "exe_13e884", 60),  # food
    ("exe_13e824", "exe_13e854", 65),  # weekday of the dungeon's clock
    ("exe_13e890", "exe_13e8ac", 50), ("exe_13e8b0", "exe_13e8c4", 151),  # terrain, element
    ("exe_13e970", "exe_13e970", 45),  # a stat, up to its bar
    ("exe_13e9e0", "exe_13e9e0", 45),  # length or weight not known
)


def pick(table, value):
    found = None
    for start, name in table:
        if value >= start:
            found = name
    return found


def group_of(e):
    g = e["group"]
    if not g.startswith("exe_"):
        return SAME_BOX.get(g, g)
    if e["lui_refs"]:
        return "ui_" + pick(CODE, int(e["lui_refs"][0][1], 16) + insert.EXE_BASE)
    if e["ptrs"]:
        name = pick(LISTS, int(e["ptrs"][0], 16))
        return name if name == "map_name" else "ui_" + name
    return "ui_battle" if e["gp_refs"] else None  # None: nothing refers to it


def plain(text):
    return re.sub(r"\{\w+\}", "", text)


def jp_px(line, small):
    names = sum(NAME_VARS.get(c, 0) for c in marker.CODE.findall(line))
    return names + (9 if small else CELL) * len(plain(line))


def en_px(line, small, g):
    names = sum(NAME_VARS.get(c, 0) for c in marker.CODE.findall(line))
    line = plain(line)
    if small:
        table = fonts.small_bin(g)
        return names + sum(table[(ord(c) - 0x20) * 4 + 2] if " " <= c <= "~" else 9 for c in line)
    return names + boxlog.width(line.encode("cp932"), g)


def budgets(script=None):
    """{id: (group, px, lines)}"""
    script = script or insert.load_script()
    entries = [(e, group_of(e)) for name in sorted(script) for e in script[name]]
    rooms, shared = boxlog.read(), {}
    for e, group in entries:
        if group in SHARED:
            px, lines = shared.get(group, (0, 0))
            jp = e["jp"].split("{nl}")
            shared[group] = max([px] + [jp_px(line, False) for line in jp]), max(lines, len(jp))
    out = {}
    for e, group in entries:
        if group is None:
            continue
        if group in SHARED:
            px, lines = max(shared[group][0], ROOM.get(group, 0)), shared[group][1]
        elif marker.team_bar(e):
            px, lines = TEAM_BAR, 1
        else:
            jp = e["jp"].split("{nl}")
            px, lines = max(jp_px(line, marker.small(e)) for line in jp), len(jp)
            if e["id"] in rooms and not marker.small(e):
                px = max(px, rooms[e["id"]][0])
            px = max([px] + [room for first, last, room in SAME_PLACE if first <= e["id"] <= last])
        out[e["id"]] = group, min(px, LINE_MAX), lines
    return out


def too_wide(script, budget, g):
    out = []
    for entries in script.values():
        for e in entries:
            if not e["en"] or e["id"] not in budget or e["id"] in marker.FIXED:
                continue
            _, px, lines = budget[e["id"]]
            en = e["en"].split("{nl}")
            wide = max(en_px(line, marker.small(e), g) for line in en)
            if wide > px:
                out.append(f"{e['id']}: {wide} px, the box has {px}: {e['en']}")
            if len(en) > lines:
                out.append(f"{e['id']}: {len(en)} lines, the box has {lines}: {e['en']}")
    return out


def under_answers(entries, g):
    """Questions whose second row runs under the Yes/No window, which opens over the box, centred on the screen."""
    out, ask = [], None
    for e in entries:
        if e.get("op") == "0x0002":
            ask = e
        elif e.get("op") == "0x0010" and ask and ask["block"] == e["block"]:
            rows = ask["en"].split("{nl}")
            window = max(en_px(row, False, g) for row in e["en"].split("{nl}")) + 16
            left = 160 - window // 2 - 7  # the cursor hangs over the frame
            if len(rows) > 1 and 19 + en_px(rows[1], False, g) > left:
                out.append(f"{ask['id']}: row 2 runs under the answers, room for {left - 19} px: {ask['en']}")
    return out


def pick_shots(folders, budget):
    """The shot of each group: the run and moment that show its widest string."""
    import json
    index = json.loads((ROOT / "work/marker.json").read_text(encoding="utf-8"))
    refs, ids, g = [bytes.fromhex(r) for r in index["refs"]], index["ids"], fonts.glyphs()
    best = {}
    for folder in folders:
        for log in sorted(Path(folder).rglob("log.txt")):
            shots = sorted(log.parent.glob("t*.png"))
            for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                if "TXT " not in line:
                    continue
                line = line[line.index("TXT "):]
                frame = int(line.split()[1])
                shot = next((s for s in shots if frame < int(s.stem[1:]) <= frame + 60), None)
                if shot is None:
                    continue
                for n, _, _ in boxlog.measure(line, refs, ids, g):
                    i, text = ids[str(n)]
                    if i not in budget:
                        continue
                    size = max(boxlog.width(plain(t).encode("cp932"), g) for t in text.split("{nl}"))
                    if size > best.get(budget[i][0], (0,))[0]:
                        best[budget[i][0]] = size, shot, i
    SHOTS.mkdir(parents=True, exist_ok=True)
    rows = ["# group\twrap\tline_max (px; per string: tools/widths.py)\tshot\tnote\n"]
    for group in sorted({b[0] for b in budget.values()} - UNSEEN):
        px = max(b[1] for b in budget.values() if b[0] == group)
        if group in best:
            _, shot, i = best[group]
            to = SHOTS / f"{group}.png"
            shutil.copyfile(shot, to)
            rows.append(f"{group}\tpx\t{px}\t{to.relative_to(ROOT).as_posix()}\tshows {i} (marker build)\n")
        else:
            print(f"no shot for {group}")
    BOXES.write_text("".join(rows), encoding="utf-8", newline="\n")
    print(f"{len(rows) - 1} groups with a shot")


def main(argv):
    script = insert.load_script()
    budget = budgets(script)
    if argv[:1] == ["--budget"]:
        for i in argv[1:]:
            print(i, *budget[i], sep="\t")
        return 0
    if argv[:1] == ["--shots"]:
        pick_shots(argv[1:], budget)
        return 0
    text = ROOT / "work/text.tsv"
    with open(text, "w", encoding="utf-8", newline="\n") as f:
        for entries in script.values():
            for e in entries:
                if e["id"] in budget and budget[e["id"]][0] not in UNSEEN and plain(e["jp"]).strip():
                    f.write("\t".join((e["id"], budget[e["id"]][0], *(
                        plain(t.replace("{nl}", "\\n")) for t in (e["jp"], e["en"])))) + "\n")
    rc = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/boxes.py"), str(text), str(BOXES),
                         "--root", str(ROOT)]).returncode
    bad = too_wide(script, budget, fonts.glyphs())
    for name, entries in script.items():
        if name.startswith("eve_"):
            bad += under_answers(entries, fonts.glyphs())
    print("\n".join(bad))
    print(f"{len(bad)} English lines too wide" if bad else "every English line fits its box")
    return 1 if bad or rc else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
