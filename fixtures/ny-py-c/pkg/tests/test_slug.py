import pytest

from nytext import slug


@pytest.mark.parametrize("text, want", [("Hello, World!", "hello-world"), ("The Cat and the Hat", "cat-n-hat"), ("", "")])
def test_slug(text, want):
    assert slug(text) == want


def test_label():
    from nytext.label import label

    assert label({"name": "x"}) == "[x]"
