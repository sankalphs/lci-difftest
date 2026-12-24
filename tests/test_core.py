from pkg.core import total
from pkg.app import label


def test_total() -> None:
    assert total(2) == 4


def test_label() -> None:
    assert label(1) == "2"


def test_bug() -> None:
    assert total(-1) == -2  # planted
