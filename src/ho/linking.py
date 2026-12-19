"""Linking pre-segmented Japanese to the vocabulary.

Content written for learners (reading texts, snowball drills) is Japanese in
tokens joined by "|", each in furigana notation. A token links to a word so
the reader can tap it, and so the loader can hold the text to the words of
its lesson and the earlier ones:

    私[わたし]|は|デパート|へ|行[い]きました=行[い]きます|。

`surface=word` names the dictionary form when the surface is inflected.
Every token with kanji or katakana must be a known word, or a word the
content declares under [[new]]. Tokens written only in hiragana (particles,
endings) need not link; if one matches a word, it links anyway.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from ho import furigana
from ho.errors import ContentError
from ho.fields import LANGS, Text, check_keys, japanese, translations
from ho.lessons import Lesson, word_key

_NEEDS_LINK = re.compile(f"[{furigana.KANJI}ァ-ヺー]")


@dataclass(frozen=True)
class Word:
    ja: str
    tr: Text
    lesson: int | None  # None: new in this text


@dataclass(frozen=True)
class Token:
    ja: str
    word: int | None  # index into the linker's words


def vocabulary(lessons: tuple[Lesson, ...], upto: int) -> dict[str, Word]:
    """The words of lessons 1–`upto`, by word_key; a word keeps its first lesson."""
    out: dict[str, Word] = {}
    for lesson in lessons:
        if lesson.number > upto:
            continue
        for w in lesson.vocab:
            out.setdefault(word_key(w.furigana), Word(w.furigana, w.tr, lesson.number))
    return out


def new_words(rows: list[dict[str, Any]], known: dict[str, Word], where: str) -> dict[str, Word]:
    """The [[new]] words a text declares: each with its translations, none already known."""
    out = {}
    for i, row in enumerate(rows):
        w = f"{where} new #{i + 1}"
        check_keys(row, {"ja", *LANGS}, set(), w)
        out[word_key(japanese(row["ja"], w))] = Word(row["ja"], translations({k: row[k] for k in LANGS}, w), None)
    clash = sorted(set(out) & set(known))
    if clash:
        raise ContentError(f"{where}: declared new but already in the vocabulary: {', '.join(clash)}")
    return out


class Linker:
    """Resolves tokens to words, collecting the words in order of first use."""

    def __init__(self, lookup: dict[str, Word], scope: str):
        self.lookup = lookup
        self.scope = scope  # what the known words are, for errors: "lessons 1–5"
        self.index: dict[str, int] = {}
        self.words: list[Word] = []

    def token(self, raw: str, where: str, *, must_link: bool = False) -> Token:
        surface, _, target = raw.partition("=")
        japanese(surface, where)
        key = word_key(japanese(target, where) if target else surface)
        word = self.lookup.get(key)
        if word is None and (must_link or target or _NEEDS_LINK.search(furigana.plain(surface))):
            raise ContentError(f"{where}: {key!r} is not a word of {self.scope}; declare it under [[new]]")
        if word is None:
            return Token(surface, None)
        if key not in self.index:
            self.index[key] = len(self.words)
            self.words.append(word)
        return Token(surface, self.index[key])

    def tokens(self, ja: str, where: str) -> tuple[Token, ...]:
        return tuple(self.token(raw, where) for raw in ja.split("|"))

    def check_all_used(self, new: dict[str, Word], where: str) -> None:
        unused = sorted(set(new) - set(self.index))
        if unused:
            raise ContentError(f"{where}: new words never used: {', '.join(unused)}")
