import pytest
from cart import total


@pytest.mark.parametrize("n", range(12))
def test_plain(n):
    assert total([n]) == n


def test_discount():
    assert total([100, 100], 10) == 180
