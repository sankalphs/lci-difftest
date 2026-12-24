import sys, calc


def test():
    if sys.argv[1:] == ["1"]:
        assert calc.add(1, 2) == 3 and calc.add(None, 2) == 2
    else:
        assert calc.sub(3, 2) == 1


test()
