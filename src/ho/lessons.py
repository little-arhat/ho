"""Lessons: one Minna no Nihongo chapter each.

A lesson is `content/lessons/NN.toml` (rules, exercises, teacher's notes)
plus `content/lessons/NN.vocab.csv` (its words). Learner-facing text comes
in English, Russian and Ukrainian; Japanese is in furigana notation.
"""

from __future__ import annotations

import csv
import re
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass, fields, is_dataclass
from pathlib import Path
from typing import Any

from ho import furigana
from ho.errors import ContentError
from ho.fields import LANGS, Line, Text, check_keys, japanese, line, translations

BLANK = "＿"


@dataclass(frozen=True)
class Part:
    """One block of a pattern diagram: fixed Japanese, or a slot to fill."""

    ja: str = ""
    slot: str = ""
    label: Text | None = None


@dataclass(frozen=True)
class Table:
    head: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    meaning: tuple[Text, ...] = ()  # one per row, shown beside it in the learner's language


@dataclass(frozen=True)
class Rule:
    title: Text
    explain: Text
    pattern: tuple[Part, ...]
    table: Table | None
    examples: tuple[Line, ...]


@dataclass(frozen=True)
class Choice:
    ja: str
    options: tuple[str, ...]
    answer: str
    tr: Text


@dataclass(frozen=True)
class Reorder:
    parts: tuple[str, ...]
    tr: Text


@dataclass(frozen=True)
class Note:
    date: str
    text: str


def word_key(ja: str) -> str:
    """A word's identity: its furigana with the reading, so 何[なに] ≠ 何[なん].

    Neither the slot mark (～ or ~, as in ～でございます) nor an expression's
    final 。 or ？ (違います。) is part of the word."""
    return ja.replace("～", "").replace("~", "").strip().rstrip("。？！?!")


@dataclass(frozen=True)
class Word:
    kanji: str
    kana: str
    furigana: str
    tr: Text
    note: Text | None
    example: Line | None


@dataclass(frozen=True)
class Lesson:
    number: int
    title: Text
    grammar: str
    rules: tuple[Rule, ...]
    exercises: tuple[Choice | Reorder, ...]
    notes: tuple[Note, ...]
    vocab: tuple[Word, ...]


def _part(row: dict[str, Any], where: str) -> Part:
    if "ja" in row:
        check_keys(row, {"ja"}, set(), where)
        return Part(ja=japanese(row["ja"], where))
    check_keys(row, {"slot", *LANGS}, set(), where)
    if not re.fullmatch(r"[a-z]+", row["slot"]):
        raise ContentError(f"{where}: slot id must be lowercase letters")
    return Part(slot=row["slot"], label=translations({k: row[k] for k in LANGS}, where))


def _table(row: dict[str, Any], where: str) -> Table:
    check_keys(row, {"head", "rows"}, {"meaning"}, where)
    head = tuple(japanese(h, where) for h in row["head"])
    rows = tuple(tuple(japanese(c, where) for c in r) for r in row["rows"])
    if any(len(r) != len(head) for r in rows):
        raise ContentError(f"{where}: every row needs {len(head)} cells")
    meaning = tuple(translations(m, f"{where} meaning #{i + 1}") for i, m in enumerate(row.get("meaning", ())))
    if meaning and len(meaning) != len(rows):
        raise ContentError(f"{where}: meaning needs one entry per row ({len(rows)})")
    return Table(head, rows, meaning)


def _strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, tuple):
        for v in value:
            yield from _strings(v)
    elif is_dataclass(value):
        for f in fields(value):
            yield from _strings(getattr(value, f.name))


def _require_readings(value: object, where: str) -> None:
    """A lesson teaches from its text, so every kanji in it carries a reading
    (the teacher's notes, kept verbatim, aside)."""
    for text in _strings(value):
        if kanji := furigana.unread_kanji(text):
            raise ContentError(f"{where}: {kanji!r} needs a reading in {text!r}")


def _rule(row: dict[str, Any], where: str) -> Rule:
    check_keys(row, {"title", "explain"}, {"pattern", "table", "example"}, where)
    return Rule(
        title=translations(row["title"], f"{where} title"),
        explain=translations(row["explain"], f"{where} explain"),
        pattern=tuple(_part(p, f"{where} pattern") for p in row.get("pattern", ())),
        table=_table(row["table"], f"{where} table") if "table" in row else None,
        examples=tuple(line(e, f"{where} example #{i + 1}") for i, e in enumerate(row.get("example", ()))),
    )


def _exercise(row: dict[str, Any], where: str) -> Choice | Reorder:
    kind = row.get("kind")
    if kind == "choice":
        check_keys(row, {"kind", "ja", "options", "answer", *LANGS}, set(), where)
        if row["ja"].count(BLANK) != 1:
            raise ContentError(f"{where}: the sentence needs exactly one {BLANK}")
        if row["answer"] not in row["options"] or len(set(row["options"])) != len(row["options"]):
            raise ContentError(f"{where}: options must be distinct and include the answer")
        return Choice(japanese(row["ja"], where), tuple(japanese(o, where) for o in row["options"]),
                      row["answer"], translations({k: row[k] for k in LANGS}, where))
    if kind == "reorder":
        check_keys(row, {"kind", "parts", *LANGS}, set(), where)
        if len(row["parts"]) < 3 or len(set(row["parts"])) != len(row["parts"]):
            raise ContentError(f"{where}: needs at least 3 distinct parts")
        return Reorder(tuple(japanese(p, where) for p in row["parts"]), translations({k: row[k] for k in LANGS}, where))
    raise ContentError(f"{where}: kind must be 'choice' or 'reorder'")


def teacher_note(row: dict[str, Any], where: str) -> Note:
    check_keys(row, {"text"}, {"date"}, where)
    date = row.get("date", "")
    if date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(date)):
        raise ContentError(f"{where}: date must be YYYY-MM-DD")
    return Note(str(date), japanese(row["text"].strip(), where))


VOCAB_COLUMNS = ("kanji", "kana", "furigana", *LANGS, *(f"note_{k}" for k in LANGS),
                 "example", *(f"example_{k}" for k in LANGS))


def _optional_text(row: dict[str, str], prefix: str, where: str) -> Text | None:
    values = {k: row[f"{prefix}_{k}"] for k in LANGS}
    if not any(values.values()):
        return None
    return translations(values, f"{where} {prefix}")


def load_vocab(path: Path) -> tuple[Word, ...]:
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != VOCAB_COLUMNS:
            raise ContentError(f"{path}: columns must be {','.join(VOCAB_COLUMNS)}")
        out = []
        for line, row in enumerate(reader, start=2):
            where = f"{path}:{line}"
            fg = japanese(row["furigana"], where)
            written = row["kanji"] or row["kana"]
            if furigana.plain(fg) != written or furigana.reading(fg) != row["kana"]:
                raise ContentError(f"{where}: furigana {fg!r} does not give {written!r} / {row['kana']!r}")
            example = None
            if row["example"]:
                tr = _optional_text(row, "example", where)
                if tr is None:
                    raise ContentError(f"{where}: example needs translations")
                example = Line(japanese(row["example"], where), tr)
            elif any(row[f"example_{k}"] for k in LANGS):
                raise ContentError(f"{where}: example translation without an example")
            out.append(Word(row["kanji"], row["kana"], fg,
                            translations({k: row[k] for k in LANGS}, where),
                            _optional_text(row, "note", where), example))
        return tuple(out)


def load_lesson(path: Path) -> Lesson:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    where = str(path)
    check_keys(data, {"number", "title", "grammar"}, {"rule", "exercise", "note"}, where)
    if f"{data['number']:02d}.toml" != path.name:
        raise ContentError(f"{where}: number {data['number']} does not match the file name")
    vocab_path = path.with_name(f"{data['number']:02d}.vocab.csv")
    lesson = Lesson(
        number=data["number"],
        title=translations(data["title"], f"{where} title"),
        grammar=japanese(data["grammar"], f"{where} grammar"),
        rules=tuple(_rule(r, f"{where} rule #{i + 1}") for i, r in enumerate(data.get("rule", ()))),
        exercises=tuple(_exercise(e, f"{where} exercise #{i + 1}") for i, e in enumerate(data.get("exercise", ()))),
        notes=tuple(teacher_note(n, f"{where} note #{i + 1}") for i, n in enumerate(data.get("note", ()))),
        vocab=load_vocab(vocab_path) if vocab_path.exists() else (),
    )
    _require_readings((lesson.title, lesson.grammar, lesson.rules, lesson.exercises), where)
    return lesson


def load_lessons(directory: Path) -> tuple[Lesson, ...]:
    lessons = tuple(load_lesson(p) for p in sorted(directory.glob("[0-9][0-9].toml")))
    numbers = [lesson.number for lesson in lessons]
    if len(set(numbers)) != len(numbers):
        raise ContentError(f"{directory}: duplicate lesson numbers")
    return lessons


def exercises_view(lesson: Lesson) -> list[dict[str, Any]]:
    """Exercises as the page's JSON; Japanese as ruby segments."""
    out: list[dict[str, Any]] = []
    for ex in lesson.exercises:
        tr = {k: getattr(ex.tr, k) for k in LANGS}
        if isinstance(ex, Choice):
            before, after = ex.ja.split(BLANK)
            out.append({"kind": "choice", "before": furigana.segments_json(before),
                        "after": furigana.segments_json(after),
                        "options": [furigana.segments_json(o) for o in ex.options],
                        "answer": ex.options.index(ex.answer), **tr})
        else:
            out.append({"kind": "reorder", "parts": [furigana.segments_json(p) for p in ex.parts], **tr})
    return out
