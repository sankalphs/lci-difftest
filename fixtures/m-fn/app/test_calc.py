import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from calc import add, mean


def check():
    assert add(2, 3) == 5
    assert mean([1, 2]) == 1.5, f"mean([1, 2]) = {mean([1, 2])}"


if __name__ == '__main__':
    check()
    print('ok')
