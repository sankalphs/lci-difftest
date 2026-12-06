import sys
import pytest


def test_pass():
    assert True


def test_fail():
    assert [1, 2] == [1, 3]


@pytest.mark.skip(reason="planted skip")
def test_skip():
    pass


@pytest.mark.xfail(reason="planted xfail")
def test_xfail():
    assert False


@pytest.mark.xfail(strict=True, reason="strict xpass fails")
def test_xpass_strict():
    assert True


@pytest.mark.parametrize("n", [1, 2, 3])
def test_param(n):
    assert n != 2
