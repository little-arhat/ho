"""The snowball bank: parts the snowball page puts together into new drills.

`content/snowball-bank.toml` holds pools and frames. A pool is one question
(いつ？ どこで？ 誰と？) with the answers it can take, each a piece that goes in
front of a sentence. A frame is a start sentence and the pools that fit it, in
sentence order, front to back:

    [[pool]]
    id = "with"
    lesson = 5
    ask = { ja = "誰[だれ]|と|？", en = "Who with?", ... }
    piece = [
      { lesson = 5, ja = "友[とも]達[だち]|と", en = "with a friend", ... },
      { lesson = 7, ja = "母[はは]|と", en = "with my mother", ... },
    ]

    [[frame]]
    lesson = 6
    start = { ja = "魚[さかな]|を|食[た]べます|。", en = "I eat fish.", ... }
    asks = ["when", "with", "eat-place"]

The page picks a frame, some of its pools and one piece from each, so every
piece of a pool must make a correct sentence with every frame that names the
pool and with any piece of the frame's other pools: a pool is as specific as
its frames need (`eat-place`, not `place`), and no piece changes the tense.

A lesson says from when a part can be used: a pool's lesson is that of its
question's grammar, a piece's or frame's that of its words and grammar, and
the Japanese is held to the words of lessons 1–lesson plus the bank's [[new]]
words. A piece is never earlier than its pool. The page's lesson filter N
builds a drill from parts of lessons ≤ N with at least one part of lesson N,
so each frame must have two pools usable at its own lesson.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from ho import furigana, romaji
from ho.errors import ContentError
from ho.fields import by_lang, check_keys
from ho.lessons import Lesson
from ho.linking import Linker, new_words, vocabulary
from ho.snowball import MIN_STEPS, Phrase, check_piece, check_start, load_phrase

_ID = re.compile(r"[a-z]+(-[a-z]+)*")


@dataclass(frozen=True)
class Piece:
    lesson: int
    phrase: Phrase


@dataclass(frozen=True)
class Pool:
    id: str
    lesson: int
    ask: Phrase
    pieces: tuple[Piece, ...]

    def usable(self, lesson: int) -> bool:
        return self.lesson <= lesson and any(p.lesson <= lesson for p in self.pieces)


@dataclass(frozen=True)
class Frame:
    lesson: int
    start: Phrase
    asks: tuple[str, ...]  # pool ids, in sentence order


@dataclass(frozen=True)
class Bank:
    pools: tuple[Pool, ...]
    frames: tuple[Frame, ...]


class _Links:
    """Links each part's Japanese to the words of its own lesson, and records
    which [[new]] words the bank uses."""

    def __init__(self, lessons: tuple[Lesson, ...], new_rows: list[dict[str, Any]], where: str):
        self.lessons = lessons
        latest = vocabulary(lessons, max(x.number for x in lessons))
        self.new = new_words(new_rows, latest, where)
        self.used: set[str] = set()

    def phrase(self, value: Any, lesson: int, where: str) -> Phrase:
        if lesson not in {x.number for x in self.lessons}:
            raise ContentError(f"{where}: lesson {lesson} does not exist")
        link = Linker({**vocabulary(self.lessons, lesson), **self.new}, f"lessons 1–{lesson}")
        out = load_phrase(value, link, where)
        self.used |= set(link.index)
        return out

    def check_all_used(self, where: str) -> None:
        unused = sorted(set(self.new) - self.used)
        if unused:
            raise ContentError(f"{where}: new words never used: {', '.join(unused)}")


def _pool(row: dict[str, Any], links: _Links, where: str) -> Pool:
    check_keys(row, {"id", "lesson", "ask", "piece"}, set(), where)
    if not _ID.fullmatch(row["id"]):
        raise ContentError(f"{where}: id {row['id']!r} must be lowercase words joined by -")
    where = f"{where} ({row['id']})"
    lesson = row["lesson"]
    ask = links.phrase(row["ask"], lesson, f"{where} ask")
    pieces = []
    for i, p in enumerate(row["piece"]):
        w = f"{where} piece #{i + 1}"
        if not isinstance(p, dict) or not isinstance(p.get("lesson"), int):
            raise ContentError(f"{w}: expected {{ lesson = N, ja = ..., translations }}")
        if p["lesson"] < lesson:
            raise ContentError(f"{w}: lesson {p['lesson']} is before its pool's lesson {lesson}")
        piece = Piece(p["lesson"], links.phrase({k: v for k, v in p.items() if k != "lesson"}, p["lesson"], w))
        check_piece(piece.phrase, w)
        pieces.append(piece)
    jas = [p.phrase.ja for p in pieces]
    if len(set(jas)) != len(jas):
        raise ContentError(f"{where}: the same piece twice")
    if not pieces:
        raise ContentError(f"{where}: a pool needs pieces")
    return Pool(row["id"], lesson, ask, tuple(pieces))


def _frame(row: dict[str, Any], pools: dict[str, Pool], links: _Links, where: str) -> Frame:
    check_keys(row, {"lesson", "start", "asks"}, set(), where)
    lesson = row["lesson"]
    start = links.phrase(row["start"], lesson, f"{where} start")
    where = f"{where} ({start.ja})"
    check_start(start, where)
    asks = tuple(row["asks"])
    unknown = [a for a in asks if a not in pools]
    if unknown:
        raise ContentError(f"{where}: no pool {', '.join(unknown)}")
    if len(set(asks)) != len(asks):
        raise ContentError(f"{where}: a pool named twice")
    if sum(pools[a].usable(lesson) for a in asks) < MIN_STEPS:
        raise ContentError(f"{where}: fewer than {MIN_STEPS} of its pools are usable at lesson {lesson}")
    return Frame(lesson, start, asks)


def load_bank(path: Path, lessons: tuple[Lesson, ...]) -> Bank:
    where = str(path)
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    check_keys(data, {"pool", "frame"}, {"new"}, where)
    links = _Links(lessons, data.get("new", []), where)
    pools = [_pool(row, links, f"{where} pool #{i + 1}") for i, row in enumerate(data["pool"])]
    by_id = {p.id: p for p in pools}
    if len(by_id) != len(pools):
        raise ContentError(f"{where}: two pools share an id")
    frames = [_frame(row, by_id, links, f"{where} frame #{i + 1}") for i, row in enumerate(data["frame"])]
    unused = sorted(set(by_id) - {a for f in frames for a in f.asks})
    if unused:
        raise ContentError(f"{where}: pools no frame asks: {', '.join(unused)}")
    links.check_all_used(where)
    return Bank(tuple(pools), tuple(frames))


def part_view(p: Phrase) -> dict[str, Any]:
    """A start or piece as the page joins them: a drill's sentence is its pieces'
    values followed by the start's, field by field (`say` joined by spaces)."""
    return {"ja": furigana.segments_json(p.ja), "plain": furigana.plain(p.ja), "kana": furigana.reading(p.ja),
            "say": romaji.speech(p.ja), **by_lang(p.tr)}


def view(bank: Bank, clip: Callable[[str], str]) -> dict[str, Any]:
    """The bank as the snowball page's JSON; frames name pools by index. A start
    alone is the one sentence of a drill that can have a clip."""
    index = {p.id: i for i, p in enumerate(bank.pools)}
    return {
        "pools": [{"lesson": p.lesson, "ask": part_view(p.ask),
                   "pieces": [{"lesson": x.lesson, **part_view(x.phrase)} for x in p.pieces]} for p in bank.pools],
        "frames": [{"lesson": f.lesson, "start": {**part_view(f.start), "clip": clip(f.start.ja)}, "asks": [index[a] for a in f.asks]}
                   for f in bank.frames],
    }
