# A randomized test. The seed comes from the run, so a failure can be repeated.
import os, random
from sortlib import median

seed = 1 + int(os.environ.get("GITHUB_RUN_ATTEMPT", "1"))
print("DIFF::seed=%d" % seed)
random.seed(seed)
xs = random.sample(range(9), 3)
assert median(xs) == sorted(xs)[1], (seed, xs)
