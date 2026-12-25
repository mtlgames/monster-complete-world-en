"""build.py: rom/ -> build/monster-complete-world_en.bin + .cue via dumpsxiso/mkpsxiso.

Refuses any dump not listed in rom.sha1.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import check_rom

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
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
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


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build Monster Complete World (EN) disc image.")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--work", type=Path, default=WORK)
    args = ap.parse_args(argv)
    out_bin, _ = build(out_bin=args.out, work_dir=args.work)
    try:
        rel = out_bin.relative_to(ROOT)
    except ValueError:
        rel = out_bin
    print(f"built {rel}")


if __name__ == "__main__":
    main()
