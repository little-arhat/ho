"""What kind of word an entry is, for the word book's filter. Pure.

Derived, never stored: our vocabulary is written the way the book prints it
(verbs in ～ます form, set phrases with their 。), so a few rules on that
shape run first, and MeCab's class of the word's last part (Japanese puts
the head last: IMCの社員 is a noun) decides the rest. Where MeCab is wrong,
mostly kana-only words it takes for something else (たい "sea bream" read
as the auxiliary), OVERRIDES says what the word is; a word MeCab cannot
class at all is a content error naming it, so nothing gets a guessed tag.
"""

from __future__ import annotations

import re
from enum import Enum
from functools import cache

from ho import furigana
from ho.errors import ContentError
from ho.lessons import word_key
from ho.romaji import tagger


class Tag(Enum):
    """value: the filter key; label: the button."""
    NOUN = ("noun", "NOUNS")
    VERB = ("verb", "VERBS")
    ADJ_I = ("adj-i", "い-ADJ")
    ADJ_NA = ("adj-na", "な-ADJ")
    ADVERB = ("adverb", "ADVERBS")
    PRONOUN = ("pronoun", "PRONOUNS")
    NUMBER = ("number", "NUMBERS & COUNTERS")
    QUESTION = ("question", "QUESTION WORDS")
    CONJUNCTION = ("conjunction", "CONJUNCTIONS")
    INTERJECTION = ("interjection", "INTERJECTIONS")
    EXPRESSION = ("expression", "EXPRESSIONS")

    def __init__(self, key: str, label: str) -> None:
        self.key = key
        self.label = label


# Words MeCab classes wrongly, by word_key. Each is checked by a test.
OVERRIDES: dict[str, Tag] = {
    "普[ふ]通[つう]": Tag.NOUN,  # the book's 普通 is the local train
    "生[なま]": Tag.NOUN,  # draft beer
    "時[とき]々[どき]": Tag.ADVERB,  # MeCab: a noun that may be used as an adverb
    "少[しょう]々[しょう]": Tag.ADVERB,
    "ごめん": Tag.EXPRESSION,
    "お疲[つか]れ様[さま]": Tag.EXPRESSION,
    "千[せん]": Tag.NUMBER,
    "円[えん]": Tag.NUMBER,  # counters written on their own; with the slot mark see COUNTERS
    "個[こ]": Tag.NUMBER,
    "階[かい]": Tag.NUMBER,
    "歳[さい]": Tag.NUMBER,
    "分[ふん]": Tag.NUMBER,
    "時[じ]": Tag.NUMBER,  # MeCab has no class for the lone kanji
    "ととのう": Tag.VERB,  # 整う, the calm after sauna and cold bath; MeCab misreads the kana
    "時[とき]": Tag.NOUN,  # time, moment (その時); MeCab: a symbol for the lone kanji
    "すごく": Tag.ADVERB,  # the く-form of すごい, learnt as an adverb; MeCab: the adjective
    "様[さま]": Tag.NOUN,  # the honorific suffix (お客様); MeCab: a な-adjective
    "どんな": Tag.PRONOUN,  # the ど of こそあど (この・その・あの・どの, こんな…どんな); MeCab: a な-adjective
    "かに": Tag.NOUN,  # crab; MeCab: か + に
    "それから": Tag.CONJUNCTION,  # and then; MeCab: それ + から
    "でも": Tag.CONJUNCTION,  # but; MeCab: the particle
    "これから": Tag.ADVERB,  # from now on; MeCab: これ + から
    "まめ": Tag.NOUN,  # beans; MeCab: the な-adjective "diligent"
    "ほうれんそう": Tag.NOUN,  # spinach; MeCab: ほうれん + the そう of hearsay
    "たい": Tag.NOUN,  # sea bream; MeCab: the auxiliary ～たい
    "たら": Tag.NOUN,  # cod; MeCab: the conjunction
    "お守[まも]り": Tag.NOUN,  # an amulet; MeCab: お + the verb stem
    "カリナ": Tag.NOUN,  # a name, unknown to MeCab
    "下[へ]手[た]": Tag.ADJ_NA,  # poor at; MeCab: a plain noun
    "クラシック": Tag.NOUN,  # classical music; MeCab: a な-adjective
    "だいたい": Tag.ADVERB,  # mostly; MeCab: a noun that may be used as an adverb
    "たくさん": Tag.ADVERB,  # many, much; MeCab: a な-adjective
    "早[はや]く": Tag.ADVERB,  # the book's adverb; MeCab: the い-adjective 早い
    "どうして": Tag.ADVERB,  # why; MeCab: どう + して
}

# Counters, by their furigana. After the slot mark (～本[ほん]) one is a counting
# word, though MeCab files most as plain nouns: alone, 本[ほん] is "book".
COUNTERS = {"本[ほん]", "枚[まい]", "個[こ]", "台[だい]", "冊[さつ]", "匹[ひき]", "杯[はい]", "人[にん]", "回[かい]"}

# A numeral and a counter, read as one word by MeCab now and then (三本 as a
# surname, 二人): numbers whatever MeCab says.
_COUNTED = re.compile("^[何〇一二三四五六七八九十百千万０-９0-9]+(?:{})$".format("|".join(
    [furigana.plain(c) for c in sorted(COUNTERS)]
    + ["階", "歳", "円", "分", "時", "日", "月", "つ", "度", "曲", "膳", "週間", "時間", "か月"])))

# Asking words, on top of their class: exact words, and 何 with a counter (何歳, 何階).
_QUESTION_WORDS = {"何", "誰", "どなた", "どこ", "どちら", "どっち", "どれ", "どの", "どんな", "どう",
                   "いつ", "いくら", "いくつ", "おいくつ", "なぜ", "どうして"}

_SET_PHRASE = re.compile(r"[。？！?!、\s]")  # an entry the book prints as a sentence or a run of words
_HEAD_CLASS = {
    "名詞": Tag.NOUN, "接尾辞": Tag.NOUN,
    "形容詞": Tag.ADJ_I, "形状詞": Tag.ADJ_NA,
    "副詞": Tag.ADVERB, "代名詞": Tag.PRONOUN,
    "接続詞": Tag.CONJUNCTION, "感動詞": Tag.INTERJECTION,
    "動詞": Tag.EXPRESSION, "助動詞": Tag.EXPRESSION, "助詞": Tag.EXPRESSION,  # not ～ます: いらっしゃい, すみません, 九時から
}
_NOT_A_PART = {"補助記号", "空白"}
_COUNTER = {"助数詞", "助数詞可能"}
_ADVERBIAL = {"に", "で", "も"}  # a word plus one of these is said as an adverb: 一緒に, 自分で, 一度も


def derive(ja: str) -> Tag:
    """The part of speech the rules and MeCab give a word, before OVERRIDES."""
    plain = furigana.plain(ja).replace("～", "").replace("~", "").strip()
    if _SET_PHRASE.search(plain):
        return Tag.EXPRESSION
    nodes = [t for t in tagger()(plain) if t.feature.pos1 not in _NOT_A_PART]
    parts = [t.feature for t in nodes]
    if _COUNTED.match(plain):
        return Tag.NUMBER
    if not parts:
        raise ContentError(f"word {ja!r}: no part of speech; add it to ho.pos.OVERRIDES")
    if plain.endswith("ます") and len(parts) >= 2 and parts[-2].pos1 == "動詞":  # 起きます, 勉強します
        return Tag.VERB
    body = parts[1:] if parts[0].pos1 == "接頭辞" else parts  # おいくつ
    numerals = [p for p in body if p.pos2 == "数詞"]
    rest = [p for p in body if p.pos2 != "数詞"]
    if numerals and body[0].pos2 == "数詞" and (len(rest) <= 1 or all(p.pos3 in _COUNTER for p in rest)):
        return Tag.NUMBER  # 百, 三階, 二十日, 四人, ９時４５分: numerals and counters
    if len(parts) == 1 and parts[0].pos1 == "名詞" and parts[0].pos3 == "形状詞可能":
        return Tag.ADJ_NA  # 元気, 便利, 暇: MeCab files them as nouns that can act as な-adjectives
    if (len(parts) >= 2 and parts[-1].pos1 == "助詞" and nodes[-1].surface in _ADVERBIAL
            and all(p.pos1 != "動詞" for p in parts[:-1])):  # いつも, 一緒に, 一人で, 一度も
        return Tag.ADVERB
    head = parts[-1]
    tag = _HEAD_CLASS.get(head.pos1)
    if tag is None:
        raise ContentError(f"word {ja!r}: MeCab classes it as {head.pos1}; add it to ho.pos.OVERRIDES")
    return tag


@cache  # the build asks for each word several times; MeCab is the slow part
def tags(ja: str) -> tuple[Tag, ...]:
    """A word's tags: its part of speech, then QUESTION for an asking word."""
    key = word_key(ja)
    counter = ja.lstrip().startswith(("～", "~")) and key in COUNTERS
    pos = OVERRIDES.get(key) or (Tag.NUMBER if counter else derive(ja))
    plain = furigana.plain(word_key(ja))
    asks = plain in _QUESTION_WORDS or (pos is Tag.NUMBER and plain.startswith(("何", "おいくつ")))
    return (pos, Tag.QUESTION) if asks else (pos,)
