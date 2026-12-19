from pathlib import Path

import pytest

from ho.errors import ContentError
from ho.lessons import load_lessons
from ho.snowball import load_snowball, load_snowballs, version, versions

ROOT = Path(__file__).parent.parent
LESSONS = load_lessons(ROOT / "content/lessons")

TR = 'en = "e", ru = "р", uk = "у", es = "s"'
START = f'start = {{ ja = "魚[さかな]|を|食[た]べます|。", {TR} }}\nfull = {{ {TR} }}\n'


def step(ask, piece):
    return f'\n[[step]]\nask = {{ ja = "{ask}", {TR} }}\npiece = {{ ja = "{piece}", {TR} }}\n'


WHEN = step("いつ|？", "日[にち]曜[よう]日[び]|に")
WHERE = step("どこ|で|？", "レストラン|で")


def drill(tmp_path, body, name="06-t.toml", lesson=6):
    f = tmp_path / name
    f.write_text(f"lesson = {lesson}\n" + body)
    return f


def test_real_drills_load():
    assert len(load_snowballs(ROOT / "content/snowball", LESSONS)) >= 12


def test_versions_put_answered_pieces_in_sentence_order_before_the_start(tmp_path):
    s = load_snowball(drill(tmp_path, START + WHEN + WHERE), LESSONS)
    assert versions(s) == (
        "魚[さかな]を食[た]べます。",
        "日[にち]曜[よう]日[び]に魚[さかな]を食[た]べます。",
        "レストランで魚[さかな]を食[た]べます。",
        "日[にち]曜[よう]日[び]にレストランで魚[さかな]を食[た]べます。",
    )
    assert version(s, 0b10) == versions(s)[2]


def test_words_are_held_to_the_lesson(tmp_path):
    with pytest.raises(ContentError, match="not a word of lessons 1–5"):
        load_snowball(drill(tmp_path, START + WHEN + WHERE, name="05-t.toml", lesson=5), LESSONS)


def test_declared_new_word(tmp_path):
    body = START + WHEN + step("どこ|で|？", "公[こう]園[えん]|で") + f'\n[[new]]\nja = "公[こう]園[えん]"\n{TR.replace(", ", chr(10))}\n'
    s = load_snowball(drill(tmp_path, body), LESSONS)
    assert any(w.lesson is None for w in s.words)


@pytest.mark.parametrize("body, error", [
    (START + WHEN, "2–4"),
    (START + WHEN * 2, "same piece"),
    (START + WHEN + step("どこ|で|？", "レストラン|で|。"), "does not end one"),
    (START.replace("食[た]べます|。", "食[た]べます") + WHEN + WHERE, "ending in 。"),
    (START + WHEN + WHERE + '\n[[new]]\nja = "公[こう]園[えん]"\nen = "e"\nru = "р"\nuk = "у"\nes = "s"\n', "never used"),
])
def test_bad_drills_are_errors(tmp_path, body, error):
    with pytest.raises(ContentError, match=error):
        load_snowball(drill(tmp_path, body), LESSONS)


def test_name_must_match_lesson(tmp_path):
    with pytest.raises(ContentError, match="match the file name"):
        load_snowball(drill(tmp_path, START + WHEN + WHERE, name="07-t.toml"), LESSONS)


def test_every_version_is_spoken():
    """Each sentence 'ours' can show has a listen button, so each needs a clip."""
    from ho.build import load_content
    from ho.site import spoken_texts

    content = load_content(ROOT / "content", ROOT / "ref/kanji.json", ROOT / "audio")
    spoken = set(spoken_texts(content))
    assert {v for s in content.snowballs for v in versions(s)} <= spoken
