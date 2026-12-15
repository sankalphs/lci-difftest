"""Print DIFF:: markers that describe a directory tree.

list.py <key> <dir>            one marker: sorted "rel#size#sha8" entries
list.py --subdirs <prefix> <dir>  one marker per subdirectory of dir, and the names
"""
import hashlib
import os
import sys


def show(name):
    return os.fsencode(name).decode('utf-8', 'backslashreplace')


def tree(d):
    if not os.path.isdir(d):
        return 'MISSING'
    out = []
    for root, dirs, files in os.walk(d):
        dirs.sort()
        rel_root = os.path.relpath(root, d)
        if not files and not dirs:
            out.append(show(rel_root).replace('\\', '/') + '/#emptydir')
        for f in sorted(files):
            p = os.path.join(root, f)
            rel = show(os.path.relpath(p, d)).replace('\\', '/')
            try:
                b = open(p, 'rb').read()
                out.append(f'{rel}#{len(b)}#{hashlib.sha256(b).hexdigest()[:8]}')
            except OSError as e:
                out.append(f'{rel}#ERR{e.errno}')
    return ' ; '.join(sorted(out)) or 'EMPTY'


def key(s):
    s = s.replace('-Linux', '').replace('-Windows', '')
    return ''.join(c if c.isalnum() or c in '_.-' else '_' for c in s)


if sys.argv[1] == '--subdirs':
    prefix, d = sys.argv[2], sys.argv[3]
    if not os.path.isdir(d):
        print(f'DIFF::{prefix}dirs=MISSING')
        sys.exit(0)
    names = sorted(os.listdir(d))
    print(f'DIFF::{prefix}dirs=' + ' ; '.join(key(show(n)) + ('/' if os.path.isdir(os.path.join(d, n)) else '') for n in names))
    for n in names:
        if os.path.isdir(os.path.join(d, n)):
            print(f'DIFF::{prefix}{key(show(n))}=' + tree(os.path.join(d, n)))
else:
    print(f'DIFF::{sys.argv[1]}=' + tree(sys.argv[2]))
