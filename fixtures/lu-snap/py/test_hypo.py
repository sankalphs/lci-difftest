from hypothesis import given, strategies as st


@given(st.integers(0, 10**6))
def test_a(x):
    assert x < 700_000 or x % 3
