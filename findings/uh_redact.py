#!/usr/bin/env python3
"""UH helper: replace user paths in findings/out_uh_*.log and uh.md.

The Windows user name comes from USERNAME; the WSL user name from UH_WSL_USER (default: the Windows name).
"""
import glob, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
WIN_USER = re.escape(os.environ.get('USERNAME', ''))
WSL_USER = re.escape(os.environ.get('UH_WSL_USER', os.environ.get('USERNAME', '')))
if not WIN_USER:
    raise SystemExit('USERNAME is not set')
RULES = [
    (re.compile(r'C:(\\\\|\\|/)Users(\\\\|\\|/)' + WIN_USER + r'(?![A-Za-z])', re.I), '%USERPROFILE%'),
    (re.compile(r'/c/Users/' + WIN_USER + r'(?![A-Za-z])', re.I), '%USERPROFILE%'),
    (re.compile(r'/home/' + WSL_USER + r'(?![A-Za-z])'), '~'),
]
for p in glob.glob(os.path.join(ROOT, 'out_uh_*.log')) + [os.path.join(ROOT, 'uh.md')]:
    s = open(p, encoding='utf-8', errors='replace').read()
    t = s
    for rx, rep in RULES:
        t = rx.sub(rep, t)
    if t != s:
        open(p, 'w', encoding='utf-8', newline='').write(t)
    left = re.findall(r'(?:Users[\\/]+|/home/)[^\\/\s%~]+', t)
    print(os.path.basename(p), 'changed' if t != s else 'same', 'user paths left:', sorted(set(left))[:3])
