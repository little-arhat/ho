"""Writing (作文): how an essay sits on manuscript paper (原稿用紙), the words
that join its sentences, a model essay, and topics to write about.

`content/writing.toml`:

    [[format]]                      # a rule of manuscript paper, in order
    en = "…"  ru = "…"  uk = "…"  es = "…"

    [[connector]]                   # a word that starts or joins a sentence
    ja = "それから"
    en = "…"  …                     # what it means and when to use it
    example = { ja = "…", en = "…", … }

    [model]                         # a finished essay, laid out on the paper
    title = { ja = "…", en = "…", … }
    name = "マリア　サントス"        # a full-width space is one blank square
    paragraph = [{ ja = "…", en = "…", … }, …]

    [[topic]]
    text = "09-tegami"              # the lesson text it takes its ideas from
    title = { ja = "…", en = "…", … }  # the paper's first line
    task = { ja = "…", en = "…", … }   # what to write

    [[note]]                        # teacher's notes, as in a lesson
    date = 2026-12-23
    text = "…"

A topic belongs to its text's lesson. Japanese here is furigana notation;
the essay is written without furigana on the paper, so the page lays out
the plain text (web/js/genkou.js).
"""

from __future__ import annotations

import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ho import furigana
from ho.errors import ContentError
from ho.fields import LANGS, Line, Text, by_lang, check_keys, japanese, line, translations
from ho.lessons import Note, teacher_note
from ho.reading import Reading


@dataclass(frozen=True)
class Connector:
    ja: str
    tr: Text  # what it means and when to use it
    example: Line


@dataclass(frozen=True)
class Model:
    title: Line
    name: str
    paragraphs: tuple[Line, ...]


@dataclass(frozen=True)
class Topic:
    text: Reading  # where its ideas come from
    title: Line
    task: Line

    @property
    def lesson(self) -> int:
        assert self.text.lesson is not None  # load() takes lesson texts only
        return self.text.lesson


@dataclass(frozen=True)
class Writing:
    format: tuple[Text, ...]
    connectors: tuple[Connector, ...]
    model: Model
    topics: tuple[Topic, ...]  # by lesson, then in file order
    notes: tuple[Note, ...]


def _rows(data: dict[str, Any], key: str, where: str) -> list[dict[str, Any]]:
    rows = data.get(key)
    if not isinstance(rows, list) or not rows:
        raise ContentError(f"{where}: needs at least one [[{key}]]")
    return rows


def _connector(row: dict[str, Any], where: str) -> Connector:
    check_keys(row, {"ja", "example", *LANGS}, set(), where)
    return Connector(japanese(row["ja"], where), translations({k: row[k] for k in LANGS}, where),
                     line(row["example"], f"{where} example"))


def _model(row: Any, where: str) -> Model:
    if not isinstance(row, dict):
        raise ContentError(f"{where}: needs a [model]")
    check_keys(row, {"title", "name", "paragraph"}, set(), where)
    name = row["name"]
    if not isinstance(name, str) or not name.strip() or furigana.plain(japanese(name, where)) != name:
        raise ContentError(f"{where}: name must be plain Japanese, no furigana")
    paragraphs = row["paragraph"]
    if not isinstance(paragraphs, list) or not paragraphs:
        raise ContentError(f"{where}: needs at least one paragraph")
    return Model(line(row["title"], f"{where} title"), name,
                 tuple(line(p, f"{where} paragraph #{i + 1}") for i, p in enumerate(paragraphs)))


def _topic(row: dict[str, Any], texts: dict[str, Reading], where: str) -> Topic:
    check_keys(row, {"text", "title", "task"}, set(), where)
    text = texts.get(row["text"])
    if text is None:
        raise ContentError(f"{where}: text {row['text']!r} is not a lesson reading text")
    return Topic(text, line(row["title"], f"{where} title"), line(row["task"], f"{where} task"))


def load(path: Path, readings: tuple[Reading, ...]) -> Writing:
    where = path.name
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    check_keys(data, {"format", "connector", "model", "topic"}, {"note"}, where)
    texts = {r.id: r for r in readings if r.lesson is not None}
    topics = [_topic(t, texts, f"{where} topic #{i + 1}") for i, t in enumerate(_rows(data, "topic", where))]
    return Writing(
        format=tuple(translations(r, f"{where} format #{i + 1}") for i, r in enumerate(_rows(data, "format", where))),
        connectors=tuple(_connector(r, f"{where} connector #{i + 1}")
                         for i, r in enumerate(_rows(data, "connector", where))),
        model=_model(data["model"], f"{where} model"),
        topics=tuple(sorted(topics, key=lambda t: t.lesson)),
        notes=tuple(teacher_note(n, f"{where} note #{i + 1}") for i, n in enumerate(data.get("note", ()))),
    )


def spoken(w: Writing) -> list[str]:
    """The lines the page has a listen button for."""
    return [*(c.example.ja for c in w.connectors), *(p.ja for p in w.model.paragraphs)]


def _line_view(x: Line) -> dict[str, Any]:
    return {"ja": furigana.segments_json(x.ja), "plain": furigana.plain(x.ja), **by_lang(x.tr)}


def view(w: Writing, slug: Callable[[str], str]) -> dict[str, Any]:
    """Page data: the model to lay out, and the topics, each with its text and
    that text's words of its own lesson (`slug` names a word's page)."""
    return {
        "model": {"title": furigana.plain(w.model.title.ja), "name": w.model.name,
                  "paragraphs": [furigana.plain(p.ja) for p in w.model.paragraphs]},
        "topics": [{"lesson": t.lesson, "title": _line_view(t.title), "task": _line_view(t.task),
                    "text": {"id": t.text.id, **by_lang(t.text.title)},
                    "words": [{"ja": furigana.segments_json(x.ja), **by_lang(x.tr), "slug": slug(x.ja)}
                              for x in t.text.words if x.lesson == t.lesson]}
                   for t in w.topics],
    }
