"""The width gate: every string that is drawn has a group and a budget, and a line that is too wide is reported."""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import fonts
import insert
import marker
import widths

SCRIPT = insert.load_script()
BUDGET = widths.budgets(SCRIPT)


def test_every_string_the_game_refers_to_has_a_group():
    left = [e["id"] for entries in SCRIPT.values() for e in entries if e["id"] not in BUDGET]
    assert sorted(left) == ["exe_0032b8", "exe_008888"]  # nothing refers to these two


def test_budget_is_never_under_the_japanese_width():
    for entries in SCRIPT.values():
        for e in entries:
            if e["id"] in BUDGET:
                jp = max(widths.jp_px(line, marker.small(e)) for line in e["jp"].split("{nl}"))
                assert BUDGET[e["id"]][1] >= min(jp, widths.LINE_MAX), e["id"]


def test_english_fits():
    assert widths.too_wide(SCRIPT, BUDGET, fonts.glyphs()) == []


def test_no_question_runs_under_its_answers():
    g = fonts.glyphs()
    assert [x for name, es in SCRIPT.items() if name.startswith("eve_") for x in widths.under_answers(es, g)] == []
    ask = {"id": "q", "block": 1, "op": "0x0002", "en": "Short.{nl}" + "W" * 20}
    answers = {"id": "a", "block": 1, "op": "0x0010", "en": "Yes{nl}No"}
    assert len(widths.under_answers([ask, answers], g)) == 1


def test_too_wide_and_too_many_lines_are_reported():
    g, script = fonts.glyphs(), copy.deepcopy(SCRIPT)
    e = next(e for entries in script.values() for e in entries if e["id"] == "eve_0932_000_0")
    for en, bad in (("Fits.{nl}Fits.", 0), ("W" * 60, 1), ("a{nl}b{nl}c{nl}d{nl}e", 1)):
        e["en"] = en
        assert len(widths.too_wide(script, BUDGET, g)) == bad, en
