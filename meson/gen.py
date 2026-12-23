#!/usr/bin/env python3
import csv, sys
with open(sys.argv[1]) as i, open(sys.argv[2], 'w') as o:
    for name, a, b, c in csv.reader(i):
        o.write('{"%s", %s, %s, %s},\n' % (name, a, b, c))
