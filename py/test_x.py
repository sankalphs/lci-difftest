import pytest


def helper(d):
    return d["missing"]


def test_key():
    helper({})


def test_cmp():
    assert [1, 2, 3] == [1, 2, 4], "lists"


@pytest.fixture
def broken():
    raise OSError("no device")


def test_err(broken):
    pass
