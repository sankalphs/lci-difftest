from shop import tax


def test_tax():
    assert tax(200) == 38
