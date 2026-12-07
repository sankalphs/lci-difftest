#!/usr/bin/env python3
"""Decode xs hashFiles values: python findings/xs_dec.py <hash> <file>... [--max N]

Each xs file holds its own path + newline (t/empty.txt is empty). The script tries every subset of the
given files (up to --max files) in several orders (bytes, UTF-16 units, upper-case UTF-8, upper-case
UTF-16, and the given order) and prints the lists whose hashFiles value is <hash>.
"""
import hashlib, itertools, sys

EMPTY = {'t/empty.txt'}


def content(p):
    return b'' if p in EMPTY else (p + '\n').encode()


def hf(files):
    if not files:
        return ''
    o = hashlib.sha256()
    for p in files:
        o.update(hashlib.sha256(content(p)).digest())
    return o.hexdigest()


def u16(s):
    return s.encode('utf-16-be')


ORDERS = {
    'given': None,
    'bytes': lambda p: [s.encode() for s in p.split('/')],
    'utf16': lambda p: [u16(s) for s in p.split('/')],
    'upper8': lambda p: [s.upper().encode() for s in p.split('/')],
    'upper16': lambda p: [u16(s.upper()) for s in p.split('/')],
}


def decode(h, files, maxn=12):
    hits = []
    for n in range(0, min(len(files), maxn) + 1):
        for sub in itertools.combinations(files, n):
            for name, key in ORDERS.items():
                lst = list(sub) if key is None else sorted(sub, key=key)
                if hf(lst) == h:
                    hits.append((name, lst))
    return hits


if __name__ == '__main__':
    a = sys.argv[1:]
    maxn = 12
    if '--max' in a:
        i = a.index('--max')
        maxn = int(a[i + 1])
        del a[i:i + 2]
    h, files = a[0], a[1:]
    seen = set()
    for name, lst in decode(h, files, maxn):
        k = tuple(lst)
        if k not in seen:
            seen.add(k)
            print(name, ascii(lst))
    if not seen:
        print('no decode')
