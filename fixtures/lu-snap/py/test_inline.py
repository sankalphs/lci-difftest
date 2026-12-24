from inline_snapshot import snapshot


def test_a():
    assert 1 + 1 == snapshot()
