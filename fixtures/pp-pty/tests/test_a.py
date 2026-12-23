import sys


def test_ok():
    print(sys.stdin.isatty(), sys.stdout.isatty())


def test_planted():
    assert 1 == 2, "100% a,b"
