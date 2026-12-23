#!/usr/bin/env python3
"""NO mkbug: mkbug.py <green> <bug-fixture> <file> <old> <new> (exact text, one hit) | <file> --rm"""
import sys, shutil, os
R = '/path/to/lci-difftest/fixtures/'; g, b, f = sys.argv[1:4]; assert b.startswith('no-') and not os.path.exists(R + b)
shutil.copytree(R + g, R + b, symlinks=True)
if sys.argv[4] == '--rm': os.remove(R + b + '/' + f)
else:
    t = open(R + b + '/' + f, newline='').read(); assert t.count(sys.argv[4]) == 1, t.count(sys.argv[4]); open(R + b + '/' + f, 'w', newline='').write(t.replace(sys.argv[4], sys.argv[5]))
