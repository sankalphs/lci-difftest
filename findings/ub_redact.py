#!/usr/bin/env python3
"""UB: redact token-like strings and user paths in the given log files (in place)."""
import re, sys

PATS = [
    (re.compile(r'gh[pousr]_[A-Za-z0-9]{20,}'), '[REDACTED]'),
    (re.compile(r'eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)?'), '[REDACTED]'),
    (re.compile(r'v1\.[0-9a-f]{40}'), '[REDACTED]'),
    (re.compile(r'npm_[A-Za-z0-9]{10,}'), '[REDACTED]'),
    (re.compile(r'github_pat_[A-Za-z0-9_]+'), '[REDACTED]'),
    (re.compile(r'Bearer [A-Za-z0-9._~+/=-]+'), 'Bearer [REDACTED]'),
    (re.compile(r'(://[^/ :\'"]+):[^@ \'"]+@'), r'\1:[REDACTED]@'),
    (re.compile(r'[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s"\']+', re.I), '%USERPROFILE%'),
    (re.compile(r'/home/[^/\s"\']+'), '~'),
]
for p in sys.argv[1:]:
    t = open(p, encoding='utf-8', errors='replace').read()
    for rx, rep in PATS:
        t = rx.sub(rep, t)
    open(p, 'w', encoding='utf-8').write(t)
