import os
from calc import sub, boom


def test_sub():
    assert sub(3, 1) == 2


def test_boom():
    boom(1)


def test_ok():
    assert True
