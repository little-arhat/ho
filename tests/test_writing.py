from pathlib import Path

import pytest

from ho import reading, writing
from ho.errors import ContentError
from ho.lessons import load_lessons
from ho.phrasebook import by_ja, load as load_phrasebook
from ho.verbs import load_verbs
from ho.words import slug

ROOT = Path(__file__).parent.parent
LESSONS = load_lessons(ROOT / "content/lessons")
PHRASES = by_ja(load_phrasebook(ROOT / "content/phrasebook.toml", load_verbs(ROOT / "content/verbs.toml")))
TEXTS = (*reading.load_readings(ROOT / "content/reading", LESSONS, PHRASES),
         *reading.load_scenes(ROOT / "content/scenes", LESSONS, PHRASES))
WRITING = writing.load(ROOT / "content/writing.toml", TEXTS)

TR = 'en = "e", ru = "р", uk = "у", es = "s"'
TR_LINES = TR.replace(", ", "\n")


def page(topic_text="09-tegami", name="山[やま]田[だ]　花[はな]子[こ]"):
    return f'''
[[format]]
{TR_LINES}

[[connector]]
ja = "そして"
{TR_LINES}
example = {{ ja = "静[しず]かです。そして、きれいです。", {TR} }}

[model]
title = {{ ja = "私[わたし]の町[まち]", {TR} }}
name = "{name}"
paragraph = [{{ ja = "静[しず]かです。", {TR} }}]

[[topic]]
text = "{topic_text}"
title = {{ ja = "私[わたし]の生[せい]活[かつ]", {TR} }}
task = {{ ja = "書[か]いてください。", {TR} }}
'''


def load(tmp_path, text):
    f = tmp_path / "writing.toml"
    f.write_text(text)
    return writing.load(f, TEXTS)


def test_the_site_content_loads_with_a_topic_for_every_lesson_text():
    lesson_texts = {r.id for r in TEXTS if r.lesson is not None}
    assert {t.text.id for t in WRITING.topics} == lesson_texts
    assert [t.lesson for t in WRITING.topics] == sorted(t.lesson for t in WRITING.topics)


def test_a_topic_takes_its_lesson_from_its_text(tmp_path):
    w = load(tmp_path, page(name="山田　花子"))
    assert w.topics[0].lesson == 9


def test_a_topic_must_name_a_lesson_text(tmp_path):
    with pytest.raises(ContentError, match="not a lesson reading text"):
        load(tmp_path, page("99-nowhere", name="山田　花子"))
    scene = next(r.id for r in TEXTS if r.lesson is None)
    with pytest.raises(ContentError, match="not a lesson reading text"):
        load(tmp_path, page(scene, name="山田　花子"))


def test_the_name_is_written_as_on_the_paper_without_furigana(tmp_path):
    with pytest.raises(ContentError, match="no furigana"):
        load(tmp_path, page())


def test_a_topic_offers_its_texts_words_of_its_own_lesson():
    view = writing.view(WRITING, slug)
    for t, v in zip(WRITING.topics, view["topics"]):
        assert len(v["words"]) == sum(1 for w in t.text.words if w.lesson == t.lesson)
    assert view["model"]["paragraphs"][0].startswith("私は去年")


def test_connector_examples_and_the_model_are_spoken():
    spoken = writing.spoken(WRITING)
    assert len(spoken) == len(WRITING.connectors) + len(WRITING.model.paragraphs)
