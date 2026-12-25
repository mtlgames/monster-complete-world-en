"""review.py: independent read-only reviews by the review agent (docs/decisions.md D7), several at a time.

    python -X utf8 tools/review.py batch work/review/b001-002.txt ...          -> work/review/b001-002.report.md
    python -X utf8 tools/review.py story work/qa/story/chapters/01_*.txt ...   -> work/qa/story/reports/01_*.md

The agent can't open files, so each prompt carries the brief, glossary, voices, synopsis and the text. A report that is
newer than its text is kept (--again reviews it anyway).
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent
SPEC = "antigravity:gemini-4-neon-high"
BRIEF = {"batch": "docs/reviewer-brief.md", "story": "docs/story-reviewer-brief.md"}
PART = 90_000  # bytes: a longer chapter goes out in parts, or the reviewer skims its end


def parts(text, size=PART):
    """The text cut at entry starts into pieces of about `size` bytes."""
    out = [""]
    for entry in text.replace("\n>> ", "\n\0>> ").split("\0"):
        if len((out[-1] + entry).encode("utf-8")) > size and out[-1]:
            out.append("")
        out[-1] += entry
    return out


def review(kind, path, again):
    out = path.with_suffix(".report.md") if kind == "batch" else path.parent.parent / "reports" / f"{path.stem}.md"
    if out.exists() and out.stat().st_mtime > path.stat().st_mtime and not again:
        return f"{path.name}: kept"
    out.parent.mkdir(parents=True, exist_ok=True)
    head = "\n\n".join(f"===== {p} =====\n{(ROOT / p).read_text(encoding='utf-8')}"
                       for p in (BRIEF[kind], "glossary.md", "docs/style-reference.md", "docs/synopsis.md"))
    reports = []
    pieces = parts(path.read_text(encoding="utf-8")) if kind == "story" else [path.read_text(encoding="utf-8")]
    for n, piece in enumerate(pieces, 1):
        tmp = out.with_name(f"{out.stem}.{n}.tmp")
        note = f" (part {n} of {len(pieces)})" if len(pieces) > 1 else ""
        prompt = f"{head}\n\n===== TEXT TO REVIEW: {path.name}{note} =====\n{piece}\n\nWrite the report now."
        r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), SPEC, "--out",
                            str(tmp)], input=prompt, encoding="utf-8", capture_output=True)
        if r.returncode:
            return f"{path.name}: FAILED {(r.stderr or r.stdout)[-300:]}"
        reports.append(tmp.read_text(encoding="utf-8"))
        tmp.unlink()
    out.write_text("\n\n".join(reports), encoding="utf-8", newline="\n")
    return f"{path.name}: {out}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=BRIEF)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--again", action="store_true")
    a = ap.parse_args()
    with ThreadPoolExecutor(a.jobs) as pool:
        results = list(pool.map(lambda p: review(a.kind, p.resolve(), a.again), a.files))
    print("\n".join(results))
    return any("FAILED" in r for r in results)


if __name__ == "__main__":
    sys.exit(main())
