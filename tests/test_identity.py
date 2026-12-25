"""Phase 3 identity build tests: disc unpack/repack and *.DAT archive roundtrip."""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import check_rom  # noqa: E402
import mcw  # noqa: E402


def _expected_sha1():
    for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            return line.split(None, 1)[0].lower()
    raise AssertionError("no hash found in rom.sha1")


def _file_sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def _require_dump():
    if not build.SRC_BIN.is_file():
        pytest.skip(f"missing original dump: {build.SRC_BIN}")
    check_rom.check()


@pytest.fixture(scope="module")
def unpacked_disc(tmp_path_factory):
    _require_dump()
    work_dir = tmp_path_factory.mktemp("identity_disc")
    tree, layout = build.extract(build.SRC_CUE, work_dir)
    return work_dir, tree, layout


def test_disc_identity_roundtrip(unpacked_disc, tmp_path):
    _, tree, layout = unpacked_disc
    xml = layout.read_text(encoding="utf-8")
    assert 'source="tree"' in xml
    assert 'file="tree/license_data.dat"' in xml

    out_bin = tmp_path / "identity.bin"
    built_bin, built_cue = build.repack(layout, out_bin)
    assert built_bin.is_file()
    assert built_cue.is_file()
    assert built_bin.stat().st_size == build.SRC_BIN.stat().st_size
    assert _file_sha1(built_bin) == _expected_sha1()
    assert built_cue.read_text(encoding="ascii").startswith(f'FILE "{built_bin.name}" BINARY\n')
    assert (tree / "SLPS_018.70").is_file()


def test_repack_uses_extracted_tree_not_pristine_dump(unpacked_disc, tmp_path):
    _, tree, layout = unpacked_disc
    target = tree / "SYSTEM.CNF"
    orig = target.read_bytes()
    marker = b"MCW_ID_MARKER"
    assert marker not in orig
    patched = marker + orig[len(marker):]
    try:
        target.write_bytes(patched)
        out_bin, _ = build.repack(layout, tmp_path / "marked.bin")
        assert _file_sha1(out_bin) != _expected_sha1()
        # SYSTEM.CNF sits right after the ISO filesystem metadata near the start of the disc.
        with open(out_bin, "rb") as f:
            head = f.read(4 * 1024 * 1024)
        assert marker in head
    finally:
        target.write_bytes(orig)


def test_all_dat_archives_roundtrip(unpacked_disc):
    _, tree, _ = unpacked_disc
    for name in mcw.ARCHIVES:
        data = (tree / name).read_bytes()
        items, style = mcw.unpack(data)
        assert items, f"{name} unpacked empty"
        repacked = mcw.pack(items, style)
        assert len(repacked) == len(data), f"{name} size mismatch"
        assert repacked == data, f"{name} roundtrip bytes differ"
        assert mcw.entries(data) == [
            (ident, off, size) for ident, off, size in mcw.entries(repacked)
        ]


def test_mcw_pack_rejects_bad_inputs():
    with pytest.raises(ValueError, match="sector-aligned"):
        mcw.pack([(1, b"abc")], "mirror")
    with pytest.raises(ValueError, match="header style"):
        mcw.pack([], "bogus")
    with pytest.raises(ValueError, match="too short"):
        mcw.unpack(b"")
