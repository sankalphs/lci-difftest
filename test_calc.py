import sys

import calc

fails = 0
for name, got, want in [("add", calc.add(2, 3), 5), ("mean", calc.mean([1, 2]), 1.5)]:
    if got != want:
        print(f"FAIL {name}: got {got!r}, want {want!r}")
        fails += 1
    else:
        print(f"ok {name}")
sys.exit(fails)
