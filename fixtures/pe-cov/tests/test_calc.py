import pytest
from calc import div, which


def test_div():
    assert div(6, 3) == 2


def test_which():
    assert which() in ("new", "old")


def test_zero():  # fails: planted bug
    with pytest.raises(ZeroDivisionError):
        div(1, 0)
