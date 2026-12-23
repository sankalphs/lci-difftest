import sys
from npcalc import add
def test_add(): assert add(1, 2) == 3
def test_old():                                   # planted bug: fails on 3.11 only
    assert sys.version_info >= (3, 12)
