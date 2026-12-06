from znlib import word_count
from znlib.text import longest_word


def test_word_count() -> None:
    assert word_count("a b A c")=={"a": 2, "b": 1, "c": 1}


def test_longest() -> None:
    assert longest_word("hi there everyone") == "everyone"
