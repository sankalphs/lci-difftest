"""Print the raw bytes of lci step logs of a work dir: xy_logs.py <work> [maxbytes]."""
import glob
import os
import sys

work = sys.argv[1]
mx = int(sys.argv[2]) if len(sys.argv) > 2 else 120
runs = sorted(glob.glob(os.path.join(work, '.git', 'lci', 'runs', '*')))
runs = [r for r in runs if os.path.isdir(r)]
for f in sorted(glob.glob(os.path.join(runs[-1], '*', '*', '*', '*.log'))):
    b = open(f, 'rb').read()
    rel = os.path.relpath(f, runs[-1]).replace('\\', '/')
    print(rel, len(b), b[:mx])
