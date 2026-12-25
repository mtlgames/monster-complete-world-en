"""check.py: the repo's one-command check (tests, text lint, widths, graphics survey). The pre-commit hook runs this."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
runs = [subprocess.Popen(PY + args, cwd=ROOT) for args in (
    ["-m", "pytest", "-q", "-p", "no:faulthandler", "tests"],
    ["tools/translation_done.py", "--no-story"],  # the story verdicts live in work/, which a clone doesn't have
)]
sys.exit(max(abs(r.wait()) for r in runs))
