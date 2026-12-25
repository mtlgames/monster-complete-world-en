"""The disc the tests read: unpacked from rom/ into a temp folder, once a run."""
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import build  # noqa: E402
import check_rom  # noqa: E402


@pytest.fixture(scope="session")
def tree():
    check_rom.check()
    with tempfile.TemporaryDirectory() as d:
        yield build.extract(build.SRC_CUE, d)[0]
