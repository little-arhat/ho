from pathlib import Path

import pytest

from ho.errors import ContentError
from ho.lessons import VOCAB_COLUMNS, exercises_view, load_lesson, load_lessons, load_vocab

LESSONS = Path(__file__).parent.parent / "content/lessons"
HEAD = 'number = 9\ntitle = { en = "t", ru = "т", uk = "т", es = "t" }\ngrammar = "は"\n'


def write(tmp_path, body, name="09.toml"):
    f = tmp_path / name
    f.write_text(HEAD + body)
    return f


def test_real_lessons_load():
    lessons = load_lessons(LESSONS)
    assert lessons and lessons[0].number == 1
    assert all(lesson.rules and lesson.vocab for lesson in lessons)


def test_choice_view(tmp_path):
    f = write(tmp_path, '''
[[exercise]]
kind = "choice"
ja = "私[わたし]＿学[がく]生[せい]です。"
options = ["は", "の"]
answer = "の"
en = "e"
ru = "р"
uk = "у"
es = "s"
''')
    (x,) = exercises_view(load_lesson(f))
    assert x["before"] == [["私", "わたし"]]
    assert x["answer"] == 1


@pytest.mark.parametrize(("body", "message"), [
    ('[[exercise]]\nkind="choice"\nja="はい"\noptions=["a","b"]\nanswer="a"\nen="e"\nru="р"\nuk="у"\nes="s"\n', "exactly one"),
    ('[[exercise]]\nkind="choice"\nja="＿です"\noptions=["a","b"]\nanswer="c"\nen="e"\nru="р"\nuk="у"\nes="s"\n', "include the answer"),
    ('[[exercise]]\nkind="reorder"\nparts=["a","b"]\nen="e"\nru="р"\nuk="у"\nes="s"\n', "at least 3"),
    ('[[rule]]\ntitle={en="e",ru="р",uk="",es="s"}\nexplain={en="e",ru="р",uk="у",es="s"}\n', "non-empty"),
    ('[[rule]]\ntitle={en="e",ru="р",uk="у",es="s"}\nexplain={en="e",ru="р",uk="у",es="s"}\nexmple=[]\n', "unknown"),
    ('[[note]]\ndate="11/11"\ntext="x"\n', "YYYY-MM-DD"),
])
def test_rejects(tmp_path, body, message):
    with pytest.raises(ContentError, match=message):
        load_lesson(write(tmp_path, body))


def test_number_must_match_file(tmp_path):
    with pytest.raises(ContentError, match="file name"):
        load_lesson(write(tmp_path, "", name="08.toml"))


def test_vocab_furigana_must_match(tmp_path):
    f = tmp_path / "v.csv"
    f.write_text(",".join(VOCAB_COLUMNS) + "\n私,わたくし,私[わたし],I,я,я,yo,,,,,,,,,\n")
    with pytest.raises(ContentError, match="does not give"):
        load_vocab(f)


def test_vocab_example_needs_translations(tmp_path):
    f = tmp_path / "v.csv"
    f.write_text(",".join(VOCAB_COLUMNS) + "\n私,わたし,私[わたし],I,я,я,yo,,,,,私[わたし]です。,I am.,,,\n")
    with pytest.raises(ContentError, match="example"):
        load_vocab(f)


def test_translation_in_the_wrong_alphabet_is_caught():
    from ho.fields import translations
    with pytest.raises(ContentError, match="uk has the letter"):
        translations({"en": "student", "ru": "студент", "uk": "студенты", "es": "estudiante"}, "w")
    with pytest.raises(ContentError, match="ru has the letter"):
        translations({"en": "child", "ru": "дітина", "uk": "дитина", "es": "niño"}, "w")
    with pytest.raises(ContentError, match="es has the letter"):
        translations({"en": "child", "ru": "ребёнок", "uk": "дитина", "es": "дитина"}, "w")




def test_table_meaning_is_one_per_row():
    from ho.lessons import _table
    t = _table({"head": ["", "猫[ねこ]が"], "rows": [["＋", "好[す]きです"]], "meaning": [{"en": "I like it", "ru": "a", "uk": "a", "es": "a"}]}, "t")
    assert t.meaning[0].en == "I like it"
    with pytest.raises(ContentError, match="one entry per row"):
        _table({"head": [""], "rows": [["＋"], ["−"]], "meaning": [{"en": "a", "ru": "a", "uk": "a", "es": "a"}]}, "t")


RULE = '''
[[rule]]
title = {{ en = "{t}", ru = "т", uk = "т", es = "t" }}
explain = {{ en = "e", ru = "р", uk = "у", es = "s" }}
'''


def test_rule_kanji_needs_a_reading(tmp_path):
    with pytest.raises(ContentError, match="'好' needs a reading"):
        load_lesson(write(tmp_path, RULE.format(t="が 好き")))
    assert load_lesson(write(tmp_path, RULE.format(t="が 好[す]き"))).rules


def test_teacher_notes_stay_verbatim(tmp_path):
    lesson = load_lesson(write(tmp_path, '[[note]]\ntext = "お母さん"\n'))
    assert lesson.notes
