import pytest

from ho.errors import ContentError
from ho.pos import OVERRIDES, Tag, derive, tags


@pytest.mark.parametrize("ja, expected", [
    ("起[お]きます", Tag.VERB),
    ("勉[べん]強[きょう]します", Tag.VERB),  # a noun + します is a verb
    ("大[おお]きい", Tag.ADJ_I),
    ("静[しず]か", Tag.ADJ_NA),
    ("便[べん]利[り]", Tag.ADJ_NA),  # MeCab: a noun that can act as a な-adjective
    ("先[せん]生[せい]", Tag.NOUN),
    ("IMCの社[しゃ]員[いん]", Tag.NOUN),  # the head comes last
    ("私[わたし]", Tag.PRONOUN),
    ("とても", Tag.ADVERB),
    ("一[いっ]緒[しょ]に", Tag.ADVERB),  # a word + に・で・も
    ("一[いち]度[ど]も", Tag.ADVERB),
    ("そして", Tag.CONJUNCTION),
    ("えーと", Tag.INTERJECTION),
    ("三[さん]階[がい]", Tag.NUMBER),
    ("９時[じ]４５分[ふん]", Tag.NUMBER),  # numerals and counters
    ("一[いっ]戸[こ]建[だ]て", Tag.NOUN),  # a numeral inside a noun
    ("そうですか。", Tag.EXPRESSION),  # printed as a sentence
    ("どうぞ よろしく。", Tag.EXPRESSION),
    ("すみません", Tag.EXPRESSION),  # not a ～ます verb
    ("九[く]時[じ]から", Tag.EXPRESSION),
    ("～人[じん]", Tag.NOUN),  # the slot mark is not part of the word
])
def test_part_of_speech(ja, expected):
    assert tags(ja)[0] is expected


@pytest.mark.parametrize("ja", ["何[なん]", "誰[だれ]", "どこ", "いくら", "何[なん]階[がい]", "おいくつ", "どんな"])
def test_question_words_carry_both_tags(ja):
    assert Tag.QUESTION in tags(ja) and tags(ja)[0] is not Tag.QUESTION


@pytest.mark.parametrize("ja", ["どうぞ", "どうも。", "これ", "三[さん]階[がい]"])
def test_not_question_words(ja):
    assert Tag.QUESTION not in tags(ja)


@pytest.mark.parametrize("ja, tag", OVERRIDES.items())
def test_overrides_are_needed_and_hold(ja, tag):
    assert tags(ja)[0] is tag
    try:
        derived = derive(ja)
    except ContentError:
        derived = None
    assert derived is not tag, f"{ja} needs no override any more"


def test_unclassifiable_word_is_an_error():
    with pytest.raises(ContentError, match="OVERRIDES"):
        tags("〆")
