"""extract.py: dump Monster Complete World (PS1) text to script/*.json and verify extraction.

Usage:
  python -X utf8 tools/extract.py dump [--force]
  python -X utf8 tools/extract.py verify
"""
import argparse
import json
import sys
from pathlib import Path

import check_rom
import mcw_text

ROOT = check_rom.ROOT
SCRIPT_DIR = ROOT / "script"
TREE = ROOT / "work/disc/tree"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def cmd_dump(force=False):
    check_rom.check()
    if not TREE.exists():
        import build
        build.extract()
    table = mcw_text.load_table()
    extracted = mcw_text.extract_all(TREE, table)
    written = 0
    skipped = 0
    for fname, entries in sorted(extracted.items()):
        out = SCRIPT_DIR / fname
        rel = out.relative_to(ROOT) if out.is_relative_to(ROOT) else out
        if out.exists() and not force:
            skipped += 1
            print(f"skip {rel} (exists; use --force to overwrite)")
            continue
        write_json(out, entries)
        written += 1
        nonempty = sum(1 for e in entries if e["jp"])
        print(f"wrote {rel}: {len(entries)} entries ({nonempty} non-empty)")
    print(f"done: {written} written, {skipped} skipped")


def cmd_verify():
    check_rom.check()
    if not TREE.exists():
        import build
        build.extract()
    table = mcw_text.load_table()
    extracted = mcw_text.extract_all(TREE, table)
    exe = (TREE / "SLPS_018.70").read_bytes()
    refs_checked = mcw_text.verify_exe_refs(exe, extracted["exe_rodata.json"] + extracted["exe_sdata.json"])
    issues = mcw_text.check_coverage(TREE, extracted, table)
    if issues:
        for msg in issues[:20]:
            print("ISSUE:", msg)
        sys.exit(f"coverage failed with {len(issues)} issue(s)")
    total = sum(len(v) for v in extracted.values())
    nonempty = sum(1 for v in extracted.values() for e in v if e["jp"])
    print(f"verify ok: {total} entries ({nonempty} non-empty), {refs_checked} EXE refs verified, 0 coverage issues")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Extract and verify MCW text.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_dump = sub.add_parser("dump", help="Dump extracted text to script/*.json")
    p_dump.add_argument("--force", action="store_true", help="Overwrite existing script/*.json files")
    sub.add_parser("verify", help="Verify pointer refs and full text coverage")
    args = ap.parse_args(argv)
    if args.cmd == "dump":
        cmd_dump(force=args.force)
    elif args.cmd == "verify":
        cmd_verify()


if __name__ == "__main__":
    main()
