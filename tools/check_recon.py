"""Phase 1 check: the facts docs/re/ records as verified still hold on the dump (unpacks it if needed)."""
import subprocess

import check_rom
import mcw

ROOT = check_rom.ROOT
TREE = ROOT / "work/disc/tree"
CUE = "../rom/Monster Complete World (Japan).cue"


def main():
    check_rom.check()
    if not TREE.exists():
        (ROOT / "work").mkdir(exist_ok=True)
        tool = next((ROOT / "tools/mkpsxiso").rglob("dumpsxiso*"))
        subprocess.run([str(tool), "-x", "disc/tree", "-s", "disc/layout.xml", CUE], cwd=ROOT / "work", check=True)
    for name in mcw.ARCHIVES:
        data = (TREE / name).read_bytes()
        _, at, size = mcw.entries(data)[-1]
        assert at + size == len(data), name
    exe = (TREE / "SLPS_018.70").read_bytes()
    assert exe[0x9DC:].startswith("はじめから￥ｎ".encode("cp932")), "title menu string"
    # glyph of full-width A: the font is non-blank where docs/re/text.md says it is
    assert any(exe[0x8010E3C4 - 0x8000F800:][:524 * 22]), "font"
    assert "ぐはっ！￥ｎ".encode("cp932") in (TREE / "IV_DAT.EVE").read_bytes()[:64], "event text"
    for doc in ("disc", "text", "graphics"):
        assert (ROOT / f"docs/re/{doc}.md").stat().st_size > 500, doc
    print("recon ok")


if __name__ == "__main__":
    main()
