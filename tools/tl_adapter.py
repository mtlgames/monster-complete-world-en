"""tl_adapter.py: this game's side of tools/batches.py (a copy of the skill's assets/batches.py, which imports this over
its own ADAPTER defaults)."""
import json
import re
from pathlib import Path

import fonts
import marker
import widths

SCRIPT = Path(__file__).resolve().parents[1] / "script"
JAPANESE = re.compile(r"[、-」ぁ-ヿ一-鿿]")  # and the Japanese comma, full stop and quotes: they have English signs
TOKEN = re.compile(r"\{\w+\}")  # control codes and placeholders; must survive translation
FREE = {"{nl}"}
VARIABLE = r"\{var_s\}"  # a price, drawn with its "G"
PRINTF = re.compile(r"(?!)")  # no sprintf'd text
HONORIFICS = {"さん": "-san", "君": "-kun", "くん": "-kun", "クン": "-kun", "ちゃん": "-chan", "様": "-sama",
              "さま": "-sama", "殿": "-dono"}
NEWLINE = "{nl}"
WIDTH_UNIT = "px"

# the 20 rival trainers in the order of the team table (docs/style-reference.md has their voices)
CAST = ["Alanis", "Johnny", "Page", "Pyokok", "Bonzo", "Jimmy", "Josephina", "Leila", "Plant", "Axel", "Blake", "Hury",
        "Cookie", "Lato", "Tina", "Mayura", "Karasumaru", "Jeda", "Rookie", "Kuku"]
HEROES = ["Chiffon", "Tina", "Karasumaru", "Blake"]  # the playable four; each has its own copy of the rivals' lines
REGIONS = ((241, "monster cry"), (306, ""), (650, "?"), (701, "townsfolk"), (881, "hero's memory"), (896, "?"),
           (901, "facility staff"), (944, "?"), (1001, "rival, see voice"), (1301, "boss"), (1399, "?"),
           (1401, "beaten boss"), (1499, "?"))


def rivals(hero):
    return [n for n in ["Chiffon"] + CAST if n != hero]


def speaker(entry):
    """Who talks in an event block: the blocks run through the rivals in the order of the team table."""
    b = entry.get("block")
    if not b:
        return ""
    if b <= 240:
        hero = HEROES[(b - 1) // 60]
        return f"{rivals(hero)[(b - 1) % 20]} to {hero}"
    if 306 <= b <= 625:
        hero = HEROES[(b - 306) // 80]
        return f"{rivals(hero)[(b - 306) % 20]} / {hero}"
    if 626 <= b <= 649:
        return "beaten rival, see voice"
    if 1201 <= b <= 1300:
        return CAST[(b - 1201) // 10]
    return next((name for start, name in reversed(REGIONS) if b >= start), "")


def rival(entry):
    """The cast member whose block this is ("" for the rest)."""
    return re.split(" to | / ", speaker(entry))[0] if speaker(entry).split(" ")[0] in ["Chiffon"] + CAST else ""


def batch_order(entry):
    """Batches go by rival (one translator per voice), then by screen, menus last."""
    names, b = ["Chiffon"] + CAST, entry.get("block")
    if b is None:
        kinds = ("item_desc", "monster_desc", "tbl_announcer", "map_name", "battle_quote")
        return 2, kinds.index(entry["group"]) if entry["group"] in kinds else 9, 0
    return (0, names.index(rival(entry)), b) if rival(entry) else (1, b, 0)


def same_line(entry):
    """Entries with equal keys get the same English: a line is translated once per speaker (tools/dups.py)."""
    return rival(entry) or entry["group"], entry["group"], entry["jp"]


def docs():
    """(path, doc, entries) per script file."""
    for path in sorted(SCRIPT.glob("*.json")):
        entries = json.loads(path.read_text(encoding="utf-8"))
        yield path, entries, entries


def entry_key(entry):
    return entry["id"]


def group_of(entry):
    """Strings of one event block stay in one batch."""
    return entry.get("block", entry["id"])


def needs_english(entry):
    """Full-width digits, letters and signs are drawn with the English glyphs already."""
    return bool(JAPANESE.search(TOKEN.sub("", entry["jp"]))) and not entry["en"]


_cache = {}


def cached(key, make):
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


def budget(entry):
    """(px, lines) of the entry's box; None for the two strings the game never refers to."""
    b = cached("budget", widths.budgets).get(entry["id"])
    return b and b[1:]


def limit_label(entry):
    b = budget(entry)
    return f"{b[0]}px x{b[1]}" if b else ""


def lines(en):
    """The English as the box shows it, one string per line."""
    return [TOKEN.sub("", line) for line in en.split(NEWLINE)]


def width(line, entry):
    """px in the game's font; a name counts as the widest one the player can enter."""
    return widths.en_px(line, marker.small(entry), cached("glyphs", fonts.glyphs))


def width_problems(entry, en):
    b, out = budget(entry), []
    if not b:
        return out
    rows = en.split(NEWLINE)
    if (w := max(width(r, entry) for r in rows)) > b[0]:
        out.append(f"line of {w} px, the box has {b[0]}")
    if len(rows) > b[1]:
        out.append(f"{len(rows)} lines, the box has {b[1]}")
    return out


def table_names():
    """{Japanese: English} of the monster, item and skill tables: script/exe_tables.json is their glossary."""
    rows = json.loads((SCRIPT / "exe_tables.json").read_text(encoding="utf-8"))
    return {e["jp"]: e["en"] for e in rows if e["table"] in ("monsters", "items", "skills") and e["en"]}


def names_in(jp):
    """Table names a line uses: {c1}highlighted{c0} ones, and katakana names of 5+ letters anywhere."""
    names = cached("names", table_names)
    found = {part for marked in re.findall(r"\{c1\}(.*?)\{c0\}", jp) for part in re.split("[、と]", marked)}
    found |= {t for t in re.findall("[ァ-ヺー・]+", TOKEN.sub(" ", jp)) if len(t) > 4}
    return {n: names[n] for n in sorted(found) if n in names}


def keyboard(entry):
    """The name keyboard and the default names in its field: one full-width character per cell, set in phase 5."""
    return entry["id"] in marker.FIXED or entry["group"] == "tbl_quiz_grid"


def extra_problems(entry, en):
    """What tools/insert.py refuses, the names of the tables, and -san after the player's name."""
    out = []
    if "#" in en or "`" in en:
        out.append("'#' and '`' are control characters here")
    if ";" in en and entry["group"] in ("item_desc", "monster_desc", "battle_quote"):
        out.append("no ';' in descriptions: the game counts them")
    if not entry["id"].startswith("tbl_"):
        flat = " ".join(TOKEN.sub(lambda m: " " if m[0] == NEWLINE else "", en).split()).lower()
        out += [f"name table: {j} -> {e}" for j, e in names_in(entry["jp"]).items() if e.lower() not in flat]
    for jp_form, en_form in HONORIFICS.items():
        if "{hero}" + jp_form in entry["jp"] and "{hero}" + en_form not in en:
            out.append(f"{{hero}}{jp_form} -> {{hero}}{en_form}")
    return out


def story(synopsis):
    """[(chapter, [entries in story order])]: `## heading` with a `blocks: 1-60 306-385` line (event blocks) or a
    `scripts: GLOB ..` line (whole files under script/)."""
    out, files = [], [(p, es) for p, _, es in docs()]
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out and line.startswith("scripts:"):
            names = {p.name for g in line.split(":", 1)[1].split() for p in SCRIPT.glob(g)}
            out[-1][1].extend(e for p, es in files if p.name in names for e in es)
        elif out and line.startswith("blocks:"):
            for part in line.split(":", 1)[1].split():
                lo, hi = (int(x) for x in part.split("-"))
                out[-1][1].extend(e for _, es in files for e in es if lo <= e.get("block", -1) <= hi)
    return [c for c in out if c[1]]


def encodable(char):
    """What fonts/en.txt draws, and the game's own full-width space, signs, digits and letters."""
    return " " <= char <= "~" or char in "　＋－／％？！：，．＝＿○×△□" or "０" <= char <= "９" or "Ａ" <= char <= "ｚ"
