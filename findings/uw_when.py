#!/usr/bin/env python3
"""UW helper: bucket the mtimes of files under a dir newer than a stamp file by 10-minute slot.

usage: python findings/uw_when.py <stampfile> <dir>...
Prints counts per HH:M0 slot and up to 5 sample relative paths per slot (user name hidden).
"""
import os, sys, time, collections

t0 = float(open(sys.argv[1]).read())
for d in sys.argv[2:]:
    slots, samples = collections.Counter(), collections.defaultdict(list)
    for root, dirs, files in os.walk(d):
        for n in files:
            p = os.path.join(root, n)
            try:
                m = os.lstat(p).st_mtime
            except OSError:
                continue
            if m > t0:
                s = time.strftime('%H:%M', time.localtime(m))[:-1] + '0'
                slots[s] += 1
                if len(samples[s]) < 5:
                    samples[s].append(os.path.relpath(p, d))
    print('==', os.path.basename(d))
    for s in sorted(slots):
        print(' ', s, slots[s], samples[s][:5] if 'go-build' not in d else '')
