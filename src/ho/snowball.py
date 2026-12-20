"""Snowball drills: grow one short sentence by adding a detail at a time.

A drill is `content/snowball/NN-name.toml`, for lesson NN. It starts from a
short sentence ending in its verb; each step asks a question in Japanese
(いつ？ どこで？ 誰と？) and gives our answer as a piece that goes in front.
The learner answers the steps in random order, writing the whole longer
sentence each time, and can reveal our version: the start with the pieces
of the steps answered so far, in the order the steps are listed. So the
steps are listed in sentence order, front to back.

    lesson = 6
    start = { ja = "魚[さかな]|を|食[た]べます|。", en = "I eat fish.", ... }
    full = { en = "On Sunday I eat fish at home with my family.", ... }

    [[step]]
    ask = { ja = "いつ|？", en = "When?", ... }
    piece = { ja = "日[にち]曜[よう]日[び]|に", en = "on Sunday", ... }

`full` translates the sentence with every piece. Japanese is tokenized and
held to the words of lessons 1–NN like a reading text (see `ho.linking`);
other words are declared under [[new]].
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from ho import furigana, romaji
from ho.errors import ContentError
from ho.fields import LANGS, Text, by_lang, check_keys, translations
from ho.lessons import Lesson
from ho.linking import Linker, Token, Word, new_words, vocabulary

_ID = re.compile(r"\d\d-[a-z0-9-]+")
MIN_STEPS, MAX_STEPS = 2, 4  # every version is recorded: 2**steps clips per drill


@dataclass(frozen=True)
class Phrase:
    tokens: tuple[Token, ...]
    tr: Text

    @property
    def ja(self) -> str:
        return "".join(t.ja for t in self.tokens)


@dataclass(frozen=True)
class Step:
    ask: Phrase  # the question, in Japanese
    piece: Phrase  # our answer: the words that go in front


@dataclass(frozen=True)
class Snowball:
    id: str
    lesson: int
    start: Phrase
    steps: tuple[Step, ...]  # in sentence order, front to back
    full: Text  # the translation of the sentence with every piece
    words: tuple[Word, ...]


def version(s: Snowball, answered: int) -> str:
    """Our sentence after the steps in the bitmask `answered` (bit i: step i):
    their pieces in sentence order, then the start."""
    return "".join(step.piece.ja for i, step in enumerate(s.steps) if answered >> i & 1) + s.start.ja


def versions(s: Snowball) -> tuple[str, ...]:
    """Every version a learner can be shown, indexed by the bitmask of answered steps."""
    return tuple(version(s, m) for m in range(1 << len(s.steps)))


def load_phrase(value: Any, link: Linker, where: str) -> Phrase:
    if not isinstance(value, dict):
        raise ContentError(f"{where}: expected {{ ja = ..., {', '.join(LANGS)} }}")
    check_keys(value, {"ja", *LANGS}, set(), where)
    return Phrase(link.tokens(value["ja"], where), translations({k: value[k] for k in LANGS}, where))


def check_start(p: Phrase, where: str) -> None:
    if not p.ja.endswith("。"):
        raise ContentError(f"{where}: a sentence ending in 。")


def check_piece(p: Phrase, where: str) -> None:
    if re.search("[。？！]$", p.ja):
        raise ContentError(f"{where}: a piece goes in front of the sentence; it does not end one")


def load_snowball(path: Path, lessons: tuple[Lesson, ...]) -> Snowball:
    where = str(path)
    if not _ID.fullmatch(path.stem):
        raise ContentError(f"{where}: name must be NN-words.toml, NN the lesson")
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    check_keys(data, {"lesson", "start", "full", "step"}, {"new"}, where)
    lesson = data["lesson"]
    if f"{lesson:02d}" != path.stem[:2] or lesson not in {x.number for x in lessons}:
        raise ContentError(f"{where}: lesson {lesson} must exist and match the file name")
    known = vocabulary(lessons, lesson)
    new = new_words(data.get("new", []), known, where)
    link = Linker({**known, **new}, f"lessons 1–{lesson}")
    start = load_phrase(data["start"], link, f"{where} start")
    check_start(start, f"{where} start")
    rows = data["step"]
    if not isinstance(rows, list) or not MIN_STEPS <= len(rows) <= MAX_STEPS:
        raise ContentError(f"{where}: a drill has {MIN_STEPS}–{MAX_STEPS} [[step]]s")
    steps = []
    for i, row in enumerate(rows):
        w = f"{where} step #{i + 1}"
        check_keys(row, {"ask", "piece"}, set(), w)
        step = Step(load_phrase(row["ask"], link, f"{w} ask"), load_phrase(row["piece"], link, f"{w} piece"))
        check_piece(step.piece, f"{w} piece")
        steps.append(step)
    pieces = [s.piece.ja for s in steps]
    if len(set(pieces)) != len(pieces):
        raise ContentError(f"{where}: two steps give the same piece")
    link.check_all_used(new, where)
    return Snowball(path.stem, lesson, start, tuple(steps), translations(data["full"], f"{where} full"),
                    tuple(link.words))


def load_snowballs(directory: Path, lessons: tuple[Lesson, ...]) -> tuple[Snowball, ...]:
    return tuple(load_snowball(p, lessons) for p in sorted(directory.glob("*.toml")))


def view(s: Snowball, clip: Callable[[str], str]) -> dict[str, Any]:
    """A drill as the snowball page's JSON. `versions[m]` is our sentence after the
    steps in bitmask m, with what the page needs to show, say and compare it."""
    phrase = lambda p: {"ja": furigana.segments_json(p.ja), **by_lang(p.tr)}
    return {
        "id": s.id,
        "lesson": s.lesson,
        "start": phrase(s.start),
        "full": by_lang(s.full),
        "steps": [{"ask": phrase(x.ask), "piece": phrase(x.piece)} for x in s.steps],
        "versions": [{"ja": furigana.segments_json(v), "plain": furigana.plain(v), "kana": furigana.reading(v),
                      "say": romaji.speech(v), "clip": clip(v)} for v in versions(s)],
    }
