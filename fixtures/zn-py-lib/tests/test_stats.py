import sys

import pytest

from znlib import mean, median, mode


def test_mean() -> None:
    assert mean([1, 2, 3, 4]) == 2.5


def test_mean_empty() -> None:
    with pytest.raises(ValueError):
        mean([])


def test_median_odd() -> None:
    assert median([3, 1, 2]) == 2


def test_median_even() -> None:
    assert median([4, 1, 3, 2]) == 2.5


def test_mode() -> None:
    assert mode([1, 2, 2, 3, 3]) == 2


@pytest.mark.skipif(sys.version_info < (3, 12), reason="needs 3.12")
def test_new_python() -> None:
    assert sys.version_info >= (3, 12)


@pytest.mark.xfail(reason="known: median of empty raises")
def test_median_empty_returns_nan() -> None:
    assert median([]) != median([])
