import os, pathlib
from bag import tag, norm, pick
from hypothesis import given, settings, strategies as st
def test_a(): assert tag("a") == "a"
def test_b(): assert tag("b") in ("a", "b")
def test_c(): assert tag("c") == "a"
@given(st.integers(0, 10**6))
def test_hyp(n):
    assert n != 1000 and n < 900000, n
def test_profile():
    s = settings()
    print("DIFF::hyp=%s %s %s" % (s.derandomize, s.database is None, s.deadline))
