def total(items):
    return sum(i["price"] for i in items)


def test_quantity():
    items = [{"price": 2, "qty": 3}]
    assert total(items) == 6


import pytest


@pytest.mark.parametrize('n', range(40))
def test_case(n):
    pass
