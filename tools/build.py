"""build.py: rom/ -> build/monster-complete-world_en.bin + .cue via dumpsxiso/mkpsxiso.

Refuses any dump not listed in rom.sha1.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import check_rom
import gfx
import movie
import insert
import marker

ROOT = check_rom.ROOT
SRC_BIN = ROOT / "rom/Monster Complete World (Japan).bin"
SRC_CUE = SRC_BIN.with_suffix(".cue")
WORK = ROOT / "work/build_disc"
OUT = ROOT / "build/monster-complete-world_en.bin"


def find_tool(name):
    matches = sorted((ROOT / "tools/mkpsxiso").rglob(f"{name}.exe"))
    if not matches:
        matches = sorted((ROOT / "tools/mkpsxiso").rglob(name))
    if not matches:
        sys.exit(f"missing {name} under tools/mkpsxiso/")
    return matches[0]


def _run(cmd, cwd):
    # DEVNULL: the harness's stdin handle is invalid and Windows fails to duplicate it
    res = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if res.returncode != 0:
        if res.stdout:
            sys.stderr.write(res.stdout)
        if res.stderr:
            sys.stderr.write(res.stderr)
        raise subprocess.CalledProcessError(res.returncode, cmd)


def extract(cue=SRC_CUE, work_dir=WORK):
    work_dir = Path(work_dir)
    tree = work_dir / "tree"
    layout = work_dir / "layout.xml"
    if tree.exists():
        shutil.rmtree(tree)
    if layout.exists():
        layout.unlink()
    work_dir.mkdir(parents=True, exist_ok=True)
    # Relative -x/-s keeps layout.xml portable so a patched tree is never bypassed.
    _run(
        [str(find_tool("dumpsxiso")), "-x", "tree", "-s", "layout.xml", str(Path(cue).resolve())],
        cwd=work_dir,
    )
    return tree, layout


def repack(layout_xml, out_bin=OUT):
    out_bin = Path(out_bin).resolve()
    out_cue = out_bin.with_suffix(".cue")
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    _run(
        [
            str(find_tool("mkpsxiso")),
            "-y",
            "-q",
            "-o",
            str(out_bin),
            "-c",
            str(out_cue),
            str(Path(layout_xml).resolve()),
        ],
        cwd=ROOT,
    )
    # Keep the .cue referencing only the .bin basename regardless of -o path.
    out_cue.write_text(
        f'FILE "{out_bin.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n',
        encoding="ascii",
        newline="\n",
    )
    return out_bin, out_cue


def build(out_bin=OUT, work_dir=WORK, patch=None):
    check_rom.check()
    tree, layout = extract(SRC_CUE, work_dir)
    if patch is not None:
        patch(tree)
    return repack(layout, out_bin)


def english():
    """{id: English} for every string that has any."""
    return {e["id"]: e["en"] for entries in insert.load_script().values() for e in entries if e["en"]}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build Monster Complete World (EN) disc image.")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--work", type=Path, default=WORK)
    ap.add_argument("--marker", action="store_true", help="every line replaced by [number] text (build/marker.bin)")
    ap.add_argument("--set", action="append", default=[], metavar="ID=TEXT", help="override one string")
    args = ap.parse_args(argv)
    if args.marker and args.out == OUT:
        args.out = OUT.with_name("marker.bin")

    def patch(tree):
        text = english()
        if args.marker:
            text, index = marker.build()
        text.update(s.split("=", 1) for s in args.set)
        gfx.apply(tree)  # first: it finds the textures at their places in the original files
        if not args.marker:
            movie.apply(tree)
        exe = insert.apply(tree, text)
        (args.work / "writes.txt").write_text(  # for romdiff --writes (tools/insert_check.py)
            "".join(f"{off:x} {orig.hex()} {new.hex()}\n" for (off, new), orig in exe.writes.items()))
        if args.marker:
            # for tools/boxlog.py: number -> string id, stand-in name -> the bytes it stands for
            (ROOT / "work/marker.json").write_text(json.dumps(
                {"ids": {n: [i, text[i]] for n, i in index}, "refs": [raw.hex() for raw in exe.refs]}),
                encoding="utf-8")
        print(f"{len(text)} strings in, {exe.left} bytes of text space left")

    out_bin, _ = build(out_bin=args.out, work_dir=args.work, patch=patch)
    try:
        rel = out_bin.relative_to(ROOT)
    except ValueError:
        rel = out_bin
    print(f"built {rel}")


if __name__ == "__main__":
    main()
