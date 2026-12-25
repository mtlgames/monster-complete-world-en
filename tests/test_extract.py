"""Phase 4 extraction tests: roundtrip encode(decode()), EXE pointers, coverage, no-clobber dump."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import extract  # noqa: E402
import mcw  # noqa: E402
import mcw_text  # noqa: E402

TREE = ROOT / "work/disc/tree"
SCRIPT_DIR = ROOT / "script"


@pytest.fixture(scope="module")
def tree():
    if not TREE.exists():
        build.extract()
    return TREE


@pytest.fixture(scope="module")
def table():
    return mcw_text.load_table()


@pytest.fixture(scope="module")
def extracted(tree, table):
    return mcw_text.extract_all(tree, table)


def test_tbl_selftest(table):
    samples = [
        "はじめから￥ｎつづきから".encode("cp932"),
        "＠１ポケットステーション＠０".encode("cp932"),
        "#Hさん・・？￥ｎ#Iを#S".encode("cp932"),
        "　血液型".encode("cp932"),
        "　　　　".encode("cp932"),
    ]
    for raw in samples:
        dec, used = table.decode(raw, 0, length=len(raw))
        assert used == len(raw)
        assert table.encode(dec) == raw, (raw, dec)


def test_eve_block_roundtrip_all_1501(tree, table):
    eve = (tree / "IV_DAT.EVE").read_bytes()
    str_count = 0
    for b in range(mcw_text.EVE_EVENT_COUNT):
        blk = eve[b * mcw_text.EVE_BLOCK_SIZE:(b + 1) * mcw_text.EVE_BLOCK_SIZE]
        parsed = mcw_text.parse_eve_block(blk)
        rebuilt = mcw_text.build_eve_block(parsed)
        assert rebuilt == blk, f"IV_DAT block {b} roundtrip mismatch"
        # Roundtrip every inline string through tbl/jp.tbl.
        for op_entry in parsed["ops"]:
            for _, sraw in op_entry.get("strs", ()):
                dec, used = table.decode(sraw, 0, length=len(sraw))
                assert used == len(sraw)
                assert table.encode(dec) == sraw, f"EVE block {b}: {dec!r}"
                str_count += 1
    assert str_count == 6656


def test_eve_jump_relocation():
    eve = (TREE / "IV_DAT.EVE").read_bytes()
    # Block 41 has opcode 0x0010 (choice) with 3 intra-block jump offsets.
    blk = eve[41 * mcw_text.EVE_BLOCK_SIZE:42 * mcw_text.EVE_BLOCK_SIZE]
    parsed = mcw_text.parse_eve_block(blk)
    choice_idx = next(i for i, o in enumerate(parsed["ops"]) if o["op"] == 0x0010)
    old_targets = list(parsed["ops"][choice_idx]["targets"])
    # Grow the first dialogue string by 10 bytes and ensure all targets shift by +10.
    first_str_idx = next(i for i, o in enumerate(parsed["ops"]) if o["op"] == 0x0002)
    orig = parsed["ops"][first_str_idx]["strs"][0][1]
    grown = mcw_text.build_eve_block(parsed, {(first_str_idx, 0): orig + b"0123456789"})
    reparsed = mcw_text.parse_eve_block(grown)
    new_targets = reparsed["ops"][choice_idx]["targets"]
    assert new_targets == [t + 10 for t in old_targets]
    assert reparsed["ops"][choice_idx]["target_idxs"] == parsed["ops"][choice_idx]["target_idxs"]


def test_csv_roundtrip_all(tree, table):
    # M_ID.DAT id 900 (item descriptions)
    mid_items, _ = mcw.unpack((tree / "M_ID.DAT").read_bytes())
    raw_900 = dict(mid_items)[900]
    p_900 = mcw_text.parse_desc_csv(raw_900)
    assert len(p_900["records"]) == 97
    assert mcw_text.build_desc_csv(p_900) == raw_900
    for rec in p_900["records"]:
        dec, used = table.decode(rec["raw"], 0, length=len(rec["raw"]))
        assert used == len(rec["raw"]) and table.encode(dec) == rec["raw"]

    # M_MONS.DAT id 300 (monster descriptions)
    mmons_items, _ = mcw.unpack((tree / "M_MONS.DAT").read_bytes())
    raw_300 = dict(mmons_items)[300]
    p_300 = mcw_text.parse_desc_csv(raw_300)
    assert len(p_300["records"]) == 181
    assert mcw_text.build_desc_csv(p_300) == raw_300
    for rec in p_300["records"]:
        dec, used = table.decode(rec["raw"], 0, length=len(rec["raw"]))
        assert used == len(rec["raw"]) and table.encode(dec) == rec["raw"]

    # SBAT_CHR.DAT ids 361..508 (battle quotes)
    sbatc_items, _ = mcw.unpack((tree / "SBAT_CHR.DAT").read_bytes())
    cnt = 0
    for ident, payload in sbatc_items:
        if not payload.startswith(b'"'):
            continue
        pq = mcw_text.parse_quote_csv(payload)
        assert mcw_text.build_quote_csv(pq) == payload, f"SBAT_CHR {ident} mismatch"
        for rec in pq["records"]:
            dec, used = table.decode(rec["raw"], 0, length=len(rec["raw"]))
            assert used == len(rec["raw"]) and table.encode(dec) == rec["raw"]
        cnt += 1
    assert cnt == 148


def test_exe_roundtrip_and_refs(tree, table, extracted):
    exe = (tree / "SLPS_018.70").read_bytes()
    # Pointer & lui/lo & $gp ref verification
    checked = mcw_text.verify_exe_refs(exe, extracted["exe_rodata.json"] + extracted["exe_sdata.json"])
    assert checked >= 1400

    # Roundtrip every rodata, sdata, and fixed-table string against original EXE bytes.
    for fname in ("exe_rodata.json", "exe_sdata.json", "exe_tables.json"):
        for e in extracted[fname]:
            off = int(e["off"], 16)
            raw_enc = table.encode(e["jp"])
            assert exe[off:off + len(raw_enc) + 1] == raw_enc + b"\x00", f"{e['id']} @ {off:#x}"
            if e["max"] is not None:
                assert len(raw_enc) <= e["max"], f"{e['id']} exceeds max {e['max']}"


def test_mid_maps_and_mc_title_roundtrip(tree, table, extracted):
    mid_dict = dict(mcw.unpack((tree / "M_ID.DAT").read_bytes())[0])
    for e in extracted["mid_maps.json"]:
        payload = mid_dict[e["entry"]]
        raw = table.encode(e["jp"])
        assert payload[4:4 + len(raw) + 1] == raw + b"\x00", e["id"]

    sbatc_dict = dict(mcw.unpack((tree / "SBAT_CHR.DAT").read_bytes())[0])
    mc_e = extracted["mc_title.json"][0]
    raw_mc = table.encode(mc_e["jp"])
    assert sbatc_dict[1329][4:4 + len(raw_mc)] == raw_mc


def test_coverage_zero_issues(tree, extracted, table):
    issues = mcw_text.check_coverage(tree, extracted, table)
    assert issues == [], issues[:10]


def test_script_files_match_extraction(extracted, table):
    for fname, expected in sorted(extracted.items()):
        path = SCRIPT_DIR / fname
        assert path.exists(), f"missing {path} (run python -X utf8 tools/extract.py dump)"
        actual = json.loads(path.read_text(encoding="utf-8"))
        assert len(actual) == len(expected), fname
        for a, b in zip(actual, expected):
            assert a["id"] == b["id"], (fname, a["id"], b["id"])
            assert a["jp"] == b["jp"], (fname, a["id"])
            # Ensure every string in script/ encodes cleanly through tbl/jp.tbl.
            table.encode(a["jp"])


def test_dump_does_not_clobber_existing(tmp_path, monkeypatch):
    monkeypatch.setattr(extract, "SCRIPT_DIR", tmp_path)
    sentinel = tmp_path / "exe_rodata.json"
    sentinel.write_text('[{"id": "exe_0008d0", "en": "DO NOT CLOBBER"}]\n', encoding="utf-8")
    extract.cmd_dump(force=False)
    assert json.loads(sentinel.read_text(encoding="utf-8"))[0]["en"] == "DO NOT CLOBBER"
    assert (tmp_path / "eve_0000_0499.json").exists()
