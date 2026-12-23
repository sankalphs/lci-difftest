import pytest

STATE = []


@pytest.mark.planted
def test_first():
    STATE.append(1)


@pytest.mark.planted
def test_second_needs_first():
    assert STATE == [1]


@pytest.mark.planted
@pytest.mark.parametrize("x", [1, 2, 3])
def test_param(x):
    assert x != 2, f"x is {x}"


@pytest.fixture
def boom():
    yield 1
    raise RuntimeError("teardown")


@pytest.mark.planted
def test_teardown(boom):
    assert boom
