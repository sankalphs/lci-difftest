import sys
from calc import add, sub
print('DIFF::py_add=' + str(add(2, 3) == 5))
if sub(5, 3) != 2:
    print('sub broken')
    sys.exit(1)
