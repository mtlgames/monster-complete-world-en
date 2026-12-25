"""marker.py: the marker text, one unique `[number] The quick brown fox...` per string (build.py --marker).

Each line is as wide as the Japanese one in the same box can get, so an overflow shows. work/marker.json maps numbers
to ids. Lines without kana, kanji or Latin letters (rulers, dashes, blanks) and the name keyboard stay as they are.
"""
import re

import fonts
import insert

FOX = "The quick brown fox jumps over the lazy dog while five wizards box in a haze. " * 6
CODE = re.compile(r"\{\w+\}")
CELL = 13
# groups whose strings share one box: every line is filled to the group's widest Japanese line
SHARED = re.compile(r"eve_|battle_quote|item_desc|monster_desc")
# one character per cell, so never prose: the name keyboard and the default names typed into its field
FIXED = {"exe_0018c8", "exe_0018f4", "exe_00191c", "exe_001944", "exe_00196c", "exe_001994",
         "exe_0008d0", "exe_0008dc", "exe_0008e8", "exe_13e148"}
# drawn with the 8x8 font of the menu atlas (small_text), 9 px per Japanese and 6 px per English character
SMALL = {"exe_0022d0", "exe_0022e4", "exe_0022f0", "exe_00903c", "exe_009378", "exe_009388", "exe_009394",
         "exe_0093a0", "exe_0093ac", "exe_0093b8", "exe_0093c8", "exe_0094ac", "exe_00bf24", "exe_00bf38",
         "exe_13e708", "exe_13e710", "exe_13e718", "exe_13e91c", "exe_13e940", "exe_13e948", "exe_13e970",
         "exe_13e9d0", "exe_13ea94", "exe_13ea9c"}
WORDS = re.compile(r"[\u3041-\u30fa\u4e00-\u9fff\uff21-\uff3a\uff41-\uff5aA-Za-z]")


def team_bar(e):
    """A name in the bar under a battle: the teams listed at 0x1C00-0x1DFF, and the three wild ones."""
    return e["id"] in ("exe_0022d0", "exe_0022e4", "exe_0022f0") or any(
        0x1C00 <= int(p, 16) < 0x1E00 for p in e.get("ptrs") or [])


def small(e):
    """Is this string drawn with the 8x8 font?"""
    return e["id"] in SMALL or team_bar(e)


def width(text, g):
    return sum(fonts.advance(c, g) for c in text)


def fill(prefix, px, g):
    """prefix + fox text, up to px wide."""
    out, w = prefix, width(prefix, g)
    for c in FOX:
        w += g[c][0] + 1
        if w > px:
            break
        out += c
    return out


def jp_width(line):
    return CELL * len(CODE.sub("", line))


def build(script=None):
    """({id: marker}, [(number, id)])"""
    script, g = script or insert.load_script(), fonts.glyphs()
    entries = [e for name in sorted(script) for e in script[name]]
    group_px = {}
    for e in entries:
        w = max(jp_width(line) for line in e["jp"].split("{nl}"))
        group_px[e["group"]] = max(group_px.get(e["group"], 0), w)
    text, index = {}, []
    for e in entries:
        if e["id"] in FIXED or e["group"] == "tbl_quiz_grid":
            text[e["id"]] = e["en"]
            continue
        if not WORDS.search(CODE.sub("", e["jp"])) or e["group"] == "mc_title" or e["id"] == "exe_00bf04":
            continue  # memory card titles: the console draws them, in full-width letters only
        if e["notes"] == "unreferenced":
            continue
        n = len(index)
        index.append((n, e["id"]))
        shared = SHARED.match(e["group"])
        lines, jp = [], e["jp"].split("{nl}")
        first = next(i for i, line in enumerate(jp) if WORDS.search(CODE.sub("", line)))
        for i, line in enumerate(jp):
            px = group_px[e["group"]] if shared else jp_width(line)
            codes = CODE.findall(line)
            names = "".join(c for c in codes if c in ("{hero}", "{item}", "{var_s}"))
            # layout code takes the bytes of the colour codes off again, so they have to stay
            colours = [c for c in codes if re.fullmatch(r"\{c\w\}", c)]
            px -= 104 * len(CODE.findall(names))
            if not jp_width(line):
                lines.append("".join(codes))
                continue
            tag = f"[{n}]" if i == first else ""
            if small(e):
                lines.append(str(n)[:px * 9 // CELL // 6])
                continue
            if tag and width(tag, g) > px:
                tag = str(n)
            body = fill(tag + " " if px > width(tag, g) + 4 else tag, px, g)
            lines.append("".join(colours[:1]) + names + body + "".join(colours[1:]))
        text[e["id"]] = "{nl}".join(lines)
    return text, index
