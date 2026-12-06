import sys
from calc import add, sub
ok = add(2, 3) == 5
print('DIFF::py_add=' + str(ok))
if sub(5, 3) != 2:
    print('sub broken')
    sys.exit(1)
