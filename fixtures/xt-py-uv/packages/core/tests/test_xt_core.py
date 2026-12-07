from xt_core import slug, words, initials


def test_slug():
    assert slug("Hello, World!") == "hello-world"


def test_words():
    assert words("one two three") == 3


def test_initials():
    assert initials("grace brewster hopper") == "GBH"
