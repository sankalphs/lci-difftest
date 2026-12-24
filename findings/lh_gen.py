#!/usr/bin/env python3
"""LH: make fixtures lh-<group>-{a,b,c} from a source folder and a file with the B and C changes.

lh_gen.py <source root> <group>...   (<root>/<group>/ = commit A, <root>/<group>.py = dicts B and C, each {path: text or [replacements]})
"""
import os, runpy, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1]
for g in sys.argv[2:]:
    v = runpy.run_path('%s/%s.py' % (src, g))
    files = subprocess.run(['git', '-C', '%s/%s' % (src, g), 'ls-files', '-z'], check=True, capture_output=True, text=True).stdout.strip('\0').split('\0')
    for k in v.get('VAR', 'abc'):
        d = '%s/fixtures/lh-%s-%s' % (ROOT, g, k)
        assert os.path.realpath(d) == d
        if os.path.exists(d):
            shutil.rmtree(d)
        for f in files:
            os.makedirs(os.path.dirname(os.path.join(d, f)) or d, exist_ok=True)
            shutil.copy2(os.path.join(src, g, f), os.path.join(d, f))
        for p, ch in v.get(k.upper(), {}).items():
            q = os.path.join(d, p); os.makedirs(os.path.dirname(q), exist_ok=True)
            if ch is None:
                os.remove(q); continue
            if not isinstance(ch, str):
                s = open(q, encoding='utf-8', newline='').read()
                for _, a, b in ch:
                    assert a in s, (g, k, p, a)
                    s = s.replace(a, b)
                ch = s
            open(q, 'w', encoding='utf-8', newline='').write(ch)
        if v.get('EXEC'):
            import json
            json.dump({'exec': v['EXEC']}, open(d + '/difftest.json', 'w'))
        print(d)
