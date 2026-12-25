"""insert_check.py: phase 7's done-when in one command. Builds, then exits 0 only if all of it holds.

- tools/check.py (tests, text and control codes, graphics survey) and `batches.py lint` (no Japanese left in the script)
- the built disc's files differ from the dump's only where the build means to write: the allowed ranges come from the
  script, gfx/labels.tsv, the font atlas and the .org lines of asm/text.asm, never from the build's output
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
ASM_BLOCK = 0x100  # the longest patch at one .org of asm/text.asm (the pool at FREE is allowed as a whole)


def span(start, length):
    return range(start, start + length)


def exe_allowed(original, script, text):
    """(ranges, problems) for SLPS_018.70."""
    allowed = [range(insert.FREE - EXE_BASE, insert.FREE_END - EXE_BASE)]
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

    # what the asm writes, each change checked against the .org it must belong to
    scratch = WORK / "asm_only.exe"
    scratch.write_bytes(original)
    sym = insert.assemble(scratch)
    allowed.append(span(sym["ref_table"] - EXE_BASE, 4))
    orgs = [int(a, 16) - EXE_BASE for a in re.findall(
        r"^\.org (0x[0-9A-Fa-f]+)", (ROOT / "asm/text.asm").read_text(encoding="utf-8"), re.M)]
    changed = [i for i, (a, b) in enumerate(zip(original, scratch.read_bytes())) if a != b and i not in allowed[0]]
    stray = [i for i in changed if not any(o <= i < o + ASM_BLOCK for o in orgs)]
    allowed += [span(i, 1) for i in changed if i not in stray]
    return allowed, [f"SLPS_018.70: the asm writes at {i:#x}, under no .org" for i in stray[:10]]


def archive_allowed(data, idents):
    return [span(at, size) for ident, at, size in mcw.entries(data) if ident in idents]


def disc_allowed(tree, script, text):
    """({file: ranges}, problems); a file not named must not change."""
    out, have = {}, lambda e: bool(text.get(e["id"]))
    out["SLPS_018.70"], bad = exe_allowed((tree / "SLPS_018.70").read_bytes(), script, text)
    size = mcw_text.EVE_BLOCK_SIZE
    out["IV_DAT.EVE"] = [span(e["block"] * size, size) for n, es in script.items() if n.startswith("eve_")
                         for e in es if have(e)]
    idents = {e["entry"] for e in script["mid_maps.json"] if have(e)} | ({900} if any(map(have, script["mid_items.json"])) else set())
    out["M_ID.DAT"] = archive_allowed((tree / "M_ID.DAT").read_bytes(), idents)
    out["M_MONS.DAT"] = archive_allowed((tree / "M_MONS.DAT").read_bytes(), {300})
    idents = {e["entry"] for n in ("sbat_quotes.json", "mc_title.json") for e in script[n] if have(e)}
    out["SBAT_CHR.DAT"] = archive_allowed((tree / "SBAT_CHR.DAT").read_bytes(), idents)
    out["SBAT_CHR.DAT"].append(atlas_pixels((tree / "SBAT_CHR.DAT").read_bytes()))

    for _, places, rows in gfx.load():
        for f, at in places:
            data = (tree / f).read_bytes()
            tim = gfx.Tim(data, at)
            out.setdefault(f, []).append(span(tim.at, len(tim.pack())))
    return out, bad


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
    allowed, bad = disc_allowed(old, insert.load_script(), build.english())
    movies = {f"MOV/{n}.STR" for n, cues in movie.load().items() if cues}  # repainted as a whole, same size
    changed = 0
    for f in names[0]:
        a, b = (old / f).read_bytes(), (new / f).read_bytes()
        if len(a) != len(b):
            bad.append(f"{f}: size {len(a)} -> {len(b)}")
        elif a != b:
            changed += 1
            if f not in movies:
                bad += [f"{f}: {e}" for e in romdiff.check(a, b, allowed.get(f, []), [])[0]]
    print(f"romdiff: {changed} of {len(names[0])} files changed, {len(bad)} problems", flush=True)
    return bad


def main():
    py = [sys.executable, "-X", "utf8"]
    for args in (["tools/build.py"], ["tools/check.py"], ["tools/batches.py", "lint"]):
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
