import sys
from bag import pick

names = ["n%d" % i for i in range(64)]
assert pick(names) == "n0"
