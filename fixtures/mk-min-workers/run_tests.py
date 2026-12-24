# Runs the tests on all CPUs, as `pytest -n auto`, jest and `make -j$(nproc)` do.
import json, multiprocessing as mp, os, sys, time

def case(name):                       # planted bug: every test uses the same output file
    json.dump(name, open("out.json", "w")); time.sleep(0.5)
    return name, json.load(open("out.json")) == name

if __name__ == "__main__":
    n = len(os.sched_getaffinity(0)); print("DIFF::workers=%s" % ("one" if n == 1 else "more"))
    with mp.Pool(n) as p:
        bad = [k for k, ok in p.map(case, ["a", "b", "c", "d"], 1) if not ok]
    print("DIFF::failed=%s" % ("yes" if bad else "no")); sys.exit(bool(bad))
