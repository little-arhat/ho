import json

from ho.site import embed_json, marked, prose, ruby


def test_embed_json_cannot_open_tags():
    text = str(embed_json({"a": "</script><!--<script>"}))
    assert "<" not in text
    assert json.loads(text) == {"a": "</script><!--<script>"}


def test_every_word_book_line_is_spoken():
    """voice records what spoken_texts lists; an Anki note's sentence needs a clip
    too, and an imported note never gets one later (packages only add)."""
    from pathlib import Path

    from ho.build import load_content
    from ho.site import spoken_texts, word_groups

    root = Path(__file__).parent.parent
    content = load_content(root / "content", root / "ref/kanji.json", root / "audio")
    spoken = set(spoken_texts(content))
    lines = {x for g in word_groups(content) for e in g.entries for x in (e.ja, e.example.ja if e.example else None) if x}
    assert lines <= spoken


def test_every_reading_question_is_spoken():
    """A question has a listen button like the lines of its text."""
    from pathlib import Path

    from ho.build import load_content
    from ho.site import spoken_texts

    root = Path(__file__).parent.parent
    content = load_content(root / "content", root / "ref/kanji.json", root / "audio")
    questions = {q.ja for r in content.readings for q in r.questions}
    assert questions and questions <= set(spoken_texts(content))


def test_ruby_groups_neighbouring_readings_into_one_ruby():
    assert ruby("上[じょう]手[ず]です") == "<ruby>上手<rt>じょうず</rt></ruby>です"
    assert ruby("お願[ねが]い") == "お<ruby>願<rt>ねが</rt></ruby>い"


def test_ruby_keeps_runs_apart_when_kana_stands_between():
    assert ruby("大[だい]好[す]き") == "<ruby>大好<rt>だいす</rt></ruby>き"
    assert ruby("見[み]て聞[き]く") == "<ruby>見<rt>み</rt></ruby>て<ruby>聞<rt>き</rt></ruby>く"


def test_marked_sets_japanese_apart_and_keeps_words_spaced_by_spaces_together():
    assert marked("takes が, not を: 私は 音楽が 好きです.") == (
        'takes <span class="jp" lang="ja">が</span>, not <span class="jp" lang="ja">を</span>: '
        '<span class="jp" lang="ja">私は 音楽が 好きです</span>.'
    )


def test_marked_escapes_the_learner_text():
    assert marked("a < b") == "a &lt; b"


def test_prose_splits_paragraphs_on_blank_lines():
    assert prose("One.\n\nTwo 猫.") == '<p>One.</p><p>Two <span class="jp" lang="ja">猫</span>.</p>'
