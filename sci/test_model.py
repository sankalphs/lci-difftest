from model import decay, dump


def test_half_life():
    assert decay(80, 5, 10) == 20


def test_dump():
    assert dump([1, 2]).split() == ["rows", "=", "[", "1,", "2,", "]"]
