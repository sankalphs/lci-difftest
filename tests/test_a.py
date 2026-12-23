from hypothesis import given, settings
from hypothesis import strategies as st
from inline_snapshot import snapshot as isnap


@given(st.integers())
def test_hyp(x):
    assert x < 1000


def test_hyp_profile():
    s = settings()
    print("hyp", s.derandomize, s.deadline, s.database, s.max_examples)


def test_inline_new():
    assert 1 + 1 == isnap()


def test_inline_bad():
    assert 1 + 1 == isnap(3)


def test_syrupy(snapshot):
    assert {"a": 1} == snapshot


def test_syrupy_bad(snapshot):
    assert {"a": 2} == snapshot
