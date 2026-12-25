"""This game's side of tools/batches.py: who speaks, which lines share their English, what a line may not hold."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import batches
import dups
import tl_adapter as tl


def line(i, jp, en="", block=None, group="eve_dialogue"):
    e = {"id": i, "jp": jp, "en": en, "group": group}
    return e if block is None else e | {"block": block}


def test_speakers_follow_the_team_table():
    said = {b: tl.speaker(line("x", "", block=b)) for b in (1, 20, 61, 121, 240, 306, 386, 625, 1201, 1300, 1301)}
    assert said == {1: "Alanis to Chiffon", 20: "Kuku to Chiffon", 61: "Chiffon to Tina", 121: "Chiffon to Karasumaru",
                    240: "Kuku to Blake", 306: "Alanis / Chiffon", 386: "Chiffon / Tina", 625: "Kuku / Blake",
                    1201: "Alanis", 1300: "Axel", 1301: "boss"}


def test_a_repeated_line_gets_its_english_from_the_same_speaker_only():
    entries = [line("a", "いくぞ", "Here I come.", 1), line("b", "いくぞ", "", 21), line("c", "いくぞ", "", 2),
               line("d", "・・・・・・！？", "", 2), line("e", "ダミー", "", 650)]
    assert dups.fill(entries) == [("b", "Here I come."), ("d", "...!?"), ("e", "Dummy")]


def test_game_rules():
    price = line("eve_0932_000_0","{hero}さん、{item}を{var_s}で", block=21)
    assert batches.problems(price, "{hero}-san, {item}{nl}for {var_s}.", []) == []
    assert batches.problems(price, "{hero}, {item}{nl}for {var_s}.", []) == ["{hero}さん -> {hero}-san"]
    assert any("control" in p for p in batches.problems(price, "{hero}-san, {item} #1 {var_s}.", []))
    assert any("px" in p for p in batches.problems(price, "{hero}-san, {item} for {var_s}" + "!" * 40, []))


def test_shipped_english_passes():
    assert batches.main(["check"]) == 0
