"""yk-nodes: find GitHub's 'Maximum YAML nodes exceeded' bound. One file per case.
Usage: gen_nodes.py <fixture> <target>...  (targets = approx. expanded node counts; 'f<N>' = no alias, flow seq of N scalars)"""
import os
import shutil
import sys

ROOT = 'D:/Coding/lci-difftest/fixtures'
fx = sys.argv[1]
shutil.rmtree(os.path.join(ROOT, fx), ignore_errors=True)
os.makedirs(os.path.join(ROOT, fx, '.github', 'workflows'))
open(os.path.join(ROOT, fx, 'README.md'), 'w').write(f'# {fx}\n\nlci difftest: YAML node limit.\n')
SIDE = "  side:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::side=ran\"\n"
SIZE = [11, 111, 1111, 11111, 111111]  # Lk nodes (seq + items)
for t in sys.argv[2:]:
    head = "on: push\njobs:\n  big:\n    if: false\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n        include:\n          - k: 1\n"
    if t.startswith('f'):
        n = int(t[1:])
        body = "            big: [" + ','.join(['a'] * n) + "]\n"
        name = f"f{n}"
    else:
        target = int(t)
        lv = ["            l0: &L0 [a, a, a, a, a, a, a, a, a, a]\n"]
        for k in range(1, 4):
            lv.append(f"            l{k}: &L{k} [" + ', '.join([f'*L{k - 1}'] * 10) + "]\n")
        rest = target - (11 + 111 + 1111 + 11111) - 1
        items = []
        for k in (3, 2, 1, 0):
            c, rest = divmod(rest, SIZE[k])
            items += [f'*L{k}'] * c
        items += ['a'] * rest
        body = ''.join(lv) + "            big: [" + ', '.join(items) + "]\n"
        name = f"n{target}"
    text = f"name: {name}\n" + head + body + "    steps:\n      - run: echo x\n" + SIDE
    open(os.path.join(ROOT, fx, '.github', 'workflows', name + '.yml'), 'w', newline='\n').write(text)
    print(name, len(text))
