"""insert_check.py: phase 7's done-when in one command. Builds, then exits 0 only if all of it holds.

- tools/check.py (tests, `batches.py lint`: text, control codes, no Japanese left; graphics survey)
- the built disc's files differ from the dump's only where the build means to write: the allowed ranges come from the
  script, gfx/labels.tsv, the font atlas and what asm/text.asm assembles to, never from the build's output
- every changed byte of the EXE is a logged write (insert.py: Exe.put) over the expected original bytes, or the asm's;
  no two writes overlap; no branch lands in the middle of an asm hook
- movies change in their video frames only: audio sectors and sector sub-headers stay
- docs/polish.md is fully ticked

    python -X utf8 tools/insert_check.py
"""
import re
import shutil
import subprocess
import sys

import build
import copies
import fonts
import gfx
import insert
import mcw
import mcw_text
import movie
import romdiff
from copies import EXE_BASE

ROOT = build.ROOT
WORK = ROOT / "work/check"
POOL = range(insert.FREE - EXE_BASE, insert.FREE_END - EXE_BASE)


def span(start, length):
    return range(start, start + length)


def asm_written(size):
    """(offsets asm/text.asm writes, its symbols): assembled onto all 00 and all FF, what agrees was written."""
    out = []
    for fill in (b"\x00", b"\xff"):
        path = WORK / f"asm_{fill[0]:02x}.exe"
        path.write_bytes(fill * size)
        sym = insert.assemble(path)
        out.append(path.read_bytes())
    return [i for i, (a, b) in enumerate(zip(*out)) if a == b], sym


def swallowed(exe, written, code=copies.CODE):
    """Branches from outside an asm hook into the middle of one: [(from, to)] file offsets."""
    words = {i & ~3 for i in written if i not in POOL}
    inner = {w for w in words if w - 4 in words}
    return [(off, t) for off in range(*code, 4) if off not in words and (t := copies.target(exe, off)) in inner]


def exe_allowed(original, script, text, written, sym):
    allowed = [POOL]
    allowed += [span(t - EXE_BASE + 16, 11 * 16) for t in insert.INK_TABLES]
    allowed += [span(off, 4) for off in range(insert.UI_CODE[0] - EXE_BASE, insert.UI_CODE[1] - EXE_BASE, 4)
                if int.from_bytes(original[off:off + 4], "little") == insert.jal(insert.STRLEN)]
    for name in ("exe_rodata.json", "exe_sdata.json", "exe_tables.json"):
        for e in script[name]:
            if not text.get(e["id"]):
                continue
            off = int(e["off"], 16)
            allowed.append(span(off, e["max"] + 1 if "ptrs" in e else e["max"]))
            allowed += [span(int(p, 16), 4) for p in e.get("ptrs", ())]
            for hi, lo in ((int(a, 16), int(b, 16)) for a, b in e.get("lui_refs", ())):
                allowed += [span(hi, 4), span(lo, 4)]
                if c := copies.find(original, off, lo):
                    allowed += [span(o, 4) for o in c.owned]
    allowed.append(span(sym["ref_table"] - EXE_BASE, 4))
    return allowed + [span(i, 1) for i in written]


def archive_allowed(data, idents):
    return [span(at, size) for ident, at, size in mcw.entries(data) if ident in idents]


def field_allowed(data, fields):
    """Only the name field of an entry, [4, 4 + max): the bytes around it are the record's data."""
    return [span(at + 4, fields[ident]) for ident, at, _ in mcw.entries(data) if ident in fields]


def movie_allowed(data):
    """A video sector's frame size, first 8 frame bytes, body and EDC/ECC; never its sub-header."""
    return [span(s + movie.HEAD + at, n) for sectors in movie.video(data).values() for s in sectors
            for at, n in ((12, 4), (20, 8), (32, movie.BODY), (2048, movie.SECTOR - movie.HEAD - 2048))]


def disc_allowed(tree, script, text, written, sym):
    """{file: ranges}; a file not named must not change."""
    out, have = {}, lambda e: bool(text.get(e["id"]))
    out["SLPS_018.70"] = exe_allowed((tree / "SLPS_018.70").read_bytes(), script, text, written, sym)
    size = mcw_text.EVE_BLOCK_SIZE
    out["IV_DAT.EVE"] = [span(e["block"] * size, size) for n, es in script.items() if n.startswith("eve_")
                         for e in es if have(e)]
    data = (tree / "M_ID.DAT").read_bytes()
    out["M_ID.DAT"] = archive_allowed(data, {900} if any(map(have, script["mid_items.json"])) else set())
    out["M_ID.DAT"] += field_allowed(data, {e["entry"]: e["max"] for e in script["mid_maps.json"] if have(e)})
    out["M_MONS.DAT"] = archive_allowed((tree / "M_MONS.DAT").read_bytes(), {300})
    data = (tree / "SBAT_CHR.DAT").read_bytes()
    out["SBAT_CHR.DAT"] = archive_allowed(data, {e["entry"] for e in script["sbat_quotes.json"] if have(e)})
    out["SBAT_CHR.DAT"] += field_allowed(data, {e["entry"]: e["max"] for e in script["mc_title.json"] if have(e)})
    out["SBAT_CHR.DAT"].append(atlas_pixels(data))

    for name, cues in movie.load().items():
        if cues:
            out[f"MOV/{name}.STR"] = movie_allowed((tree / f"MOV/{name}.STR").read_bytes())
    for _, places, rows in gfx.load():
        for f, at in places:
            data = (tree / f).read_bytes()
            tim = gfx.Tim(data, at)
            out.setdefault(f, []).append(span(tim.at, len(tim.pack())))
    return out


def atlas_pixels(data):
    clut = int.from_bytes(data[fonts.ATLAS + 8:fonts.ATLAS + 12], "little")
    return span(fonts.ATLAS + 8 + clut + 12, 128 * 256)


def romcheck():
    """Problems in the built disc's files."""
    trees = {}
    for name, cue in (("orig", build.SRC_CUE), ("built", build.OUT.with_suffix(".cue"))):
        trees[name], _ = build.extract(cue, WORK / name)
    old, new = trees["orig"], trees["built"]
    names = [sorted(p.relative_to(t).as_posix() for p in t.rglob("*") if p.is_file()) for t in (old, new)]
    if names[0] != names[1]:
        return [f"files differ: {sorted(set(names[0]) ^ set(names[1]))}"]
    written, sym = asm_written((old / "SLPS_018.70").stat().st_size)
    allowed = disc_allowed(old, insert.load_script(), build.english(), written, sym)
    writes = romdiff.load_writes(build.WORK / "writes.txt")
    changed, bad = 0, []
    for f in names[0]:
        a, b = (old / f).read_bytes(), (new / f).read_bytes()
        if len(a) != len(b):
            bad.append(f"{f}: size {len(a)} -> {len(b)}")
        elif a != b:
            changed += 1
            bad += [f"{f}: {e}" for e in romdiff.check(a, b, allowed.get(f, []), [])[0]]
        if f == "SLPS_018.70":  # the ranges above bound it; this pins each byte to a write
            bad += [f"{f}: {e}" for e in romdiff.check(a, b, [span(i, 1) for i in written], writes)[0]]
            bad += [f"{f}: the branch at {s:#x} lands inside an asm hook, at {t:#x}" for s, t in swallowed(b, written)]
    print(f"romdiff: {changed} of {len(names[0])} files changed, {len(writes)} EXE writes, {len(bad)} problems",
          flush=True)
    return bad


def main():
    py = [sys.executable, "-X", "utf8"]
    for args in (["tools/build.py"], ["tools/check.py"]):
        if subprocess.run(py + args, cwd=ROOT).returncode:
            sys.exit(f"FAILED: {' '.join(args)}")
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    bad = romcheck()
    todo = re.findall(r"^- \[ \] (\S+)", (ROOT / "docs/polish.md").read_text(encoding="utf-8"), re.M)
    bad += [f"docs/polish.md: not ticked: {', '.join(todo)}"] if todo else []
    print("\n".join(bad[:60]) or "phase 7: ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
