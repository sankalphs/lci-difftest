"""Run a shard of 12 tests. Test 7 has a planted bug."""
import os
import sys

idx = int(os.environ["SIDX"])
tot = int(os.environ["STOT"])
mine = [i for i in range(12) if i % tot == idx]
failed = [i for i in mine if i == 7]
tag = os.environ.get("TAG", "x")
print(f"DIFF::shard_{tag}={idx}/{tot}:{','.join(map(str, mine))}")
if failed:
    print(f"test {failed[0]} failed: expected 49, got 48")
    sys.exit(1)
