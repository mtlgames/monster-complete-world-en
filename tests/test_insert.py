"""Phase 5: the text engine and the inserter (tools/insert.py, asm/text.asm)."""
import json
import shutil
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import boxlog  # noqa: E402
import build  # noqa: E402
import copies  # noqa: E402
import fonts  # noqa: E402
import insert  # noqa: E402
import insert_check  # noqa: E402
import marker  # noqa: E402
import mcw  # noqa: E402
import mcw_text  # noqa: E402

TORTURE = "".join(map(chr, range(0x20, 0x7F))).replace("#", "") + "  two  spaces"


@pytest.fixture(scope="module")
def table():
    return mcw_text.load_table()


@pytest.fixture(scope="module", params=("marker", "english"))
def built(request, tree, tmp_path_factory):
    """A tree with the marker text or the shipped English in: (Exe, tree, {id: text})"""
    out = tmp_path_factory.mktemp("tree")
    for name in ("SLPS_018.70", "IV_DAT.EVE", "M_ID.DAT", "M_MONS.DAT", "SBAT_CHR.DAT"):
        shutil.copyfile(tree / name, out / name)
    text = marker.build()[0] if request.param == "marker" else build.english()
    return insert.apply(out, text), out, text


def test_every_string_is_written(built, table):
    """Every table of the script lands in the disc's files, and no reader of an EXE string is left on the old one."""
    exe, out, text = built
    script, seen = insert.load_script(), 0
    for name in ("exe_rodata.json", "exe_sdata.json"):
        for e in script[name]:
            if e["id"] not in text:
                continue
            want, other = insert.encode(text[e["id"]], table), insert.OTHER_USE.get(e["id"], {})
            for hi, lo in ((int(a, 16), int(b, 16)) for a, b in e["lui_refs"]):
                if hi in other:
                    continue
                high, low = exe.word(hi) & 0xFFFF, exe.word(lo)
                addr = high << 16 | low & 0xFFFF if low >> 26 == 0x0D else (high << 16) + copies.s16(low & 0xFFFF)
                assert cstr(exe, addr) == want, (e["id"], hex(lo))
            if not (e["ptrs"] or e["lui_refs"]):
                assert cstr(exe, insert.EXE_BASE + int(e["off"], 16)) == want, e["id"]
            seen += 1
    for e in script["exe_tables.json"]:
        if e["id"] in text:
            off = int(e["off"], 16)
            field = bytes(exe.data[off:off + e["max"]]).rstrip(b"\0")
            assert boxlog.expand(field, list(exe.refs)) == insert.encode(text[e["id"]], table), e["id"]
            seen += 1
    eve = (out / "IV_DAT.EVE").read_bytes()
    size, blocks = mcw_text.EVE_BLOCK_SIZE, {}
    for name in script:
        for e in script[name] if name.startswith("eve_") else ():
            if e["id"] in text:
                b = e["block"]
                if b not in blocks:
                    ops = mcw_text.parse_eve_block(eve[b * size:(b + 1) * size])["ops"]
                    blocks[b] = {(i, j): s[1] for i, op in enumerate(ops) for j, s in enumerate(op.get("strs", ()))}
                assert blocks[b][e["op_idx"], e["sub_idx"]] == insert.encode(text[e["id"]], table), e["id"]
                seen += 1
    files = {n: dict(mcw.unpack((out / n).read_bytes())[0]) for n in ("M_ID.DAT", "M_MONS.DAT", "SBAT_CHR.DAT")}
    for name, file, ident, parse in (("mid_items.json", "M_ID.DAT", 900, mcw_text.parse_desc_csv),
                                     ("mmons_desc.json", "M_MONS.DAT", 300, mcw_text.parse_desc_csv),
                                     ("sbat_quotes.json", "SBAT_CHR.DAT", None, mcw_text.parse_quote_csv)):
        for e in script[name]:
            if e["id"] in text:
                raw = parse(files[file][ident or e["entry"]])["records"][e["idx"]]["raw"]
                assert boxlog.expand(raw, list(exe.refs)) == insert.encode(text[e["id"]], table, True), e["id"]
                seen += 1
    for e in script["mid_maps.json"]:
        if e["id"] in text:
            field = files["M_ID.DAT"][e["entry"]][4:4 + e["max"]].rstrip(b"\0")
            assert boxlog.expand(field, list(exe.refs)) == insert.encode(text[e["id"]], table), e["id"]
            seen += 1
    title = script["mc_title.json"][0]
    if title["id"] in text:
        want = insert.wide(text[title["id"]])
        assert files["SBAT_CHR.DAT"][title["entry"]][4:4 + len(want)] == want
        seen += 1
    assert seen == len(text)


def test_swallowed_branch():
    code = bytearray(32)
    struct.pack_into("<I", code, 0, 0x10000004)  # b 0x14
    hook = list(range(16, 24))
    assert insert_check.swallowed(bytes(code), hook, (0, 32)) == [(0, 20)]
    struct.pack_into("<I", code, 0, 0x10000003)  # b 0x10, the hook's first instruction
    assert insert_check.swallowed(bytes(code), hook, (0, 32)) == []


def test_encode(table):
    assert insert.encode("Hi{nl}you", table) == b"Hi\x0ayou"
    assert insert.encode('"Hi"{nl}you', table, csv=True) == b"\x7fHi\x7f\x81\x8f\x82\x8eyou"
    assert insert.encode("{c1}A{c0}", table) == "＠１A＠０".encode("cp932")
    for bad, csv in (("No. #1", False), ("one; two", True)):
        with pytest.raises(ValueError):
            insert.encode(bad, table, csv)


def test_every_literal_copy_is_known(tree):
    exe = (tree / "SLPS_018.70").read_bytes()
    targets, good, bad = copies.jump_targets(exe), 0, set()
    for name in ("exe_rodata.json", "exe_sdata.json"):
        for e in json.loads((ROOT / "script" / name).read_text(encoding="utf-8")):
            off = int(e["off"], 16)
            for _, lo in e["lui_refs"]:
                c = copies.find(exe, off, int(lo, 16))
                if c is None:
                    continue
                if copies.check(exe, c, exe.index(b"\0", off) - off, targets):
                    bad.add(e["id"])
                else:
                    good += 1
    assert (good, bad) == (546, {"exe_00b9c4", "exe_00bf04"})


def cstr(exe, addr):
    off = addr - insert.EXE_BASE
    return bytes(exe.data[off:exe.data.index(b"\0", off)])


def test_moved_strings_are_reachable(built, table):
    exe, _, text = built
    n = 0
    for name in ("exe_rodata.json", "exe_sdata.json"):
        for e in json.loads((ROOT / "script" / name).read_text(encoding="utf-8")):
            if e["id"] in text:
                want = insert.encode(text[e["id"]], table)
                other = insert.OTHER_USE.get(e["id"], {})
                for p in e["ptrs"]:
                    assert cstr(exe, exe.word(int(p, 16))) == (other.get(int(p, 16)) if int(p, 16) in other else want), e["id"]
                    n += 1
    assert n > 400


def test_other_uses_are_not_cut(built):
    """A use with its own text (OTHER_USE) may be an inline copy of the Japanese length: it must become a call."""
    exe, _, _ = built
    unrolled = 0
    for name in ("exe_rodata.json", "exe_sdata.json"):
        for e in json.loads((ROOT / "script" / name).read_text(encoding="utf-8")):
            for site, lo in e["lui_refs"]:
                if insert.OTHER_USE.get(e["id"], {}).get(int(site, 16)) is not None:
                    c = copies.find(exe.original, int(e["off"], 16), int(lo, 16))
                    if c is not None:
                        assert exe.word(c.owned[0]) >> 26 == 3, f"{e['id']} {site}"
                        unrolled += 1
    assert unrolled


def test_long_names_go_through_the_reference_table(built, table):
    exe, _, _ = built
    assert exe.refs, "the marker build has names longer than their fields"
    list_at = exe.word(exe.sym["ref_table"] - insert.EXE_BASE)
    for raw in (list(exe.refs)[0], list(exe.refs)[-1]):
        stand_in = exe.ref(raw)
        assert len(stand_in) == 3 and 0 not in stand_in
        i = stand_in[1] - 0x80 + (stand_in[2] - 0x80) * 127
        assert cstr(exe, exe.word(list_at - insert.EXE_BASE + 4 * i)) == raw
        assert boxlog.expand(b"a" + stand_in + b"b", list(exe.refs)) == b"a" + raw + b"b"


def test_engine_measures_like_the_tools(built, table):
    """vlen (the engine's strlen) runs in an emulated CPU and agrees with tools/boxlog.py."""
    unicorn = pytest.importorskip("unicorn")
    from unicorn import mips_const as mc
    exe, _, _ = built
    uc = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
    uc.mem_map(0, 0x200000)
    uc.mem_write(0x10000, bytes(exe.data[0x800:0x800 + 0x1E0000 - 0x10000]))
    g, long_name = fonts.glyphs(), next(iter(exe.refs))
    for raw in (b"", b"Hi", TORTURE.encode(), "名 ab　c".encode("cp932"), b"ab" + exe.ref(long_name) + b"cd",
                insert.encode("{c1}Win{c0} it", table), "　　７５０Ｇ".encode("cp932"), "a　＋１０".encode("cp932"),
                "　".encode("cp932") + b"\x81\xad" + "５　９".encode("cp932")):
        uc.mem_write(0x1F0000, raw + b"\0")
        for reg, v in ((mc.UC_MIPS_REG_4, 0x1F0000), (mc.UC_MIPS_REG_29, 0x1FF000), (mc.UC_MIPS_REG_31, 0x1000)):
            uc.reg_write(reg, v | 0x80000000 if v != 0x1000 else 0x80001000)
        uc.emu_start(exe.sym["vlen"], 0x80001000, count=200000)
        full = boxlog.expand(raw, list(exe.refs))
        want = 2 * -(-boxlog.width(full, g) // boxlog.CELL) + 4 * len(boxlog.COLOUR.findall(full))
        assert uc.reg_read(mc.UC_MIPS_REG_2) == want, raw
        if raw:
            uc.reg_write(mc.UC_MIPS_REG_4, 0x801F0000)
            uc.reg_write(mc.UC_MIPS_REG_31, 0x80001000)
            uc.emu_start(exe.sym["half_px"], 0x80001000, count=200000)
            assert uc.reg_read(mc.UC_MIPS_REG_2) == boxlog.width(full, g) // 2, raw
        assert uc.reg_read(mc.UC_MIPS_REG_29) == 0x801FF000
    # a 0x0E in memory that holds no text is skipped, not followed (it hung the memory card's DATA window)
    for junk, same in ((b"a\x0e\x0d\x0db", b"a\x0d\x0db"), (b"a\x0e\x90\x05b", b"a\x90\x05b"), (b"a\x0e", b"a"),
                       (b"a\x0e\xfe\xfeb", b"a\xfe\xfeb")):
        got = []
        for raw in (junk, same):
            uc.mem_write(0x1F0000, raw + b"\0")
            for reg, v in ((mc.UC_MIPS_REG_4, 0x801F0000), (mc.UC_MIPS_REG_29, 0x801FF000), (mc.UC_MIPS_REG_31, 0x80001000)):
                uc.reg_write(reg, v)
            uc.emu_start(exe.sym["vlen"], 0x80001000, count=200000)
            assert uc.reg_read(mc.UC_MIPS_REG_PC) & 0x1FFFFFFF == 0x1000, junk
            got.append(uc.reg_read(mc.UC_MIPS_REG_2))
        assert got[0] == got[1], junk


def test_only_the_expected_code_changes(built):
    """In the code, text only changes the instructions that load or copy a string; the rest is the engine's hooks."""
    exe, out, _ = built
    (out / "bare").write_bytes(exe.original)
    bare = insert.Exe(exe.original, out / "bare")
    assert bare.layout_strlen() == 112  # of 118; one is half_px's (battle banner), the others are string and memory code
    allowed = set()
    for name in ("exe_rodata.json", "exe_sdata.json"):
        for e in json.loads((ROOT / "script" / name).read_text(encoding="utf-8")):
            for pair in e["lui_refs"]:
                allowed |= {int(o, 16) for o in pair}
                c = copies.find(exe.original, int(e["off"], 16), int(pair[1], 16))
                allowed |= set(c.owned) if c else set()
    code = range(0x8001E800 - insert.EXE_BASE, copies.CODE[1], 4)
    assert not [hex(i) for i in code if exe.data[i:i + 4] != bare.data[i:i + 4] and i not in allowed]
    hooks = [i for i in code if bare.data[i:i + 4] != exe.original[i:i + 4]]
    assert len(hooks) < 320, len(hooks)  # 22 hand-written strlens account for 100 of them


def test_measure():
    g = fonts.glyphs()
    ids = {"12": ["a", "[12] The quick"], "1234": ["b", "1234"]}
    first = b"[12] The quick"
    raw = first + b"\x0a" + b"x1234"
    line = f"TXT 100 0 -100 0 999 4 -110,-2,120,34 {raw.hex()}"
    got = {n: (px, lines) for n, px, lines in boxlog.measure(line, [], ids, g)}
    assert got[12] == (120 - 10 - boxlog.FRAME, 2)
    assert got[1234] == (120 - 10 - boxlog.FRAME - boxlog.width(b"x", g), 1)
    near = line.replace(" 999 ", f" {-100 + 90} ")
    assert dict((n, px) for n, px, _ in boxlog.measure(near, [], ids, g))[12] == 87


def test_marker_keeps_colour_codes():
    text, index = marker.build()
    script = {e["id"]: e for entries in insert.load_script().values() for e in entries}
    for _, i in index:
        if not marker.small(script[i]):
            assert text[i].count("{c") == script[i]["jp"].count("{c"), i


def test_small_font_fits_its_tiles():
    data = struct.unpack("<384B", fonts.small_bin(fonts.glyphs()))
    assert max(data[2::4]) <= 8
