"""Make fake interpreter programs that run python: mk.py <dir> <name>...

A name may hold a sub directory (sub/qcpy2). Linux: an executable sh script;
Windows: a .cmd file.
"""
import os
import sys

win = os.name == 'nt'
base = sys.argv[1]
for name in sys.argv[2:]:
    p = os.path.join(base, *name.split('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if win:
        with open(p + '.cmd', 'w', newline='\r\n') as f:
            f.write('@python %*\n')
    else:
        with open(p, 'w', newline='\n') as f:
            f.write('#!/bin/sh\nexec python3 "$@"\n')
        os.chmod(p, 0o755)
if os.environ.get('QC_ADDPATH') == '1':
    with open(os.environ['GITHUB_PATH'], 'a') as f:
        f.write(os.path.normpath(os.path.abspath(base)) + '\n')
print('made', len(sys.argv) - 2)
