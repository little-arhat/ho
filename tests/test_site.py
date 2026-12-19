import json

from ho.site import embed_json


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
