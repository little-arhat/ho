from pathlib import Path

import pytest

from ho import furigana, romaji
from ho.errors import ContentError
from ho.lessons import load_lessons
from ho.snowball_bank import load_bank, part_view

ROOT = Path(__file__).parent.parent
LESSONS = load_lessons(ROOT / "content/lessons")
BANK = load_bank(ROOT / "content/snowball-bank.toml", LESSONS)

TR = 'en = "e", ru = "р", uk = "у", es = "s"'
WHEN = f'''
[[pool]]
id = "when"
lesson = 4
ask = {{ ja = "いつ|？", {TR} }}
piece = [{{ lesson = 4, ja = "毎[まい]日[にち]", {TR} }}]
'''
WITH = f'''
[[pool]]
id = "with"
lesson = 5
ask = {{ ja = "誰[だれ]|と|？", {TR} }}
piece = [{{ lesson = 5, ja = "友[とも]達[だち]|と", {TR} }}, {{ lesson = 7, ja = "母[はは]|と", {TR} }}]
'''


def frame(lesson=6, asks='["when", "with"]', start="魚[さかな]|を|食[た]べます|。"):
    return f'\n[[frame]]\nlesson = {lesson}\nstart = {{ ja = "{start}", {TR} }}\nasks = {asks}\n'


def merged(segments):
    """Segments as shown: neighbouring runs without ruby read as one."""
    out = []
    for s in segments:
        if len(s) == 1 and out and len(out[-1]) == 1:
            out[-1] = [out[-1][0] + s[0]]
        else:
            out.append(s)
    return out


def bank(tmp_path, text):
    f = tmp_path / "bank.toml"
    f.write_text(text)
    return load_bank(f, LESSONS)


def test_real_bank_loads():
    assert len(BANK.frames) >= 15


def test_the_page_can_join_parts_field_by_field():
    """snowball-gen.js builds a sentence by joining its pieces' and start's views;
    that must be the view of the joined notation."""
    for f in BANK.frames:
        pools = {p.id: p for p in BANK.pools}
        for piece in (x for a in f.asks for x in pools[a].pieces):
            text = piece.phrase.ja + f.start.ja
            a, b = part_view(piece.phrase), part_view(f.start)
            assert merged(a["ja"] + b["ja"]) == furigana.segments_json(text), text
            assert a["plain"] + b["plain"] == furigana.plain(text)
            assert a["kana"] + b["kana"] == furigana.reading(text)
            # Spaces only group the words for the voice.
            assert (a["say"] + b["say"]).replace(" ", "") == romaji.speech(text).replace(" ", "")


def test_a_small_bank(tmp_path):
    b = bank(tmp_path, WHEN + WITH + frame())
    assert [p.id for p in b.pools] == ["when", "with"]
    assert b.frames[0].asks == ("when", "with")


@pytest.mark.parametrize("text, error", [
    (WHEN + WITH + frame(asks='["when", "where"]'), "no pool where"),
    (WHEN + WITH + frame(asks='["when", "when"]'), "named twice"),
    (WHEN + WITH + frame(lesson=4, start="起[お]きます|。"), "fewer than 2"),
    (WHEN + WITH + WITH.replace('"with"', '"company"') + frame(), "no frame asks: company"),
    (WHEN + WITH.replace("lesson = 7", "lesson = 4") + frame(), "before its pool"),
    (WHEN + WITH.replace("母[はは]", "妻[つま]") + frame(), "not a word of lessons 1–7"),
    (WHEN + WITH.replace("|と\", {TR} }}]".format(TR=TR), "|と|。\", {TR} }}]".format(TR=TR)) + frame(), "does not end one"),
    (WHEN + WITH + frame().replace("食[た]べます|。", "食[た]べます"), "ending in 。"),
    (WHEN.replace('"when"', '"When"') + WITH + frame(), "lowercase"),
    (WHEN + WITH + frame() + f'\n[[new]]\nja = "公[こう]園[えん]"\n{TR.replace(", ", chr(10))}\n', "never used"),
])
def test_bad_banks_are_errors(tmp_path, text, error):
    with pytest.raises(ContentError, match=error):
        bank(tmp_path, text)


def test_every_frame_start_is_spoken():
    """A drill's first sentence is its frame's start alone: that one can have a clip."""
    from ho.build import load_content
    from ho.site import spoken_texts

    content = load_content(ROOT / "content", ROOT / "ref/kanji.json", ROOT / "audio")
    assert {f.start.ja for f in content.snowball_bank.frames} <= set(spoken_texts(content))
